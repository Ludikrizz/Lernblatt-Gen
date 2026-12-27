"""Lernblatt Rechnerarchitektur. Muster für jedes Build-Skript, Erklärung: README.md daneben.

uv run python "Kurse/Rechnerarchitektur/work/build/build_lernblatt.py" kurz standard
"""

import sys

from lernblatt.sheet.html import baue

LANG = ("standard", "ausfuehrlich")

# Ausschnitte: lernblatt crop --pdf … --pages <p> --prefix VL04 --rect <rect>
# crop p3 --rect 40,165,685,278  (eigenes Rechteck, Grund in themenliste.md)
# crop p5 --rect 470,80,650,248


def inhalt(lb):
    # --- Deck 04: Caches (p1 und p9 unmarkiert, p4 ist eine Baustufe von p5)
    lb.h_deck("04 Caches")

    lb.h_topic("Grundbegriffe")  # p2 m1: Kasten mit Text, Definitionen im Wortlaut
    lb.glossar("Cache", "kleiner, schneller Speicher zwischen <b>Prozessor und Hauptspeicher</b>")
    lb.glossar("Treffer", "Das gesuchte Datum liegt <b>im Cache</b>")
    lb.glossar("Fehlzugriff", "Das Datum muss aus dem <b>Hauptspeicher</b> geholt werden")
    lb.para("Caches nutzen das <b>Lokalitätsprinzip</b>")
    with lb.ergaenzt("Lokalitätsprinzip"):  # p2 m2: gelber Textmarker, Quelle im Ledger
        lb.bullet(
            "Zeitlich: Kürzlich verwendete Daten und Befehle werden voraussichtlich "
            "in naher Zukunft <b>wieder benötigt</b>."
        )
        lb.bullet(
            "Räumlich: Daten und Befehle <b>in der Nähe</b> kürzlich verwendeter Daten und "
            "Befehle werden voraussichtlich in naher Zukunft benötigt."
        )
        with lb.fuer("ausfuehrlich"):  # Beispiel aus derselben Quelle
            lb.para(
                "Beim Durchlaufen eines Arrays A in einer Schleife werden die Variablen i und sum "
                "wiederholt genutzt (zeitlich) und die Elemente A[i] nacheinander (räumlich)."
            )
    lb.auftrag("04_Caches p2 m2")

    lb.h_topic("Speicherhierarchie")  # p3 m1: Text abschreiben, Grafik als Bild
    lb.para("Je <b>näher am Prozessor</b>, desto schneller und kleiner")
    # Bleibt auch in kurz: Stufen und Zeiten stehen nur im Bild.
    lb.pic("VL04-3.png", anteil=0.9, alt="Speicherstufen mit Zugriffszeiten")

    lb.h_topic("Ablauf eines Lesezugriffs")  # p5 (finale Baustufe) m1 Text, m2 Grafik

    def schritte():
        lb.bullet("1. Der Prozessor sendet die <b>Adresse</b> an den Cache")
        lb.bullet("2. <b>Treffer:</b> Der Cache liefert das Datum sofort")
        lb.bullet("3. <b>Fehlzugriff:</b> Der Cache lädt den <b>ganzen Block</b> nach")

    # Nur das Bild fällt in kurz weg: Die Zeiten zeigt schon p3. fuer() würde auch den Text löschen.
    if lb.profil == "kurz":
        schritte()
    else:
        with lb.neben("VL04-5.png", 0.25, alt="Prozessor, Cache und Hauptspeicher"):
            schritte()

    lb.h_topic("Mittlere Zugriffszeit")  # p6 m1: Formel, Beispiel, Hinweis des Dozenten
    lb.para("Die mittlere Zugriffszeit T hängt von der <b>Fehlerrate m</b> ab:")
    lb.formel(
        "<mrow><mi>T</mi><mo>=</mo><mi>H</mi><mo>+</mo><mi>m</mi><mo>×</mo><mi>S</mi></mrow>",
        "T gleich H plus m mal S",
    )
    lb.bullet("H: Trefferzeit")  # Formelzeichen sind Stichpunkte, keine Definitionen
    lb.bullet("S: Strafzeit für einen Fehlzugriff")
    with lb.fuer(*LANG), lb.beispiel():
        lb.para("H = 1 ns, m = 5 %, S = 100 ns ergibt <b>T = 6 ns</b>")
    lb.akzent("Achtung: Die Strafzeit kommt zur Trefferzeit dazu")
    lb.weggelassen("04_Caches p6 m1", "Die Zeile „Quelle: …“ ist eine Quellenangabe")

    lb.h_topic("Schreibstrategien")  # p7 m1, Notiz m2: „nebeneinander als Tabelle“
    lb.tabelle(
        ["", "Write-Through", "Write-Back"],
        [
            ["Schreiben", "sofort in Cache und Hauptspeicher", "zuerst nur in den Cache"],
            [
                "Vorteil",
                "Hauptspeicher ist <b>immer aktuell</b>",
                "<b>wenige Zugriffe</b> auf den Hauptspeicher",
            ],
            [
                "Nachteil",
                "<b>viele Zugriffe</b> auf den Hauptspeicher",
                "Cache braucht ein <b>Dirty Bit</b>",
            ],
        ],
    )
    with lb.ergaenzt("Dirty Bit"):  # p7 m2: „Dirty Bit erklären“, Quelle im Ledger
        lb.para(
            "Das Dirty Bit markiert eine Cache-Zeile, in die <b>geschrieben</b> wurde. Wird sie "
            "ersetzt, muss ihr Block in den <b>Hauptspeicher</b> geschrieben werden."
        )
    lb.auftrag("04_Caches p7 m2")

    lb.h_topic("Abbildungsverfahren")  # p8 unmarkiert, aber Übung 4 Aufgabe 2 braucht sie
    lb.sublabel("Zwei Verfahren:")
    lb.bullet(
        "Direkt abgebildet: Jeder Block hat <b>genau einen Platz</b>",
        unter=["schneller Vergleich", "Blöcke <b>verdrängen</b> sich gegenseitig"],
    )
    lb.bullet(
        "Vollassoziativ: Jeder Block darf an <b>jeden Platz</b>",
        unter=["keine Konflikte um Plätze", "Vergleich mit <b>allen Einträgen</b>"],
    )


baue("Rechnerarchitektur", inhalt, sys.argv[1:])
