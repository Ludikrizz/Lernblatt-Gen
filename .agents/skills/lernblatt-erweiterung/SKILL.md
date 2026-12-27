---
name: lernblatt-erweiterung
description: >-
  Beantwortet gelbe Textmarker und Notizen aus den Vorlesungs-PDFs mit belegten
  Definitionen, Erklärungen, Beispielen oder Grafiken aus einer Websuche. Nutze diesen
  Skill nach der Themenanalyse und vor dem Lernblatt-Generator, sobald ein Deck einen
  gelb markierten Begriff oder eine Notiz enthält, die eine Erklärung, ein Beispiel,
  eine Rechnung, einen Vergleich oder eine Grafik verlangt, oder wenn der Nutzer im Chat
  oder per `<mark>` mehr zu einer Stelle will. Ohne einen solchen Auftrag schreibt der
  Skill nichts, denn das Lernblatt enthält sonst nur Folientext. Übungen und Klausuren
  sind kein Auslöser.
---

# Lernblatt-Ergänzung (Stufe 2)

## Zweck

Das Lernblatt besteht aus dem Wortlaut der Folien. Dieser Skill liefert die einzige Ausnahme:
Zusätze, die der Nutzer durch eine Markierung verlangt. Verbindlich ist die Quellenregel in
`docs/style-guide.md`, Abschnitt 1.

Muster für Text und Ledger: `Beispiel/skripte/build_lernblatt.py` (p2 und p7) und
`Beispiel/docs/erweiterungen_quellen.md`. Die Erklärung dazu steht in `Beispiel/docs/README.md`.

## Auslöser

| Auslöser | Ergebnis |
|---|---|
| gelber Textmarker auf einem Begriff | Definition in 1–2 Sätzen |
| Notiz oder `<mark>` mit einem Auftrag | genau das Verlangte: Erklärung, Beispiel, Rechnung, Vergleich oder Grafik |
| Ansage des Nutzers im Chat oder in der Themenliste | wie eine Notiz |
| Kasten, unmarkierter Begriff, Übung, Klausur, eigene Idee | **nichts** |

## Eingaben

1. `Kurse/<Fach>/work/planning/themenliste.md` mit den freigegebenen Aufträgen
2. `Kurse/<Fach>/work/cache/markierungen.md` mit Wortlaut, Seite und Ziel
3. `Kurse/<Fach>/work/cache/text/` für die Suche auf den Folien
4. `docs/markierungen.md`, Regeln 2 und 3

## Ablauf je Auftrag

1. **Folien durchsuchen.** Steht die Antwort auf einer anderen Folie des Kurses, übernimm
   ihren Wortlaut als normalen Folientext. Dann ist der Auftrag fertig.
2. **Im Web suchen.** Nutze die lokalen Dienste SearXNG und Firecrawl oder die Websuche
   deiner Umgebung. Such mit allgemeinen Fachbegriffen. Lade nie Folien, Notizen oder Namen
   aus dem Kurs hoch.
3. **Quelle wählen.** Lehrbuch, Uni-Skript, offizielle Dokumentation oder Originalpaper. Lies
   die Stelle selbst, ein Suchtreffer reicht nicht. Bei einer Zahl oder einer strittigen
   Aussage brauchst du 2 unabhängige Quellen.
4. **Knapp schreiben.** 1–2 Sätze je Begriff, nah an der Quelle und mit den Bezeichnungen der
   Folien. Beispiele und Zahlen stammen aus der Quelle. Verlangt die Notiz eine Rechnung,
   rechne sie mit einem Skript nach.
5. **Quelle eintragen** in `Kurse/<Fach>/work/analyses/erweiterungen_quellen.md`:
   `Begriff | Deck und Seite | Auslöser | URL | belegte Aussage`.

Findest du keine verlässliche Quelle, lass den Zusatz weg und nenn ihn dem Nutzer. Schreib nie
aus dem Gedächtnis.

## Einbau

Der Zusatz steht direkt bei dem Thema mit der Markierung, nicht am Ende des Foliensatzes:

```python
lb.h_topic("Repräsentation von Bildern für Neuronale Netze")  # Folientitel 1:1
lb.bullet("…Wortlaut der Folie…")
with lb.ergaenzt("Faltung"):  # 08 p9, gelber Textmarker
    lb.para("…belegte Definition…")
```

- Ein Kasten je Auftrag. Mehrere Begriffe eines Themas teilen sich einen Kasten.
- Formeln mit `lb.formel()`, externe Grafiken mit `pic(hinweis="Quelle: …")`.
- Die Quelle eines Textes steht nur im Ledger, nicht im Lernblatt.
- Zeichne keine eigene Grafik. Such zuerst auf den Folien, dann extern. Findest du nichts,
  frag den Nutzer.

## Abschlussprüfung

- Jeder gelbe Begriff und jeder Auftrag ist beantwortet oder dem Nutzer als offen genannt.
- Jeder `ergaenzt()`-Kasten hat einen Auslöser und eine Zeile im Ledger.
- Kein Kasten steht ohne Auftrag im Lernblatt.
- `uv run lernblatt check "output/<Fach>/<datei>.html"` meldet kein `EIGENTEXT`, das nicht
  auf der Folie in einem Bild oder als Formel steht.
