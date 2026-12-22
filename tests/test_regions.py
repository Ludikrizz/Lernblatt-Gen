import hashlib
import json

import pymupdf as fitz

from lernblatt.analysis.regions import build_index


def test_rotated_crop_and_prompt(tmp_path):
    path = tmp_path / "deck.pdf"
    with fitz.open() as doc:
        page = doc.new_page(width=480, height=360)
        page.insert_text((60, 60), "Überblick")
        page = doc.new_page(width=480, height=360)
        page.insert_text((80, 90), "RATE")
        page.insert_text((80, 140), "RATE")
        page.insert_text((80, 190), "Folie")
        page.draw_circle((300, 140), 30)
        page.add_highlight_annot(page.search_for("RATE")[1])
        page.add_rect_annot((240, 90, 365, 190))
        page.add_freetext_annot((75, 181, 220, 220), "Erkläre RATE")
        page.set_cropbox((10, 20, 455, 350))
        page.set_rotation(90)
        doc.save(path)

    marks = []
    with fitz.open(path) as doc:
        page = doc[1]
        for i, annot in enumerate(page.annots(), 1):
            marks.append(
                {
                    "seite": 2,
                    "id": f"m{i}",
                    "rolle": ["Textmarker", "Kasten", "Notiz"][i - 1],
                    "rect": tuple(round(x) for x in annot.rect),
                    "text": annot.info["content"],
                }
            )
    marks[2].update(frame=[50, 150, 300, 215], actions=[{"kind": "explain"}], target_ids=["m1"])
    md = "<!-- Seite 1 -->\nÜberblick\n\n<!-- Seite 2 -->\nRATE RATE Folie Erkläre RATE\n"
    index = build_index(str(path), "VL_deck", md, set(), marks)
    assert index == build_index(str(path), "VL_deck", md, set(), marks)
    assert (
        json.loads(json.dumps(index))["revision"] == hashlib.sha256(path.read_bytes()).hexdigest()
    )
    assert index["document_id"] == "VL_deck"
    first, second = index["pages"]
    assert first["marks"] == [] and first["page"] == 1
    assert (second["rotation"], second["width"], second["height"]) == (90, 445, 330)
    marker, box, note = second["marks"]
    assert "span_ids" not in marks[2]
    assert note.items() >= marks[2].items()
    spans = second["spans"]
    rates = [s for s in spans if s["text"] == "RATE"]
    assert len(rates) == 3
    assert all(s["markdown"]["status"] == "ambiguous" for s in rates)
    assert all(s["markdown"]["start"] is None for s in rates)
    assert marker["span_ids"] == [rates[1]["id"]]
    assert 69 < rates[1]["rect"][0] < 71 and 107 < rates[1]["rect"][1] < 109
    assert box["figure_ids"] == [second["figures"][0]["id"]]
    assert len(second["figures"]) == 1
    assert next(s for s in spans if s["text"] == "Folie")["role"] == "fact"
    prompts = [s for s in spans if s["role"] == "prompt"]
    assert [s["text"] for s in prompts] == ["Erkläre", "RATE"]
    assert note["span_ids"] == [s["id"] for s in prompts]
    pos = md.index("Erkläre")
    assert prompts[0]["markdown"] == {"status": "exact", "start": pos, "end": pos + 7}
    assert "prompt_ambiguous" in second["review"]


def test_slim_highlight_marks_only_its_own_line(tmp_path):
    path = tmp_path / "slim.pdf"
    with fitz.open() as doc:
        page = doc.new_page()
        page.insert_text((80, 90), "TF-IDF")
        page.insert_text((80, 100), "Nachbarzeile")
        word = page.search_for("TF-IDF")[0]
        middle = (word.y0 + word.y1) / 2
        slim = fitz.Rect(word.x0, middle - 3, word.x1, middle + 3)
        annot = page.add_highlight_annot(slim)
        rect = tuple(round(x) for x in annot.rect)
        doc.save(path)
    mark = {"seite": 1, "id": "m1", "rolle": "Textmarker", "rect": rect, "text": "TF-IDF"}
    md = "<!-- Seite 1 -->\nTF-IDF\nNachbarzeile\n"
    page = build_index(str(path), "VL_slim", md, set(), [mark])["pages"][0]
    texts = {s["id"]: s["text"] for s in page["spans"]}
    assert [texts[i] for i in page["marks"][0]["span_ids"]] == ["TF-IDF"]
    assert page["review"] == []


def test_ocr_and_baked_prompt_are_not_native_evidence(tmp_path):
    path = tmp_path / "scan.pdf"
    with fitz.open() as doc:
        page = doc.new_page(width=200, height=200)
        pix = fitz.Pixmap(fitz.csRGB, (0, 0, 10, 10), False)
        pix.clear_with(255)
        page.insert_image(page.rect, pixmap=pix)
        page.add_freetext_annot((20, 60, 165, 100), "Erkläre")
        page = doc.new_page()
        page.insert_text((45, 50), "Bitte Beispiel ergänzen")
        doc.save(path)
    md = "<!-- Seite 1 -->\nScantext Erkläre\n\n<!-- Seite 2 -->\nBitte Beispiel ergänzen\n"
    scan, baked = build_index(str(path), "VL_scan", md, {0}, [])["pages"]
    assert {"no_native_text", "ocr_fallback", "possible_scan"} <= set(scan["review"])
    assert [s["text"] for s in scan["spans"]] == ["Erkläre"]
    assert scan["spans"][0]["markdown"] == {"status": "ocr_fallback", "start": None, "end": None}
    assert "possible_baked_prompt" in baked["review"]
    assert [s["role"] for s in baked["spans"]] == ["review"] * 3


def test_single_markdown_occurrence_may_belong_to_slide(tmp_path):
    path = tmp_path / "note.pdf"
    with fitz.open() as doc:
        page = doc.new_page()
        page.insert_text((80, 90), "Rate.")
        page.add_freetext_annot((75, 181, 250, 220), "RATE Beispiel")
        doc.save(path)
    md = "<!-- Seite 1 -->\nRATE Gegenbeispiel\n"
    page = build_index(str(path), "VL_note", md, set(), [])["pages"][0]
    note_words = [s for s in page["spans"] if s["role"] == "prompt"]
    assert [s["markdown"]["status"] for s in note_words] == ["ambiguous", "unmatched"]
    assert all(s["markdown"]["start"] is None for s in note_words)
