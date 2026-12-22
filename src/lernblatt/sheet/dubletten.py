"""Findet Text, der schon in einem Folien-Crop steht und als HTML wiederholt wird.

    lernblatt check "data/<Fach>/output/Lernblatt_<Fach>.html"

`lernblatt crop` merkt sich je Bild die lesbaren Folienwörter unter work/cache/crops/.
Diese Nachweise sind privat und kommen nie ins Lernblatt. Verglichen wird nur innerhalb
eines Themas. Der Vergleich ändert nichts, denn eine Wiederholung kann gewollt sein.
"""

import hashlib
import json
import os
import re
from difflib import SequenceMatcher
from html.parser import HTMLParser
from itertools import groupby
from pathlib import Path
from urllib.parse import unquote

import pymupdf

from lernblatt.paths import cache, fach_von

MIN_FOLGE = 5  # so viele gleiche Wörter in Folge sind kein Zufall mehr
MIN_RASTER = 0.1  # ab diesem Anteil am Crop kann ein Rasterbild eigenen Text tragen
MIN_DRIN = 0.9  # ein weiter angeschnittenes Wort gilt als nicht lesbar
_ABSATZ = {"p", "li", "td", "th", "h1", "h2", "h3", "h4", "div", "ul", "ol", "table", "figure"}
_IGNORIERT = {"style", "script", "math", "svg", "button", "figcaption", "title"}
# Überschriften und Tabellenzellen dürfen heißen wie ein Label im Bild.
_NAMEN = {"td", "th", "h1", "h2", "h3", "h4", "sublabel", "akzent"}


def _woerter(text):
    return re.findall(r"\w+", text.casefold())


def _hash(pfad):
    return hashlib.sha256(Path(pfad).read_bytes()).hexdigest()


def crop_zeilen(page, rect):
    """Folienzeilen, die im Ausschnitt ganz zu sehen sind, ohne PDF-Markierungen."""
    liste = page.get_displaylist(annots=False)
    textpage = pymupdf.TextPage(liste.get_textpage(pymupdf.TEXTFLAGS_WORDS))
    zeilen = []
    for _, gruppe in groupby(textpage.extractWORDS(), key=lambda w: w[5:7]):
        drin = [
            w[4]
            for w in gruppe
            if (box := pymupdf.Rect(w[:4])).get_area()
            and (box & rect).get_area() >= MIN_DRIN * box.get_area()
        ]
        if drin:
            zeilen.append(" ".join(drin))
    return zeilen


def merke_crop(bild, pdf, page, rect):
    """Legt den Nachweis zu einem Crop ab. Außerhalb eines Kursordners passiert nichts."""
    fach = fach_von(bild)
    if fach is None:
        return
    nachweis = {
        "pdf": os.path.basename(pdf),
        "page": page.number + 1,
        "rect": [rect.x0, rect.y0, rect.x1, rect.y1],
        "sha256": _hash(bild),
        "lines": crop_zeilen(page, rect),
        "raster": any(
            (pymupdf.Rect(i["bbox"]) & rect).get_area() >= MIN_RASTER * rect.get_area()
            for i in page.get_image_info()
        ),
    }
    ziel = cache(fach, "crops", f"{os.path.basename(bild)}.json")
    Path(ziel).write_text(json.dumps(nachweis, ensure_ascii=False), encoding="utf-8")


