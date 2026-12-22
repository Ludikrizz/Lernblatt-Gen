"""Native PDF notes stay separate from the slide evidence they refer to."""

import pymupdf as fitz
import pytest

from lernblatt.analysis.annotations import lies, write_report
from lernblatt.analysis.prompts import LinkableMark, actions_for


def test_framed_note_in_a_body_box_targets_the_named_highlight(tmp_path):
    pdf = tmp_path / "deck.pdf"
    wortlaut = "Erkläre TF-IDF, z.B. mit einer Beispielrechnung."
    with fitz.open() as doc:
        page = doc.new_page(width=700, height=450)
        page.insert_text((32, 63), "TF-IDF")
        page.insert_text((175, 103), "NEARBY")
        page.insert_text((90, 177), "Body paragraph")
        for begriff in ("TF-IDF", "NEARBY"):
            page.add_highlight_annot(page.search_for(begriff)[0])
        page.add_rect_annot((162, 34, 434, 74)).set_colors(stroke=(0, 0, 1))
        page.add_freetext_annot((168, 37, 432, 70), wortlaut, text_color=(0, 0, 0))
        page.add_rect_annot((80, 29, 650, 310))
        doc.save(pdf)

    marks, seiten = lies(pdf)
    highlights = [m for m in marks if m["rolle"] == "Textmarker"]
    note = next(m for m in marks if m["rolle"] == "Notiz")
    boxes = [m for m in marks if m["rolle"] == "Kasten"]
    assert seiten[0]["marks"] == 4
    assert len(boxes) == 1
    assert boxes[0]["text"].splitlines() == ["NEARBY", "Body paragraph"]
    assert boxes[0]["grafik"] == 0
    assert note["text"] == wortlaut
    assert note.get("frame") == (161, 33, 435, 75)
    assert note["crop"] is None and note["crop_text"] is None and note["grafik"] == 0
    ids = [m["id"] for m in marks]
    assert len(set(ids)) == len(ids) and all(ids)
    assert [m["id"] for m in lies(pdf)[0]] == ids
    assert note.get("status") == "linked"
    assert [(a["kind"], a["target_ids"]) for a in note.get("actions", [])] == [
        ("explain", [highlights[0]["id"]]),
        ("calculate", [highlights[0]["id"]]),
    ]
    assert note.get("target_ids") == [highlights[0]["id"]]


def _marker(id: str, text: str, x: int = 0) -> LinkableMark:
    return {
        "id": id,
        "typ": "Highlight",
        "rolle": "Textmarker",
        "text": text,
        "rect": (x, 0, x + 20, 12),
        "grafik": 0,
    }


@pytest.mark.parametrize(
    ("note", "terms"),
    [
        ("Explain ALPHA", ("ALPHA", "ALPHA")),
        ("Explain ALPHA and BETA", ("ALPHA", "BETA")),
        ("Explain this", ("ALPHA", "BETA")),
    ],
)
def test_ambiguous_notes_show_candidates_without_linking(note, terms):
    markers = [_marker("m1", terms[0]), _marker("m2", terms[1], x=50)]
    [action] = actions_for(note, (25, 0, 45, 10), markers)
    assert action["status"] == "review"
    assert action.get("reason")
    assert action["target_ids"] == []
    assert action.get("candidate_ids") == ["m1", "m2"]


def test_joined_actions_do_not_invent_a_missing_target():
    explain, calculate = actions_for(
        "Explain ALPHA and calculate", (0, 14, 90, 28), [_marker("m1", "ALPHA")]
    )
    assert (explain["kind"], explain["status"], explain["target_ids"]) == (
        "explain",
        "linked",
        ["m1"],
    )
    assert (calculate["kind"], calculate["status"], calculate["target_ids"]) == (
        "calculate",
        "review",
        [],
    )


@pytest.mark.parametrize(
    ("note", "kinds"),
    [
        ("ALPHA nicht erklären", {"explain"}),
        ("Don’t explain ALPHA", {"explain"}),
        ("Erkläre ALPHA ohne Rechnung", {"explain", "calculate"}),
    ],
)
def test_negation_requires_review(note, kinds):
    actions = actions_for(note, (0, 15, 85, 35), [_marker("m1", "ALPHA")])
    assert {a["kind"] for a in actions} == kinds
    assert all(a["status"] == "review" and a["target_ids"] == [] for a in actions)
    assert all(a.get("reason") == "Verneinung prüfen." for a in actions)


