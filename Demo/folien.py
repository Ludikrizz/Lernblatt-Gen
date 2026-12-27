"""Erzeugt Demo/Folien_erfunden.pdf neu. Nur nötig, wenn sich die erfundenen Folien ändern.

    uv run python Demo/folien.py

Der Text ist selbst geschrieben, deshalb darf die PDF ins Repo. Die Markierungen zeigen dieselben
Fälle wie die echten Folien. demo.py nimmt diese PDF, wenn die echten Decks fehlen.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "Beispiel/skripte"))
from erzeugen import Folien, _block, _kasten, _notiz, _pfeil  # noqa: E402

ZIEL = Path(__file__).with_name("Folien_erfunden.pdf")


def _phasen(seite, y, titel, phasen):
    """Zeitleiste: je Phase (Name, Beginn, Breite, Zeile) ein Kasten."""
    seite.insert_text((420, y), titel, fontsize=13)
    for name, x, breite, zeile in phasen:
        oben = y + 8 + zeile * 26
        _block(seite, (420 + x, oben, 420 + x + breite, oben + 22), name)


def erzeuge():
    f = Folien("Vorlesung Agenten (erfunden)", "D")
    s = f.neu(
        "Was ist ein Agent?",
        [
            "Programm, das Aufgaben selbstständig erledigt",
            "nimmt seine Umgebung wahr und reagiert auf sie",
            "arbeitet oft mit anderen Agenten zusammen",
            "Beispiel: Saugroboter in einer Wohnung",
        ],
    )
    _kasten(s, (28, 70, 440, 185))
    _notiz(
        s, (60, 230, 330, 290), "Definition aus dem Internet erklären, nicht nur für LLM-Agenten"
    )

    s = f.neu("Agent und Umgebung")
    _block(s, (60, 105, 230, 325), "Agent", "entscheidet")
    _block(s, (490, 105, 660, 325), "Umgebung", "verändert sich")
    _pfeil(s, (490, 160), (230, 160))
    _pfeil(s, (230, 270), (490, 270))
    s.insert_text((290, 150), "Sensoren: Wahrnehmung", fontsize=13)
    s.insert_text((310, 290), "Aktoren: Handlung", fontsize=13)
    _kasten(s, (45, 90, 675, 340))

    s = f.neu(
        "Software-Agent",
        [
            "Ein Software-Agent ist ein Programm, das über längere Zeit ein Ziel verfolgt",
            "und dabei ohne ständige Steuerung durch einen Menschen handelt.",
            "Beispiele:",
            "    Preisvergleich für Flüge",
            "    Assistent für Termine",
            "    Gegner in einem Computerspiel",
        ],
    )
    _kasten(s, (28, 70, 640, 240))

    s = f.neu(
        "Reaktive Agenten",
        [
            "Reaktive Agenten handeln direkt nach ihrer Wahrnehmung.",
            "Ohne Gedächtnis:",
            "    Gleiche Wahrnehmung führt zu gleicher Handlung",
            "    Der Agent plant nicht voraus",
            "Umsetzung als Regel: WENN Hindernis DANN drehen",
            "oder z.B. Neuronale Netze",
        ],
    )
    _kasten(s, (28, 70, 520, 239))
    s.add_highlight_annot(s.search_for("Neuronale Netze")[0])

    s = f.neu(
        "Problem: Langsame Entscheidungen",
        [
            "Die Umgebung wartet nicht",
            "Entscheidungen brauchen Zeit",
            "Folge: Die Handlung kommt zu spät",
            "Lösung: Phasen überlappen",
        ],
    )
    _kasten(s, (28, 70, 330, 185))
    nacheinander = [("sehen", 0, 60, 0), ("denken", 60, 90, 1), ("handeln", 150, 70, 2)]
    ueberlappt = [("sehen", 0, 60, 0), ("denken", 30, 90, 1), ("handeln", 90, 70, 2)]
    _phasen(s, 95, "nacheinander", nacheinander)
    _phasen(s, 215, "überlappt", ueberlappt)
    _kasten(s, (408, 78, 655, 310))
    _notiz(s, (60, 240, 280, 280), "auf einer horizontalen Ebene nebeneinander")
    return f.doc


if __name__ == "__main__":
    with erzeuge() as deck:
        deck.save(ZIEL, garbage=3, deflate=True)
    print(ZIEL)
