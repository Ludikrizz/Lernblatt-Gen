"""Findet Sätze, die nicht aus den Folien stammen."""

from pathlib import Path

import pymupdf
import pytest

from lernblatt.paths import ausgabe, kursordner
from lernblatt.sheet import herkunft
from lernblatt.sheet.html import LernblattHTML


@pytest.fixture
def blatt(tmp_path, monkeypatch):
    monkeypatch.setenv("LERNBLATT_ROOT", str(tmp_path))
    folien = Path(kursordner("Probe"), "sources", "slides")
    folien.mkdir(parents=True)
    with pymupdf.open() as doc:
        s = doc.new_page()
        s.insert_text((50, 60), "Der Speicher ist eine kuratierte Sammlung von Dokumenten")
        s.insert_text((50, 80), "zu einem bestimmten Aufgabengebiet.")
        doc.save(folien / "01.pdf")

    def _blatt(inhalt):
        lb = LernblattHTML("T")
        lb.h_topic("Speicher")
        inhalt(lb)
        return lb.save(ausgabe("Probe", "a.html"))

    return _blatt


def test_slide_text_passes_across_line_breaks_and_with_bold(blatt):
    text = "eine <b>kuratierte Sammlung</b> von Dokumenten zu einem bestimmten Aufgabengebiet"
    assert herkunft.pruefe(blatt(lambda lb: lb.glossar("Speicher", text))) == []


def test_own_sentence_is_named_with_its_topic(blatt):
    eigen = "Frage und Dokumente werden zu Vektoren."
    assert herkunft.pruefe(blatt(lambda lb: lb.para(eigen))) == [("Speicher", eigen, [])]


def test_marked_addition_and_short_labels_are_allowed(blatt):
    def inhalt(lb):
        lb.sublabel("Drei Wege")
        with lb.ergaenzt("Vektor"):
            lb.para("Ein Vektor ist eine geordnete Liste aus Zahlen.")
            lb.tabelle(["a", "b"], [["ein ganz neuer eigener Text", "x"]])

    assert herkunft.pruefe(blatt(inhalt)) == []


def test_text_after_an_addition_is_checked_again(blatt):
    def inhalt(lb):
        with lb.ergaenzt("Vektor"):
            with lb.beispiel("innen"):
                lb.para("Eine geordnete Liste aus vielen Zahlen.")
            lb.para("Noch ein eigener Satz im Kasten.")
        lb.para("Das hier habe ich mir ausgedacht.")

    assert [satz for _, satz, _ in herkunft.pruefe(blatt(inhalt)) or []] == [
        "Das hier habe ich mir ausgedacht."
    ]


def test_formula_symbols_do_not_turn_slide_text_into_own_text(blatt):
    satz = (
        "Sammlung x₁ von Dokumenten d<sub>i</sub> zu einem h<sub>t</sub> bestimmten Aufgabengebiet"
    )
    assert herkunft.pruefe(blatt(lambda lb: lb.para(satz))) == []


@pytest.mark.parametrize(
    ("satz", "geaendert"),
    [
        ("Der Index umfasst 40 Seiten und ist nicht für Kunden sichtbar", []),
        ("Der Index umfasst 45 Seiten und ist nicht für Kunden sichtbar", ["45"]),
        ("Der Index umfasst 40 Seiten und ist für Kunden sichtbar", ["ohne nicht"]),
        ("Das Archiv ist nicht für alle Kunden der Firma sichtbar", ["nicht"]),
    ],
)
def test_a_changed_number_or_negation_is_reported(blatt, satz, geaendert):
    with pymupdf.open() as doc:
        s = doc.new_page()
        s.insert_text((50, 60), "Der Index umfasst 40 Seiten und ist nicht für Kunden sichtbar")
        s = doc.new_page()
        s.insert_text((50, 60), "Das Archiv ist für alle Kunden der Firma sichtbar")
        doc.save(Path(kursordner("Probe"), "sources", "slides", "02.pdf"))
    erwartet = [("Speicher", satz, geaendert)] if geaendert else []
    assert herkunft.pruefe(blatt(lambda lb: lb.para(satz))) == erwartet


def test_a_definition_under_a_foreign_term_is_named(blatt):
    with pymupdf.open() as doc:
        s = doc.new_page()
        s.insert_text((50, 60), "Ziel bei beiden: Austausch von Informationen im Weltmodell")
        doc.save(Path(kursordner("Probe"), "sources", "slides", "02.pdf"))
    text = "Austausch von Informationen im Weltmodell"

    def funde(begriff):
        return herkunft.falsche_begriffe(blatt(lambda lb: lb.glossar(begriff, text)))

    assert funde("Koordination") == [("Koordination", "ziel bei beiden")]
    assert funde("Ziel") == []
