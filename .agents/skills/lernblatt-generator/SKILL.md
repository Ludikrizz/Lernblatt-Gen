---
name: lernblatt-generator
description: >-
  Stufe 3: baut aus einer freigegebenen Themenliste das Lernblatt eines Fachs als
  scrollbare .html mit verlinkten Bildern, druckbar auf A4. Übernimmt den Folientext
  wörtlich, schreibt keinen eigenen Text, schneidet echte Folien-Screenshots zu und wertet
  die Markierungen im PDF aus (Kasten, Textmarker, Notiz). Baut drei Längen aus derselben
  Themenliste: kurz, standard und ausführlich. Schreibt ein bestehendes Lernblatt fort, wenn
  neue Foliensätze dazukommen, statt es neu zu bauen. Nutze diesen Skill immer, wenn für ein
  Fach eine freigegebene Themenliste vorliegt und der Nutzer das Lernblatt, eine
  Zusammenfassung oder eine andere Länge will, oder wenn er ein vorhandenes Lernblatt
  erweitern, aktualisieren oder korrigieren will. Läuft nach `themen-analyse` und
  `lernblatt-erweiterung`. Für einen neuen Ordner mit Kursmaterial ist `lernblatt` der Start.
---

# Lernblatt-Generator (Stufe 3)

Zweck: aus der **freigegebenen** Themenliste (`Kurse/<Fach>/work/planning/themenliste.md`,
Output von `themen-analyse`) und den belegten Ergänzungen aus
`lernblatt-erweiterung` die Lernblätter als **eine `.html` pro Fach** bauen.
Läuft immer erst, nachdem die Themenliste freigegeben ist.

Layout-Spez: `docs/html-style-guide.md`. Inhaltliche Stil-Spez: `docs/style-guide.md`.
**Bildausschnitte: `docs/bild-zuschnitt.md` — lies das, bevor du den ersten Crop
renderst.**
Ground Truth = Vorlesungsfolien; die alten Lernblätter sind nur Stil-Referenz.

**Lies zuerst `Beispiel/docs/README.md` und `Beispiel/skripte/build_lernblatt.py`.** Sie zeigen für
jede Art von Folie den richtigen Baustein und das fertige Blatt. Dein Build-Skript sieht genauso
aus. Sieh dir `Beispiel/blatt-standard-1.png` an, wenn du Bilder lesen kannst.

## Quellenregel: nur Folientext
**Schreib keinen eigenen Text.** Keine Zusammenfassung, kein Merksatz, keine Erklärung, kein
eigenes Beispiel, keine eigene Rechnung, kein „typischer Fehler“. Das gilt auch, wenn der Satz
stimmt und hilfreich wäre. Der Nutzer lernt den Wortlaut der Vorlesung.

Mehr als Folientext gibt es nur für einen **gelben Textmarker** oder eine **Notiz**, die es
verlangt. Den Text liefert `lernblatt-erweiterung` aus einer Websuche, und er steht in
`ergaenzt()`. Fehlt dir etwas, such es auf den Folien oder nenn die Lücke im Chat. Füll sie
nicht. Volle Regel: `docs/style-guide.md`, Abschnitt 1.

## Stil in einem Satz
Eine durchgehend scrollbare HTML-Seite in voller A4-Breite: blaue Themen-Überschrift,
Folientext im Wortlaut, farbige Kästen (Definition, Beispiel, Ergänzt) und **echte Folien-
Screenshots** ohne Folien-Chrome, schmale Bilder neben ihrem Text. ~1/8 der bereinigten
Folien.

**Ausnahme: markierte Decks.** Hat der Nutzer im PDF Kästen gezogen, dreht sich das
Verhältnis um — dann trägt der Text, und Screenshots kommen nur dort, wo die Aussage
wirklich im Bild steckt. Warum, steht in Schritt 1b.

## Länge wählen
Es gibt `kurz`, `standard` und `ausfuehrlich`. Verlangt der Nutzer nichts anderes, bau
`standard`. Alle Längen nutzen **dieselbe Themenliste und dasselbe Build-Skript**. Eine
neue Länge braucht deshalb keine neue Themenanalyse und keine neue Freigabe.

