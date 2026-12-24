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
        ([_kasten("m1", (0, 0, 400, 300)), _kasten("m2", (0, 400, 400, 500))], ["m1"]),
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
    actions = actions_for(
        "Erkläre das mit einem Beispiel", (0, 15, 85, 35), [_marker("m1", "Beispiel", x=400)]
    )
    assert [a["kind"] for a in actions] == ["explain", "example"]
    assert all(a["status"] == "review" and a["target_ids"] == [] for a in actions)
    assert all(a.get("candidate_ids") == ["m1"] for a in actions)


@pytest.mark.parametrize(
    ("note", "kinds"),
    [
        ("ALPHA, BETA, Zuordnung zu Klassen und Beispiele und Graphiken", "assign example graphic"),
        ("Ordne ALPHA den Klassen zu", "assign"),
        ("Beantworten", "answer"),
        ("Kurze Zusammenfassung zu jedem Punkt", "summarize"),
        ("Fasse ALPHA zusammen", "summarize"),
        ("Unterschied ALPHA vs BETA", "compare"),
        ("Was ist BETA", "explain"),
        ("Grafiken für die Bauformen+Was ist BETA", "graphic explain"),
        ("Erweitertes Beispiel mit Graphik finden", "example graphic"),
        ("Diagramm nötig", "review"),
        ("Mit Diagramm", "graphic"),
        ("Graphisches Beispiel", "graphic example"),
        ("Grafische Erklärung", "graphic explain"),
        ("Stichpunktliste mit allen Begriffen", "glossary"),
        ("Frag nach einer Übungsfolie zu ALPHA", "missing_slides"),
        ("Nachfragen weitere Folien", "missing_slides"),
        ("Beispiel nachfragen", "example missing_slides"),
        ("ALPHA sollte nach BETA kommen", "reorder"),
        ("Über dem Beispiel setzen", "reorder"),
        ("Kleinere Anzeige", "layout"),
        ("Text besser visuell darstellen", "layout"),
        ("Subsampling + Pooling?", "explain"),
        ("Zu ALPHA vor BETA", "reorder"),
        ("Worked example", "calculate"),
        ("Beispielrechnung", "calculate"),
        ("Beispiel verkuerzen", "summarize"),
        ("Alle Punkte verkürzt aufschreiben", "summarize"),
        ("ALPHA kürzer", "summarize"),
        ("Nochmal in 1 Satz definieren", "explain"),
        ("Definition eines ALPHA aus dem Internet", "explain"),
        ("Auf einer Ebene nebeneinander", "layout"),
        ("Bild daneben des Textes über Beispiel", "layout"),
        ("Diese Graphiken nachbilden", "graphic"),
        ("Erklärung zu ALPHA und dann Vor- und Nachteile", "explain compare"),
        ("Erklärung zu ALPHA, vor und nachteile", "explain compare"),
        ("Pros and cons of ALPHA", "compare"),
        ("Eigenes Beispiel mit den Berechnungsformeln", "example calculate"),
    ],
)
def test_requested_actions_are_recognised(note, kinds):
    assert [a["kind"] for a in actions_for(note, (0, 0, 90, 12), [])] == kinds.split()


@pytest.mark.parametrize(
    ("note", "kinds"),
    [
        ("Erkläre das Beispiel", ["explain"]),
        ("Erkläre diese Grafik", ["explain"]),
        ("Beantworte die Frage auf der Folie", ["answer"]),
        ("Erkläre vor allem ALPHA", ["explain"]),
        ("Erkläre Angebot und Nachfrage", ["explain"]),
        ("Erkläre ALPHA?", ["explain"]),
        ("Erkläre die Definition", ["explain"]),
        ("Vergleich ALPHA in kurzer Form", ["compare"]),
    ],
)
def test_a_reference_is_not_an_extra_request(note, kinds):
    assert [a["kind"] for a in actions_for(note, (0, 0, 90, 12), [])] == kinds


@pytest.mark.parametrize("term", ["Skip-Gram", "Skip Gram", "Continuous-Skip Diagramm"])
def test_skip_inside_a_term_is_no_omission(term):
    [action] = actions_for(f"{term} erklären", (0, 15, 85, 35), [_marker("m1", term)])
    assert (action["status"], action["target_ids"]) == ("linked", ["m1"])


@pytest.mark.parametrize(
    "note", ["-skip Erklärung ALPHA", "Skip diagram, explain ALPHA", "ALPHA erklären - skip"]
)
def test_skip_as_an_instruction_still_requires_review(note):
    actions = actions_for(note, (0, 15, 85, 35), [_marker("m1", "ALPHA")])
    assert actions and all(a["status"] == "review" and a["target_ids"] == [] for a in actions)


def test_negation_covers_every_action_in_the_sentence():
    actions = actions_for(
        "Ohne Beispiel und Grafik zu ALPHA. Erkläre ALPHA",
        (0, 15, 85, 35),
        [_marker("m1", "ALPHA")],
    )
    assert [(a["kind"], a["status"]) for a in actions] == [
        ("example", "review"),
        ("graphic", "review"),
        ("explain", "linked"),
    ]