class _Themen(HTMLParser):
    """Zerlegt ein Lernblatt in Themen mit ihren Bildern und Textabsätzen."""

    def __init__(self):
        super().__init__()
        self.themen = [{"titel": "", "bilder": [], "texte": []}]
        self._puffer, self._art, self._stumm = [], "", 0

    def _absatz(self):
        text = " ".join("".join(self._puffer).split())
        self._puffer = []
        if text:
            self.themen[-1]["texte"].append((self._art, text))
            if self._art in {"h2", "h3"}:
                self.themen[-1]["titel"] = text

    def handle_starttag(self, tag, attrs):
        werte = dict(attrs)
        if tag in _IGNORIERT:
            self._stumm += 1
        elif tag == "img":
            self.themen[-1]["bilder"].append(werte.get("src") or "")
        elif tag in _ABSATZ:
            self._absatz()
            if tag in {"h2", "h3"}:
                self.themen.append({"titel": "", "bilder": [], "texte": []})
            klasse = werte.get("class") or ""
            self._art = klasse if klasse in _NAMEN else tag
        elif tag in {"span", "br"}:
            self._puffer.append(" ")

    def handle_endtag(self, tag):
        if tag in _IGNORIERT:
            self._stumm = max(0, self._stumm - 1)
        elif tag in _ABSATZ:
            self._absatz()

    def handle_data(self, data):
        if not self._stumm:
            self._puffer.append(data)


def _wiederholung(art, text, zeilen):
    """Der wiederholte Wortlaut aus dem Bild, sonst None."""
    absatz = _woerter(text)
    if art not in _NAMEN and any(len(w) > 2 and not w.isdigit() for w in absatz):
        for zeile in zeilen:
            if _woerter(zeile) == absatz:
                return zeile
    # Folge: (Wort in Vergleichsform, Wort wie auf der Folie)
    folge = [(w.casefold(), w) for zeile in zeilen for w in re.findall(r"\w+", zeile)]
    treffer = SequenceMatcher(None, absatz, [w for w, _ in folge], False).find_longest_match()
    if treffer.size < MIN_FOLGE:
        return None
    return " ".join(w for _, w in folge[treffer.b : treffer.b + treffer.size])


def _nachweis(ordner, src):
    """Nachweis eines verlinkten Bilds, None ohne aktuellen Stand."""
    pfad = os.path.normpath(os.path.join(ordner, unquote(src)))
    fach = fach_von(pfad)
    if src.startswith("data:") or fach is None or not os.path.isfile(pfad):
        return None
    datei = Path(cache(fach, "crops", f"{os.path.basename(pfad)}.json"))
    if not datei.is_file():
        return None
    nachweis = json.loads(datei.read_text(encoding="utf-8"))
    return nachweis if nachweis["sha256"] == _hash(pfad) else None


def pruefe(html_pfad):
    """Liefert ([(Bild, Thema, Wortlaut)], [(Bild, Grund, warum ungeprüft)], Anzahl Bilder)."""
    parser = _Themen()
    parser.feed(Path(html_pfad).read_text(encoding="utf-8"))
    parser.close()
    ordner = os.path.dirname(os.path.abspath(html_pfad))
    doppelt, offen, anzahl = [], [], 0
    for thema in parser.themen:
        for src in thema["bilder"]:
            anzahl += 1
            eingebettet = src.startswith("data:")
            name = "eingebettetes Bild" if eingebettet else unquote(os.path.basename(src))
            nachweis = _nachweis(ordner, src)
            if nachweis is None:
                offen.append((name, "kein aktueller Nachweis von lernblatt crop"))
                continue
            if nachweis["raster"]:
                offen.append((name, "Text im Rasterbild ist nicht lesbar, selbst ansehen"))
            for art, text in thema["texte"]:
                if fund := _wiederholung(art, text, nachweis["lines"]):
                    doppelt.append((name, thema["titel"], fund))
    return doppelt, offen, anzahl


def main(html_pfad):
    doppelt, offen, anzahl = pruefe(html_pfad)
    print(f"Text mit {anzahl - len(offen)} von {anzahl} Bildern vollständig verglichen.")
    for bild, thema, wortlaut in doppelt:
        print(f"  DOPPELT   {bild} · {thema}: „{wortlaut}“")
    for bild, grund in offen:
        print(f"  UNGEPRÜFT {bild}: {grund}")
    if doppelt:
        print("Nur streichen, wenn der Text im Bild gut lesbar ist und nichts Neues erklärt.")
