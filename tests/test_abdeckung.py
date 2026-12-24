"""Jede Markierung kommt im Lernblatt an, als Text, im Bild oder über lb.auftrag()."""

import json

import pymupdf as fitz
import pytest

from lernblatt.cli import main
from lernblatt.paths import ausgabe, cache
from lernblatt.sheet.html import baue

SATZ = "Der Encoder verdichtet jede Eingabe zu einem Vektor"
GRAFIK = "60,150,400,300"


@pytest.fixture
def kurs(tmp_path, monkeypatch, capsys):
    """Ein Diagramm mit nativem und eingebranntem Label, dazu Satz und Bildunterschrift."""
    monkeypatch.setenv("LERNBLATT_ROOT", str(tmp_path))
    folien = tmp_path / "data" / "Probe" / "sources" / "slides"
    folien.mkdir(parents=True)
    with fitz.open() as bild:
        p = bild.new_page(width=150, height=60)
        p.insert_text((10, 40), "Latentraum", fontsize=22)
        pixmap = p.get_pixmap(dpi=200)
    with fitz.open() as doc:
        page = doc.new_page(width=600, height=400)
        page.insert_text((60, 60), "Autoencoder", fontsize=20)
        page.insert_text((60, 120), SATZ)
        page.draw_rect((60, 150, 400, 300), color=(0, 0, 0.6))
        page.draw_line((80, 280), (380, 170))
        page.insert_text((70, 170), "Projektion")
        page.insert_image((220, 210, 370, 270), pixmap=pixmap)
        page.insert_text((60, 330), "Projektion und Latentraum sind verschieden")
        page.add_rect_annot((50, 100, 450, 340)).update()
        page.add_highlight_annot(page.search_for("Encoder verdichtet")[0])
        page.add_freetext_annot((460, 100, 590, 140), "Encoder genauer erklären")
        doc.save(folien / "Deck.pdf")
    assert main(["extract", "Probe"]) == 0
    bilder = ausgabe("Probe", "bilder")
    args = ["--pdf", str(folien / "Deck.pdf"), "--pages", "1", "--out", bilder, "--prefix", "VL01"]
    assert main(["crop", *args, "--rect", GRAFIK]) == 0
    capsys.readouterr()
    return folien / "Deck.pdf"


def _pruefe(capsys, inhalt, profil="standard"):
    baue("Probe", inhalt, [profil])
    capsys.readouterr()
    datei = f"Lernblatt_Probe{'' if profil == 'standard' else '_' + profil}.html"
    assert main(["check", ausgabe("Probe", datei)]) == 0
    aus = capsys.readouterr().out
    return [z.strip() for z in aus.splitlines() if z.strip().startswith(("FEHLT", "DOPPELT"))], aus


def _voll(lb, bild=True, label=False, auftraege=True):
    lb.h_topic("Autoencoder")
    lb.para(SATZ.replace("Encoder", "<b>Encoder</b>"))
    if bild:
        lb.pic("VL01-1.png", anteil=0.57)
    if label:
        lb.bullet("Projektion")
    lb.para("Projektion und Latentraum sind verschieden")
    if auftraege:
        lb.auftrag("Deck p1 m2", "Deck p1 m3")


def test_a_complete_sheet_has_no_gap_and_no_duplicate(kurs, capsys):
    zeilen, aus = _pruefe(capsys, _voll)
    assert zeilen == []
    assert "1 von 1 Kasten, 1 von 1 Textmarker, 1 von 1 Notiz" in aus


def test_every_marked_word_leads_to_a_section_and_a_crop(kurs, capsys):
    _pruefe(capsys, _voll)
    spur = json.loads(open(cache("Probe", "spur.json"), encoding="utf-8").read())
    index = json.loads(open(cache("Probe", "regions", "VL_Deck.json"), encoding="utf-8").read())
    worte = {s["id"]: s["text"] for s in index["pages"][0]["spans"]}
    kasten = spur["Deck p1 m1"]
    assert kasten["bild"] == ["autoencoder", "VL01-1.png"]
    orte = [(worte[i], ort) for i, (_, ort) in kasten["woerter"].items()]
    # Das Label steht nur im Bild, dasselbe Wort im Satz darunter als Text.
    assert ("Projektion", "bild:VL01-1.png") in orte and ("Projektion", "text") in orte
    assert spur["Deck p1 m3"] == {"rolle": "Notiz", "abschnitt": "autoencoder"}


