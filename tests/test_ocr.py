"""Reihenfolge der OCR-Motoren. Ein Ausfall darf keine Seite still verlieren."""

import sys
from types import ModuleType, SimpleNamespace

import pymupdf
import pytest

from lernblatt.analysis import extract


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
