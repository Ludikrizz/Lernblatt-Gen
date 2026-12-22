"""Erkennt Aufträge in nativen PDF-Notizen, ohne sie auszuführen."""

import math
import re
import unicodedata
from collections.abc import Sequence
from typing import NotRequired, TypedDict

Rect = tuple[int, int, int, int]


class Action(TypedDict):
    kind: str
    status: str
    text: str
    target_ids: list[str]
    reason: NotRequired[str]
    candidate_ids: NotRequired[list[str]]


class LinkableMark(TypedDict):
    id: str
    typ: str
    rolle: str
    rect: Rect
    text: str
    grafik: int


_MUSTER = {
    "explain": r"\b(?:explain\w*|erkl(?:ä|ae)r\w*|erl(?:ä|ae)uter\w*)\b",
    "calculate": (
        r"\b(?:calculat\w*|comput(?:e|es|ing|ation)|"
        r"(?:be|aus|vor|durch)?rechn\w*|beispielrechnung\w*|worked[\s-]+example)\b"
    ),
    "glossary": r"\bglossar\w*\b",
    "missing_slides": (
        r"\b(?:missing\s+(?:slides?|(?:course\s+)?material)|"
        r"fehlend\w*\s+(?:Folie[n]?|Skript\w*|(?:Kurs)?Material)|"
        r"(?:Folien?|Skript\w*|slides?)\b[^.!?;]{0,40}\b(?:fehl\w*|missing)|"
        r"(?:fehlt|fehlen)\b[^.!?;]{0,40}\b(?:Folien?|Skript\w*)|"
        r"(?:Folien?|slides?)\b[^.!?;]{0,40}\b(?:hochladen|nachreichen|hochzuladen))\b"
    ),
    "reorder": (
        r"\b(?:reorder\w*|reihenfolge|vorzieh\w*|verschieb\w*|"
        r"nach\s+hinten|erst\b[^.!?;]+\b(?:dann|nach|wenn)|erst\s+am\s+ende|"
        r"(?:move|cover)\b[^.!?;]+\b(?:before|after)|(?:only\s+)?after)\b"
    ),
}
_AUFTRENNEN = re.compile(
    rf"[;]+\s*|(?<!z\.b\.)(?<!z\. b\.)(?<!e\.g\.)(?<!i\.e\.)(?<=[.!?])\s+(?=(?-i:[A-ZÄÖÜ]))|"
    rf"\s+(?:und|and)\s+(?=(?:{'|'.join(_MUSTER.values())}))",
    re.IGNORECASE,
)
# Auslassungen zählen wie Verneinungen: der Auftrag gilt dann gerade nicht.
_VERNEINUNG = re.compile(
    r"\b(?:nicht|kein\w*|ohne|not|no|without|never|nie|niemals|dont|doesnt|"
    r"skip\w*|omit\w*|leave\s+out|weg\s*lass\w*|streich\w*|auslass\w*|"
    r"(?:ü|ue)berspring\w*)\b|n['’]t\b",
    re.IGNORECASE,
)
# Reihenfolge und Reichweite können das lokale Ziel überstimmen (docs/markierungen.md, Regel 3).
_ORDNUNG_ODER_UMFANG = re.compile(
    r"\b(?:after|before|later|zuerst|zuletzt|danach|vorher|sp(?:ä|ae)ter|"
    r"am\s+(?:ende|anfang)|erst\s+(?:am|nach|wenn|dann)|"
    r"all(?:e[nrs]?)?\s+(?:slides?|folien|kapitel\w*)|every\s+slide|jede[nrs]?\s+folie|"
    r"(?:ganze[nrs]?|gesamte[nrs]?)\s+(?:kapitel\w*|deck\w*|foliensatz\w*)|"
    r"whole\s+(?:deck|chapter|lecture))\b",
    re.IGNORECASE,
)
# Ein markiertes Allerweltswort im Auftrag ist eher Teil der Anweisung als ihr Ziel.
_ALLGEMEIN = {
    "beispiel",
    "beispiele",
    "example",
    "examples",
    "rechnung",
    "beispielrechnung",
    "formel",
    "formula",
    "definition",
    "grafik",
    "graphik",
    "bild",
    "abbildung",
    "figure",
    "tabelle",
    "table",
}
_SCOPE_GRUND = {
    "glossary": "Umfang und Platzierung des Glossars prüfen.",
    "missing_slides": "Fehlende Folien oder Quellen mit dem Nutzer klären.",
    "reorder": "Bezugsabschnitte und gewünschte Reihenfolge prüfen.",
    "review": "Auftrag nicht eindeutig erkannt.",
}


