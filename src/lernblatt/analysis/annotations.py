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
import math
import os
import re
import sys
from collections import Counter
from typing import NamedTuple, NotRequired, TypedDict

import pymupdf as fitz

from lernblatt.analysis.prompts import Action, LinkableMark, Rect, actions_for
from lernblatt.analysis.visuell import kandidaten
from lernblatt.paths import cache, pdfs
from lernblatt.sheet.slides import anteil_drin, textbloecke
from lernblatt.sheet.slides import huelle as umhuelle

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
MAX_FORMEL = 45.0  # pt; hoeher ist keine Klammer einer Formel mehr
MIN_PFAD = 200.0  # pt^2; kleiner ist ein Strich, keine Grafik
MIN_LINIE = 20.0  # pt; kuerzere Striche gehoeren zu Zeichen oder Pfeilspitzen
MAX_TEXT = 1500  # Zeichen je Kasten im Report, danach gekuerzt
FUSSZEILE = 0.95  # Text ab hier abwaerts ist die Fusszeile der Folie
GANZ_DRIN = 0.98  # Flaechenanteil, ab dem ein Element als umschlossen gilt
KAUM_DRIN = 0.05  # Nachbarbild, das nur in den Kasten hineinragt, zaehlt nicht
FAST_DRIN = 0.85  # Bild, das der Kasten nur knapp anschneidet, bleibt ganz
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


def _crop_rect(r) -> Rect:
    """Nach aussen gerundet, damit der Crop keine Zeile um einen Bruchteil kappt."""
    return (math.floor(r.x0), math.floor(r.y0), math.ceil(r.x1), math.ceil(r.y1))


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
    """Vektorpfade und Bilder, die auf fast jeder Seite gleich liegen — Master, kein Inhalt.

    Ein Bild zählt nur, wenn auch sein Inhalt gleich ist. Gescannte Seiten sind gleich groß,
    aber verschieden.
    """
    pfade, bilder = Counter(), Counter()
    for page in doc.pages():
        pfade.update({_rkey(d["rect"]) for d in page.get_drawings()})
        bilder.update(
            {(_rkey(fitz.Rect(i["bbox"])), i["digest"]) for i in page.get_image_info(hashes=True)}
        )
    grenze = max(2, TEMPLATE_ANTEIL * doc.page_count)
    return {k for k, n in pfade.items() if n >= grenze} | {
        k for (k, _), n in bilder.items() if n >= grenze
    }


def _eigen(page):
    """Rechtecke der Annotationen selbst. Ihr Rahmen ist ein Vektorpfad wie jeder
    andere — ohne diesen Filter zaehlt sich jeder Kasten als eigene Grafik."""
    return [an.rect for an in (page.annots() or [])]


def _formelzeichen(d, zeilen) -> bool:
    """Klammer, Bruchstrich oder Betragsstrich, den Formeln als Pfad zeichnen.

    Solche Pfade sind schwarz gefuellt, ohne Rand, hoechstens so hoch wie ein Bruch und
    umschliessen Text. Ein einzelnes Rechteck ist dagegen ein Kasten der Folie.
    """
    r, fill = d["rect"], d.get("fill")
    if d["type"] != "f" or not fill or max(fill) > 0.2 or r.height > MAX_FORMEL:
        return False
    if len(d["items"]) == 1 and d["items"][0][0] == "re":
        return False
    return sum((z & r).get_area() for z in zeilen if z.intersects(r)) >= 0.3 * r.get_area()


def _unterstreicht(linie: fitz.Rect, zeilen) -> bool:
    """Strich direkt unter einer Textzeile und nicht länger als sie, auch ein Bruchstrich."""
    return linie.width > linie.height and any(
        abs(linie.y0 - z.y1) <= 5 and linie.x0 >= z.x0 - 3 and linie.x1 <= z.x1 + 3 for z in zeilen
    )


