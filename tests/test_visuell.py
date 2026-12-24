"""Eingebrannte Rahmen und Textmarker werden als Kandidaten gemeldet, nie als Markierung."""

import io

import pymupdf as fitz
import pytest
from PIL import Image

from lernblatt.analysis.annotations import lies
from lernblatt.analysis.visuell import kandidaten

ROT, GELB = (0.98, 0.19, 0.18), (1, 0.96, 0)
RAHMEN = (60, 100, 400, 260)


def _seite(doc, rahmen=RAHMEN, marker=True):
    page = doc.new_page(width=600, height=400)
    page.insert_text((70, 60), "TF-IDF", fontsize=16)
    page.insert_text((80, 150), "Inhalt im Kasten")
    if rahmen:
        an = page.add_rect_annot(rahmen)
        an.set_colors(stroke=ROT)
        an.set_border(width=2)
        an.update()
    if marker:
        an = page.add_highlight_annot(page.search_for("TF-IDF")[0])
        an.set_colors(stroke=GELB)
        an.update()
    return page


def _nah(a, b, tol=6):
    return all(abs(x - y) <= tol for x, y in zip(a, b, strict=True))


@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
def test_baked_frame_and_marker_are_found_in_unrotated_points(rotation):
    with fitz.open() as doc:
        page = _seite(doc)
        wort = tuple(page.search_for("TF-IDF")[0])
        page.set_cropbox((20, 10, 590, 390))
        page.set_rotation(rotation)
        doc.bake()
        funde, vollstaendig = kandidaten(doc[0])
    assert vollstaendig
    assert [art for art, _ in funde] == ["Rahmen", "Textmarker"]
    assert _nah(funde[0][1], (40, 90, 380, 250))
    assert _nah(funde[1][1], [v - d for v, d in zip(wort, (20, 10, 20, 10), strict=True)], 8)


def test_compressed_scan_is_searched_too():
    with fitz.open() as doc:
        pix = _seite(doc).get_pixmap(dpi=110)
        puffer = io.BytesIO()
        Image.frombytes("RGB", (pix.w, pix.h), pix.samples).save(puffer, "JPEG", quality=45)
        scan = doc.new_page(width=600, height=400)
        scan.insert_image(scan.rect, stream=puffer.getvalue())
        funde, _ = kandidaten(scan)
    assert [art for art, _ in funde] == ["Rahmen", "Textmarker"]
    assert _nah(funde[0][1], RAHMEN)


def test_decoration_and_native_marks_are_no_candidates():
    with fitz.open() as doc:
        page = _seite(doc)
        page.insert_text((80, 300), "Roter Text im Folientext", color=(1, 0, 0))
        page.draw_line((40, 350), (560, 350), color=(1, 0, 0), width=2)
        page.draw_rect((450, 120, 560, 200), color=(1, 0, 0), fill=(1, 0, 0))
        page.draw_rect((450, 220, 560, 280), color=(0, 0, 1), width=2)
        assert kandidaten(page) == ([], True)


def test_too_many_coloured_spots_are_reported_as_incomplete():
    with fitz.open() as doc:
        page = doc.new_page(width=600, height=400)
        for x in range(10, 590, 12):
            for y in range(10, 390, 12):
                page.draw_rect((x, y, x + 3, y + 3), color=None, fill=(1, 0, 0))
        assert kandidaten(page) == ([], False)


def _hinweise(tmp_path, bauen):
    pdf = tmp_path / "deck.pdf"
    with fitz.open() as doc:
        bauen(doc)
        doc.save(pdf)
    marks, seiten = lies(pdf)
    return marks, [s.get("review", "") for s in seiten]


def test_review_names_the_baked_marks(tmp_path):
    def bauen(doc):
        _seite(doc)
        doc.bake()

    marks, [hinweis] = _hinweise(tmp_path, bauen)
    assert marks == []
    assert "Rahmen" in hinweis and "Textmarker" in hinweis and "Eingebrannte" in hinweis


def test_clean_page_needs_no_review_if_the_deck_has_native_marks(tmp_path):
    def bauen(doc):
        _seite(doc)
        doc.new_page(width=600, height=400).insert_text((70, 60), "Nicht markiert")

    marks, hinweise = _hinweise(tmp_path, bauen)
    assert len(marks) == 2 and hinweise == ["", ""]


def test_a_deck_without_native_marks_gets_one_hint(tmp_path):
    def bauen(doc):
        for _ in range(3):
            doc.new_page(width=600, height=400).insert_text((70, 60), "Nicht markiert")

    hinweise = _hinweise(tmp_path, bauen)[1]
    assert "Eingebrannte" in hinweise[0] and hinweise[1:] == ["", ""]


def test_baked_frame_next_to_native_marks_is_named(tmp_path):
    def bauen(doc):
        _seite(doc, marker=False)
        doc.bake()
        page = doc[0]
        page.add_highlight_annot(page.search_for("TF-IDF")[0])

    marks, [hinweis] = _hinweise(tmp_path, bauen)
    assert [m["typ"] for m in marks] == ["Highlight"]
    assert "Rahmen" in hinweis and "Textmarker" not in hinweis


def test_repeated_template_frame_is_ignored(tmp_path):
    def bauen(doc):
        for _ in range(5):
            _seite(doc, marker=False)
        doc.bake()
        page = doc[0]
        page.add_highlight_annot(page.search_for("TF-IDF")[0])

    assert _hinweise(tmp_path, bauen)[1] == [""] * 5


@pytest.mark.parametrize(
    "rahmen",
    [[(5, 100, 640, 260)], [(40, 100, 300, 260), (300, 100, 500, 330)]],
    ids=["über den Seitenrand", "zwei berühren sich"],
)
def test_open_or_touching_frames_are_reported_as_lines(rahmen):
    with fitz.open() as doc:
        page = doc.new_page(width=600, height=400)
        for rect in rahmen:
            page.draw_rect(rect, color=ROT, width=2)
        funde, _ = kandidaten(page)
    assert [art for art, _ in funde] == ["Rote Linien"]


@pytest.mark.parametrize("farbe", [(1, 0.6, 0), (1, 0.8, 0.2), (0.6, 0.8, 0), (1, 1, 0.6)])
def test_orange_and_pale_slide_shapes_are_no_marker(farbe):
    with fitz.open() as doc:
        page = _seite(doc, rahmen=None, marker=False)
        page.draw_rect((100, 200, 220, 230), fill=farbe, color=None)
        assert kandidaten(page) == ([], True)


@pytest.mark.parametrize("deckkraft", [1, 0.7, 0.5])
def test_a_transparent_marker_is_still_found(deckkraft):
    with fitz.open() as doc:
        page = _seite(doc, rahmen=None, marker=False)
        an = page.add_highlight_annot(page.search_for("TF-IDF")[0])
        an.set_colors(stroke=GELB)
        an.set_opacity(deckkraft)
        an.update()
        doc.bake()
        assert [art for art, _ in kandidaten(doc[0])[0]] == ["Textmarker"]
