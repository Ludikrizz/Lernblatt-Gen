# Markierungen im PDF — was sie bedeuten

Der Nutzer arbeitet laufende Vorlesungen im PDF durch und hinterlässt dabei
Markierungen. Sie sind **das stärkste Signal im ganzen Projekt**: sie kommen von
einem Menschen, der in der Vorlesung saß, und nicht aus einer Wortzählung.
Klausur, Übung und Kopplungs-Graph stehen dahinter.

Gelesen werden sie mit
`uv run lernblatt annots "<Fach>"` → `Kurse/<Fach>/work/cache/markierungen.md`.
Echte Markierungen liegen in der Annotations-Ebene des PDFs. Der Textpass von
`pdf-inspector` gibt sie nicht aus. **Verlass dich trotzdem nicht darauf, dass ein
Extrakt frei von Notizen ist:** Der OCR-Fallback liest die gerenderte Seite, und bei
eingebrannten oder gescannten Markierungen ist die Notiz ein Teil des Folienbilds.
Ein Notiztext ist nie eine Fachaussage, auch wenn er im Extrakt steht.

Beide Skills lesen diese Datei: `themen-analyse` macht daraus Themen und Ränge,
`lernblatt-generator` macht daraus Absätze und Screenshots.

## Die vier Regeln

### 1. Kasten (Square, Circle, Polygon, Ink) — der Inhalt kommt rein

Was der Kasten umschließt, gehört ins Lernblatt. **Wie** es reinkommt, hängt davon
ab, was drin ist. `lernblatt annots` sagt es dir mit `Grafik: N`:

| Im Kasten | Was du tust |
|---|---|
| nur Text (`Grafik: 0`) | Text **abschreiben**. Kein Screenshot. |
| nur Grafik (kein Text) | Screenshot vom `Crop`-Rechteck. |
| beides, Text steht für sich | Text abschreiben, Grafik separat als Screenshot. |
| beides, Text **beschriftet** die Grafik | Screenshot vom Rechteck `mit Beschriftung`, Text nicht doppeln. |
| leer (kein Text, `Grafik: 0`) | Eigene Handzeichnung. Gehört zur Notiz daneben, kein Folieninhalt. Ohne Notiz ist es ein Versehen: weglassen und im Chat nennen. |

**Die vierte Zeile ist die, die man übersieht — deshalb rechnet das Skript sie
aus.** `Crop` ist die enge Hülle um die gezeichneten Elemente: richtig, wenn die
Grafik für sich steht, falsch, wenn Text Teil der Darstellung ist. Für den zweiten
Fall gibt `lernblatt annots` ein drittes Rechteck aus:

```
Kasten (rot) · Rechteck (19, 47, 586, 492) · Grafik: 2,
  Crop (19, 111, 139, 485), **mit Beschriftung (22, 111, 581, 485)**
```

**Steht `mit Beschriftung` da, ist das der Ausschnitt.** Es enthält die Grafik plus
jeden Textblock, der im Kasten liegt und sich mit der Grafik **auf derselben Höhe**
befindet — also genau die Beschriftungen. Ein Absatz über oder unter der Grafik
überlappt nicht, bleibt draußen und wird abgeschrieben; der Folientitel ebenso.

Beleg aus einem Testkurs (k-means-Folie): Bildspalte y 111–485, die vier Schritt-Texte
y 136–464 → überlappen, kommen mit. Titel y 42–75 → bleibt draußen. Ohne diese
Regel entstand ein 251 × 780 px schmales Bild mit vier bunten Kästchen ohne
Aussage.

Die vollständigen Zuschnitt-Regeln samt der sechs belegten Fehlschnitte stehen in
`docs/bild-zuschnitt.md` — **lies sie, bevor du den ersten Ausschnitt renderst.**

**Warum nicht einfach die Folie screenshotten?** Weil ein Screenshot der ganzen
Folie das Vier- bis Fünffache an Platz kostet und dabei Titelband, Logo, Fußzeile
und Leerraum mitschleppt. Der Kasten ist die Ansage des Nutzers, wo die Substanz
sitzt. Text als Text ist kompakter, druckt schärfer und lässt sich durchsuchen —
ein Screenshot ist nur dann die richtige Form, wenn die Aussage **im Bild** steckt
(Diagramm, Baum, Verlauf, Tabelle mit Struktur).

**Der vollständige Folienwortlaut bleibt erhalten.** Kürze oder paraphrasiere nicht.
Steht Text bereits im verwendeten Crop, schreibe ihn nicht zusätzlich als HTML ab.

