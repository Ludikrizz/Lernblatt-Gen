"""Findet Sätze im Lernblatt, die nicht aus den Folien stammen.

    lernblatt check "data/<Fach>/output/Lernblatt_<Fach>.html"

Die Folien sind die einzige Quelle des Lernblatts. Eigener oder recherchierter Text darf
nur in einem Kasten `ergaenzt()` stehen, und den verlangt ein Textmarker oder eine Notiz.
Der Vergleich nutzt die Textebene der Folien-PDFs. Text aus Bildern kennt er nicht.
"""

import re
from difflib import SequenceMatcher
from html.parser import HTMLParser
from pathlib import Path

import pymupdf

from lernblatt.paths import fach_von, pdfs

MIN_WORTE = 4  # kürzere Zeilen sind Labels, kein eigener Satz
MIN_FOLGE = 3  # so viele gleiche Wörter in Folge gelten als übernommen
MIN_ANTEIL = 0.7  # ab diesem Anteil übernommener Wörter ist der Satz Folientext
_ABSATZ = {"p", "li", "td", "th", "h1", "h2", "h3", "div", "table", "figure"}
_STUMM = {"style", "script", "math", "svg", "button", "figcaption", "title", "nav"}


def _woerter(text):
    # Silbentrennung am Zeilenende der Folie ("Kunden-\nservice") gehoert zu einem Wort.
    text = re.sub(r"(?<=\w)-\s*\n\s*(?=[a-zäöü])", "", text).casefold()
    # Formelzeichen wie x₁ oder h t trennt die PDF anders als das HTML. Zahlen bleiben.
    return [w for w in re.findall(r"\w+", text) if len(w) > 2 or w.isdecimal()]


def _folien(fach):
    """Wörter je Folienseite."""
    seiten = []
    for prefix, _, pfad in pdfs(fach):
        if prefix == "VL":
            with pymupdf.open(pfad) as doc:
                seiten += [tuple(_woerter(str(s.get_text(sort=True)))) for s in doc.pages()]
                seiten += [tuple(_woerter(str(s.get_text()))) for s in doc.pages()]
    return [s for s in seiten if s]


class _Absaetze(HTMLParser):
    """[(Thema, Text)] ohne Formeln, Bedienung und `ergaenzt()`-Kästen."""

    def __init__(self):
        super().__init__()
        self.funde, self._thema, self._puffer = [], "", []
        self._stumm = 0
        self._divs = []  # je offenem <div>, ob es ein Ergänzt-Kasten ist

    def _ende(self, tag=""):
        text = " ".join("".join(self._puffer).split())
        self._puffer = []
        if tag in {"h2", "h3"}:
            self._thema = text
        elif text and not any(self._divs):
            self.funde.append((self._thema, text))

    def handle_starttag(self, tag, attrs):
        if tag in _STUMM:
            self._stumm += 1
        elif tag in _ABSATZ:
            self._ende()
            if tag == "div":
                self._divs.append("ergaenzt" in (dict(attrs).get("class") or "").split())
        elif tag in {"br", "span"}:
            self._puffer.append(" ")

    def handle_endtag(self, tag):
        if tag in _STUMM:
            self._stumm = max(0, self._stumm - 1)
        elif tag in _ABSATZ:
            self._ende(tag)
            if tag == "div" and self._divs:
                self._divs.pop()

    def handle_data(self, data):
        if not self._stumm:
            self._puffer.append(data)


def _anteil(worte, seiten):
    """Größter Anteil von `worte`, der auf einer Folie in Folgen vorkommt."""
    folgen = {tuple(worte[i : i + MIN_FOLGE]) for i in range(len(worte) - MIN_FOLGE + 1)}
    bester = 0.0
    for seite in seiten:
        if not any(seite[i : i + MIN_FOLGE] in folgen for i in range(len(seite))):
            continue
        bloecke = SequenceMatcher(None, worte, seite, False).get_matching_blocks()
        bester = max(bester, sum(b.size for b in bloecke if b.size >= MIN_FOLGE) / len(worte))
    return bester


def pruefe(html_pfad):
    """[(Thema, Satz)] für jeden Text, der weder Folientext noch ergänzt ist."""
    fach = fach_von(html_pfad)
    if fach is None or not (seiten := _folien(fach)):
        return None
    parser = _Absaetze()
    parser.feed(Path(html_pfad).read_text(encoding="utf-8"))
    parser.close()
    return [
        (thema, text)
        for thema, text in parser.funde
        if len(worte := _woerter(text)) >= MIN_WORTE and _anteil(worte, seiten) < MIN_ANTEIL
    ]


def main(html_pfad):
    funde = pruefe(html_pfad)
    if funde is None:
        print("Herkunft nicht geprüft: Das Blatt liegt in keinem Kursordner mit Folien.")
        return
    for thema, satz in funde:
        print(f"  EIGENTEXT {thema}: „{satz}“")
    print(f"{len(funde)} Texte stehen nicht auf den Folien.")
    if funde:
        print("Durch den Wortlaut der Folie ersetzen oder streichen. Ein Textmarker oder eine")
        print("Notiz verlangt mehr? Dann mit Websuche belegen und in ergaenzt() setzen.")