def _linienbilder(linien: list[fitz.Rect], teile: list[fitz.Rect]) -> list[fitz.Rect]:
    """Gitter aus verbundenen Linien, dazu einzelne Linien direkt an einer Grafik.

    Eine einzelne Trennlinie zwischen zwei Absätzen ist keine Grafik.
    """
    gruppen: list[list[fitz.Rect]] = []
    for linie in linien:
        nah = [g for g in gruppen if any(linie.intersects(r + (-2, -2, 2, 2)) for r in g)]
        gruppen = [g for g in gruppen if g not in nah] + [[linie, *(r for g in nah for r in g)]]
    out = []
    for gruppe in gruppen:
        gitter = len({r.width > r.height for r in gruppe}) == 2
        if gitter:
            out.append(umhuelle(gruppe))
        else:
            out += [r for r in gruppe if any(r.intersects(t + (-10, -10, 10, 10)) for t in teile)]
    return out


def _textflaeche(d, zeilen) -> bool:
    """Farbige Fläche, die nur einen Satz hinterlegt."""
    if d.get("fill") is None or len(d["items"]) > 8:
        return False
    text = [t for z, t in zeilen if anteil_drin(z, d["rect"]) >= FAST_DRIN]
    return any(len(t.split()) >= 4 for t in text)


def grafik_teile(page, template, clip=None, *, textpage=None):
    """[Rechteck] der gezeichneten/eingebetteten Grafik, optional auf clip begrenzt."""

    def drin(r):
        return clip is None or (r.intersects(clip) and not 0 < anteil_drin(r, clip) < KAUM_DRIN)

    eigen = _eigen(page)
    seite = page.rect * page.derotation_matrix
    bilder = [
        r & seite
        for i in page.get_image_info()
        if _rkey(r := fitz.Rect(i["bbox"])) not in template and drin(r & seite)
    ]
    pfade = [
        d
        for d in page.get_drawings()
        if _rkey(d["rect"]) not in template
        and not any(_nah(d["rect"], e) for e in eigen)
        # Weisse Flaeche ohne sichtbaren Rand verdeckt nur etwas.
        and not (d.get("fill") == (1.0, 1.0, 1.0) and d.get("color") in (None, (1.0, 1.0, 1.0)))
    ]
    if not pfade:
        return bilder
    textpage = textpage if textpage is not None else _folientext(page)
    text = [z for block in textbloecke(textpage) for z in block]
    zeilen = [z for z, _ in text]
    flaechen = [
        d
        for d in pfade
        if abs(d["rect"].get_area()) >= MIN_PFAD
        and drin(d["rect"])
        and not _formelzeichen(d, zeilen)
    ]
    teile = bilder + [d["rect"] for d in flaechen]
    linien = [
        # Eine Linie ohne Höhe schneidet nichts, deshalb bekommt sie etwas Rand.
        r + (-0.5, -0.5, 0.5, 0.5)
        for d in pfade
        if min((r := d["rect"]).width, r.height) <= 3
        and max(r.width, r.height) >= MIN_LINIE
        and not _unterstreicht(r, zeilen)
    ]
    linien = [r for r in _linienbilder(linien, teile) if drin(r)]
    if (
        clip is not None
        and not bilder
        and not linien
        and len({_rkey(d["rect"]) for d in flaechen}) <= 2
        and all(_textflaeche(d, text) for d in flaechen)
    ):
        return []
    return teile + linien


class _Text(NamedTuple):
    zeilen: list[tuple[fitz.Rect, str]]
    fortgesetzt: bool = False  # die letzte Zeile setzt schon einen Satz fort

    @property
    def rect(self) -> fitz.Rect:
        return umhuelle(r for r, _ in self.zeilen)


def _setzt_fort(unten: _Text, oben: _Text) -> bool:
    """unten beginnt mit einer eingerueckten Folgezeile von oben, keinem neuen Listenpunkt."""
    (a, _), (b, text) = oben.zeilen[-1], unten.zeilen[0]
    einzug = b.x0 - a.x0
    return (
        -0.3 * a.height < b.y0 - a.y1 < 0.5 * a.height
        and (5 < einzug < 45 or (oben.fortgesetzt and abs(einzug) <= 3))
        and text[0] not in "•-–▪◦‣*"
    )


