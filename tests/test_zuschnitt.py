"""Automatische Crops dürfen keine Zeile durchtrennen."""

import pymupdf as fitz
import pytest
from PIL import Image

from lernblatt.analysis.annotations import inhalt
from lernblatt.sheet import render
from lernblatt.sheet.render import zerschnitten
from lernblatt.sheet.slides import content_rect, template_pfade, textbloecke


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
    assert not any("Textblock" in m for m in zerschnitten(seite, crop))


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


def _bild(farbe):
    pix = fitz.Pixmap(fitz.csRGB, (0, 0, 8, 8))
    pix.set_rect(pix.irect, farbe)
    return pix


def test_a_repeated_background_image_is_no_graphic():
    """Manche Vorlagen zeichnen den Folienhintergrund als Bildstreifen auf jede Seite."""
    with fitz.open() as doc:
        for nr in range(4):
            page = doc.new_page(width=700, height=540)
            page.insert_image((20, 100, 690, 220), pixmap=_bild((200, 210, 240)), keep_proportion=0)
            page.insert_text((80, 160), f"Nur Text im Kasten {nr}")
        page.insert_image((400, 300, 500, 380), pixmap=_bild((9, 9, 9)))
        template = template_pfade(doc)
        assert inhalt(doc[0], fitz.Rect(70, 120, 600, 200), template)[1:] == ([], None, None)
        [bild] = inhalt(page, fitz.Rect(70, 120, 600, 400), template)[1]
        assert (bild.x0, bild.x1) == (410, 490) or bild.x0 >= 400


def test_scanned_pages_of_equal_size_stay_graphics():
    with fitz.open() as doc:
        for nr in range(4):
            page = doc.new_page(width=700, height=540)
            page.insert_image(page.rect, pixmap=_bild((nr, 90, 90)), keep_proportion=0)
        assert len(inhalt(page, fitz.Rect(70, 120, 600, 400), template_pfade(doc))[1]) == 1


def _leer():
    return fitz.open().new_page(width=700, height=540)


def test_a_table_of_thin_lines_is_one_graphic():
    page = _leer()
    page.draw_line((90, 150), (500, 150))
    page.draw_line((200, 120), (200, 300))
    page.insert_text((100, 140), "Spieler")
    page.insert_text((100, 200), "mogelt")
    page.insert_text((300, 200), "(5,0)")
    _, teile, _, crop = inhalt(page, fitz.Rect(80, 100, 600, 320), set())
    assert [(round(r.x0), round(r.x1)) for r in teile] == [(90, 500)]
    assert crop is None or crop.y1 >= 300


def test_underlines_and_separators_are_no_graphic():
    page = _leer()
    page.insert_text((100, 140), "Unterstrichener Begriff")
    breite = page.search_for("Unterstrichener Begriff")[0].x1
    page.draw_line((100, 143), (breite, 143))
    page.draw_line((90, 250), (600, 250))
    assert inhalt(page, fitz.Rect(80, 100, 650, 320), set())[1] == []


def test_an_arrow_beside_a_graphic_belongs_to_it(seite):
    seite.draw_line((160, 250), (195, 250))
    assert _crop_oder_huelle(seite, (100, 190, 450, 310)).x0 <= 160


def _crop_oder_huelle(page, kasten):
    _, _, huelle, beschriftet = inhalt(page, fitz.Rect(kasten), set())
    return beschriftet or huelle


@pytest.mark.parametrize("flaechen", [1, 2])
def test_a_coloured_panel_behind_text_is_no_graphic(flaechen):
    page = _leer()
    for i in range(flaechen):
        page.draw_rect((90, 120 + 80 * i, 500, 170 + 80 * i), fill=(0.8, 0.9, 1), color=None)
        page.insert_text((100, 150 + 80 * i), "Ein ganzer Satz auf farbigem Grund")
    text, teile, *_ = inhalt(page, fitz.Rect(80, 100, 600, 320), set())
    assert teile == [] and "farbigem Grund" in text


def test_boxes_joined_by_an_arrow_stay_a_graphic():
    page = _leer()
    for x in (90, 350):
        page.draw_rect((x, 120, x + 180, 170), fill=(0.8, 0.9, 1))
        page.insert_text((x + 5, 150), "Agent nimmt Umwelt wahr")
    page.draw_line((270, 145), (350, 145))
    assert len(inhalt(page, fitz.Rect(80, 100, 600, 320), set())[1]) >= 2


def test_an_empty_or_short_labelled_shape_stays_a_graphic(seite):
    seite.insert_text((250, 250), "Agent")
    assert len(inhalt(seite, fitz.Rect(190, 190, 410, 310), set())[1]) == 1


def test_labels_at_both_ends_of_an_arrow_stay_with_it():
    page = _leer()
    page.insert_text((180, 140), "Auftrag")
    page.draw_line((200, 145), (200, 200))
    page.draw_polyline([(192, 200), (208, 200), (200, 218), (192, 200)], fill=(0, 0, 0))
    page.insert_text((260, 180), "bestimmt, welcher Dienst den Auftrag bekommt")
    page.insert_text((180, 232), "Dienst")
    crop = _crop_oder_huelle(page, (100, 100, 600, 300))
    assert crop.y0 <= 132 and crop.y1 >= 232


