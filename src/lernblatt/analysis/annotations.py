"""Liest die eigenen Markierungen aus den PDFs eines Fachs und sagt, was drinsteht.

    lernblatt annots "<Fach>"                    # cache/markierungen.md
    lernblatt annots --pdf <datei.pdf> [--out X] # einzelnes PDF
    lernblatt annots --selftest

Wer eine laufende Vorlesung mitschreibt, markiert im PDF, was drankommt. Das ist
das staerkste Signal im ganzen Skill — es kommt vom Menschen, nicht aus einer
Zaehlung. Drei Arten, drei Bedeutungen:

  Kasten (Square/Circle/Polygon/Ink)  -> Inhalt gehoert ins Lernblatt
  Textmarker (Highlight/Underline)    -> diesen Begriff erklaeren
  Notiz (FreeText/Text)               -> Auftrag und Zuordnung zur Prüfung

Fuer jeden Kasten sagt das Skript zusaetzlich, **was** er umschliesst: den Text im
Wortlaut, und ob Grafik drin ist. Das entscheidet in Stufe 2, ob abgeschrieben oder
gescreenshottet wird — ein Kasten um reinen Text braucht kein Bild.

Grafik-Erkennung: Rasterbilder zaehlen direkt. Vektorpfade nicht, denn jede Folie
traegt die Master-Vorlage (Fusszeile, Logo, Titelstrich) als Pfade — hier rund 72
pro Seite. Pfade, die auf fast jeder Seite an derselben Stelle liegen, sind Chrome
und fallen raus. Was uebrig bleibt, ist gezeichneter Inhalt: Diagramme, Baeume,
Tabellenlinien.
"""

import io
import os
import re
import sys
from collections import Counter
from typing import NotRequired, TypedDict

import pymupdf as fitz

from lernblatt.analysis.prompts import Action, LinkableMark, Rect, actions_for
from lernblatt.analysis.visuell import kandidaten
from lernblatt.paths import cache, pdfs

# Rolle je Annotationstyp. Der Nutzer denkt in diesen drei Kategorien, nicht in
# PDF-Typnamen — die Uebersetzung gehoert hierher, nicht in den Skill-Text.
ROLLE = {
    "Square": "Kasten",
    "Circle": "Kasten",
    "Polygon": "Kasten",
    "PolyLine": "Kasten",
    "Ink": "Kasten",
    "Highlight": "Textmarker",
    "Underline": "Textmarker",
    "StrikeOut": "Textmarker",
    "Squiggly": "Textmarker",
    "FreeText": "Notiz",
    "Text": "Notiz",
}
TEMPLATE_ANTEIL = 0.8  # Pfad auf >= 80 % der Seiten an gleicher Stelle = Master
MIN_PFAD = 200.0  # pt^2; kleiner ist ein Strich, keine Grafik
MAX_TEXT = 1500  # Zeichen je Kasten im Report, danach gekuerzt
RAND = 3  # pt Abstand zur Kastenkante, sonst laeuft der
# rote Markierungsstrich mit ins Bild
FARBEN = {
    (1, 1, 0): "gelb",
    (1, 0, 0): "rot",
    (0, 1, 0): "gruen",
    (0, 0, 1): "blau",
    (0, 1, 1): "cyan",
    (1, 0, 1): "magenta",
    (0, 0, 0): "schwarz",
    (1, 1, 1): "weiss",
}


class Mark(LinkableMark):
    seite: int
    farbe: str
    crop: Rect | None
    crop_text: Rect | None
    randnotiz: NotRequired[str]
    frame: NotRequired[Rect | None]
    target_ids: NotRequired[list[str]]
    actions: NotRequired[list[Action]]
    status: NotRequired[str]


class Seite(TypedDict):
    seite: int
    marks: int
    woerter: int
    grafik: int
    review: NotRequired[str]


def _rkey(r) -> Rect:
    return (round(r.x0), round(r.y0), round(r.x1), round(r.y1))


def _nah(a, b, tol=3):
    return all(abs(x - y) <= tol for x, y in zip(_rkey(a), _rkey(b)))


