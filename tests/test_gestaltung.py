"""Farbige Kästen, mitgelieferte Schriften und die Hinweise zum Fettdruck."""

import re
from pathlib import Path

from lernblatt.sheet.html import LernblattHTML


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


def test_added_text_sits_in_its_own_labelled_box():
    lb = LernblattHTML("T")
    with lb.ergaenzt("TF-IDF einfacher erklärt"):
        lb.para("Text aus der Websuche")
    kasten = body(lb).split('<div class="kasten ergaenzt">')[1].split("</div>")[0]
    assert '<p class="etikett">Ergänzt</p>' in kasten
    assert "einfacher erklärt" in kasten and "Websuche" in kasten


def test_there_is_no_block_for_own_summaries_or_mistakes():
    assert not hasattr(LernblattHTML, "kern") and not hasattr(LernblattHTML, "fehler")


def test_text_can_stand_beside_an_image(tmp_path):
    from PIL import Image

    Image.new("RGB", (900, 300), "white").save(tmp_path / "x.png")
    lb = LernblattHTML("T", img_dir=str(tmp_path))
    with lb.neben("x.png", anteil=0.4, alt="Skizze"):
        lb.bullet("links")
    lb.para("danach")
    neben = body(lb).split('<div class="neben" style="--b:40%">')[1].split("danach")[0]
    assert neben.index("links") < neben.index("<figure>") and 'alt="Skizze"' in neben
    assert neben.count("<div>") + 1 == neben.count("</div>")


def test_all_sheets_share_one_copy_of_the_fonts(tmp_path):
    lb = LernblattHTML("T")
    text = Path(lb.save(tmp_path / "a.html")).read_text(encoding="utf-8")
    assert len(re.findall(r'url\("[^"]+/schriften/[\w-]+\.woff2"\)', text)) == 4
    assert text.count('src:local("') == 4, "eine installierte Schrift geht vor"
    assert "base64" not in text
    assert [p.name for p in tmp_path.iterdir()] == ["a.html"], "keine Kopien neben dem Blatt"
    paket = Path(lb.save(tmp_path / "b.html", bundle=True)).read_text(encoding="utf-8")
    assert "schriften/" not in paket and paket.count("data:font/woff2;base64,") == 4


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


def test_the_recall_switch_appears_only_with_definitions():
    lb = LernblattHTML("T")
    lb.bullet("nur ein Punkt")
    assert "lbAbfrage(this)" not in lb.html()
    lb.glossar("a", "1")
    assert lb.html().count("lbAbfrage(this)") == 1


def test_an_example_without_a_title_has_only_its_label():
    lb = LernblattHTML("T")
    with lb.beispiel():
        lb.para("K = 2")
    assert "sublabel" not in body(lb) and body(lb).count("Beispiel") == 1


def test_spaces_around_words_in_a_formula_stay():
    lb = LernblattHTML("T")
    lb.formel("<mi>x</mi><mtext> mit </mtext><mi>b</mi><mtext>max</mtext>")
    seite = lb.html()
    assert "<mtext>&nbsp;mit&nbsp;</mtext>" in seite
    assert "<mtext>max</mtext>" in seite


def test_brackets_grow_only_around_tall_content():
    lb = LernblattHTML("T")
    lb.formel("<mi>r</mi><mo>(</mo><mi>t</mi><mo>)</mo><munder><mo>∑</mo><mi>i</mi></munder>")
    lb.formel(
        "<mo>(</mo><mfrac><mi>a</mi><mi>b</mi></mfrac><mo>[</mo><mi>c</mi><mo>]</mo><mo>)</mo>"
    )
    fest, hoch = re.findall(r"<math.*?</math>", lb.html(), re.S)
    assert re.findall(r'<mo stretchy="false">(.)</mo>', fest) == ["(", ")"]
    assert re.findall(r'<mo stretchy="false">(.)</mo>', hoch) == ["[", "]"]


def test_bullets_nest_to_any_depth():
    lb = LernblattHTML("T")
    lb.bullet("Oben: a", unter=["Label: b", ("c", ["d"])])
    assert body(lb).count('<ul class="text">') == 3
    assert "<li><b>Label:</b> b</li><li>c<ul" in body(lb)


def test_first_table_column_is_bold_only_with_row_titles():
    lb = LernblattHTML("T")
    lb.tabelle(["", "A"], [["Vorteil", "x"]])
    lb.tabelle(["A", "B"], [["langer Text", "x"]], zeilentitel=False)
    assert '<table class="lb titel">' in body(lb) and '<table class="lb">' in body(lb)
