"""Druckt mit dem installierten Chrome auf A4. Ohne Chrome wird übersprungen."""

import re
import subprocess
from pathlib import Path

import pymupdf as fitz
import pytest
from PIL import Image, ImageChops

from lernblatt.sheet import druckbild
from lernblatt.sheet.html import LernblattHTML


@pytest.fixture(scope="module")
def drucke(tmp_path_factory):
    if not druckbild.chrome():
        pytest.skip("Chrome fehlt")

    def _drucke(lb, bundle=False):
        ordner = tmp_path_factory.mktemp("druck")
        pdf = ordner / "a.pdf"
        if not druckbild.drucke(lb.save(ordner / "a.html", bundle), pdf, ordner / "profil"):
            pytest.skip("Chrome druckt in dieser Umgebung nicht")
        return fitz.open(pdf)

    return _drucke


def test_page_breaks_keep_terms_and_headings_with_their_text(drucke):
    lb = LernblattHTML("T")
    n = 45
    for i in range(n):
        lb.h_topic(f"Thema{i}.")
        lb.para(f"Kern{i}.")
        # Wechselnde Länge, damit die Seitenenden auf jede Stelle fallen.
        lb.glossar(f"Begriff{i}.", f"Anfang{i}. " + "Wort " * (12 + 7 * (i % 5)) + f"Ende{i}.")
        lb.sublabel(f"Label{i}.")
        lb.para(f"Absatz{i}.")
    with drucke(lb) as doc:
        seiten = [page.get_text() for page in doc.pages()]
    assert len(seiten) > 4
    for gruppe in (("Thema", "Kern"), ("Begriff", "Anfang", "Ende"), ("Label", "Absatz")):
        for i in range(n):
            orte = {
                nr
                for nr, text in enumerate(seiten)
                for w in gruppe
                if f"{w}{i}" in re.findall(r"[A-Za-z]+\d+", text)
            }
            assert len(orte) == 1, (gruppe, i, orte)


def test_box_label_stays_with_its_box(drucke):
    lb = LernblattHTML("T")
    for i in range(40):
        lb.para("Wort " * (5 + 23 * (i % 4)))
        with lb.ergaenzt("Titel"):
            lb.para("Satz.")
    with drucke(lb) as doc:
        assert doc.page_count > 2
        for page in doc.pages():
            pix = page.get_pixmap(dpi=72)
            r, _, b = Image.frombytes("RGB", (pix.width, pix.height), pix.samples).split()
            rot = ImageChops.subtract(r, b).point([0] * 60 + [255] * 196)
            kasten = rot.getbbox()
            assert kasten, page.number
            x0, _, x1, unten = kasten
            rand = rot.crop((x0, unten - 2, x1, unten)).getbbox()
            # Unten endet eine Seite mit dem breiten Kastenrand, nicht mit einem Etikett.
            assert rand and rand[2] - rand[0] > 300, page.number


def test_kurz_adds_a_colon_only_after_the_defined_term(drucke):
    lb = LernblattHTML("T", profil="kurz")
    lb.glossar("Begriff", "<b>Anker</b> und Rest")
    with drucke(lb) as doc:
        text = " ".join(doc[0].get_text().split())
    assert "Begriff: Anker und Rest" in text


@pytest.mark.parametrize(
    "profil, schrift, spalten", [("standard", "Lexend", 1), ("kurz", "SourceSans3", 2)]
)
@pytest.mark.parametrize("bundle", [False, True])  # die Ein-Datei-Fassung verlor die Seitenzahl
def test_each_length_prints_with_its_font_and_columns(drucke, profil, schrift, spalten, bundle):
    lb = LernblattHTML("T", profil=profil)
    lb.h_deck("Deck")
    for i in range(12):
        lb.h_topic(f"Thema{i}")
        lb.para("Ein Satz mit griechischem θ und genug Wörtern für mehrere Zeilen. " * 5)
    with drucke(lb, bundle) as doc:
        seite = doc[0]
        fonts = " ".join(f[3] for f in seite.get_fonts())
        kanten = {round(seite.search_for(f"Thema{i}")[0].x0) for i in range(3)}
        kanten |= {round(r.x0) for i in range(12) for r in seite.search_for(f"Thema{i}")}
        treffer = sum(len(s.search_for("Thema0")) for s in doc.pages())
        # Seitenzahl unten in der Mitte
        fuss = seite.get_text(clip=fitz.Rect(200, 795, 400, 842)).strip()
    assert schrift in fonts
    assert len(kanten) == spalten
    assert treffer == 1  # das Inhaltsverzeichnis druckt nicht mit
    assert fuss == "1"


