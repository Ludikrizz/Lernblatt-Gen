"""Seitenindex in ungedrehten, CropBox-relativen PDF-Punkten.

Markdown-Bereiche sind halboffene Zeichenintervalle im gesamten Eingabestring.
Nur ein exakter Treffer eines Prompt-Spans darf beim Zählen ausgeblendet werden.
"""

import hashlib
import re
from collections import Counter, defaultdict
from itertools import groupby

import pymupdf as fitz

from lernblatt.analysis.annotations import grafik_teile
from lernblatt.sheet.slides import template_pfade

_PAGE = re.compile(r"^<!-- Seite (\d+) -->\r?\n", re.M)
# Tabellenstriche und Tags wie <u> trennen Wörter auch ohne Leerzeichen.
_MD_WORT = re.compile(r"</?\w+>|((?:(?!</?\w+>)[^\s|])+)")
_POSSIBLE_PROMPT = re.compile(
    r"\b(?:prompt\s*:|lern(?:blatt|zettel)\b|bitte\b|"
    r"(?:hier|kurz|genauer|nochmal)\s+(?:erkl[äa]e?r|berechn|erg[äa]e?nz))",
    re.I,
)


def _page_ranges(markdown, count):
    headers = list(_PAGE.finditer(markdown))
    # Ein eingebetteter Seitenkommentar könnte alle nachfolgenden Belege verschieben.
    if [int(m[1]) for m in headers] != list(range(1, count + 1)):
        return [(None, None)] * count
    ends = [m.start() for m in headers[1:]] + [len(markdown)]
    return [(m.end(), end) for m, end in zip(headers, ends)]


def _kern(text):
    """Zeichenbereich ohne Satzzeichen und Markdown-Auszeichnung am Rand, sonst None."""
    treffer = re.search(r"[^\W_](?:.*[^\W_])?", text, re.S)
    return treffer.span() if treffer else None


def _nachbarschaft(woerter, nachbarn):
    """Je Position die Fundstellen, die eine eindeutige Wortfolge derselben Zeile belegt.

    Beide Listen enthalten (Schlüssel, Zeile). Eine Folge gilt nur, wenn sie auf der ganzen
    Seite in beiden Texten genau einmal vorkommt.
    """
    funde = defaultdict(set)
    for n in (2, 3, 4):
        orte = []
        for folge in (woerter, nachbarn):
            stellen = defaultdict(list)
            for i in range(len(folge) - n + 1):
                stellen[tuple(key for key, _ in folge[i : i + n])].append(i)
            orte.append(stellen)
        for key, stellen in orte[0].items():
            ziele = orte[1].get(key, [])
            # "RATE RATE" sagt nicht, welches der beiden Wörter gemeint ist.
            if len(stellen) != 1 or len(ziele) != 1 or len(set(key)) == 1:
                continue
            i, j = stellen[0], ziele[0]
            if woerter[i][1] == woerter[i + n - 1][1] and nachbarn[j][1] == nachbarn[j + n - 1][1]:
                for k in range(n):
                    funde[i + k].add(j + k)
    return funde


def _align(spans, lines, markdown, bounds, recovered, review):
    """Sucht je PDF-Wort die Fundstelle im Markdown. lines nennt die PDF-Zeile je Span."""
    start, end = bounds
    if start is not None and (bild := markdown.find("<!-- Start of picture text", start, end)) >= 0:
        if _POSSIBLE_PROMPT.search(" ".join(markdown[bild:end].split())):
            review.add("possible_baked_prompt")
        end = bild  # ein Wort im Bild ist nicht das Wort auf der Folie
    tokens = []
    if start is not None and not recovered:
        for zeile in re.compile(r"[^\n]+").finditer(markdown, start, end):
            for wort in _MD_WORT.finditer(markdown, *zeile.span()):
                if kern := _kern(wort[1] or ""):
                    lo, hi = wort.start() + kern[0], wort.start() + kern[1]
                    tokens.append((markdown[lo:hi].casefold(), zeile.start(), lo, hi))
    keys = []
    for span in spans:
        kern = _kern(span["text"])
        keys.append(span["text"][slice(*kern)].casefold() if kern else None)
    mit_kern = [i for i, key in enumerate(keys) if key is not None]
    folgen = _nachbarschaft(
        [(keys[i], lines[i]) for i in mit_kern], [(key, zeile) for key, zeile, _, _ in tokens]
    )
    funde = {mit_kern[i]: ziele for i, ziele in folgen.items()}
    positions = defaultdict(list)
    for i, (key, *_) in enumerate(tokens):
        positions[key].append(i)
    counts = Counter(keys)
    # Ein Notizwort darf nicht Teil eines Folienworts wie "RATE-Wert" sein.
    words = Counter(w for s in spans for w in re.findall(r"\w+", s["text"].casefold()))
    source = markdown[start:end] if start is not None and not recovered else ""
    md_words = Counter(re.findall(r"\w+", source.casefold()))
    for i, (span, key) in enumerate(zip(spans, keys, strict=True)):
        if len(positions[key]) == counts[key] == 1 and not (
            span["role"] == "prompt"
            and any(words[w] > 1 or md_words[w] > 1 for w in re.findall(r"\w+", key))
        ):
            funde.setdefault(i, set()).add(positions[key][0])
    belegt = Counter(ziel for ziele in funde.values() for ziel in ziele)
    for i, (span, key) in enumerate(zip(spans, keys, strict=True)):
        ziele = funde.get(i, set())
        lo = hi = None
        if recovered:
            status = "ocr_fallback"
        elif not positions[key]:
            status = "unmatched"
        elif len(ziele) == 1 and belegt[ziel := next(iter(ziele))] == 1:
            status = "exact"
            lo, hi = tokens[ziel][2:]
        else:
            status = "ambiguous"
        if span["role"] == "prompt" and status != "exact":
            review.add(f"prompt_{status}")
        span["markdown"] = {"status": status, "start": lo, "end": hi}