**Der Kasten schneidet eine Liste oder Tabelle durch?** Halt dich an den Kasten und nenn die
abgeschnittenen Zeilen in der Themenliste unter `Offene Punkte`. Dasselbe gilt für einen Satz
außerhalb des Kastens, der zu dessen Thema gehört.

**Ein Kasten allein verlangt keinen Zusatz.** Nennt der Folientext einen Begriff, den er nicht
erklärt, bleibt das so. Der Nutzer markiert den Begriff gelb, wenn er mehr will. Es gilt die
Quellenregel in `style-guide.md`, Abschnitt 1.

### 2. Textmarker (Highlight, Underline) — diesen Begriff erklären

Ein Textmarker über einem Begriff heißt nicht „übernimm den Satz", sondern
**„erklär mir, was das ist"**. Der Nutzer ist über das Wort gestolpert.

So gehst du vor:

1. Such die Definition auf den anderen Folien des Kurses. Steht sie dort, übernimm sie
   wörtlich mit `glossar()`.
2. Sonst such sie im Web. Nimm eine nennbare Quelle, etwa ein Lehrbuch, ein Uni-Skript, eine
   offizielle Dokumentation oder das Originalpaper. Schreib nie aus dem Gedächtnis.
3. Setz sie in `ergaenzt()`: ein bis zwei Sätze, was es ist und wozu es dient. Ein Beispiel
   nur, wenn die Quelle eins hat. Trag die Quelle in `erweiterungen_quellen.md` ein.

Steht der Begriff auch in einem Kasten, kommt beides: der Kastentext als Inhalt und die
Erklärung darunter. Das gilt auch, wenn der Kasten den Begriff schon definiert: Der Nutzer hat die
Definition gesehen und will trotzdem mehr. Ein Textmarker auf einer Quellenangabe oder einem ganzen Satz ist keine
Frage nach einem Begriff. Frag im Zweifel den Nutzer.

### 3. Notiz (FreeText, Haftnotiz, oft rot umrandet) — Anweisung, befolgen

Eigener Text im PDF ist keine Beschreibung, sondern ein **Auftrag an dich**. Lies
ihn wörtlich und arbeite ihn ab, Punkt für Punkt.

Beispiel aus einem Testkurs, Notiz neben den Lernparadigmen:

> „Klassifikation, Regression, Clustering, Zuordnung zu lernparadigmen und
> beispiele und Graphiken"

Das sind vier Aufträge in einem Satz: die drei Verfahren nennen, jedes einem
Lernparadigma zuordnen, je ein Beispiel geben, je eine Grafik dazu. Zerleg eine
Notiz genauso und hak sie einzeln ab, sonst fällt die Hälfte unter den Tisch.

**So beantwortest du häufige Notizen:**

- **Frage beantworten:** Halt zuerst fest, wer auf der Folie fragt oder handelt und welche Größe
  gesucht ist. Setz dein Ergebnis danach in 2 Grenzfälle der Folie ein. Passt es dort nicht zur
  Frage, ist die Antwort falsch.
- **Kürzen:** Jede Überschrift behält bis zu 3 ganze Unterpunkte im Wortlaut. Eine Überschrift
  ohne Unterpunkt ist keine Kürzung, sondern eine Lücke.
- **Andere Folien erklären den Begriff:** Nimm von jeder benutzten Folie den ganzen Gedanken
  mit Formel und Bild. Sieh dir die gerenderte Seite an, denn Formeln fehlen oft im Extrakt.
  Unmarkierte Folien prüft `lernblatt check` nicht auf Lücken.
- **Ein Beispiel verlangt:** Es steht in jeder Länge, auch in `kurz`.
- **Begriffe zusammenfassen:** Nimm zu jedem Begriff die Zeile, die auf der Folie zu ihm gehört.
  Steht dort „Ziel: …“, ist das das Ziel und nicht die Definition.

**Der Rahmen um eine Notiz ist kein Inhaltskasten.** Umschließt ein Kasten eng eine
Notiz, gehört er zu ihr. `lernblatt annots` fasst beide zu einer Notiz zusammen und
gibt dafür keinen Crop aus. Ein großer Kasten, in dem neben Folieninhalt auch eine
Notiz liegt, bleibt ein Inhaltskasten. Die Farbe entscheidet das nicht.

**Verlangt der Auftrag eine Erklärung, ein Beispiel, eine Rechnung oder einen Vergleich,**
gilt derselbe Weg wie beim Textmarker: erst die Folien des Kurses, dann die Websuche, dann
`ergaenzt()` mit Eintrag im Quellenledger. Eine Notiz erlaubt nur genau das, was sie verlangt.

