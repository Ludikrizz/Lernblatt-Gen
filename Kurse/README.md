# `Kurse/`: Kursdaten pro Fach

Jedes Fach hat einen eigenen Ordner `Kurse/<Fach>/`. Git ignoriert alles
hier außer dieser Datei und dem leeren `Beispielkurs/`, weil Kursmaterial urheberrechtlich
geschützt ist.

**Neues Fach:** Kopiere `Beispielkurs/`, gib der Kopie den Namen deines Fachs und leg deine PDFs
in die 3 Ordner. `work/` und `output/` entstehen von selbst.

```text
Kurse/<Fach>/
  Vorlesung/               Vorlesungsfolien (Präfix VL)
  Uebungen/                Übungen und Lösungen (Präfix UE)
  Klausuren/               Alt- und Probeklausuren (Präfix KL), optional
  Syllabus.txt             Kursüberblick, optional
  work/                    Arbeitsdaten der Pipeline
    planning/              manuell gepflegt und freigegeben
      terms.txt            Suchbegriffe für den Themengraphen
      themenliste.md       freigegebene Themen
    analyses/              dauerhafte Auswertungen
      material.md          Quellenlage und Materialprüfung, optional
      themen.md            verdichtete Themenstruktur, optional
      aufgaben.md          Übungs- und Klausuraufgaben
      markierungen.md      dauerhafte Auswertung der PDF-Markierungen
      erweiterungen_quellen.md
    build/                 reproduzierbare Generatorquellen
      build_lernblatt.py
      chapters/            Kapitelquellen des Lernblatts
    cache/                 vollständig wegwerfbar
      text/                PDF-Extrakte (lernblatt extract)
      regions/             privater Seitenindex je PDF (lernblatt extract)
      auftraege.json       Einbauort je Textmarker und Notiz (Build)
      spur.json            markiertes Wort -> Abschnitt und Bild (lernblatt check)
      crops/               private Nachweise je Folien-Crop (lernblatt crop)
      slide_titles.txt     Folientitel (lernblatt extract)
      markierungen.md      PDF-Markierungen (lernblatt annots)
      graph.md             Themengraph und Budget (lernblatt graph)
      review/              temporäre Render- und Sichtprüfungen
  output/                  fertige Lernmaterialien
    bilder/                Folien-Crops, relativ verlinkt
```

## Regeln

1. Lege Kursmaterial unter `Vorlesung/`, `Uebungen/` und `Klausuren/` ab. Agenten ändern es nicht.
2. Speichere Nutzerfreigaben und manuelle Suchbegriffe unter `work/planning/`.
3. Speichere dauerhafte Befunde und Aufgabeninventare unter `work/analyses/`.
4. Speichere ausführbare Generatorquellen unter `work/build/`.
5. Speichere nur reproduzierbare Zwischenstände unter `work/cache/`.

Fertige Lernblätter liegen unter `output/`, nie unter `work/`.

Liegen im Fachordner nur PDFs ohne diese Unterordner, gelten sie als Folien. Das
hilft bei einem laufenden Kurs, dessen Material noch nicht sortiert ist.

`LERNBLATT_ROOT` setzt eine andere Projektwurzel. Die Kursdaten liegen dann unter
`$LERNBLATT_ROOT/Kurse/<Fach>/`.
