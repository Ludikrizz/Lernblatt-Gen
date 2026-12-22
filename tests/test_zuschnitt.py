"""Automatische Crops dürfen keine Zeile durchtrennen."""

import pymupdf as fitz
import pytest

from lernblatt.analysis.annotations import inhalt
from lernblatt.sheet.render import zerschnitten
from lernblatt.sheet.slides import textbloecke


@pytest.fixture
def seite():
    with fitz.open() as doc:
        page = doc.new_page(width=700, height=540)
        page.draw_rect((200, 200, 400, 300), color=(0, 0, 0), fill=(0.6, 0.8, 1))
        yield page


def _crop(page, kasten):
    r = inhalt(page, fitz.Rect(kasten), set())[3]
    assert r is not None
    return r


def test_formula_fonts_do_not_inflate_the_line_height():
    """Cambria Math meldet eine Zeilenhöhe von rund dem Fünffachen der Schriftgröße."""

    class Seite:
        def extractDICT(self):
            span = {
                "text": "x=0",
                "size": 18.0,
                "bbox": (10, 60, 90, 150),
                "origin": (10, 120),
                "ascender": 3.3,
                "descender": -1.7,
            }
            zeile = {"dir": (1.0, 0.0), "bbox": (10, 60, 90, 150), "spans": [span]}
            return {"blocks": [{"type": 0, "bbox": (10, 60, 90, 150), "lines": [zeile]}]}

    [[(rect, text)]] = textbloecke(Seite())
    assert text == "x=0"
    assert (rect.x0, rect.x1) == (10, 90)
    assert 100 < rect.y0 < 108 and 123 < rect.y1 < 126


def test_vertical_text_keeps_its_box(seite):
    seite.insert_text((50, 400), "senkrecht", rotate=90)
    [[(rect, _)]] = textbloecke(seite.get_textpage())
    assert rect.height > 2 * rect.width


def test_a_label_across_the_box_edge_stays_whole(seite):
    seite.insert_text((410, 250), "Beschriftung neben der Grafik", fontsize=14)
    [[(zeile, _)]] = textbloecke(seite.get_textpage())
    crop = _crop(seite, (190, 190, zeile.x1 - 20, 310))
    assert crop.x1 >= zeile.x1
    assert zerschnitten(seite, crop) == []


def test_text_mostly_outside_the_box_is_left_out(seite):
    seite.insert_text((410, 250), "Label", fontsize=14)
    seite.insert_text((200, 312), "Quelle: Lehrbuch", fontsize=12)
    quelle = next(b[0][0] for b in textbloecke(seite.get_textpage()) if "Quelle" in b[0][1])
    seite.draw_rect((200, 200, 400, 306), color=(0, 0, 0), fill=(0.6, 0.8, 1))
    crop = _crop(seite, (190, 190, 500, quelle.y0 + 3))
    assert crop.y1 <= quelle.y0 + 1 and crop.y1 > 295
    assert zerschnitten(seite, crop) == []


def test_the_footer_never_joins_the_crop(seite):
    seite.draw_rect((200, 200, 400, 530), color=(0, 0, 0), fill=(0.6, 0.8, 1))
    seite.insert_text((410, 250), "Label", fontsize=14)
    seite.insert_text((150, 530), "Vorlesung im Wintersemester", fontsize=10)
    crop = _crop(seite, (140, 190, 500, 535))
    assert crop.y1 < 524


def test_only_the_boxed_lines_of_a_paragraph_are_taken(seite):
    zeilen = ["Erste Zeile", "Zweite Zeile", "Dritte Zeile", "Vierte Zeile"]
    seite.insert_text((410, 220), zeilen, fontsize=14)
    [block] = textbloecke(seite.get_textpage())
    assert len(block) == 4
    crop = _crop(seite, (190, 190, 600, block[1][0].y1 + 2))
    assert crop.y1 < block[2][0].y1 - 5


def test_an_image_at_the_box_edge_stays_whole():
    with fitz.open() as doc:
        page = doc.new_page(width=700, height=540)
        pix = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 40, 40), False)
        pix.set_rect(pix.irect, (200, 120, 60))
        page.insert_image((200, 200, 400, 400), pixmap=pix)
        _, _, crop, _ = inhalt(page, fitz.Rect(190, 190, 396, 410), set())
        assert crop == fitz.Rect(200, 200, 400, 400)
        # Wer nur die Hälfte umrahmt, meint die Hälfte.
        _, _, crop, _ = inhalt(page, fitz.Rect(190, 190, 300, 410), set())
        assert crop == fitz.Rect(200, 200, 300, 400)


