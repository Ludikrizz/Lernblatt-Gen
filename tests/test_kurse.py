"""Dieselben Befehle laufen auf drei verschiedenen Kursen, ohne Anpassung."""

import json
from pathlib import Path

import pytest

from kurse import KURSE, lege_an
from lernblatt.cli import main
from lernblatt.paths import ausgabe, cache, fest
from lernblatt.sheet.html import baue

TERMS = {
    "Begriffe": "Bestand und Signatur: bestand, signatur\nKatalogarten: formalkatalog\nFernleihe: fernleihe\n",
    "Zinsen": "Einfache Verzinsung: verzinsung\nZinseszins: zinseszins\nBanken: banken\n",
    "Netze": "Sterntopologie: sterntopologie\nRingtopologie: ringtopologie\n",
}


@pytest.fixture(scope="module")
def wurzel(tmp_path_factory):
    ordner = tmp_path_factory.mktemp("kurse")
    lege_an(ordner)
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("LERNBLATT_ROOT", str(ordner))
        for fach in KURSE:
            Path(fest(fach, "planning", "terms.txt")).write_text(TERMS[fach], encoding="utf-8")
            for befehl in ("extract", "annots", "graph"):
                assert main([befehl, fach]) == 0
        yield ordner


def _index(fach):
    (datei,) = Path(cache(fach, "regions")).glob("VL_*.json")
    return json.loads(datei.read_text(encoding="utf-8"))["pages"]


def _marken(fach):
    return [(s["page"], m["rolle"], bool(m.get("crop"))) for s in _index(fach) for m in s["marks"]]


def _check(fach, inhalt, capsys):
    baue(fach, inhalt, ["standard"])
    capsys.readouterr()
    assert main(["check", ausgabe(fach, f"Lernblatt_{fach}.html")]) == 0
    aus = capsys.readouterr().out
    return [
        z
        for z in aus.splitlines()
        if z.strip().startswith(("FEHLT", "EIGENTEXT", "GEÄNDERT", "DOPPELT"))
    ]


def _graph(fach):
    zeilen = Path(cache(fach, "graph.md")).read_text(encoding="utf-8").splitlines()
    tabelle = [[z.strip() for z in zeile.split("|")[1:-1]] for zeile in zeilen if "|" in zeile]
    return {z[0]: tuple(map(int, z[1:4])) for z in tabelle if len(z) > 4 and z[1].isdigit()}


def test_a_course_without_exams_ranks_by_exercises(wurzel):
    assert _graph("Begriffe") == {
        "Bestand und Signatur": (0, 1, 2),
        "Katalogarten": (0, 0, 1),
        "Fernleihe": (0, 1, 1),
    }


def test_a_course_without_marks_reports_none(wurzel):
    assert _marken("Zinsen") == []
    assert "Rechnen" not in Path(cache("Zinsen", "markierungen.md")).read_text(encoding="utf-8")
    assert _graph("Zinsen")["Zinseszins"] == (0, 1, 1)
    assert _graph("Zinsen")["Banken"] == (0, 0, 1)


def test_boxes_are_told_apart_by_their_content(wurzel):
    assert _marken("Netze") == [(1, "Kasten", True), (2, "Kasten", True)]
    begriffe = _marken("Begriffe")
    assert [m for m in begriffe if m[1] == "Kasten"] == [(2, "Kasten", False), (3, "Kasten", False)]
    assert {(2, "Textmarker"), (3, "Notiz")} <= {m[:2] for m in begriffe}


def test_a_definition_reaches_the_sheet_unchanged(wurzel, capsys):
    def inhalt(lb):
        lb.h_topic("Bestand und Signatur")
        lb.glossar("Bestand", "alle Medien, die eine Bibliothek besitzt")
        lb.glossar("Signatur", "Kennzeichen, das den Standort eines Mediums angibt")
        lb.glossar("Magazin", "Lagerraum ohne Zutritt für Besucher")
        lb.auftrag("01_Bibliothek p2 m2")
        lb.h_topic("Katalogarten")
        lb.tabelle(
            ["Formalkatalog", "Sachkatalog"],
            [["ordnet nach Verfasser und Titel", "ordnet nach dem Inhalt"]],
        )
        lb.para("Beide Kataloge verweisen auf die <b>Signatur</b>")
        lb.auftrag("01_Bibliothek p3 m2")

    assert _check("Begriffe", inhalt, capsys) == []


def test_a_changed_calculation_is_reported(wurzel, capsys):
    def inhalt(ergebnis):
        def bau(lb):
            lb.h_topic("Zinseszins")
            lb.para("Die Zinsen werden jedes Jahr mitverzinst")
            with lb.beispiel("Beispiel"):
                lb.para(f"K(0) = 100, i = 0,1, n = 2 ergibt K(2) = {ergebnis}")

        return bau

    assert _check("Zinsen", inhalt("121"), capsys) == []
    assert _check("Zinsen", inhalt("122"), capsys) != []


def test_a_labelled_figure_keeps_its_labels(wurzel, capsys):
    folien = str(wurzel / "data/Netze/sources/slides/01_Netze.pdf")
    bilder = ausgabe("Netze", "bilder")
    for seite in _index("Netze")[:2]:
        rect = ",".join(str(v) for v in seite["marks"][0]["crop"])
        args = ["--pdf", folien, "--pages", str(seite["page"]), "--out", bilder]
        assert main(["crop", *args, "--prefix", "VL01", "--rect", rect]) == 0

    def inhalt(lb):
        lb.h_topic("Sterntopologie")
        lb.para("Jedes Gerät hängt an einem zentralen Switch")
        lb.pic("VL01-1.png", anteil=0.77)
        lb.h_topic("Ringtopologie")
        lb.pic("VL01-2.png", anteil=0.6)

    assert _check("Netze", inhalt, capsys) == []
