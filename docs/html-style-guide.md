# HTML-Style-Guide — Lernblätter

Ein Lernblatt = **eine scrollbare `.html` pro Fach und Länge** plus einen Ordner
`bilder/` daneben. Offline öffenbar, druckbar auf A4.

**Bilder werden verlinkt, nicht als base64 eingebettet.** Eingebettet wäre die Datei
631 statt 13 KB — auf der Platte egal, aber dann ist sie nicht mehr lesbar: wer sie
öffnet, zieht sich rund 160.000 Token Bildmüll in den Context. `save(bundle=True)`
erzeugt bei Bedarf die Ein-Datei-Fassung zum Verschicken.

Implementierung: `src/lernblatt/sheet/html.py`
(Klasse `LernblattHTML`). Inhaltlicher Stil: `style-guide.md`.

## Design-Entscheidungen
Gründe und Belege: [gestaltung.md](gestaltung.md).

| | `standard`, `ausfuehrlich` | `kurz` |
|---|---|---|
| Aufbau | eine Spalte, farbige Kästen mit Etikett | zwei Spalten, farbige Linie statt Kasten |
| Schrift | Lexend | Source Sans 3 (schmaler) |
| Größe am Bildschirm | 19 px | 19 px |
| Größe im Druck | 10,5 pt | 9,5 pt |

1. **Zentriertes weißes Blatt** auf hellgrauem Grund, ein durchgehender Scroll ohne
   Seiten-Paging. Unter 900 px Breite wird auch `kurz` einspaltig.
2. **Farbe zeigt die Art des Inhalts:** Blau `#1F549B` für Überschrift und Definition,
   Grün `#1B6E53` für Beispiele der Folie, Ocker `#8A5A00` für Ergänztes, Rot `#C0000C` für
   Hinweise des Dozenten.
3. **Fett sind nur Schlüsselwörter**, nie ganze Sätze.
4. **Bilder so breit wie auf der Folie**, nie über die native Pixelbreite skaliert.
   `pic(anteil=0.58)` setzt 58 % der Spalte. Den Wert gibt `lernblatt crop` aus. `kurz`
   verdoppelt ihn selbst, weil die Spalte nur halb so breit ist.
5. **Titel ist der Fachname, sonst nichts.** Kein Dozent, keine Quelle, kein
   Ground-Truth-Zusatz. Woher ein Abschnitt kommt, sagt der Foliensatz-Trenner.
6. **A4-Marker links** zeigen ungefähr, wo eine gedruckte Seite endet. Nur Orientierung
   beim Scrollen („wo mach ich weiter“), bewusst ungefähr.
7. **Hell**, kein Dark Mode, denn die Screenshots haben weißen Grund.
8. **Volle A4-Breite im Druck**, 10 mm Rand. Der Bildschirm bricht die Zeilen ungefähr gleich
   um. Überschreib diese Ränder in keinem Build-Skript.

### Schriften
Lexend und Source Sans 3 liegen mit ihrer Lizenz (SIL OFL 1.1) unter
`src/lernblatt/sheet/schriften/`. `save()` schreibt sie als `schriften.css` neben das
Lernblatt. **Verschicke diese Datei mit**, sonst zeigt der Browser eine Ersatzschrift. Mit
`save(bundle=True)` stecken Schriften und Bilder in der einen `.html`.

## Drei Überschriften-Ebenen
| Methode | Rendert | Wofür |
|---|---|---|
| `h1` (aus dem Konstruktor) | groß, blau | Fachname, einmal ganz oben |
| `h_deck` | blau mit Linie darunter | ein Foliensatz |
| `h_topic` | blau, in `kurz` mit hellblauem Balken | ein Thema, **Folientitel 1:1** |

`h_deck` ist wichtig, sobald mehr als eine Vorlesung im Blatt steht: ohne ihn
verschwimmen die Foliensätze zu einem Strom. Ein neuer Foliensatz beginnt im Druck nicht auf
einer neuen Seite, sonst bleibt davor viel Platz leer.

## Abschnitts-IDs und Inhaltsverzeichnis
Jeder Foliensatz und jedes Thema bekommt eine ID aus seinem Titel, etwa
`03-grundlagen--delta-regel`. Sie hängt nicht von der Reihenfolge ab und ist in allen
Längen gleich. Der Knopf **Inhalt** verlinkt alle Abschnitte und druckt nicht mit.
Er geht auch ohne Maus: Enter oder Leertaste öffnet, Tab wandert durch die Links, Escape schließt.

- **Titel geändert:** `baue()` meldet einmalig `Abschnitt entfallen` mit der alten ID.
  Setze sie fest: `lb.h_topic("Neuer Titel", id="03-grundlagen--delta-regel")`. Dasselbe
  gilt für `h_deck`. Ohne feste ID ändern sich dort auch die IDs seiner Themen.
- **Gleicher Titel im selben Foliensatz:** Die zweite ID endet auf `-2` und hängt damit
  doch an der Reihenfolge. `baue()` meldet das. Gib dem Thema eine eigene `id`.

## Eigene Korrekturen mit `<mark>`
Öffne die `.html` in einem Editor und schreib deinen Wunsch an die Stelle, die er meint:

