"""Findet Markierungen, die nicht im Lernblatt angekommen sind.

    lernblatt check "data/<Fach>/output/Lernblatt_<Fach>.html"

Je Kasten sucht die Prüfung jede Folienzeile im Text oder im Bild des Lernblatts, je
Textmarker und Notiz den Einbauort, den `lb.auftrag("<Deck> p<Seite> <Kennung>")` nennt.
Der Weg jedes markierten Worts zu Abschnitt und Bild steht danach privat unter
work/cache/spur.json. Quelle der Markierungen ist der Seitenindex von `lernblatt extract`.
"""

import hashlib
import html
import json
import os
import re
import unicodedata
from collections import Counter
from pathlib import Path
from typing import TypedDict
from urllib.parse import unquote

import pymupdf

from lernblatt.paths import cache, fach_von, pdfs
from lernblatt.sheet.dubletten import bildtext

MIN_BILD = 0.5  # so viel der markierten Grafik muss ein Crop zeigen
_KOPF = re.compile(r'(?=<h[23][^>]* id="[^"]+")')
_UNSICHTBAR = re.compile(r"<(style|script|svg)\b.*?</\1>", re.S)
_TAG = re.compile(r"<[^>]+>")
_IM_WORT = re.compile(r"</?(?:b|i|u|em|strong|sub|sup|mark|a)\b[^>]*>")


class Luecke(TypedDict):
    ort: str  # "<Deck> p<Seite> <Kennung>"
    grund: str
    ganz: bool  # nichts von der Markierung steht im Blatt


def _woerter(text):
    # Einzelne Formelbuchstaben setzt das HTML anders als die PDF. Zahlen bleiben.
    # NFKC macht aus der Fußnote "Systems¹⁾" ein "Systems1)". Beides ist kein eigenes Wort.
    text = re.sub(r"(?<=[^\W\d_]{3})\d\)", "", unicodedata.normalize("NFKC", text)).casefold()
    return [w for w in re.findall(r"[^\W_]+", text) if len(w) > 2 or w.isdecimal()]


def _satz(woerter):
    return f" {' '.join(woerter)} "


def _abschnitte(html_pfad):
    """[{id, text, bilder}] je Überschrift, `bilder` als (Name, Text im Bild)."""
    doc = _UNSICHTBAR.sub(" ", Path(html_pfad).read_text(encoding="utf-8"))
    ordner = os.path.dirname(os.path.abspath(html_pfad))
    abschnitte = []
    for teil in _KOPF.split(doc)[1:]:
        text = html.unescape(_TAG.sub(" ", _IM_WORT.sub("", teil)))
        bilder = []
        for src in re.findall(r'<img[^>]* src="([^"]+)"', teil):
            src = html.unescape(src)
            zeilen, gelesen, _ = bildtext(ordner, src)
            name = unquote(os.path.basename(src))
            bilder.append((name, _satz(_woerter(" ".join([*zeilen, *gelesen])))))
        bloecke = {_satz(_woerter(html.unescape(b))) for b in _TAG.split(_IM_WORT.sub("", teil))}
        kennung = teil.split(' id="', 1)[1].split('"', 1)[0]
        abschnitte.append(
            {"id": kennung, "text": _satz(_woerter(text)), "bilder": bilder, "bloecke": bloecke}
        )
    return abschnitte


def _zeilen(spans):
    """[(Span-IDs, [Lesarten als Wörter])] je sichtbarer Zeile.

    Getrennte Wörter gehören zur ersten Zeile. "knowledge-/sharing" kann eine Trennung oder
    ein echter Bindestrich sein, dann gibt es zwei Lesarten.
    """
    zeilen = []
    for span in spans:
        x0, y0, _, y1 = span["rect"]
        if (
            zeilen
            and x0 >= zeilen[-1][-1]["rect"][0]
            and y0 < zeilen[-1][-1]["rect"][3] - ((y1 - y0) / 2)
            # Eine breite Lücke trennt Spalten oder den Text vom Label einer Grafik daneben.
            and x0 - zeilen[-1][-1]["rect"][2] < 3 * (y1 - y0)
        ):
            zeilen[-1].append(span)
        else:
            zeilen.append([span])
    out, rest = [], ""
    for nr, zeile in enumerate(zeilen):
        texte = [s["text"] for s in zeile]
        if rest:
            texte = texte[1:]
        folgt = zeilen[nr + 1][0]["text"] if nr + 1 < len(zeilen) else ""
        rest, lesarten = "", []
        if texte and re.search(r"\w-$", texte[-1]) and folgt[:1].islower():
            rest = texte[-1]
            lesarten = [_woerter(" ".join([*texte, folgt]))]
            texte[-1] = rest[:-1] + folgt
        out.append(([s["id"] for s in zeile], [_woerter(" ".join(texte)), *lesarten]))
    return [(ids, lesarten) for ids, lesarten in out if lesarten[0]]


