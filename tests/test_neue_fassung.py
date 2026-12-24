"""Eine neue Fassung der Folien nennt die Seiten und Abschnitte, die zu prüfen sind."""

import json

import pymupdf as fitz
import pytest

from lernblatt.cli import main
from lernblatt.paths import cache


def _deck(pfad, seiten):
    with fitz.open() as doc:
        for text in seiten:
            page = doc.new_page(width=600, height=400)
            page.insert_text((40, 60), "Titel " + text.split()[0], fontsize=24)
            page.insert_text((40, 120), text)
            page.add_rect_annot((30, 100, 500, 140)).update()
        doc.save(pfad)


@pytest.fixture
def folien(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("LERNBLATT_ROOT", str(tmp_path))
    pfad = tmp_path / "data/Probe/sources/slides/01.pdf"
    pfad.parent.mkdir(parents=True)
    _deck(pfad, ["Alpha hat 3 Teile", "Beta ist rund", "Gamma ist leer"])
    assert main(["extract", "Probe"]) == 0
    spur = {f"01 p{i} m1": {"abschnitt": f"01--{x}"} for i, x in enumerate("abc", 1)}
    with open(cache("Probe", "spur.json"), "w", encoding="utf-8") as fh:
        json.dump(spur, fh)
    capsys.readouterr()
    return pfad


def _meldung(capsys):
    assert main(["extract", "Probe"]) == 0
    return [
        z.strip() for z in capsys.readouterr().out.splitlines() if "GEÄND" in z or "prüfen:" in z
    ]


def test_a_changed_and_a_new_slide_are_named_with_their_section(folien, capsys):
    _deck(folien, ["Neu ist diese Folie", "Alpha hat 3 Teile", "Beta ist eckig", "Gamma ist leer"])
    assert _meldung(capsys) == [
        "GEÄNDERT VL_01: bisherige Seiten [2], neue Seiten [1, 3]",
        "Im Lernblatt prüfen: 01--b",
    ]


def test_an_unchanged_deck_is_silent(folien, capsys):
    assert _meldung(capsys) == []