- **Die Antwort steht auf den Folien:** Nimm ihren Wortlaut als normalen Text, auch von einer
  unmarkierten Folie. `ergaenzt()` und Ledger entfallen.
- **„Kürzer“ oder „verkürzen“** heißt Folienpunkte weglassen, nicht umschreiben. Das gilt in jeder
  Länge. Definitionen bleiben ganz.
- **„Eigenes Beispiel“** meint ein Beispiel für den Nutzer, kein selbst ausgedachtes. Such eins mit
  Quelle. Findest du keins, frag.
- **Layout** („nebeneinander“, „Bild daneben“) setzt du mit `neben()` oder `tabelle()` um.

**Zu jedem Auftrag gehört ein Ziel.** `lernblatt annots` schlägt je Auftrag vor, auf
welche Markierung er sich bezieht. `linked` gibt es nur in 4 Fällen:

- Die Notiz nennt einen oder mehrere verschiedene markierte Begriffe wörtlich. Nennt ein
  Vergleich nur einen, steht als Grund dabei, dass die andere Seite nicht markiert ist.
- Die Notiz sagt „die markierten Begriffe“. Dann gilt sie für alle Textmarker der Seite.
- Die Notiz sagt „diese Grafik“ oder „dieses Diagramm“, liegt direkt an einem Kasten
  mit Grafik, und es ist der einzige solche Kasten der Seite.
- Die Seite hat **genau einen Kasten** und die Notiz nennt kein anderes Ziel. Ein markierter
  Titel über dem Kasten gehört mit zum Ziel. Der Grund lautet `Einziger Kasten der Seite.`

Der letzte Fall sagt nur, **wohin** der Auftrag gehört. Er gilt nicht, wenn die Notiz auf
andere Folien verweist. Sind Begriffe im Kasten markiert, gilt er nur für Zusammenfassungen,
weil sonst auch der einzelne Begriff gemeint sein kann.

Räumliche Nähe allein liefert nur Kandidaten (`candidate_ids`), zum Beispiel bei 2 Kästen.
Diese Fälle gehen immer auf `review`:

- Verneinung, Auslassung oder Ersatz („nicht“, „ohne“, „weglassen“, „löschen“, „statt“,
  „skip“). Das gilt für alle Aufträge im selben Satz.
- Reihenfolge oder Reichweite („erst am Ende“, „vor“, „nach dem“, „über dem Beispiel
  setzen“, „alle Folien“, „ganzes Kapitel“).
- Glossare und fehlende Folien („frag nach“), weil nur der Nutzer Umfang und Quelle kennt.
- Ein markiertes Allerweltswort wie „Beispiel“ oder „Formel“ als einziger Treffer.

Erkannt werden diese Aufträge: `explain`, `calculate`, `example`, `graphic`,
`summarize`, `assign`, `answer`, `compare`, `glossary`, `missing_slides`, `reorder`
und `layout` (Größe, Fettdruck, Darstellung). Eine Notiz wie „Pooling?“ zählt als `explain`,
„verkürzen“ als `summarize`, „Vor- und Nachteile“ als `compare`.
`review` als Auftragsart heißt, dass kein Stichwort passt.

| Status | Bedeutung | Was du tust |
|---|---|---|
| `linked` | Das Ziel ist eindeutig zugeordnet. Das ist **keine Freigabe**. | Zuordnung in die Themenliste übernehmen und mit ihr freigeben lassen. |
| `review` | Ziel fehlt, ist mehrdeutig, nur benachbart oder gilt für das ganze Deck. | Wortlaut, Grund und Kandidaten dem Nutzer zeigen und fragen. Nicht raten. |

**Verlangt eine Notiz eine Grafik, die es auf den Folien nicht gibt, recherchier
eine.** Das ist ausdrücklich erlaubt und erwartet. Vorgehen:
1. Erst die restlichen Folien des Fachs durchsuchen — oft steht die Grafik zwei
   Vorlesungen später.
2. Sonst extern suchen. Nimm eine Quelle, die man nennen kann (Lehrbuch,
   Uni-Skript, Standard-Referenz), keine beliebige Bildersuche.
3. Kann keine Grafik gefunden werden, **frage den Nutzer**, bevor du eine eigene
   Grafik erstellst. Eine selbst gezeichnete Tabelle, ein Schema oder SVG ist nur
   nach ausdrücklicher Freigabe erlaubt.