def test_auto_crop_leaves_the_slide_master_out():
    with fitz.open() as doc:
        for nr in range(5):
            page = doc.new_page(width=720, height=540)
            page.draw_rect((0, 510, 720, 540), fill=(0.4, 0.6, 0.8), color=None)
            page.draw_rect((0, 100, 12, 480), fill=(0.4, 0.6, 0.8), color=None)
            page.insert_text((200, 530), f"Dr. Beispiel, Folie {nr}", fontsize=10)
            page.insert_text((40, 60), f"Titel {nr}", fontsize=28)
            page.insert_text((60, 200), "Inhalt der Folie", fontsize=14)
        ohne = content_rect(doc[2])
        crop = content_rect(doc[2], template=template_pfade(doc))
    assert ohne.y1 > 510
    assert crop.y1 < 230 and crop.x0 > 40 and crop.y0 > 150


@pytest.mark.parametrize(("grau", "bleibt"), [(230, False), (40, True)])
def test_a_light_slide_background_is_left_out_of_the_crop(tmp_path, grau, bleibt):
    grund = fitz.Pixmap(fitz.csRGB, (0, 0, 72, 54))
    grund.set_rect(grund.irect, (grau, grau, grau))
    foto = fitz.Pixmap(fitz.csRGB, (0, 0, 20, 20))
    foto.set_rect(foto.irect, (200, 30, 30))
    with fitz.open() as doc:
        for nr in range(4):
            page = doc.new_page(width=720, height=540)
            page.insert_image(page.rect, pixmap=grund)
            if nr == 1:
                page.insert_image((300, 200, 400, 300), pixmap=foto)
        doc.save(tmp_path / "a.pdf")
    args = ["--pdf", str(tmp_path / "a.pdf"), "--pages", "2", "--out", str(tmp_path)]
    render.main([*args, "--prefix", "x", "--rect", "200,100,500,400"])
    with Image.open(tmp_path / "x-2.png") as bild:
        assert bild.getpixel((5, 5)) == ((grau,) * 3 if bleibt else (255, 255, 255))
        assert bild.getpixel((bild.width // 2, bild.height // 2)) == (200, 30, 30)


def test_only_visible_content_across_the_edge_counts_as_cut():
    bild = fitz.Pixmap(fitz.csRGB, (0, 0, 100, 100))
    bild.clear_with(255)
    bild.set_rect((40, 40, 60, 60), (0, 0, 0))
    with fitz.open() as doc:
        page = doc.new_page(width=700, height=540)
        page.insert_image((100, 100, 300, 300), pixmap=bild)  # schwarz nur 180 bis 220
        page.draw_line((400, 200), (500, 200))
        # Der weiße Bildrand darf fehlen, das Quadrat und die Linie nicht.
        assert zerschnitten(page, fitz.Rect(150, 150, 390, 250)) == []
        links = "Schrift oder Grafik läuft über den Rand: links"
        assert zerschnitten(page, fitz.Rect(200, 150, 390, 250)) == [links]
        assert zerschnitten(page, fitz.Rect(450, 150, 600, 250)) == [links]
        # Nur der Kopf der Folie zählt als Vorlage, nicht der Hintergrund hinter dem Inhalt.
        page.draw_line((400, 50), (500, 50))
        kopf, mitte = (400, 50, 500, 50), (400, 200, 500, 200)
        assert zerschnitten(page, fitz.Rect(450, 20, 600, 90), {kopf}) == []
        assert zerschnitten(page, fitz.Rect(450, 150, 600, 250), {mitte}) == [links]


def test_a_line_that_is_only_touched_is_no_cut_but_a_split_paragraph_is():
    with fitz.open() as doc:
        page = doc.new_page(width=700, height=540)
        page.insert_text((100, 200), ["Erste Zeile", "Zweite Zeile", "Dritte Zeile"], fontsize=14)
        [zeilen] = textbloecke(page.get_textpage())
        block = fitz.Rect(90, zeilen[0][0].y0 - 5, 300, zeilen[-1][0].y1 + 5)
        assert zerschnitten(page, block) == []
        nur_beruehrt = fitz.Rect(90, 100, 300, zeilen[0][0].y0 + 1)
        assert zerschnitten(page, nur_beruehrt) == []
        geteilt = fitz.Rect(90, 100, 300, zeilen[1][0].y0)
        assert "Textblock nur zu" in zerschnitten(page, geteilt)[0]


def test_a_course_without_images_passes_but_a_wrong_path_does_not(tmp_path, capsys):
    from lernblatt.cli import main

    main(["check", str(tmp_path / "bilder")])
    assert "nichts zu prüfen" in capsys.readouterr().out
    with pytest.raises(SystemExit, match="Ordner fehlt"):
        main(["check", str(tmp_path / "tippfehler" / "bilder")])