Pflichtinhalt und Grenzen je Länge stehen in `docs/style-guide.md`, Abschnitt 2, der
Aufruf in `docs/html-style-guide.md`.

Verlangt der Nutzer eine weitere Länge zu einem fertigen Blatt, ergänze im Build-Skript
`fuer()`-Blöcke und lass den vorhandenen Text stehen.

## Ablauf pro Fach

### 1. Freigegebene Themenliste laden und Modus wählen
Lies `Kurse/<Fach>/work/planning/themenliste.md` und die belegten Ergänzungen aus
`lernblatt-erweiterung`. Arbeite **kapitelweise** (eine Vorlesung je Schritt im
Context) — das hält den Token-Verbrauch niedrig und die Struktur folgt
der Vorlesung.

Bau nur Themen mit Empfehlung **`rein`**. Übungs- und Klausurthemen sind dort über ihre Folien
vertreten. Bau den Text dieser Folien ein, keine Aufgaben und keine Lösungswege. Der Abschnitt
`## Optional`, die `Offenen Punkte` und der Abschnitt `wartet auf Nutzerfreigabe` bleiben
draußen, bis der Nutzer eine Zeile hochstuft. Themen mit `★` (eigene Markierung im PDF, Signal
0) kommen immer rein, und zwar mit dem markierten Ausschnitt: `03 p12 m1` ist die Kennung in
`work/cache/markierungen.md`, dort stehen Text und Crop-Rechteck. Steht in der Themenliste ein
eigenes Rechteck mit Grund, gilt das.

**Prüf, ob `Kurse/<Fach>/work/build/build_lernblatt.py` schon existiert.**

| Fall | Modus |
|---|---|
| kein Build-Skript | **Neu** — Ablauf unten, Skript am Ende dort ablegen |
| Build-Skript da | **Erweitern** — siehe unten |

#### Erweitern (wöchentlich mitwachsen)

Während des Semesters kommt jede Woche Stoff dazu. Dann wird das Lernblatt nicht
neu gebaut, sondern fortgeschrieben.

**Der Quelltext ist das Build-Skript, nicht die `.html`.** Die HTML ist ein
Artefakt — sie zu parsen und Blöcke hineinzuflicken wäre fehleranfällig und würde
bei jedem Lauf anders aussehen. Das Build-Skript dagegen ist linear lesbar, der
Nutzer kann es selbst korrigieren, und ein neuer Lauf erzeugt deterministisch
dieselbe Seite plus die neuen Kapitel.

1. Lies `Kurse/<Fach>/work/build/build_lernblatt.py`. Es zeigt dir, welche Themen schon
   drin sind und in welchem Ton sie geschrieben sind — halt dich daran.
2. Nimm aus der Themenliste die Zeilen mit `Δ = neu` und die, deren Rang gestiegen
   ist. Nur für diese Schritt 2 und 3 laufen lassen (rendern, annotieren). Die
   alten PNGs liegen noch in `<Ausgabeordner>/bilder/` und werden nicht neu
   gerendert.
3. Häng die neuen Kapitel-Blöcke **an der richtigen Stelle** ins Build-Skript —
   die Reihenfolge folgt der Vorlesung, ein Deck aus Woche 9 kommt hinter Woche 8,
   nicht ans Ende.
4. Ist ein Rang gestiegen, kann ein Thema mehr Platz brauchen (aus einem Bullet
   wird der volle Folientext mit Bild). Ersetz den alten Block, statt einen
   zweiten daneben zu setzen.
5. Skript laufen lassen. Die `.html` wird komplett neu geschrieben. Meldet der Lauf
   `Abschnitt entfallen`, obwohl das Thema nur umbenannt ist, setze die genannte `id`
   beim neuen Titel: `lb.h_topic("Neuer Titel", id="…")`.
6. Sag dem Nutzer, was dazugekommen ist: welche Kapitel, wie viele Screenshots,
   wie lang die Seite jetzt ist.

#### Korrekturen einarbeiten

