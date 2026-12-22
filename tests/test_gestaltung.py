"""Farbige Kästen, mitgelieferte Schriften und die Hinweise zum Fettdruck."""

import re
from pathlib import Path

import pytest

from lernblatt.paths import ausgabe
from lernblatt.sheet.html import LernblattHTML, baue


def body(lb):
    return lb.html().split("<h1>")[1]


def test_neighbouring_definitions_share_one_labelled_box():
    lb = LernblattHTML("T")
    lb.glossar("a", "1")
    lb.glossar("b", "2")
    lb.bullet("c")
    lb.glossar("d", "3")
    kaesten = re.findall(r'<div class="kasten definition">(.*?)</div>', body(lb), re.S)
    assert [k.count("<li>") for k in kaesten] == [2, 1]
    assert all('<p class="etikett">Definition</p>' in k for k in kaesten)
    assert '<ul class="text"><li>c</li></ul>' in body(lb)


def test_example_box_holds_its_parts_and_closes_open_lists():
    lb = LernblattHTML("T")
    lb.bullet("davor")
    with lb.beispiel("Negation"):
        lb.bullet("drin")
    lb.bullet("danach")
    davor, kasten, danach = re.split(r'<div class="kasten beispiel">|</div>', body(lb))[:3]
    assert "davor" in davor and "danach" in danach
    assert "Beispiel</p>" in kasten and "Negation" in kasten and "<li>drin</li></ul>" in kasten


def test_example_box_respects_the_length():
    lb = LernblattHTML("T", profil="kurz")
    with lb.fuer("ausfuehrlich"), lb.beispiel("weg"):
        lb.para("weg")
    with lb.beispiel("da"), lb.fuer("ausfuehrlich"):
        lb.para("weg")
    assert "weg" not in body(lb)
    assert body(lb).count("kasten beispiel") == 1


def test_mistake_box_says_what_it_is():
    lb = LernblattHTML("T")
    lb.fehler("Vorzeichen vertauscht")
    assert 'class="kasten fehler"><p class="etikett">Typischer Fehler</p>' in body(lb)


def test_fonts_travel_with_the_sheet(tmp_path):
    lb = LernblattHTML("T")
    text = Path(lb.save(tmp_path / "a.html")).read_text(encoding="utf-8")
    css = (tmp_path / "schriften.css").read_text(encoding="utf-8")
    assert 'href="schriften.css"' in text and "font/woff2" not in text
    assert css.count("data:font/woff2;base64,") == 4 and "http" not in css
    paket = Path(lb.save(tmp_path / "b.html", bundle=True)).read_text(encoding="utf-8")
    assert "schriften.css" not in paket and paket.count("data:font/woff2;base64,") == 4


def test_image_keeps_its_size_in_the_narrow_columns_of_kurz(tmp_path):
    from PIL import Image

    Image.new("RGB", (900, 100), "white").save(tmp_path / "x.png")
    breite = {}
    for profil in ("kurz", "standard"):
        lb = LernblattHTML("T", img_dir=str(tmp_path), profil=profil)
        breite[profil] = [
            int(re.findall(r",(\d+)%", lb.img_tag("x.png", anteil=a))[0]) for a in (0.3, 0.8)
        ]
    assert breite == {"kurz": [60, 100], "standard": [30, 80]}


@pytest.mark.parametrize("kern, gemeldet", [("Ohne Anker.", True), ("Mit <b>Anker</b>.", False)])
def test_build_names_summaries_without_a_bold_keyword(
    kern, gemeldet, tmp_path, monkeypatch, capsys
):
    monkeypatch.setenv("LERNBLATT_ROOT", str(tmp_path))

    def inhalt(lb):
        lb.h_topic("Thema")
        lb.kern(kern)

    baue("Probe", inhalt)
    assert (kern in capsys.readouterr().out) is gemeldet
    assert Path(ausgabe("Probe", "schriften.css")).is_file()


def test_label_ends_only_at_a_colon_before_a_space():
    lb = LernblattHTML("T")
    lb.bullet("Die Wahl der Nutzer:innen zählt")
    lb.bullet("Rolle der Nutzer:innen: wählen")
    lb.bullet("Um 10:30 Uhr")
    seite = "".join(lb._li)
    assert "<li>Die Wahl der Nutzer:innen zählt</li>" in seite
    assert "<b>Rolle der Nutzer:innen:</b> wählen" in seite
    assert "<li>Um 10:30 Uhr</li>" in seite


def test_numbered_steps_have_no_second_marker():
    lb = LernblattHTML("T")
    lb.bullet("1. Zuordnen")
    lb.bullet("2. <b>Rechnen</b>")
    lb.bullet("3,5 Punkte")
    assert "".join(lb._li).count('<li class="nr">') == 2


def test_accent_makes_only_its_label_bold():
    lb = LernblattHTML("T")
    lb.akzent("Klausur 1a: Bedingung nennen")
    lb.akzent("Kurzer Merksatz")
    assert '<p class="akzent"><b>Klausur 1a:</b> Bedingung nennen</p>' in lb.body[0]
    assert '<p class="akzent"><b>Kurzer Merksatz</b></p>' in lb.body[1]
