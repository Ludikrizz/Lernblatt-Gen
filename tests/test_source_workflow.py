"""Prüft die privaten Extrakte über die regulären CLI-Einstiegspunkte."""

import hashlib
import json

import pdf_inspector as pi
import pymupdf as pdf
import pytest

from lernblatt.analysis import extract, graph
from lernblatt.cli import main


@pytest.fixture
def course(tmp_path, monkeypatch):
    monkeypatch.setenv("LERNBLATT_ROOT", str(tmp_path))
    folder = tmp_path / "data" / "Probe"
    slides = folder / "sources" / "slides"
    slides.mkdir(parents=True)
    with pdf.open() as doc:
        p = doc.new_page(width=600, height=440)
        p.insert_text((30, 55), "ALPHA", fontsize=18)
        p.add_highlight_annot(p.search_for("ALPHA")[0])
        p.add_freetext_annot(
            (190, 25, 490, 65), "Explain ALPHA and calculate", text_color=(1, 0, 0)
        )
        for rect in [(188, 23, 492, 67), (25, 115, 550, 265)]:
            a = p.add_rect_annot(rect)
            a.set_colors(stroke=(1, 0, 0))
            a.update()
        p.insert_text((40, 145), "Separate body paragraph")
        p.insert_text((40, 190), "RATE")
        p.insert_text((40, 300), "RATE remains useful")
        doc.save(slides / "Deck.pdf")
    return folder


def test_prompt_workflow(course):
    work = course / "work"
    plan = work / "planning" / "themenliste.md"
    plan.parent.mkdir(parents=True)
    plan.write_text("Freigegeben", encoding="utf-8")
    path = course / "sources" / "slides" / "Deck.pdf"
    cache = work / "cache"
    index = cache / "regions" / "VL_Deck.json"
    assert main(["annots", "Probe"]) == 0
    report = (cache / "markierungen.md").read_text(encoding="utf-8")
    assert sum(line.startswith("**Kasten**") for line in report.splitlines()) == 1
    assert main(["extract", "Probe"]) == 0
    markdown = (cache / "text" / "VL_Deck.md").read_text(encoding="utf-8")
    raw = pi.extract_pages_markdown(str(path)).pages[0].markdown
    assert raw and raw.strip() in markdown
    first = index.read_bytes()
    data = json.loads(first)
    assert data["document_id"] == "VL_Deck"
    assert data["revision"] == hashlib.sha256(path.read_bytes()).hexdigest()
    page = data["pages"][0]
    assert page["page"] == 1
    marks = {m["rolle"]: m for m in page["marks"]}
    assert len(page["marks"]) == 3
    assert "Separate body" in marks["Kasten"]["text"]
    note = marks["Notiz"]
    assert not note.get("crop") and note["frame"]
    assert note["target_ids"] == [marks["Textmarker"]["id"]]
    assert {a["kind"] for a in note["actions"]} == {"explain", "calculate"}
    spans = {s["id"]: s for s in page["spans"]}
    assert any("ALPHA" in spans[i]["text"] for i in marks["Textmarker"]["span_ids"])
    assert main(["extract", "Probe"]) == 0
    assert index.read_bytes() == first
    counted = "".join(text for *_, text in graph.pages("Probe"))
    assert "ALPHA" in counted and "Explain" not in counted
    assert plan.read_text(encoding="utf-8") == "Freigegeben"
    assert not (course / "output").exists()


def test_changed_pdf_and_interrupted_rebuild(course, monkeypatch):
    pdf_path = course / "sources" / "slides" / "Deck.pdf"
    index = course / "work" / "cache" / "regions" / "VL_Deck.json"
    assert main(["extract", "Probe"]) == 0
    before = json.loads(index.read_bytes())
    with pdf.open(pdf_path) as doc:
        doc.new_page().insert_text((20, 50), "Second page")
        doc.saveIncr()
    assert main(["extract", "Probe"]) == 0
    after = json.loads(index.read_bytes())
    assert after["revision"] != before["revision"]
    assert [page["page"] for page in after["pages"]] == [1, 2]

    def interrupted(*args):
        raise OSError("read failure")

    monkeypatch.setattr(extract, "write_markdown", interrupted)
    with pytest.raises(OSError, match="read failure"):
        main(["extract", "Probe"])
    assert not index.exists()


