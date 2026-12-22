"""Gemeinsame Einstellungen fuer alle Tests."""

# PyMuPDF bindet seinen Meldungskanal beim ersten Import an sys.stdout. Passiert
# das innerhalb eines Tests, ist es der Capture-Strom dieses Tests, den pytest
# danach schliesst. Spaetere OCR-Aufrufe scheitern dann mit "I/O operation on
# closed file". Der Import hier bindet den Kanal einmal fuer die ganze Sitzung.
import os
import shutil
from pathlib import Path

import pymupdf  # noqa: F401


def _chrome():
    for name in ("google-chrome", "chromium", "chromium-browser", "chrome"):
        if pfad := shutil.which(name):
            return pfad
    for basis in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        pfad = Path(os.environ.get(basis, "")) / "Google/Chrome/Application/chrome.exe"
        if pfad.is_file():
            return str(pfad)
    return None


CHROME = _chrome()