def test_without_the_figure_its_label_must_appear_once_as_text(kurs, capsys):
    zeilen, _ = _pruefe(capsys, lambda lb: _voll(lb, bild=False))
    assert zeilen == ["FEHLT     Deck p1 m1: 1 von 3 Zeilen fehlen: „Projektion“, Grafik fehlt"]
    zeilen, _ = _pruefe(capsys, lambda lb: _voll(lb, bild=False, label=True))
    assert zeilen == ["FEHLT     Deck p1 m1: Grafik fehlt"]


def test_the_label_as_extra_text_beside_the_figure_is_a_duplicate(kurs, capsys):
    zeilen, _ = _pruefe(capsys, lambda lb: _voll(lb, label=True))
    assert [z.split()[0] for z in zeilen] == ["DOPPELT"]


def test_unanswered_marks_are_named_with_their_wording(kurs, capsys):
    zeilen, _ = _pruefe(capsys, lambda lb: _voll(lb, auftraege=False))
    assert zeilen == [
        "FEHLT     Deck p1 m2: Textmarker ohne lb.auftrag(): „Encoder verdichtet“",
        "FEHLT     Deck p1 m3: Notiz ohne lb.auftrag(): „Encoder genauer erklären“",
    ]


def test_an_unknown_reference_is_a_warning(kurs, capsys):
    def inhalt(lb):
        _voll(lb)
        lb.auftrag("Deck p9 m1")

    _, aus = _pruefe(capsys, inhalt)
    assert "lb.auftrag('Deck p9 m1') trifft keine Markierung" in aus


def test_the_short_sheet_may_drop_lines_but_not_a_whole_box(kurs, capsys):
    def ohne_satz(lb):
        lb.h_topic("Autoencoder")
        lb.para(SATZ)
        lb.auftrag("Deck p1 m2", "Deck p1 m3")

    assert _pruefe(capsys, ohne_satz, "kurz")[0] == []

    def leer(lb):
        lb.h_topic("Etwas anderes")
        lb.auftrag("Deck p1 m2", "Deck p1 m3")

    zeilen, _ = _pruefe(capsys, leer, "kurz")
    assert [z.split(":")[0] for z in zeilen] == ["FEHLT     Deck p1 m1"]


def test_a_changed_deck_is_reported_as_stale(kurs, capsys):
    with fitz.open(kurs) as doc:
        doc.new_page()
        doc.saveIncr()
    assert "Deck.pdf: Seitenindex veraltet" in _pruefe(capsys, _voll)[1]


def test_references_never_reach_the_learner(kurs, capsys):
    _pruefe(capsys, _voll)
    doc = open(ausgabe("Probe", "Lernblatt_Probe.html"), encoding="utf-8").read()
    assert "p1 m" not in doc and "Deck p" not in doc


def test_an_omission_with_a_reason_is_no_gap(kurs, capsys):
    def inhalt(lb):
        _voll(lb, bild=False)
        lb.weggelassen("Deck p1 m1", "Diagramm steht schon in Kapitel 2")

    zeilen, aus = _pruefe(capsys, inhalt)
    assert zeilen == [] and "1 Kästen fehlen teilweise mit Grund" in aus
    assert (
        "Kapitel 2" not in open(ausgabe("Probe", "Lernblatt_Probe.html"), encoding="utf-8").read()
    )


def test_a_needless_reason_is_named(kurs, capsys):
    def inhalt(lb):
        _voll(lb)
        lb.weggelassen("Deck p1 m1", "stimmt nicht mehr")

    assert "ist überflüssig" in _pruefe(capsys, inhalt)[1]


