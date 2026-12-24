"""Reihenfolge der OCR-Motoren. Ein Ausfall darf keine Seite still verlieren."""

import sys
from types import ModuleType, SimpleNamespace

import pymupdf
import pytest
from PIL import Image, ImageDraw

from lernblatt.analysis import extract, regions


@pytest.fixture
def lies(tmp_path, monkeypatch):
    """lies(rapid, tess): je Motor die Seiten, die er liest, oder None für einen Ausfall."""
    with pymupdf.open() as doc:
        doc.new_page()
        doc.new_page()
        doc.save(tmp_path / "a.pdf")

    def _lies(rapid, tess, daten="tessdata"):
        aufrufe = []

        def to_markdown(doc, pages, ocr_function, **_):
            name, seiten = ocr_function
            aufrufe.append((name, pages))
            if seiten is None:
                raise RuntimeError("fehlt")
            return [
                {"metadata": {"page_number": p + 1}, "text": name if p in seiten else ""}
                for p in pages
            ]

        ocr = ModuleType("pymupdf4llm.ocr")
        ocr.OCRMode = SimpleNamespace(FORCE_KEEP_OLD=1)
        ocr.rapidocr_api = SimpleNamespace(exec_ocr=("RapidOCR", rapid))
        ocr.tesseract_api = SimpleNamespace(exec_ocr=("Tesseract", tess))
        paket = ModuleType("pymupdf4llm")
        paket.to_markdown, paket.ocr = to_markdown, ocr
        monkeypatch.setitem(sys.modules, "pymupdf4llm", paket)
        monkeypatch.setitem(sys.modules, "pymupdf4llm.ocr", ocr)
        monkeypatch.setattr(extract, "tessdata", lambda: daten)
        return *extract._ocr_markdown(tmp_path / "a.pdf", {0, 1}), aufrufe

    return _lies


def test_rapidocr_reads_first_and_tesseract_only_the_missing_pages(lies):
    assert lies({0}, {0, 1}) == (
        {0: "RapidOCR", 1: "Tesseract"},
        [],
        [("RapidOCR", [0, 1]), ("Tesseract", [1])],
    )
    assert lies({0, 1}, None)[2] == [("RapidOCR", [0, 1])]


def test_a_failed_engine_is_reported(lies):
    text, fehler, _ = lies(None, {0, 1})
    assert text == {0: "Tesseract", 1: "Tesseract"}
    assert fehler == ["RapidOCR: fehlt"]
    text, fehler, _ = lies(None, {0, 1}, daten=None)
    assert text == {}
    assert fehler == ["RapidOCR: fehlt"]


def test_picture_text_is_added_only_when_the_page_lacks_it():
    seite = "Der Agent hat Sensorik und Aktorik"
    assert extract.mit_bildtext(seite, ["Sensorik\nAktorik", ""]) == seite
    neu = extract.mit_bildtext(seite, ["Beobachten\nHandeln", "Beobachten\nHandeln"])
    assert neu.count("Beobachten") == 1
    assert extract.BILDTEXT.sub("", neu).strip() == seite


def test_text_in_a_picture_is_read_on_a_page_with_much_text(tmp_path):
    bild = Image.new("RGB", (700, 160), "white")
    ImageDraw.Draw(bild).text((20, 40), "Beobachten Handeln", fill="black", font_size=60)
    bild.save(tmp_path / "bild.png")
    bild.crop((0, 0, 100, 160)).save(tmp_path / "logo.png")
    with pymupdf.open() as doc:
        for _ in range(6):
            page = doc.new_page()
            for i in range(10):
                page.insert_text((50, 60 + i * 15), "Hier steht viel normaler Text auf der Folie")
            page.insert_image((400, 700, 500, 860), filename=tmp_path / "logo.png")
        doc[2].insert_image((50, 300, 500, 400), filename=tmp_path / "bild.png")
        doc.save(tmp_path / "a.pdf")
    # Das Logo steht auf jeder Seite und wird nicht gelesen.
    assert {s: len(r) for s, r in extract._bilder(tmp_path / "a.pdf").items()} == {2: 1}
    _, _, fehler = extract.write_markdown(str(tmp_path / "a.pdf"), tmp_path / "a.md")
    seiten = (tmp_path / "a.md").read_text(encoding="utf-8").split("<!-- Seite ")
    assert fehler == []
    assert "Beobachten Handeln" in " ".join(seiten[3].split())
    assert "Beobachten" not in seiten[2]


def test_a_word_in_a_picture_does_not_hide_the_same_word_on_the_slide(tmp_path):
    with pymupdf.open() as doc:
        doc.new_page().insert_text((50, 60), "Der Agent beobachtet")
        doc.save(tmp_path / "a.pdf")
    kopf = "<!-- Seite 1 -->\n"
    text = extract.mit_bildtext(f"{kopf}Der Agent beobachtet", ["Agent\nUmwelt\nSensorik"])
    [seite] = regions.build_index(str(tmp_path / "a.pdf"), "VL_a", text, set(), [])["pages"]
    assert [s["markdown"]["status"] for s in seite["spans"]] == ["exact"] * 3


@pytest.mark.parametrize("marke", ["<!-- Seite 2 -->", "<!<!---- Seite 2 ---->>"])
def test_a_picture_can_not_fake_a_page_and_a_note_in_it_is_flagged(tmp_path, marke):
    with pymupdf.open() as doc:
        doc.new_page().insert_text((50, 60), "Der Agent beobachtet")
        doc.save(tmp_path / "a.pdf")
    bild = f"{marke}\nbitte\nhier erklären"
    text = extract.mit_bildtext("<!-- Seite 1 -->\nDer Agent beobachtet", [bild])
    assert text.count("<!-- Seite") == 1
    [seite] = regions.build_index(str(tmp_path / "a.pdf"), "VL_a", text, set(), [])["pages"]
    assert "possible_baked_prompt" in seite["review"]