```html
<p class="text">Die Lernrate steuert den Schritt. <mark>mit einem Beispiel erklären</mark></p>
```

Sag dem Agenten danach, dass er die Marks einarbeiten soll. Er geht so vor:

1. Alle `<mark>` in `output/` lesen. Der Text ist ein Wunsch zum Inhalt. Ist er unklar oder
   widerspricht er der Folie, frag nach.
2. Nur die Build- oder Kapitelquelle ändern, nie die Korrektur in der `.html` ausführen.
3. Das erledigte `<mark>` samt Text aus der `.html` löschen und neu bauen.
4. Die Meldung `Geändert in <Länge>: <Abschnitte>` prüfen. Dort dürfen nur Abschnitte
   stehen, die eine Korrektur betrifft.

Solange ein offenes `<mark>` in einer Datei steht, bricht `baue()` ab und nennt es. So geht
keine Korrektur verloren. Eine Änderung über „Untersuchen“ im Browser gilt nur bis zum
Neuladen, speichere sie also in der Datei.

## PDF-Druck auf A4

Der einzelne **A4**-Knopf ruft `window.print()` auf. Im Druckdialog kann das
Lernblatt als PDF gespeichert werden. Eine eigene PDF-Erzeugung und eine
zusammenhängende Endlosseite gehören nicht zur Toolchain. Der Knopf druckt sich
nicht mit.

`@media print` sonst: weißer Grund, Rahmen und Marker weg, Seitenzahl unten (nur Chrome
und Edge), `break-inside:avoid` auf Bildern, Tabellenzeilen und Listenpunkten. Überschrift und
`sublabel` bleiben bei dem Baustein, der ihnen folgt. Ein Kasten läuft auf der nächsten Seite
weiter. Ein Bild ist im Druck höchstens 85 mm hoch.

## Bau-Muster
```python
import sys

from lernblatt.sheet.html import LernblattHTML

lb = LernblattHTML("Lernblatt <Fach>", img_dir="<Ausgabeordner>/bilder")

lb.h_deck("03 Lineare Regression")  # Foliensatz-Trenner
lb.h_topic("Kleinste Quadrate")  # Folientitel 1:1
lb.para("Gesucht ist die Gerade mit der kleinsten <b>Summe der quadrierten Residuen</b>.")
lb.formel("<mrow><mi>x</mi><mo>=</mo><mn>1</mn></mrow>", "x gleich 1")
lb.sublabel("Modellannahmen:")
lb.glossar("Residuum", "Abstand zwischen Messwert und Vorhersage.")
lb.bullet("offenes Format (CSV statt Excel).", color="red")
with lb.beispiel("Gerade durch drei Punkte"):  # grüner Kasten
    lb.pic("VL03-11.png", anteil=0.62)  # so breit wie auf der Folie
with lb.neben("VL03-12.png", 0.35):  # Text links, schmales Bild rechts
    lb.bullet("Folientext, der zum Bild gehört")
with lb.ergaenzt("Residuum"):  # nur für einen Textmarker oder eine Notiz, mit Websuche
    lb.para("Belegte Definition aus der Quelle im Ledger.")
lb.tabelle(
    ["Verfahren", "Paradigma"],  # Zellen duerfen HTML enthalten
    [["Klassifikation", "überwacht"]],
)  #   lb.img_tag(...) setzt ein Bild rein
lb.pic("VL03-17_annot.png", anteil=0.8)
lb.save("Kurse/<Fach>/output/Lernblatt_<Fach>.html")
```
### Drei Längen aus einem Skript
Was die Längen inhaltlich unterscheidet, steht in `style-guide.md`, Abschnitt 2.

```python
import sys

from lernblatt.sheet.html import baue


def inhalt(lb):
    lb.h_topic("Online-Lernen")  # in jeder Länge
    lb.glossar("Lernrate", "gibt an, wie groß die Änderungen sind")
    lb.bullet("…wichtigster Stichpunkt der Folie…")
    with lb.fuer("standard", "ausfuehrlich"):
        with lb.neben("VL03-8.png", 0.24):
            lb.para("…übriger Folientext…")


baue("<Fach>", inhalt, sys.argv[1:])
```

- Dateien: `Lernblatt_<Fach>.html`, `Lernblatt_<Fach>_kurz.html` und
  `Lernblatt_<Fach>_ausfuehrlich.html`. Sie überschreiben sich nicht.
- Ohne Argument baut das Skript `standard` und jede Länge, die es schon gibt. So bleibt
  nach einer Ergänzung keine alte Fassung liegen.
- `h_deck`, `h_topic` und `glossar` sind in `fuer()` verboten. So hat jede Länge
  dieselben Themen und Definitionen.
- Der Lauf nennt die Wörter je Länge und die Bilder, die in `kurz` fehlen.
- Ein altes Skript mit `LernblattHTML(...)` und `save()` läuft unverändert weiter. Für
  weitere Längen verschiebst du seine Bausteine nach `inhalt(lb)`. Ausnahme: `kern()` und
  `fehler()` gibt es nicht mehr, weil sie eigenen Text verlangten. Ersetz sie durch den
  Wortlaut der Folie oder streich sie.

