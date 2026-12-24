"""Extrahiert Text lokal + baut die Folien-Titel-Map. Token-sparsam: laedt nichts
in den Context, schreibt nur nach data/<Fach>/work/cache/.

    lernblatt extract "<Fach>"

Parser ist **pdf-inspector** (Rust, MIT, lokal, kein Modell, keine Kosten):
- `extract_pages_markdown` liefert Markdown je Seite (Ueberschriften, Listen,
  Tabellen) statt roher Textzeilen.
- `extract_text_with_positions` liefert Schriftgroesse und Position je Textstueck.
  Daraus kommt der Folien-Titel = groesste Schrift ganz oben. Die alte Heuristik
  "erste Textzeile" lieferte in einem Testkurs auf 669/671 Seiten nur die Seitenzahl.

Folgeseiten mit gleichem Titel werden zu einem Thema zusammengefasst; die letzte
Seite ist die finale Animations-Bau-Stufe.
"""

import hashlib
import io
import json
import os
import re
import sys
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path
from tempfile import NamedTemporaryFile

import pdf_inspector as pi

from lernblatt.analysis import annotations, regions
from lernblatt.paths import cache, kursordner, prefix_fuer_datei, quellen

SIZE_TOL = 0.6  # pt Toleranz, damit mehrzeilige Titel zusammenbleiben
GAP = 2.2  # Zeilenabstand > GAP * Schriftgroesse => nicht mehr Titel
OCR_VISUAL_WORDS = 30  # wenig Text + grosse Grafik => OCR-Fallback pruefen
# PyMuPDF4LLM markiert OCR aus Fotos, Karten und Screenshots als Bildtext. Der
# ist meist Rauschen ("SI Bi 5 Yt Jh") und darf den Seitenvergleich nicht gewinnen.
BILDTEXT = re.compile(r"<!-- Start of picture text -->.*?<!-- End of picture text -->", re.S)


def _fliesstext_woerter(md):
    """Wortzahl ohne OCR-Bildtext. Massstab fuer Erstpass gegen OCR-Fallback."""
    return len(BILDTEXT.sub(" ", md or "").split())


def _titel_und_text(pdf):
    """{Seite (1-basiert): (Titel, [Zeile unter dem Titel])}. Titel = groesste Schrift,
    oberste Zeile; y ist bottom-up, grosses y = weit oben. Bild-Platzhalter (item_type
    'image', font_size 0) sind kein Text und fallen raus."""
    by_page = {}
    for it in pi.extract_text_with_positions(pdf):
        by_page.setdefault(it.page, []).append(it)
    out = {}
    for p, its in by_page.items():
        text = [i for i in its if i.item_type == "text"]
        cand = [i for i in text if len(i.text.strip()) > 1]
        if not cand:
            out[p] = "", []
            continue
        mx = max(i.font_size for i in cand)
        same = sorted((i for i in cand if i.font_size >= mx - SIZE_TOL), key=lambda i: (-i.y, i.x))
        parts, last = [], None
        for c in same:  # mehrzeilige Titel ja, Seitenmitte nein
            if last is not None and last - c.y > mx * GAP:
                break
            parts.append(c)
            last = c.y
        zeilen = {}
        for i in sorted((i for i in text if i not in parts), key=lambda i: (-i.y, i.x)):
            zeilen.setdefault(round(i.y), []).append(i.text.strip())
        out[p] = (
            " ".join(c.text.strip() for c in parts)[:90],
            [" ".join(z) for z in zeilen.values()],
        )
    return out


def page_titles(pdf):
    """{Seite (1-basiert): Titel}."""
    return {p: titel for p, (titel, _) in _titel_und_text(pdf).items()}


def _key(t):
    return t.lower().rstrip(" .:0123456789")


