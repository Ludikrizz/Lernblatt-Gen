# AGENTS.md

## Zweck

Dieses Repository erzeugt pro Studienfach HTML-Lernblätter aus Vorlesungsfolien,
Übungen, Klausuren und Nutzer-Markierungen. Die Vorlesungsfolien sind die Ground
Truth. Eigene Beispiel-Lernblätter liefern nur den visuellen Stil.

**Quellenregel:** Das Lernblatt enthält nur Text von den Folien. Mehr steht dort nur, wenn ein
gelber Textmarker oder eine Notiz des Nutzers es verlangt. Dieser Zusatz kommt aus einer
Websuche, steht in `ergaenzt()` und hat eine Quelle in
`work/analyses/erweiterungen_quellen.md`. Verbindlich: `docs/style-guide.md`, Abschnitt 1.

## Referenzbeispiel: zuerst lesen

`Beispiel/` zeigt an 9 Folien den ganzen Weg: Folien mit Markierungen, Themenliste, Quellen,
Build-Skript und die fertigen Seiten. Halte dich an diese Form und übernimm nie den Inhalt.

1. **Lies `Beispiel/docs/README.md` vor jeder Arbeit an einem Fach.**
2. Vor einer Themenliste: `Beispiel/docs/themenliste.md`.
3. Vor einer Ergänzung, einem Bau oder einer Prüfung: `Beispiel/skripte/build_lernblatt.py`.
4. Kannst du Bilder lesen: `Beispiel/folien.png` und `Beispiel/blatt-*.png`.

Gib einem Subagenten diese Liste mit.

## Skills und Rollen für jeden Agenten

Alles für Agenten liegt in `.agents/`, unabhängig vom Modell und vom Werkzeug. Das gilt auch für
Claude Code, das diesen Ordner nicht selbst durchsucht. Es gibt keine Kopien in `.claude/` oder
`.pi/`.

### Skills: `.agents/skills/<skill>/SKILL.md`

| Skill | Wann | Eingabe | Ergebnis |
|---|---|---|---|
| `lernblatt` | **Start.** Neues Fach unter `Kurse/` oder ein Fach fortsetzen | Fach | führt durch alle Stufen bis zum fertigen Blatt |
| `themen-analyse` | Stufe 1: neues Fach oder neues Material | Fach | `work/planning/themenliste.md` zur Freigabe |
| `lernblatt-erweiterung` | Stufe 2: gelber Textmarker oder Notiz verlangt mehr als den Folientext | Fach | belegte Zusätze und `work/analyses/erweiterungen_quellen.md` |
| `lernblatt-generator` | Stufe 3: Blatt bauen, fortschreiben, korrigieren, andere Länge | Fach, optional Länge | HTML und Bilder unter `output/<Fach>/` |
| `lernblatt-demo` | **Nur Vorführung**, wenn der Nutzer „demo“ schreibt. Getrennt von allen Fächern | keine | Blatt aus 5 Folien unter `Demo/output/`, in unter 5 Minuten |

So nutzt du einen Skill:

1. Der Nutzer nennt ihn, mit oder ohne `/`, oder die Aufgabe passt zu ihm.
2. Lies seine `SKILL.md` ganz, bevor du anfängst, und folge der Anleitung.
3. Der Rest der Nachricht ist die Eingabe. Beispiel: `lernblatt Datenbanken`.

Ist unklar, welcher Skill passt, nimm `lernblatt`. Er bestimmt den Stand des Fachs.

### Rollen für Subagenten: `.agents/agents/<rolle>.md`

| Rolle | Aufgabe | Wann |
|---|---|---|
| `lernblatt-projektleiter` | bestimmt den Stand und koordiniert die anderen Rollen | ganzes Fach in einem Auftrag |
| `lernblatt-material-analyst` | wertet Extrakte, Markierungen, Übungen und Klausuren aus | vor der Themenliste |
| `lernblatt-themen-analyst` | schreibt die Themenliste oder führt sie fort | Stufe 1 |
| `lernblatt-erweiterer` | beantwortet Textmarker und Notizen per Websuche | Stufe 2, nur mit Auftrag |
| `lernblatt-builder` | schreibt das Build-Skript und baut das HTML | Stufe 3, nur nach Freigabe |
| `lernblatt-reviewer` | prüft das Blatt und meldet Funde, ändert nichts | nach jedem Bau |

So nutzt du eine Rolle:

1. Starte einen allgemeinen Subagenten mit einem Auftrag wie: „Lies zuerst
   `.agents/agents/lernblatt-reviewer.md` und übernimm diese Rolle. Fach: Datenbanken.“
2. Nenn im Auftrag das Fach, die Eingabedateien und das erwartete Ergebnis. Der Subagent kennt
   das Gespräch mit dem Nutzer nicht.