def test_review_notes_keep_page_scope_and_show_details_in_report(tmp_path):
    pdf = tmp_path / "deck.pdf"
    with fitz.open() as doc:
        p1 = doc.new_page()
        p1.insert_text((30, 55), "ALPHA")
        p1.add_highlight_annot(p1.search_for("ALPHA")[0])
        p2 = doc.new_page()
        p2.add_text_annot((50, 50), "Explain ALPHA")
        p2.add_text_annot((100, 50), "Glossar am Ende des Kapitels")
        p2.add_text_annot((150, 50), "Fehlende Folien bitte nachreichen")
        p2.add_text_annot((200, 50), "Reihenfolge ändern")
        p2.add_text_annot((250, 50), "Etwas anderes")
        doc.save(pdf)

    marks, _ = lies(pdf)
    notes = marks[1:]
    assert [a["kind"] for note in notes for a in note.get("actions", [])] == [
        "explain",
        "glossary",
        "missing_slides",
        "reorder",
        "review",
    ]
    assert all(
        note["typ"] == "Text" and "frame" in note and note["frame"] is None for note in notes
    )
    assert all(note.get("target_ids") == [] and note.get("status") == "review" for note in notes)
    assert marks[0]["id"] == notes[0]["id"]

    dest = tmp_path / "markierungen.md"
    assert write_report("Probe", [("VL", pdf.name, pdf)], dest) == (dest, 6, 1)
    report = dest.read_text(encoding="utf-8")
    assert f"### p2\n\n**Notiz** · `{notes[0]['id']}`" in report or (
        f"`{notes[0]['id']}` · Rechteck" in report.split("### p2")[1]
    )
    assert "`missing_slides` · review · Fehlende Folien oder Quellen" in report
    assert "Kein eindeutiges markiertes Ziel auf dieser Seite." in report


def test_baked_markup_with_no_native_annotations_requires_review(tmp_path):
    pdf = tmp_path / "baked.pdf"
    with fitz.open() as doc:
        page = doc.new_page()
        page.insert_text((40, 100), "Slide content")
        page.add_highlight_annot(page.search_for("Slide content")[0])
        doc.bake()
        doc.save(pdf)

    marks, [seite] = lies(pdf)
    assert marks == []
    assert "Eingebrannte" in seite.get("review", "")
    dest = tmp_path / "markierungen.md"
    write_report("Probe", [("VL", pdf.name, pdf)], dest)
    report = dest.read_text(encoding="utf-8")
    assert "**Prüfen (p1):**" in report
    assert "Nicht markiert" not in report


def test_short_note_with_padded_frame_is_one_note(tmp_path):
    pdf = tmp_path / "deck.pdf"
    with fitz.open() as doc:
        page = doc.new_page()
        page.insert_text((300, 300), "Wichtig")
        page.add_rect_annot((288, 282, 372, 312))
        page.add_freetext_annot((296, 288, 364, 306), "Glossar!", text_color=(0, 0, 0))
        doc.save(pdf)

    marks, _ = lies(pdf)
    assert [m["rolle"] for m in marks] == ["Notiz"]
    assert marks[0].get("frame") is not None and marks[0]["crop"] is None


def _kasten(id: str, rect: tuple[int, int, int, int]) -> LinkableMark:
    return {"id": id, "typ": "Square", "rolle": "Kasten", "text": "Body", "rect": rect, "grafik": 0}


@pytest.mark.parametrize(
    ("marks", "candidates"),
    [
        ([_marker("m1", "ALPHA", x=230), _marker("m2", "BETA", x=290)], ["m1"]),
        ([_kasten("m1", (0, 0, 400, 300))], ["m1"]),
    ],
)
def test_proximity_alone_never_links(marks, candidates):
    [action] = actions_for("Erkläre das", (100, 0, 200, 14), marks)
    assert action["status"] == "review" and action["target_ids"] == []
    assert action.get("candidate_ids") == candidates


@pytest.mark.parametrize(
    ("note", "kinds"),
    [
        ("Skip the calculation for ALPHA, just explain it", {"calculate", "explain"}),
        ("Rechnung zu ALPHA weglassen", {"calculate"}),
        ("Dont explain ALPHA", {"explain"}),
    ],
)
def test_omission_words_require_review(note, kinds):
    actions = actions_for(note, (0, 15, 85, 35), [_marker("m1", "ALPHA")])
    assert {a["kind"] for a in actions} == kinds
    assert all(a["status"] == "review" and a["target_ids"] == [] for a in actions)


@pytest.mark.parametrize(
    "note",
    [
        "Explain ALPHA only after attention is covered",
        "Erkläre ALPHA erst am Ende des Kapitels",
        "Erkläre ALPHA auf allen Folien des Decks",
    ],
)
def test_order_and_scope_override_the_local_target(note):
    actions = actions_for(note, (0, 15, 85, 35), [_marker("m1", "ALPHA")])
    assert actions and all(a["status"] == "review" and a["target_ids"] == [] for a in actions)
    explain = next(a for a in actions if a["kind"] == "explain")
    assert explain.get("candidate_ids") == ["m1"]


def test_generic_highlighted_word_is_only_a_candidate():
    [action] = actions_for(
        "Erkläre das mit einem Beispiel", (0, 15, 85, 35), [_marker("m1", "Beispiel", x=400)]
    )
    assert action["status"] == "review" and action["target_ids"] == []
    assert action.get("candidate_ids") == ["m1"]
