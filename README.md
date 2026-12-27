# Lernblatt-Gen

GenAI-Pipeline für die Prüfungsvorbereitung: macht aus Vorlesungsfolien, Übungen,
Altklausuren und eigenen PDF-Markierungen quellengebundene HTML-Lernblätter.
Seminarprojekt im Kurs „Designing GenAI Systems for Education“.

## Schnellstart

Voraussetzungen: [uv](https://docs.astral.sh/uv/), ein Coding-Agent und optional
[Tesseract](https://github.com/tesseract-ocr/tesseract) für die OCR.

1. Klone das Repo und starte deinen Agenten in diesem Ordner:

   ```bash
   git clone https://github.com/Ludikrizz/Lernblatt-Gen
   cd Lernblatt-Gen
   ```

2. Kopiere `Kurse/Beispielkurs/`, gib der Kopie den Namen deines Fachs und leg dein Material
   als PDF hinein:

   ```text
   Kurse/Datenbanken/
     Vorlesung/    Folien
     Uebungen/     Übungsblätter und Lösungen
     Klausuren/    Altklausuren und Probeklausuren, optional
   ```

3. Ruf den Skill `lernblatt` mit dem Fach auf:

   | Agent | Aufruf |
   |---|---|
   | Claude Code | `lernblatt Datenbanken` (ohne `/`) |
   | Codex | `$lernblatt Datenbanken` |
   | Pi | `/skill:lernblatt Datenbanken` |
   | andere | „Nutze den Skill lernblatt für Datenbanken“ |

4. Prüf die Themenliste und gib sie frei. Danach baut der Agent das Lernblatt:
   `output/<Fach>/Lernblatt_<Fach>.html`.

Der Agent ändert dein Material nicht. Alle Skills und
Rollen liegen in `.agents/`. `AGENTS.md` erklärt jedem Agenten, wie er sie findet.

## Schriften installieren (freiwillig)

Chrome und Edge zeigen die Schriften ohne Installation. Für Firefox und für Lernblätter außerhalb
des Repos installierst du sie einmal, ohne Adminrechte:

```bash
uv run scripts/schriften_installieren.py              # Windows, macOS, Linux
uv run scripts/schriften_installieren.py --entfernen
```

## Ohne Agent

```bash
uv sync
uv run lernblatt --help
uv run lernblatt selftest
```

Lege das Kursmaterial unter `Kurse/<Fach>/{Vorlesung,Uebungen,Klausuren}/` ab.
Danach:

```bash
uv run lernblatt extract "<Fach>"
uv run lernblatt annots "<Fach>"
uv run lernblatt graph "<Fach>" --init
```

## Dokumentation

- [`AGENTS.md`](AGENTS.md): Struktur, Befehle, Regeln und Zusammenarbeit.
- [`Kurse/README.md`](Kurse/README.md): Layout der Kursdaten.
- [`.agents/`](.agents/): Skills und Rollen für Agenten.
- [`Beispiel/`](Beispiel/): Folien und fertiges Lernblatt. Öffne `Lernblatt_Rechnerarchitektur.html`.
  Die Erklärung steht in [`Beispiel/docs/README.md`](Beispiel/docs/README.md).
- [`docs/`](docs/): Stil, Markierungen, Bildzuschnitt und Skill-Design.

Kursmaterial ist urheberrechtlich geschützt und kommt nie ins Repo.