def _texteinheiten(page, kasten, textpage) -> tuple[list[_Text], list[fitz.Rect]]:
    """(eigene, fremde) Textstuecke, die ein Crop nur ganz enthalten darf.

    Liegt ein Absatz ganz im Kasten, bleibt er zusammen. Schneidet der Kasten ihn,
    zaehlt jede Zeile einzeln: der Nutzer hat dann nur einen Teil umrahmt. Eigen ist,
    was mindestens zur Haelfte im Kasten liegt und nicht zur Fusszeile gehoert.
    """
    unten = (page.rect * page.derotation_matrix).y1 * FUSSZEILE
    eigene, fremde = [], []
    for zeilen in textbloecke(textpage):
        ganz = anteil_drin(umhuelle(r for r, _ in zeilen), kasten) >= GANZ_DRIN
        for stueck in [_Text(zeilen)] if ganz else [_Text([z]) for z in zeilen]:
            r = stueck.rect
            if anteil_drin(r, kasten) >= 0.5 and r.y0 < unten:
                eigene.append(stueck)
            else:
                fremde.append(r)

    # Viele Folien liefern jede Zeile als eigenen Block. Ein Satz ist trotzdem eine Einheit.
    absaetze: list[_Text] = []
    for stueck in sorted(eigene, key=lambda s: (s.rect.y0, s.rect.x0)):
        for i, oben in enumerate(absaetze):
            if _setzt_fort(stueck, oben):
                absaetze[i] = _Text(oben.zeilen + stueck.zeilen, len(stueck.zeilen) == 1)
                break
        else:
            absaetze.append(stueck)
    return absaetze, fremde


def _gehoert_zur_grafik(t: _Text, grafik: fitz.Rect) -> bool:
    """Text auf Hoehe der Grafik oder ein kurzes Label direkt darueber oder darunter."""
    r = t.rect
    if min(r.y1, grafik.y1) > max(r.y0, grafik.y0):
        return True
    breite = max(z.width for z, _ in t.zeilen)
    kurz = breite <= 0.4 * grafik.width and grafik.x0 <= (r.x0 + r.x1) / 2 <= grafik.x1
    zeile = t.zeilen[0][0].height
    # "Bemerkung:" unter der Grafik leitet schon den naechsten Absatz ein.
    darunter = r.y0 - grafik.y1 <= 1.2 * zeile and not t.zeilen[-1][1].endswith(":")
    return kurz and (darunter if r.y0 >= grafik.y1 else grafik.y0 - r.y1 <= 1.2 * zeile)


def _ohne(crop: fitz.Rect, fremd: fitz.Rect) -> fitz.Rect:
    """crop an der Seite gekuerzt, an der das Weglassen von fremd am wenigsten kostet."""
    seiten = [
        fitz.Rect(crop.x0, crop.y0, crop.x1, math.floor(fremd.y0)),
        fitz.Rect(crop.x0, math.ceil(fremd.y1), crop.x1, crop.y1),
        fitz.Rect(crop.x0, crop.y0, math.floor(fremd.x0), crop.y1),
        fitz.Rect(math.ceil(fremd.x1), crop.y0, crop.x1, crop.y1),
    ]
    return max(seiten, key=lambda s: 0 if s.is_empty else s.get_area())