### Bausteine
`formel(mathml, aria)` setzt einen MathML-Inhalt als zentrierte Blockformel. `aria`
beschreibt sie für Screenreader. Jeder HTML-Formeltext nutzt diese Methode. Formeln,
die bereits im Folien-Crop stehen, werden nicht nochmals als HTML gesetzt. Nutze MathML statt Plaintext oder sichtbarem
LaTeX-Quelltext; eine zusätzliche JavaScript-Bibliothek ist nicht nötig.

`bullet()` setzt ein führendes Label
vor einem Doppelpunkt automatisch fett. Weitere Schlüsselwörter werden im Quelltext
mit `<b>...</b>` oder sparsam mit `<u>...</u>` ausgezeichnet. So bleibt die
Hervorhebung eine Leseführung und wird nicht zur Vollfettung. Die erste
Tabellenspalte wird automatisch fett gesetzt.

`glossar(t, d)` setzt den fetten Begriff und dahinter die Definition in einen blauen
Kasten. Aufeinanderfolgende Definitionen teilen sich einen Kasten, jeder andere Aufruf
schließt ihn. Aufeinanderfolgende `bullet` bilden ebenso eine Liste.

`with beispiel(titel):` rahmt ein Beispiel der Folie grün ein, etwa Bild, Tabelle und Rechnung.
Heißt es auf der Folie nur „Beispiel:“, lass den Titel weg. Das Wort steht schon am Kasten.

`with ergaenzt(titel):` ist der einzige Platz für Text, der nicht auf den Folien steht. Wann
er erlaubt ist, steht in `style-guide.md`, Abschnitt 1. `lernblatt check` meldet eigenen Text
an jeder anderen Stelle.

`auftrag("<Deck> p<Seite> <Kennung>")` hält fest, dass dieser Abschnitt einen Textmarker oder
eine Notiz erledigt. Im Blatt ist davon nichts zu sehen. Kästen brauchen keinen Aufruf, ihren
Inhalt findet `lernblatt check` selbst.

`weggelassen("<Deck> p<Seite> <Kennung>", "Grund")` hält fest, warum ein Teil eines Kastens mit
Absicht fehlt: Eine Notiz verlangt weniger, die Zeile ist eine Quelle oder Fußzeile, das Bild ist
Schmuck oder steht schon an anderer Stelle. Ohne solchen Grund bau den Teil ein. Bei `SCHNITT` ist
der Ort der Bildname: `weggelassen("05a-14.png", "…")`. Schreib nur einen Grund, den die Folie oder
die Notiz wörtlich hergibt.

`with neben(bild, anteil):` setzt den Text darin links und das Bild rechts mit `anteil` der
Breite. Nutze es für jedes Bild unter rund 55 % Breite. Auf dem Handy und in `kurz` steht das
Bild darunter. Verschachtele keine Kästen. `raw(markup)` ist die Notluke für inline-SVG — sparsam,
sonst driftet der Stil auseinander. `pic(hinweis="…")` setzt eine Caption und ist
nur für Grafiken gedacht, die **nicht** von den Folien stammen.

## Sichtprüfung
`uv run lernblatt check "Kurse/<Fach>/output/Lernblatt_<Fach>.html"` meldet:

| Meldung | Bedeutung |
|---|---|
| `FEHLT` | Markierte Zeile, Grafik oder ein Auftrag ist nicht im Blatt angekommen |
| `DOPPELT` | Text steht im Bild und noch einmal im HTML |
| `EIGENTEXT` | Satz steht nicht auf den Folien und nicht in `ergaenzt()` |
| `GEÄNDERT` | Der Satz weicht in einer Zahl oder einer Verneinung von der Folie ab, oder die Definition gehört dort zu einem anderen Begriff |
| `VERSCHOBEN` | Eine Zeile steht im Blatt vor einer, die auf der Folie über ihr steht |
| `SCHNITT` | Ein Crop im Blatt durchtrennt Text oder ein Bild der Folie |
| `GEKÜRZT` | Ein Punkt in `kurz` steht nicht wörtlich in `standard` oder gehört dort zu einem anderen Label |
| `OFFEN` | Einer Überschrift, einem Label oder einem Satz fehlt die Fortsetzung, etwa die Formel nach „folgenden Formeln“ |
| `BREIT` | Text oder Formel ragt aus der Spalte oder über den Rand |
| `KLEIN` | Der Druck ist verkleinert, weil etwas über den Rand ragt |
| `LEER` | mehr als 20 % der gedruckten Seite sind unten leer |
| `NEBEN` | neben einem schmalen Bild steht kein Text |

Der Befehl druckt dafür mit dem installierten Chrome. Öffne das HTML danach im Browser oder
sieh einen Headless-Screenshot an.

## Bekannte Grenze
Der Auto-Crop ist ein Rechteck. Sitzt neben dem Titel ein Bild, bleibt der Titel im
Screenshot — `lernblatt crop` meldet das. Bei markierten Folien umgeht `--rect` den
Auto-Crop ganz.
