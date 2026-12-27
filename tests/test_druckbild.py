"""Leerraum im Druck: Seitenende und Fläche neben schmalen Bildern."""

import io

import pymupdf
import pytest
from PIL import Image

from lernblatt.sheet import druckbild


@pytest.fixture
def bild():
    puffer = io.BytesIO()
    Image.new("RGB", (40, 40), "gray").save(puffer, "PNG")
    return puffer.getvalue()


def _seite(doc, bis, bild=None, text_daneben=False):
    s = doc.new_page(width=595, height=842)
    for y in range(40, bis, 20):
        if not (bild and 200 < y < 420 and not text_daneben):
            s.insert_text((30, y), "Text auf der Seite")
    if bild:
        s.insert_image(pymupdf.Rect(300, 210, 450, 400), stream=bild)
    s.insert_text((295, 825), "7")  # die Seitenzahl zählt nicht als Inhalt


def test_full_pages_and_the_last_page_are_fine():
    with pymupdf.open() as doc:
        _seite(doc, 800)
        _seite(doc, 200)
        assert druckbild.pruefe(doc) == []


def test_empty_page_end_is_reported_with_its_share():
    with pymupdf.open() as doc:
        _seite(doc, 400)
        _seite(doc, 800)
        [(seite, art, text)] = druckbild.pruefe(doc)
    assert (seite, art) == (1, "LEER") and "%" in text


def test_narrow_image_without_text_beside_it_is_reported(bild):
    with pymupdf.open() as doc:
        _seite(doc, 800, bild)
        _seite(doc, 800, bild, text_daneben=True)
        assert [(s, art) for s, art, _ in druckbild.pruefe(doc)] == [(1, "NEBEN")]


def test_without_chrome_the_check_says_so(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(druckbild, "chrome", lambda: None)
    druckbild.main(tmp_path / "a.html")
    assert "nicht geprüft" in capsys.readouterr().out


def test_shrunk_print_is_reported():
    with pymupdf.open() as doc:
        s = doc.new_page(width=595, height=842)
        for y in range(40, 800, 10):
            s.insert_text((30, y), "Kleiner Text auf der Seite", fontsize=7)
        [(_, art, text)] = druckbild.pruefe(doc)
    assert art == "KLEIN" and "7.0 statt 10.5" in text


def test_the_short_sheet_measures_against_its_column(bild):
    with pymupdf.open() as doc:
        s = doc.new_page(width=595, height=842)
        s.insert_image(pymupdf.Rect(30, 210, 280, 400), stream=bild)
        for y in range(40, 200, 20):
            s.insert_text((30, y), "Text", fontsize=9.5)
        assert druckbild.pruefe(doc, kurz=True) == []
        assert "NEBEN" in [a for _, a, _ in druckbild.pruefe(doc)]


def test_image_width_counts_against_the_text_column_like_anteil(bild):
    spalte = 595 - 2 * druckbild.RAND_SEITE
    for anteil, erwartet in ((0.5, ["NEBEN"]), (0.57, [])):
        with pymupdf.open() as doc:
            s = doc.new_page(width=595, height=842)
            s.insert_image(
                pymupdf.Rect(28, 210, 28 + anteil * spalte, 400), stream=bild, keep_proportion=False
            )
            for y in range(40, 200, 20):
                s.insert_text((30, y), "Text")
            assert [a for _, a, _ in druckbild.pruefe(doc)] == erwartet
