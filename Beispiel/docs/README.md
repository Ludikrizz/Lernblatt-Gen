# Referenzbeispiel: so sieht ein Lernblatt aus

**Das Muster für Aufbau, Stil und Form.** Lies diese Datei zuerst, dazu
`themenliste.md` vor einer Themenliste und `build_lernblatt.py` vor einer Ergänzung, einem Bau oder
einer Prüfung. Mach es genauso. Kannst du Bilder lesen, sieh dir auch die Seiten an. Der Kurs ist
erfunden: Übernimm die Form, nie den Inhalt.

| Schritt | Datei | Was sie zeigt |
|---|---|---|
| Eingabe | `Beispiel/folien.png` | 9 Folien mit Kästen, Textmarker und Notiz |
| Stufe 1 | `Beispiel/docs/themenliste.md` | Themenliste **nach** der Freigabe. Du schreibst `Freigabe: offen` und wartest auf den Nutzer |
| Stufe 2 | `Beispiel/docs/erweiterungen_quellen.md` | Quellen der 2 Zusätze |
| Stufe 3 | `Beispiel/skripte/build_lernblatt.py` | **der Quelltext des Lernblatts** |
| Ergebnis | `Beispiel/blatt-standard-1.png`, `Beispiel/blatt-standard-2.png`, `Beispiel/blatt-kurz-1.png` | die gedruckten Seiten |
| Ergebnis | `Beispiel/Lernblatt_Rechnerarchitektur.html`, `Beispiel/Lernblatt_Rechnerarchitektur_kurz.html` | das Blatt für den Browser, mit `bilder/` und `schriften/` daneben wie unter `output/<Fach>/`. Zum Nachbauen lies das Build-Skript, nicht das HTML |

## Von der Folie zum Blatt

Das Übungsblatt dazu hat 3 Aufgaben: T berechnen (p6), Abbildungsverfahren vergleichen (p8), LRU
erklären (keine Folie).

| Folie | Auf der Folie | Im Blatt | Warum |
|---|---|---|---|
| p1 | „Organisatorisches“, unmarkiert | nichts | unmarkiert, keine Aufgabe braucht sie |
| p2 | Kasten: 3 Zeilen „Begriff: Erklärung“ | `glossar()` je Begriff, ein blauer Kasten | Definitionen im Wortlaut, Reihenfolge der Folie |
| p2 | gelb: „Lokalitätsprinzip“ | `ergaenzt()` direkt darunter, dazu `auftrag()` | Textmarker = Begriff erklären. Erst auf den anderen Folien suchen. Hier erklärt ihn keine, also Websuche mit Quelle |
| p3 | Kasten: Satz über einer breiten Grafik | `para()`, dann `pic()` | der Satz steht für sich, die Aussage der Grafik steckt im Bild |
| p3 | Legende unter der Grafik | eigenes Rechteck | der empfohlene `Crop` schneidet sie ab, Grund in der Themenliste |
| p4 | Baustufe von p5 | nichts | nur die letzte Stufe zählt (`final p5`) |
| p5 | Kasten 1: Schritte, Kasten 2: schmale Grafik | `neben()` mit `bullet("1. …")` darin | Bild unter 55 % Breite, Text daneben |
| p5 | Zeiten rechts neben der Grafik | Rechteck `mit Beschriftung` | die Zahlen gehören zur Grafik und stehen nicht nochmals als Text |
| p6 | Formel | `formel()` | MathML, nie Klartext |
| p6 | „H: Trefferzeit“ unter der Formel | `bullet()` | Formelzeichen und Aufzählungen sind Stichpunkte. `glossar()` ist nur für Fachbegriffe, die man auswendig lernt |
| p6 | Zeile „Beispiel: …“ | `beispiel()` ohne Titel | das Etikett am Kasten sagt schon „Beispiel“ |
| p6 | roter Satz des Dozenten | `akzent()` | Rot ist nur für Hinweise des Dozenten |
| p6 | Zeile „Quelle: …“ im Kasten | `weggelassen()` mit Grund | Quellenangaben kommen nicht ins Blatt |
| p7 | Notiz: „nebeneinander als Tabelle“ | `tabelle()`, Zellen im Wortlaut | Notiz = Auftrag zur Form |
| p7 | Notiz: „Dirty Bit erklären“ | `ergaenzt()`, dazu `auftrag()` | zweiter Auftrag derselben Notiz. Keine andere Folie erklärt ihn, also Websuche mit Quelle |
| p8 | unmarkiert, Zeile mit Doppelpunkt über einer Liste | `sublabel()`, `bullet(…, unter=[…])` | Übung 4.2 braucht die Folie, Text wörtlich |
| p9 | „Geschichte“, unmarkiert | nichts | wie p1 |
| – | LRU aus Übung 4.3 | nichts, steht unter `Offene Punkte` | keine Folie, der Nutzer entscheidet |

