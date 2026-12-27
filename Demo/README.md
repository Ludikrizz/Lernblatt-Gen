# Demo

Baut live aus 5 Folien ein Lernblatt, in unter 5 Minuten. Die Demo ist vom normalen Ablauf getrennt und
schreibt nur in diesen Ordner. Sie läuft direkt nach dem Clone, ohne eigenes Material.

## Welche Folien

| Fall | Folien |
|---|---|
| Nach einem Clone | 5 erfundene Folien zum Thema Agenten: [Folien_erfunden.pdf](Folien_erfunden.pdf) |
| 2 MAS-Decks liegen in `Kurse/MAS/Vorlesung/` | 5 echte Folien daraus |
| Du schreibst `demo mit erfundenen Folien` | immer die erfundenen |

Die echten Folien sind urheberrechtlich geschützt und deshalb nicht im Git. Für andere eigene Folien änderst
du oben in `demo.py` die Liste `FOLIEN`.

## Vorführen

1. Starte deinen Agenten im Projektordner in einer neuen Sitzung. In Claude Code verhindert
   `claude --permission-mode auto` Rückfragen während der Demo.
2. Schreib `demo`.
3. Der Agent öffnet erst die Folien mit den Markierungen und am Ende das fertige Blatt.

## Was man sieht

Die Titel sind die der echten Folien. Die erfundenen zeigen dieselben 5 Fälle.
Bei den echten Folien setzt `demo.py` den gelben Marker in der Kopie der Demo, die Originale bleiben
unverändert.

Zum Vergleichen: Die Folien des letzten Laufs liegen unter `Demo/Kurse/Agenten/Vorlesung/Agenten.pdf`, das
Blatt dazu unter `Demo/output/Agenten/Lernblatt_Agenten.html`.

| Folie | Markierung | Im Blatt |
|---|---|---|
| Was ist ein Agent? | Kasten und Notiz „Definition aus dem Internet“ | Folientext, dazu eine Definition aus der Websuche mit Quelle |
| Typische Elemente eines MAS | Kasten um eine Grafik | die Grafik als Bild |
| §1 Allgemeine Begriffe | Kasten | Definition und Beispiele |
| Reaktive Agenten | Kasten und **gelber Marker** auf „Neuronale Netze“ | Text mit Code, dazu eine Erklärung aus der Websuche |
| Problem: Parallelität und Nebenläufigkeit | 2 Kästen und Notiz „nebeneinander“ | Text neben dem Zeitdiagramm |

2 Subagenten suchen gleichzeitig die Erklärungen im Internet, ein dritter prüft das fertige Blatt. Dazwischen schreibt der
Agent die Themenliste und das Build-Skript. Testläufe mit Claude Code dauerten 1:20 bis 2:50 Minuten, je nach Websuche.

## Wenn etwas schiefgeht

Das Blatt des letzten Laufs bleibt als Reserve liegen:
`Demo/output/Agenten_zuletzt/Lernblatt_Agenten.html`. Lauf die Demo deshalb vorher einmal durch.
Ein neuer Aufruf von `demo` fängt immer von vorn an.

## Dateien

```text
Demo/
  demo.py            Befehle start, bau, zeigen
  Folien_erfunden.pdf  die erfundenen Folien mit Markierungen
  folien.py          erzeugt diese PDF neu, nur nach einer Änderung nötig
  Kurse/Agenten/     Folien und Arbeitsdaten der Demo, nicht im Git
  output/Agenten/    fertiges Blatt, nicht im Git
```

Die Anleitung für den Agenten ist `.agents/skills/lernblatt-demo/SKILL.md`.