@pytest.mark.parametrize("note", ["Erkläre ALPHA vor BETA", "Rechnung zu ALPHA nach hinten"])
def test_an_order_request_overrides_the_local_target(note):
    actions = actions_for(note, (0, 15, 85, 35), [_marker("m1", "ALPHA")])
    assert len(actions) == 2
    assert all(a["status"] == "review" and a["target_ids"] == [] for a in actions)


def test_compare_links_every_named_side():
    marks = [_marker("m1", "ALPHA"), _marker("m2", "BETA", x=50)]
    [both] = actions_for("Unterschied ALPHA und BETA", (0, 15, 85, 35), marks)
    assert (both["status"], both["target_ids"]) == ("linked", ["m1", "m2"])
    assert "reason" not in both

    [one] = actions_for("Unterschied ALPHA und GAMMA", (0, 15, 85, 35), marks)
    assert (one["status"], one["target_ids"]) == ("linked", ["m1"])
    assert "Seite des Vergleichs" in one.get("reason", "")

    same = [_marker("m1", "ALPHA"), _marker("m2", "ALPHA", x=50)]
    [unclear] = actions_for("Unterschied ALPHA und BETA", (0, 15, 85, 35), same)
    assert unclear["status"] == "review" and unclear.get("candidate_ids") == ["m1", "m2"]


def _bild(id: str, rect: tuple[int, int, int, int]) -> LinkableMark:
    return {**_kasten(id, rect), "grafik": 2}


def test_this_figure_links_only_to_a_single_adjacent_graphic_box():
    note, rect = "Erkläre, was zeigt dieses Diagramm", (0, 110, 90, 125)
    nah, daneben, fern = (
        _bild("m1", (0, 0, 200, 100)),
        _bild("m2", (210, 0, 400, 100)),
        _bild("m3", (0, 300, 200, 400)),
    )

    def ziele(text, marks):
        [action] = actions_for(text, rect, marks)
        return action["status"], action["target_ids"]

    assert ziele(note, [nah, _kasten("m4", (0, 130, 90, 200))]) == ("linked", ["m1"])
    assert ziele(note, [nah, daneben]) == ("review", [])
    assert ziele(note, [nah, fern]) == ("review", [])
    assert ziele(note, [fern]) == ("linked", ["m3"])
    assert ziele(note, [_kasten("m1", (0, 0, 200, 100))]) == ("review", [])
    assert ziele("Erkläre dieses Diagramm von Folie 3", [nah]) == ("review", [])
    assert ziele("Erkläre dieses Diagramm nicht", [nah]) == ("review", [])


def _ziele(note, marks, rect=(0, 0, 60, 12)):
    return [(a["status"], a["target_ids"]) for a in actions_for(note, rect, marks)]


def test_the_only_box_on_the_page_is_the_target():
    leer: LinkableMark = {**_kasten("m2", (300, 0, 320, 20)), "typ": "Ink", "text": ""}
    rot: LinkableMark = {**_marker("m3", "weg", x=600), "typ": "StrikeOut"}
    fern = _kasten("m1", (0, 300, 400, 500))
    [action] = actions_for("Beantworten", (0, 0, 60, 12), [fern, leer, rot])
    assert (action["status"], action["target_ids"]) == ("linked", ["m1"])
    assert action.get("reason") == "Einziger Kasten der Seite."
    assert _ziele("Beantworten", [fern, _kasten("m4", (0, 600, 90, 700))]) == [("review", [])]
    assert _ziele("Beantworten", []) == [("review", [])]


@pytest.mark.parametrize(
    "note",
    [
        "Etwas anderes",
        "Nicht erklären",
        "Erkläre das auf der nächsten Folie",
        "Zusammenfassung, siehe Beispiel auf den nächsten Seiten",
        "Erkläre das erst am Ende",
        "Glossar",
        "Mit Grafik erweitern, frag nach",
        "Erkläre dieses Diagramm",
        "Erkläre das Diagramm rechts",
    ],
)
def test_the_only_box_does_not_override_a_reason_to_ask(note):
    actions = actions_for(note, (0, 0, 60, 12), [_kasten("m1", (0, 300, 400, 500))])
    assert any(a["status"] == "review" and a["target_ids"] == [] for a in actions)


def test_a_second_action_does_not_move_to_the_box():
    marks = [_marker("m1", "ALPHA"), _kasten("m2", (0, 100, 400, 500))]
    explain, calculate = actions_for("Erkläre ALPHA und rechne", (0, 0, 60, 12), marks)
    assert (explain["status"], explain["target_ids"]) == ("linked", ["m1"])
    assert (calculate["status"], calculate["target_ids"]) == ("review", [])
    assert calculate.get("candidate_ids") == ["m1"]


def test_a_marked_title_above_the_only_box_is_part_of_the_target():
    kasten = _kasten("m2", (0, 100, 400, 500))
    assert _ziele("besser erklären", [_marker("m1", "Beam Search"), kasten]) == [
        ("linked", ["m1", "m2"])
    ]
    zwei = [_marker("m1", "Beam Search"), _marker("m3", "Greedy", x=50), kasten]
    assert _ziele("besser erklären", zwei) == [("review", [])]


