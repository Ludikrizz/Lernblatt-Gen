"""Findet Überschriften und Labels im Lernblatt, nach denen nichts mehr kommt.

    lernblatt check "data/<Fach>/output/Lernblatt_<Fach>.html"

Das passiert vor allem in `kurz`, wenn eine Unterliste oder ein Bild wegfällt, aber der
Satz davor („Vorteile:“, „erfolgt nach:“) stehen bleibt.
"""

from html.parser import HTMLParser
from pathlib import Path

_INHALT = {"img", "math", "td", "svg", "pre"}


class _Bloecke(HTMLParser):
    """[(Art, Text)] in Lesereihenfolge. Art ist kopf, label, text oder inhalt."""

    def __init__(self):
        super().__init__()
        self.bloecke = []
        self._stumm = 0

    def handle_starttag(self, tag, attrs):
        klasse = (dict(attrs).get("class") or "").split()
        if tag in {"style", "script", "nav", "button", "title"}:
            self._stumm += 1
        elif tag in {"h2", "h3"}:
            self.bloecke.append([tag, ""])
        elif tag == "p" and "etikett" in klasse:
            self.bloecke.append(["etikett", ""])
        elif tag == "p" and "sublabel" in klasse:
            self.bloecke.append(["label", ""])
        elif tag in {"p", "li"}:
            self.bloecke.append(["text", ""])
        elif tag in _INHALT:
            self.bloecke.append(["inhalt", ""])

    def handle_endtag(self, tag):
        if tag in {"style", "script", "nav", "button", "title"}:
            self._stumm = max(0, self._stumm - 1)
        elif tag in {"p", "li", "h2", "h3"}:
            self.bloecke.append(["ende", ""])

    def handle_data(self, data):
        if self.bloecke and not self._stumm:
            self.bloecke[-1][1] += data


def pruefe(html_pfad):
    """[(Thema, Text)] je Überschrift oder Label ohne Inhalt danach."""
    parser = _Bloecke()
    parser.feed(Path(html_pfad).read_text(encoding="utf-8").split("<h1>", 1)[-1])
    parser.close()
    bloecke = [
        (art, " ".join(text.split()))
        for art, text in parser.bloecke
        if art not in {"etikett", "ende"} and (text.strip() or art == "inhalt")
    ]
    funde, thema = [], ""
    for (art, text), (danach, _) in zip(bloecke, [*bloecke[1:], ("h2", "")], strict=True):
        if art in {"h2", "h3"}:
            thema = text
        leer = {"h3": {"h2", "h3"}, "label": {"h2", "h3", "label"}}.get(art, set())
        if art == "text" and text.endswith(":"):
            leer = {"h2", "h3", "label"}
        if danach in leer:
            funde.append((thema, text))
    return funde


def main(html_pfad):
    for thema, text in pruefe(html_pfad):
        print(f"  OFFEN     {thema}: „{text[-70:]}“ und danach kein Inhalt")
