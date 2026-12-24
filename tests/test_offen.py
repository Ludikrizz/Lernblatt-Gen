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
    assert funde == [("Thema", "Taskzuordnung nach:", "danach kein Inhalt")]


def test_an_empty_topic_and_an_empty_label_before_the_next_are_named(tmp_path):
    def inhalt(lb):
        lb.h_topic("Leer")
        lb.h_topic("Verteilung")
        lb.sublabel("Günstig")
        lb.sublabel("Ungünstig")
        lb.bullet("ein Punkt")

    assert _funde(tmp_path, inhalt) == [
        ("Thema", "Thema", "danach kein Inhalt"),
        ("Leer", "Leer", "danach kein Inhalt"),
        ("Verteilung", "Günstig", "danach kein Inhalt"),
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


@pytest.mark.parametrize(
    "satz",
    [
        "eine der Optionen als Ziel auswählen in Abhängigkeit von",
        "Pläne oder Entscheidungsprozeduren für",
        "[p: A, 1-p: B] bedeutet",
    ],
)
def test_a_point_that_lost_its_sublist_is_named(tmp_path, satz):
    def ohne(lb):
        lb.bullet(satz)
        lb.bullet("Der nächste Punkt")

    assert _funde(tmp_path, ohne) == [("Thema", satz, "der Satz bricht ab")]
    unterliste = f'{satz}<ul class="text"><li>Batterie</li></ul>'
    assert _funde(tmp_path, lambda lb: lb.bullet(unterliste)) == []


def test_an_announced_formula_must_follow(tmp_path):
    satz = "Kopien gemäß folgenden Formeln, der Anteil wird übernommen."
    assert _funde(tmp_path, lambda lb: lb.para(satz)) == [
        ("Thema", satz, "danach keine Formel, Tabelle oder Grafik")
    ]

    def mit(lb):
        lb.para(satz)
        lb.formel("<mi>x</mi>")

    assert _funde(tmp_path, mit) == []


def test_a_label_whose_picture_is_missing_in_the_short_sheet(tmp_path):
    def blatt(name, bild):
        lb = LernblattHTML("T")
        lb.h_topic("Thema")
        lb.sublabel("Programm 1183")
        if bild:
            lb.raw('<figure><img src="a.png"></figure>')
        lb.para("Der nächste Satz.")
        return lb.save(tmp_path / name)

    blatt("a.html", True)
    assert offen.pruefe(blatt("a_kurz.html", False)) == [
        ("Thema", "Programm 1183", "das Bild dazu fehlt in kurz")
    ]
    assert offen.pruefe(blatt("a_kurz.html", True)) == []


def test_a_list_that_ends_with_a_comma_lost_its_last_point(tmp_path):
    def liste(*punkte):
        return lambda lb: [lb.bullet(p) for p in punkte]

    assert _funde(tmp_path, liste("gelesen,", "verarbeitet.")) == []
    assert _funde(tmp_path, liste("geschrieben,", "gelesen,")) == [
        ("Thema", "gelesen,", "nach dem Komma fehlt etwas")
    ]


def test_the_short_sheet_only_leaves_out_whole_points(tmp_path):
    def blatt(name, *bausteine):
        lb = LernblattHTML("T")
        lb.h_topic("Thema")
        for art, text in bausteine:
            getattr(lb, art)(text)
        return lb.save(tmp_path / name)

    unter = '<ul class="text"><li>Stabilität</li><li>Reserve</li></ul>'
    blatt(
        "a.html", ("sublabel", "Beispiele:"), ("bullet", "Roboter"), ("bullet", f"Einheiten{unter}")
    )
    gut = blatt("a_kurz.html", ("sublabel", "Beispiele:"), ("bullet", f"Einheiten{unter}"))
    assert offen.umgebaut(gut) == []
    schlecht = blatt("a_kurz.html", ("bullet", "Roboter"), ("bullet", "Einheiten Stabilität"))
    assert offen.umgebaut(schlecht) == [
        ("Thema", "Roboter", "gehört in standard zu „Beispiele:“"),
        ("Thema", "Einheiten Stabilität", "steht so nicht in standard"),
    ]


def test_a_left_out_box_does_not_change_the_label_of_the_text_after_it(tmp_path):
    def blatt(name, mit_kasten):
        lb = LernblattHTML("T")
        lb.h_topic("Thema")
        lb.sublabel("Formal:")
        if mit_kasten:
            with lb.beispiel("Wegsteuerung"):
                lb.sublabel("Im Kasten")
                lb.bullet("Beispielpunkt")
        lb.para("Der Text danach.")
        return lb.save(tmp_path / name)

    blatt("a.html", True)
    assert offen.umgebaut(blatt("a_kurz.html", False)) == []


def test_a_box_with_a_title_is_content_for_the_label_before_it(tmp_path):
    def inhalt(lb):
        lb.sublabel("Komponenten")
        with lb.beispiel("Titel"):
            lb.para("Text im Kasten.")

    assert _funde(tmp_path, inhalt) == []