Der Nutzer schreibt Wünsche als `<mark>…</mark>` direkt in die fertige `.html`. Solange
dort ein offenes `<mark>` steht, bricht der Bau ab. Ablauf: `docs/html-style-guide.md`,
Abschnitt „Eigene Korrekturen mit `<mark>`“.

### 1b. Ist das Deck markiert? Dann führt die Markierung, nicht der Screenshot

Prüf `Kurse/<Fach>/work/cache/markierungen.md` (erzeugt in Stufe 1 von `lernblatt annots`). Hat das
Deck Markierungen, **lies `docs/markierungen.md`** — dort steht der vollständige
Vertrag. Kurzfassung mit dem, was du beim Bauen tust:

| Markierung | Was du baust |
|---|---|
| **Kasten**, `Grafik: 0` | Text abschreiben. `para`/`bullet`/`glossar`. **Kein Screenshot.** |
| **Kasten**, kein Text | `pic()` vom `Crop`-Rechteck, nicht von der Folie. |
| **Kasten**, Text steht für sich | Text abschreiben, Grafik separat als `pic()`. |
| **Kasten**, Text beschriftet die Grafik | `pic()` vom Rechteck **`mit Beschriftung`**, Text nicht doppeln. |
| **Textmarker** | `ergaenzt(begriff)` mit der belegten Definition aus der Websuche, ein bis zwei Sätze. Steht sie auf einer anderen Folie, `glossar(begriff, "…")` mit deren Wortlaut. |
| **Notiz** | Anweisung. Jeden freigegebenen Einzelauftrag an seinem Ziel abarbeiten, Zusätze in `ergaenzt()`. Kein `pic()`, kein Zitat des Wortlauts. |
| **unmarkierte Seite** | Weglassen, außer die Themenliste gibt sie für eine Übung oder Klausur frei. |

Steht ein Auftrag dort auf `review` und die Themenliste klärt ihn nicht, frag den
Nutzer, bevor du ihn baust. Der Index unter `work/cache/regions/` hilft dir nur bei
der Prüfung. Seiten, Dateinamen und Kennungen daraus kommen nicht ins Lernblatt.

**Warum das die Screenshot-Regel schlägt:** ein Folien-Screenshot kostet vier- bis
fünfmal so viel Platz wie derselbe Inhalt als Text und schleppt Titelband, Logo und
Leerraum mit. Der Kasten sagt dir, wo die Substanz sitzt — genau dafür hat der
Nutzer ihn gezogen. Ein Bild ist nur dann die richtige Form, wenn die Aussage **im
Bild** steckt: Diagramm, Baum, Verlauf, strukturierte Tabelle. Eine Aufzählung ist
als Text besser: schärfer im Druck, durchsuchbar, halb so hoch.

Beim Abschreiben gilt der Wortlaut der Folie vollständig und 1:1. Kürze, paraphrasiere und
glätte ihn nicht. Nur `kurz` darf ganze Stichpunkte weglassen, nie eine Definition. Direkt
nach `h_topic` beginnt der Folientext, ohne eigenen Einleitungssatz.

Fettdruck ist deine einzige Zutat: Begriffe vor einem Doppelpunkt, das Schlüsselwort eines
Satzes und wichtige Tabellenbegriffe, auch im Wortlaut einer Definition. Nicht ganze Sätze und
nicht jedes Fachwort. Eine Unterstreichung bleibt seltenen Ankern vorbehalten. Korrekte
deutsche Umlaute sind Pflicht, englische Fachbegriffe bleiben erhalten.

Verlangt eine Notiz eine Grafik, die es nicht gibt: frage zuerst den Nutzer, wenn die
Notiz nach einem Beispiel oder einer Grafik fragt. Sagt sie ausdrücklich „finde“,
recherchiere eine externe Quelle mit nennbarer Herkunft. Erstelle keine eigene SVG,
Skizze oder Tabelle ohne ausdrückliche Nutzerfreigabe.