def _coords(rect):
    return [rect.x0, rect.y0, rect.x1, rect.y1]


def _key(rect):
    return tuple(round(x) for x in rect)


def _covered(rect, area):
    return (rect & area).get_area() > rect.get_area() / 2


def _highlighted(rect, area):
    # Wortboxen enthalten Ober- und Unterlängen und sind oft höher als der Markerstrich.
    return (rect.tl + rect.br) / 2 in area


def _content(page, number, marks, review):
    spans, lines = [], []
    quads = defaultdict(list)
    notes = defaultdict(list)
    unrotate = page.derotation_matrix

    def append(word, role, line):
        rect = fitz.Rect(word[:4]) * unrotate
        sid = f"p{number}-s{len(spans) + 1}"
        spans.append({"id": sid, "rect": _coords(rect), "text": word[4], "role": role})
        lines.append(line)
        return sid

    # get_text("words") enthält auch die Notizen, selbst über echtem Folientext.
    display = page.get_displaylist(annots=False)
    words = fitz.TextPage(display.get_textpage(flags=fitz.TEXTFLAGS_WORDS)).extractWORDS()
    if not words:
        review.add("no_native_text")
    for key, group in groupby(words, key=lambda w: w[5:7]):
        line = list(group)
        suspect = _POSSIBLE_PROMPT.search(" ".join(w[4] for w in line))
        if suspect:
            review.add("possible_baked_prompt")
        for word in line:
            append(word, "review" if suspect else "fact", key)

    for annot in page.annots() or []:
        key = _key(annot.rect)
        if annot.type[1] == "FreeText":
            ids = [append(w, "prompt", (annot.xref, *w[5:7])) for w in annot.get_text("words")]
            notes[key].append(ids)
        elif annot.type[1] in {"Highlight", "Underline", "StrikeOut", "Squiggly"}:
            points = annot.vertices or []
            quads[key].append(
                [fitz.Quad(points[i : i + 4]).rect for i in range(0, len(points) - 3, 4)]
            )

    for mark in marks:
        if mark["rolle"] != "Notiz":
            continue
        candidates = notes[_key(mark["rect"])]
        mark["span_ids"] = candidates[0] if len(candidates) == 1 else []
        if not mark["span_ids"] and mark.get("typ") != "Text":
            review.add(f"unresolved_note:{mark['id']}")
            for span in spans:
                if span["role"] == "fact" and _covered(
                    fitz.Rect(span["rect"]), fitz.Rect(mark["rect"])
                ):
                    span["role"] = "review"
    return spans, lines, quads


def _link(marks, spans, figures, quads, review):
    for mark in marks:
        mark["figure_ids"] = []
        if mark["rolle"] == "Notiz":
            if mark.get("status") == "review":
                review.add(f"note_action:{mark['id']}")
            continue
        rect = fitz.Rect(mark["rect"])
        areas = [rect]
        hit = _covered
        if mark["rolle"] == "Textmarker":
            hit = _highlighted
            if matches := quads.get(_key(rect)):
                areas = matches[0] if len(matches) == 1 else []
        mark["span_ids"] = [
            s["id"]
            for s in spans
            if s["role"] == "fact" and any(hit(fitz.Rect(s["rect"]), area) for area in areas)
        ]
        if mark["rolle"] == "Kasten":
            mark["figure_ids"] = [f["id"] for f in figures if _covered(fitz.Rect(f["rect"]), rect)]
        if not mark["span_ids"] and not mark["figure_ids"]:
            review.add(f"unresolved_mark:{mark['id']}")


def _page_index(page, number, marks, template, markdown, bounds, recovered):
    review = set()
    if bounds[0] is None:
        review.add("invalid_page_headers")
    if recovered:
        review.add("ocr_fallback")
    spans, lines, quads = _content(page, number, marks, review)
    _align(spans, lines, markdown, bounds, recovered, review)
    figures = [
        {"id": f"p{number}-f{i}", "rect": _coords(rect)}
        for i, rect in enumerate(grafik_teile(page, template), 1)
    ]
    if any(fitz.Rect(f["rect"]).get_area() >= 0.8 * page.rect.get_area() for f in figures):
        review.add("possible_scan")
    _link(marks, spans, figures, quads, review)
    return {
        "page": number,
        "width": page.cropbox.width,
        "height": page.cropbox.height,
        "rotation": page.rotation,
        "ocr_fallback": recovered,
        "markdown": {"start": bounds[0], "end": bounds[1]},
        "spans": spans,
        "figures": figures,
        "marks": marks,
        "review": sorted(review),
    }


def build_index(pdf_path: str, document_id: str, markdown: str, recovered: set[int], marks: list):
    """Verknüpft native PDF-Wörter mit Markierungen und Markdown, ohne OCR zu erfinden.

    Nur die Seiten in recovered sind nullbasiert. IDs gelten innerhalb der PDF-Revision.
    """
    by_page = defaultdict(list)
    for mark in marks:
        by_page[mark["seite"]].append(dict(mark))
    with open(pdf_path, "rb") as source:
        revision = hashlib.file_digest(source, "sha256").hexdigest()
    with fitz.open(pdf_path) as doc:
        template = template_pfade(doc)
        ranges = _page_ranges(markdown, doc.page_count)
        pages = [
            _page_index(page, n, by_page[n], template, markdown, ranges[n - 1], n - 1 in recovered)
            for n, page in enumerate(doc.pages(), 1)
        ]
    return {"schema_version": 1, "document_id": document_id, "revision": revision, "pages": pages}
