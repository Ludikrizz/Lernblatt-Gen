"""Seitenindex in ungedrehten, CropBox-relativen PDF-Punkten.

Markdown-Bereiche sind halboffene Zeichenintervalle im gesamten Eingabestring.
Nur ein exakter Treffer eines Prompt-Spans darf beim Zählen ausgeblendet werden.
"""

import hashlib
import re
from collections import Counter, defaultdict
from itertools import groupby

import pymupdf as fitz

from lernblatt.analysis.annotations import grafik_teile, template_pfade

_PAGE = re.compile(r"^<!-- Seite (\d+) -->\r?\n", re.M)
_POSSIBLE_PROMPT = re.compile(
    r"\b(?:prompt\s*:|quicknotes\b|lern(?:blatt|zettel)\b|bitte\b|"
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


def _align(spans, markdown, bounds, recovered, review):
    start, end = bounds
    positions = defaultdict(list)
    if start is not None and not recovered:
        for match in re.compile(r"\S+").finditer(markdown, start, end):
            positions[match[0]].append(match.span())
    counts = Counter(s["text"] for s in spans)
    # "RATE" und "Rate." können dieselbe Stelle nach Markdown-Konvertierung meinen.
    words = Counter(w for s in spans for w in re.findall(r"\w+", s["text"].casefold()))
    source = markdown[start:end] if start is not None and not recovered else ""
    md_words = Counter(re.findall(r"\w+", source.casefold()))
    for span in spans:
        text = span["text"]
        hits = positions[text]
        lo = hi = None
        if recovered:
            status = "ocr_fallback"
        elif not hits:
            status = "unmatched"
        elif len(hits) > 1 or counts[text] > 1:
            status = "ambiguous"
        elif span["role"] == "prompt" and any(
            words[w] > 1 or md_words[w] > 1 for w in re.findall(r"\w+", text.casefold())
        ):
            status = "ambiguous"
        else:
            status = "exact"
            lo, hi = hits[0]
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
    spans = []
    quads = defaultdict(list)
    notes = defaultdict(list)
    unrotate = page.derotation_matrix

    def append(word, role):
        rect = fitz.Rect(word[:4]) * unrotate
        sid = f"p{number}-s{len(spans) + 1}"
        spans.append({"id": sid, "rect": _coords(rect), "text": word[4], "role": role})
        return sid

    # get_text("words") enthält auch die Notizen, selbst über echtem Folientext.
    display = page.get_displaylist(annots=False)
    words = fitz.TextPage(display.get_textpage(flags=fitz.TEXTFLAGS_WORDS)).extractWORDS()
    if not words:
        review.add("no_native_text")
    for _, group in groupby(words, key=lambda w: w[5:7]):
        line = list(group)
        suspect = _POSSIBLE_PROMPT.search(" ".join(w[4] for w in line))
        if suspect:
            review.add("possible_baked_prompt")
        for word in line:
            append(word, "review" if suspect else "fact")

    for annot in page.annots() or []:
        key = _key(annot.rect)
        if annot.type[1] == "FreeText":
            ids = [append(w, "prompt") for w in annot.get_text("words")]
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
    return spans, quads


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
    spans, quads = _content(page, number, marks, review)
    _align(spans, markdown, bounds, recovered, review)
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