def mit_beschriftung(page, kasten, huelle, *, textpage=None, template=frozenset()):
    """Huelle erweitert um y-ueberlappende Beschriftungen — oder None.

    Text im Kasten auf derselben Hoehe wie die Grafik ist ihre Beschriftung, ebenso ein
    kurzes Label direkt darueber oder darunter. Danach werden angeschnittene Nachbarn ganz aufgenommen. Text, der vor allem ausserhalb des
    Kastens liegt, kommt gar nicht ins Bild. So zerschneidet kein Crop eine Zeile.
    """
    if huelle is None:
        return None
    textpage = textpage if textpage is not None else _folientext(page)
    eigene, fremde = _texteinheiten(page, kasten, textpage)
    out = fitz.Rect(_crop_rect(huelle))
    dabei = [t for t in eigene if _gehoert_zur_grafik(t, huelle)]
    drin: list[fitz.Rect] = []
    while dabei:
        for t in dabei:
            drin.append(t.rect)
            out |= _crop_rect(t.rect)
        eigene = [t for t in eigene if t not in dabei]
        dabei = [
            t
            for t in eigene
            if anteil_drin(t.rect, out) > 1 - GANZ_DRIN
            # Ein Pfeil ist zu schmal für die Labels an seinen Enden, erst mit Text passt es.
            or (huelle.width < MIN_LINIE and _gehoert_zur_grafik(t, out))
        ]
    bilder = [fitz.Rect(i["bbox"]) for i in page.get_image_info()]
    bilder = [b for b in bilder if _rkey(b) not in template and anteil_drin(b, kasten) >= FAST_DRIN]
    for r in fremde:
        if anteil_drin(r, out) <= 1 - GANZ_DRIN or any(anteil_drin(r, b) > 0.5 for b in bilder):
            continue
        ohne = _ohne(out, r)
        # Lieber eine Quellenzeile zu viel als ein angeschnittenes Bild oder Label.
        ganz = all(anteil_drin(b, ohne) >= 0.99 for b in bilder + drin)
        out = ohne if ganz else out | _crop_rect(r)
    return None if out == fitz.Rect(_crop_rect(huelle)) else out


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
    teile = grafik_teile(page, template, rect, textpage=textpage)
    huelle = None
    if teile:
        huelle = fitz.Rect(teile[0])
        for r in teile[1:]:
            huelle |= r
        huelle &= rect  # nie ueber den Kasten hinaus croppen
        for r in teile:
            if anteil_drin(r, rect) >= FAST_DRIN:
                huelle |= r & page.rect  # Bild ragt nur knapp ueber den Kasten
    # Bei einer reinen Grafik gibt es keine separate Beschriftung. Text, der
    # innerhalb der Grafik gezeichnet ist, bleibt Teil des normalen Grafik-Crops.
    beschr = mit_beschriftung(page, rect, huelle, textpage=textpage, template=template)
    return txt, teile, huelle, beschr


def _notiztext(an: fitz.Annot) -> str:
    """Gespeicherter Wortlaut, mit den Wortgrenzen, die der Nutzer auf der Seite sieht."""
    text = an.info.get("content") or ""
    if an.type[1] != "FreeText":
        return text
    # Manche PDF-Programme lassen den Zeilenwechsel weg: "in1 satzdefinieren".
    sichtbar = str(an.get_text()).split()
    return " ".join(sichtbar) if "".join(sichtbar) == "".join(text.split()) else text


def _markierte_woerter(an: fitz.Annot, textpage: fitz.TextPage) -> str:
    """Die Wörter unter einem Textmarker, ohne angeschnittene Nachbarn."""
    punkte = an.vertices or []
    flaechen = [fitz.Quad(punkte[i : i + 4]).rect for i in range(0, len(punkte) - 3, 4)]
    zeilen: dict[tuple, list[str]] = {}
    for *box, wort, block, zeile, _ in textpage.extractWORDS():
        r = fitz.Rect(box)
        mitte = (r.y0 + r.y1) / 2
        if any(
            f.y0 <= mitte <= f.y1 and min(r.x1, f.x1) - max(r.x0, f.x0) > 0.5 * r.width
            for f in flaechen
        ):
            zeilen.setdefault((block, zeile), []).append(wort)
    return "\n".join(" ".join(w) for w in zeilen.values())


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
        text = _notiztext(an)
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
            if rolle == "Textmarker":
                txt = _markierte_woerter(an, textpage) or txt
            if text.strip():
                mark["randnotiz"] = text
            mark.update(
                text=re.sub(r"\n{3,}", "\n\n", txt),
                grafik=len(teile),
                crop=_crop_rect(huelle) if huelle else None,
                crop_text=_crop_rect(beschr) if beschr else None,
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
                "grafik": len(grafik_teile(page, template, textpage=textpage)),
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
