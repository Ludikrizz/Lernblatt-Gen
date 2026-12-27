"""Live-Demo: baut aus 5 echten Folien ein Lernblatt. Ablauf: .agents/skills/lernblatt-demo/SKILL.md

    uv run python Demo/demo.py start     # Folien ausschneiden, Markierungen lesen, Bilder rendern
    uv run python Demo/demo.py bau       # Build-Skript ausführen, Blatt prüfen, Seiten als PNG
    uv run python Demo/demo.py zeigen    # fertiges Blatt im Browser öffnen

Demo/ ist eine eigene Wurzel mit Kurse/ und output/. Der Ordner Kurse/ des Projekts wird nur
gelesen. Fehlen dort die Decks aus FOLIEN, nimmt die Demo Folien_erfunden.pdf.
`start --erfunden` nimmt immer die erfundenen, `start --still` öffnet die Folien nicht.
"""

import os
import runpy
import shutil
import subprocess
import sys
import tempfile
import time
import webbrowser
from pathlib import Path

import pymupdf

from lernblatt.analysis import annotations
from lernblatt.cli import main as lernblatt
from lernblatt.sheet import druckbild

WURZEL = Path(__file__).resolve().parent
QUELLE = WURZEL.parent / "Kurse/MAS/Vorlesung"
FACH = "Agenten"
# Kapitel im Blatt, Deck und Seiten. Andere Folien: nur diese Liste ändern.
FOLIEN = [
    ("01b Agentenbegriff", "01b_agentenbegriff.pdf", (5, 10, 13)),
    ("02b Reaktive Agenten", "02b_reaktiveAgenten.pdf", (4, 6)),
]

ERFUNDEN = Path(__file__).with_name("Folien_erfunden.pdf")
KAPITEL_ERFUNDEN = [("01 Agentenbegriff", 3), ("02 Reaktive Agenten", 2)]
# Auf den echten Folien ist nichts gelb. Diesen Begriff markiert die Demo in ihrer Kopie,
# damit auch dort eine Erklärung per Websuche entsteht.
GELB = "Neuronale Netze"


def _kurs(*teile):
    return WURZEL.joinpath("Kurse", FACH, *teile)


def _blatt():
    return WURZEL / "output" / FACH / f"Lernblatt_{FACH}.html"


def _oeffne(pfad):
    """In Chrome, weil Firefox die verlinkten Schriften lokaler Dateien sperrt."""
    if programm := druckbild.chrome():
        subprocess.Popen([programm, pfad.as_uri()])
    else:
        webbrowser.open(pfad.as_uri())


def _zeit():
    start = _kurs("work/cache/start.txt")
    if start.is_file():
        sekunden = int(time.time() - float(start.read_text()))
        print(f"\nDemo läuft seit {sekunden // 60}:{sekunden % 60:02d} Minuten.")


def _echte_folien():
    neu = pymupdf.open()
    for _, name, seiten in FOLIEN:
        with pymupdf.open(QUELLE / name) as deck:
            for seite in seiten:
                neu.insert_pdf(deck, from_page=seite - 1, to_page=seite - 1)
    _markiere_gelb(neu)
    return neu


def _markiere_gelb(deck):
    for seite in deck:
        if treffer := seite.search_for(GELB):
            seite.add_highlight_annot(treffer[0])
            return


def _lege_folien_an(ziel, erfunden):
    """Speichert das Deck der Demo. Gibt je Kapitel den Titel und die Zahl der Folien zurück."""
    if erfunden or not all((QUELLE / name).is_file() for _, name, _ in FOLIEN):
        print(f"Quelle: erfundene Folien, {ERFUNDEN}")
        deck, kapitel = pymupdf.open(ERFUNDEN), KAPITEL_ERFUNDEN
    else:
        print(f"Quelle: echte Folien aus {QUELLE}")
        deck, kapitel = _echte_folien(), [(titel, len(seiten)) for titel, _, seiten in FOLIEN]
    ziel.parent.mkdir(parents=True)
    with deck:
        deck.save(ziel, garbage=3, deflate=True)
    return kapitel


