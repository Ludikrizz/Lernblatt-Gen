# Skill-Design (festgelegte Entscheidungen)

Ergänzt [style-guide.md](style-guide.md). Die Lernblattpipeline nutzt 3
getrennte Skills. Vorlesungsquiz und Probeklausurgenerator laufen unabhängig davon.

## Warum getrennte Skills
Themenanalyse, Lernblatterweiterung und Lernblatt-Erstellung sind getrennte
Schritte mit einer Freigabe dazwischen. Die Trennung hält jeden Skill fokussiert
und token-sparsam. Sie erlaubt, Themenliste und Ergänzungen unabhängig zu prüfen.

---

## Skill 1 — `themen-analyse` (Stufe 1)
Zweck: über den **ganzen Kurs** eine Themen-Relevanz-Liste zur Freigabe erstellen.
Erstellt KEINE Lernblätter.

Ablauf:
1. Pro Vorlesung Markdown + Folien-Titel extrahieren (`pdf-inspector`). Titel =
   **größte Schrift oben**, nicht erste Textzeile (siehe `research-notes.md`).
2. Animations-Bau-Stufen zusammenfassen (aufeinanderfolgende gleiche Titel = 1
   Thema, finale Stufe merken) — macht das Skript automatisch.
3. Abgleich mit Übungen + Klausuren: jedes Aufgaben- und Wissensthema einzeln
   erfassen und den Folien zuordnen, die man zum Lösen braucht.
4. Relevanz-Rang: `Übung/Klausur` > `nur Folien`. Gibt es keine passende Folie, kommt das
   Thema unter `Offene Punkte`.
5. Ausgabe: **Tabelle** (Thema | Folien | in Übung? |
   in Klausur? | Rang | Aufgabentyp | Einbauort | Empfehlung), z.B. als
   Markdown/CSV. Der Nutzer checkt, streicht, ergänzt.
6. Abdeckungsprüfung: Vor der Übergabe an Stufe 2 hat jedes Übungs- und Klausurthema eine
   Folie oder einen Eintrag unter `Offene Punkte`.

Wichtig: Themen kommen aus den **Folien + Übungen/Klausuren**, NICHT aus den alten
Lernblättern. Die freigegebene Liste ist der Input für Skill 2.

## Skill 2 — `lernblatt-erweiterung` (Stufe 2)
Zweck: Textmarker und Notizen beantworten, die mehr verlangen als den Folientext. Der Skill
sucht zuerst auf den Folien des Kurses, dann im Web, und trägt jede Quelle in den Ledger ein.
Ohne Textmarker oder Notiz schreibt er nichts. Der Text steht in `ergaenzt()` direkt bei dem
Thema, zu dem die Markierung gehört.

## Skill 3 — `lernblatt-generator` (Stufe 3)
Zweck: aus der **freigegebenen Themenliste und den belegten Ergänzungen** die
Lernblätter erzeugen.

Ablauf:
1. Folien der freigegebenen Themen mit `lernblatt crop` rendern (finale Bau-Stufe)
   — Crop auf die echte Inhalts-Box, Titelband und Seitenzahl fallen weg.
2. Pro Thema: vollständiger Folientext im Wortlaut ([style-guide.md](style-guide.md)) + 1–2
   Screenshots. Text aus einem verwendeten Crop nicht nochmals schreiben. Verlangte Zusätze
   in `ergaenzt()` setzen. Schmale Bilder mit `neben()` neben den Text setzen. Labels,
   Schlüsselwörter und Tabellenbegriffe fett setzen, Formeln als MathML.
3. Kapitelweise in **eine `.html` pro Fach** bauen (`lernblatt.sheet.html`),
   durchgehend scrollbar. Token-sicher: nur eine Vorlesung je Schritt im Context.

## Skill 4: `lernblatt-quiz`

Zweck: Vorlesungsdefinitionen und Verständnis mit genau 1 Frage je Runde prüfen.
Der Skill sucht die Wissensgrenze adaptiv. Eine richtige Antwort erhöht die
Schwierigkeit deutlich. Eine falsche Antwort löst eine nahe Diagnosefrage aus.

Die Vorlesungsfolien bleiben Ground Truth. Übungen und Klausuren bestimmen nur die
Priorität. Das vorhandene `questionnaire`-Tool zeigt die Auswahl. Der Agent
`lernblatt-quiz-autor` liefert bei unklaren Quellen genau 1 geprüften
Frageentwurf, aber führt keinen Nutzerdialog.

## Skill 5: `lernblatt-probeklausur`

Zweck: aus den Befunden in `work/analyses/aufgaben.md` eine dynamische Probeklausur und
eine getrennte Lösungsdatei als HTML erzeugen. Der Standard nutzt 60 Minuten,
100 Punkte und 10 Aufgaben. 7 belegte Muster tragen 70 Punkte, und 3
Erweiterungen tragen 30 Punkte.

Der Agent `lernblatt-probeklausur-autor` arbeitet mit `gpt-5.6-sol` und `xhigh`. Ein kleiner
Python-Renderer mischt Aufgaben und Multiple-Choice-Positionen reproduzierbar.
Optionale Web-Erweiterungen nutzen zuerst die lokale SearXNG-Suche und danach die
lokale Firecrawl-Instanz. Sie bleiben auf Themen aus Folien und Übungen begrenzt.

