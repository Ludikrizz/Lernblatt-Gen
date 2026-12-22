# docs/ — Design & Entscheidungen

Projekt: automatische Lernblatt-Generierung pro Studienfach aus Vorlesungsfolien,
Übungen und Klausuren, im Stil der eigenen Beispiel-Lernblätter.

- [style-guide.md](style-guide.md) — fachunabhängige **inhaltliche** Stil-Spez. Abschnitt 1
  ist die **Quellenregel**: nur Folientext, Zusätze nur auf Verlangen und per Websuche.
- [html-style-guide.md](html-style-guide.md) — **HTML-Layout** der Ausgabe (eine
  scrollbare Datei pro Fach, zentriert, A4-Marker, Druck-CSS) + Code-Snippets.
- [gestaltung.md](gestaltung.md) — **warum** die Lernblätter so aussehen: Lernprinzip,
  Beleg und Belegstärke je Gestaltungsregel.
- [skill-design.md](skill-design.md) — festgelegte Entscheidungen für die drei
  Skills `themen-analyse`, `lernblatt-erweiterung` und `lernblatt-generator`.
- `../.claude/skills/lernblatt-erweiterung/SKILL.md` — beantwortet
  gelbe Textmarker und Notizen mit belegten Ergänzungen aus dem Web.
- [bild-zuschnitt.md](bild-zuschnitt.md) — **welcher Ausschnitt ins Blatt kommt**.
  Text, der zur Grafik gehört, wird mitfotografiert statt abgeschrieben; fünf
  belegte Fehlschnitte und die zwei Prüfskripte dagegen.
- [markierungen.md](markierungen.md) — **Vertrag für eigene PDF-Markierungen**:
  Kasten = Inhalt übernehmen, Textmarker = Begriff erklären, Notiz = Anweisung
  befolgen, unmarkierte Folienseite = weglassen. Gilt für alle drei Skills.

Siehe auch `../CLAUDE.md` (Projekt-Überblick) und `../.claude/skills/` (Skills).