def _raeume_auf():
    """Entfernt den letzten Lauf. Sein fertiges Blatt bleibt als Reserve für die Vorführung."""
    alt, reserve = _blatt().parent, _blatt().parent.with_name(f"{FACH}_zuletzt")
    if _blatt().is_file():
        shutil.rmtree(reserve, ignore_errors=True)
        alt.replace(reserve)
    for ordner in (alt, _kurs()):
        if ordner.exists():
            shutil.rmtree(ordner)


def start(still=False, erfunden=False):
    beginn = time.time()
    pdf = _kurs("Vorlesung", f"{FACH}.pdf")
    _raeume_auf()
    kapitel = _lege_folien_an(pdf, erfunden)
    for ordner in ("planning", "analyses", "build"):
        _kurs("work", ordner).mkdir(parents=True)
    if not still:
        _oeffne(pdf)
    lernblatt(["extract", FACH])
    lernblatt(["annots", FACH])
    _kurs("work/cache/start.txt").write_text(str(beginn))

    print("\n=== Bilder ===")
    marken, _ = annotations.lies(pdf)
    for marke in marken:
        if rect := marke["crop_text"] or marke["crop"]:
            ziel = ["--out", str(_blatt().parent / "bilder"), "--prefix", FACH]
            box = ["--rect", ",".join(str(round(w)) for w in rect)]
            lernblatt(["crop", "--pdf", str(pdf), "--pages", str(marke["seite"]), *ziel, *box])
    print("\n=== Kapitel und Folientitel ===")
    titel = _kurs("work/cache/slide_titles.txt").read_text(encoding="utf-8").splitlines()
    titel = [zeile for zeile in titel if zeile.startswith("p")]
    for name, anzahl in kapitel:
        print(name, *(f"  {titel.pop(0)}" for _ in range(anzahl)), sep="\n")
    print()
    print("=== Markierungen ===")
    bericht = _kurs("work/cache/markierungen.md").read_text(encoding="utf-8")
    print("## VL" + bericht.split("\n## VL", 1)[1])
    print(f"Build-Skript: {_kurs('work/build/build_lernblatt.py')}")


def bau():
    skript = _kurs("work/build/build_lernblatt.py")
    for datei in (_kurs("work/planning/themenliste.md"), skript):
        if not datei.is_file():
            raise SystemExit(f"Erst schreiben, dann bauen: {datei}")
    alt, sys.argv = sys.argv, [str(skript), "standard"]
    try:
        runpy.run_path(str(skript), run_name="__main__")
    finally:
        sys.argv = alt
    lernblatt(["check", str(_blatt().parent / "bilder")])
    lernblatt(["check", str(_blatt())])
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        druck = Path(tmp, "blatt.pdf")
        if druckbild.drucke(_blatt(), druck, Path(tmp, "profil")):
            with pymupdf.open(druck) as doc:
                for nr, seite in enumerate(doc, 1):
                    bild = _kurs("work/cache", f"seite-{nr}.png")
                    seite.get_pixmap(dpi=90).save(bild)
                    print(f"Seite ansehen: {bild}")


def zeigen():
    if not _blatt().is_file():
        raise SystemExit(f"Noch kein Blatt: {_blatt()}")
    _oeffne(_blatt())
    print(f"Fertiges Blatt: {_blatt()}")


def main(argv):
    befehl = argv[0] if argv else ""
    if befehl not in ("start", "bau", "zeigen"):
        raise SystemExit(__doc__)
    alt = os.environ.get("LERNBLATT_ROOT")
    os.environ["LERNBLATT_ROOT"] = str(WURZEL)
    try:
        if befehl == "start":
            start("--still" in argv, "--erfunden" in argv)
        else:
            {"bau": bau, "zeigen": zeigen}[befehl]()
        _zeit()
    finally:
        if alt is None:
            del os.environ["LERNBLATT_ROOT"]
        else:
            os.environ["LERNBLATT_ROOT"] = alt


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main(sys.argv[1:])
