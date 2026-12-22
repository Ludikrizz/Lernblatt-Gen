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
1. **Zentriertes weißes Blatt** (`--col:1040px`) auf hellgrauem Grund.
2. **Ein durchgehender Scroll**, kein Seiten-Paging am Bildschirm.
3. **Text groß und kräftig** (19px, `#111`) — der eingebrannte Folientext ist groß,
   kleinerer HTML-Text wirkt daneben unpassend.
4. **Enge vertikale Abstände:** Text und Absätze stehen dicht zusammen. Ein Lernblatt
   wird gescannt, nicht gelesen. Luft zwischen den Zeilen kostet Seiten, ohne etwas
   zu klären — getrennt wird durch visuelle Schlüsselwort-Hervorhebung und Farbe,
   nicht durch Abstand. Überschriften dürfen mehr, Text nicht.
5. **Schlüsselwörter als Leseführung:** Wichtige Begriffe und Kernaussagen im Satz
   stehen fett. Eine <u>Unterstreichung</u> bleibt seltenen, besonders merkbaren
   Ankern vorbehalten. Hebe nur das Keyword hervor, nicht den ganzen Satz.
   Besonders in Stichpunkten muss das entscheidende Keyword beim Überfliegen sofort
   erkennbar sein.
5. **Bilder so breit wie auf der Folie**, nie über die native Pixelbreite skaliert.
   `pic(anteil=0.58)` setzt 58 % der Spalte; den Wert gibt `lernblatt crop` aus.
6. **Titel ist der Fachname, sonst nichts.** Kein Dozent, keine Quelle, kein
   Ground-Truth-Zusatz. Woher ein Abschnitt kommt, sagt der Foliensatz-Trenner.
7. **A4-Marker links** alle ~1122px: blaue Zahl im weißen Kästchen. Nur Orientierung
   beim Scrollen („wo mach ich weiter"), bewusst ungefähr.
8. **Hell**, kein Dark Mode — die Screenshots haben weißen Grund.
9. Farben: Blau `#1F549B` (Überschriften), Rot `#C0000C` (Akzent, Klausur).

## Drei Überschriften-Ebenen
| Methode | Rendert | Wofür |
|---|---|---|
| `h1` (aus dem Konstruktor) | zentriert, 2.1rem | Fachname, einmal ganz oben |
| `h_deck` | zentriert, 1.75rem, blaue Linie darüber | ein Foliensatz |
| `h_topic` | linksbündig, 1.45rem | ein Thema, **Folientitel 1:1** |

`h_deck` ist wichtig, sobald mehr als eine Vorlesung im Blatt steht: ohne ihn
verschwimmen die Foliensätze zu einem Strom. Im Druck beginnt jeder Foliensatz
(außer dem ersten) auf einer neuen Seite.

## PDF-Druck auf A4

Der einzelne **A4**-Knopf ruft `window.print()` auf. Im Druckdialog kann das
Lernblatt als PDF gespeichert werden. Eine eigene PDF-Erzeugung und eine
zusammenhängende Endlosseite gehören nicht zur Toolchain. Der Knopf druckt sich
nicht mit.

`@media print` sonst: weißer Grund, Rahmen und Marker weg,
`break-inside:avoid` auf Bildern, Tabellenzeilen und Listenpunkten. Überschrift,
`kern` und `sublabel` bleiben bei dem Baustein, der ihnen folgt.

## Bau-Muster
```python
import sys

from lernblatt.sheet.html import LernblattHTML

lb = LernblattHTML("Lernblatt <Fach>", img_dir="<Ausgabeordner>/bilder")

lb.h_deck("03 Lineare Regression")  # Foliensatz-Trenner
lb.h_topic("Kleinste Quadrate")  # Folientitel 1:1
lb.kern("Die Regressionsgerade minimiert die Summe der quadrierten Residuen.")
lb.formel("<mrow><mi>x</mi><mo>=</mo><mn>1</mn></mrow>", "x gleich 1")
lb.sublabel("Modellannahmen:")
lb.glossar("Residuum", "Abstand zwischen Messwert und Vorhersage.")
lb.bullet("offenes Format (CSV statt Excel).", color="red")
lb.pic("VL03-11.png", anteil=0.62)  # so breit wie auf der Folie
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
        lb.bullet("Typischer Fehler: …")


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

`glossar(t, d)` setzt den Bullet-Punkt an den fetten Begriff und bricht die
Definition eingerückt in die Zeile darunter um. Aufeinanderfolgende `glossar`/`bullet` werden zu **einem** `<ul>`; jeder andere
Aufruf schließt die Liste. Listen sind um 2,4 rem eingerückt, damit Punkt und Text
rechts vom Label darüber stehen. `raw(markup)` ist die Notluke für inline-SVG — sparsam,
sonst driftet der Stil auseinander. `pic(hinweis="…")` setzt eine Caption und ist
nur für Grafiken gedacht, die **nicht** von den Folien stammen.

## Sichtprüfung
HTML im Browser öffnen oder headless-Screenshot (Chrome DevTools MCP).

## Bekannte Grenze
Der Auto-Crop ist ein Rechteck. Sitzt neben dem Titel ein Bild, bleibt der Titel im
Screenshot — `lernblatt crop` meldet das. Bei markierten Folien umgeht `--rect` den
Auto-Crop ganz.
