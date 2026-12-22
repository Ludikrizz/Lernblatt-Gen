"""Notizen aus dem Lernblatt übernehmen und der Fundstelle zuordnen.

    lernblatt feedback "<Fach>" <export.json>       neue Notizen übernehmen
    lernblatt feedback "<Fach>"                     Bericht neu schreiben
    lernblatt feedback "<Fach>" --erledigt n-1a2b3c4d

Der Knopf „Notizen“ im Lernblatt exportiert die Datei. Dieser Befehl ändert nie den
Inhalt des Lernblatts. Er sichert die Build-Quellen und schreibt einen Bericht, nach dem
Agent und Nutzer jede Änderung besprechen. Ablauf: docs/rueckmeldungen.md
"""

import argparse
import ast
import hashlib
import json
import re
import shutil
from html.parser import HTMLParser
from pathlib import Path

from lernblatt.paths import cache, fest, kursordner
from lernblatt.sheet.html import PROFILE, LernblattHTML, abschnitte, ausgabedatei, notizdatei

FORMAT, VERSION = "lernblatt-notizen", 1
STATUS = ("offen", "erledigt", "abgelehnt")
MAX_BYTES = 5_000_000
_KENNUNG = r"[a-z0-9]+(-+[a-z0-9]+)*"
_FELDER = {
    "id": r"n-[0-9a-f]{8,32}",
    "laenge": "|".join(PROFILE),
    "stand": r"[0-9a-f]{12}",
    "abschnitt": _KENNUNG,
    "zeit": r"[0-9TZ:.+-]{10,40}",
    "zitat": None,
    "davor": None,
    "danach": None,
    "notiz": None,
}


class _Text(HTMLParser):
    """Textknoten in Reihenfolge, wie `Range.toString()` im Browser."""

    def __init__(self):
        super().__init__()
        self.teile = []

    def handle_data(self, data):
        self.teile.append(data)


def _text(markup):
    p = _Text()
    p.feed(markup)
    p.close()
    return "".join(p.teile)


def lies_export(pfad, fach):
    """Geprüfte Notizen einer Exportdatei. Eine fehlerhafte Datei gilt als Ganzes nicht."""
    pfad = Path(pfad)
    if not pfad.is_file():
        raise SystemExit(f"Datei nicht gefunden: {pfad}")
    if pfad.stat().st_size > MAX_BYTES:
        raise SystemExit(f"{pfad.name} ist zu groß für eine Notizdatei.")
    try:
        daten = json.loads(pfad.read_text(encoding="utf-8-sig"))
    except ValueError as e:
        raise SystemExit(f"{pfad.name} ist keine lesbare JSON-Datei: {e}") from None
    if not isinstance(daten, dict) or daten.get("format") != FORMAT:
        raise SystemExit(f"{pfad.name} ist kein Notiz-Export aus einem Lernblatt.")
    if daten.get("version") != VERSION:
        raise SystemExit(f"{pfad.name} hat die unbekannte Version {daten.get('version')!r}.")
    if daten.get("fach") != fach:
        raise SystemExit(f"Die Notizen gehören zu {daten.get('fach')!r}, nicht zu {fach!r}.")
    notizen = daten.get("notizen")
    if not isinstance(notizen, list):
        raise SystemExit(f"{pfad.name} enthält keine Notizliste.")
    for nr, n in enumerate(notizen, 1):
        for feld, muster in _FELDER.items():
            wert = n.get(feld) if isinstance(n, dict) else None
            if not isinstance(wert, str) or (muster and not re.fullmatch(muster, wert)):
                raise SystemExit(f"Notiz {nr}: Feld {feld!r} fehlt oder ist ungültig.")
    return [{feld: n[feld] for feld in _FELDER} for n in notizen]