## Was in jeder Länge steht

| Baustein | `kurz` | `standard` | `ausfuehrlich` |
|---|---|---|---|
| Themen, Definitionen, Formel, Hinweis, Zusätze | ja | ja | ja |
| Bild p3 | ja, Stufen und Zeiten stehen nur dort | ja | ja |
| Bild p5 | nein, die Schritte stehen im Text, die Zeiten in p3 | ja | ja |
| Zahlenbeispiel p6 | nein, `kurz` hat höchstens 3 Stichpunkte je Thema | ja | ja |
| Beispiel aus der Quelle zum Textmarker | nein | nein | ja |

`kurz` lässt ganze Bausteine weg und formuliert nichts um. Gesteuert wird das im selben Text mit
`with lb.fuer("standard", "ausfuehrlich"):`. Fällt nur das Bild von `neben()` weg, steht der Text in
einer Funktion und `lb.profil` entscheidet, siehe p5 im Build-Skript.

## Aussehen in Kürze

- Überschrift = Folientitel 1:1, darunter sofort Folientext. Kein Einleitungssatz.
- Höchstens 1 bis 2 fette Stellen je Satz, nie ein ganzer Satz. Ein Label vor `:` wird nur in
  `bullet()` und `akzent()` von selbst fett. In `para()` und nach einer Nummer setzt du `<b>`.
- Farbe zeigt die Art: Blau Definition, Grün Beispiel, Ocker Ergänztes, Rot Hinweis des Dozenten.
- Keine Seitenzahlen, Dateinamen oder Kennungen im Blatt. Sie stehen als Kommentar im Build-Skript.

## So nicht

| Falsch | Richtig | Meldung von `lernblatt check` |
|---|---|---|
| `para("Caches sind wichtig, weil sie Zeit sparen.")` | streichen, das steht auf keiner Folie | `EIGENTEXT` |
| `glossar("Treffer", "Datum wurde im Cache gefunden")` | `glossar("Treffer", "Das gesuchte Datum liegt im Cache")` | `EIGENTEXT` |
| `para("T = H + m × S")` | `formel("<mrow>…</mrow>", "T gleich H plus m mal S")` | keine, selbst prüfen |
| `bullet("Hauptspeicher: 100 ns")` neben dem Bild von p5 | nur das Bild | `DOPPELT` erst bei längerem Text, kurze Stellen selbst prüfen |
| `pic("VL04-5.png", anteil=0.25)` allein | `with lb.neben("VL04-5.png", 0.25):` | `NEBEN` |
| LRU aus dem Gedächtnis erklären | unter `Offene Punkte` nennen und fragen | `EIGENTEXT`, aber nichts in `ergaenzt()`: Auslöser und Quelle selbst prüfen |
| `with lb.fuer("standard"): lb.glossar(…)` | Definition außerhalb von `fuer()` | der Bau bricht ab |

## Selten, deshalb nicht im Beispiel

| Baustein | Wann |
|---|---|
| `glossar()` und `auftrag()` ohne `ergaenzt()` | eine **andere** Folie erklärt den gelb markierten Begriff, dann gilt ihr Wortlaut |
| `tabelle(…, zeilentitel=False)` | die erste Spalte enthält normalen Text statt Zeilentitel |
| `pic(hinweis="Quelle: …")` | nur für eine Grafik, die nicht von den Folien stammt |
| `img_tag()` in `tabelle()` | die Notiz verlangt Bilder in einer Tabelle |
| `bullet(color="red")` | der Dozent hebt einen Punkt in einer Liste rot hervor |
| `lernblatt annotate` | eine Notiz verlangt eine eingetragene Lösung im Bild |
| `raw()` | Notlösung, wenn kein Baustein passt |
| Deck ohne Markierungen | die Auswahl folgt der Themenliste, siehe `docs/markierungen.md`, Regel 5 |

Regeln und Grenzfälle stehen in `docs/style-guide.md`, `docs/html-style-guide.md`,
`docs/markierungen.md` und `docs/bild-zuschnitt.md`. Widerspricht das Beispiel einer Regel, gilt die
Regel. Melde den Widerspruch.

Neu erzeugen nach einer Änderung an Stil oder Bausteinen:
`uv run python Beispiel/skripte/erzeugen.py`. Das Skript erneuert die Bilder und
die HTML-Dateien. Der ganze Kurs mit PDFs liegt danach unter `scratch/beispiel/`.
