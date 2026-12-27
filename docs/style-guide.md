# Style Guide — Lernblätter

Fachunabhängige Spezifikation des **inhaltlichen** Stils. Basis: die drei eigenen
Beispiel-Lernblätter (42 S., 30 S. und 35 S.). Der
Generator lädt diese Datei statt der Beispiel-PDFs. Layout: `html-style-guide.md`.
Markierte Folien: `markierungen.md`. Bildausschnitte: `bild-zuschnitt.md`.

## 1. Quellenregel
**Die Vorlesungsfolien sind die einzige Textquelle.** Diese Regel gilt für jede Länge, jeden
Skill und jeden Agenten. Sie geht jeder anderen Regel vor.

1. **Folientext wörtlich übernehmen.** Erlaubt sind auswählen, gliedern, fett setzen und in
   eine Tabelle ordnen. Innerhalb einer Folie bleibt die Reihenfolge, auch bei Definitionen.
   Zieh keine nach oben. Verboten sind eigene Zusammenfassungen, Merksätze, Erklärungen,
   Beispiele, Rechnungen und „typische Fehler“, auch wenn sie fachlich stimmen.
2. **Mehr als Folientext gibt es nur auf Verlangen des Nutzers.** Es gibt 2 Auslöser: ein
   gelber Textmarker auf einem Begriff oder eine Notiz (auch ein `<mark>` im HTML), die eine
   Erklärung, ein Beispiel oder eine Grafik verlangt.
3. **Dieser Zusatz kommt aus einer Websuche**, nie aus dem Gedächtnis des Modells. Er steht
   in `ergaenzt()`. Die Quelle kommt nach `work/analyses/erweiterungen_quellen.md`. Steht die
   Antwort auf einer anderen Folie des Kurses, geht diese Folie vor und steht als normaler
   Text da, ohne `ergaenzt()`.
4. **Übungen und Klausuren wählen Folien aus, sie liefern keinen Text.** Fehlt zu einer
   Aufgabe die Folie, steht das in der Themenliste unter `Offene Punkte`. Der Nutzer
   entscheidet, ob dazu etwas ergänzt wird.
5. **Fehler auf der Folie nicht still korrigieren.** Der Wortlaut bleibt. Die belegte
   Korrektur steht kurz in `ergaenzt()` und im Chat. Findest du keine Quelle, melde den Fehler
   nur im Chat.

`lernblatt check` meldet jeden Satz außerhalb von `ergaenzt()`, der nicht auf den Folien
steht, als `EIGENTEXT`. Ersetz ihn durch den Wortlaut der Folie oder streich ihn. Übrig
bleiben dürfen nur Sätze, die auf der Folie in einem Bild oder als Formel stehen.

**Zwei Betriebsarten, je nachdem ob der Nutzer das Deck markiert hat:**

| | unmarkiertes Deck | markiertes Deck |
|---|---|---|
| Auswahl | du, nach der Themenliste | die Kästen des Nutzers |
| Form | screenshot-lastig, ~1/8 der Folien | Text trägt, Bild nur wo die Aussage im Bild steckt |

Bei markierten Decks gilt `markierungen.md`, nicht Abschnitt 5 hier.

## 2. Dichte
Gemessen: 1/8, 1/14 und 1/16 der bereinigten Folien in drei Testkursen. Richtwert 1/8.
Spätere Kapitel dürfen textdichter sein als frühe.

### Drei Längen
Alle Längen folgen derselben freigegebenen Themenliste. Ohne Ansage des Nutzers
entsteht `standard`.

| | `kurz` | `standard` | `ausfuehrlich` |
|---|---|---|---|
| Themen und Definitionen | alle, im vollen Wortlaut | alle | alle |
| Übriger ausgewählter Folientext | höchstens 3 Stichpunkte je Überschrift im Blatt | vollständig | vollständig |
| Bilder | nur wenn das Thema ohne Bild unverständlich ist | nach den Bildregeln | wie `standard` |
| Verlangte Zusätze (`ergaenzt`) | nur die Definition oder die knappe Antwort auf die Notiz | Definition oder Antwort auf die Notiz | dazu das Beispiel oder die Grafik aus der Quelle |

- **Kürzen heißt weglassen, nie umformulieren.** `kurz` lässt ganze Stichpunkte weg. Was
  stehen bleibt, hat den Wortlaut der Folie. Definitionen kürzt keine Länge. Ein Punkt, der
  bleibt, behält sein Label und seine Unterpunkte.
- **Fällt in `kurz` eine Unterliste weg,** fällt ihr Label („Vorteile:“) mit weg. Ein Satz
  darüber bleibt nur, wenn er allein eine Aussage ist. „Variante 1“ ist keine.
