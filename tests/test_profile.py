"""Drei Längen aus einem Build-Skript: gleiche Themen und Definitionen, getrennte Dateien."""

import re
from pathlib import Path

import pytest
from PIL import Image

from lernblatt.paths import ausgabe
from lernblatt.sheet.html import LernblattHTML, baue

DEFINITION = "Abstand zwischen Messwert und Vorhersage."


@pytest.fixture
def kurs(tmp_path, monkeypatch):
    monkeypatch.setenv("LERNBLATT_ROOT", str(tmp_path))
    bilder = Path(ausgabe("Probe", "bilder"))
    bilder.mkdir(parents=True)
    for name in ("kern.png", "extra.png"):
        Image.new("RGB", (400, 200), "white").save(bilder / name)
    return bilder.parent


def inhalt(lb):
    lb.h_deck("03 Regression")
    lb.h_topic("Kleinste Quadrate")
    lb.kern("Die Gerade minimiert die Summe der quadrierten Residuen.")
    lb.glossar("Residuum", DEFINITION)
    with lb.fuer("kurz"):
        lb.bullet("Große Fehler zählen stärker.")
    with lb.fuer("standard", "ausfuehrlich"):
        lb.bullet("Das Quadrat gewichtet große Fehler stärker als kleine Fehler.")
        lb.pic("extra.png")
    lb.pic("kern.png")
    with lb.fuer("ausfuehrlich"):
        lb.para("Beispiel: Aus den Residuen 1 und 3 folgt die Summe 1 + 9 = 10.")


def lies(ordner, name):
    return (ordner / name).read_text(encoding="utf-8")


def test_each_length_gets_its_own_file_with_the_same_topics(kurs):
    baue("Probe", inhalt, ["kurz", "standard", "ausfuehrlich"])
    kurz = lies(kurs, "Lernblatt_Probe_kurz.html")
    standard = lies(kurs, "Lernblatt_Probe.html")
    lang = lies(kurs, "Lernblatt_Probe_ausfuehrlich.html")
    for doc in (kurz, standard, lang):
        assert "<h3>Kleinste Quadrate</h3>" in doc
        assert DEFINITION in doc and "bilder/kern.png" in doc
    assert "zählen stärker" in kurz and "Das Quadrat" not in kurz and "extra.png" not in kurz
    assert "Das Quadrat" in standard and "zählen stärker" not in standard
    assert "Beispiel:" in lang and "Beispiel:" not in standard
    # Der Browser schlägt den Titel als PDF-Namen vor, die Überschrift bleibt der Fachname.
    titel = [re.findall("<title>(.*?)</title>", d)[0] for d in (kurz, standard, lang)]
    assert titel == ["Probe (kurz)", "Probe", "Probe (ausführlich)"]
    assert all("<h1>Probe</h1>" in d for d in (kurz, standard, lang))


def test_a_list_stays_one_list_across_length_blocks():
    lb = LernblattHTML("T", profil="kurz")
    lb.bullet("a")
    with lb.fuer("ausfuehrlich"):
        lb.para("weg")
    with lb.fuer("kurz"):
        lb.bullet("b")
    assert lb.html().count("<ul") == 1 and "weg" not in lb.html()


@pytest.mark.parametrize("profil", ["kurz", "ausfuehrlich"])
@pytest.mark.parametrize(
    "pflicht",
    [
        lambda lb: lb.h_deck("x"),
        lambda lb: lb.h_topic("x"),
        lambda lb: lb.kern("x"),
        lambda lb: lb.glossar("x", "y"),
    ],
    ids=["h_deck", "h_topic", "kern", "glossar"],
)
def test_topics_and_definitions_cannot_depend_on_the_length(profil, pflicht):
    lb = LernblattHTML("T", profil=profil)
    with pytest.raises(ValueError, match="jeder Länge"), lb.fuer("ausfuehrlich"):
        pflicht(lb)


def test_unknown_or_missing_length_is_rejected(kurs):
    with pytest.raises(ValueError, match="mittel"):
        LernblattHTML("T", profil="mittel")
    lb = LernblattHTML("T")
    for namen in ((), ("mittel",)):
        with pytest.raises(ValueError), lb.fuer(*namen):
            pass
    with pytest.raises(ValueError):
        baue("Probe", inhalt, ["mittel"])
    assert not list(kurs.glob("*.html"))


def test_default_build_refreshes_only_lengths_that_exist(kurs):
    baue("Probe", inhalt)
    assert [p.name for p in kurs.glob("*.html")] == ["Lernblatt_Probe.html"]
    (kurs / "Lernblatt_Probe_kurz.html").write_text("alt", encoding="utf-8")
    baue("Probe", inhalt)
    assert "Kleinste Quadrate" in lies(kurs, "Lernblatt_Probe_kurz.html")
    assert not (kurs / "Lernblatt_Probe_ausfuehrlich.html").exists()


def test_report_compares_words_and_names_images_missing_in_short(kurs, capsys):
    baue("Probe", inhalt)
    out = capsys.readouterr().out
    worte = [int(n) for n in re.findall(r"(\d+) Wörter", out)]
    assert len(worte) == 3 and worte == sorted(set(worte))
    assert "extra.png" in out and "kern.png" not in out
    assert "WARN" not in out


def test_report_warns_if_a_shorter_length_has_more_words(kurs, capsys):
    def verdreht(lb):
        lb.h_topic("T")
        lb.kern("K")
        with lb.fuer("kurz"):
            lb.para("eins zwei drei vier")

    baue("Probe", verdreht)
    assert "WARN" in capsys.readouterr().out
