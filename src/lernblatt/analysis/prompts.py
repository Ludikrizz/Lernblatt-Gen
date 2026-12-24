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
    "explain": (
        r"\b(?:explain\w*|(?:text|bild|kurz)?erkl(?:ä|ae)r\w*|erl(?:ä|ae)uter\w*|vereinfach\w*|simplif\w*|"
        r"definier\w*|definition\w*\s+(?:von|f(?:ü|ue)r|zu[mr]?|ein\w*|de[rs]|aus|of)|"
        r"was\s+(?:ist|sind|zeigt|zeigen|bedeutet|hei(?:ß|ss)t)|what\s+(?:is|are|does))\b"
    ),
    "calculate": (
        r"\b(?:calculat\w*|comput(?:e|es|ing|ation)|"
        r"(?:be|aus|vor|durch)?rechn\w*|berech\w*|beispielrechnung\w*|worked[\s-]+example)\b"
    ),
    # "das Beispiel" und "diese Grafik" verweisen auf Vorhandenes und verlangen nichts Neues.
    "example": (
        r"(?<!\bdas\s)(?<!\bdem\s)(?<!\bdieses\s)(?<!\bdiesem\s)(?<!\bthe\s)(?<!\bthis\s)"
        r"(?<!\bworked\s)(?<!\bworked-)(?<!\büber\s)(?<!\bueber\s)"
        r"\b(?:beispiel(?!rechn)\w*|examples?)\b(?!\s+(?:bitte\s+)?(?:ver)?k(?:ü|ue)rz)"
    ),
    "graphic": (
        r"(?:(?<!\bdie\s)(?<!\bder\s)(?<!\bdiese\s)(?<!\bdieser\s)(?<!\bthe\s)(?<!\bthis\s)"
        r"\b(?:gra(?:f|ph)ik\w*|graphics?|abbildung\w*|schaubild\w*)|"
        r"\bnach(?:bild|zeichn)\w*|"
        r"\b(?:mit|with|ein|einem|an?|add)\s+diagram\w*|\bgra(?:ph|f|hp)ische\w*)\b"
    ),
    "summarize": (
        r"\b(?:(?:ver)?k(?:ü|ue)rz(?:e[nr]?|t\w*|ung)?|zusammenfass\w*|fass\w*\b[^.!?;]{0,60}\bzusammen|summar\w*|kurzfassung\w*)\b"
    ),
    "assign": r"\b(?:zuordn\w*|ordne\w*\b[^.!?;]{0,60}\bzu|assign\w*)\b",
    "answer": r"\b(?:beantwort\w*|answer\w*)\b",
    "compare": (
        r"\b(?:unterschied\w*|vergleich\w*|abgrenz\w*|gegen(?:ü|ue)berstell\w*|"
        r"vor-?\s+und\s+nachteil\w*|pros?\s+and\s+cons?|"
        r"compar\w*|differences?|vs|versus)\b"
    ),
    "glossary": r"\b(?:glossar\w*|(?:stichpunkt|begriffs)liste\w*)\b",
    "missing_slides": (
        r"\b(?:missing\s+(?:slides?|(?:course\s+)?material)|"
        r"fehlend\w*\s+(?:Folie[n]?|Skript\w*|(?:Kurs)?Material)|"
        r"(?:Folien?|Skript\w*|slides?)\b[^.!?;]{0,40}\b(?:fehl\w*|missing)|"
        r"(?:fehlt|fehlen)\b[^.!?;]{0,40}\b(?:Folien?|Skript\w*)|"
        r"(?:Folien?|slides?)\b[^.!?;]{0,40}\b(?:hochladen|nachreichen|hochzuladen)|"
        r"nachfragen|frag\s+(?:mich\s+|bitte\s+)?nach|"
        r"(?:frage?\s+(?:mich\s+|bitte\s+)?nach|nachfrag\w*|ask\s+(?:me\s+)?for)\b"
        r"[^.!?;]{0,60}\b\w*(?:folien?|skript\w*|material\w*|slides?))\b"
    ),
    "reorder": (
        r"\b(?:reorder\w*|reihenfolge|vorzieh\w*|verschieb\w*|"
        r"nach\s+hinten|erst\b[^.!?;]+\b(?:dann|nach|wenn)|erst\s+am\s+ende|"
        r"soll\w*\b[^.!?;]{0,60}\bnach\b[^.!?;]{0,60}\b(?:komm|steh|folg)\w*|"
        r"vor(?=\s+(?!(?:allem|und\s+nachteil\w*)\b)\w)|"
        r"(?:(?:ü|ue)ber|unter|neben|hinter)\s+(?:de[mnr]|die|das)\b[^.!?;]{0,40}\b"
        r"(?:setz|stell|platzier|schieb)\w*|"
        r"(?:move|cover)\b[^.!?;]+\b(?:before|after)|(?:only\s+)?after)\b"
    ),
    "layout": (
        r"\b(?:(?:besser|anders|visuell\w*|(?:ü|ue)bersichtlich\w*)\s+darstell\w*|"
        r"(?:klein|gr(?:o|ö|oe)(?:ß|ss))\w*\s+(?:anzeig\w*|darstell\w*|machen)|"
        r"nebe(?:ne)?inander|untereinander|(?:bild|gra(?:f|ph)ik)\w*\s+d[ae]neben|"
        r"(?:in\s+)?(?:bold|fett)\s+(?:machen|schreiben|setzen)|in\s+(?:bold|fett))\b"
    ),
}
_SATZENDE = re.compile(
    r"[;]+\s*|(?<!z\.b\.)(?<!z\. b\.)(?<!e\.g\.)(?<!i\.e\.)(?<=[.!?])\s+(?=(?-i:[A-ZÄÖÜ]))",
    re.IGNORECASE,
)
_UND_AUFTRAG = re.compile(rf"\s+(?:und|and)\s+(?=(?:{'|'.join(_MUSTER.values())}))", re.IGNORECASE)
# Auslassungen zählen wie Verneinungen: der Auftrag gilt dann gerade nicht.
# "Skip-Gram" und "Continuous-Skip" sind Fachbegriffe, "-skip" am Listenpunkt nicht.
_VERNEINUNG = re.compile(
    r"\b(?:nicht(?!\s+nur\b)|kein\w*|ohne|not(?!\s+only\b)|no|without|never|nie|niemals|dont|doesnt|"
    r"(?<!\w-)skip(?!-|\s?grams?\b)\w*|omit\w*|leave\s+out|weg\s*lass\w*|streich\w*|auslass\w*|"
    r"l(?:ö|oe)sch\w*|entferne?n?|raus|remov\w*|delet\w*|(?:an)?statt|instead|"
    r"(?:ü|ue)berspring\w*)\b|n['’]t\b",
    re.IGNORECASE,
)
# Reihenfolge und Reichweite können das lokale Ziel überstimmen (docs/markierungen.md, Regel 3).
_ORDNUNG_ODER_UMFANG = re.compile(
    r"\b(?:after|before|later|zuerst|zuletzt|danach|vorher|sp(?:ä|ae)ter|"
    r"nach\s+(?:dem|der|den)|am\s+(?:ende|anfang)|erst\s+(?:am|nach|wenn|dann)|"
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
    "diagramm",
    "diagram",
    "unterschied",
    "vergleich",
    "zusammenfassung",
}
_DIESE_GRAFIK = re.compile(
    r"\b(?:dies\w*|this|obige\w*)\s+"
    r"(?:diagramm?|gra(?:f|ph)ik|abbildung|bild|schaubild|figure|graph|chart)\b",
    re.IGNORECASE,
)
# "das Diagramm" neben einem Kasten ohne Grafik meint etwas außerhalb des Kastens.
_GRAFIK_VERWEIS = re.compile(
    r"\b(?:dies\w*|this|obige\w*|das|die|der|dem|the)\s+"
    r"(?:diagram\w*|gra(?:f|ph)ik\w*|abbildung\w*|bild\w*|schaubild\w*|figures?|graphs?|charts?)\b",
    re.IGNORECASE,
)
_MARKIERTE_WOERTER = re.compile(
    r"\b(?:highlighted|markierte[nr]?|gelbe[nr]?|hervorgehobene[nr]?)\s+"
    r"(?:words?|terms?|begriffe?n?|w(?:ö|oe)rtern?|stellen)\b",
    re.IGNORECASE,
)
_ANDERE_STELLE = re.compile(
    r"\b(?:\w*folien?|seiten?|slides?|pages?|vorlesung\w*|lecture\w*|kapitel\w*|chapter\w*|"
    r"daneben|diese\s+(?:gra(?:f|ph)iken|diagramme|abbildungen|bilder)|andere\w*|beide\w*|other|both)\b",
    re.IGNORECASE,
)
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