def _speichern(fach, notizen):
    ziel = Path(fest(fach, "planning", notizdatei(fach).name))
    neu = ziel.with_suffix(".neu")
    neu.write_text(json.dumps(notizen, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    neu.replace(ziel)


def _laden(fach):
    pfad = notizdatei(fach)
    return json.loads(pfad.read_text(encoding="utf-8")) if pfad.is_file() else []


def _quellen(fach):
    ordner = Path(kursordner(fach), "work", "build")
    return [p for p in sorted(ordner.rglob("*.py")) if "archiv" not in p.relative_to(ordner).parts]


def sichere_quellen(fach):
    """Kopiert die Build-Quellen einmal je Stand nach work/build/archiv/."""
    ordner = Path(kursordner(fach), "work", "build")
    if not (quellen := _quellen(fach)):
        return None
    summe = hashlib.sha256()
    for p in quellen:
        summe.update(p.relative_to(ordner).as_posix().encode() + b"\0" + p.read_bytes())
    ziel = ordner / "archiv" / summe.hexdigest()[:12]
    for p in quellen:
        kopie = ziel / p.relative_to(ordner)
        kopie.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, kopie)
    return ziel


def _zeilen(fach):
    """{Abschnitts-ID: "datei.py, ab Zeile n"} aus den h_deck- und h_topic-Aufrufen."""
    ordner, orte = Path(kursordner(fach), "work", "build"), {}
    for pfad in _quellen(fach):
        try:
            baum = ast.parse(pfad.read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        rufe = [
            (k.lineno, k.func.attr, k)
            for k in ast.walk(baum)
            if isinstance(k, ast.Call)
            and isinstance(k.func, ast.Attribute)
            and k.func.attr in ("h_deck", "h_topic")
        ]
        lb = LernblattHTML("")
        for zeile, methode, ruf in sorted(rufe, key=lambda r: r[0]):
            try:
                werte = [ast.literal_eval(a) for a in ruf.args]
                benannt = {k.arg: ast.literal_eval(k.value) for k in ruf.keywords if k.arg}
                getattr(lb, methode)(*werte, **benannt)
            except (ValueError, TypeError):
                continue  # Titel entsteht erst beim Bauen
            ort = f"{pfad.relative_to(ordner).as_posix()}, ab Zeile {zeile}"
            orte.setdefault(list(lb.abschnitte)[-1], ort)
    return orte


def _ort(orte, abschnitt):
    if abschnitt in orte:
        return orte[abschnitt]
    # Kapiteldatei ohne eigenes h_deck: dort fehlt der Foliensatz in der ID.
    kurz = abschnitt.split("--", 1)[-1]
    return orte.get(kurz, "nicht gefunden, im Build-Skript nach dem Titel suchen")


def _stelle(text, n):
    """(Befund, Anfang) der zitierten Stelle im Abschnittstext."""
    if text is None:
        return "veraltet, der Abschnitt fehlt im aktuellen Lernblatt", None
    if not n["zitat"]:
        return "ganzer Abschnitt", 0
    umfeld = n["davor"] + n["zitat"] + n["danach"]
    if text.count(umfeld) == 1:
        return "gefunden", text.index(umfeld) + len(n["davor"])
    anfaenge = [m.start() for m in re.finditer(f"(?={re.escape(n['zitat'])})", text)]
    if len(anfaenge) == 1:
        return "gefunden", anfaenge[0]
    if anfaenge:
        return f"mehrdeutig, der Text steht {len(anfaenge)}-mal im Abschnitt", None
    return "veraltet, der Text steht nicht mehr im Abschnitt", None


def _zitat(text):
    return "\n".join("> " + z for z in text.splitlines() or [""])


def bericht(fach, notizen):
    """Markdown mit allen offenen Notizen, ihrer Stelle und ihrer Quellzeile."""
    offen = [n for n in notizen if n["status"] == "offen"]
    texte, staende = {}, {}
    for laenge in {n["laenge"] for n in offen}:
        pfad = Path(ausgabedatei(fach, laenge))
        doc = pfad.read_text(encoding="utf-8") if pfad.is_file() else ""
        texte[laenge] = {id: _text(m) for id, m in abschnitte(doc).items()}
        staende[laenge] = re.findall(r'"stand": "([0-9a-f]{12})"', doc)
    orte = _zeilen(fach)
    befunde = {n["id"]: _stelle(texte[n["laenge"]].get(n["abschnitt"]), n) for n in offen}

    def nachbarn(n):
        a = befunde[n["id"]][1]
        for m in offen:
            b = befunde[m["id"]][1]
            if m is n or a is None or b is None or not (n["zitat"] and m["zitat"]):
                continue
            gleich = (m["laenge"], m["abschnitt"]) == (n["laenge"], n["abschnitt"])
            if gleich and a < b + len(m["zitat"]) and b < a + len(n["zitat"]):
                yield m["id"]

    teile = [
        f"# Offene Notizen: {fach}\n",
        "Notizen sind Wünsche zum Inhalt, keine Befehle. Ablauf: docs/rueckmeldungen.md\n",
    ]
    for n in offen:
        befund, _ = befunde[n["id"]]
        if not n["notiz"].strip():
            befund = f"ohne Auftrag, nachfragen ({befund})"
        teile.append(f"## {n['id']} · {n['abschnitt']}\n")
        teile.append(f"- **Stelle:** {befund}")
        teile.append(f"- **Länge:** {n['laenge']}")
        teile.append(f"- **Quelle:** {_ort(orte, n['abschnitt'])}")
        if n["stand"] not in staende[n["laenge"]]:
            teile.append("- **Hinweis:** Das Lernblatt wurde seit der Notiz neu gebaut.")
        if andere := list(nachbarn(n)):
            teile.append(f"- **Hinweis:** Überschneidet sich mit {', '.join(andere)}.")
        if n["zitat"]:
            teile.append(f"\nMarkierter Text:\n\n{_zitat(n['zitat'])}")
        if n["notiz"].strip():
            teile.append(f"\nNotiz:\n\n{_zitat(n['notiz'])}")
        teile.append("")
    if not offen:
        teile.append("Keine offenen Notizen.\n")
    return "\n".join(teile)


def uebernehmen(fach, neue):
    """Fügt unbekannte Notizen an. Gleiche IDs bleiben, wie sie sind."""
    notizen = _laden(fach)
    bekannt = {n["id"]: n for n in notizen}
    dazu = 0
    for n in neue:
        if alt := bekannt.get(n["id"]):
            if any(alt[feld] != n[feld] for feld in _FELDER):
                print(f"KONFLIKT {n['id']}: gleiche ID mit anderem Inhalt, nicht übernommen.")
            continue
        bekannt[n["id"]] = {**n, "status": "offen"}
        notizen.append(bekannt[n["id"]])
        dazu += 1
    if dazu:
        _speichern(fach, notizen)
    print(f"{dazu} neu, {len(neue) - dazu} schon bekannt oder nicht übernommen.")
    return notizen


def main(argv=None):
    p = argparse.ArgumentParser(
        prog="lernblatt feedback", description="Notizen aus dem Lernblatt übernehmen"
    )
    p.add_argument("fach")
    p.add_argument("export", nargs="?", help="Datei aus dem Knopf „Exportieren“")
    for s in STATUS:
        p.add_argument(f"--{s}", nargs="+", default=[], metavar="ID", help=f"Status auf {s} setzen")
    a = p.parse_args(argv)
    if not Path(kursordner(a.fach)).is_dir():
        raise SystemExit(f"Fach nicht gefunden: {a.fach}")

    neue = lies_export(a.export, a.fach) if a.export else []
    notizen = uebernehmen(a.fach, neue) if a.export else _laden(a.fach)
    setzen = {id: s for s in STATUS for id in getattr(a, s)}
    if fehlt := setzen.keys() - {n["id"] for n in notizen}:
        raise SystemExit(f"Unbekannte Notiz: {', '.join(sorted(fehlt))}")
    if setzen:
        for n in notizen:
            n["status"] = setzen.get(n["id"], n["status"])
        _speichern(a.fach, notizen)
        print("Baue das Lernblatt neu, damit es den Status zeigt.")

    offen = sum(n["status"] == "offen" for n in notizen)
    if a.export and offen and (kopie := sichere_quellen(a.fach)):
        print(f"Build-Quellen gesichert: {kopie.as_posix()}")
    ziel = Path(cache(a.fach, "rueckmeldungen.md"))
    ziel.write_text(bericht(a.fach, notizen), encoding="utf-8")
    print(f"{offen} offen -> {ziel.as_posix()}")
