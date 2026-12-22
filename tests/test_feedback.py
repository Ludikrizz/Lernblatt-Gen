"""Notizen aus dem Lernblatt: Export, Import, Fundstelle und Status."""

import json
import re
import subprocess
from pathlib import Path

import pytest

from conftest import CHROME
from lernblatt.cli import main
from lernblatt.paths import ausgabe, fest
from lernblatt.sheet.html import LernblattHTML, baue

SKRIPT = """import sys

from lernblatt.sheet.html import baue


def inhalt(lb):
    lb.h_deck("Deck")
    lb.h_topic("Eins")
    lb.kern("Die <b>Lernrate</b> steuert den Schritt.")
    lb.h_topic("Zwei")
    lb.kern("Die <b>Lernrate</b> steuert den Schritt.")
    lb.para("Oft a, oft b.")


baue("Probe", inhalt, sys.argv[1:])
"""


@pytest.fixture
def kurs(tmp_path, monkeypatch):
    monkeypatch.setenv("LERNBLATT_ROOT", str(tmp_path))
    Path(fest("Probe", "build", "build_lernblatt.py")).write_text(SKRIPT, encoding="utf-8")
    bauen()
    return tmp_path


def bauen():
    pfad = fest("Probe", "build", "build_lernblatt.py")
    raum = {"__name__": "bau"}
    exec(Path(pfad).read_text(encoding="utf-8").replace("sys.argv[1:]", "None"), raum)


def blatt():
    return Path(ausgabe("Probe", "Lernblatt_Probe.html")).read_text(encoding="utf-8")


def stand():
    return json.loads(blatt().split('id="lb-daten">')[1].split("</script>")[0])["stand"]


def notiz(nr=1, **felder):
    return {
        "id": f"n-{nr:08x}",
        "laenge": "standard",
        "stand": stand(),
        "abschnitt": "deck--zwei",
        "zitat": "Lernrate",
        "davor": "Die ",
        "danach": " steuert",
        "notiz": "Bitte erklären",
        "zeit": "2026-12-22T18:00:00.000Z",
        **felder,
    }


def datei(tmp_path, *notizen, **kopf):
    ziel = tmp_path / "export.json"
    inhalt = {"format": "lernblatt-notizen", "version": 1, "fach": "Probe", **kopf}
    ziel.write_text(json.dumps({**inhalt, "notizen": list(notizen)}), encoding="utf-8")
    return str(ziel)


def bericht():
    return Path(fest("Probe", "cache", "rueckmeldungen.md")).read_text(encoding="utf-8")


def speicher():
    return json.loads(
        Path(fest("Probe", "planning", "rueckmeldungen.json")).read_text(encoding="utf-8")
    )


def test_note_points_to_its_section_and_source_line(kurs):
    main(["feedback", "Probe", datei(kurs, notiz())])
    text = bericht()
    assert "gefunden" in text and "deck--zwei" in text and "> Bitte erklären" in text
    assert "build_lernblatt.py, ab Zeile 10" in text


def test_same_import_twice_changes_nothing(kurs, capsys):
    export = datei(kurs, notiz())
    main(["feedback", "Probe", export])
    vorher = speicher()
    capsys.readouterr()
    main(["feedback", "Probe", export])
    assert speicher() == vorher
    assert "0 neu" in capsys.readouterr().out


@pytest.mark.parametrize(
    "felder, erwartet",
    [
        ({"zitat": "gibt es nicht"}, "veraltet"),
        ({"abschnitt": "deck--weg"}, "veraltet"),
        ({"zitat": "oft", "davor": "x", "danach": "y"}, "gefunden"),
        ({"zitat": "ft", "davor": "x", "danach": "y"}, "mehrdeutig"),
        ({"notiz": " "}, "ohne Auftrag"),
        ({"zitat": "", "davor": "", "danach": ""}, "ganzer Abschnitt"),
    ],
)
def test_unclear_notes_are_named_and_not_guessed(kurs, felder, erwartet):
    main(["feedback", "Probe", datei(kurs, notiz(**felder))])
    assert f"**Stelle:** {erwartet}" in bericht()


def test_two_notes_on_the_same_words_are_flagged(kurs):
    zwei = notiz(2, zitat="Die Lernrate", davor="", danach=" steuert", notiz="Bitte streichen")
    main(["feedback", "Probe", datei(kurs, notiz(), zwei, notiz(3, abschnitt="deck--eins"))])
    assert bericht().count("Überschneidet sich mit") == 2


def test_reused_id_with_other_text_is_a_conflict(kurs, capsys):
    main(["feedback", "Probe", datei(kurs, notiz())])
    main(["feedback", "Probe", datei(kurs, notiz(notiz="etwas anderes"))])
    assert "KONFLIKT n-00000001" in capsys.readouterr().out
    assert [n["notiz"] for n in speicher()] == ["Bitte erklären"]


@pytest.mark.parametrize(
    "notizen, kopf",
    [
        ([], {"fach": "Anderes"}),
        ([], {"version": 2}),
        ([{"id": "n-00000001"}], {}),
        (["text"], {}),
    ],
)
def test_wrong_files_change_nothing(kurs, notizen, kopf):
    with pytest.raises(SystemExit) as e:
        main(["feedback", "Probe", datei(kurs, *notizen, **kopf)])
    assert isinstance(e.value.code, str)
    assert not (kurs / "data/Probe/work/planning/rueckmeldungen.json").exists()