3. Fragen an den Nutzer und Freigaben laufen immer über dich, nie über den Subagenten.
4. Kann deine Umgebung keine Subagenten starten, übernimm die Rolle selbst in einem eigenen
   Durchgang. `lernblatt-reviewer` läuft nie im Durchgang des Baus.

Für kleine Aufgaben brauchst du keinen Subagenten. Die Prüfung nach einem Bau ist die Ausnahme.

## Verzeichnisstruktur

```text
src/lernblatt/            Python-Paket mit der Kommandozeile `lernblatt`
  cli.py                  Einstieg: uv run lernblatt <befehl>
  paths.py                alle Pfade unter Kurse/<Fach>/
  analysis/               extract, annotations, prompts, regions, visuell, graph (Themenanalyse)
  sheet/                  slides, render, annotate, html (Bau), check, abdeckung, dubletten, herkunft, offen, druckbild (Prüfung)
scripts/                  Schriften installieren, freiwillig
tests/                    pytest: Selbsttests und CLI
Kurse/<Fach>/             Kursdaten, nicht im Git (Layout: Kurse/README.md)
  Vorlesung/              Folien, legt der Nutzer ab
  Uebungen/               Übungen und Lösungen, legt der Nutzer ab
  Klausuren/              Alt- und Probeklausuren, legt der Nutzer ab
  work/                   planning/, analyses/, build/, cache/
output/<Fach>/            fertige Lernblätter und bilder/, nicht im Git
docs/                     Design-, Inhalts- und Prozessdokumentation
Beispiel/                 Referenzbeispiel: Folien und fertige Blätter (PNG, HTML)
  docs/                   Anleitung, Themenliste, Quellen
  skripte/                Build-Skript und erzeugen.py
Demo/                     Live-Demo mit eigenen Kurse/ und output/, siehe Demo/README.md
.agents/skills/           Projekt-Skills, Start: lernblatt
.agents/agents/           Rollen für Subagenten
scratch/                  temporäre Skripte und Renderprüfungen, nicht im Git
```

Die Pfadlogik steht nur in `src/lernblatt/paths.py`. Liegen unter
`Kurse/<Fach>/` nur PDFs ohne Unterordner, gelten sie als Folien.

## Einrichtung