### 2. Zielfolien wählen + rendern
Pro Thema 1-2 Folien, die es am besten zeigen (Diagramm, Tabelle, Ablauf,
Rechenbeispiel). Bei einem markierten Deck ist die Auswahl schon getroffen: rendere
die Rechtecke aus `markierungen.md`, sonst nichts. **Steht dort `mit Beschriftung`,
nimm das** — es enthält die Grafik plus den Text auf ihrer Höhe. Nur wenn die
Angabe fehlt, ist `Crop` richtig. Immer die **finale**
Animations-Bau-Stufe (`final pN` in
`slide_titles.txt`, dort auch `*` = Folie mit Grafik). Rendern + croppen in einem
Aufruf:
```bash
uv run lernblatt crop \
  --pdf "Kurse/<Fach>/Vorlesung/<Deck>.pdf" \
  --pages 11,19,20 --out "<Ausgabeordner>/bilder" --prefix VLxx
```
Der Crop kommt aus der PDF-Geometrie, nicht aus festen Prozentwerten: Titelband,
Seitenzahl, Vollflächen-Hintergrund und Layout-Weiß fallen automatisch weg. Das
ist der wichtigste Qualitäts-Hebel — sonst steht der Folien-Titel doppelt zur
eigenen Überschrift. Rendere ohne PDF-Annotationsebene, damit rote Arbeitskästen
und Textmarker nicht als Lerninhalt erscheinen.

**Text, der im verwendeten Grafik-Crop steht, bleibt im Bild und wird nicht zusätzlich
als HTML abgeschrieben.** Beschriftungen, Legenden, Aufgabenzeilen und Formeln im
Crop gehören zur Darstellung. Text außerhalb des Crops wird vollständig als HTML übernommen. Nimm im Zweifel den
ganzen markierten Kasten statt einer engen Grafik-Hülle. Nur Folien-Chrome fällt weg.

**Jeder Ausschnitt muss allein verständlich sein.** Frag dich: versteht das jemand,
der die Folie nicht daneben liegen hat? Keine Formel ohne ihren Satz, kein
angefangener Satz, keine halbe Legende, kein reiner Text als Bild. Die fünf belegten
Fehlschnitte samt Gegenmaßnahmen stehen in `docs/bild-zuschnitt.md`.

**Zwei Prüfungen, beide Pflicht:**
- `lernblatt crop` meldet beim Rendern `WARN Textblock nur zu 26% drin: '…'`, wenn
  das Rechteck einen Textblock durchtrennt, und `WARN Schrift oder Grafik läuft über
  den Rand: oben`, wenn an dieser Kante etwas Sichtbares weitergeht. Zieh das Rechteck
  dort um einige Punkte weiter und rendere neu. `lernblatt check` meldet dieselben Bilder
  als `SCHNITT`, bis sie stimmen oder ein Grund im Build-Skript steht.
- Am Ende einmal über den Ordner:
  ```bash
  uv run lernblatt check "<Ausgabeordner>/bilder"
  ```
  Findet leere, winzige und schlitzförmige Bilder in einer Sekunde. Ein Befund
  heißt hinsehen, nicht löschen.

Die Ausgabe nennt je Bild `anteil=0.58` — den Breitenanteil auf der Folie. Gib ihn
an `pic(anteil=…)` weiter, dann ist das Bild im Blatt so breit wie in der Vorlesung.
Der Wert ist exakt `Crop-Breite / Original-Folienbreite`, nicht die Bildgröße im
HTML.
Auf volle Spaltenbreite aufgeblasen wirkt eine Randgrafik wichtiger als sie ist und
frisst eine halbe Seite.

**Ist `anteil` kleiner als rund 0.55, setz das Bild mit `neben()` neben seinen Folientext:**
`with lb.neben("VL03-8.png", 0.35):`. Sonst bleibt die Fläche daneben leer.

Flags:
- `--rect x0,y0,x1,y1` — **feste Box statt Auto-Crop.** Genau hierhin gehört das
  `Crop`-Rechteck aus `markierungen.md`. Der Auto-Crop würde die Ansage des Nutzers
  überschreiben, deshalb ist `--rect` bei markierten Folien der Normalweg.
- `--figuren` — **je Diagramm/Tabelle/Bild ein eigenes PNG** statt einem Bild je
  Folie. Nimm das, wenn nur das Diagramm ins Lernblatt soll und die Bullets der
  Folie nicht. Dateiname trägt die Art: `VL03-10-1_vektor.png`.