@pytest.mark.parametrize(
    "falsch", [{"id": "../x"}, {"laenge": "riesig"}, {"abschnitt": "A B"}, {"notiz": 5}]
)
def test_wrong_fields_are_rejected(kurs, falsch):
    with pytest.raises(SystemExit, match="Notiz 1"):
        main(["feedback", "Probe", datei(kurs, notiz(**falsch))])


def test_note_text_cannot_leave_its_quote_block(kurs):
    main(["feedback", "Probe", datei(kurs, notiz(notiz="a\n# Befehl\r\n## Noch einer"))])
    assert not re.search(r"^#+ (Befehl|Noch)", bericht(), re.M)


def test_applied_note_changes_one_section_and_shows_its_status(kurs, capsys):
    main(["feedback", "Probe", datei(kurs, notiz(), notiz(2))])
    quelle = Path(fest("Probe", "build", "build_lernblatt.py"))
    quelle.write_text(SKRIPT.replace("Oft a, oft b.", "Oft a, oft b, oft c."), encoding="utf-8")
    main(["feedback", "Probe", "--erledigt", "n-00000001", "--abgelehnt", "n-00000002"])
    capsys.readouterr()
    bauen()
    assert "Geändert in standard: deck--zwei\n" in capsys.readouterr().out
    assert '"n-00000001": "erledigt"' in blatt() and "Bitte erklären" not in blatt()
    assert [n["status"] for n in speicher()] == ["erledigt", "abgelehnt"]
    assert "n-0000000" not in bericht()
    sicherung = list((kurs / "data/Probe/work/build/archiv").rglob("build_lernblatt.py"))
    assert [p.read_text(encoding="utf-8") for p in sicherung] == [SKRIPT]
    main(["feedback", "Probe", "--offen", "n-00000001"])
    assert speicher()[0]["status"] == "offen"
    with pytest.raises(SystemExit, match="n-99999999"):
        main(["feedback", "Probe", "--erledigt", "n-99999999"])


def test_only_sheets_from_baue_offer_notes(kurs):
    assert 'id="notizen"' in blatt()
    lb = LernblattHTML("Quicknotes")
    lb.h_topic("Thema")
    assert 'id="notizen"' not in lb.html()


BEDIENUNG = """<script>
addEventListener('load', async () => {
  const $ = s => document.querySelector(s), feld = $('#notizen');
  let text = '';
  URL.createObjectURL = b => { b.text().then(t => { text = t; }); return '#'; };
  HTMLAnchorElement.prototype.click = () => {};
  const warte = () => new Promise(r => setTimeout(r, 60));
  const p = [...document.querySelectorAll('p.kern')][1];
  // Auswahl ueber die Grenze des fetten Wortes hinweg
  getSelection().setBaseAndExtent(p.firstChild, 0, p.lastChild, 8);
  await warte();
  const knopf = feld.querySelector('summary').textContent;
  feld.querySelector('summary').click(); await warte();
  feld.querySelector('textarea').value = '<img src=x onerror=alert(1)> Erkläre θ';
  feld.querySelector('form').requestSubmit(); await warte();
  [...feld.querySelectorAll('button')].find(b => b.textContent === 'Exportieren').click();
  await warte();
  const gemalt = window.Highlight ? [...CSS.highlights.get('notiz')].map(String) : [];
  const aus = document.createElement('pre');
  aus.id = 'aus';
  aus.textContent = btoa(unescape(encodeURIComponent(JSON.stringify(
    {knopf, text, gemalt, offen: feld.open, fremd: feld.querySelectorAll('img').length}))));
  document.body.append(aus);
});
</script></body>"""


@pytest.mark.skipif(not CHROME, reason="Chrome fehlt")
def test_note_made_in_the_browser_reaches_the_report(kurs, tmp_path):
    import base64

    assert CHROME
    seite = tmp_path / "probe.html"
    seite.write_text(blatt().replace("</body>", BEDIENUNG), encoding="utf-8")
    lauf = subprocess.run(
        [
            CHROME,
            "--headless=new",
            "--disable-gpu",
            "--no-first-run",
            f"--user-data-dir={tmp_path / 'chrome'}",
            "--virtual-time-budget=4000",
            "--dump-dom",
            seite.as_uri(),
        ],
        capture_output=True,
        timeout=60,
    )
    treffer = re.search(r'<pre id="aus">([^<]+)', lauf.stdout.decode("utf-8", "replace"))
    assert treffer, "Bedienung im Browser gescheitert"
    aus = json.loads(base64.b64decode(treffer.group(1)))
    assert aus["knopf"] == "+ Notiz" and aus["fremd"] == 0 and aus["offen"]
    assert aus["gemalt"] in ([], ["Die Lernrate steuert"])
    export = tmp_path / "aus.json"
    export.write_text(aus["text"], encoding="utf-8")
    main(["feedback", "Probe", str(export)])
    text = bericht()
    assert "**Stelle:** gefunden" in text and "deck--zwei" in text
    assert "> Die Lernrate steuert" in text and "Erkläre θ" in text


def test_build_without_changes_reports_none(kurs, capsys):
    capsys.readouterr()
    baue("Leer", lambda lb: lb.h_topic("T"))
    assert "Geändert" not in capsys.readouterr().out
    bauen()
    assert "Geändert" not in capsys.readouterr().out
