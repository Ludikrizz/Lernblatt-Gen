"""Eigene <mark>-Korrekturen im fertigen HTML und die Meldung geänderter Abschnitte."""

from pathlib import Path

import pytest

from lernblatt.paths import ausgabe
from lernblatt.sheet.html import LernblattHTML, _abschnitte, baue

ALLE = ["kurz", "standard", "ausfuehrlich"]


@pytest.fixture
def bauen(tmp_path, monkeypatch):
    monkeypatch.setenv("LERNBLATT_ROOT", str(tmp_path))

    def _bauen(eins="Alt.", zwei="Bleibt.", profile=None):
        def inhalt(lb):
            lb.h_deck("Deck")
            lb.h_topic("Eins")
            lb.para(eins)
            lb.h_topic("Zwei")
            lb.para(zwei)

        baue("Probe", inhalt, profile)

    return _bauen


def blatt(laenge=""):
    return Path(ausgabe("Probe", f"Lernblatt_Probe{laenge}.html"))


def markiere(pfad, alt, neu):
    pfad.write_text(pfad.read_text(encoding="utf-8").replace(alt, neu), encoding="utf-8")


def test_open_mark_stops_the_build_before_any_file_changes(bauen):
    bauen(profile=ALLE)
    markiere(blatt("_ausfuehrlich"), "Bleibt.", "Bleibt. <mark>Bitte ein\nBeispiel</mark>")
    vorher = {p: p.read_bytes() for p in blatt().parent.glob("*.html")}
    with pytest.raises(SystemExit) as e:
        bauen(eins="Neu.")
    meldung = str(e.value)
    assert "Lernblatt_Probe_ausfuehrlich.html" in meldung
    assert "deck--zwei: <mark>Bitte ein Beispiel</mark>" in meldung
    assert {p: p.read_bytes() for p in vorher} == vorher


def test_mark_in_a_length_that_is_not_built_does_not_stop(bauen):
    bauen(profile=ALLE)
    markiere(blatt("_kurz"), "Alt.", "Alt. <mark>kürzer</mark>")
    bauen(eins="Neu.", profile=["standard"])
    assert "Neu." in blatt().read_text(encoding="utf-8")
    assert "<mark>kürzer</mark>" in blatt("_kurz").read_text(encoding="utf-8")


def test_unclosed_mark_and_attributes_are_found(bauen):
    bauen()
    markiere(blatt(), "Alt.", 'Alt. <mark title="genauer">')
    with pytest.raises(SystemExit, match='deck--eins: <mark title="genauer">'):
        bauen()


def test_mark_from_the_build_script_is_no_open_correction(bauen):
    bauen(eins="Ein <mark>Merksatz</mark>.")
    bauen(eins="Ein <mark>Merksatz</mark>.", zwei="Neu.")
    assert "Neu." in blatt().read_text(encoding="utf-8")


def test_build_names_only_the_changed_sections(bauen, capsys):
    bauen()
    bauen()
    assert "Geändert" not in capsys.readouterr().out
    bauen(eins="Neu.")
    assert "Geändert in standard: deck--eins\n" in capsys.readouterr().out


def test_sheets_from_before_the_main_area_compare_section_by_section():
    lb = LernblattHTML("T")
    lb.h_topic("Eins")
    lb.para("Text")
    neu = lb.html()
    alt = neu.replace("<main ", "<div ").replace("</main>", "</div>")
    assert alt != neu and _abschnitte(alt) == _abschnitte(neu)