- `--tol` — nur mit `--figuren`: Zusammenfass-Abstand der Vektorpfade
  (Default 25). Zerfällt ein Diagramm in Teile → erhöhen. Verschmelzen zwei
  getrennte Diagramme → senken.
- `--keep-title` — Titelband behalten (z.B. wenn es Teil der Aussage ist).
- `--full` — gar nicht croppen, ganze Folienseite.
- `--top/--bottom/--left/--right` — manuelle Nachkorrektur in Anteilen der
  Auto-Box. **Kalibrierungsknopf** für Sonderfälle (Wasserzeichen, Fußzeile).

Arten bei `--figuren`: `tabelle`, `raster`, `vektor`. Mehr klassifiziert PyMuPDF
nicht. Abdeckung gemessen: 52 %, 68 % und 62 % der Folien in drei Testkursen.

Steht Inhalt **neben** dem Titel, lässt der sich nicht rechteckig wegschneiden —
das Skript meldet `ACHTUNG Titel bleibt im Bild` und behält ihn ganz.

### 3. Screenshots annotieren (nur auf Verlangen)
Nur wenn eine Notiz oder der Nutzer eine eingetragene Lösung oder eine Markierung im Bild
verlangt. Rechne die Werte mit einem Skript nach. Dann in den Screenshot schreiben:
```bash
uv run lernblatt annotate \
  --img "<Ausgabeordner>/bilder/VLxx-17.png" \
  --out "<Ausgabeordner>/bilder/VLxx-17_annot.png" \
  --ann '[{"type":"text","x":985,"y":625,"val":"2","color":"red"},
          {"type":"box","x0":840,"y0":600,"x1":1140,"y1":660,"color":"red"}]'
```
Koordinaten sind Pixel im (getrimmten) Bild. Erst das Bild ansehen, um Zellen/
Stellen zu finden, dann annotieren und das Ergebnis einmal gegenprüfen.

### 4. HTML bauen mit dem Helfer
Nutze `LernblattHTML` statt HTML von Hand — die Klasse kodiert das Layout (Farben,
Größen, Abstände, A4-Marker, Druck-CSS). Vollständige Spez: `docs/html-style-guide.md`.

Das Build-Skript gehört nach **`Kurse/<Fach>/work/build/build_lernblatt.py`** und bleibt
dort liegen. Es ist der Quelltext des Lernblatts: nächste Woche wird es ergänzt und
neu ausgeführt, statt die HTML anzufassen. Gliedere es mit Kommentar-Zeilen je
Vorlesung (`# --- Deck 07: Clustering`), damit die Einfügestelle beim Erweitern
ohne Suchen zu finden ist.

Das Muster ist `Beispiel/skripte/build_lernblatt.py`. Das Gerüst:

```python
import sys

from lernblatt.sheet.html import baue


def inhalt(lb):
    # --- Deck 04: Caches
    lb.h_deck("04 Caches")
    lb.h_topic("Grundbegriffe")  # p2 m1
    ...


baue("<Fach>", inhalt, sys.argv[1:])  # z.B. `... build_lernblatt.py kurz standard`
```
`baue()` kennt die Ausgabe- und Bilderordner des Fachs, feste Pfade sind nicht nötig.

**Schreib jeden Punkt nur einmal.** Was in `kurz` fehlt, steht im selben Text in
`with lb.fuer("standard", "ausfuehrlich")`. Eine zweite, eigene Liste für `kurz` ist verboten. Im
Testlauf hatte ein Kurs mit zweiter Liste 74 geklebte, gekürzte oder falsch zugeordnete Punkte, der
Kurs ohne sie keinen.