def test_short_headings_above_a_graphic_belong_to_it(seite):
    seite.insert_text((230, 190), "Halluzination:", fontsize=12)
    seite.insert_text((230, 318), "Schrittweite", fontsize=12)
    [oben], [unten] = textbloecke(seite.get_textpage())
    crop = _crop(seite, (150, 100, 500, 450))
    assert crop.y0 <= oben[0].y0 and crop.y1 >= unten[0].y1


def test_paragraphs_and_the_next_heading_stay_outside(seite):
    seite.insert_text((200, 190), "Ein ganzer Satz über der Grafik ist keine Beschriftung.")
    seite.insert_text((230, 318), "Bemerkung:", fontsize=12)
    assert inhalt(seite, fitz.Rect(150, 100, 600, 450), set())[3] is None


def test_a_hanging_line_brings_the_start_of_its_sentence(seite):
    seite.insert_text((410, 190), "Tokenisierung: Text wird zerlegt in", fontsize=12)
    seite.insert_text((430, 205), "Tokens und Satzzeichen", fontsize=12)
    seite.insert_text((410, 175), "Ein anderer Punkt", fontsize=12)
    crop = _crop(seite, (150, 100, 690, 450))
    assert 176 < crop.y0 <= 181


def test_an_image_is_not_cut_to_drop_a_source_line():
    with fitz.open() as doc:
        page = doc.new_page(width=700, height=540)
        pix = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 40, 40), False)
        pix.set_rect(pix.irect, (200, 120, 60))
        page.insert_image((200, 200, 400, 400), pixmap=pix)
        page.insert_text((100, 400), "Quelle: Lehrbuch der Informatik, 2023", fontsize=12)
        [[(quelle, _)]] = textbloecke(page.get_textpage())
        crop = _crop(page, (190, 190, 410, quelle.y0 + 3))
        assert crop.y1 >= 400 and crop.contains(quelle)


def test_brackets_and_fraction_bars_are_no_graphic():
    with fitz.open() as doc:
        page = doc.new_page(width=700, height=540)
        page.insert_text((100, 200), "f(x, y, z)", fontsize=18)
        [[(zeile, _)]] = textbloecke(page.get_textpage())
        klammer = page.new_shape()
        for x in (zeile.x0 - 2, zeile.x1):
            klammer.draw_bezier((x, 184), (x + 2, 188), (x + 2, 200), (x, 204))
        klammer.finish(fill=(0, 0, 0), color=None)
        klammer.commit()
        kasten = fitz.Rect(80, 150, 400, 250)
        assert inhalt(page, kasten, set())[1:] == ([], None, None)
        # Farbig hinterlegter Text ist dagegen eine Aussage der Folie.
        page.draw_rect(zeile, color=None, fill=(0, 0.7, 1), overlay=False)
        assert len(inhalt(page, kasten, set())[1]) == 1


def test_a_sliver_of_a_neighbouring_image_is_no_graphic():
    with fitz.open() as doc:
        page = doc.new_page(width=700, height=540)
        pix = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 40, 40), False)
        pix.set_rect(pix.irect, (200, 120, 60))
        page.insert_image((200, 200, 400, 400), pixmap=pix)
        page.draw_rect((100, 100, 200, 180), color=(1, 1, 1), fill=(1, 1, 1))
        assert inhalt(page, fitz.Rect(50, 50, 450, 206), set())[1] == []


def test_a_row_of_column_headings_is_not_one_long_line(seite):
    for x, text in ((205, "x=0"), (290, "x=1"), (365, "alle")):
        seite.insert_text((x, 190), text, fontsize=12)
    kopf = textbloecke(seite.get_textpage())[0][0][0]
    assert _crop(seite, (150, 100, 500, 450)).y0 <= kopf.y0


def test_a_block_that_starts_mid_sentence_keeps_its_first_line(seite):
    seite.insert_text((410, 175), "Encoder: bildet Embeddings auf eine", fontsize=12)
    # Ein Block aus eingerückter Folgezeile und dem nächsten Punkt am linken Rand.
    seite.insert_text((430, 190), "Schablone ab", fontsize=12)
    seite.insert_text((410, 206), "Der nächste Punkt der Folie", fontsize=12)
    bloecke = textbloecke(seite.get_textpage())
    assert _crop(seite, (150, 100, 690, 450)).y0 <= bloecke[0][0][0].y0
