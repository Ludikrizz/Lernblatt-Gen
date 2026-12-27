---
name: lernblatt
description: >-
  Startpunkt für alles: macht aus dem Kursmaterial unter Kurse/<Fach>/ (Vorlesung, Übungen,
  Klausuren) ein fertiges HTML-Lernblatt. Richtet das Projekt ein, prüft das Material und
  führt durch Themenanalyse, Freigabe, Ergänzung, Bau und Prüfung. Setzt ein angefangenes
  Fach an der richtigen Stelle fort. Nutze diesen Skill immer, wenn der Nutzer ein Fach
  nennt, ein Lernblatt für ein neues Fach will, neues Material zu einem Fach abgelegt hat
  oder nicht weiß, wie er anfangen soll.
---

# Lernblatt für ein Fach

Aufruf: Der Nutzer nennt einen Ordner unter `Kurse/`, zum Beispiel `lernblatt Datenbanken`. Fehlt
das Fach, zeig die Ordner unter `Kurse/` und frag. `Beispielkurs` ist nur die leere Vorlage.

Dieser Skill steuert nur den Ablauf. Die Regeln stehen in `AGENTS.md` und in den Skills der
einzelnen Stufen. Lies jeden davon erst, wenn seine Stufe beginnt. Nur `Beispiel/docs/README.md`
liest du sofort: Dort siehst du an einem Beispiel, was am Ende herauskommen soll. Alle Befehle laufen aus der
Projektwurzel, dem Ordner mit `AGENTS.md`.

## 1. Einrichten

```bash
uv sync
uv run lernblatt --help
```

Fehlt `uv`, nenn dem Nutzer den Installationsbefehl von https://docs.astral.sh/uv/ und
installiere es erst nach seinem Ja. Tesseract ist optional und hält den Start nicht auf.

## 2. Material prüfen

Der Nutzer legt sein Material selbst ab:

| Ordner unter `Kurse/<Fach>/` | Was dort hingehört |
|---|---|
| `Vorlesung/` | Vorlesungsfolien, Skripte, Gastvorträge |
| `Uebungen/` | Übungsblätter, Lösungen, Notebooks und ihre Datensätze |
| `Klausuren/` | Altklausuren, Probeklausuren, Themenlisten und Zusammenfassungen zur Klausur |

1. Gibt es das Fach noch nicht, kopiere `Kurse/Beispielkurs/` nach `Kurse/<Fach>/`. Bitte den
   Nutzer, seine Dateien dort abzulegen, und halt an. Das gilt auch, wenn er einen Ordner
   außerhalb des Projekts nennt.
2. Nenn dem Nutzer die Zahl der Dateien je Ordner. Ohne Folien geht es nicht weiter. Ohne
   Übungen oder Klausuren geht es weiter, sag das aber dazu.
3. Liegt eine Datei erkennbar im falschen Ordner, frag den Nutzer. Verschiebe, ändere und lösche
   nichts selbst.
4. Die Pipeline liest nur PDFs direkt in diesen 3 Ordnern, keine Unterordner. Bitte den Nutzer,
   PowerPoint- und Word-Dateien als PDF zu exportieren. Notebooks und Textdateien liest du in der
   Themenanalyse direkt.
5. Eigene alte Lernblätter sind nur Stil-Referenz. Sie gehören direkt in `Kurse/<Fach>/`.

## 3. Stand bestimmen

Nimm die erste Zeile, die zutrifft:

| Stand des Fachs | Weiter mit |
|---|---|
| kein PDF unter `Vorlesung/` | Schritt 2 |
| keine `work/planning/themenliste.md` oder neues Material | Schritt 4 |
| Themenliste ohne erteilte Freigabe | Freigabe in Schritt 4 |
| Freigabe da, kein HTML unter `output/<Fach>/` | Schritt 5 |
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