Methoden: `h_deck`, `h_topic`, `sublabel`, `para`, `formel(mathml,aria)`,
`glossar(term,def)`, `bullet(text,color="red",unter=[…])` (Unterpunkte, auch verschachtelt), `akzent`, `tabelle(kopf,zeilen,zeilentitel=True)`, `img_tag` (Bild in
einer Tabellenzelle), `raw` (inline-SVG), `pic(fname,anteil=,width=,hinweis=)`,
`with neben(fname,anteil):`, `with beispiel(titel):`, `with ergaenzt(titel):`, `fuer(*längen)`,
`auftrag("<Deck> p<Seite> <Kennung>")`, `weggelassen(ort, grund)`.
Aufeinanderfolgende `glossar` teilen sich einen blauen Kasten. Jedes Beispiel der Folie kommt
in `beispiel()`, jeder verlangte Zusatz in `ergaenzt()`. Ruf für jeden Textmarker und jede Notiz
`auftrag()` in dem Abschnitt auf, der sie erledigt, auch wenn kein Zusatz nötig war.

**Drei Regeln, die das Blatt kurz halten:**
- **Überschrift = Folientitel 1:1.** Der Nutzer sucht damit die Folie wieder.
- **Keine Quellenangaben.** Zitat, Auflage, Seitenzahl aus den Folien fallen weg.
  Nur eine Grafik, die nicht von den Folien stammt, bekommt via `hinweis=` einen
  Halbsatz zur Herkunft — einen Halbsatz, keine Erklärung.
- **Formeln als MathML.** Nutze für HTML-Formeln `formel()` statt Plaintext oder sichtbarem
  LaTeX-Quelltext. Ein Zahlenbeispiel steht nur darunter, wenn die Vorlesung eins hat.

**Folientext in eine Tabelle ordnen** ist erlaubt, wenn sie kürzer ist als der Text. Jede Zelle
hat den Wortlaut der Folie, eine fehlende Zelle bleibt leer. Details in `docs/style-guide.md`.

### 5. Abdeckungs- und Sichtprüfung
1. Prüf die Abdeckungsliste: Jedes Übungs- und Klausurthema hat eine Folie im Build-Skript oder
   steht unter `Offene Punkte`. Jeder Textmarker und jede Notiz hat einen Einbauort.
2. Lass beide Prüfungen laufen:
   ```bash
   uv run lernblatt check "<Ausgabeordner>/bilder"
   uv run lernblatt check "<Ausgabeordner>/Lernblatt_<Fach>.html"
   ```
3. Arbeite jede Meldung zum HTML ab:

| Meldung | Was du tust |
|---|---|
| `EIGENTEXT` | Wortlaut der Folie einsetzen oder streichen. Nie in `ergaenzt()` verschieben, wenn keine Markierung es verlangt. Stehen lassen nur, wenn der Satz auf der Folie in einem Bild oder als Formel steht. |
| `GEÄNDERT` | Zahl, „nicht“ oder den Begriff mit der Folie vergleichen und den Wortlaut übernehmen. |
| `VERSCHOBEN` | Reihenfolge der Folie herstellen. Verlangt eine Notiz eine andere, `lb.weggelassen()` mit Grund. |
| `SCHNITT` | Rechteck bis um den Text oder das Bild ziehen. Hat der Nutzer nur einen Teil umrahmt, `lb.weggelassen("<Bild>.png", grund)`. |
| `FEHLT` | Zeile, Grafik oder Auftrag einbauen. Fehlt der Teil mit Absicht, `lb.weggelassen()` mit Grund aufrufen. |
| `GEKÜRZT` | In `kurz` den ganzen Punkt mit seinem Label und seinen Unterpunkten nehmen oder ganz weglassen. |
| `OFFEN` | Den Satz oder das Label streichen oder die Fortsetzung übernehmen, auch in `kurz`. |
| `BREIT` | Die Formel vor einem Operator in 2 `formel()` teilen, das Bild oder die Tabelle schmaler setzen. |
| `KLEIN` | Breites Bild oder breite Tabelle finden und schmaler setzen. |
| `DOPPELT` | Text streichen, der schon im Bild steht. Bilder mit `UNGEPRÜFT` selbst ansehen. |
| `NEBEN` | Bild mit `neben()` neben seinen Folientext setzen. Gibt es keinen, bleibt es so. |
| `LEER` | Folientext vor das Bild ziehen oder das Bild kleiner setzen. Nie mit eigenem Text füllen. |

