---
name: lernblatt
description: >-
  Startpunkt für alles: macht aus einem Ordner mit Kursmaterial (Folien, Übungen,
  Klausuren) ein fertiges HTML-Lernblatt. Richtet das Projekt ein, sortiert das Material
  nach data/<Fach>/ und führt durch Themenanalyse, Freigabe, Ergänzung, Bau und Prüfung.
  Setzt ein angefangenes Fach an der richtigen Stelle fort. Nutze diesen Skill immer, wenn
  der Nutzer einen Ordner oder Pfad mit Kursmaterial nennt, ein Lernblatt für ein neues
  Fach will, neues Material zu einem Fach bringt oder nicht weiß, wie er anfangen soll.
---

# Lernblatt aus einem Ordner

Aufruf: Der Nutzer nennt einen Ordner und optional den Fachnamen, zum Beispiel
`C:/Uni/Datenbanken` oder `~/uni/db Datenbanken`. Fehlt der Ordner, frag danach. Nennt er nur
ein Fach, das unter `data/` schon liegt, mach bei Schritt 3 weiter.

Dieser Skill steuert nur den Ablauf. Die Regeln stehen in `AGENTS.md` und in den Skills der
einzelnen Stufen. Lies jeden davon erst, wenn seine Stufe beginnt. Alle Befehle laufen aus der
Projektwurzel, dem Ordner mit `AGENTS.md`.

## 1. Einrichten

```bash
uv sync
uv run lernblatt --help
```

Fehlt `uv`, nenn dem Nutzer den Installationsbefehl von https://docs.astral.sh/uv/ und
installiere es erst nach seinem Ja. Tesseract ist optional und hält den Start nicht auf.

## 2. Material übernehmen

1. Der Fachname ist der Name des Ordners, außer der Nutzer nennt einen anderen.
2. Liste alle Dateien des Ordners samt Unterordnern auf.
3. **Kopiere** sie nach `data/<Fach>/sources/`. Verschiebe, ändere und lösche nichts im Ordner
   des Nutzers.

| Ziel | Was dort hingehört |
|---|---|
| `slides/` | Vorlesungsfolien, Skripte, Gastvorträge |
| `exercises/` | Übungsblätter, Lösungen, Notebooks und ihre Datensätze |
| `exams/` | Altklausuren, Probeklausuren, Themenlisten und Zusammenfassungen zur Klausur |

- Entscheide nach Unterordner und Dateiname. Reicht das nicht, sieh dir die erste Seite an.
  Bleibt es unklar, sammle die Fälle und frag einmal.
- Nummeriere Folien in Kursreihenfolge (`01_…`, `02_…`), wenn ihre Namen keine Reihenfolge
  haben. Trennt der Ordner gleiche Dateinamen nur über Unterordner, mach sie eindeutig.
- Entpacke ZIP-Dateien zuerst nach `scratch/`.
- Die Pipeline liest nur PDFs. Bitte den Nutzer, PowerPoint- und Word-Dateien als PDF zu
  exportieren. Notebooks und Textdateien liest du in der Themenanalyse direkt.
- Eigene alte Lernblätter sind nur Stil-Referenz. Leg sie direkt unter `sources/` ab, nicht in
  einen der 3 Ordner.
- Gibt es das Fach schon, kopiere nur neue und geänderte Dateien. Behalte vorhandene Namen.

Nenn dem Nutzer danach die Zahl der Dateien je Ordner und alles, was du ausgelassen hast.

Liegt das Material noch in Moodle oder OLAT, nutze `.agents/skills/moodle-kurs-material/SKILL.md`.

## 3. Stand bestimmen

Nimm die erste Zeile, die zutrifft:

| Stand unter `data/<Fach>/` | Weiter mit |
|---|---|
| kein PDF unter `sources/` | Schritt 2 |
| keine `work/planning/themenliste.md` oder neues Material | Schritt 4 |
| Themenliste ohne erteilte Freigabe | Freigabe in Schritt 4 |
| Freigabe da, kein HTML unter `output/` | Schritt 5 |
| HTML mit offenem `<mark>` | Korrekturen nach `docs/html-style-guide.md` |
| fertiges HTML | frag, was der Nutzer ändern will |

## 4. Themenanalyse und Freigabe

Folge `.agents/skills/themen-analyse/SKILL.md`. Leg dem Nutzer die Themenliste mit den offenen
Fragen vor und **halt an**. Bau nichts, bevor er sie freigibt. Trag die Freigabe in die
Themenliste ein.

## 5. Ergänzen, bauen, prüfen

1. Verlangt ein gelber Textmarker oder eine Notiz mehr als den Folientext, folge
   `.agents/skills/lernblatt-erweiterung/SKILL.md`. Sonst entfällt dieser Punkt.
2. Folge `.agents/skills/lernblatt-generator/SKILL.md`. Ohne andere Ansage baust du `standard`.
3. Lass das Blatt von einem Subagenten mit der Rolle `.agents/agents/lernblatt-reviewer.md`
   prüfen, der es nicht gebaut hat. Kann deine Umgebung
   keine Subagenten starten, prüf es selbst in einem eigenen Durchgang gegen die Folien und sag
   das dem Nutzer.

## 6. Übergeben

Nenn den Pfad der HTML-Datei, die übrigen Meldungen von `lernblatt check` mit Grund und die
offenen Punkte. Sag dazu, dass Änderungswünsche als `<mark>…</mark>` direkt in die HTML-Datei
gehören und derselbe Aufruf sie einarbeitet.
