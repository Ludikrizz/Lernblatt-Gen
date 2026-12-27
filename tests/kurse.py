"""Drei kleine erfundene Kurse. Sie prüfen, ob Befehle und Skills auf jedes Fach passen.

  Begriffe  viele Definitionen, Kästen, Textmarker und Notiz, Übung, keine Klausur
  Zinsen    viele Rechnungen und Formeln, Übung und Klausur, keine Markierung
  Netze     viele Diagramme, Kästen, Klausur, keine Übung

Zum Ausprobieren: uv run python tests/kurse.py <Ordner>, danach LERNBLATT_ROOT=<Ordner>.
"""

import sys
from pathlib import Path

import pymupdf as fitz

ROT = (1, 0, 0)


class Deck:
    def __init__(self, fusszeile):
        self.doc = fitz.open()
        self.fusszeile = fusszeile

    def folie(self, titel, zeilen=()):
        page = self.doc.new_page(width=720, height=540)
        page.draw_rect((0, 512, 720, 540), fill=(0.55, 0.65, 0.75), color=None)
        page.insert_text((40, 530), f"{self.fusszeile} - {self.doc.page_count}", fontsize=10)
        page.insert_text((40, 60), titel, fontsize=26)
        for i, zeile in enumerate(zeilen):
            page.insert_text((40, 120 + i * 30), zeile, fontsize=15)
        return page

    def speichere(self, pfad):
        pfad.parent.mkdir(parents=True, exist_ok=True)
        self.doc.save(pfad)
        self.doc.close()


def _kasten(page, rect):
    an = page.add_rect_annot(rect)
    an.set_colors(stroke=ROT)
    an.update()


def _notiz(page, rect, text):
    page.add_freetext_annot(rect, text, text_color=ROT)


def _blatt(pfad, titel, aufgaben):
    with fitz.open() as doc:
        page = doc.new_page()
        page.insert_text((50, 60), titel, fontsize=16)
        for i, aufgabe in enumerate(aufgaben, 1):
            page.insert_text((50, 80 + i * 40), f"Aufgabe {i}: {aufgabe}", fontsize=11)
        pfad.parent.mkdir(parents=True, exist_ok=True)
        doc.save(pfad)


def begriffe(quellen):
    d = Deck("Grundbegriffe der Bibliothek")
    d.folie("Organisatorisches", ["Vorlesung montags, Raum 4"])
    p = d.folie(
        "Bestand und Signatur",
        [
            "Bestand: alle Medien, die eine Bibliothek besitzt",
            "Signatur: Kennzeichen, das den Standort eines Mediums angibt",
            "Magazin: Lagerraum ohne Zutritt für Besucher",
        ],
    )
    _kasten(p, (30, 95, 640, 195))
    p.add_highlight_annot(p.search_for("Magazin")[0])
    p = d.folie(
        "Katalogarten",
        [
            "Formalkatalog: ordnet nach Verfasser und Titel",
            "Sachkatalog: ordnet nach dem Inhalt",
            "Beide Kataloge verweisen auf die Signatur",
        ],
    )
    _kasten(p, (30, 95, 640, 195))
    _notiz(p, (430, 220, 700, 260), "Formalkatalog und Sachkatalog nebeneinander als Tabelle")
    d.folie("Fernleihe", ["Fernleihe: Bestellung aus einer anderen Bibliothek", "Dauer: 5 Tage"])
    d.speichere(quellen / "Vorlesung" / "01_Bibliothek.pdf")
    _blatt(
        quellen / "Uebungen" / "blatt01.pdf",
        "Übungsblatt 1",
        ["Definieren Sie Signatur und Bestand.", "Wie lange dauert eine Fernleihe?"],
    )


def zinsen(quellen):
    d = Deck("Einführung in die Zinsrechnung")
    d.folie(
        "Einfache Verzinsung",
        [
            "Das Kapital K wächst jedes Jahr um den gleichen Betrag",
            "K(n) = K(0) * (1 + n * i)",
            "Beispiel: K(0) = 200, i = 0,05, n = 3 ergibt K(3) = 230",
        ],
    )
    d.folie(
        "Zinseszins",
        [
            "Die Zinsen werden jedes Jahr mitverzinst",
            "K(n) = K(0) * (1 + i)^n",
            "Beispiel: K(0) = 100, i = 0,1, n = 2 ergibt K(2) = 121",
        ],
    )
    d.folie("Geschichte der Banken", ["Die ersten Banken entstanden in Italien"])
    d.speichere(quellen / "Vorlesung" / "01_Zinsen.pdf")
    _blatt(
        quellen / "Uebungen" / "blatt01.pdf",
        "Übungsblatt 1",
        ["Berechnen Sie den Zinseszins für K(0) = 500, i = 0,02 und n = 2."],
    )
    _blatt(
        quellen / "Klausuren" / "klausur.pdf",
        "Probeklausur",
        ["Berechnen Sie K(4) bei einfacher Verzinsung mit K(0) = 100 und i = 0,03."],
    )


def _knoten(page, x, y, text):
    page.draw_rect((x, y, x + 110, y + 50), color=(0, 0, 0.5), fill=(0.85, 0.9, 1))
    page.insert_text((x + 14, y + 30), text, fontsize=13)


def netze(quellen):
    d = Deck("Rechnernetze kompakt")
    p = d.folie("Sterntopologie", ["Jedes Gerät hängt an einem zentralen Switch"])
    for x, y, text in ((300, 300, "Switch"), (80, 200, "Rechner A"), (520, 200, "Rechner B")):
        _knoten(p, x, y, text)
    p.draw_line((190, 235), (300, 315), width=2)
    p.draw_line((520, 235), (410, 315), width=2)
    _kasten(p, (30, 95, 690, 380))
    p = d.folie("Ringtopologie", ["Jedes Gerät hat genau zwei Nachbarn"])
    for x, y, text in ((300, 180, "Knoten 1"), (140, 330, "Knoten 2"), (460, 330, "Knoten 3")):
        _knoten(p, x, y, text)
    p.draw_line((330, 230), (220, 330), width=2)
    p.draw_line((380, 230), (490, 330), width=2)
    p.draw_line((250, 355), (460, 355), width=2)
    _kasten(p, (120, 165, 600, 400))
    d.folie("Kabeltypen", ["Kupferkabel und Glasfaser"])
    d.speichere(quellen / "Vorlesung" / "01_Netze.pdf")
    _blatt(
        quellen / "Klausuren" / "klausur.pdf",
        "Altklausur",
        ["Zeichnen Sie eine Sterntopologie mit zwei Rechnern und beschriften Sie sie."],
    )


KURSE = {"Begriffe": begriffe, "Zinsen": zinsen, "Netze": netze}


def lege_an(ordner):
    for name, kurs in KURSE.items():
        kurs(Path(ordner) / "Kurse" / name)


if __name__ == "__main__":
    lege_an(sys.argv[1])
