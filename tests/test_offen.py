"""Labels und Überschriften ohne Inhalt."""

import pytest

from lernblatt.sheet import offen
from lernblatt.sheet.html import LernblattHTML


def _funde(tmp_path, inhalt):
    lb = LernblattHTML("T")
    lb.h_deck("01")
    lb.h_topic("Thema")
    inhalt(lb)
    lb.h_topic("Danach")
    lb.para("Text")
    return offen.pruefe(lb.save(tmp_path / "a.html"))


@pytest.mark.parametrize("art", ["sublabel", "bullet", "para"])
def test_a_label_without_content_is_named(tmp_path, art):
    funde = _funde(tmp_path, lambda lb: (lb.para("Text"), getattr(lb, art)("Taskzuordnung nach:")))
    assert funde == [("Thema", "Taskzuordnung nach:")]


def test_an_empty_topic_and_an_empty_label_before_the_next_are_named(tmp_path):
    def inhalt(lb):
        lb.h_topic("Leer")
        lb.h_topic("Verteilung")
        lb.sublabel("Günstig")
        lb.sublabel("Ungünstig")
        lb.bullet("ein Punkt")

    assert _funde(tmp_path, inhalt) == [
        ("Thema", "Thema"),
        ("Leer", "Leer"),
        ("Verteilung", "Günstig"),
    ]


def test_labels_with_content_are_fine(tmp_path):
    def inhalt(lb):
        lb.sublabel("Formal:")
        lb.formel("<mi>x</mi>", "x")
        lb.bullet('Vorteile:<ul class="text"><li>schnell</li></ul>')
        with lb.beispiel("Regel:"):
            lb.para("Text")
        lb.para("Code:")
        lb.raw("<pre>x = 1</pre>")
        lb.para("Es gilt:")
        lb.tabelle(["a"], [["b"]])

    assert _funde(tmp_path, inhalt) == []