def test_marked_terms_inside_the_box_leave_the_target_open():
    innen: LinkableMark = {**_marker("m1", "ALPHA"), "rect": (10, 150, 60, 165)}
    marks = [innen, _kasten("m2", (0, 100, 400, 500))]
    assert _ziele("besser erklären", marks) == [("review", [])]
    # Eine Zusammenfassung gilt dem Kasten, nicht dem einzelnen Begriff darin.
    assert _ziele("Kurze Zusammenfassung", marks) == [("linked", ["m2"])]


@pytest.mark.parametrize(
    "note",
    ["Erkläre die markierten Begriffe", "Texterklaerung fuer die highlighted words"],
)
def test_the_marked_words_means_every_highlight(note):
    marks = [_marker("m1", "ALPHA"), _marker("m2", "BETA", x=50), _kasten("m3", (0, 0, 400, 300))]
    assert _ziele(note, marks) == [("linked", ["m1", "m2"])]
    assert _ziele("Erkläre die nicht markierten Begriffe", marks) == [("review", [])]
    assert _ziele("Erkläre die markierten Begriffe", []) == [("review", [])]


def test_every_distinct_named_term_is_a_target():
    marks = [_marker("m1", "ALPHA:"), _marker("m2", "BETA", x=50)]
    assert _ziele("Erkläre ALPHA und BETA", marks) == [("linked", ["m1", "m2"])]
    generisch = [marks[0], _marker("m3", "Formel", x=90)]
    assert _ziele("Erkläre ALPHA und die Formel", generisch) == [("review", [])]


@pytest.mark.parametrize(
    "note",
    [
        "Zusammenfassung löschen ALPHA",
        "Erklärung zu ALPHA entfernen",
        "Beispiel ALPHA raus",
        "Erkläre BETA statt ALPHA",
        "Explain BETA instead of ALPHA",
        "Remove the ALPHA summary",
        "Erkläre ALPHA nach dem Beispiel",
    ],
)
def test_removal_replacement_and_order_never_link(note):
    actions = actions_for(note, (0, 15, 85, 35), [_marker("m1", "ALPHA")])
    assert actions and all(a["status"] == "review" and a["target_ids"] == [] for a in actions)


def test_distance_as_a_topic_is_no_removal():
    [action] = actions_for("Entfernung berechnen", (0, 15, 85, 35), [_marker("m1", "Entfernung")])
    assert (action["status"], action["target_ids"]) == ("linked", ["m1"])


@pytest.mark.parametrize(
    "note", ["Erkläre dieses Diagramm und das daneben", "Erkläre diese Grafiken"]
)
def test_more_than_one_figure_requires_review(note):
    [action] = actions_for(note, (0, 110, 90, 125), [_bild("m1", (0, 0, 200, 100))])
    assert action["status"] == "review" and action.get("candidate_ids") == ["m1"]


def test_not_only_is_no_negation():
    [action] = actions_for(
        "Erkläre ALPHA, nicht nur für BETA", (0, 15, 85, 35), [_marker("m1", "ALPHA")]
    )
    assert (action["status"], action["target_ids"]) == ("linked", ["m1"])
    [action] = actions_for("ALPHA nicht erklären", (0, 15, 85, 35), [_marker("m1", "ALPHA")])
    assert action["status"] == "review"


def test_a_note_keeps_the_words_the_student_sees(tmp_path):
    """Manche PDF-Programme speichern den Zeilenwechsel nicht: "in1 Satzdefinieren"."""
    pdf = tmp_path / "deck.pdf"
    with fitz.open() as doc:
        page = doc.new_page()
        page.add_freetext_annot((50, 50, 200, 110), "Nochmal in\n1 Satz\ndefinieren")
        note = page.add_freetext_annot((50, 200, 200, 260), "Etwas anderes")
        doc.save(pdf)
    with fitz.open(pdf) as doc:
        [first, note] = list(doc[0].annots())
        doc.xref_set_key(first.xref, "Contents", fitz.get_pdf_str("Nochmal in1 Satzdefinieren"))
        doc.xref_set_key(note.xref, "Contents", fitz.get_pdf_str("Neuer Wortlaut"))
        doc.saveIncr()
    marks, _ = lies(pdf)
    # Weicht der sichtbare Text ab, gilt der gespeicherte Wortlaut.
    assert [m["text"] for m in marks] == ["Nochmal in 1 Satz definieren", "Neuer Wortlaut"]
    assert [a["kind"] for a in marks[0]["actions"]] == ["explain"]


def test_a_highlight_holds_only_its_own_words(tmp_path):
    pdf = tmp_path / "deck.pdf"
    with fitz.open() as doc:
        page = doc.new_page()
        page.insert_text((60, 100), "Der Encoder verdichtet jede Eingabe")
        page.insert_text((60, 113), "naechste Zeile der Folie")
        r = page.search_for("Encoder verdichtet")[0]
        page.add_highlight_annot(fitz.Rect(r.x0, r.y0 + 3, r.x1, r.y1 - 1))
        doc.save(pdf)
    [mark] = lies(pdf)[0]
    assert mark["text"] == "Encoder verdichtet"