def test_flattened_and_raster_marks_are_flagged_not_linked(course, monkeypatch):
    slides = course / "sources" / "slides"
    with pdf.open(slides / "Deck.pdf") as doc:
        doc.bake()
        pixmap = doc[0].get_pixmap()
        scan = doc.new_page(width=600, height=440)
        scan.insert_image(scan.rect, pixmap=pixmap)
        doc.save(slides / "Flach.pdf")
    monkeypatch.setattr(
        extract,
        "_ocr_markdown",
        lambda _, pages: ({p: "Explain ALPHA and calculate" for p in pages if p == 1}, []),
    )
    assert main(["extract", "Probe"]) == 0
    assert main(["annots", "Probe"]) == 0
    cache = course / "work" / "cache"
    flat, raster = json.loads((cache / "regions" / "VL_Flach.json").read_bytes())["pages"]
    assert flat["marks"] == raster["marks"] == []
    assert any("Eingebrannte Markierungen" in r for r in flat["review"])
    assert {"ocr_fallback", "possible_scan", "no_native_text"} <= set(raster["review"])
    report = (cache / "markierungen.md").read_text(encoding="utf-8").split("VL · Flach.pdf")[1]
    assert "**Prüfen (p1):**" in report and "**Prüfen (p2):**" in report


def test_graph_uses_only_exact_prompt_offsets(course):
    cache = course / "work" / "cache"
    text = cache / "text" / "VL_Deck.md"
    index = cache / "regions" / "VL_Deck.json"
    text.parent.mkdir(parents=True)
    index.parent.mkdir()
    markdown = "<!-- Seite 1 -->\nExplain ALPHA\n<!-- Seite 2 -->\nExplain ALPHA"
    text.write_text(markdown, encoding="utf-8")
    start = markdown.index("Explain")
    spans = [
        {
            "role": "prompt",
            "text": "„Explain:",
            "markdown": {"status": "exact", "start": start, "end": start + 7},
        },
        {"role": "prompt", "text": "ALPHA", "markdown": {"status": "ambiguous"}},
    ]
    index.write_text(
        json.dumps(
            {
                "markdown_sha256": hashlib.sha256(markdown.encode()).hexdigest(),
                "pages": [{"spans": spans}, {"spans": []}],
            }
        ),
        encoding="utf-8",
    )
    assert [t.strip() for _, _, _, t in graph.pages("Probe")] == ["ALPHA", "Explain ALPHA"]
    assert text.read_text(encoding="utf-8") == markdown
    text.write_text("Changed\n" + markdown, encoding="utf-8")
    with pytest.raises(ValueError, match="extract"):
        list(graph.pages("Probe"))


def test_graph_warns_when_the_index_is_missing(course, capsys):
    text = course / "work" / "cache" / "text" / "VL_Deck.md"
    text.parent.mkdir(parents=True)
    text.write_text("<!-- Seite 1 -->\nExplain ALPHA", encoding="utf-8")
    assert [t.strip() for *_, t in graph.pages("Probe")] == ["Explain ALPHA"]
    assert "WARN kein Index VL_Deck.json" in capsys.readouterr().err


def test_ocr_does_not_change_the_line_heights_of_later_decks(tmp_path):
    def hoehe():
        with pdf.open() as doc:
            page = doc.new_page()
            page.insert_text((50, 100), "Zeile", fontsize=20, fontname="symb")
            return page.get_text("words")[0][:4]

    vorher = hoehe()
    with pdf.open() as doc:
        doc.new_page().draw_rect((50, 50, 400, 400), fill=(0.5, 0.6, 0.9))
        doc.save(tmp_path / "bild.pdf")
    extract.write_markdown(str(tmp_path / "bild.pdf"), str(tmp_path / "bild.md"))
    assert pdf.TOOLS.unset_quad_corrections() in (0, False)
    assert hoehe() == vorher
