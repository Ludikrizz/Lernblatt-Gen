"""Druckt mit dem installierten Chrome auf A4. Ohne Chrome wird übersprungen."""

import os
import shutil
import subprocess
from pathlib import Path

import pymupdf as fitz
import pytest

from lernblatt.sheet.html import LernblattHTML


def _chrome():
    for name in ("google-chrome", "chromium", "chromium-browser", "chrome"):
        if pfad := shutil.which(name):
            return pfad
    for basis in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        pfad = Path(os.environ.get(basis, "")) / "Google/Chrome/Application/chrome.exe"
        if pfad.is_file():
            return str(pfad)
    return None


@pytest.fixture(scope="module")
def drucke(tmp_path_factory):
    chrome = _chrome()
    if not chrome:
        pytest.skip("Chrome fehlt")

    def _drucke(lb):
        ordner = tmp_path_factory.mktemp("druck")
        html, pdf = ordner / "a.html", ordner / "a.pdf"
        html.write_text(lb.html(), encoding="utf-8")
        befehl = [chrome, "--headless=new", "--disable-gpu", "--no-first-run"]
        befehl += [f"--user-data-dir={ordner / 'profil'}", "--no-pdf-header-footer"]
        befehl += [f"--print-to-pdf={pdf}", html.as_uri()]
        try:
            subprocess.run(befehl, capture_output=True, timeout=60)
        except subprocess.TimeoutExpired:
            pass
        if not pdf.is_file():
            pytest.skip("Chrome druckt in dieser Umgebung nicht")
        with fitz.open(pdf) as doc:
            return [page.get_text() for page in doc.pages()]

    return _drucke


def test_page_breaks_keep_terms_and_headings_with_their_text(drucke):
    lb = LernblattHTML("T")
    n = 45
    for i in range(n):
        lb.h_topic(f"Thema{i}.")
        lb.kern(f"Kern{i}.")
        # Wechselnde Länge, damit die Seitenenden auf jede Stelle fallen.
        lb.glossar(f"Begriff{i}.", f"Anfang{i}. " + "Wort " * (12 + 7 * (i % 5)) + f"Ende{i}.")
        lb.sublabel(f"Label{i}.")
        lb.para(f"Absatz{i}.")
    seiten = drucke(lb)
    assert len(seiten) > 4
    for gruppe in (("Thema", "Kern", "Begriff", "Anfang", "Ende"), ("Label", "Absatz")):
        for i in range(n):
            orte = {nr for nr, text in enumerate(seiten) for w in gruppe if f"{w}{i}." in text}
            assert len(orte) == 1, (gruppe, i, orte)
