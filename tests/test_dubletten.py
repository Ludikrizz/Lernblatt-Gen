"""Text aus einem Folien-Crop soll nicht noch einmal als HTML im selben Thema stehen."""

import json
import os

import pymupdf as fitz
import pytest

from lernblatt.cli import main
from lernblatt.paths import ausgabe, cache
from lernblatt.sheet import dubletten
from lernblatt.sheet.html import LernblattHTML

SATZ = "Der Encoder verdichtet jede Eingabe zu einem Vektor"


@pytest.fixture
def kurs(tmp_path, monkeypatch):
    monkeypatch.setenv("LERNBLATT_ROOT", str(tmp_path))
    pdf = tmp_path / "Deck.pdf"
    with fitz.open() as doc:
        page = doc.new_page(width=600, height=400)
        page.insert_text((60, 120), SATZ)
        page.insert_text((60, 160), "Projektion")
        page.insert_text((60, 300), "Bildunterschrift der Folie")
        page.draw_rect((50, 90, 450, 200))
        page.add_freetext_annot((60, 170, 300, 195), "Bitte den Encoder genau erklären")
        doc.save(pdf)
    return pdf


def _crop(pdf, rect="50,90,450,200", prefix="VL01"):
    bilder = ausgabe("Probe", "bilder")
    args = ["--pdf", str(pdf), "--pages", "1", "--out", bilder, "--prefix", prefix]
    assert main(["crop", *args, "--rect", rect]) == 0
    return bilder


def _pruefe(bilder, capsys, bauen):
    lb = LernblattHTML("Probe", img_dir=bilder)
    lb.h_topic("Autoencoder")
    bauen(lb)
    ziel = lb.save(ausgabe("Probe", "Lernblatt_Probe.html"))
    vorher = open(ziel, encoding="utf-8").read()
    capsys.readouterr()
    assert main(["check", ziel]) == 0
    assert open(ziel, encoding="utf-8").read() == vorher
    return capsys.readouterr().out


def test_sentence_and_label_from_the_crop_are_reported(kurs, capsys):
    def bauen(lb):
        lb.pic("VL01-1.png")
        lb.para(f"Merke: {SATZ}.")
        lb.bullet("<b>Projektion</b>")

    out = _pruefe(_crop(kurs), capsys, bauen)
    assert out.count("DOPPELT") == 2
    assert "VL01-1.png" in out and SATZ in out and "Projektion" in out


def test_text_before_the_image_counts_too(kurs, capsys):
    out = _pruefe(_crop(kurs), capsys, lambda lb: (lb.para(SATZ), lb.pic("VL01-1.png")))
    assert out.count("DOPPELT") == 1


def test_independent_text_caption_and_other_topics_stay_silent(kurs, capsys):
    def bauen(lb):
        lb.pic("VL01-1.png", hinweis=SATZ)
        lb.para("Die Projektion bleibt beim Training fest.")
        lb.glossar("Projektion", "Abbildung in einen kleineren Raum")
        lb.para("Bildunterschrift der Folie")
        lb.para("Bitte den Encoder genau erklären")
        lb.h_topic("Anderes Thema")
        lb.para(SATZ)

    out = _pruefe(_crop(kurs), capsys, bauen)
    assert "DOPPELT" not in out and "1 von 1 Bildern" in out


def test_omitted_image_and_clipped_label_are_no_duplicate(kurs, capsys):
    bilder = _crop(kurs)
    assert "DOPPELT" not in _pruefe(bilder, capsys, lambda lb: lb.para(SATZ))

    # Der Schnitt geht durch "Projektion": Das Wort ist im Bild nicht lesbar.
    _crop(kurs, "50,90,450,155", "VL02")
    out = _pruefe(bilder, capsys, lambda lb: (lb.pic("VL02-1.png"), lb.bullet("Projektion")))
    assert "DOPPELT" not in out


@pytest.fixture
def ohne_ocr(monkeypatch):
    monkeypatch.setattr(dubletten, "tessdata", lambda: None)


def _ocr(monkeypatch, zeilen):
    """Ersetzt Tesseract und zählt die Aufrufe."""
    aufrufe = []
    monkeypatch.setattr(dubletten, "tessdata", lambda: "tessdata")
    monkeypatch.setattr(dubletten, "_tesseract", lambda *a: aufrufe.append(a) or zeilen)
    return aufrufe


def _raster(kurs, tmp_path):
    pdf = tmp_path / "Raster.pdf"
    with fitz.open(kurs) as doc:
        bild = doc[0].get_pixmap(clip=(50, 90, 450, 200), annots=False, dpi=200)
        page = doc.new_page(width=600, height=400)
        page.insert_text((60, 80), "Eine Zeile aus dem PDF selbst")
        page.insert_image((50, 90, 450, 200), pixmap=bild)
        doc.delete_page(0)
        doc.save(pdf)
    return _crop(pdf, "50,60,450,200", "VL04")


def test_unreadable_images_are_named_with_a_reason(kurs, tmp_path, capsys, ohne_ocr):
    bilder = _raster(kurs, tmp_path)
    _crop(kurs)
    pix = fitz.Pixmap(fitz.csRGB, (0, 0, 300, 200), False)
    pix.clear_with(200)
    pix.save(f"{bilder}/eigen.png")
    pix.save(f"{bilder}/VL01-1.png")

    def bauen(lb):
        for name in ("eigen.png", "VL01-1.png", "VL04-1.png"):
            lb.pic(name)
        lb.para("Eine Zeile aus dem PDF selbst")

    out = _pruefe(bilder, capsys, bauen)
    assert "0 von 3 Bildern" in out and out.count("Tesseract fehlt") == 3
    assert out.count("DOPPELT") == 1 and "OCR gelesen" not in out