def test_a_real_hyphen_at_the_line_end_and_a_label_beside_the_text(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("LERNBLATT_ROOT", str(tmp_path))
    folien = tmp_path / "data" / "Probe" / "sources" / "slides"
    folien.mkdir(parents=True)
    with fitz.open() as doc:
        page = doc.new_page(width=600, height=400)
        page.insert_text((60, 120), "Das Protokoll hilft beim run-time knowledge-")
        page.insert_text((60, 135), "sharing zwischen Agenten")
        page.insert_text((60, 160), "Spezialisierte Teilaufgaben")
        page.insert_text((400, 160), "Koordinator")
        page.add_rect_annot((50, 100, 550, 180)).update()
        doc.save(folien / "Deck.pdf")
    assert main(["extract", "Probe"]) == 0

    def inhalt(lb):
        lb.h_topic("Protokoll")
        lb.para("Das Protokoll hilft beim run-time knowledge-sharing zwischen Agenten")
        lb.bullet("Koordinator")
        lb.bullet("Spezialisierte Teilaufgaben")

    zeilen, aus = _pruefe(capsys, inhalt)
    assert zeilen == [] and "EIGENTEXT" not in aus


def _deck(tmp_path, monkeypatch, zeilen, *kaesten):
    """Eine Folie mit `zeilen` als [(y, Text)] und Kästen."""
    monkeypatch.setenv("LERNBLATT_ROOT", str(tmp_path))
    folien = tmp_path / "data" / "Probe" / "sources" / "slides"
    folien.mkdir(parents=True)
    with fitz.open() as doc:
        page = doc.new_page(width=600, height=400)
        for y, text in zeilen:
            page.insert_text((60, y), text)
        for kasten in kaesten:
            page.add_rect_annot(kasten).update()
        doc.save(folien / "Deck.pdf")
    assert main(["extract", "Probe"]) == 0


def test_a_line_that_the_frame_only_touches_is_not_marked(tmp_path, monkeypatch, capsys):
    zeilen = [(100, "nach Bratman gilt"), (120, "Absichten setzen Filter")]
    _deck(tmp_path, monkeypatch, zeilen, (50, 102, 400, 126))
    index = json.loads(open(cache("Probe", "regions", "VL_Deck.json"), encoding="utf-8").read())
    seite = index["pages"][0]
    woerter = {s["id"]: s["text"] for s in seite["spans"]}
    mark = seite["marks"][0]
    # Bericht und Prüfung müssen dieselben Wörter als markiert ansehen.
    assert mark["text"] == "Absichten setzen Filter"
    assert " ".join(woerter[i] for i in mark["span_ids"]) == mark["text"]


def test_a_line_moved_above_its_predecessor_is_named(tmp_path, monkeypatch, capsys):
    a, b = "Verhalten in Wechselwirkung mit Umwelt", "Emergentes Verhalten entsteht daraus"
    # Der Titel steht in der PDF zuletzt, auf der Folie aber oben.
    _deck(
        tmp_path,
        monkeypatch,
        [(120, a), (140, b), (100, "Titel der ganzen Folie")],
        (50, 80, 400, 150),
    )

    def blatt(*texte, **grund):
        def inhalt(lb):
            lb.h_topic("Thema")
            for text in texte:
                lb.para(text)
            for warum in grund.values():
                lb.weggelassen("Deck p1 m1", warum)

        baue("Probe", inhalt, ["standard"])
        capsys.readouterr()
        assert main(["check", ausgabe("Probe", "Lernblatt_Probe.html")]) == 0
        return [z for z in capsys.readouterr().out.splitlines() if "VERSCHOBEN" in z]

    assert blatt("Titel der ganzen Folie", a, b) == []
    (zeile,) = blatt("Titel der ganzen Folie", b, a)
    assert "emergentes verhalten entsteht daraus" in zeile
    assert blatt("Titel der ganzen Folie", b, a, grund="Notiz verlangt diese Folge") == []


def test_a_line_moved_out_of_the_lower_box_is_named(tmp_path, monkeypatch, capsys):
    a, b = "Einschätzung eigener Fähigkeiten", "Mit beschränkten Mitteln brauchbar"
    zeilen = [(100, a), (200, b)]
    _deck(tmp_path, monkeypatch, zeilen, (50, 80, 400, 110), (50, 180, 400, 210))

    def verschoben(*texte):
        def inhalt(lb):
            lb.h_topic("Thema")
            for text in texte:
                lb.para(text)

        baue("Probe", inhalt, ["standard"])
        capsys.readouterr()
        assert main(["check", ausgabe("Probe", "Lernblatt_Probe.html")]) == 0
        return capsys.readouterr().out.count("VERSCHOBEN")

    assert verschoben(a, b) == 0
    assert verschoben(b, a) == 1


def test_a_cut_crop_is_named_until_there_is_a_reason(kurs, capsys):
    bilder = ausgabe("Probe", "bilder")
    args = ["--pdf", str(kurs), "--pages", "1", "--out", bilder, "--prefix", "VL01"]
    assert main(["crop", *args, "--rect", "60,150,300,300"]) == 0
    _, aus = _pruefe(capsys, _voll)
    assert "SCHNITT   VL01-1.png: Schrift oder Grafik läuft über den Rand" in aus

    def begruendet(lb):
        _voll(lb)
        lb.weggelassen("VL01-1.png", "Nutzer hat nur den linken Teil umrahmt")

    _, aus = _pruefe(capsys, begruendet)
    assert "SCHNITT" not in aus
