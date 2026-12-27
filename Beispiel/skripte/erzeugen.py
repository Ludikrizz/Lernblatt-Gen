"""Erzeugt das Referenzbeispiel neu: Folien, Lernblatt und Bilder in Beispiel/.

    uv run python Beispiel/skripte/erzeugen.py

Der Kurs ist erfunden, deshalb darf er ins Repo. PDFs und Ausschnitte entstehen unter
scratch/beispiel/. Agenten lesen docs/README.md und build_lernblatt.py, nicht dieses Skript.
"""

import os
import re
import runpy
import shutil
import sys
import tempfile
from pathlib import Path

import pymupdf
from PIL import Image

from lernblatt.cli import main as lernblatt
from lernblatt.sheet import druckbild
from lernblatt.sheet.html import SCHRIFTORDNER

HIER = Path(__file__).resolve().parent
BEISPIEL = HIER.parent
FACH = "Rechnerarchitektur"
DECK = "04_Caches"
ROT, BLAU, GRAU = (0.85, 0, 0), (0.1, 0.25, 0.55), (0.86, 0.9, 0.95)


class Folien:
    def __init__(self, fusszeile="Vorlesung Rechnerarchitektur", kapitel="4"):
        self.doc, self.fusszeile, self.kapitel = pymupdf.open(), fusszeile, kapitel

    def neu(self, titel, zeilen=()):
        """Folie mit Titel und Zeilen. Eine Zeile mit führendem Leerraum ist ein Unterpunkt."""
        seite = self.doc.new_page(width=720, height=405)
        seite.draw_rect((0, 383, 720, 405), fill=(0.55, 0.65, 0.75), color=None)
        seite.insert_text((30, 398), self.fusszeile, fontsize=9)
        seite.insert_text((670, 398), f"{self.kapitel} - {self.doc.page_count}", fontsize=9)
        seite.insert_text((30, 42), titel, fontsize=24, fontname="hebo", color=BLAU)
        for i, zeile in enumerate(zeilen):
            x = 40 + 26 * (len(zeile) - len(zeile.lstrip()) > 0)
            seite.insert_text((x, 92 + i * 27), zeile.strip(), fontsize=15)
        return seite


def _block(seite, rect, *zeilen):
    """Beschriftetes Rechteck im Schaubild."""
    r = pymupdf.Rect(rect)
    seite.draw_rect(r, color=BLAU, fill=GRAU)
    for i, zeile in enumerate(zeilen):
        breite = pymupdf.get_text_length(zeile, fontsize=13)
        y = r.y0 + r.height / 2 + 5 + (i - (len(zeilen) - 1) / 2) * 18
        seite.insert_text((r.x0 + (r.width - breite) / 2, y), zeile, fontsize=13)


def _pfeil(seite, a, b):
    a, b = pymupdf.Point(a), pymupdf.Point(b)
    seite.draw_line(a, b, color=BLAU, width=1.5)
    v = (b - a).unit * 7
    quer = pymupdf.Point(-v.y, v.x) * 0.6
    seite.draw_polyline([b - v + quer, b, b - v - quer], color=BLAU, width=1.5)


def _kasten(seite, rect):
    marke = seite.add_rect_annot(rect)
    marke.set_colors(stroke=(1, 0, 0))
    marke.update()


def _notiz(seite, rect, text):
    seite.add_freetext_annot(rect, text, fontsize=14, text_color=(1, 0, 0))