def _hat_inhalt(mark: LinkableMark) -> bool:
    return (mark["typ"] in {"Highlight", "Underline"} or mark["rolle"] == "Kasten") and bool(
        mark["text"] or mark["grafik"]
    )


def _nahe(rect: Rect, marks: Sequence[LinkableMark]) -> list[str]:
    return [
        mark["id"] for mark in marks if _hat_inhalt(mark) and _abstand(rect, mark["rect"]) <= 44
    ]


def _diese_grafik(text: str, rect: Rect, marks: Sequence[LinkableMark]) -> list[str]:
    """Die einzige Kasten-Grafik der Seite, wenn die Notiz daneben auf sie zeigt."""
    if not _DIESE_GRAFIK.search(text) or _ANDERE_STELLE.search(text):
        return []
    grafiken = [mark for mark in marks if mark["rolle"] == "Kasten" and mark["grafik"]]
    return _nahe(rect, grafiken) if len(grafiken) == 1 else []


def _seitenziel(kind: str, text: str, marks: Sequence[LinkableMark]) -> list[str]:
    """Der einzige Kasten der Seite, dazu ein markierter Titel darüber."""
    kaesten = [mark for mark in marks if mark["rolle"] == "Kasten" and _hat_inhalt(mark)]
    if len(kaesten) != 1 or _ANDERE_STELLE.search(text):
        return []
    [kasten] = kaesten
    if _GRAFIK_VERWEIS.search(text) and not kasten["grafik"]:
        return []
    begriffe = [mark for mark in marks if mark["rolle"] != "Kasten" and _hat_inhalt(mark)]
    titel = [mark for mark in begriffe if mark["rect"][3] <= kasten["rect"][1]]
    if len(titel) == len(begriffe) <= 1:
        return [*(mark["id"] for mark in titel), kasten["id"]]
    # Markierte Begriffe im Kasten können selbst gemeint sein, außer bei einer Zusammenfassung.
    return [kasten["id"]] if kind == "summarize" and not titel else []