def folien_themen(pdf):
    """[(Titel, [Seiten])]. Die letzte Seite ist die finale Animations-Bau-Stufe.

    Eine Folgeseite mit gleichem Titel ist nur dann eine Bau-Stufe, wenn sie Text und
    Bilder der vorigen enthält. Manche Kurse schreiben dieselbe Kapitelüberschrift auf jede Folie. Dann
    unterscheidet die erste Zeile unter dem Titel die Themen.
    """
    import pymupdf

    with pymupdf.open(pdf) as doc:
        n = doc.page_count
        bilder = [{i["digest"] for i in s.get_image_info(hashes=True)} for s in doc.pages()]
    seiten = _titel_und_text(pdf)
    # Kopf- und Fußzeilen stehen auf fast jeder Seite und sagen nichts über den Inhalt.
    haeufig = Counter(z for _, zeilen in seiten.values() for z in set(zeilen))
    grenze = max(3, 0.5 * n)
    bloecke = []  # [Titel, Seiten, erste Zeile, Wörter der letzten Seite]
    for p in range(1, n + 1):
        titel, zeilen = seiten.get(p, ("", []))
        inhalt = [z for z in zeilen if haeufig[z] < grenze and re.search(r"[^\W\d_]{2}", z)]
        worte = {w for z in inhalt for w in re.findall(r"[^\W\d_]{2,}", z.lower())}
        if bloecke and titel and _key(titel) == _key(bloecke[-1][0]):
            vorher = bloecke[-1][3]
            if len(vorher & worte) >= 0.9 * len(vorher) and bilder[p - 2] <= bilder[p - 1]:
                bloecke[-1][1].append(p)
                bloecke[-1][2] = bloecke[-1][2] or (inhalt[0] if inhalt else "")
                bloecke[-1][3] = worte
                continue
        bloecke.append([titel, [p], inhalt[0] if inhalt else "", worte])
    gleiche = Counter(_key(titel) for titel, *_ in bloecke)
    return [
        (f"{titel} · {zeile[:60]}" if titel and zeile and gleiche[_key(titel)] > 1 else titel, ps)
        for titel, ps, zeile, _ in bloecke
    ]


def _visual_pages(pdf, pages):
    """0-basierte Seiten mit wenig Text und grossem Raster-/Vektorinhalt."""
    import pymupdf

    out = set()
    with pymupdf.open(pdf) as doc:
        for extracted in pages:
            if len((extracted.markdown or "").split()) >= OCR_VISUAL_WORDS:
                continue
            page = doc[extracted.page]
            area = page.rect.get_area()
            has_image = bool(page.get_image_info())
            has_graphic = any(d["rect"].get_area() > area * 0.03 for d in page.get_drawings())
            if has_image or has_graphic:
                out.add(extracted.page)
    return out


def tessdata():
    """Findet deutsche/englische Tesseract-Daten ohne globale PATH-Annahme."""
    candidates = [
        os.environ.get("TESSDATA_PREFIX"),
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "Tesseract-OCR", "tessdata"),
        os.path.join(os.environ.get("PROGRAMFILES", ""), "Tesseract-OCR", "tessdata"),
    ]
    for candidate in candidates:
        if candidate and os.path.exists(os.path.join(candidate, "eng.traineddata")):
            os.environ["TESSDATA_PREFIX"] = candidate
            return candidate
    return None


def _ocr_markdown(pdf, page_numbers):
    """{Seite: Markdown}; RapidOCR zuerst, Tesseract für Seiten ohne Ergebnis.

    Gemessen an 2 Kursen: RapidOCR liest in Diagrammen 91 bis 96 % der Wörter,
    Tesseract rund 66 %.
    """
    if not page_numbers:
        return {}, []
    errors, recovered = [], {}

    def run(callback, wanted, language):
        import pymupdf
        import pymupdf4llm
        from pymupdf4llm.ocr import OCRMode

        doc = pymupdf.open(pdf)
        # Der Import von pymupdf4llm stellt das prozessweit um. Danach wären die Zeilen
        # niedriger und die Crops enger als bei `lernblatt annots`.
        pymupdf.TOOLS.unset_quad_corrections(True)
        try:
            chunks = pymupdf4llm.to_markdown(
                doc,
                pages=sorted(wanted),
                page_chunks=True,
                use_ocr=OCRMode.FORCE_KEEP_OLD,
                ocr_language=language,
                ocr_function=callback,
                show_progress=False,
            )
        finally:
            pymupdf.TOOLS.unset_quad_corrections(False)
            doc.close()
        if not isinstance(chunks, list):
            raise ValueError("OCR hat keine einzelnen Seiten geliefert")
        for chunk in chunks:
            page = chunk["metadata"]["page_number"] - 1
            text = (chunk.get("text") or "").strip()
            if text:
                recovered[page] = text

    try:
        from pymupdf4llm.ocr import rapidocr_api

        run(rapidocr_api.exec_ocr, page_numbers, "eng")
    except Exception as exc:
        errors.append(f"RapidOCR: {exc}")
    missing = set(page_numbers) - set(recovered)
    daten = tessdata()
    if missing and daten:
        try:
            from pymupdf4llm.ocr import tesseract_api

            language = (
                "deu+eng" if os.path.exists(os.path.join(daten, "deu.traineddata")) else "eng"
            )
            run(tesseract_api.exec_ocr, missing, language)
        except Exception as exc:
            errors.append(f"Tesseract: {exc}")
    return recovered, errors