def _fundort(worte, abschnitt, frei=False, label=False):
    """'text', 'bild:<Name>' oder None. `frei` erlaubt eine andere Reihenfolge der Wörter.

    Ein `label` aus der Grafik zählt nur im Bild oder als eigener Eintrag. Dass sein Wort
    in einem Satz vorkommt, ersetzt es nicht.
    """
    if label:
        im_bild = [f"bild:{name}" for name, inhalt in abschnitt["bilder"] if _satz(worte) in inhalt]
        eigen = "text" if _satz(worte) in abschnitt["bloecke"] else None
        return im_bild[0] if im_bild else eigen
    for ort, text in [("text", abschnitt["text"])] + [
        (f"bild:{name}", inhalt) for name, inhalt in abschnitt["bilder"]
    ]:
        if _satz(worte) in text or (frei and set(worte) <= set(text.split())):
            return ort
    return None


def _bild_gezeigt(fach, pdf, seite, mark, abschnitte):
    """(Abschnitt, Bildname) des Crops, der die markierte Grafik zeigt."""
    soll = pymupdf.Rect(mark["crop"] or mark["rect"])
    for abschnitt in abschnitte:
        for name, _ in abschnitt["bilder"]:
            datei = Path(cache(fach, "crops", f"{name}.json"))
            if not datei.is_file():
                continue
            crop = json.loads(datei.read_text(encoding="utf-8"))
            if (crop["pdf"], crop["page"]) != (pdf, seite):
                continue
            if (pymupdf.Rect(crop["rect"]) & soll).get_area() >= MIN_BILD * soll.get_area():
                return abschnitt["id"], name
    return None


def _kasten(fach, pdf, seite, mark, spans, abschnitte):
    """(Spur, Gründe, ganz) für einen Inhaltskasten."""
    grafik = pymupdf.Rect(mark["crop"]) if mark["crop"] else pymupdf.Rect()
    zeilen = [
        (
            ids,
            arten,
            all(pymupdf.Rect(spans[i]["rect"]) in grafik for i in ids) and len(arten[0]) < 3,
        )
        for ids, arten in _zeilen([spans[i] for i in mark["span_ids"]])
    ]

    def ort_in(abschnitt, arten, label, frei=False):
        return next((o for w in arten if (o := _fundort(w, abschnitt, frei, label))), None)

    treffer = Counter(
        a["id"] for _, arten, label in zeilen for a in abschnitte if ort_in(a, arten, label)
    )
    haupt = treffer.most_common(1)[0][0] if treffer else None
    # Der Abschnitt mit den meisten Zeilen gilt. Erst danach zählen die anderen.
    sortiert = sorted(abschnitte, key=lambda a: a["id"] != haupt)
    woerter, fehlt = {}, []
    for ids, arten, label in zeilen:
        for abschnitt in sortiert:
            if ort := ort_in(abschnitt, arten, label, frei=abschnitt["id"] == haupt):
                woerter |= dict.fromkeys(ids, [abschnitt["id"], ort])
                break
        else:
            woerter |= dict.fromkeys(ids, None)
            fehlt.append(" ".join(spans[i]["text"] for i in ids))
    gruende = []
    if fehlt:
        gruende.append(f"{len(fehlt)} von {len(zeilen)} Zeilen fehlen: „{fehlt[0][:70]}“")
    bild = _bild_gezeigt(fach, pdf, seite, mark, abschnitte) if mark["grafik"] else None
    if mark["grafik"] and not bild:
        gruende.append("Grafik fehlt")
    ganz = len(fehlt) == len(zeilen) and not bild
    return (
        {"abschnitt": haupt or (bild and bild[0]), "bild": bild, "woerter": woerter},
        gruende,
        ganz,
    )


def _ist_kurz(html_pfad):
    return Path(html_pfad).stem.endswith("_kurz")


