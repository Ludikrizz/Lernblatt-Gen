# /// script
# requires-python = ">=3.12"
# dependencies = ["fonttools==4.60.1", "brotli==1.2.0"]
# ///
"""Installiert Lexend und Source Sans 3 für den angemeldeten Nutzer, ohne Adminrechte.

    uv run scripts/schriften_installieren.py              installieren
    uv run scripts/schriften_installieren.py --entfernen  wieder entfernen

Freiwillig: Chrome und Edge laden die Schriften auch ohne Installation aus dem Repo. Nötig ist
sie für Firefox und für Lernblätter, die außerhalb des Repos liegen.
"""

import subprocess
import sys
from pathlib import Path

from fontTools.ttLib import TTFont

QUELLE = Path(__file__).resolve().parents[1] / "src/lernblatt/sheet/schriften"
REGISTER = r"Software\Microsoft\Windows NT\CurrentVersion\Fonts"


def ordner():
    if sys.platform == "win32":
        import os

        return Path(os.environ["LOCALAPPDATA"], "Microsoft", "Windows", "Fonts")
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Fonts"
    return Path.home() / ".local" / "share" / "fonts" / "lernblatt"


def wandle(ziel):
    """Schreibt jede .woff2 als .ttf nach `ziel`. Gibt [(Datei, voller Name)] zurück."""
    ziel.mkdir(parents=True, exist_ok=True)
    fertig = []
    for quelle in sorted(QUELLE.glob("*.woff2")):
        schrift = TTFont(quelle)
        schrift.flavor = None  # nur entpacken, der Inhalt bleibt gleich
        datei = ziel / f"{quelle.stem}.ttf"
        if not datei.exists():  # eine geladene Schrift ist unter Windows gesperrt
            schrift.save(datei)
        fertig.append((datei, schrift["name"].getDebugName(4)))
    return fertig


def _windows(dateien, entfernen):
    """Meldet die Dateien bei Windows an oder ab, sofort und nach jedem Neustart."""
    import ctypes
    import winreg

    gdi, user = ctypes.windll.gdi32, ctypes.windll.user32
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, REGISTER) as schluessel:
        for datei, name in dateien:
            eintrag = f"{name} (TrueType)"
            if entfernen:
                gdi.RemoveFontResourceW(str(datei))
                try:
                    winreg.DeleteValue(schluessel, eintrag)
                except FileNotFoundError:
                    pass
            else:
                winreg.SetValueEx(schluessel, eintrag, 0, winreg.REG_SZ, str(datei))
                gdi.AddFontResourceW(str(datei))
    # HWND_BROADCAST, WM_FONTCHANGE, höchstens 1 s je Fenster warten
    user.SendMessageTimeoutW(0xFFFF, 0x001D, 0, 0, 0x0002, 1000, None)


def main(argv):
    if argv not in ([], ["--entfernen"]):
        sys.exit(__doc__)
    entfernen, ziel = bool(argv), ordner()
    if entfernen:
        dateien = [
            (ziel / f"{q.stem}.ttf", TTFont(q)["name"].getDebugName(4))
            for q in sorted(QUELLE.glob("*.woff2"))
        ]
    else:
        dateien = wandle(ziel)
    if sys.platform == "win32":
        _windows(dateien, entfernen)
    if entfernen:
        for datei, _ in dateien:
            try:
                datei.unlink(missing_ok=True)
            except PermissionError:
                print(f"Noch in Benutzung, lösche sie nach einem Neustart: {datei}")
    if sys.platform.startswith("linux"):
        subprocess.run(["fc-cache", "-f"], check=False)
    print(f"{'Entfernt aus' if entfernen else 'Installiert nach'} {ziel}:")
    for _, name in dateien:
        print(f"  {name}")
    print("Starte den Browser neu.")


if __name__ == "__main__":
    main(sys.argv[1:])
