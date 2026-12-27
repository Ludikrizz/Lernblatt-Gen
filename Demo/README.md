# Demo

Baut live aus 5 echten Folien ein Lernblatt, in unter 5 Minuten. Die Demo ist vom normalen Ablauf
getrennt: Sie liest 2 Decks aus `Kurse/MAS/Vorlesung/` und schreibt nur in diesen Ordner.

## Vorführen

1. Starte deinen Agenten im Projektordner in einer neuen Sitzung. In Claude Code verhindert
   `claude --permission-mode auto` Rückfragen während der Demo.
2. Schreib `demo`.
3. Der Agent öffnet erst die Folien mit den Markierungen und am Ende das fertige Blatt.

## Was man sieht

| Folie | Markierung | Im Blatt |
|---|---|---|
| Was ist ein Agent? | Kasten und Notiz „Definition aus dem Internet“ | Folientext, dazu eine Definition aus der Websuche mit Quelle |
| Typische Elemente eines MAS | Kasten um eine Grafik | die Grafik als Bild |
| §1 Allgemeine Begriffe | Kasten | Definition und Beispiele |
| Reaktive Agenten | Kasten | Text mit Code |
| Problem: Parallelität und Nebenläufigkeit | 2 Kästen und Notiz „nebeneinander“ | Text neben dem Zeitdiagramm |

Ein Subagent sucht die Definition im Internet, ein zweiter prüft das fertige Blatt. Dazwischen schreibt der
Agent die Themenliste und das Build-Skript. In 5 Testläufen mit Claude Code dauerte alles 1:20 bis 1:45 Minuten.

## Wenn etwas schiefgeht

Das Blatt des letzten Laufs bleibt als Reserve liegen:
`Demo/output/Agenten_zuletzt/Lernblatt_Agenten.html`. Lauf die Demo deshalb vorher einmal durch.
Ein neuer Aufruf von `demo` fängt immer von vorn an.

## Dateien

```text
Demo/
  demo.py            Befehle start, bau, zeigen. Die Folien stehen oben in FOLIEN
  Kurse/Agenten/     Folien und Arbeitsdaten der Demo, nicht im Git
  output/Agenten/    fertiges Blatt, nicht im Git
```

Die Anleitung für den Agenten ist `.agents/skills/lernblatt-demo/SKILL.md`. Die Folien sind
urheberrechtlich geschützt. Wer das Repo neu klont, braucht deshalb die 2 Decks in
`Kurse/MAS/Vorlesung/` oder trägt oben in `demo.py` eigene Folien ein.