def farbe(an):
    """'gelb' / 'rot' / ... aus der Annotations-Farbe, sonst ''.

    Der Nutzer unterscheidet Farben (gelber Marker, rote Umrandung). Auf die
    naechste Grundfarbe runden reicht — PDF-Viewer speichern nie exakt 1.0/0.0.
    """
    c = an.colors or {}
    rgb = c.get("stroke") or c.get("fill")
    if not rgb or len(rgb) != 3:
        return ""
    return FARBEN.get(tuple(round(v) for v in rgb), "")


def template_pfade(doc):
    """Vektorpfade, die auf fast jeder Seite gleich liegen — Master, kein Inhalt."""
    zaehler = Counter()
    for page in doc.pages():
        for d in page.get_drawings():
            zaehler[_rkey(d["rect"])] += 1
    grenze = max(2, TEMPLATE_ANTEIL * doc.page_count)
    return {k for k, n in zaehler.items() if n >= grenze}


def _eigen(page):
    """Rechtecke der Annotationen selbst. Ihr Rahmen ist ein Vektorpfad wie jeder
    andere — ohne diesen Filter zaehlt sich jeder Kasten als eigene Grafik."""
    return [an.rect for an in (page.annots() or [])]


def grafik_teile(page, template, clip=None):
    """[Rechteck] der gezeichneten/eingebetteten Grafik, optional auf clip begrenzt."""
    eigen = _eigen(page)
    out = [fitz.Rect(i["bbox"]) for i in page.get_image_info()]
    out += [
        d["rect"]
        for d in page.get_drawings()
        if _rkey(d["rect"]) not in template
        and abs(d["rect"].get_area()) >= MIN_PFAD
        and not any(_nah(d["rect"], e) for e in eigen)
    ]
    if clip is not None:
        out = [r for r in out if r.intersects(clip)]
    return out


def mit_beschriftung(page, kasten, huelle, *, textpage=None):
    """Huelle erweitert um y-ueberlappende Beschriftungen — oder None.

    Nur Textbloecke, die vollstaendig im Kasten liegen und auf derselben Hoehe
    wie die Grafik stehen, sind Beschriftungen. Danach werden angeschnittene
    Nachbarbloecke voll aufgenommen: PDF-Textbloecke gruppieren Zeilen und
    Formeln gelegentlich unguenstig, ein Crop darf aber niemals eine Zeile
    zerschneiden.
    """
    if huelle is None:
        return None
    innen = kasten + (RAND, RAND, -RAND, -RAND)
    out = fitz.Rect(huelle) & innen
    textpage = textpage if textpage is not None else _folientext(page)
    bloecke = [
        bb
        for b in textpage.extractBLOCKS()
        if b[4].strip()
        for bb in [fitz.Rect(b[:4])]
        if innen.contains(bb)
    ]
    blocks = []
    for bb in bloecke:
        if min(bb.y1, huelle.y1) - max(bb.y0, huelle.y0) <= 0:
            continue  # Absatz ueber/unter der Grafik
        blocks.append(bb)
        out |= bb

    # Ganze Textbloecke aufnehmen, sobald der erste Zuschnitt sie beruehrt.
    # So wird z.B. keine zweite Zeile oder Formel an der Cropkante gekappt.
    while True:
        neu = [bb for bb in bloecke if bb.intersects(out) and bb not in blocks]
        if not neu:
            break
        blocks.extend(neu)
        for bb in neu:
            out |= bb
    return out if blocks else None


def _folientext(page: fitz.Page) -> fitz.TextPage:
    # Die normale Textextraktion enthält FreeText-Erscheinungsbilder.
    rotation = page.rotation
    if rotation:
        page.set_rotation(0)
    try:
        liste = page.get_displaylist(annots=False)
        return fitz.TextPage(liste.get_textpage(fitz.TEXTFLAGS_TEXT))
    finally:
        if rotation:
            page.set_rotation(rotation)


