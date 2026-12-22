"""Findet leere Flächen im A4-Druck eines Lernblatts.

    lernblatt check "data/<Fach>/output/Lernblatt_<Fach>.html"

Druckt das Blatt mit dem installierten Chrome in eine temporäre PDF und misst dort.
"""

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import pymupdf

RAND_OBEN, RAND_UNTEN = 28, 37  # pt, wie @page in html.py; unten steht die Seitenzahl
MAX_LEER = 0.2  # Anteil der Seitenhöhe, der am Ende frei bleiben darf
MAX_BREITE = 0.55  # schmalere Bilder brauchen Text daneben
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


def pruefe(doc):
    """[(Seite, "LEER" | "NEBEN", Hinweis)]. Die letzte Seite darf kurz sein."""
    funde = []
    for nr, seite in enumerate(doc.pages(), 1):
        ende = seite.rect.height - RAND_UNTEN
        texte = [pymupdf.Rect(w[:4]) for w in seite.get_text("words") if w[1] < ende]
        bilder = [pymupdf.Rect(b["bbox"]) for b in seite.get_image_info()]
        inhalt = texte + bilder
        frei = (ende - max((r.y1 for r in inhalt), default=RAND_OBEN)) / (ende - RAND_OBEN)
        if nr < len(doc) and frei > MAX_LEER:
            funde.append((nr, "LEER", f"unten sind {frei:.0%} der Seite leer"))
        for b in bilder:
            if b.width > MAX_BREITE * seite.rect.width or b.height < MIN_HOEHE:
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
            funde, seiten = pruefe(doc), len(doc)
    for nr, art, text in funde:
        print(f"  {art} Seite {nr}: {text}")
    print(f"{seiten} A4-Seiten, {len(funde)} leere Flächen.")
    if funde:
        print("Schmale Bilder mit neben() neben ihren Text setzen. Bei LEER das Bild am Anfang")
        print("der nächsten Seite kleiner setzen oder einen Folientext davor ziehen.")