def _wortmenge(text):
    return Counter(w for w in re.findall(r"[^\W_]+", text.casefold()) if len(w) > 1)


def _bilder(pdf):
    """{Seite (0-basiert): [Rechteck]} für Bilder über 2 % der Seite, ohne Logos."""
    import pymupdf

    funde, haeufig = {}, Counter()
    with pymupdf.open(pdf) as doc:
        for page in doc.pages():
            for bild in page.get_image_info(hashes=True):
                haeufig[bild["digest"]] += 1
                r = pymupdf.Rect(bild["bbox"]) & page.rect
                if r.get_area() > 0.02 * page.rect.get_area():
                    funde.setdefault(page.number, {})[tuple(r)] = bild["digest"]
    return {
        seite: rechtecke
        for seite, bilder in funde.items()
        if (rechtecke := [r for r, digest in bilder.items() if haeufig[digest] < 6])
    }


def _lies_bilder(pdf, bilder):
    """{Seite: [Text je Bild]} mit RapidOCR. 100 dpi liest im Test am besten."""
    import pymupdf
    from rapidocr import RapidOCR

    motor = RapidOCR(params={"Global.log_level": "error"})
    texte = {}
    with pymupdf.open(pdf) as doc:
        for seite, rechtecke in bilder.items():
            for r in rechtecke:
                pix = doc[seite].get_pixmap(dpi=100, clip=pymupdf.Rect(r), annots=False)
                zeilen = getattr(motor(pix.tobytes("png")), "txts", None) or []
                texte.setdefault(seite, []).append("\n".join(zeilen))
    return texte


def mit_bildtext(markdown, texte):
    """Hängt den Text eines Bilds an, wenn mehr als 30 % seiner Wörter auf der Seite fehlen.

    Sonst stünde Text doppelt da, den die PDF oder der OCR-Fallback schon liefert.
    """
    vorhanden = _wortmenge(markdown)
    for text in texte:
        text = text.replace("<!--", "").replace("-->", "")  # sonst täuscht ein Bild eine Seite vor
        worte = _wortmenge(text)
        if (worte - vorhanden).total() > 0.3 * worte.total():
            markdown += f"\n\n<!-- Start of picture text -->\n{text}\n<!-- End of picture text -->"
            vorhanden += worte
    return markdown


def write_markdown(pdf, dest):
    """pdf-inspector zuerst; PyMuPDF4LLM-OCR nur für Problemseiten, Bildtext auf jeder Seite."""
    res = pi.extract_pages_markdown(pdf)
    required = {page - 1 for page in res.pages_needing_ocr}
    visual = _visual_pages(pdf, res.pages)
    candidates = required | visual
    ocr, errors = _ocr_markdown(pdf, candidates)
    bildtexte, bilder = {}, _bilder(pdf)
    if bilder:
        try:
            bildtexte = _lies_bilder(pdf, bilder)
        except Exception as exc:
            errors.append(f"Bildtext: {exc}")
    recovered, parts = set(), []
    for page in res.pages:
        fast = (page.markdown or "").strip()
        fallback = ocr.get(page.page, "")
        if _fliesstext_woerter(fallback) > _fliesstext_woerter(fast):
            fast = fallback
            recovered.add(page.page)
        fast = mit_bildtext(fast, bildtexte.get(page.page, []))
        parts.append(f"<!-- Seite {page.page + 1} -->\n{fast}\n")
    with open(dest, "w", encoding="utf-8") as fh:
        fh.write("\n".join(parts))
    return len(res.pages), recovered, errors


def _inhalt(index):
    """Je Seite alles, was den Text oder die Markierungen im Blatt ändert."""
    return [
        (
            " ".join(s["text"] for s in page["spans"]),
            [(m["rolle"], m["text"], m["crop"]) for m in page["marks"]],
        )
        for page in index["pages"]
    ]


