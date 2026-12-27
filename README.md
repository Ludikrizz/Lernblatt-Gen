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

2. Ruf den Skill `lernblatt` mit dem Ordner deines Kursmaterials auf:

   | Agent | Aufruf |
   |---|---|
   | Claude Code | `lernblatt C:/Uni/Datenbanken` (ohne `/`) |
   | Codex | `$lernblatt C:/Uni/Datenbanken` |
   | Pi | `/skill:lernblatt C:/Uni/Datenbanken` |
   | andere | „Nutze den Skill lernblatt für C:/Uni/Datenbanken“ |

3. Prüf die Themenliste und gib sie frei. Danach baut der Agent das Lernblatt nach
   `data/<Fach>/output/`.

Der Agent kopiert dein Material und lässt den Ordner unverändert. Alle Skills und
Rollen liegen in `.agents/`. `AGENTS.md` erklärt jedem Agenten, wie er sie findet.

## Ohne Agent

```bash
uv sync
uv run lernblatt --help
uv run lernblatt selftest
```

Lege das Kursmaterial unter `data/<Fach>/sources/{slides,exercises,exams}/` ab.
Danach:

```bash
uv run lernblatt extract "<Fach>"
uv run lernblatt annots "<Fach>"
uv run lernblatt graph "<Fach>" --init
```

## Dokumentation

- [`AGENTS.md`](AGENTS.md): Struktur, Befehle, Regeln und Zusammenarbeit.
- [`data/README.md`](data/README.md): Layout der Kursdaten.
- [`.agents/`](.agents/): Skills und Rollen für Agenten.
- [`docs/`](docs/): Stil, Markierungen, Bildzuschnitt und Skill-Design.

Kursmaterial ist urheberrechtlich geschützt und kommt nie ins Repo.