Das Projekt nutzt [uv](https://docs.astral.sh/uv/). Abhängigkeiten stehen in
`pyproject.toml`, die genauen Versionen in `uv.lock`, die Python-Version in
`.python-version`.

```bash
uv sync                    # legt .venv an, installiert alles und das Paket lernblatt
uv run lernblatt --help    # zeigt alle Befehle
uv add <paket>             # neue Abhängigkeit, aktualisiert uv.lock
```

- `pdf-inspector` (PyPI, Quelle: https://github.com/firecrawl/pdf-inspector)
  liefert den schnellen Text-Erstpass und die Folientitel.
- `pymupdf` liest Markierungen und rendert Crops.
- `pymupdf4llm` ist der OCR-Fallback. Er liest mit RapidOCR, ebenso den
  Text in Bildern. Tesseract übernimmt Seiten ohne
  Ergebnis und liest für `lernblatt check` den Text in Bildern. Es braucht Sprachdaten
  für `eng` (und möglichst `deu`) unter `TESSDATA_PREFIX`,
  `%LOCALAPPDATA%/Tesseract-OCR/tessdata` oder
  `%PROGRAMFILES%/Tesseract-OCR/tessdata`.
- Das Paket findet die Projektwurzel selbst über `pyproject.toml` und diese
  `AGENTS.md`. `LERNBLATT_ROOT` überschreibt sie, wenn die Kursdaten woanders liegen.
  Sie wirkt auf `<Fach>`. Pfade für `crop`, `check` und das Build-Skript gibst du dann ganz an.

`Kurse/<Fach>/work/cache/` ist wegwerfbar. `planning/`, `analyses/` und `build/`
bleiben erhalten.

## Arbeitsablauf

Nennt der Nutzer ein Fach, folge `.agents/skills/lernblatt/SKILL.md`. Der Skill prüft das
Material und führt durch die drei Stufen:

1. **Themenanalyse:** Extrakte, PDF-Markierungen, Übungen und Klausuren auswerten.
2. **Ergänzung:** Gelbe Textmarker und Notizen, die mehr verlangen, per Websuche
   beantworten. Ohne solche Markierung entfällt diese Stufe.
3. **Generator:** Freigegebene Themen reproduzierbar als HTML-Lernblatt bauen.

Übungen und Klausuren entscheiden, welche Folien ins Lernblatt kommen und welchen Rang sie
haben. Sie liefern keinen Text. Fehlt zu einer Aufgabe die Folie, steht das in der
Themenliste unter `Offene Punkte`.

## Themenanalyse

```bash
uv run lernblatt extract "<Fach>"          # PDFs -> work/cache/text/, regions/, slide_titles.txt
uv run lernblatt annots "<Fach>"           # Markierungen -> work/cache/markierungen.md
uv run lernblatt graph "<Fach>" --init     # legt work/planning/terms.txt an
uv run lernblatt graph "<Fach>"            # Themengraph und Budget -> work/cache/graph.md
```

`work/cache/regions/` enthält je PDF einen privaten Seitenindex. Er dient nur der
Prüfung und erscheint nie im Lernblatt. Aufbau und Grenzen: `docs/markierungen.md`.

Automatische Analysedaten stehen unter `work/cache/`. Dauerhafte Berichte stehen
unter `work/analyses/`, und Nutzerfreigaben stehen unter `work/planning/`. Große
Folienextrakte nur kapitelweise lesen. Übungs- und Klausurmaterial vollständig lesen,
wenn es klein genug ist. Eine freigegebene `work/planning/themenliste.md` ist nicht
still zu überschreiben.

## Builds

Alle Befehle laufen aus der Projektwurzel, dem Ordner mit dieser `AGENTS.md`.
Ersetze `<Fach>` durch den Ordnernamen unter `Kurse/`:

```bash
uv run python "Kurse/<Fach>/work/build/build_lernblatt.py"
```

Ein Build-Skript importiert den HTML-Builder aus dem Paket und schreibt nach `output/<Fach>/`:

```python
import sys

from lernblatt.sheet.html import baue


def inhalt(lb):
    lb.h_deck("01 Einführung")
    with lb.fuer("standard", "ausfuehrlich"):
        lb.pic("VL01-3.png", anteil=0.58)


baue("<Fach>", inhalt, sys.argv[1:])
```

`build_lernblatt.py kurz standard ausfuehrlich` baut drei Längen in getrennte Dateien.
Ohne Argument entstehen `standard` und jede schon vorhandene Länge. Regeln je Länge:
`docs/style-guide.md`, Abschnitt 2.

Die Builds schreiben die HTML-Dateien vollständig neu.

**Keine eingebetteten Daten, keine Kopien.** Das spart Tokens und hält die Ordner klein:

- Schreib nie Schrift- oder Bilddaten (Base64, `data:`) in eine HTML-, CSS- oder andere Textdatei.
- Die Schriften liegen genau einmal im Repo, unter `src/lernblatt/sheet/schriften/`. Jedes Blatt
  verlinkt sie. Kopiere sie in keinen Fachordner und leg dort keine Schrift-CSS an.
- Neben dem HTML liegt nur `bilder/`, relativ verlinkt.
- Zeigt Firefox eine Ersatzschrift, nenn dem Nutzer `uv run scripts/schriften_installieren.py`.
  Installiere nichts ungefragt.
- Einzige Ausnahme: Der Nutzer will ein Blatt verschicken und verlangt eine einzelne Datei. Dafür gibt
  es `save(bundle=True)`. Lies diese Datei nie.

Ein `<mark>` im fertigen HTML ist ein Änderungswunsch des Nutzers. Der Bau bricht ab, bis
er eingearbeitet ist. Ablauf: `docs/html-style-guide.md`.

## Crop-Workflow

1. Die finale Animationsstufe der Folie bestimmen.
2. Mit `lernblatt crop` nach `output/<Fach>/bilder/` rendern.
3. Rechteckwarnungen prüfen und jeden Crop allein verständlich machen.
4. `lernblatt check` über den vollständigen Bilderordner ausführen.
5. Das HTML neu bauen und im Browser prüfen.

Beispiel mit Platzhaltern:

```bash
uv run lernblatt crop --pdf "Kurse/<Fach>/Vorlesung/<datei>.pdf" \
  --pages 1,2 --out "output/<Fach>/bilder" --prefix VL01
uv run lernblatt check "output/<Fach>/bilder"
```

## Prüfungen

```bash
uv run ruff check .
uv run ruff format --check .
uv run pytest                  # Selbsttests aller Module und CLI-Tests
uv run lernblatt selftest      # dieselben Selbsttests ohne pytest
uv run lernblatt <befehl> --selftest   # ein Modul einzeln
uv run python -m py_compile "Kurse/<Fach>/work/build/build_lernblatt.py"
```

Nach jedem Build zusätzlich prüfen:

1. Alle referenzierten Bildpfade existieren.
2. `uv run lernblatt check "output/<Fach>/<datei>.html"` ausführen. Jedes `EIGENTEXT` ist
   behoben oder steht auf der Folie in einem Bild oder als Formel. `LEER` und `NEBEN` sind
   behoben oder begründet. `FEHLT` nennt Markierungen, die nicht im Blatt angekommen sind.
3. HTML-Formeln verwenden `LernblattHTML.formel()` und natives MathML.
4. Folientext aus einem Crop wird nicht nochmals als HTML geschrieben (`DOPPELT`).
5. Das HTML öffnet ohne Browserfehler.

Für eine Browserprüfung kann die Projektwurzel temporär dienen:

```bash
uv run python -m http.server 8765 --bind 127.0.0.1
```

Öffne danach `http://127.0.0.1:8765/output/<Fach>/<datei>.html`. Beende den
Server nach der Prüfung.

## Inhalts- und Stilregeln

- Keine eigenen Zusammenfassungen, Merksätze, Beispiele, Rechnungen oder typischen Fehler.
- Markierte Kästen bestimmen den Inhalt. Textmarker verlangen eine Erklärung per Websuche.
  Notizen sind Arbeitsaufträge. Unmarkierte Seiten bleiben ausgeschlossen, außer eine Übung
  oder Klausur braucht sie und die Themenliste gibt sie frei.
- Ausgewählte Folientexte bleiben vollständig und wörtlich. Nur die Länge `kurz` darf ganze
  Stichpunkte weglassen, Definitionen nie.
- Beispiele der Folie stehen in `beispiel()`, verlangte Zusätze in `ergaenzt()`.
- Der Druck nutzt die ganze A4-Breite. Bilder unter rund 55 % Breite stehen mit `neben()`
  neben ihrem Text.
- Labels vor `:` und zentrale Schlüsselwörter werden fett gesetzt, nie ganze Sätze.
  Unterstreichung bleibt seltenen Merksignalen vorbehalten.
- Tabellenbegriffe und wichtige Begriffe werden zur Leseführung fett gesetzt.
- Formeln erscheinen über `formel()` als MathML, nie als sichtbarer LaTeX-Quelltext.
- Text aus Bildern wird nicht nochmals als HTML geschrieben.
- Echte Folien-Crops bevorzugen. Grafik-Crops müssen ohne die Folie verständlich sein.
- Bei Grafik-Kästen das Rechteck `mit Beschriftung` verwenden und ohne
  PDF-Annotationsebene rendern.
- Eigene Grafiken oder SVGs nicht erstellen. Nutzerbilder und externe Grafiken mit
  einer nachvollziehbaren Quellenangabe kennzeichnen.
- Das Lernblatt bietet nur den A4-Druckdialog, keine Endlos-PDF-Seite.

## Zusammenarbeit

`main` ist geschützt. Direkte Pushes sind gesperrt.

1. Erstelle einen Branch: `git switch -c <name>/<thema>`.
2. Pushe den Branch und öffne einen Pull Request.
3. Warte, bis die CI-Checks `checks` und `gitleaks` grün sind.
4. Lass den Pull Request von 1 Teammitglied freigeben.
5. Merge mit „Squash and merge“.

Der Check `checks` prüft: kein Kursmaterial im Commit, keine festen Projektpfade,
Ruff (Lint und Format), `pytest`
und `lernblatt selftest`. Vor dem Push lokal: `uv run ruff format .` und
`uv run ruff check --fix .`.

Der Check `gitleaks` sucht Schlüssel, Tokens und Passwörter in allen Commits.
Lokal: `gitleaks git .`. Ein Treffer im Commit bleibt in der Git-Historie, auch
nach dem Löschen. Mach den Schlüssel deshalb sofort ungültig und erzeuge einen
neuen. Trage einen echten Fehlalarm mit seinem Fingerprint in `.gitleaksignore` ein.

Dependabot öffnet jeden Montag gesammelte Update-PRs für die Python-Pakete
(`uv.lock`) und die GitHub Actions. Sie durchlaufen dieselbe CI und brauchen
dieselbe Freigabe.

## Änderungen

Ändere Build- und Kapitelquellen, nicht generierte HTML-Dateien. Halte relative
Bildpfade ein. Lies vor Inhaltsänderungen `docs/style-guide.md`,
`docs/html-style-guide.md` und `docs/markierungen.md`. Lies bei Crop-Änderungen
zusätzlich `docs/bild-zuschnitt.md`.

Neuer Code gehört in `src/lernblatt/`. Ein neuer Befehl bekommt einen Eintrag in
`BEFEHLE` in `src/lernblatt/cli.py`, ein Modul mit `_selftest()` einen Eintrag in
`SELBSTTESTS`.

Ein neuer Skill oder eine neue Rolle kommt nach `.agents/` und bekommt eine Zeile in der Tabelle
oben. `tests/test_skills.py` prüft das und die Grenze von 1024 Zeichen je `description`.
