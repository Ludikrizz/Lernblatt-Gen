"""Folientitel werden nur bei echten Animations-Stufen zusammengefasst."""

import pymupdf as fitz

from lernblatt.analysis.extract import folien_themen
from lernblatt.analysis.graph import init_terms, load_terms, pages
from lernblatt.paths import cache


def _deck(pfad, seiten):
    with fitz.open() as doc:
        for nr, (titel, zeilen) in enumerate(seiten, 1):
            page = doc.new_page(width=720, height=540)
            page.insert_text((40, 60), titel, fontsize=28)
            for i, zeile in enumerate(zeilen):
                page.insert_text((40, 130 + i * 24), zeile, fontsize=14)
            page.insert_text((40, 525), "Organic Computing - Dr. Beispiel", fontsize=10)
            page.insert_text((680, 525), str(nr), fontsize=10)
        doc.save(pfad)
    return str(pfad)


def test_same_heading_with_new_content_is_a_new_topic(tmp_path):
    deck = _deck(
        tmp_path / "a.pdf",
        [
            ("1.1 Definition", ["Merkmale eingebetteter Systeme"]),
            ("1.1 Definition", ["Mehr Beispiele aus dem Alltag"]),
            ("1.1 Definition", ["Mehr Beispiele aus dem Alltag", "Telefon und Router"]),
            ("1.2 Anforderungen", ["Echtzeit"]),
        ],
    )
    assert folien_themen(deck) == [
        ("1.1 Definition · Merkmale eingebetteter Systeme", [1]),
        ("1.1 Definition · Mehr Beispiele aus dem Alltag", [2, 3]),
        ("1.2 Anforderungen", [4]),
    ]


def test_an_animation_stays_one_topic_with_its_plain_title(tmp_path):
    deck = _deck(tmp_path / "a.pdf", [("Titel", ["Eins"]), ("Titel", ["Eins", "Zwei"])])
    assert folien_themen(deck) == [("Titel", [1, 2])]


def test_a_page_without_text_below_the_title_opens_its_animation(tmp_path):
    deck = _deck(tmp_path / "a.pdf", [("Titel", []), ("Titel", ["Eins"]), ("Ende", [])])
    assert folien_themen(deck) == [("Titel", [1, 2]), ("Ende", [3])]


def test_another_picture_is_no_animation_step(tmp_path):
    with fitz.open() as doc:
        for grau in (10, 200):
            page = doc.new_page(width=720, height=540)
            page.insert_text((40, 60), "Beispiel", fontsize=28)
            pix = fitz.Pixmap(fitz.csRGB, (0, 0, 8, 8))
            pix.set_rect(pix.irect, (grau, grau, grau))
            page.insert_image((100, 100, 300, 300), pixmap=pix)
        doc.save(tmp_path / "a.pdf")
    assert [seiten for _, seiten in folien_themen(str(tmp_path / "a.pdf"))] == [[1], [2]]


def test_a_topic_name_may_contain_a_colon(tmp_path, monkeypatch):
    monkeypatch.setenv("LERNBLATT_ROOT", str(tmp_path))
    with open(cache("Probe", "slide_titles.txt"), "w", encoding="utf-8") as fh:
        fh.write("### 01 (2 Seiten, 2 Themen)\np1: Beispiel: RoboCup\np2: Wiederholung:\n")
    init_terms("Probe")
    ziel = tmp_path / "Kurse/Probe/work/planning/terms.txt"
    ziel.write_text(ziel.read_text("utf-8") + "Beispiel: Kiva: lager, regal\n", encoding="utf-8")
    themen = {thema: [p.pattern for p in pats] for thema, pats in load_terms(ziel)}
    assert themen == {
        "Beispiel: RoboCup": [r"\bRoboCup\b"],
        "Wiederholung": [r"\bWiederholung\b"],
        "Beispiel: Kiva": [r"\blager\b", r"\bregal\b"],
    }


def test_the_sheet_header_is_no_topic_hit(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("LERNBLATT_ROOT", str(tmp_path))
    for nr in range(3):
        with open(cache("Probe", "text", f"UE_blatt{nr}.md"), "w", encoding="utf-8") as fh:
            fh.write(f"<!-- Seite 1 -->\n**Arbeitsgruppe Eingebettete Systeme**\nAufgabe {nr}\n")
    with open(cache("Probe", "text", "VL_01.md"), "w", encoding="utf-8") as fh:
        fh.write("<!-- Seite 1 -->\nEingebettete Systeme\n")
    texte = {(q, name): text for q, name, _, text in pages("Probe")}
    assert "Eingebettete" in texte["VL", "01"]
    assert all(
        "Eingebettete" not in t and "Aufgabe" in t for (q, _), t in texte.items() if q == "UE"
    )
