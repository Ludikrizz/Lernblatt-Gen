# Gestaltung: was wir tun und warum

Diese Datei begründet das Aussehen der Lernblätter. Jede Regel nennt das Lernprinzip
dahinter und wie gut es belegt ist. Wie man die Regeln anwendet, steht in
[style-guide.md](style-guide.md) und [html-style-guide.md](html-style-guide.md).

**Belegstärke:** **stark** = Metaanalyse, **mittel** = Übersichtsarbeit oder einzelne
Studie, **eigene Wahl** = kein brauchbarer Beleg gefunden. *g* und *d* sind Effektstärken:
0,2 ist klein, 0,5 mittel, 0,8 groß.

## Regeln mit Lernprinzip

| Regel | Warum | Prinzip | Beleg |
|---|---|---|---|
| Nur Schlüsselwörter fett | Der Blick findet den Kern eines Satzes sofort. | Signalisierung, typografische Hervorhebung (*typographic cueing*) | stark [1, 2] |
| Nie ganze Sätze fett | Fett wirkt nur im Kontrast zum normalen Text. | Signalisierung | mittel [3, 4] |
| Bild direkt neben seinen Text | Niemand muss zwischen zwei Stellen suchen und sich dabei etwas merken. | Räumliche Nähe (*spatial contiguity*) | stark, *g* = 0,63 [5] |
| Ein Thema = ein Block mit dem Folientitel als Überschrift | Kleine, abgeschlossene Einheiten lassen sich leichter verarbeiten. | Segmentierung | stark, klein bis mittel [6] |
| Keine Dekoration | Interessantes ohne Bezug zum Stoff lenkt ab. | Kohärenz (*seductive details*) | stark [7] |
| Text aus einem Bild nicht wiederholen | Bild und gleicher Text belasten beide den visuellen Kanal. | Redundanz | mittel, Befunde gemischt [8] |
| Zahlenbeispiel der Folie direkt unter der Formel | Ein vollständiger Lösungsweg entlastet beim ersten Lernen. | Lösungsbeispiele (*worked examples*) | stark für Mathematik, *g* = 0,48 [10] |

## Fett richtig einsetzen

1. Fett sind der Begriff einer Definition, das Label vor einem Doppelpunkt und das
   Schlüsselwort eines Satzes.
2. Höchstens eine bis zwei Stellen je Satz. Diese Zahl ist unsere eigene Wahl, die
   Forschung nennt keine Grenze.
3. Fett ist das Wort, nach dem in der Klausur gefragt wird, nicht das auffälligste.
4. Farbe zeigt die Art des Inhalts: Blau für Überschrift und Definition, Grün für
   Beispiel, Ocker für Ergänztes, Rot für Hinweise des Dozenten. Jeder Kasten trägt zusätzlich ein Etikett, damit
   der Druck in Schwarz-Weiß verständlich bleibt. In `kurz` steht statt des Kastens nur
   eine farbige Linie, und der Begriff ersetzt das Etikett „Definition“.

Vorsicht: Hervorhebung verbessert vor allem das Behalten der **hervorgehobenen** Stellen.
Nicht markierter Text profitiert oft nicht [4]. Ein falsch gewähltes Schlüsselwort lenkt
also vom Richtigen ab.

## Schrift und Seite

| Regel | Warum | Beleg |
|---|---|---|
| Druck mit 10,5 pt, `kurz` mit 9,5 pt | 9 bis 12 pt gelten bei normalem Leseabstand als am besten lesbar. | mittel [3] |
| Bildschirm groß, mindestens 19 px | Auf Webseiten stiegen Lesbarkeit und Verständnis bis 18 pt (rund 24 px). | mittel [11] |
| Volle A4-Breite, 10 mm Rand, auch am Bildschirm gleich lange Zeilen | Wunsch des Nutzers: weniger Seiten und weniger Leerraum. Empfohlen sind 60 bis 70 Zeichen je Zeile, unsere Zeilen sind länger. Definitionen, Listen und `neben()` verkürzen viele davon. | eigene Wahl, gegen [3] |
| Text neben schmalen Bildern | Spart Platz und hält Bild und Text zusammen. | stark für die Nähe [5] |
| Kein Seitenwechsel vor einem Foliensatz, Kästen laufen weiter | Sonst bleiben ganze Seitenteile leer. | eigene Wahl |
| `kurz`: Kapiteltitel steht im Druck in der Spalte, nicht über beiden | Über beide Spalten gesetzt stand er allein am Seitenende, getrennt von seinem Text. | stark für die Nähe [5] |
| `kurz` in zwei Spalten | Kurze Zeilen lassen sich beim Suchen nach einem Wort schneller überfliegen. | mittel [3] |
| Dunkler Text auf weißem Grund | Im Druck deutlich lesbarer als heller Text auf dunklem Grund. | mittel [3] |
| Keine langen kursiven Texte | Kursiv wird langsamer gelesen. | mittel [3] |
| Lexend, in `kurz` Source Sans 3 | Lexend wirkt klar und ruhig, Source Sans 3 ist schmaler und spart Platz. θ, η und Σ fehlen in Lexend und kommen aus Source Sans 3. | eigene Wahl |