def test_ocr_reads_raster_and_foreign_images_once(kurs, tmp_path, capsys, monkeypatch):
    aufrufe = _ocr(monkeypatch, [SATZ])
    bilder = _raster(kurs, tmp_path)
    fitz.Pixmap(f"{bilder}/VL04-1.png").save(f"{bilder}/eigen.png")
    for _ in range(2):
        out = _pruefe(
            bilder, capsys, lambda lb: (lb.pic("VL04-1.png"), lb.pic("eigen.png"), lb.para(SATZ))
        )
        assert "2 von 2 Bildern" in out and "davon 2 per OCR" in out
        assert out.count("DOPPELT") == out.count("OCR gelesen") == 2
    # Beide Dateien haben denselben Inhalt, der zweite Lauf liest den Zwischenstand.
    assert len(aufrufe) == 1


def test_readable_crops_need_no_ocr(kurs, capsys, monkeypatch):
    aufrufe = _ocr(monkeypatch, [])
    _pruefe(_crop(kurs), capsys, lambda lb: lb.pic("VL01-1.png"))
    assert aufrufe == []


def test_image_without_recognised_text_stays_open(kurs, tmp_path, capsys, monkeypatch):
    _ocr(monkeypatch, [])
    out = _pruefe(_raster(kurs, tmp_path), capsys, lambda lb: lb.pic("VL04-1.png"))
    assert "0 von 1 Bildern" in out and "OCR findet keinen Text" in out


def test_missing_and_embedded_images_are_named(kurs, capsys):
    bilder = _crop(kurs)
    lb = LernblattHTML("Probe", img_dir=bilder)
    lb.pic("VL01-1.png")
    ziel = lb.save(ausgabe("Probe", "Lernblatt_Probe.html"), bundle=True)
    assert main(["check", ziel]) == 0
    assert "eingebettetes Bild" in capsys.readouterr().out
    lb.save(ziel)
    os.remove(f"{bilder}/VL01-1.png")
    assert main(["check", ziel]) == 0
    assert "Datei fehlt" in capsys.readouterr().out


def test_unreadable_file_does_not_stop_the_check(kurs, capsys, monkeypatch):
    monkeypatch.setattr(dubletten, "tessdata", lambda: "tessdata")
    bilder = _crop(kurs)
    ziel = ausgabe("Probe", "Lernblatt_Probe.html")
    with open(f"{bilder}/plan.svg", "w", encoding="utf-8") as fh:
        fh.write('<svg xmlns="http://www.w3.org/2000/svg"/>')
    with open(ziel, "w", encoding="utf-8") as fh:
        fh.write(f'<h3>T</h3><img src="bilder/plan.svg"><img src="bilder/VL01-1.png"><p>{SATZ}</p>')
    assert main(["check", ziel]) == 0
    out = capsys.readouterr().out
    assert "UNGEPRÜFT plan.svg: Bildformat nicht lesbar" in out and "DOPPELT   VL01-1.png" in out


@pytest.mark.skipif(not dubletten.tessdata(), reason="keine Tesseract-Sprachdaten")
def test_tesseract_reads_a_rendered_sentence(kurs, tmp_path, capsys):
    out = _pruefe(_raster(kurs, tmp_path), capsys, lambda lb: (lb.pic("VL04-1.png"), lb.para(SATZ)))
    assert "DOPPELT" in out and "OCR gelesen" in out


def test_the_record_stays_out_of_the_learner_output(kurs, capsys):
    bilder = _crop(kurs)
    record = json.loads(open(cache("Probe", "crops", "VL01-1.png.json"), encoding="utf-8").read())
    assert record["page"] == 1
    assert os.listdir(bilder) == ["VL01-1.png"]
    html = ausgabe("Probe", "Lernblatt_Probe.html")
    _pruefe(bilder, capsys, lambda lb: lb.pic("VL01-1.png"))
    assert "Deck.pdf" not in open(html, encoding="utf-8").read()


@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
def test_rotated_pages_record_the_visible_words(kurs, tmp_path, capsys, rotation):
    pdf = tmp_path / "Gedreht.pdf"
    with fitz.open(kurs) as doc:
        page = doc[0]
        page.set_cropbox((10, 20, 590, 390))
        page.set_rotation(rotation)
        # Rechteck um den Satz in der angezeigten Lage.
        r = (fitz.Rect(40, 85, 440, 105)) * page.rotation_matrix
        doc.save(pdf)
    r.normalize()
    bilder = _crop(pdf, ",".join(str(v) for v in r), "VL03")
    record = json.loads(open(cache("Probe", "crops", "VL03-1.png.json"), encoding="utf-8").read())
    assert " ".join(record["lines"]) == SATZ
    assert bilder


def test_crop_outside_a_course_still_works(kurs, tmp_path):
    ziel = tmp_path / "frei"
    args = ["--pdf", str(kurs), "--pages", "1", "--out", str(ziel), "--prefix", "X"]
    assert main(["crop", *args]) == 0
    assert (ziel / "X-1.png").is_file()
    assert not list(tmp_path.glob("Kurse/*/work/cache/crops"))
