"""Text aus einem Folien-Crop soll nicht noch einmal als HTML im selben Thema stehen."""

import json
import os

import pymupdf as fitz
import pytest

from lernblatt.cli import main
from lernblatt.paths import ausgabe, cache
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


def test_unknown_or_changed_images_are_named(kurs, capsys):
    bilder = _crop(kurs)
    pix = fitz.Pixmap(fitz.csRGB, (0, 0, 300, 200), False)
    pix.clear_with(200)
    pix.save(f"{bilder}/eigen.png")
    pix.save(f"{bilder}/VL01-1.png")
    out = _pruefe(bilder, capsys, lambda lb: (lb.pic("eigen.png"), lb.pic("VL01-1.png")))
    assert "0 von 2 Bildern" in out and "eigen.png" in out and "VL01-1.png" in out


def test_text_inside_a_raster_image_is_reported_as_unread(kurs, tmp_path, capsys):
    pdf = tmp_path / "Raster.pdf"
    with fitz.open(kurs) as doc:
        bild = doc[0].get_pixmap(clip=(50, 90, 450, 200), annots=False)
        page = doc.new_page(width=600, height=400)
        page.insert_text((60, 80), SATZ)
        page.insert_image((50, 90, 450, 200), pixmap=bild)
        doc.delete_page(0)
        doc.save(pdf)
    bilder = _crop(pdf, "50,60,450,200", "VL04")
    out = _pruefe(bilder, capsys, lambda lb: (lb.pic("VL04-1.png"), lb.para(SATZ)))
    assert out.count("DOPPELT") == 1
    assert "0 von 1 Bildern" in out and "UNGEPRÜFT VL04-1.png: Text im Rasterbild" in out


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
    assert not list(tmp_path.glob("data/*/work/cache/crops"))
