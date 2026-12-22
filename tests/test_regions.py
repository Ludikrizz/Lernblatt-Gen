import hashlib
import json
import random

import pymupdf as fitz
import pytest

from lernblatt.analysis.regions import _align, build_index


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
    assert [s["markdown"]["status"] for s in rates] == ["ambiguous", "ambiguous", "exact"]
    assert rates[2]["markdown"]["start"] == md.rindex("RATE")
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
    assert "prompt_ambiguous" not in second["review"]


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


def _aligned(lines, markdown):
    """Richtet Zeilen aus Wörtern am Markdown aus und liefert (Status, Fundstelle) je Wort."""
    spans: list[dict] = [{"text": w, "role": "fact"} for line in lines for w in line.split()]
    zeilen = [nr for nr, line in enumerate(lines) for _ in line.split()]
    _align(spans, zeilen, markdown, (0, len(markdown)), False, set())
    return [
        (s["markdown"]["status"], markdown[s["markdown"]["start"] : s["markdown"]["end"]])
        if s["markdown"]["start"] is not None
        else (s["markdown"]["status"], None)
        for s in spans
    ]


def test_markup_and_punctuation_do_not_hide_a_word():
    got = _aligned(
        ["Quelle: Buch (2023)", "Größe _Maß_"], "**Quelle:** Buch, (2023)\n\n| Größe | Maß |"
    )
    assert got == [
        ("exact", "Quelle"),
        ("exact", "Buch"),
        ("exact", "2023"),
        ("exact", "Größe"),
        ("exact", "Maß"),
    ]


def test_unique_neighbours_locate_a_repeated_word():
    markdown = "- die RATE steigt\n- hohe **RATE** fällt\n\nRATE"
    lines = ["die RATE steigt", "hohe RATE fällt", "RATE"]
    spans: list[dict] = [{"text": w, "role": "fact"} for line in lines for w in line.split()]
    _align(spans, [0, 0, 0, 1, 1, 1, 2], markdown, (0, len(markdown)), False, set())
    rates = [s["markdown"] for s in spans if s["text"] == "RATE"]
    assert [r["start"] for r in rates] == [6, markdown.index("**RATE") + 2, None]
    assert rates[2]["status"] == "ambiguous"


@pytest.mark.parametrize(
    ("lines", "markdown"),
    [
        (["RATE RATE"], "RATE RATE"),
        (["RATE", "Folie"], "RATE Folie RATE"),
        (["hohe RATE", "RATE fällt"], "hohe RATE fällt"),
        (["hohe RATE", "hohe RATE"], "hohe RATE"),
        (["hohe RATE", "RATE"], "hohe\n\nRATE"),
    ],
    ids=["identical", "across lines", "one place claimed twice", "repeated line", "lost word"],
)
def test_unclear_repeats_stay_ambiguous(lines, markdown):
    words = [w for line in lines for w in line.split()]
    for word, (status, _) in zip(words, _aligned(lines, markdown), strict=True):
        if word == "RATE":
            assert status == "ambiguous"


def test_shuffled_lines_never_get_a_wrong_position():
    rng, exact = random.Random(7), 0
    for _ in range(300):
        lines = [
            [rng.choice("abcdefgh") for _ in range(rng.randint(1, 6))]
            for _ in range(rng.randint(2, 9))
        ]
        # Das Markdown sortiert Zeilen um und verliert manche ganz.
        order = rng.sample(range(len(lines)), rng.randint(1, len(lines)))
        markdown, truth = "", {}
        for nr in order:
            markdown += rng.choice(["- ", "# ", ""])
            for i, word in enumerate(lines[nr]):
                markup = rng.choice(["", "**"])
                truth[nr, i] = len(markdown) + len(markup)
                markdown += f"{markup}{word}{markup} "
            markdown += "\n\n"
        spans: list[dict] = [{"text": w, "role": "fact"} for line in lines for w in line]
        keys = [(nr, i) for nr, line in enumerate(lines) for i in range(len(line))]
        _align(spans, [nr for nr, _ in keys], markdown, (0, len(markdown)), False, set())
        for key, span in zip(keys, spans, strict=True):
            if span["markdown"]["status"] == "exact":
                exact += 1
                assert span["markdown"]["start"] == truth.get(key)
    assert exact > 1000


def test_table_cells_and_tags_separate_words():
    markdown = "# <u>Kunden gesamt</u>\n\n|Nr.|Name|Umsatz|\n|---|---|---|\n|1|Alt|2|\n|2|Bauer|5|"
    lines = ["Kunden gesamt", "Nr. Name Umsatz", "1 Alt 2", "2 Bauer 5"]
    got = _aligned(lines, markdown)
    assert [status for status, _ in got] == ["exact"] * 11
    assert [text for _, text in got] == "Kunden gesamt Nr Name Umsatz 1 Alt 2 2 Bauer 5".split()