def _woerter(text: str) -> tuple[str, ...]:
    return tuple(re.findall(r"\w+", unicodedata.normalize("NFKC", text).casefold()))


def _genannt(text: str, marks: Sequence[LinkableMark]) -> list[LinkableMark]:
    woerter = _woerter(text)
    treffer = []
    for mark in marks:
        begriff = _woerter(mark["text"])
        n = len(begriff)
        if (
            mark["typ"] in {"Highlight", "Underline"}
            and n
            and any(woerter[i : i + n] == begriff for i in range(len(woerter) - n + 1))
        ):
            treffer.append(mark)
    return treffer


def _allgemein(mark: LinkableMark) -> bool:
    return _woerter(mark["text"]) in {(wort,) for wort in _ALLGEMEIN}


def _abstand(a: Rect, b: Rect) -> float:
    return math.hypot(max(a[0] - b[2], b[0] - a[2], 0), max(a[1] - b[3], b[1] - a[3], 0))


def _nahe(rect: Rect, marks: Sequence[LinkableMark]) -> list[str]:
    return [
        mark["id"]
        for mark in marks
        if (mark["typ"] in {"Highlight", "Underline"} or mark["rolle"] == "Kasten")
        and (mark["text"] or mark["grafik"])
        and _abstand(rect, mark["rect"]) <= 44
    ]


def _aktion(kind: str, text: str, rect: Rect, marks: Sequence[LinkableMark]) -> Action:
    """Nur ein eindeutig genannter, spezifischer Textmarker wird 'linked'.

    Räumliche Nähe liefert höchstens Kandidaten für die Nutzerprüfung.
    """
    action: Action = {"kind": kind, "status": "review", "text": text, "target_ids": []}
    treffer = _genannt(text, marks)
    genannt = [mark["id"] for mark in treffer]
    if _VERNEINUNG.search(text):
        action["reason"] = "Verneinung prüfen."
        if genannt:
            action["candidate_ids"] = genannt
        return action
    if kind in _SCOPE_GRUND:
        action["reason"] = _SCOPE_GRUND[kind]
        return action
    if _ORDNUNG_ODER_UMFANG.search(text):
        action["reason"] = "Reihenfolge oder Umfang prüfen."
        if genannt:
            action["candidate_ids"] = genannt
        return action
    if len(treffer) == 1 and not _allgemein(treffer[0]):
        action.update(status="linked", target_ids=genannt)
    elif len(genannt) > 1:
        action.update(reason="Mehrere passende Textmarker genannt.", candidate_ids=genannt)
    elif genannt:
        action.update(
            reason="Allgemeiner Begriff markiert, Ziel bestätigen.", candidate_ids=genannt
        )
    else:
        nahe = _nahe(rect, marks)
        action["reason"] = (
            "Nur räumliche Nähe, Ziel bestätigen."
            if nahe
            else "Kein eindeutiges markiertes Ziel auf dieser Seite."
        )
        if nahe:
            action["candidate_ids"] = nahe
    return action


def actions_for(text: str, rect: Rect, marks: Sequence[LinkableMark]) -> list[Action]:
    """Ordnet lokale Aufträge zu; 'linked' bestätigt keine Ausführung oder Freigabe."""
    actions = []
    for teil in _AUFTRENNEN.split(text):
        if not teil.strip():
            continue
        treffer = sorted(
            (match.start(), kind)
            for kind, muster in _MUSTER.items()
            if (match := re.search(muster, teil, re.IGNORECASE))
        )
        actions.extend(_aktion(kind, teil, rect, marks) for _, kind in treffer or [(0, "review")])
    return actions or [_aktion("review", text, rect, marks)]