def inhalt(page, rect, template, *, textpage=None):
    """Was steckt im Kasten: (Text, Grafik-Rechtecke, Huelle, Huelle+Beschriftung)."""
    textpage = textpage if textpage is not None else _folientext(page)
    txt = re.sub(r"[ \t]+\n", "\n", textpage.extractTextbox(rect)).strip()
    teile = grafik_teile(page, template, rect)
    huelle = None
    if teile:
        huelle = fitz.Rect(teile[0])
        for r in teile[1:]:
            huelle |= r
        huelle &= rect  # nie ueber den Kasten hinaus croppen
    # Bei einer reinen Grafik gibt es keine separate Beschriftung. Text, der
    # innerhalb der Grafik gezeichnet ist, bleibt Teil des normalen Grafik-Crops.
    beschr = mit_beschriftung(page, rect, huelle, textpage=textpage) if txt else None
    return txt, teile, huelle, beschr


def _enger_rahmen(kasten: fitz.Rect, notiz: fitz.Rect) -> bool:
    if kasten.is_empty or notiz.is_empty:
        return False
    # Die Kantentoleranz hält den Rahmen eng. Ein Flächenanteil am Kasten würde
    # kurze Notizen mit normalem Innenabstand als Inhaltskasten durchlassen.
    ueberlappung = (kasten & notiz).get_area()
    return ueberlappung >= 0.9 * notiz.get_area() and _nah(kasten, notiz, tol=14)


def _rahmenpaare(annotationen: list[fitz.Annot]) -> dict[int, int]:
    freitext = [(i, an.rect) for i, an in enumerate(annotationen, 1) if an.type[1] == "FreeText"]
    paare = [
        (notiz, i)
        for i, an in enumerate(annotationen, 1)
        if an.type[1] == "Square"
        for notiz, rect in freitext
        if _enger_rahmen(an.rect, rect)
    ]
    pro_notiz = Counter(notiz for notiz, _ in paare)
    pro_rahmen = Counter(rahmen for _, rahmen in paare)
    return {notiz: rahmen for notiz, rahmen in paare if pro_notiz[notiz] == pro_rahmen[rahmen] == 1}


def _seitenmarkierungen(page: fitz.Page, nr: int, template, textpage: fitz.TextPage) -> list[Mark]:
    annotationen = list(page.annots() or [])
    rahmenpaare = _rahmenpaare(annotationen)
    gruppierte_rahmen = set(rahmenpaare.values())
    marks: list[Mark] = []
    for i, an in enumerate(annotationen, 1):
        if i in gruppierte_rahmen:
            continue
        typ = an.type[1]
        rolle = ROLLE.get(typ, typ)
        text = an.info.get("content") or ""
        mark: Mark = {
            "id": f"m{i}",
            "seite": nr,
            "typ": typ,
            "rolle": rolle,
            "farbe": farbe(an),
            "rect": _rkey(an.rect),
            "text": text,
            "grafik": 0,
            "crop": None,
            "crop_text": None,
        }
        if rolle == "Notiz":
            rahmen = rahmenpaare.get(i)
            mark["frame"] = _rkey(annotationen[rahmen - 1].rect) if rahmen is not None else None
        else:
            txt, teile, huelle, beschr = inhalt(page, an.rect, template, textpage=textpage)
            if text.strip():
                mark["randnotiz"] = text
            mark.update(
                text=re.sub(r"\n{3,}", "\n\n", txt),
                grafik=len(teile),
                crop=_rkey(huelle) if huelle else None,
                crop_text=_rkey(beschr) if beschr else None,
            )
        marks.append(mark)

    ziele = [mark for mark in marks if mark["rolle"] != "Notiz"]
    for mark in marks:
        if mark["rolle"] != "Notiz":
            continue
        actions = actions_for(mark["text"], mark["rect"], ziele)
        mark["actions"] = actions
        mark["target_ids"] = list(
            dict.fromkeys(i for action in actions for i in action["target_ids"])
        )
        mark["status"] = "review" if any(a["status"] == "review" for a in actions) else "linked"
    return marks