4. Kennzeichne jede externe Grafik mit der nennbaren Quelle — **in einem Halbsatz**.
   „Regression: in Deck 02 nicht behandelt, externe Ergänzung." Wer hier drei Zeilen
   begründet, schreibt eine Fußnote, die niemand lernt. Die ausführliche Begründung
   gehört in den Chat.

Verlangt eine Notiz etwas, das in den vorhandenen Folien keine Grundlage hat
(in einem Testkurs: `Regression` kommt im Deck nicht vor), **sag es dem Nutzer** statt
es zu erfinden oder zu übergehen. Er entscheidet, ob es aus einem späteren Deck
nachkommt oder von außen.

### 4. Nicht markierte Folienseite — bleibt als Folienseite draußen

Hat ein Foliensatz Markierungen, ist das Fehlen einer Markierung weiterhin eine
Aussage: **Diese Folienseite wird nicht als Screenshot und nicht als vollständiger
Folienblock übernommen.**

Ausnahme: Eine Übungs- oder Klausuraufgabe (Regel 5) oder eine Notiz (Regel 3) braucht den Stoff
dieser Seite, und die Themenliste gibt sie frei.

### 5. Übungs- und Klausurthemen — wählen Folien aus

Jedes Übungs- und Klausurthema muss durch Folientext abgedeckt sein. Such die Folien, die man
zum Lösen braucht, und nimm ihren Text in die Themenliste auf, auch wenn sie unmarkiert sind.
Schreib keine eigenen Erklärungen, Beispiele oder Lösungswege dazu.

Gibt es keine passende Folie, kommt das Thema in der Themenliste unter `Offene Punkte`. Sag
dem Nutzer, was fehlt. Verlangt er eine Ergänzung, gilt das wie eine Notiz: Websuche,
`ergaenzt()`, Quellenledger.

`lernblatt annots` listet die unmarkierten Seiten mit Wortzahl und Grafikzahl am Ende
jedes Deck-Abschnitts, damit du siehst, was du als Folieninhalt weglässt.

**Ein Deck ganz ohne Markierungen ist etwas anderes.** Dort ist der Nutzer noch
nicht durch. Es fällt zurück auf die normale Bewertung über Klausur, Übung und
Graph — nicht auf „alles weglassen".

**Hat kein einziges Deck Markierungen, frag vor der Themenliste nach der Auswahlregel.**
Nimm nicht still alles auf, und liefere keine leere Liste. Biete diese 3 Wege an:

1. **Prüfung zuerst** (Empfehlung, wenn Übungen oder Klausuren vorliegen): Folien, die eine
   Aufgabe braucht, sind `rein`. Alle anderen Themen stehen unter `optional`.
2. **Ganzer Kurs:** Jedes Deck kommt vor. Rang und Budget entscheiden wie üblich.
3. **Erst markieren:** Der Nutzer markiert die Folien, danach läuft die Analyse neu.

Ohne Übungen und Klausuren entfällt der erste Weg. Die Antwort steht als `Auswahlregel:` in
der Quellenlage der Themenliste und gilt auch für später ergänzte Decks ohne Markierungen.
Prüf vorher die Hinweise von `lernblatt annots`: Eingebrannte Markierungen sind auch welche.

### 6. Vollständigkeitsprüfung
Vor dem Build steht jede Übungs- und Klausuraufgabe, jeder Textmarker und jede Notiz in einer
Abdeckungsliste. Bei Aufgaben steht dort die Folie oder `Offene Punkte`, bei Textmarkern und
Notizen der Einbauort und die Quelle. Eine Lücke ist ein Build-Fehler.

Im Build-Skript steht an jedem Einbauort `lb.auftrag("<Deck> p<Seite> <Kennung>")`, zum Beispiel
`lb.auftrag("04b_bdi p6 m2")`. `lernblatt check` meldet mit `FEHLT` jeden Textmarker und jede Notiz
ohne Einbauort und jeden Kasten, dessen Zeilen oder Grafik nicht im Blatt stehen. Der Weg jedes
markierten Worts zu Abschnitt und Bild steht danach in `work/cache/spur.json`.

## Was `lernblatt annots` liefert

Je Markierung: Seite, Rolle (Kasten/Textmarker/Notiz), Farbe, Rechteck, der Text im
Wortlaut, die Zahl der Grafik-Elemente und das `Crop`-Rechteck um genau diese
Grafik.

Zwei Dinge, die das Skript für dich löst und die du nicht nachprüfen musst:
- **Master-Elemente sind rausgerechnet.** Hintergrundbild, Fußzeile, Logo und Titelstrich sind auf
  jeder Folie dieselben Vektorpfade (in einem Testkurs rund 72 pro Seite). Ohne diesen
  Filter hätte jeder Kasten „Grafik" gemeldet.