def test_lists_tables_and_lead_lines_do_not_leave_single_lines(drucke, tmp_path):
    bild = tmp_path / "b.png"
    Image.new("RGB", (400, 200), "gray").save(bild)
    lb = LernblattHTML("T", img_dir=str(tmp_path))
    n = 40
    for i in range(n):
        lb.para("Wort " * (5 + 11 * (i % 7)))
        for k in range(3):
            lb.bullet(f"Punkt{i}.{k}.")
        lb.para(f"Vorspann{i}.")
        lb.pic("b.png")
        lb.para(f"Nachher{i}.")
        lb.tabelle(["Kopf", "Wert"], [[f"Zeile{i}.{k}.", "x"] for k in range(4)])
    with drucke(lb) as doc:
        text = [p.get_text() for p in doc.pages()]
        bilder = [len(p.get_image_info()) for p in doc.pages()]
    ort = {w: nr for nr, t in enumerate(text) for w in t.split()}
    for i in range(n):
        assert ort[f"Punkt{i}.0."] == ort[f"Punkt{i}.1."] == ort[f"Punkt{i}.2."], i
        assert ort[f"Zeile{i}.0."] == ort[f"Zeile{i}.1."], i
        assert ort[f"Zeile{i}.2."] == ort[f"Zeile{i}.3."], i
    # Jeder Vorspann steht auf der Seite seines Bildes.
    assert [t.count("Vorspann") for t in text] == bilder


def test_kurz_spreads_a_long_definition_list_over_both_columns(drucke):
    lb = LernblattHTML("T", profil="kurz")
    lb.h_deck("Deck")
    for i in range(16):
        lb.glossar(
            f"Begriff{i}", "Eine Erklärung mit genug Wörtern für mehr als eine Zeile im Druck."
        )
    with drucke(lb) as doc:
        kanten = {round(doc[0].search_for(f"Begriff{i}:")[0].x0) for i in range(16)}
    assert len(kanten) == 2


def _titel_nach(lb, tmp_path, skript):
    """Führt skript in der gebauten Seite aus und liefert den document.title danach."""
    chrome = druckbild.chrome()
    if not chrome:
        pytest.skip("Chrome fehlt")
    seite = Path(lb.save(str(tmp_path / "t.html")))
    seite.write_text(
        seite.read_text(encoding="utf-8") + f"<script>{skript}</script>", encoding="utf-8"
    )
    dom = subprocess.run(
        [chrome, "--headless=new", "--disable-gpu", f"--user-data-dir={tmp_path / 'p'}"]
        + ["--window-size=500,800", "--dump-dom", seite.as_uri()],
        capture_output=True,
        check=True,
        timeout=60,
    ).stdout.decode("utf-8")
    return dom.split("<title>")[1].split("</title>")[0]


def test_a_wide_table_scrolls_on_its_own_on_the_phone(tmp_path):
    lb = LernblattHTML("T")
    lb.tabelle(["Kopf"] * 6, [["Donaudampfschifffahrt"] * 6])
    messen = (
        "document.title=document.documentElement.scrollWidth-document.documentElement.clientWidth"
    )
    assert _titel_nach(lb, tmp_path, messen) == "0"


