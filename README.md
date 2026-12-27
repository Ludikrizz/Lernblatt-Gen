# Lernblatt-Gen

Macht aus deinen Vorlesungsfolien, Übungen und Altklausuren ein Lernblatt zum Drucken. Der Text
kommt wörtlich von den Folien. Du bestimmst mit Markierungen im PDF, was hineinkommt.

<img src="Beispiel/blatt-standard-1.png" alt="Erste Seite eines fertigen Lernblatts" width="420">

So sehen [die Folien dazu](Beispiel/folien.png) aus.

## Schnellstart

**Du brauchst:** [Git](https://git-scm.com/), [uv](https://docs.astral.sh/uv/), Chrome und einen
Coding-Agenten wie Claude Code oder Codex. Python installiert uv selbst.

uv fehlt noch? Installier es mit einem Befehl:

```bash
winget install --id=astral-sh.uv -e                  # Windows
curl -LsSf https://astral.sh/uv/install.sh | sh      # macOS, Linux
```

### 1. Repo klonen

```bash
git clone https://github.com/Ludikrizz/Lernblatt-Gen
cd Lernblatt-Gen
```

### 2. Fach anlegen

Kopier die Vorlage und gib ihr den Namen deines Fachs:

```bash
cp -r Kurse/Beispielkurs Kurse/Datenbanken
```

Leg deine PDFs in die 3 Ordner:

```text
Kurse/Datenbanken/
  Vorlesung/    Folien
  Uebungen/     Übungsblätter und Lösungen, optional
  Klausuren/    Altklausuren und Probeklausuren, optional
```

Gelesen werden nur PDFs direkt in diesen Ordnern. Exportiere PowerPoint und Word vorher als PDF.

### 3. Folien markieren (empfohlen)

Markier in einem PDF-Programm, was dir wichtig ist, und speichere die Datei:

| Markierung | Wirkung |
|---|---|
| **Roter Kasten** um Text oder Grafik | kommt ins Lernblatt |
| **Gelber Textmarker** auf einem Begriff | der Begriff wird mit einer Quelle aus dem Web erklärt |
| **Textnotiz**, zum Beispiel „als Tabelle“ | der Agent führt den Auftrag aus |

Ohne Markierungen schlägt der Agent die Themen selbst vor.

### 4. Skill starten

Starte deinen Agenten im Ordner `Lernblatt-Gen` und schreib:

| Agent | Eingabe |
|---|---|
| Claude Code | `lernblatt Datenbanken` (ohne `/`) |
| Codex | `$lernblatt Datenbanken` |
| Pi | `/skill:lernblatt Datenbanken` |
| andere | `Nutze den Skill lernblatt für Datenbanken` |

Beim ersten Mal richtet der Agent das Projekt selbst ein.

### 5. Themenliste freigeben

Der Agent zeigt dir eine Themenliste und wartet. Streich oder ergänze Themen und antworte dann
zum Beispiel: `Freigabe, bitte bauen`.

### 6. Lernblatt öffnen

Öffne `output/Datenbanken/Lernblatt_Datenbanken.html` in Chrome. Der Knopf **A4** druckt das Blatt
oder speichert es als PDF.

## Danach

| Du willst | So geht es |
|---|---|
| etwas ändern | Schreib `<mark>dein Wunsch</mark>` an die Stelle in der HTML-Datei und ruf den Skill nochmals auf. Oder sag es dem Agenten direkt. |
| neue Folien ergänzen | Leg die PDFs dazu und ruf den Skill nochmals auf. |
| eine andere Länge | Sag `kurz` (2 Spalten, nur das Wichtigste) oder `ausfuehrlich`. Standard ist `standard`. |
| das Blatt verschicken | Schick das PDF. Oder verlang vom Agenten eine einzelne HTML-Datei. |

## Wenn etwas nicht klappt

| Problem | Lösung |
|---|---|
| Der Agent kennt den Skill nicht | Schreib: `Lies AGENTS.md und nutze den Skill lernblatt für Datenbanken`. Prüf, ob er im Ordner `Lernblatt-Gen` läuft. |
| Falsche Schrift, zum Beispiel in Firefox | `uv run scripts/schriften_installieren.py`, danach den Browser neu starten |
| Text aus Scans fehlt | Installier zusätzlich [Tesseract](https://github.com/tesseract-ocr/tesseract) mit den Sprachen `deu` und `eng`. |
| Prüfen, ob alles läuft | `uv sync` und danach `uv run lernblatt selftest` |

Dein Material bleibt unverändert. Git ignoriert deine Kurse und Lernblätter, denn Folien sind
urheberrechtlich geschützt. Dein Agent schickt Inhalte daraus an seinen Modellanbieter.

## Mehr

- [`Beispiel/`](Beispiel/): ein ganzes Beispiel, erklärt in [`Beispiel/docs/README.md`](Beispiel/docs/README.md)
- [`Kurse/README.md`](Kurse/README.md): alle Ordner und Dateien eines Fachs
- [`AGENTS.md`](AGENTS.md): Regeln, Befehle und Zusammenarbeit für Agenten und Entwickler
- [`docs/`](docs/): Stil, Markierungen und Bildzuschnitt

Seminarprojekt im Kurs „Designing GenAI Systems for Education“.