def geaenderte_seiten(alt, neu):
    """(geänderte alte Seiten, geänderte neue Seiten). Verschobene Seiten zählen nicht."""
    a, b = ([repr(s) for s in _inhalt(index)] for index in (alt, neu))
    weg, dazu = [], []
    for art, a0, a1, b0, b1 in SequenceMatcher(None, a, b, False).get_opcodes():
        if art != "equal":
            weg += range(a0 + 1, a1 + 1)
            dazu += range(b0 + 1, b1 + 1)
    return weg, dazu


def _melde_aenderung(fach, document_id, alt, neu):
    """Nennt nach einer neuen Folienfassung die Seiten und die betroffenen Abschnitte."""
    weg, dazu = geaenderte_seiten(alt, neu)
    if not weg and not dazu:
        return
    spur = Path(cache(fach, "spur.json"))
    eintraege = json.loads(spur.read_text(encoding="utf-8")) if spur.is_file() else {}
    orte = {f"{document_id.split('_', 1)[1]} p{seite}" for seite in weg}
    abschnitte = {
        e["abschnitt"]: None
        for ort, e in eintraege.items()
        if ort.rsplit(" ", 1)[0] in orte and e["abschnitt"]
    }
    print(f"  GEÄNDERT {document_id}: bisherige Seiten {weg or '-'}, neue Seiten {dazu or '-'}")
    if abschnitte:
        print(f"    Im Lernblatt prüfen: {', '.join(abschnitte)}")