def folien():
    f = Folien()
    f.neu("Organisatorisches", ["Vorlesung dienstags, Übung donnerstags"])

    s = f.neu(
        "Grundbegriffe",
        [
            "Cache: kleiner, schneller Speicher zwischen Prozessor und Hauptspeicher",
            "Treffer: Das gesuchte Datum liegt im Cache",
            "Fehlzugriff: Das Datum muss aus dem Hauptspeicher geholt werden",
            "Caches nutzen das Lokalitätsprinzip",
        ],
    )
    _kasten(s, (28, 70, 600, 185))
    s.add_highlight_annot(s.search_for("Lokalitätsprinzip")[0])

    s = f.neu("Speicherhierarchie", ["Je näher am Prozessor, desto schneller und kleiner"])
    stufen = [("Register", "0,3 ns"), ("L1-Cache", "1 ns"), ("L2-Cache", "4 ns")]
    stufen.append(("Hauptspeicher", "100 ns"))
    for i, stufe in enumerate(stufen):
        x = 45 + i * 160
        _block(s, (x, 170, x + 120, 235), *stufe)
        if i:
            _pfeil(s, (x - 40, 202), (x, 202))
    s.insert_text((45, 270), "klein und schnell", fontsize=13)
    s.insert_text((555, 270), "groß und langsam", fontsize=13)
    _kasten(s, (28, 70, 690, 290))

    schritte = [
        "1. Der Prozessor sendet die Adresse an den Cache",
        "2. Treffer: Der Cache liefert das Datum sofort",
        "3. Fehlzugriff: Der Cache lädt den ganzen Block nach",
    ]
    f.neu("Ablauf eines Lesezugriffs", schritte[:2])  # Baustufe der Animation
    s = f.neu("Ablauf eines Lesezugriffs", schritte)
    for i, name in enumerate(("Prozessor", "Cache", "Hauptspeicher")):
        _block(s, (470, 80 + i * 68, 600, 112 + i * 68), name)
    for y, antwort in ((112, "Datum"), (180, "Block")):
        _pfeil(s, (525, y), (525, y + 36))
        _pfeil(s, (545, y + 36), (545, y))
        s.insert_text((472, y + 23), "Adresse", fontsize=13)
        s.insert_text((553, y + 23), antwort, fontsize=13)
    s.insert_text((610, 169), "1 ns", fontsize=13)
    s.insert_text((610, 237), "100 ns", fontsize=13)
    _kasten(s, (28, 70, 440, 160))
    _kasten(s, (455, 70, 675, 262))

    s = f.neu(
        "Mittlere Zugriffszeit",
        [
            "Die mittlere Zugriffszeit T hängt von der Fehlerrate m ab:",
            "T = H + m × S",
            "H: Trefferzeit",
            "S: Strafzeit für einen Fehlzugriff",
            "Beispiel: H = 1 ns, m = 5 %, S = 100 ns ergibt T = 6 ns",
        ],
    )
    s.insert_text(
        (40, 235), "Achtung: Die Strafzeit kommt zur Trefferzeit dazu", fontsize=15, color=ROT
    )
    s.insert_text((40, 262), "Quelle: Skript Rechnerarchitektur, S. 12", fontsize=10)
    _kasten(s, (28, 70, 560, 272))

    s = f.neu(
        "Schreibstrategien",
        [
            "Write-Through",
            "    Schreiben: sofort in Cache und Hauptspeicher",
            "    Vorteil: Hauptspeicher ist immer aktuell",
            "    Nachteil: viele Zugriffe auf den Hauptspeicher",
            "Write-Back",
            "    Schreiben: zuerst nur in den Cache",
            "    Vorteil: wenige Zugriffe auf den Hauptspeicher",
            "    Nachteil: Cache braucht ein Dirty Bit",
        ],
    )
    _kasten(s, (28, 70, 440, 292))
    _notiz(s, (480, 120, 690, 190), "beide nebeneinander als Tabelle. Dirty Bit erklären")

    f.neu(
        "Abbildungsverfahren",
        [
            "Zwei Verfahren:",
            "Direkt abgebildet: Jeder Block hat genau einen Platz",
            "    schneller Vergleich",
            "    Blöcke verdrängen sich gegenseitig",
            "Vollassoziativ: Jeder Block darf an jeden Platz",
            "    keine Konflikte um Plätze",
            "    Vergleich mit allen Einträgen",
        ],
    )
    f.neu("Geschichte", ["Erste Rechner mit Cache erschienen in den 1960er Jahren"])
    return f.doc


def _uebung():
    doc = pymupdf.open()
    seite = doc.new_page()
    seite.insert_text((50, 60), "Übungsblatt 4", fontsize=16)
    aufgaben = [
        "Berechnen Sie T für H = 2 ns, m = 10 % und S = 50 ns.",
        "Vergleichen Sie direkt abgebildete und vollassoziative Caches.",
        "Erklären Sie das Verfahren LRU.",
    ]
    for i, aufgabe in enumerate(aufgaben, 1):
        seite.insert_text((50, 60 + i * 40), f"Aufgabe {i}: {aufgabe}", fontsize=11)
    return doc


def lege_an(wurzel):
    """Legt den Kurs unter <wurzel>/Kurse/ an, wie ihn ein Nutzer ablegt."""
    kurs = Path(wurzel, "Kurse", FACH)
    for ordner, name, doc in (("Vorlesung", DECK, folien()), ("Uebungen", "Blatt04", _uebung())):
        (kurs / ordner).mkdir(parents=True, exist_ok=True)
        doc.save(kurs / ordner / f"{name}.pdf")
        doc.close()
    return kurs