def pruefe(html_pfad) -> tuple[Counter, list[Luecke], list[str]] | None:
    """(Zählung, Lücken, Hinweise), None ohne Markierungen oder außerhalb eines Kurses."""
    fach = fach_von(html_pfad)
    if fach is None:
        return None
    abschnitte = None
    auftraege_pfad = Path(cache(fach, "auftraege.json"))
    auftraege = (
        json.loads(auftraege_pfad.read_text(encoding="utf-8")) if auftraege_pfad.is_file() else {}
    )
    gruende_pfad = Path(cache(fach, "weggelassen.json"))
    begruendet = (
        json.loads(gruende_pfad.read_text(encoding="utf-8")) if gruende_pfad.is_file() else {}
    )
    zahl, luecken, hinweise, spur, bekannt = Counter(), [], [], {}, set()
    for prefix, name, pfad in pdfs(fach):
        stamm = os.path.splitext(name)[0]
        datei = Path(cache(fach, "regions", f"{prefix}_{stamm}.json"))
        if prefix != "VL":
            continue
        if not datei.is_file():
            hinweise.append(f"{name}: kein Seitenindex, lernblatt extract ausführen")
            continue
        index = json.loads(datei.read_text(encoding="utf-8"))
        if index["revision"] != hashlib.sha256(Path(pfad).read_bytes()).hexdigest():
            hinweise.append(f"{name}: Seitenindex veraltet, lernblatt extract ausführen")
        for page in index["pages"]:
            spans = {s["id"]: s for s in page["spans"]}
            for mark in page["marks"]:
                abschnitte = _abschnitte(html_pfad) if abschnitte is None else abschnitte
                ort = f"{stamm} p{page['page']} {mark['id']}"
                rolle = mark["rolle"]
                zahl[rolle] += 1
                bekannt.add(ort)
                if rolle == "Kasten":
                    eintrag, gruende, ganz = _kasten(
                        fach, name, page["page"], mark, spans, abschnitte
                    )
                else:
                    ziel = auftraege.get(ort)
                    da = ziel in {a["id"] for a in abschnitte}
                    eintrag = {"abschnitt": ziel if da else None}
                    text = " ".join(mark["text"].split())
                    gruende = [] if da else [f"{rolle} ohne lb.auftrag(): „{text[:70]}“"]
                    ganz = not da
                spur[ort] = {"rolle": rolle, **eintrag}
                if gruende and rolle == "Kasten" and ort in begruendet:
                    spur[ort]["weggelassen"] = begruendet[ort]
                    zahl["begründet"] += 1
                elif gruende:
                    luecken.append({"ort": ort, "grund": ", ".join(gruende), "ganz": ganz})
                else:
                    zahl[f"{rolle} ok"] += 1
    if not zahl:
        return None if not hinweise else (zahl, luecken, hinweise)
    hinweise += [
        f"lb.auftrag({ort!r}) trifft keine Markierung" for ort in auftraege if ort not in bekannt
    ]
    hinweise += [
        f"lb.weggelassen({ort!r}) ist überflüssig, im Blatt fehlt nichts davon"
        for ort in begruendet
        if "weggelassen" not in spur.get(ort, {}) and not _ist_kurz(html_pfad)
    ]
    if not _ist_kurz(html_pfad):  # dort fehlen Stichpunkte mit Absicht
        Path(cache(fach, "spur.json")).write_text(
            json.dumps(spur, ensure_ascii=False, indent=1), encoding="utf-8"
        )
    return zahl, luecken, hinweise


def main(html_pfad):
    if (ergebnis := pruefe(html_pfad)) is None:
        return
    zahl, luecken, hinweise = ergebnis
    kurz = _ist_kurz(html_pfad)
    for hinweis in hinweise:
        print(f"  WARN      {hinweis}")
    for luecke in luecken:
        # `kurz` darf Stichpunkte weglassen, aber keine ganze Markierung.
        if luecke["ganz"] or not kurz:
            print(f"  FEHLT     {luecke['ort']}: {luecke['grund']}")
    teile = [
        f"{zahl[f'{r} ok']} von {zahl[r]} {r}" for r in ("Kasten", "Textmarker", "Notiz") if zahl[r]
    ]
    print(f"Markierungen vollständig im Blatt: {', '.join(teile) or 'keine geprüft'}.")
    if zahl["begründet"]:
        print(f"{zahl['begründet']} Kästen fehlen teilweise mit Grund im Build-Skript.")