def test_the_contents_menu_closes_when_the_focus_leaves_it(tmp_path):
    lb = LernblattHTML("T")
    lb.h_topic("Eins")
    lb.h_topic("Zwei")
    wechseln = """
      var d=document.querySelector('.knopf details'), a=d.querySelectorAll('a'), offen=[];
      function hin(e){ e.focus(); offen.push(d.open); }
      d.open=true; hin(a[0]); hin(a[1]); hin(document.querySelector('.knopf button'));
      document.title=offen.join();
    """
    assert _titel_nach(lb, tmp_path, wechseln) == "true,true,false"


def test_print_uses_the_full_page_and_continues_decks_and_boxes(drucke):
    lb = LernblattHTML("T")
    for i in range(6):
        lb.h_deck(f"Deck{i}")
        lb.para("Ein Satz mit genug Wörtern für mehrere volle Zeilen im Druck. " * 6)
        with lb.beispiel("lang"):
            for k in range(14):
                lb.bullet(f"Punkt {k}")
    with drucke(lb) as doc:
        rahmen = [fitz.Rect(b[:4]) for s in doc.pages() for b in s.get_text("blocks")]
        unten = [max(b[3] for b in s.get_text("blocks") if b[1] < 790) for s in doc.pages()]
    links, rechts = min(r.x0 for r in rahmen), max(r.x1 for r in rahmen)
    assert links < 32 and rechts > 595 - 45  # Rand rund 10 mm
    assert doc_voll(unten[:-1])


def doc_voll(unten):
    """Keine Seite vor der letzten endet mit mehr als rund 3 cm Leere."""
    return len(unten) >= 1 and min(unten) > 842 - 40 - 85


def test_a_wide_image_does_not_shrink_the_sheet(drucke, tmp_path):
    Image.new("RGB", (2400, 900), "gray").save(tmp_path / "breit.png")
    lb = LernblattHTML("T", img_dir=str(tmp_path))
    lb.h_topic("Thema")
    with lb.neben("breit.png", 0.45):
        lb.para("Text neben einem Bild mit vielen Pixeln. " * 6)
    lb.tabelle(["Bild", "Text"], [[lb.img_tag("breit.png"), "Text in der Tabelle " * 8]])
    with drucke(lb) as doc:
        assert not [f for f in druckbild.pruefe(doc) if f[1] == "KLEIN"]
        breite = doc[0].rect.width
        assert all(b["bbox"][2] <= breite - 20 for b in doc[0].get_image_info())


def test_short_sheet_keeps_headings_whole_and_with_their_text(drucke):
    lb = LernblattHTML("T", profil="kurz")
    n = 60
    for i in range(n):
        lb.h_deck(f"Kapitel{i}. mit einem Titel, der in der Spalte sicher umbricht")
        lb.h_topic(
            f"Thema{i}. mit einem langen Titel, der in der Spalte ebenso sicher umbricht Rest{i}."
        )
        lb.para(f"Kern{i}. " + "Wort " * (12 + 17 * (i % 5)))
    with drucke(lb) as doc:
        spalten = [
            page.get_text(clip=(x, 0, x + page.rect.width / 2, page.rect.height))
            for page in doc.pages()
            for x in (0, page.rect.width / 2)
        ]
    for i in range(n):
        orte = [
            {nr for nr, t in enumerate(spalten) if f"{w}{i}." in t}
            for w in ("Kapitel", "Thema", "Rest", "Kern")
        ]
        assert len(orte[0]) == 1 and orte.count(orte[0]) == 4, (i, orte)


def test_a_formula_wider_than_its_column_is_named(drucke):
    for glieder, art in ((4, []), (25, ["BREIT"])):
        lb = LernblattHTML("T", profil="kurz")
        lb.h_topic("Thema")
        lb.formel("<mrow>" + "<mi>x</mi><mo>+</mo>" * glieder + "<mi>y</mi></mrow>")
        for _ in range(20):
            lb.para("Wort " * 40)
        with drucke(lb) as doc:
            funde = [a for _, a, _ in druckbild.pruefe(doc, kurz=True) if a in {"BREIT", "KLEIN"}]
        assert sorted(set(funde)) == art, glieder
