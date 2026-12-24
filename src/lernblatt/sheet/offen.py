"""Findet Überschriften, Labels und Sätze im Lernblatt, denen ihre Fortsetzung fehlt.

    lernblatt check "data/<Fach>/output/Lernblatt_<Fach>.html"

Das passiert vor allem in `kurz`, wenn eine Unterliste oder ein Bild wegfällt, aber der
Satz davor („Vorteile:“, „in Abhängigkeit von“) stehen bleibt.
"""

import re
from html.parser import HTMLParser
from pathlib import Path

_BILD = {"img", "svg"}
_INHALT = {*_BILD, "math", "td", "pre"}
_STUMM = {"style", "script", "nav", "button", "title"}
# Ohne „auf“, „zu“ und andere Wörter, mit denen ein deutscher Satz enden kann.
_BRICHT_AB = re.compile(r"\b(?:von|für|als|in|im|zur|zum|bedeutet|of|for|with|by)$")
_KUENDIGT_AN = re.compile(
    r"\bfolgende[mnrs]? (?:\w+ )?(?:Formel|Gleichung|Tabelle|Abbildung|Grafik|Diagramm)", re.I
)


class _Bloecke(HTMLParser):
    """[[Art, Text, Listentiefe]] in Lesereihenfolge.

    Art ist h2, h3, label, text, bild, inhalt oder ende.
    """

    def __init__(self):
        super().__init__()
        self.bloecke = []
        self._stumm = self._tiefe = 0

    def _neu(self, art, text=""):
        self.bloecke.append([art, text, self._tiefe])

    def handle_starttag(self, tag, attrs):
        klasse = (dict(attrs).get("class") or "").split()
        if tag in _STUMM:
            self._stumm += 1
        elif tag == "ul":
            self._tiefe += 1
        elif tag in {"h2", "h3"}:
            self._neu(tag)
        elif tag == "p" and "etikett" in klasse:
            self._neu("etikett")
        elif tag == "p" and "sublabel" in klasse:
            self._neu("label")
        elif tag in {"p", "li"}:
            self._neu("text")
        elif tag in _INHALT:
            self._neu("bild" if tag in _BILD else "inhalt")

    def handle_endtag(self, tag):
        if tag in _STUMM:
            self._stumm = max(0, self._stumm - 1)
        elif tag == "ul":
            self._tiefe -= 1
        elif tag in {"p", "li", "h2", "h3"}:
            self._neu("ende")

    def handle_data(self, data):
        if self.bloecke and not self._stumm:
            self.bloecke[-1][1] += data


def _lies(html_pfad):
    parser = _Bloecke()
    parser.feed(Path(html_pfad).read_text(encoding="utf-8").split("<h1>", 1)[-1])
    parser.close()
    return [
        (art, " ".join(text.split()), tiefe)
        for art, text, tiefe in parser.bloecke
        if art not in {"etikett", "ende"} and (text.strip() or art in {"bild", "inhalt"})
    ]


def _bild_labels(bloecke):
    """Labels, auf die direkt ein Bild folgt."""
    return {
        text
        for (art, text, _), (danach, *_) in zip(bloecke, bloecke[1:], strict=False)
        if art == "label" and danach == "bild"
    }


def pruefe(html_pfad):
    """[(Thema, Text, Grund)] je Überschrift, Label oder Satz ohne Fortsetzung."""
    pfad = Path(html_pfad)
    bloecke = _lies(pfad)
    lang = pfad.with_stem(pfad.stem.removesuffix("_kurz"))
    ohne_bild = set()
    if lang != pfad and lang.is_file():
        ohne_bild = _bild_labels(_lies(lang)) - _bild_labels(bloecke)
    funde, thema = [], ""
    for (art, text, tiefe), (danach, _, tiefer) in zip(
        bloecke, [*bloecke[1:], ("h2", "", 0)], strict=True
    ):
        if art in {"h2", "h3"}:
            thema = text
        leer = {"h3": {"h2", "h3"}, "label": {"h2", "h3", "label"}}.get(art, set())
        if art == "text" and text.endswith(":"):
            leer = {"h2", "h3", "label"}
        zeigt = danach in {"bild", "inhalt"}
        if danach in leer:
            grund = "danach kein Inhalt"
        elif art == "text" and _KUENDIGT_AN.search(text) and not zeigt:
            grund = "danach keine Formel, Tabelle oder Grafik"
        elif art == "text" and tiefe and _BRICHT_AB.search(text) and not zeigt and tiefer <= tiefe:
            grund = "der Satz bricht ab"
        elif art == "label" and text in ohne_bild:
            grund = "das Bild dazu fehlt in kurz"
        else:
            continue
        funde.append((thema, text, grund))
    return funde


def main(html_pfad):
    for thema, text, grund in pruefe(html_pfad):
        print(f"  OFFEN     {thema}: „{text[-70:]}“, {grund}")
