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
   Grün `#1B6E53` für Beispiele, Rot `#C0000C` für typische Fehler und Klausur-Hinweise.
3. **Fett sind nur Schlüsselwörter.** Auch die Kernaussage steht in normaler Schrift und
   hat ein fettes Schlüsselwort. `baue()` nennt Kernaussagen ohne `<b>`.
4. **Bilder so breit wie auf der Folie**, nie über die native Pixelbreite skaliert.
   `pic(anteil=0.58)` setzt 58 % der Spalte. Den Wert gibt `lernblatt crop` aus. `kurz`
   verdoppelt ihn selbst, weil die Spalte nur halb so breit ist.
5. **Titel ist der Fachname, sonst nichts.** Kein Dozent, keine Quelle, kein
   Ground-Truth-Zusatz. Woher ein Abschnitt kommt, sagt der Foliensatz-Trenner.
6. **A4-Marker links** zeigen ungefähr, wo eine gedruckte Seite endet. Nur Orientierung
   beim Scrollen („wo mach ich weiter“), bewusst ungefähr.
7. **Hell**, kein Dark Mode, denn die Screenshots haben weißen Grund.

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
verschwimmen die Foliensätze zu einem Strom. Im Druck beginnt jeder Foliensatz
(außer dem ersten) auf einer neuen Seite. In `kurz` läuft der Text weiter.

## Abschnitts-IDs und Inhaltsverzeichnis
Jeder Foliensatz und jedes Thema bekommt eine ID aus seinem Titel, etwa
`03-grundlagen--delta-regel`. Sie hängt nicht von der Reihenfolge ab und ist in allen
Längen gleich. Der Knopf **Inhalt** verlinkt alle Abschnitte und druckt nicht mit.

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
und Edge), `break-inside:avoid` auf Bildern, Kästen, Tabellenzeilen und Listenpunkten. Überschrift,
`kern` und `sublabel` bleiben bei dem Baustein, der ihnen folgt.

## Bau-Muster
```python
import sys

from lernblatt.sheet.html import LernblattHTML

lb = LernblattHTML("Lernblatt <Fach>", img_dir="<Ausgabeordner>/bilder")

lb.h_deck("03 Lineare Regression")  # Foliensatz-Trenner
lb.h_topic("Kleinste Quadrate")  # Folientitel 1:1
lb.kern("Die Gerade minimiert die <b>Summe der quadrierten Residuen</b>.")
lb.formel("<mrow><mi>x</mi><mo>=</mo><mn>1</mn></mrow>", "x gleich 1")
lb.sublabel("Modellannahmen:")
lb.glossar("Residuum", "Abstand zwischen Messwert und Vorhersage.")
lb.bullet("offenes Format (CSV statt Excel).", color="red")
with lb.beispiel("Gerade durch drei Punkte"):  # grüner Kasten
    lb.pic("VL03-11.png", anteil=0.62)  # so breit wie auf der Folie
lb.fehler("Residuen <b>senkrecht</b> messen, nicht zur Geraden.")  # roter Kasten
lb.tabelle(
    ["Verfahren", "Paradigma"],  # Zellen duerfen HTML enthalten
    [["Klassifikation", "überwacht"]],
)  #   lb.img_tag(...) setzt ein Bild rein
lb.akzent("Klausur-Aufgabe: …")
lb.pic("VL03-17_annot.png", anteil=0.8)
lb.save("data/<Fach>/output/Lernblatt_<Fach>.html")
```
### Drei Längen aus einem Skript
Was die Längen inhaltlich unterscheidet, steht in `style-guide.md`, Abschnitt 2.

```python
import sys

from lernblatt.sheet.html import baue


def inhalt(lb):
    lb.h_topic("Online-Lernen")  # in jeder Länge
    lb.kern("Nach <b>jedem Beispiel</b> werden die Gewichte angepasst.")
    lb.glossar("Lernrate", "gibt an, wie groß die Änderungen sind")
    with lb.fuer("kurz"):
        lb.bullet("Ende: sobald kein Beispiel mehr falsch ist.")
    with lb.fuer("standard", "ausfuehrlich"):
        lb.para("…voller Folientext…")
        lb.pic("VL03-8.png", anteil=0.24)
    with lb.fuer("ausfuehrlich"):
        lb.fehler("…")


baue("<Fach>", inhalt, sys.argv[1:])
```

- Dateien: `Lernblatt_<Fach>.html`, `Lernblatt_<Fach>_kurz.html` und
  `Lernblatt_<Fach>_ausfuehrlich.html`. Sie überschreiben sich nicht.
- Ohne Argument baut das Skript `standard` und jede Länge, die es schon gibt. So bleibt
  nach einer Ergänzung keine alte Fassung liegen.
- `h_deck`, `h_topic`, `kern` und `glossar` sind in `fuer()` verboten. So hat jede Länge
  dieselben Themen und Definitionen.
- Der Lauf nennt die Wörter je Länge und die Bilder, die in `kurz` fehlen.
- Ein altes Skript mit `LernblattHTML(...)` und `save()` läuft unverändert weiter. Für
  weitere Längen verschiebst du seine Bausteine nach `inhalt(lb)`.

### Bausteine
`formel(mathml, aria)` setzt einen MathML-Inhalt als zentrierte Blockformel. `aria`
beschreibt sie für Screenreader. Jeder HTML-Formeltext nutzt diese Methode. Formeln,
die bereits im Folien-Crop stehen, werden nicht nochmals als HTML gesetzt. Nutze MathML statt Plaintext oder sichtbarem
LaTeX-Quelltext; eine zusätzliche JavaScript-Bibliothek ist nicht nötig.

`h_topic` muss direkt mit `kern()` beginnen. `bullet()` setzt ein führendes Label
vor einem Doppelpunkt automatisch fett. Weitere Schlüsselwörter werden im Quelltext
mit `<b>...</b>` oder sparsam mit `<u>...</u>` ausgezeichnet. So bleibt die
Hervorhebung eine Leseführung und wird nicht zur Vollfettung. Die erste
Tabellenspalte wird automatisch fett gesetzt.

`glossar(t, d)` setzt den fetten Begriff und darunter die Definition in einen blauen
Kasten. Aufeinanderfolgende Definitionen teilen sich einen Kasten, jeder andere Aufruf
schließt ihn. Aufeinanderfolgende `bullet` bilden ebenso eine Liste.

`with beispiel(titel):` rahmt alles darin grün ein, etwa Bild, Tabelle und Rechnung.
`fehler(t)` setzt einen typischen Fehler in einen roten Kasten. Ein Kasten bricht im Druck
nicht um. Halte ein Beispiel deshalb kürzer als eine Seite und verschachtele keine Kästen. `raw(markup)` ist die Notluke für inline-SVG — sparsam,
sonst driftet der Stil auseinander. `pic(hinweis="…")` setzt eine Caption und ist
nur für Grafiken gedacht, die **nicht** von den Folien stammen.

## Sichtprüfung
HTML im Browser öffnen oder headless-Screenshot (Chrome DevTools MCP).

## Bekannte Grenze
Der Auto-Crop ist ein Rechteck. Sitzt neben dem Titel ein Bild, bleibt der Titel im
Screenshot — `lernblatt crop` meldet das. Bei markierten Folien umgeht `--rect` den
Auto-Crop ganz.