- **Der Kastenrahmen zählt sich nicht selbst.** Er ist auch nur ein Vektorpfad.
- **Farbige Flächen hinter einem Satz sind keine Grafik**, solange nichts anderes gezeichnet ist.
  Tabellen aus dünnen Linien sind eine.

Je Notiz kommen der eigene Rahmen, die erkannten Aufträge, ihre Ziele und der
Status dazu (Regel 3). Lies trotzdem immer den Wortlaut: Die Auftragserkennung
arbeitet mit Stichwörtern und kann einen Auftrag übersehen.

Drei Rechtecke je Kasten, und die Reihenfolge ist die Rangfolge:
1. **`mit Beschriftung`** — Grafik plus der Text, der zu ihr gehört
   (`docs/bild-zuschnitt.md`). Nimm dieses, wenn es da steht.
2. **`Crop`** — nur die Grafik. Nimm dieses, wenn kein `mit Beschriftung` da ist.
3. **`Rechteck`** — der ganze Kasten. Nur, wenn du beides begründet verwirfst.

## Der private Seitenindex

`lernblatt extract` schreibt neben jedes Markdown einen Index nach
`Kurse/<Fach>/work/cache/regions/<Präfix>_<Datei>.json`. Er belegt, woher ein Wort
stammt. Das Markdown selbst bleibt unverändert. **Der Index ist nur für die Prüfung
durch den Agenten da. Nichts daraus kommt ins Lernblatt**, auch keine Seitenzahl,
kein Dateiname und keine Kennung.

| Feld | Inhalt |
|---|---|
| `schema_version`, `document_id` | Version des Formats, `<Präfix>_<Datei>` |
| `revision`, `markdown_sha256` | SHA-256 von PDF und Markdown, aus denen der Index stammt |
| `pages[].page` | physische Seite, ab 1 |
| `pages[].review` | Gründe für eine Sichtprüfung, leer = keine |
| `pages[].spans[]` | je Wort: `id`, `text`, `rect`, `role`, `markdown` |
| `pages[].figures[]` | Grafik-Kandidaten mit `id` und `rect` |
| `pages[].marks[]` | Markierungen mit `span_ids` und `figure_ids` |

- Hat das PDF gar keine native Markierung, steht `review` auf jeder Seite. Das ist kein
  Fehler: Das Skript kann eingebrannte Markierungen nicht ausschließen. Hat es welche,
  meldet `review` nur Seiten mit Verdacht: rote Rahmen, gelbe Textmarker oder rote
  Linien im Seitenbild, jeweils mit Rechteck. Das können auch farbige Folienelemente
  sein. Der Verdacht ist deshalb nie eine Markierung und kein Auftrag. Ein Blick auf die Seite
  genügt. Ist dort nichts markiert, bleibt sie draußen.
- `role` ist `fact`, `prompt` (Wort einer Notiz) oder `review` (Rolle unklar).
- `markdown.status` ist nur dann `exact`, wenn die Fundstelle eindeutig ist. `start`
  und `end` sind dann Zeichenpositionen im ganzen Markdown. Sie umfassen das Wort ohne
  Satzzeichen und Auszeichnung am Rand. Ein mehrfaches Wort ist nur `exact`, wenn seine
  Nachbarn in derselben Zeile die Stelle eindeutig belegen. Bei `ambiguous`,
  `unmatched` und `ocr_fallback` gibt es keine Position.
- Koordinaten gelten für die ungedrehte Seite, relativ zu ihrer CropBox.
- Seiten- und Markierungs-Kennungen gelten nur für diese `revision`. Übernimm sie
  nicht als dauerhaften Verweis in die Themenliste.

`lernblatt graph` zählt Wörter mit `role: prompt` und `status: exact` nicht als
Thema. Passt der Index nicht mehr zum Markdown, bricht der Befehl ab. Führe dann
`lernblatt extract` erneut aus.

**Grenzen:** Eingebrannte und gescannte Markierungen werden nicht sicher erkannt. Die
Bildsuche kennt nur rote Rahmen und gelbe Textmarker. Andere Farben, Handschrift und
eingebrannte Notizen findet sie nicht. Markierst du in einem PDF mal nativ und mal
eingebrannt in einer anderen Farbe, sieh die Seiten ohne Markierung selbst durch. Auf
OCR-Seiten und aus Bildern kann Notiztext in die Themenzählung geraten. Beides meldet `review`. Sieh
dir diese Seiten im PDF an, bevor du sie auswertest.