def _eingebrannt(doc) -> list[tuple[list, bool]]:
    """Je Seite farbige Rahmen und Textmarker im Bild, ohne wiederkehrende Folienvorlage."""
    seiten = [kandidaten(page) for page in doc.pages()]
    zaehler = Counter(fund for funde, _ in seiten for fund in set(funde))
    grenze = max(3, TEMPLATE_ANTEIL * doc.page_count)
    return [([f for f in funde if zaehler[f] < grenze], alle) for funde, alle in seiten]


def _pruefhinweis(page: fitz.Page, eingebrannt, nativ: bool) -> str | None:
    """nativ sagt, ob irgendeine Seite des PDFs echte Markierungen hat."""
    funde, vollstaendig = eingebrannt
    hinweise = []
    if funde:
        liste = ", ".join(f"{art} {rect}" for art, rect in funde)
        hinweise.append(f"Eingebrannte Markierungen oder farbige Folienelemente: {liste}.")
    if not vollstaendig:
        hinweise.append("Zu viele farbige Flächen. Eingebrannte Markierungen visuell prüfen.")
    # Wer im selben PDF nativ markiert, hat eine leere Seite sehr wahrscheinlich nicht markiert.
    if not nativ and not hinweise:
        hinweise.append(
            "Keine nativen Markierungen im PDF. Eingebrannte Markierungen visuell prüfen."
        )
    flaeche = page.rect * page.derotation_matrix
    if any(
        (fitz.Rect(img["bbox"]) & flaeche).get_area() >= 0.75 * flaeche.get_area()
        for img in page.get_image_info()
    ):
        hinweise.append("Mögliche Scan-Seite. Zusätzlich sichtbare Markierungen visuell prüfen.")
    return " ".join(hinweise) or None


def lies(pfad) -> tuple[list[Mark], list[Seite]]:
    """Liefert native Markierungen und eine Übersicht aller Seiten eines PDFs."""
    marks: list[Mark] = []
    seiten: list[Seite] = []
    with fitz.open(pfad) as doc:
        template = template_pfade(doc)
        eingebrannt = _eingebrannt(doc)
        for nr, page in enumerate(doc.pages(), 1):
            textpage = _folientext(page)
            an_seite = _seitenmarkierungen(page, nr, template, textpage)
            marks.extend(an_seite)
            seite: Seite = {
                "seite": nr,
                "marks": len(an_seite),
                "woerter": len(textpage.extractTEXT().split()),
                "grafik": len(grafik_teile(page, template)),
            }
            seiten.append(seite)
        nativ = any(m["rolle"] in {"Kasten", "Textmarker", "Notiz"} for m in marks)
        for page, seite, funde in zip(doc.pages(), seiten, eingebrannt, strict=True):
            if hinweis := _pruefhinweis(page, funde, nativ):
                seite["review"] = hinweis
    return marks, seiten


KOPF = """# Eigene Markierungen — {fach}

Was hier steht, hat der Nutzer selbst im PDF markiert. Staerkstes Signal, geht dem
Graphen und der Klausur vor. Drei Arten:

| Art | Bedeutung fuer das Lernblatt |
|---|---|
| **Kasten** | Inhalt kommt rein. Text abschreiben, Grafik als Screenshot. |
| **Textmarker** | Diesen Begriff kurz und praezise erklaeren. |
| **Notiz** | Auftrag zur Prüfung. `linked` bezeichnet nur eine Zuordnung. |

`Grafik: N` heisst, im Kasten liegen N gezeichnete oder eingebettete Elemente —
dann gehoert ein Screenshot dazu, sonst reicht der Text. `Crop` ist das Rechteck
um genau diese Grafik, enger als der Kasten. Master-Elemente (Fusszeile, Logo,
Titelstrich) sind rausgerechnet und zaehlen nicht als Grafik.

Keine nativen Markierungen heißt nicht, dass die Seite sicher unmarkiert ist.
Scans und eingebrannte Markierungen können eine Sichtprüfung erfordern.
"""


