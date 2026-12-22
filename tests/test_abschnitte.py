"""Feste Abschnitts-IDs und das Inhaltsverzeichnis."""

import re

import pytest

from lernblatt.sheet.html import LernblattHTML, baue


def ids(lb):
    return re.findall(r'<h[23][^>]* id="([^"]+)"', lb.html())


def blatt(*themen, deck="03 Grundlagen"):
    lb = LernblattHTML("T")
    lb.h_deck(deck)
    for t in themen:
        lb.h_topic(t)
    return lb


def test_id_comes_from_the_titles_and_not_from_the_position():
    vorher = ids(blatt("Größe &amp; <b>Maß</b>", "Delta-Regel"))
    nachher = ids(blatt("Neu", "Delta-Regel", "Größe &amp; <b>Maß</b>"))
    assert vorher == ["03-grundlagen", "03-grundlagen--groesse-mass", "03-grundlagen--delta-regel"]
    assert set(vorher) < set(nachher)


def test_same_title_in_two_decks_gives_two_ids():
    lb = blatt("Überblick")
    lb.h_deck("04 Training")
    lb.h_topic("Überblick")
    assert ids(lb)[1::2] == ["03-grundlagen--ueberblick", "04-training--ueberblick"]


def test_repeated_and_symbol_only_titles_stay_unique():
    gefunden = ids(blatt("Regel", "Regel", "Regel 2", "θ", "∑"))
    assert len(set(gefunden)) == 6
    assert all(re.fullmatch(r"[a-z0-9-]+", i) for i in gefunden)


def test_fixed_id_survives_a_new_title():
    lb = blatt()
    lb.h_topic("Neuer Titel", id="delta-regel")
    assert ids(lb)[1] == "delta-regel"
    with pytest.raises(ValueError, match="delta-regel"):
        lb.h_topic("Anderes Thema", id="delta-regel")
    with pytest.raises(ValueError, match="Delta Regel"):
        lb.h_topic("Anderes Thema", id="Delta Regel")


def test_contents_menu_links_every_section():
    lb = blatt("Größe &amp; <b>Maß</b>", "Delta-Regel")
    nav = lb.html().split("<nav")[1].split("</nav>")[0]
    assert re.findall(r'href="#([^"]+)"', nav) == ids(lb)
    assert ">Größe &amp; Maß</a>" in nav
    assert "<nav" not in LernblattHTML("leer").html()


def test_the_sheet_is_the_main_area_of_the_page():
    seite = blatt("Delta-Regel").html()
    assert seite.count("<main") == seite.count("</main>") == 1
    assert "<nav" not in seite.split("<main")[1]


def test_build_reports_lost_and_repeated_sections(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("LERNBLATT_ROOT", str(tmp_path))

    def lauf(*themen):
        def inhalt(lb):
            lb.h_deck("Deck")
            for t in themen:
                lb.h_topic(t)

        baue("Probe", inhalt)
        return capsys.readouterr().out

    assert "Abschnitt" not in lauf("Alt", "Bleibt")
    out = lauf("Umbenannt", "Bleibt")
    assert 'id="deck--alt"' in out and "bleibt" not in out
    assert "Abschnitt" not in lauf("Bleibt", "Umbenannt")
    assert "deck--bleibt-2" in lauf("Bleibt", "Umbenannt", "Bleibt")


def test_all_lengths_share_the_ids(tmp_path, monkeypatch):
    monkeypatch.setenv("LERNBLATT_ROOT", str(tmp_path))
    gesehen = []

    def inhalt(lb):
        lb.h_deck("Deck")
        with lb.fuer("ausfuehrlich"):
            lb.para("mehr")
        lb.h_topic("Thema")
        gesehen.append(ids(lb))

    baue("Probe", inhalt)
    assert gesehen == [["deck", "deck--thema"]] * 3