4. Nenn dem Nutzer die Zahl der übrigen Meldungen und den Grund. Verschweig keine.

Sieh das HTML danach im Browser oder als Headless-Screenshot an:
- ist der Folientext vollständig, sind Labels und Tabellenbegriffe fett und sind
  die zentralen Schlüsselwörter beim Überfliegen sichtbar hervorgehoben?
- sind Formeln MathML und sind Zeilenabstände kompakt?
- sitzen die Crops, ist ein Bild zu groß geraten, schneidet ein Crop Beschriftung ab?

Vergleich die Seiten mit `Beispiel/blatt-*.png`. Mach die Sichtprüfung und
`lernblatt check` für jede gebaute Länge.

Lass das Blatt danach von `lernblatt-reviewer` (`.agents/agents/`) prüfen, nicht von dem Agenten, der es gebaut hat.
Im Testlauf mit 2 Kursen fand diese Prüfung eine falsche Antwort, die keine Meldung zeigte.
Prüf jeden Fund an der Folie, bevor du ihn umsetzt.

Neben der `.html` liegt nur `bilder/`. Die Schriften verlinkt `save()` aus
`src/lernblatt/sheet/schriften/`. Leg keine Kopie der Schriften und keine Schrift-CSS an und schreib
nie Base64-Daten in eine Datei. Nur wenn der Nutzer das Blatt verschicken will, bau eine einzelne Datei
mit `save(bundle=True)`.

Eine `.html` pro Fach und Länge, Reihenfolge folgt der Vorlesung, alles in dieselbe
Funktion `inhalt(lb)` → ein durchgehender Scroll. Oben rechts öffnet **A4** den
Druckdialog. Dort ist „Als PDF speichern" das Ziel. Eine zusammenhängende Endlosseite
wird nicht angeboten.

## Token-Hygiene
- **Lies die erzeugte `.html` nie.** Sie ist ein Artefakt. Zum Prüfen screenshotten
  oder das Build-Skript lesen — das ist der Quelltext und ein Zehntel so groß.
- **Bilder werden verlinkt, nicht eingebettet.** `save()` schreibt relative Pfade
  nach `bilder/`; die Datei bleibt bei ~13 KB statt 631 KB. `save(bundle=True)` nur auf
  Wunsch des Nutzers, zum Verschicken.
- **Rendere nach `<Ausgabeordner>/bilder/`** (`output/<Fach>/bilder/`), nicht
  nach `work/`. Die Bilder
  gehören zum Artefakt und ziehen mit ihm um.
- Für die Sichtprüfung reicht ein Screenshot bei reduzierter Größe. Ein
  Vollseiten-PNG eines fünfseitigen Blatts ist ein spürbarer Posten pro Lauf.

## Toolchain & Gotchas
- **PyMuPDF** für Text, Geometrie und Rendern — `lernblatt.sheet.slides` kapselt das. `pillow`
  für `lernblatt annotate` und `lernblatt check`. Selbsttests: `uv run lernblatt
  selftest` (alle) oder einzeln `uv run lernblatt check --selftest`.
- **PowerShell-Variablen überleben nicht** zwischen Aufrufen → je Skript alles in
  einem Lauf.
- **Formeln:** Als HTML-Text mit `formel()` in nativem MathML setzen. Gehört die
  Formel untrennbar zu einer markierten Grafik, bleibt sie im Folien-Crop. Kein
  sichtbarer LaTeX-Quelltext und keine MathJax- oder KaTeX-Abhängigkeit.
- **Token-Bewusstsein:** je Vorlesung einzeln arbeiten, Bilder lokal halten. Beim
  Erweitern nur die neuen Decks rendern.
- **`build_lernblatt.py` nie wegwerfen.** Es ist der Quelltext des Lernblatts; die
  `.html` lässt sich daraus jederzeit neu erzeugen, umgekehrt nicht. Schreib die
  benutzten `--rect`-Werte als Kommentar hinein, sonst weiß nächste Woche niemand
  mehr, welcher Ausschnitt gerendert wurde.
- Referenz-Output eines Fachs: `output/<Fach>/` +
  `Kurse/<Fach>/work/build/build_lernblatt.py`.