def _codeblock(text: str) -> str:
    zaun = "`" * max(3, max((len(lauf) + 1 for lauf in re.findall(r"`+", text)), default=0))
    return f"\n{zaun}\n{text}\n{zaun}\n"


def _notizdetails(mark: Mark) -> str:
    status = mark.get("status", "review")
    rahmen = mark.get("frame")
    ziele = ", ".join(mark.get("target_ids", [])) or "keine"
    zeilen = [f"- Zuordnung: **{status}** · Ziele: {ziele}"]
    if rahmen is not None:
        zeilen.append(f"- Notizrahmen: {rahmen}")
    for action in mark.get("actions", []):
        details = f"- `{action['kind']}` · {action['status']}"
        if targets := action["target_ids"]:
            details += f" · Ziele: {', '.join(targets)}"
        if candidates := action.get("candidate_ids"):
            details += f" · Kandidaten: {', '.join(candidates)}"
        if reason := action.get("reason"):
            details += f" · {reason}"
        zeilen.append(details)
    return "\n" + "\n".join(zeilen) + "\n"


def write_report(fach, quellen=None, dest=None):
    dest = dest or cache(fach, "markierungen.md")
    treffer, dateien = 0, 0
    with open(dest, "w", encoding="utf-8") as fh:
        fh.write(KOPF.format(fach=fach))
        for src, name, pfad in quellen or pdfs(fach):
            try:
                marks, seiten = lies(pfad)
            except Exception as e:  # kaputtes PDF ueberspringen
                fh.write(f"\n- WARN {name}: nicht lesbar ({e})\n")
                continue
            dateien += 1
            treffer += len(marks)
            fh.write(
                f"\n## {src} · {name} — {len(marks)} Markierungen "
                f"auf {len({m['seite'] for m in marks})} von {len(seiten)} Seiten\n"
            )
            for s in seiten:
                auf = [m for m in marks if m["seite"] == s["seite"]]
                hinweis = s.get("review")
                if not auf and not hinweis:
                    continue
                fh.write(f"\n### p{s['seite']}\n")
                if hinweis:
                    fh.write(f"\n**Prüfen (p{s['seite']}):** {hinweis}\n")
                for m in auf:
                    kopf = f"**{m['rolle']}**"
                    if m["farbe"]:
                        kopf += f" ({m['farbe']})"
                    kopf += f" · `{m['id']}` · Rechteck {m['rect']}"
                    if m["rolle"] == "Kasten":
                        kopf += (
                            f" · Grafik: {m['grafik']}"
                            + (f", Crop {m['crop']}" if m["crop"] else "")
                            + (f", **mit Beschriftung {m['crop_text']}**" if m["crop_text"] else "")
                        )
                    fh.write(f"\n{kopf}\n")
                    t = m["text"]
                    if len(t) > MAX_TEXT and m["rolle"] != "Notiz":
                        t = t[:MAX_TEXT] + f"\n… (gekuerzt, {len(m['text'])} Zeichen)"
                    if t:
                        fh.write(_codeblock(t))
                    if m["rolle"] == "Notiz":
                        fh.write(_notizdetails(m))
                    elif t or m["rolle"] != "Kasten":
                        pass
                    elif m["grafik"]:
                        fh.write("\n(kein Text — reine Grafik, Screenshot vom Crop)\n")
                    else:
                        # Weder Folientext noch Folien-Grafik: der Kasten umschliesst
                        # leere Flaeche. Fast immer eine eigene Handzeichnung neben
                        # einer Notiz — Deko der Anweisung, kein Folieninhalt.
                        fh.write(
                            "\n(leer — weder Text noch Grafik. Vermutlich eigene "
                            "Handzeichnung; gehoert zur Notiz daneben.)\n"
                        )
                    if randnotiz := m.get("randnotiz"):
                        fh.write("\n**Randnotiz (prüfen):**\n" + _codeblock(randnotiz))
            ohne = [s for s in seiten if not s["marks"]]
            if ohne:
                fh.write(
                    f"\n### Ohne native Markierungen erkannt — {len(ohne)} von {len(seiten)} Seiten\n\n"
                )
                fh.write("| Seite | Woerter | Grafik |\n|---|---|---|\n")
                for s in ohne:
                    fh.write(f"| p{s['seite']} | {s['woerter']} | {s['grafik']} |\n")
        if not treffer:
            fh.write("\nKeine nativen Markierungen gefunden. Prüfhinweise beachten.\n")
    return dest, treffer, dateien


