"""Das Referenzbeispiel in Beispiel/ baut ohne Meldung und zeigt jeden Baustein."""

import re
import sys
from pathlib import Path

import pytest

from lernblatt.cli import main
from lernblatt.sheet.html import LernblattHTML

HIER = Path(__file__).resolve().parents[1] / "Beispiel"
sys.path.insert(0, str(HIER / "skripte"))
import erzeugen  # noqa: E402

MELDUNG = re.compile(
    r"^\s*(FEHLT|DOPPELT|EIGENTEXT|GEÄNDERT|VERSCHOBEN|SCHNITT|GEKÜRZT|OFFEN|BREIT|KLEIN|LEER|NEBEN)\b",
    re.M,
)


@pytest.fixture(scope="module")
def blaetter(tmp_path_factory):
    return erzeugen.baue_kurs(tmp_path_factory.mktemp("beispiel"))


@pytest.mark.parametrize("profil", ["kurz", "standard", "ausfuehrlich"])
def test_the_example_passes_its_own_check(blaetter, profil, capsys, monkeypatch):
    html = blaetter[profil]
    monkeypatch.setenv("LERNBLATT_ROOT", str(html.parents[2]))
    assert main(["check", str(html)]) == 0
    aus = capsys.readouterr().out
    assert "0 Texte stehen nicht so auf den Folien" in aus
    assert not MELDUNG.search(aus), aus


def test_the_wrong_ways_in_the_guide_are_reported(blaetter, capsys, monkeypatch):
    html = blaetter["standard"]
    monkeypatch.setenv("LERNBLATT_ROOT", str(html.parents[2]))
    gut = html.read_text(encoding="utf-8")
    falsch = html.with_name("Lernblatt_Rechnerarchitektur_falsch.html")
    for alt, neu in (
        ("Je <b>näher am Prozessor</b>", "Caches sind wichtig, weil sie Zeit sparen. Je näher"),
        ("Das gesuchte Datum liegt <b>im Cache</b>", "Datum wurde im Cache gefunden"),
    ):
        assert alt in gut
        falsch.write_text(gut.replace(alt, neu), encoding="utf-8")
        main(["check", str(falsch)])
        assert "EIGENTEXT" in capsys.readouterr().out


def test_every_building_block_is_shown_or_listed_as_rare():
    bau = (HIER / "skripte" / "build_lernblatt.py").read_text(encoding="utf-8")
    selten = (HIER / "docs" / "README.md").read_text(encoding="utf-8").split("## Selten")[1]
    intern = {"html", "save", "woerter"}
    for name in vars(LernblattHTML).keys() - intern:
        if not name.startswith("_"):
            assert f"lb.{name}(" in bau or f"{name}(" in selten, name


def test_the_guide_names_only_files_that_exist():
    text = (HIER / "docs" / "README.md").read_text(encoding="utf-8")
    namen = re.findall(r"`Beispiel/([\w/-]+\.\w+)`", text)
    assert len(namen) >= 9
    for name in namen:
        assert (HIER / name).is_file(), name


def test_the_shown_sheet_is_the_current_build_with_its_images(blaetter):
    for profil in ("standard", "kurz"):
        html = blaetter[profil].read_text(encoding="utf-8")
        assert (HIER / blaetter[profil].name).read_text(encoding="utf-8") == html, (
            "Neu erzeugen: uv run python Beispiel/skripte/erzeugen.py"
        )
        assert "base64" not in html
        for datei in re.findall(r'src="([^"]+)"|url\(([^)]+)\)', html):
            assert (HIER / "".join(datei)).is_file(), datei