- **Fällt in `kurz` ein Beispiel weg,** darf kein späterer Satz darauf zeigen („Dieses System“,
  „in unserem Beispiel“). Sonst bleiben Titel und Grundidee des Beispiels.
- **Fehlt in `kurz` ein Bild,** muss seine Aussage im Folientext stehen. Sonst bleibt das
  Bild. Es bleibt auch, wenn eine Übung oder Klausur verlangt, es zu zeichnen.
- **Nicht auffüllen.** Geben die Folien nicht mehr her und verlangt keine Markierung mehr,
  ist `ausfuehrlich` bei diesem Thema gleich `standard`.
- **Passt der Pflichtinhalt nicht in die gewünschte Länge,** nenn dem Nutzer die
  Überschreitung und frag, was wegfallen darf. Kürze nicht still.

## 3. Überschriften
- **Foliensatz-Trenner:** der Name des Foliensatzes, sonst nichts. Kein Dozent,
  keine Quelle, kein „Ground Truth"-Zusatz.
- **Themen-Überschrift: der Folientitel 1:1.** Nicht umformulieren, nicht kürzen,
  nicht zusammenfassen. Der Nutzer sucht damit die Folie wieder, und eine eigene
  Überschrift zerstört genau das. Erfinde nur dort einen Titel, wo die Folie keinen
  hat.
- Direkt darunter beginnt der Folientext. Es gibt keinen eigenen Einleitungs- oder Merksatz.
- **Rot** ist der Akzent für Hinweise, die der Dozent auf der Folie selbst hervorhebt.

## 4. Text-Bausteine
- **Begriff/Definition:** blauer Kasten mit **fettem Begriff**, die Definition der Folie direkt
  dahinter. Das Arbeitspferd des Blatts. So bildet die linke Kante eine Spalte aus Begriffen,
  die man senkrecht abscannen kann, statt sie aus Fließtext herauszusuchen.
- **Listen rücken als Ganzes ein**, Punkt und Text rechts vom Label darüber. Auf
  gleicher Höhe verschwimmt die Gliederung: man sieht nicht mehr, welche Punkte zu
  welcher Überschrift gehören.
- **Bullets:** Hauptpunkte. Aufzählungen aus den Folien bleiben Aufzählungen.
- **Labels:** Der Begriff vor einem Doppelpunkt wird fett gesetzt, etwa
  **Aufgabe:**, **Performanz-Maß:** oder **Training:**.
- **Schlüsselwörter:** Wichtige Begriffe werden im Satz mit
  **Fettdruck** oder, sparsam bei besonderer Merkwürdigkeit, mit <u>Unterstreichung</u>
  ausgezeichnet. Die Hervorhebung dient der Leseführung: Beim Überfliegen muss das
  zentrale Keyword eines Absatzes oder Stichpunkts sofort sichtbar sein. Markiere
  nicht ganze Sätze und nicht jedes Fachwort, sondern nur den inhaltlichen Anker.
  Bei Stichpunkten steht das entscheidende Keyword möglichst am Anfang. Das gilt auch
  im Wortlaut von Definitionen: Fettdruck ändert den Text nicht. Höchstens eine bis zwei
  Stellen je Satz. Begründung und Belege: [gestaltung.md](gestaltung.md).
- **Tabellen:** Zeilentitel in der ersten Spalte und alle wichtigen Begriffe werden fett gesetzt.
  Enthält die erste Spalte normalen Text: `tabelle(…, zeilentitel=False)`.
- **Beispiel:** grüner Kasten, nur für ein Beispiel von der Folie. Ein recherchiertes
  Beispiel steht in `ergaenzt()`.
- **Ergänzt:** ockerfarbener Kasten für verlangte Zusätze, siehe Abschnitt 1. Ein bis zwei
  Sätze je Begriff, außer die Notiz verlangt mehr.
- **Nummerierte Sequenz** für Abläufe und Phasen.
- **Vier-Felder-Schema** für Mechanismen und Angriffe: Erklärung / Ziel / Schwächen
  / Attacke.

### Keine Quellenangaben
Zitate, Auflagen und Seitenzahlen aus den Folien nicht übernehmen. Sie kosten eine
Zeile und helfen in der Klausur nicht. Ausnahme: eine Grafik, die **nicht** von den
Folien stammt — die braucht einen Halbsatz zur Herkunft.

### Folientext und Bildtext
Text, der im verwendeten Folien-Crop lesbar enthalten ist, wird nicht nochmals als
HTML abgeschrieben. Der Crop trägt diesen Inhalt. Text außerhalb des Crops bleibt vollständig als HTML erhalten.

### Formeln als MathML setzen
Eine Formel im HTML wird mit `LernblattHTML.formel()` als natives MathML gesetzt.
Schreibe sie nicht als Plaintext oder sichtbaren LaTeX-Quelltext. MathML bleibt
offline, druckt scharf und braucht weder MathJax noch KaTeX. Gehört eine Formel
untrennbar zu einer markierten Grafik, bleibt sie stattdessen im Folien-Crop.