def extract_document(fach, path, document_id):
    """Erzeugt Markdown und den privaten Seitenindex aus derselben PDF-Version."""
    dest = cache(fach, "text", f"{document_id}.md")
    index_path = Path(cache(fach, "regions", f"{document_id}.json"))
    try:
        vorher = json.loads(index_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        vorher = None
    # Bei einem abgebrochenen Lauf darf kein alter Index neben neuem Markdown stehen.
    index_path.unlink(missing_ok=True)
    with open(path, "rb") as source:
        revision = hashlib.file_digest(source, "sha256").hexdigest()
    count, recovered, errors = write_markdown(path, dest)
    markdown = Path(dest).read_text(encoding="utf-8")
    marks, seiten = annotations.lies(path)
    index = regions.build_index(path, document_id, markdown, recovered, marks)
    if index["revision"] != revision or len(index["pages"]) != count:
        raise ValueError(f"{document_id}: PDF und Seitenindex stimmen nicht überein")
    for page, seite in zip(index["pages"], seiten, strict=True):
        if hinweis := seite.get("review"):
            page["review"].append(hinweis)
    index["markdown_sha256"] = hashlib.sha256(markdown.encode("utf-8")).hexdigest()
    with NamedTemporaryFile(dir=index_path.parent, delete=False) as tmp:
        temp_path = Path(tmp.name)
    try:
        temp_path.write_text(
            json.dumps(index, ensure_ascii=False, sort_keys=True), encoding="utf-8"
        )
        temp_path.replace(index_path)
    finally:
        temp_path.unlink(missing_ok=True)
    if vorher and vorher["revision"] != revision:
        _melde_aenderung(fach, document_id, vorher, index)
    review = [p["page"] for p in index["pages"] if p["review"]]
    return count, recovered, errors, len(markdown.split()), review


def main(fach):
    if not quellen(fach):
        sys.exit(f"FEHLER: keine PDFs unter {kursordner(fach)}/sources/ gefunden")
    decks, warn = [], []

    for d, pre in quellen(fach):
        unter = os.path.basename(d)
        print(f"=== {unter} ===")
        pdfs = (
            sorted(f for f in os.listdir(d) if f.lower().endswith(".pdf"))
            if os.path.isdir(d)
            else []
        )
        if not pdfs:
            print(f"  ({unter} fehlt oder leer)")
            continue
        for name in pdfs:
            path, base = f"{d}/{name}", os.path.splitext(name)[0]
            file_pre = prefix_fuer_datei(name, pre)
            document_id = f"{file_pre}_{base}"
            n, recovered, ocr_errors, words, review = extract_document(fach, path, document_id)
            cls = pi.classify_pdf(path)
            flag = ""
            if cls.pdf_type != "text_based":
                flag = f"  TYP={cls.pdf_type}"
                warn.append(f"{pre}_{base}: {cls.pdf_type} (conf {cls.confidence:.2f})")
            if recovered:
                flag += f"  OCR={len(recovered)}"
            for error in ocr_errors:
                warn.append(f"{pre}_{base}: OCR-Fallback {error}")
            if review:
                warn.append(f"{document_id}: regions/{document_id}.json prüfen (Seiten {review})")
            print(f"  {file_pre}_{base}.md  pages={n} words={words}{flag}")
            if file_pre == "VL":
                decks.append((base, path, n))

    mp = cache(fach, "slide_titles.txt")
    print(f"=== Folien-Titel -> {mp} ===")
    ges = them = 0
    with open(mp, "w", encoding="utf-8") as fh:
        fh.write("# Ein Thema je Zeile. 'final pN' = vollstaendige Animations-Bau-Stufe.\n")
        for base, path, n in decks:
            blocks = folien_themen(path)
            ges += n
            them += len(blocks)
            fh.write(f"\n### {base} ({n} Seiten, {len(blocks)} Themen)\n")
            for titel, pages in blocks:
                span = (
                    f"p{pages[0]}"
                    if len(pages) == 1
                    else f"p{pages[0]}-{pages[-1]} (final p{pages[-1]})"
                )
                fh.write(f"{span}: {titel}\n")
    print(f"{ges} Seiten -> {them} Themen.")
    for w in warn:
        print(f"WARN {w}")
    print("Naechste Schritte: Klausur-Zusammenfassung in cache/text/KL_*.md lesen,")
    print(
        f"slide_titles.txt zu Themen verdichten, Tabelle in data/{fach}/work/planning/themenliste.md."
    )


def _testdeck(path):
    """Kleines Foliendeck auf Platte, damit der Selbsttest ohne Kursmaterial
    laeuft: Titel gross oben, Fliesstext, Umlaute, eine Bau-Stufe."""
    import pymupdf

    doc = pymupdf.open()
    seiten = [
        ("Einfuehrung", ["Erster Punkt"]),
        ("Einfuehrung", ["Erster Punkt", "Zweiter Punkt"]),
        ("Regression als Grundlage", ["Gerade durch die Datenpunkte legen"]),
        ("Gradient descent mechanism (steps)", ["Schrittweite und Lernrate"]),
        ("Organisation", ["Vorlesung im Hörsaal 3, Übung montags"]),
    ]
    for nr, (titel, zeilen) in enumerate(seiten, 1):
        p = doc.new_page(width=720, height=540)
        p.insert_text((40, 60), titel, fontsize=28)
        for i, z in enumerate(zeilen):
            p.insert_text((40, 130 + i * 24), z, fontsize=14)
        p.insert_text((680, 525), str(nr), fontsize=10)
    doc.save(path)
    doc.close()


def _selftest():
    from tempfile import TemporaryDirectory

    with TemporaryDirectory() as tmp:
        pdf = f"{tmp}/deck.pdf"
        _testdeck(pdf)
        titles = page_titles(pdf)
        assert titles[3] == "Regression als Grundlage", titles
        assert titles[4] == "Gradient descent mechanism (steps)", titles[4]
        assert not any(t.startswith("[Image") for t in titles.values()), "Bild-Platzhalter im Titel"
        themen = folien_themen(pdf)
        assert themen[0] == ("Einfuehrung", [1, 2]), themen
        res = pi.extract_pages_markdown(pdf)
        assert res.pages[2].markdown.strip(), "Seite 3 ohne Markdown"
        assert "Hörsaal" in pi.extract_pages_markdown(pdf, [4]).pages[0].markdown, (
            "Umlaut-Encoding kaputt"
        )

    from PIL import Image, ImageDraw

    with TemporaryDirectory() as tmp:
        scan = f"{tmp}/scan.pdf"
        dest = f"{tmp}/scan.md"
        image = Image.new("RGB", (1000, 400), "white")
        ImageDraw.Draw(image).text((50, 120), "OCR erkennt Text 123", fill="black", font_size=48)
        image.save(scan, "PDF", resolution=150)
        _, recovered, errors = write_markdown(scan, dest)
        output = open(dest, encoding="utf-8").read()
        assert recovered and "OCR erkennt Text 123" in output, (recovered, errors, output)
    print(
        f"selftest ok - {len(themen)} Themen aus {len(titles)} Seiten, Umlaute ok, OCR-Fallback ok"
    )


def cli(argv):
    """lernblatt extract <Fach> | --selftest"""
    if "--selftest" in argv:
        _selftest()
    elif not argv:
        sys.exit('Fachname als Argument noetig, z.B. lernblatt extract "Mein Fach"')
    else:
        main(argv[0])


if __name__ == "__main__":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    cli(sys.argv[1:])
