"""Findet leere Flächen und verkleinerte Schrift im A4-Druck eines Lernblatts.

    lernblatt check "output/<Fach>/Lernblatt_<Fach>.html"

Druckt das Blatt mit dem installierten Chrome in eine temporäre PDF und misst dort.
"""

import os
import shutil
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

import pymupdf

RAND_SEITE, SPALTENLUECKE = 28, 15  # pt, wie @page und column-gap in html.py
RAND_OBEN, RAND_UNTEN = 28, 37  # pt, wie @page in html.py; unten steht die Seitenzahl
MAX_LEER = 0.2  # Anteil der Seitenhöhe, der am Ende frei bleiben darf
MAX_BREITE = 0.55  # Anteil der Spalte wie bei pic(anteil=), schmaler braucht Text daneben
SCHRIFT = {False: 10.5, True: 9.5}  # pt im Druck, wie in html.py; True = kurz
MIN_HOEHE = 90  # pt; neben flacheren Bildern lohnt kein Text


def chrome():
    for name in ("google-chrome", "chromium", "chromium-browser", "chrome"):
        if pfad := shutil.which(name):
            return pfad
    for basis in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        pfad = Path(os.environ.get(basis, "")) / "Google/Chrome/Application/chrome.exe"
        if pfad.is_file():
            return str(pfad)
    return None


def drucke(html, pdf, profil):
    """Druckt `html` nach `pdf`. False, wenn Chrome fehlt oder nicht druckt."""
    if not (programm := chrome()):
        return False
    befehl = [programm, "--headless=new", "--disable-gpu", "--no-first-run"]
    befehl += [f"--user-data-dir={profil}", "--no-pdf-header-footer"]
    befehl += [f"--print-to-pdf={pdf}", Path(html).resolve().as_uri()]
    try:
        subprocess.run(befehl, capture_output=True, timeout=120)
    except subprocess.TimeoutExpired:
        pass  # Chrome beendet sich manchmal nicht, obwohl die PDF fertig ist
    return Path(pdf).is_file()


def _schriftgrad(doc):
    """Die Schriftgröße, in der die meisten Zeichen gedruckt sind."""
    zeichen = Counter()
    for seite in doc.pages():
        for block in seite.get_text("dict")["blocks"]:
            for zeile in block.get("lines", []):
                for span in zeile["spans"]:
                    zeichen[round(span["size"], 1)] += len(span["text"].strip())
    return zeichen.most_common(1)[0][0] if zeichen else 0


def _ueberlauf(doc, spalten):
    """[(Seite, Text)] für das erste Wort je Seite im Steg der 2 Spalten oder über dem Rand."""
    for nr, seite in enumerate(doc.pages(), 1):
        mitte = seite.rect.width / 2
        for x0, y0, x1, y1, wort, *_ in seite.get_text("words"):
            if y0 > seite.rect.height - RAND_UNTEN:  # Seitenzahl
                continue
            titel = nr == 1 and y1 < RAND_OBEN + 25
            im_steg = spalten == 2 and not titel and x0 < mitte + 3 and x1 > mitte - 3
            if im_steg or x1 > seite.rect.width:
                yield nr, wort
                break


def pruefe(doc, kurz=False):
    """[(Seite, "KLEIN" | "BREIT" | "LEER" | "NEBEN", Hinweis)]. Die letzte Seite darf kurz sein."""
    funde = []
    grad, soll = _schriftgrad(doc), SCHRIFT[kurz]
    if 0 < grad < 0.95 * soll:
        text = f"{grad:.1f} statt {soll} pt, ein Bild oder eine Tabelle ragt über den Rand"
        funde.append((1, "KLEIN", text))
    spalten = 2 if kurz else 1
    funde += [(nr, "BREIT", f"„{t}“ ragt aus der Spalte") for nr, t in _ueberlauf(doc, spalten)]
    for nr, seite in enumerate(doc.pages(), 1):
        ende = seite.rect.height - RAND_UNTEN
        spalte = (seite.rect.width - 2 * RAND_SEITE - SPALTENLUECKE * (spalten - 1)) / spalten
        texte = [pymupdf.Rect(w[:4]) for w in seite.get_text("words") if w[1] < ende]
        bilder = [pymupdf.Rect(b["bbox"]) for b in seite.get_image_info()]
        inhalt = texte + bilder
        frei = (ende - max((r.y1 for r in inhalt), default=RAND_OBEN)) / (ende - RAND_OBEN)
        if nr < len(doc) and frei > MAX_LEER:
            funde.append((nr, "LEER", f"unten sind {frei:.0%} der Seite leer"))
        for b in bilder:
            if b.width > MAX_BREITE * spalte or b.height < MIN_HOEHE:
                continue
            if not any(
                b.y0 < (r.y0 + r.y1) / 2 < b.y1 and (r.x1 <= b.x0 or r.x0 >= b.x1) for r in inhalt
            ):
                funde.append((nr, "NEBEN", f"kein Text neben einem {b.width:.0f} pt breiten Bild"))
    return funde


def main(html_pfad):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        pdf = Path(tmp, "a.pdf")
        if not drucke(html_pfad, pdf, Path(tmp, "profil")):
            print("Leerraum nicht geprüft: Chrome fehlt oder druckt nicht.")
            return
        with pymupdf.open(pdf) as doc:
            funde, seiten = pruefe(doc, Path(html_pfad).stem.endswith("_kurz")), len(doc)
    for nr, art, text in funde:
        print(f"  {art} Seite {nr}: {text}")
    print(f"{seiten} A4-Seiten, {len(funde)} Meldungen zum Druck.")
    if funde:
        print("Schmale Bilder mit neben() neben ihren Text setzen. Bei LEER das Bild am Anfang")
        print("der nächsten Seite kleiner setzen oder einen Folientext davor ziehen.")
