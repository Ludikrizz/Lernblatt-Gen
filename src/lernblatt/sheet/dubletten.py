"""Findet Text, der schon in einem Folien-Crop steht und als HTML wiederholt wird.

    lernblatt check "Kurse/<Fach>/output/Lernblatt_<Fach>.html"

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
from typing import TypedDict
from urllib.parse import unquote

import pymupdf

from lernblatt.analysis.extract import tessdata
from lernblatt.paths import cache, fach_von

MIN_FOLGE = 5  # so viele gleiche Wörter in Folge sind kein Zufall mehr
MIN_RASTER = 0.1  # ab diesem Anteil am Crop kann ein Rasterbild eigenen Text tragen
MIN_DRIN = 0.9  # ein weiter angeschnittenes Wort gilt als nicht lesbar
_ABSATZ = {"p", "li", "td", "th", "h1", "h2", "h3", "h4", "div", "ul", "ol", "table", "figure"}
_IGNORIERT = {"style", "script", "math", "svg", "button", "figcaption", "title"}
# Überschriften und Tabellenzellen dürfen heißen wie ein Label im Bild.
_NAMEN = {"td", "th", "h1", "h2", "h3", "h4", "sublabel", "akzent", "etikett"}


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


def merke_crop(bild, pdf, page, rect, schnitte=()):
    """Legt den Nachweis zu einem Crop ab. Außerhalb eines Kursordners passiert nichts.

    `schnitte` sind die Warnungen von `lernblatt crop`. `lernblatt check` nennt sie noch einmal.
    """
    fach = fach_von(bild)
    if fach is None:
        return
    nachweis = {
        "pdf": os.path.basename(pdf),
        "page": page.number + 1,
        "rect": [rect.x0, rect.y0, rect.x1, rect.y1],
        "sha256": _hash(bild),
        "lines": crop_zeilen(page, rect),
        "cuts": list(schnitte),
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


def _tesseract(pfad, daten):
    """Zeilen, die Tesseract im Bild liest."""
    pix = pymupdf.Pixmap(pfad)
    if pix.alpha or pix.n != 3:
        pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.Pixmap(pix, 0) if pix.alpha else pix)
    sprache = "deu+eng" if os.path.exists(os.path.join(daten, "deu.traineddata")) else "eng"
    with pymupdf.open("pdf", pix.pdfocr_tobytes(language=sprache, tessdata=daten)) as doc:
        return [zeile for zeile in str(doc[0].get_text()).splitlines() if zeile.strip()]


def _ocr_zeilen(fach, pfad, pruefsumme):
    """OCR-Zeilen je Bildinhalt, einmal gelesen. None ohne Tesseract."""
    datei = Path(cache(fach, "crops", "ocr", f"{pruefsumme}.json"))
    if datei.is_file():
        return json.loads(datei.read_text(encoding="utf-8"))
    daten = tessdata()
    if not daten:
        return None
    zeilen = _tesseract(pfad, daten)
    datei.write_text(json.dumps(zeilen, ensure_ascii=False), encoding="utf-8")
    return zeilen


def bildtext(ordner, src):
    """Liefert (Zeilen aus dem PDF, Zeilen per OCR, Grund für eine Sichtprüfung)."""
    if src.startswith("data:"):
        return [], [], "nur verlinkte Bilder lassen sich prüfen"
    pfad = os.path.normpath(os.path.join(ordner, unquote(src)))
    fach = fach_von(pfad)
    if not os.path.isfile(pfad):
        return [], [], "Datei fehlt"
    if fach is None:
        return [], [], "liegt nicht in einem Kursordner"
    pruefsumme, zeilen = _hash(pfad), []
    datei = Path(cache(fach, "crops", f"{os.path.basename(pfad)}.json"))
    if datei.is_file():
        nachweis = json.loads(datei.read_text(encoding="utf-8"))
        if nachweis["sha256"] == pruefsumme:
            zeilen = nachweis["lines"]
            if not nachweis["raster"]:
                return zeilen, [], None
    # Rasterbilder, eigene und nachbearbeitete Bilder haben keine vollständige Textebene.
    try:
        gelesen = _ocr_zeilen(fach, pfad, pruefsumme)
    except Exception:  # MuPDF meldet z.B. SVG und defekte Dateien ohne gemeinsamen Typ
        return zeilen, [], "Bildformat nicht lesbar, selbst ansehen"
    if gelesen is None:
        return zeilen, [], "Tesseract fehlt, selbst ansehen"
    return zeilen, gelesen, None if gelesen else "OCR findet keinen Text, selbst ansehen"


class Bericht(TypedDict):
    bilder: int
    per_ocr: int
    doppelt: list[tuple[str, str, str, bool]]  # Bild, Thema, Wortlaut, per OCR gelesen
    offen: list[tuple[str, str]]  # Bild, Grund


def pruefe(html_pfad) -> Bericht:
    parser = _Themen()
    parser.feed(Path(html_pfad).read_text(encoding="utf-8"))
    parser.close()
    ordner = os.path.dirname(os.path.abspath(html_pfad))
    bericht: Bericht = {"bilder": 0, "per_ocr": 0, "doppelt": [], "offen": []}
    for thema in parser.themen:
        for src in thema["bilder"]:
            eingebettet = src.startswith("data:")
            name = "eingebettetes Bild" if eingebettet else unquote(os.path.basename(src))
            zeilen, gelesen, grund = bildtext(ordner, src)
            bericht["bilder"] += 1
            bericht["per_ocr"] += bool(gelesen)
            if grund:
                bericht["offen"].append((name, grund))
            for art, text in thema["texte"]:
                fund = _wiederholung(art, text, zeilen)
                per_ocr = not fund
                if fund := fund or _wiederholung(art, text, gelesen):
                    bericht["doppelt"].append((name, thema["titel"], fund, per_ocr))
    return bericht


def main(html_pfad):
    b = pruefe(html_pfad)
    verglichen = f"{b['bilder'] - len(b['offen'])} von {b['bilder']} Bildern"
    print(f"Text mit {verglichen} verglichen, davon {b['per_ocr']} per OCR.")
    for bild, thema, wortlaut, per_ocr in b["doppelt"]:
        zusatz = " (per OCR gelesen)" if per_ocr else ""
        print(f"  DOPPELT   {bild} · {thema}: „{wortlaut}“{zusatz}")
    for bild, grund in b["offen"]:
        print(f"  UNGEPRÜFT {bild}: {grund}")
    if b["doppelt"]:
        print("Nur streichen, wenn der Text im Bild gut lesbar ist und nichts Neues erklärt.")
