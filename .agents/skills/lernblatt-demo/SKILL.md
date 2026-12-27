---
name: lernblatt-demo
description: >-
  Live-Demo in unter 5 Minuten: baut aus 5 echten Folien mit Markierungen ein fertiges
  Lernblatt, mit Websuche und Prüfung durch Subagenten. Läuft ganz im Ordner Demo/ und ändert
  nichts an Kurse/ und output/. Nutze diesen Skill nur, wenn der Nutzer ausdrücklich die Demo
  will, zum Beispiel „demo“, „lernblatt-demo“ oder „zeig die Demo“. Für ein echtes Fach ist
  `lernblatt` der Start.
---

# Demo: ein Lernblatt in unter 5 Minuten

Der Nutzer führt die Demo live vor. Ziel sind **höchstens 5 Minuten**, also arbeite zügig und
nutze die Schritte genau so.

- **Lies nur** diesen Skill und `Beispiel/skripte/build_lernblatt.py`. Die Leselisten in `AGENTS.md`
  und die anderen Skills gelten hier nicht, alles Nötige steht unten.
- **Frag nichts und halt nicht an.** Der Aufruf der Demo ist die Freigabe der Themenliste.
- **Schreib nur unter `Demo/`.** `Kurse/` und `output/` des Projekts bleiben unberührt.
- **Bau das Blatt neu.** Sieh nicht in `Demo/output/Agenten_zuletzt/`, das ist nur die Reserve.
- Sag vor jedem Schritt in einem kurzen Satz, was gerade passiert. Das Publikum liest mit.

## 1. Vorbereiten

Führe in einer Nachricht gleichzeitig aus:

```bash
uv run python Demo/demo.py start
```

und lies `Beispiel/skripte/build_lernblatt.py`. Der Befehl schneidet 5 Folien aus, öffnet sie im
Browser, liest die Markierungen und rendert die markierten Grafiken. Seine Ausgabe enthält alles für
die nächsten Schritte: Ein Kasten endet dort, wo sein Text in der Ausgabe endet. Öffne keine
Extrakte, Folien oder Bilder zusätzlich.

Will der Nutzer keinen Browser, häng `--still` an und lass den Befehl in Schritt 5 weg.

## 2. Websuche starten

Verlangt eine Notiz mehr als den Folientext (`explain`), starte dafür einen **Subagenten im Hintergrund**
und mach sofort mit Schritt 3 weiter. Kannst du keine Subagenten starten, such selbst. Auftrag:

> Beantworte diese Notiz eines Studenten per Websuche: „<Wortlaut>“. Thema der Folie: <Titel>.
> Höchstens 2 Suchen und 2 Seitenabrufe. Nimm eine wissenschaftliche Quelle oder ein Lehrbuch. Antworte
> nur mit: 1 bis 2 deutschen Sätzen eng am Wortlaut der Quelle, der URL und dem ganzen belegenden Satz im
> Original. Lies und schreib keine Dateien.

## 3. Themenliste und Build-Skript schreiben

Schreib zuerst `Demo/Kurse/Agenten/work/planning/themenliste.md`, mit dem Schreibwerkzeug und nicht über
die Shell, damit das Publikum den Inhalt sieht. Ohne diese Datei bricht `bau` ab. Eine Zeile je Folie:

```markdown
# Themenliste Agenten

| Folie | Markierung | Im Blatt |
|---|---|---|
| p1 Was ist ein Agent? | Kasten, Notiz „Definition aus dem Internet“ | Folientext und Definition aus der Websuche |
```

Schreib `Demo/Kurse/Agenten/work/build/build_lernblatt.py` nach dem Muster des Beispiels, mit
`baue("Agenten", inhalt, sys.argv[1:])`. Die Regeln:

| Auf der Folie | Im Blatt |
|---|---|
| Kapitel aus der Ausgabe von `start` | `h_deck`, genau einmal je Kapitel |
| Titel der Folie | `h_topic` mit dem Wortlaut |
| Kasten mit Text | Text vollständig und wörtlich mit `para`, `bullet`, `sublabel`. Kein eigener Satz |
| Definition | `glossar("Software-Agent", "Ein Software-Agent ist …")`, der ganze Satz im Wortlaut |
| Beispiel | `with lb.beispiel():` ohne Titel, das Label steht schon am Kasten |
| Code, Funktion | `<code>…</code>` im Text |
| Kasten mit Grafik | `pic("Agenten-<Seite>.png", anteil=…)`, `anteil` aus der Ausgabe von `start`, aber höchstens 0.7 |
| Grafik unter 55 % Breite | `with lb.neben("Agenten-<Seite>.png", anteil):` neben den Text der Folie |
| Notiz zur Anordnung | so anordnen und `lb.auftrag("Agenten p<Seite> <Kennung>")` |
| Notiz mit Erklärung | `with lb.ergaenzt("<Begriff>"):` mit dem Text des Subagenten, danach `auftrag()` |

Setz Schlüsselwörter und Labels vor einem Doppelpunkt mit `<b>` fett, nie ganze Sätze.

Warte erst jetzt auf den Subagenten. Schreib seinen Text ins Skript und Begriff, URL und Zitat nach
`Demo/Kurse/Agenten/work/analyses/erweiterungen_quellen.md`.

## 4. Bauen und prüfen

```bash
uv run python Demo/demo.py bau
```

Fehlt laut Meldung nur das Label „Beispiele:“ oder eine Grafik, deren Kasten nur Text enthält, ruf
`lb.weggelassen("Agenten p<Seite> <Kennung>", grund)` auf. Behebe jede andere Meldung, die einen Fehler zeigt, und bau noch einmal. Seitenumbrüche und Bildgrößen ohne
Meldung bleiben, wie sie sind.

Sieh dir danach die PNGs an, die der Befehl nennt, und starte gleichzeitig einen zweiten Subagenten,
der nicht gebaut hat:

> Vergleich `Demo/Kurse/Agenten/work/build/build_lernblatt.py` mit den Markierungen in
> `Demo/Kurse/Agenten/work/cache/markierungen.md`. Text in `ergaenzt()` vergleichst du mit
> `Demo/Kurse/Agenten/work/analyses/erweiterungen_quellen.md`. Melde nur fehlenden, geänderten oder
> erfundenen Text und nicht erledigte Notizen, höchstens 5 Zeilen. Lies nur diese 3 Dateien und ändere nichts.

Setz einen echten Fund um und bau noch einmal.

## 5. Zeigen

```bash
uv run python Demo/demo.py zeigen
```

Öffnet das Blatt im Browser und nennt die Laufzeit. Schreib zum Schluss höchstens 5 kurze Zeilen: Zahl
der Folien und Markierungen, was aus den Notizen wurde, Ergebnis der Prüfung, Pfad des Blatts, Laufzeit.