Hat die Vorlesung ein Zahlenbeispiel zur Formel, steht es direkt darunter. Hat sie keins,
bleibt die Formel allein. Ein eigenes Zahlenbeispiel gibt es nur auf Verlangen (Abschnitt 1).

### Folientext in eine Tabelle ordnen
Trägt der Folientext eine Struktur, die die Folien nicht zeigen, darfst du ihn umordnen.
Beispiel: Vier Folien beschreiben je ein Verfahren und sein Paradigma. Dann zeigt eine
Tabelle die Zuordnung sofort.

- **Jede Zelle hat den Wortlaut der Folie.** Fehlt eine Zelle, bleibt sie leer.
- **Die Tabelle muss kürzer sein als der Text**, sonst ist er nur anders formatiert.

### Volle Breite, wenig Leerraum
Das Blatt nutzt im Druck die ganze A4-Breite. Leerraum entsteht dann noch an 2 Stellen:

- **Neben schmalen Bildern:** Ein Bild unter rund 55 % Breite steht mit `neben()` rechts
  neben dem Folientext, zu dem es gehört.
- **Am Seitenende**, wenn ein hohes Bild nicht mehr passt: Zieh den Folientext des Themas vor
  das Bild oder setz das Bild kleiner, solange es lesbar bleibt.

`lernblatt check` druckt das Blatt und meldet beide Stellen als `NEBEN` und `LEER`. Füll
eine Lücke nie mit eigenem Text.

## 5. Screenshots (unmarkierte Decks)
- Pro Thema die Folie(n), die es am besten zeigen: Diagramme, Tabellen, Abläufe,
  Rechenbeispiele. Ein bis zwei je Thema.
- **Finale Bau-Stufe** einer Animations-Folge.
- **Größe wie auf der Folie.** Ein Bild, das ein Drittel der Folienbreite einnahm,
  bekommt auch im Blatt ein Drittel. Auf volle Spaltenbreite aufgeblasen wirkt eine
  Randgrafik wichtiger als sie ist und frisst eine halbe Seite. `lernblatt crop`
  gibt den Breitenanteil aus, `pic(anteil=…)` nimmt ihn.
- **Text, der zur Grafik gehört, bleibt drin** und wird nicht zusätzlich
  abgeschrieben. Beschriftungen neben den Bildstufen, die Anfragezeile über einem
  Baum, die Legende unter einem Diagramm — das ist Teil der Darstellung.
  Wegschneiden macht das Bild unverständlich, Abschreiben zerreißt die Zuordnung
  zwischen Text und Bildstelle. Nur Folien-Chrome fällt weg.
- **Jeder Ausschnitt ist eine abgeschlossene Aussage.** Keine Formel ohne ihren
  Satz, kein angefangener Satz, keine halbe Legende, kein reiner Text als Bild.
  Regeln, Belege und die zwei Prüfskripte: `bild-zuschnitt.md`.
- **Annotieren** (Lösung eintragen, Stelle einrahmen) nur, wenn eine Notiz es verlangt.

## 6. Ton
Der Ton ist der Ton der Folie. Englische Fachbegriffe bleiben englisch. Kein Füllwort, keine
Meta-Kommentare. Ergänzungen sind knapp und in ganzen Sätzen.

## 7. Dichte und Sprache
Zeilen- und Absatzabstände bleiben eng, damit das Blatt scanbar bleibt. Schreibe
korrektes Deutsch mit Umlauten. Nutze englische Fachbegriffe, wenn sie auf der
Folie stehen oder fachlich üblich sind.

## 8. Übungen und Klausuren
Jedes Thema aus Übungen und Klausuren holt die Folien ins Lernblatt, die man zum Lösen
braucht, und hebt ihren Rang. Bei einem markierten Deck kommt auch eine unmarkierte Folie als
Text herein, wenn eine Aufgabe sie braucht und die Themenliste das freigibt. Aufgaben,
Lösungswege und eigene Erklärungen gehören nicht ins Lernblatt.

## 9. Abdeckungsprüfung
Vor dem Build liegt eine Abdeckungsliste vor. Sie nennt für jedes Übungs- und Klausurthema
die Folien mit dem nötigen Stoff, oder den Eintrag unter `Offene Punkte`. Sie nennt außerdem
jeden gelben Textmarker und jede Notiz mit dem Einbauort und der Quelle des Zusatzes.

## 10. Nicht-Ziele
Keine erfundenen Fakten und keine stille Umdeutung von Folientext. Die
Beispiel-Lernblätter sind **Stil-Referenz, nicht inhaltlich maßgeblich**; sie haben
belegte Lücken.