def _selftest():
    tmp = os.environ.get("TEMP", ".") + "/annots_selftest.pdf"
    doc = fitz.open()
    for _ in range(3):  # 3 Seiten mit gleicher Fusszeile
        p = doc.new_page()
        p.draw_line((40, 560), (550, 560))  # Master -> darf keine Grafik sein
    p = doc[0]
    p.insert_text((72, 100), "Hamming-Distanz zaehlt Positionen")
    # Beschriftung NEBEN der Grafik (gleiche Hoehe) und ein Absatz DARUNTER.
    p.insert_text((360, 250), "Schritt 1: neben dem Kreis")
    p.insert_text((72, 420), "Absatz weit unter der Grafik")
    p.add_highlight_annot(p.search_for("Hamming-Distanz")[0])
    p.draw_circle((200, 250), 40)  # echter Inhalt, nur auf Seite 1
    p.add_rect_annot(fitz.Rect(72, 200, 520, 340))
    doc[1].insert_text((72, 100), "Nur Text, kein Bild")
    doc[1].add_rect_annot(fitz.Rect(60, 80, 400, 120))
    doc.save(tmp)
    doc.close()

    marks, seiten = lies(tmp)
    assert [s["marks"] for s in seiten] == [2, 1, 0], seiten
    assert seiten[2]["grafik"] == 0, "Master-Linie als Grafik gezaehlt"

    hl = next(m for m in marks if m["rolle"] == "Textmarker")
    assert hl["text"].startswith("Hamming-Distanz"), hl

    mit = next(m for m in marks if m["seite"] == 1 and m["rolle"] == "Kasten")
    assert mit["grafik"] >= 1 and mit["crop"], f"Kreis nicht erkannt: {mit}"
    assert mit["crop"][1] >= 200 and mit["crop"][3] <= 320, mit["crop"]
    # Der Text auf gleicher Hoehe zieht den Crop nach rechts, der darunter nicht.
    ct = mit["crop_text"]
    assert ct and ct[2] > mit["crop"][2], f"Beschriftung nicht aufgenommen: {ct}"
    assert ct[3] <= 320, f"Absatz unterhalb faelschlich drin: {ct}"

    ohne = next(m for m in marks if m["seite"] == 2)
    assert ohne["grafik"] == 0 and "Nur Text" in ohne["text"], ohne

    os.remove(tmp)
    print(
        f"selftest ok - {len(marks)} Markierungen, crop={mit['crop']}, "
        f"mit Beschriftung={ct}, Text-Kasten grafik={ohne['grafik']}"
    )


def main(fach=None, pdf=None, out=None):
    quellen = None
    if pdf:
        name = os.path.basename(pdf)
        quellen = [("VL", name, pdf)]
        fach = fach or os.path.splitext(name)[0]
    dest, treffer, dateien = write_report(fach, quellen, out)
    print(f"{treffer} Markierungen in {dateien} PDFs -> {dest}")
    if not treffer:
        print("Keine nativen Markierungen gefunden. Prüfhinweise im Bericht beachten.")


def cli(a):
    """lernblatt annots <Fach> | --pdf <Datei> [--out <Datei>] | --selftest"""
    if "--selftest" in a:
        _selftest()
    elif "--pdf" in a:
        i = a.index("--pdf")
        main(pdf=a[i + 1], out=(a[a.index("--out") + 1] if "--out" in a else None))
    elif not a:
        sys.exit('Fachname noetig, z.B. lernblatt annots "Mein Fach"')
    else:
        main(a[0])


if __name__ == "__main__":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    cli(sys.argv[1:])
