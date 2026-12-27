"""Demo/demo.py baut mit einem erfundenen Kurs und schreibt nur in die eigene Wurzel."""

import sys
from pathlib import Path

import pytest

WURZEL = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(WURZEL / "Demo"), str(WURZEL / "Beispiel/skripte")]
import demo  # noqa: E402
import erzeugen  # noqa: E402

SKRIPT = """
import sys
from lernblatt.sheet.html import baue

def inhalt(lb):
    lb.h_topic("Speicherhierarchie")
    lb.pic("Agenten-1.png", anteil=0.7)

baue("Agenten", inhalt, sys.argv[1:])
"""


@pytest.fixture
def quelle(tmp_path, monkeypatch):
    kurs = erzeugen.lege_an(tmp_path / "echt")
    monkeypatch.setattr(demo, "WURZEL", tmp_path / "Demo")
    monkeypatch.setattr(demo, "QUELLE", kurs / "Vorlesung")
    monkeypatch.setattr(demo, "FOLIEN", [("04 Caches", "04_Caches.pdf", (3, 7))])
    monkeypatch.setattr(demo, "_oeffne", lambda pfad: pytest.fail(f"öffnet {pfad}"))
    monkeypatch.setattr(demo.druckbild, "chrome", lambda: None)
    return tmp_path / "echt"


def _dateien(ordner):
    return {p: p.read_bytes() for p in ordner.rglob("*") if p.is_file()}


def test_the_demo_builds_in_its_own_root_and_keeps_the_last_sheet(quelle, tmp_path, capsys):
    vorher = _dateien(quelle)
    demo.main(["start", "--still"])
    aus = capsys.readouterr().out
    assert "04 Caches\n  p1: Speicherhierarchie\n  p2: Schreibstrategien" in aus
    assert "Dirty Bit erklären" in aus, "Die Notiz der ausgeschnittenen Folie fehlt"

    skript = tmp_path / "Demo/Kurse/Agenten/work/build/build_lernblatt.py"
    skript.parent.mkdir(parents=True)
    skript.write_text(SKRIPT, encoding="utf-8")
    with pytest.raises(SystemExit, match="themenliste.md"):
        demo.main(["bau"])
    liste = tmp_path / "Demo/Kurse/Agenten/work/planning/themenliste.md"
    liste.parent.mkdir()
    liste.write_text("# Themenliste Agenten", encoding="utf-8")
    demo.main(["bau"])
    assert "Demo läuft seit" in capsys.readouterr().out
    assert (tmp_path / "Demo/output/Agenten/Lernblatt_Agenten.html").is_file()

    demo.main(["start", "--still"])
    assert (tmp_path / "Demo/output/Agenten_zuletzt/Lernblatt_Agenten.html").is_file()
    assert not (tmp_path / "Demo/output/Agenten/Lernblatt_Agenten.html").exists()
    assert not skript.exists()
    assert _dateien(quelle) == vorher
    assert {p.name for p in tmp_path.iterdir()} == {"Demo", "echt"}


def test_missing_slides_stop_the_demo_with_their_names(quelle, monkeypatch):
    monkeypatch.setattr(demo, "FOLIEN", [("X", "fehlt.pdf", (1,))])
    with pytest.raises(SystemExit, match="fehlt.pdf"):
        demo.main(["start", "--still"])