**Zu „Lernschriften“:** Für Lexend fanden wir nur eine kleine Studie der Hersteller mit
rund 20 Kindern [12]. Schriften für Legasthenie zeigen in einer Metaanalyse keinen
Vorteil, *g* = −0,04 [13]. Lexend ist deshalb eine Geschmacksfrage, kein belegter
Lernvorteil. Größe, Zeilenlänge und Hervorhebung zählen mehr.

## Eigene Wahl ohne Beleg

Für farbige Kästen, die Zahl der Farben und den Leerraum fanden wir keine brauchbare
Studie. Die Kästen sind eine Anwendung der Signalisierung: Man erkennt Definition,
Beispiel und Ergänzung, ohne den Text zu lesen.

## Warum nur Folientext

Der Nutzer lernt mit dem Wortlaut der Vorlesung. Eine eigene Zusammenfassung kann falsch
gewichten und ist vom Folientext nicht zu unterscheiden. Deshalb gibt es keine Kernaussagen
und keine Kästen für typische Fehler. Was der Nutzer zusätzlich verlangt, steht belegt in
einem eigenen Kasten. Das ist eine Entscheidung des Nutzers, kein Befund aus einer Studie.

## Bewusst nicht enthalten

**Eigene Fragen zum Selbsttest** stehen nicht im Lernblatt, weil sie kein Folientext sind.
Der Testeffekt ist aber gut belegt: Selbst abrufen festigt mehr als nochmal lesen,
*g* = 0,50 [9]. Der Knopf „Abfragen“ verdeckt deshalb am Bildschirm alle Definitionen. Sag
eine auf und deck sie dann mit einem Klick auf. Der Druck zeigt immer alles. Das Blatt
speichert nichts und bewertet nichts, damit es eine einfache Datei bleibt.

## Quellen

1. Schneider, Beege, Nebel, Rey (2018): Signalisierung, Behalten *g* = 0,53, Transfer
   *g* = 0,33. [doi.org/10.1016/j.edurev.2017.11.001](https://doi.org/10.1016/j.edurev.2017.11.001) ª
2. Ponce, Mayer, Méndez (2022): vom Autor gesetzte Hervorhebung, Behalten und Verstehen
   je *d* = 0,44, 36 Artikel. [doi.org/10.1007/s10648-021-09654-1](https://doi.org/10.1007/s10648-021-09654-1)
3. Lonsdale (2014): Übersicht zur Lesbarkeit gedruckter Texte.
   [eprints.whiterose.ac.uk/82895](https://eprints.whiterose.ac.uk/id/eprint/82895/)
4. Lorch (1989): Übersicht zu Signalen in Texten.
   [doi.org/10.1007/BF01320135](https://doi.org/10.1007/BF01320135)
5. Schroeder, Cenkci (2018): 58 Vergleiche.
   [doi.org/10.1007/s10648-018-9435-9](https://doi.org/10.1007/s10648-018-9435-9)
6. Rey u. a. (2019): 56 Untersuchungen, meist mit Videos und Animationen.
   [doi.org/10.1007/s10648-018-9456-4](https://doi.org/10.1007/s10648-018-9456-4)
7. Sundararajan, Adesope (2020).
   [doi.org/10.1007/s10648-020-09522-4](https://doi.org/10.1007/s10648-020-09522-4)
8. Übersicht zu zwei Arten von Redundanz (2023), 63 Studien.
   [PMC10192876](https://pmc.ncbi.nlm.nih.gov/articles/PMC10192876/)
9. Rowland (2014). [doi.org/10.1037/a0037559](https://doi.org/10.1037/a0037559) ª
10. Barbieri u. a. (2023): 55 Studien.
    [doi.org/10.1007/s10648-023-09745-1](https://doi.org/10.1007/s10648-023-09745-1)
11. Rello, Pielot, Marcos (2016): 104 Personen.
    [pielot.org](https://pielot.org/pubs/Rello2016-Fontsize.pdf)
12. Angaben des Herstellers: [lexend.com](https://www.lexend.com/)
13. Azzarello u. a. (2026): 15 Studien.
    [strathprints.strath.ac.uk/97732](https://strathprints.strath.ac.uk/97732/)

ª Werte aus einer zitierenden Arbeit oder der Trefferliste, die Originalseite war nicht
abrufbar. Bei 2, 5, 6, 7 und 10 wurde die Zusammenfassung gelesen, nicht der volle Text.
