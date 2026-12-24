"""Sucht eingebrannte rote Rahmen und gelbe Textmarker im gerenderten Seitenbild.

Ein Fund ist nur ein Kandidat für die Sichtprüfung. Farbige Folienelemente sehen genauso
aus, deshalb entsteht daraus nie eine Markierung. Andere Farben, handschriftliche und
stark unterbrochene Rahmen findet die Suche nicht.
"""

import pymupdf as fitz
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageStat

DPI = 100
PX = DPI / 72  # Pixel je Punkt
MIN_ROT, MIN_GELB = 80, 90  # Farbabstand zu den übrigen Kanälen, hält JPEG-Artefakte aus
LUECKE = 5  # Pixel, bis zu dieser Größe werden Lücken geschlossen (ungerade)
MIN_RAHMEN = (30, 12)  # pt
MIN_MARKER = (12, 6)  # pt
MIN_LINIEN = (60, 30)  # pt, offene oder verbundene Rahmen
SEITE_GEZEICHNET = 0.6  # Anteil jeder Rahmenseite
MITTE_LEER = 0.3  # so viel Farbe darf im Rahmen liegen
LINIEN_LEER = 0.15
MARKER_VOLL = 0.45
MAX_FLAECHEN = 300  # danach gilt die Seite als zu bunt


def _flaechen(maske):
    """Bounding-Boxen zusammenhängender Flächen und ob alle gefunden wurden."""
    farbig = maske.getbbox()
    if farbig is None:
        return [], True
    # Nur der farbige Ausschnitt zählt, die meisten Seiten sind fast leer.
    dx, dy = max(0, farbig[0] - LUECKE), max(0, farbig[1] - LUECKE)
    rest = maske.crop((dx, dy, farbig[2] + LUECKE, farbig[3] + LUECKE))
    rest = rest.filter(ImageFilter.MaxFilter(LUECKE)).filter(ImageFilter.MinFilter(LUECKE))
    boxen = []
    while box := rest.getbbox():
        if len(boxen) == MAX_FLAECHEN:
            return boxen, False
        dx, dy, rest = dx + box[0], dy + box[1], rest.crop(box)
        zeile = rest.crop((0, 0, rest.width, 1)).getbbox()
        ImageDraw.floodfill(rest, (zeile[0], 0), 128)
        x0, y0, x1, y1 = rest.point([0] * 128 + [255] + [0] * 127).getbbox()
        boxen.append((x0 + dx, y0 + dy, x1 + dx, y1 + dy))
        rest = rest.point([0] * 129 + [255] * 127)
    return boxen, True


def _anteil(maske, box):
    teil = maske.crop(box)
    return teil.histogram()[255] / max(1, teil.width * teil.height)


def _markergelb(bild, maske, box):
    """Textmarker sind reines Gelb. Orange, Hellgelb und Gelbgrün gehören zur Folie."""
    r, g, b = ImageStat.Stat(bild.crop(box), maske.crop(box)).mean
    return 0.93 * r <= g <= 1.07 * r and b < 0.55 * g


def _gross(box, mindest):
    return box[2] - box[0] >= mindest[0] * PX and box[3] - box[1] >= mindest[1] * PX


def _ist_rahmen(maske, box):
    if not _gross(box, MIN_RAHMEN):
        return False
    x0, y0, x1, y1 = box
    # Ein schräg gescannter Rahmen wandert über seine Länge aus der Kante.
    k = max(3, round(0.012 * (x1 - x0)) + 3)
    if min(x1 - x0, y1 - y0) <= 2 * k:
        return False
    streifen = [
        ((x0, y0, x1, y0 + k), 0),
        ((x0, y1 - k, x1, y1), 0),
        ((x0, y0, x0 + k, y1), 1),
        ((x1 - k, y0, x1, y1), 1),
    ]
    for kante, achse in streifen:
        belegt = maske.crop(kante).getprojection()[achse]
        if sum(belegt) < SEITE_GEZEICHNET * len(belegt):
            return False
    return _anteil(maske, (x0 + k, y0 + k, x1 - k, y1 - k)) < MITTE_LEER


def kandidaten(page: fitz.Page) -> tuple[list[tuple[str, tuple[int, int, int, int]]], bool]:
    """Liefert ([(Art, Rechteck)], vollständig) in ungedrehten, CropBox-relativen Punkten.

    Native Markierungen zählen nicht, sie werden vor der Suche ausgeblendet.
    """
    pix = page.get_pixmap(dpi=DPI, annots=False)
    bild = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    r, g, b = bild.split()
    rot = ImageChops.subtract(r, ImageChops.lighter(g, b))
    gelb = ImageChops.subtract(ImageChops.darker(r, g), b)
    funde, alle = [], True
    for art, kanal, grenze in (("Rahmen", rot, MIN_ROT), ("Textmarker", gelb, MIN_GELB)):
        maske = kanal.point([0] * (grenze + 1) + [255] * (255 - grenze))
        boxen, vollstaendig = _flaechen(maske)
        alle = alle and vollstaendig
        for box in boxen:
            fund = None
            if art == "Textmarker":
                if (
                    _gross(box, MIN_MARKER)
                    and _anteil(maske, box) >= MARKER_VOLL
                    and _markergelb(bild, maske, box)
                ):
                    fund = art
            elif _ist_rahmen(maske, box):
                fund = art
            elif _gross(box, MIN_LINIEN) and _anteil(maske, box) < LINIEN_LEER:
                # Der Rahmen reicht über den Seitenrand oder berührt einen anderen.
                fund = "Rote Linien"
            if fund:
                rect = fitz.Rect(*(v / PX for v in box)) * page.derotation_matrix
                rect.normalize()
                x0, y0, x1, y1 = (round(v) for v in rect)
                funde.append((fund, (x0, y0, x1, y1)))
    return funde, alle
