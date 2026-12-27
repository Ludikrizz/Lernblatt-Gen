"""Das Budget nimmt nur ein eigenes Blatt als Referenz, kein erzeugtes."""

import pymupdf
import pytest

from lernblatt.analysis.graph import budget
from lernblatt.paths import kursordner


def _pdf(pfad, seiten):
    pfad.parent.mkdir(parents=True, exist_ok=True)
    with pymupdf.open() as doc:
        for _ in range(seiten):
            doc.new_page()
        doc.save(pfad)


@pytest.mark.parametrize(
    "ort, seiten", [("", 8), ("Vorlesung/alt/", 8), ("output/", 3), ("work/build/", 3)]
)
def test_reference_sheet_comes_from_the_user_not_from_output(tmp_path, monkeypatch, ort, seiten):
    monkeypatch.setenv("LERNBLATT_ROOT", str(tmp_path))
    assert kursordner("Probe").endswith("/Kurse/Probe")
    _pdf(tmp_path / f"Kurse/Probe/{ort}Lernblatt_Probe.pdf", 8)
    assert budget("Probe", 30)[0] == seiten