def _aktion(
    kind: str, text: str, rect: Rect, marks: Sequence[LinkableMark], satz: str | None = None
) -> Action:
    """'linked' braucht ein genanntes Ziel, "diese Grafik" oder den einzigen Kasten der Seite.

    Räumliche Nähe allein liefert höchstens Kandidaten für die Nutzerprüfung.
    """
    action: Action = {"kind": kind, "status": "review", "text": text, "target_ids": []}
    treffer = _genannt(text, marks)
    genannt = [mark["id"] for mark in treffer]
    if _VERNEINUNG.search(satz or text):
        action["reason"] = "Verneinung prüfen."
        if genannt:
            action["candidate_ids"] = genannt
        return action
    if kind in _SCOPE_GRUND:
        action["reason"] = _SCOPE_GRUND[kind]
        return action
    if _ORDNUNG_ODER_UMFANG.search(text) or re.search(_MUSTER["reorder"], text, re.IGNORECASE):
        action["reason"] = "Reihenfolge oder Umfang prüfen."
        if genannt:
            action["candidate_ids"] = genannt
        return action
    if len(treffer) == 1 and not _allgemein(treffer[0]):
        action.update(status="linked", target_ids=genannt)
        if kind == "compare":
            action["reason"] = "Andere Seite des Vergleichs ist nicht markiert."
    elif len({_woerter(mark["text"]) for mark in treffer}) == len(treffer) > 1 and not any(
        _allgemein(mark) for mark in treffer
    ):
        action.update(status="linked", target_ids=genannt)
    elif len(genannt) > 1:
        action.update(reason="Mehrere passende Textmarker genannt.", candidate_ids=genannt)
    elif genannt:
        action.update(
            reason="Allgemeiner Begriff markiert, Ziel bestätigen.", candidate_ids=genannt
        )
    elif _MARKIERTE_WOERTER.search(text):
        if alle := [m["id"] for m in marks if m["typ"] == "Highlight" and m["text"]]:
            action.update(status="linked", target_ids=alle)
        else:
            action["reason"] = "Kein Textmarker auf dieser Seite."
    elif grafik := _diese_grafik(text, rect, marks):
        action.update(status="linked", target_ids=grafik)
    elif im_satz := [mark["id"] for mark in _genannt(satz or text, marks)]:
        # "Erkläre ALPHA und rechne" meint wohl ALPHA, nicht den ganzen Kasten.
        action.update(reason="Ziel steht nur im selben Satz.", candidate_ids=im_satz)
    elif seitenziel := _seitenziel(kind, satz or text, marks):
        action.update(status="linked", target_ids=seitenziel, reason="Einziger Kasten der Seite.")
    elif nahe := _nahe(rect, marks):
        action.update(reason="Nur räumliche Nähe, Ziel bestätigen.", candidate_ids=nahe)
    elif len(inhalte := [mark["id"] for mark in marks if _hat_inhalt(mark)]) == 1:
        action.update(
            reason="Einzige Markierung auf dieser Seite, Ziel bestätigen.", candidate_ids=inhalte
        )
    else:
        action["reason"] = "Kein eindeutiges markiertes Ziel auf dieser Seite."
    return action


def actions_for(text: str, rect: Rect, marks: Sequence[LinkableMark]) -> list[Action]:
    """Ordnet lokale Aufträge zu; 'linked' bestätigt keine Ausführung oder Freigabe."""
    actions = []
    # Eine Verneinung gilt für den ganzen Satz: "ohne Beispiel und Grafik".
    teile = [(satz, teil) for satz in _SATZENDE.split(text) for teil in _UND_AUFTRAG.split(satz)]
    for satz, teil in teile:
        if not teil.strip():
            continue
        treffer = sorted(
            (match.start(), kind)
            for kind, muster in _MUSTER.items()
            if (match := re.search(muster, teil, re.IGNORECASE))
        )
        # Eine Notiz wie "Pooling?" fragt nach dem Begriff.
        sonst = "explain" if teil.rstrip().endswith("?") else "review"
        actions.extend(
            _aktion(kind, teil, rect, marks, satz) for _, kind in treffer or [(0, sonst)]
        )
    return actions or [_aktion("review", text, rect, marks)]
