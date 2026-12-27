"""Findet Sätze im Lernblatt, die nicht aus den Folien stammen.

    lernblatt check "Kurse/<Fach>/output/Lernblatt_<Fach>.html"

Die Folien sind die einzige Quelle des Lernblatts. Eigener oder recherchierter Text darf
nur in einem Kasten `ergaenzt()` stehen, und den verlangt ein Textmarker oder eine Notiz.
`GEÄNDERT` heißt: Der Satz steht auf einer Folie, aber mit anderer Zahl oder Verneinung.
Der Vergleich nutzt die Textebene der Folien-PDFs. Text aus Bildern kennt er nicht.
"""

import html
import re
from difflib import SequenceMatcher
from html.parser import HTMLParser
from itertools import pairwise
from pathlib import Path

import pymupdf

from lernblatt.paths import fach_von, pdfs

MIN_WORTE = 4  # kürzere Zeilen sind Labels, kein eigener Satz
MIN_FOLGE = 3  # so viele gleiche Wörter in Folge gelten als übernommen
MIN_ANTEIL = 0.7  # ab diesem Anteil übernommener Wörter ist der Satz Folientext
# Ein Satz mit diesen Abweichungen bleibt fast gleich und sagt etwas anderes.
_NEIN = re.compile(r"nicht|nie|niemals|kein(e|er|es|en|em)?|not|no|never|without|ohne")
_ABSATZ = {"p", "li", "td", "th", "h1", "h2", "h3", "div", "table", "figure"}
_STUMM = {"style", "script", "math", "svg", "button", "figcaption", "title", "nav"}


_TRENNUNG = re.compile(r"(?<=\w)-\s*\n\s*(?=[a-zäöü])")


def _woerter(text):
    # Silbentrennung am Zeilenende der Folie ("Kunden-\nservice") gehoert zu einem Wort.
    text = _TRENNUNG.sub("", text).casefold()
    # Formelzeichen wie x₁ oder h t trennt die PDF anders als das HTML. Zahlen bleiben.
    return [w for w in re.findall(r"\w+", text) if len(w) > 2 or w.isdecimal()]


def _folien(fach):
    """Wörter je Folienseite."""
    seiten = []
    for prefix, _, pfad in pdfs(fach):
        if prefix == "VL":
            with pymupdf.open(pfad) as doc:
                for s in doc.pages():
                    for text in (str(s.get_text(sort=True)), str(s.get_text())):
                        seiten.append(tuple(_woerter(text)))
                        # "knowledge-\nsharing" kann auch ein echter Bindestrich sein.
                        if _TRENNUNG.search(text):
                            seiten.append(tuple(_woerter(_TRENNUNG.sub("- ", text))))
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


def _vergleich(worte, seiten):
    """(größter Anteil von `worte` auf einer Folie, geänderte Zahlen und Verneinungen).

    Die Änderungen sind leer, sobald eine der passenden Folien den Satz unverändert enthält.
    """
    folgen = {tuple(worte[i : i + MIN_FOLGE]) for i in range(len(worte) - MIN_FOLGE + 1)}
    bester, geaendert = 0.0, None
    for seite in seiten:
        if not any(seite[i : i + MIN_FOLGE] in folgen for i in range(len(seite))):
            continue
        bloecke = SequenceMatcher(None, worte, seite, False).get_matching_blocks()
        treffer = [b for b in bloecke if b.size >= MIN_FOLGE]
        anteil = sum(b.size for b in treffer) / len(worte)
        bester = max(bester, anteil)
        if anteil < MIN_ANTEIL:
            continue
        neu = [w for w in worte if (w.isdecimal() or _NEIN.fullmatch(w)) and w not in seite]
        for x, y in pairwise(treffer):
            # Nur kurze Lücken: Ein ausgelassener Stichpunkt dazwischen ist erlaubt.
            luecke = seite[x.b + x.size : y.b]
            if len(luecke) <= 2:
                ersatz = worte[x.a + x.size : y.a]
                neu += [f"ohne {w}" for w in luecke if _NEIN.fullmatch(w) and w not in ersatz]
        if geaendert is None or len(neu) < len(geaendert):
            geaendert = neu
    return bester, geaendert or []


def _labels(fach):
    """[(Label, Text danach)] je Folienzeile „Label: Text“, beides als Wörter."""
    zeilen = []
    for prefix, _, pfad in pdfs(fach):
        if prefix == "VL":
            with pymupdf.open(pfad) as doc:
                for seite in doc.pages():
                    for zeile in str(seite.get_text(sort=True)).splitlines():
                        if m := re.match(r"\W*([^:]{3,60}):\s+(\S.*)", zeile):
                            zeilen.append((_woerter(m[1]), _woerter(m[2])))
    return zeilen


def falsche_begriffe(html_pfad):
    """[(Begriff, Label der Folie)] für Definitionen, die auf der Folie zu etwas anderem gehören."""
    if (fach := fach_von(html_pfad)) is None:
        return []
    doc = Path(html_pfad).read_text(encoding="utf-8")
    labels, funde = _labels(fach), []
    for begriff, definition in re.findall(
        r'<li><b>((?:(?!</li>).)*?)</b><span class="def">(.*?)</span></li>', doc, re.S
    ):
        begriff, definition = (
            html.unescape(re.sub(r"<[^>]+>", "", t)) for t in (begriff, definition)
        )
        anfang = _woerter(definition)[:MIN_WORTE]
        if len(anfang) < MIN_FOLGE:
            continue
        treffer = [label for label, text in labels if label and text[: len(anfang)] == anfang]
        if treffer and not any(set(label) & set(_woerter(begriff)) for label in treffer):
            funde.append((begriff, " ".join(treffer[0])))
    return funde


def pruefe(html_pfad):
    """[(Thema, Satz, Änderungen)] für Text, der nicht oder nur verändert auf einer Folie steht.

    Ohne Änderungen ist der ganze Satz eigener Text.
    """
    fach = fach_von(html_pfad)
    if fach is None or not (seiten := _folien(fach)):
        return None
    parser = _Absaetze()
    parser.feed(Path(html_pfad).read_text(encoding="utf-8"))
    parser.close()
    funde = []
    for thema, text in parser.funde:
        if len(worte := _woerter(text)) < MIN_WORTE:
            continue
        anteil, geaendert = _vergleich(worte, seiten)
        if anteil < MIN_ANTEIL or geaendert:
            funde.append((thema, text, geaendert if anteil >= MIN_ANTEIL else []))
    return funde


def main(html_pfad):
    funde = pruefe(html_pfad)
    if funde is None:
        print("Herkunft nicht geprüft: Das Blatt liegt in keinem Kursordner mit Folien.")
        return
    for thema, satz, geaendert in funde:
        if geaendert:
            print(f"  GEÄNDERT  {thema}: „{satz}“ (Folie anders: {', '.join(geaendert)})")
        else:
            print(f"  EIGENTEXT {thema}: „{satz}“")
    for begriff, label in falsche_begriffe(html_pfad):
        print(f"  GEÄNDERT  „{begriff}“: Die Definition gehört auf der Folie zu „{label}“")
    print(f"{len(funde)} Texte stehen nicht so auf den Folien.")
    if funde:
        print("Durch den Wortlaut der Folie ersetzen oder streichen. Ein Textmarker oder eine")
        print("Notiz verlangt mehr? Dann mit Websuche belegen und in ergaenzt() setzen.")