## Gemeinsame Festlegungen der Lernblattpipeline
- **Balance:** screenshot-lastig.
- **Format:** `.html` (eine scrollbare Datei pro Fach, Bilder relativ verlinkt aus
  `bilder/` daneben, druckbar auf A4); farbige Kästen für Definition,
  Beispiel und Ergänzung, `kurz` in zwei Spalten. Layout: `docs/html-style-guide.md`.
- **Granularität:** eine `.html` pro Fach und Länge (`kurz`, `standard`, `ausfuehrlich`),
  alle aus einer Themenliste und einem Build-Skript.
- **Länge:** ~1/8 der bereinigten Folien. Für Folien, die eine Übung oder Klausur braucht,
  darf das Budget überschritten werden.
- **Quellenregel:** Die Folien sind die einzige Textquelle. Mehr gibt es nur für einen gelben
  Textmarker oder eine Notiz, per Websuche und in `ergaenzt()`. Verbindlich ist
  [style-guide.md](style-guide.md), Abschnitt 1. `lernblatt check` prüft sie.
- **Leseführung:** Begriffe vor `:`, zentrale Schlüsselwörter und Tabellenbegriffe erscheinen
  fett, nie ganze Sätze. Formeln erscheinen als MathML.
- **Fläche:** volle A4-Breite und wenig Leerraum. `lernblatt check` meldet leere Stellen.
- **Lesbarkeit:** kompakte Zeilen- und Absatzabstände, korrekte Umlaute und
  fachübliche Anglizismen.
- **Prüfungsbezug:** Übungen und Klausuren entscheiden, welche Folien ins Lernblatt kommen.
  Sie liefern keinen Text, keine Lösungswege und keine eigenen Beispiele.
- **Rolle der Beispiel-Lernblätter:** reine Stil-Referenz, inhaltlich NICHT
  maßgeblich (können Fehler enthalten). Ground Truth = Vorlesungsfolien.

## Auslöser, Ergebnis und Freigabe

| Skill | Auslöser | Ergebnis | Freigabe durch den Nutzer |
|---|---|---|---|
| `themen-analyse` | neues Fach oder neues Material | `work/planning/themenliste.md` | Themenliste, offene Aufträge, bei einem Kurs ohne Markierungen die Auswahlregel |
| `lernblatt-erweiterung` | gelber Textmarker oder Notiz, die mehr verlangt | `ergaenzt()`-Texte und Quellenledger | mit der Themenliste |
| `lernblatt-generator` | freigegebene Liste und Auftrag zum Bau | HTML und Bilder unter `output/<Fach>/` | Themen, die nicht in die gewünschte Länge passen |

## Annahmen, die aus Testkursen stammen

Die Regeln gelten für jeden Kurs. Diese Werte sind aber an wenigen Kursen gemessen. Passt
ein neuer Kurs nicht, ändere den Wert, nicht die Regel:

- **Umfang:** 2,5 Themen je Blattseite und 1/8 der Folien.
- **Sprache:** Die Notizerkennung kennt Stichwörter auf Deutsch und Englisch.
- **Folienaufbau:** Titel im oberen Drittel, Fußzeile in den untersten 5 %, Folgezeilen
  eines Satzes eingerückt.
- **Markierfarben:** Gelb und Rot, wenn Markierungen ins Bild eingebrannt sind.
- **Material:** Der Nutzer legt die Dateien von Hand unter `Kurse/<Fach>/` ab. Es gibt keinen
  Download aus Moodle oder OLAT.

## Kalibrierungen
- Screenshots auf relevanten Ausschnitt **zuschneiden**, nicht ganze Folienseite.
- Prüfungsnahe **Aufzählungen vollständig** ausschreiben (z. B. eine vollständige Top-10-Liste).
- Screenshot-Anteil erhöhen Richtung **1/8-Dichte**.
- **Farbige Betonungs-Bullets** und **Screenshot-Annotationen** (Markieren,
  „fehlt"-Notiz) unterstützen.
- Crop kommt aus der PDF-Geometrie, nicht aus festen Prozentwerten. Die
  `--top/--right`-Knöpfe bleiben als Nachkorrektur für Sonderfälle.

## Toolchain
- `pdf-inspector`: schneller Text-Erstpass und Folien-Titel.
- `pymupdf`: PDF-Markierungen, Vektorgeometrie, Crops und Rendering.
- `pymupdf4llm` (Version in `pyproject.toml`): selektiver OCR-Fallback für unlesbare oder visuelle Seiten.
- RapidOCR: erster OCR-Motor, liest auch den Text in Bildern. Tesseract mit `deu+eng` ist der lokale Ersatz und liest Bilder in `lernblatt check`.
- Das aktive OpenAI-Modell: Inhaltsauswahl, Crop-Entscheidung und Review.

OCR ersetzt keinen guten Erstpass. `lernblatt extract` ruft sie nur für von
`pdf-inspector` gemeldete Problemseiten oder für Seiten mit weniger als 30 Wörtern
und großer Raster- oder Vektorgrafik auf. Zusätzlich liest RapidOCR jedes Bild über 2 % der
Seite, außer Logos. Der Text kommt nur dazu, wenn mehr als 30 % seiner Wörter auf der Seite
fehlen. Das aktive Modell entscheidet danach wie
bisher über Inhalt, Grafik und Crop.

## Offen / später
- Übungs-Screenshots (Aufgabenstellung) zusätzlich einbetten?
- Genaue Farbwerte/Heading-Styles an die Google-Docs-Vorlage angleichen.
- Auto-Cropping-Heuristik (relevanter Folienausschnitt) umsetzen.