def baue_kurs(wurzel):
    """Der ganze Weg vom PDF zum Lernblatt. Gibt je Länge die HTML-Datei zurück."""
    kurs, blatt = lege_an(wurzel), Path(wurzel, "output", FACH)
    for ziel, name in (("planning", "themenliste.md"), ("analyses", "erweiterungen_quellen.md")):
        (kurs / "work" / ziel).mkdir(parents=True, exist_ok=True)
        shutil.copy(BEISPIEL / "docs" / name, kurs / "work" / ziel)
    skript = kurs / "work/build/build_lernblatt.py"
    skript.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(HIER / "build_lernblatt.py", skript)

    alt = os.environ.get("LERNBLATT_ROOT"), sys.argv
    os.environ["LERNBLATT_ROOT"] = str(wurzel)
    try:
        lernblatt(["extract", FACH])
        lernblatt(["annots", FACH])
        # Die Ausschnitte stehen als Kommentar im Build-Skript, wie in jedem Kurs.
        crops = re.findall(r"^# crop p(\d+) --rect (\S+)", skript.read_text("utf-8"), re.M)
        for seite, rect in crops:
            pdf = str(kurs / "Vorlesung" / f"{DECK}.pdf")
            ziel = ["--out", str(blatt / "bilder"), "--prefix", "VL04", "--rect", rect]
            lernblatt(["crop", "--pdf", pdf, "--pages", seite, *ziel])
        sys.argv = [str(skript), "kurz", "standard", "ausfuehrlich"]
        runpy.run_path(str(skript), run_name="__main__")
    finally:
        sys.argv = alt[1]
        if alt[0] is None:
            del os.environ["LERNBLATT_ROOT"]
        else:
            os.environ["LERNBLATT_ROOT"] = alt[0]
    namen = {"kurz": "_kurz", "standard": "", "ausfuehrlich": "_ausfuehrlich"}
    return {p: blatt / f"Lernblatt_{FACH}{n}.html" for p, n in namen.items()}


def _bild(seite, dpi):
    pix = seite.get_pixmap(dpi=dpi)
    return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)


def _male_folien(pdf, ziel):
    """Alle Folien mit Markierungen auf einem Bogen, drei je Reihe."""
    with pymupdf.open(pdf) as doc:
        bilder = [_bild(seite, 60) for seite in doc]
    b, h = bilder[0].size
    bogen = Image.new("RGB", (3 * (b + 6) - 6, -(-len(bilder) // 3) * (h + 6) - 6), (120, 120, 120))
    for i, bild in enumerate(bilder):
        bogen.paste(bild, (i % 3 * (b + 6), i // 3 * (h + 6)))
    bogen.save(ziel, optimize=True)


def _male_blatt(html, name):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        pdf = Path(tmp, "blatt.pdf")
        if not druckbild.drucke(html, pdf, Path(tmp, "profil")):
            raise SystemExit(f"Chrome druckt {html} nicht.")
        with pymupdf.open(pdf) as doc:
            for i, seite in enumerate(doc, 1):
                _bild(seite, 110).save(BEISPIEL / f"{name}-{i}.png", optimize=True)


def fuer_beispiel(html):
    """Das Blatt mit Schriftpfaden, die von Beispiel/ aus stimmen."""
    pfad = os.path.relpath(SCHRIFTORDNER, BEISPIEL).replace(os.sep, "/")
    text = html.read_text(encoding="utf-8")
    return re.sub(r'url\("[^"]*/(?=[\w-]+\.woff2")', f'url("{pfad}/', text)


def main():
    wurzel = BEISPIEL.parent / "scratch" / "beispiel"
    if not druckbild.chrome():  # vor dem Löschen der alten Bilder prüfen
        raise SystemExit("Chrome fehlt, die Bilder der Seiten sind nicht erneuert.")
    shutil.rmtree(wurzel, ignore_errors=True)
    blaetter = baue_kurs(wurzel)
    for alt in BEISPIEL.glob("*.png"):
        alt.unlink()
    _male_folien(wurzel / "Kurse" / FACH / "Vorlesung" / f"{DECK}.pdf", BEISPIEL / "folien.png")
    for profil in ("standard", "kurz"):
        html = blaetter[profil]
        _male_blatt(html, f"blatt-{profil}")
        (BEISPIEL / html.name).write_text(fuer_beispiel(html), encoding="utf-8", newline="\n")
    shutil.rmtree(BEISPIEL / "bilder", ignore_errors=True)
    shutil.copytree(html.parent / "bilder", BEISPIEL / "bilder")


if __name__ == "__main__":
    main()
