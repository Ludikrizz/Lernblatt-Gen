"""Rendert Folienseiten -> PNG und croppt auf den echten Inhalt.

Der Crop ist der wichtigste Qualitaets-Hebel: sonst steht der Folien-Titel
doppelt zur eigenen Ueberschrift und ringsum bleibt Layout-Weiss. Er kommt jetzt
aus der PDF-Geometrie (lernblatt.sheet.slides), nicht aus festen Prozentwerten — kein
Titel-Sliver mehr, kein internes Weiss.

  uv run lernblatt crop --pdf DECK.pdf --pages 11,19,20 --out DIR --prefix VL03
      [--keep-title] [--full] [--top 0.05] [--bottom 0] [--left 0] [--right 0]
      [--dpi 150] [--pad 6]

--keep-title  Titelband behalten (Default: exakt an seiner Unterkante abschneiden)
--full        gar nicht croppen, ganze Folienseite
--top/...     manuelle Nachkorrektur in Anteilen der Auto-Box (Kalibrierungsknopf)

PDF-Annotationen werden standardmäßig nicht gerendert: Markierungsrahmen sind
Arbeitsanweisungen, kein Folieninhalt.
"""

import argparse
import io
import os
import sys
from collections import Counter
from functools import cache

import pymupdf

from lernblatt.sheet.dubletten import merke_crop
from lernblatt.sheet.slides import (
    FUSSZEILE,
    anteil_drin,
    content_rect,
    figures,
    huelle,
    ohne_hintergrund,
    page_title,
    render,
    template_pfade,
    textbloecke,
    title_cut,
)


def _geteilt(zeilen, r):
    """Steht der Textblock teils im Crop und teils draußen? Eine nur berührte Zeile zählt nicht."""
    drin = draussen = False
    for z, _ in zeilen:
        breit = min(z.x1, r.x1) - max(z.x0, r.x0)
        hoch = min(z.y1, r.y1) - max(z.y0, r.y0)
        if min(breit, hoch) <= 0 or hoch < z.height / 2:
            draussen = True
        elif breit < 0.9 * z.width:
            return True  # die Zeile endet mitten im Text
        else:
            drin = True
    return drin and draussen


def _angeschnittene_seiten(page, r, template):
    """Seiten des Crops, über die etwas Sichtbares hinausläuft.

    Ein Rechteck aus der PDF reicht dafür nicht: Es enthält auch den weißen Rand eines
    Bilds. Verglichen werden deshalb die Pixel knapp vor und knapp hinter der Kante.
    Logo und Linie im Kopf der Folie zählen nicht.
    """
    k, rand = 2, 1.5  # Pixel je pt, Abstand zur Kante in pt
    seiten = {
        "oben": (r.x0, r.y0 - rand, r.x1, r.y0 + rand),
        "unten": (r.x0, r.y1 - rand, r.x1, r.y1 + rand),
        "links": (r.x0 - rand, r.y0, r.x0 + rand, r.y1),
        "rechts": (r.x1 - rand, r.y0, r.x1 + rand, r.y1),
    }
    vorlage = [pymupdf.Rect(t) for t in template]
    vorlage = [t for t in vorlage if t.y1 < page.rect.height / 5]
    out = []
    for name, streifen in seiten.items():
        clip = pymupdf.Rect(streifen)
        if clip not in page.rect:  # am Folienrand geht nichts weiter
            continue
        pix = page.get_pixmap(
            matrix=pymupdf.Matrix(k, k), clip=clip, colorspace="gray", annots=False
        )
        zeilen = [
            pix.samples[y * pix.stride : y * pix.stride + pix.width] for y in range(pix.height)
        ]
        quer = name in {"links", "rechts"}
        if quer:
            zeilen = list(zip(*zeilen, strict=True))
        frei = [
            not any(
                t.y0 - 1 <= pos <= t.y1 + 1 and t.x0 <= clip.x1 and t.x1 >= clip.x0
                if quer
                else t.x0 - 1 <= pos <= t.x1 + 1 and t.y0 <= clip.y1 and t.y1 >= clip.y0
                for t in vorlage
            )
            for pos in ((clip.y0 if quer else clip.x0) + i / k for i in range(len(zeilen[0])))
        ]
        grund = Counter(v for z in zeilen for v in z).most_common(1)[0][0]
        spalten = zip(*zeilen, strict=True)
        if any(
            f and all(abs(v - grund) > 60 for v in s) for f, s in zip(frei, spalten, strict=True)
        ):
            out.append(name)
    return out


def zerschnitten(page, r, template=frozenset()):
    """[Meldung] für Textblöcke und Zeichnungen, die das Rechteck durchtrennt.

    Geht der Satz draußen weiter, wird er im Lernblatt zu einem angefangenen Satz oder einer
    Formel ohne ihren Bezug. Das ist der häufigste Grund für unbrauchbare Ausschnitte.
    """
    out = []
    for zeilen in textbloecke(page.get_textpage()):
        if zeilen[0][0].y0 < page.rect.height * FUSSZEILE and _geteilt(zeilen, r):
            txt = " ".join(t for _, t in zeilen)
            drin = anteil_drin(huelle(z for z, _ in zeilen), r)
            out.append(f"Textblock nur zu {drin * 100:.0f}% drin: {txt[:60]!r}")
    if seiten := _angeschnittene_seiten(page, r, template):
        out.append(f"Schrift oder Grafik läuft über den Rand: {', '.join(seiten)}")
    return out


@cache
def _template(pdf, _stand):
    """Merkt sich die Vorlage je PDF, denn ein Build rendert viele Crops aus einem Deck."""
    with pymupdf.open(pdf) as doc:
        return template_pfade(doc)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="lernblatt crop")
    ap.add_argument("--pdf", required=True)
    ap.add_argument("--pages", required=True, help="Komma-Liste, z.B. 11,19,20")
    ap.add_argument("--out", required=True)
    ap.add_argument("--prefix", required=True)
    ap.add_argument("--keep-title", action="store_true")
    ap.add_argument("--full", action="store_true")
    ap.add_argument(
        "--figuren",
        action="store_true",
        help="je Diagramm/Tabelle/Bild ein eigenes PNG statt einem Bild je Folie",
    )
    ap.add_argument(
        "--tol",
        type=float,
        default=25.0,
        help="Zusammenfass-Abstand der Vektorpfade (nur --figuren)",
    )
    for side in ("top", "bottom", "left", "right"):
        ap.add_argument(f"--{side}", type=float, default=0.0)
    ap.add_argument("--dpi", type=int, default=150)
    ap.add_argument(
        "--pad",
        type=int,
        default=None,
        help="Polster in pt; Default 6, mit --rect 0 — sonst faengt der Crop den Rahmen der Markierung mit ein",
    )
    ap.add_argument(
        "--rect",
        help="feste Box 'x0,y0,x1,y1' in PDF-Punkten statt "
        "Auto-Crop — das Crop-Rechteck aus "
        "markierungen.md kommt hier rein",
    )
    a = ap.parse_args(argv)
    if a.pad is None:
        a.pad = 0 if a.rect else 6
    os.makedirs(a.out, exist_ok=True)

    doc = pymupdf.open(a.pdf)
    template = _template(a.pdf, os.path.getmtime(a.pdf))
    for s in [x.strip() for x in a.pages.split(",") if x.strip()]:
        p = int(s)
        if not 1 <= p <= doc.page_count:
            print(f"WARN Seite {p}: Deck hat {doc.page_count} Seiten")
            continue
        page = doc[p - 1]
        if not a.full:
            ohne_hintergrund(page, template)
        if a.figuren:
            figs = figures(page, tol=a.tol)
            if not figs:
                print(
                    f"WARN Seite {p}: keine Figur gefunden — ohne --figuren "
                    f"rendern oder --tol senken"
                )
            for i, (art, r) in enumerate(figs, 1):
                target = os.path.join(a.out, f"{a.prefix}-{p}-{i}_{art}.png")
                render(page, target, dpi=a.dpi, clip=r)
                merke_crop(target, a.pdf, page, r, zerschnitten(page, r, template))
                print(
                    f"OK {os.path.basename(target)} "
                    f"{round(r.width * a.dpi / 72)}x{round(r.height * a.dpi / 72)}px "
                    f"({100 * r.get_area() / page.rect.get_area():.0f}% der Folie)"
                )
            continue
        if a.rect:
            # Feste Box: der Nutzer hat im PDF markiert, wo die Grafik sitzt.
            # Auto-Crop wuerde diese Ansage ueberschreiben.
            x0, y0, x1, y1 = (float(v) for v in a.rect.split(","))
            r = pymupdf.Rect(x0 - a.pad, y0 - a.pad, x1 + a.pad, y1 + a.pad) & page.rect
        elif a.full:
            r = page.rect
        else:
            r = content_rect(page, cut_title=not a.keep_title, pad=a.pad, template=template)
        if any((a.top, a.bottom, a.left, a.right)):  # manuelle Nachkorrektur
            w, h = r.width, r.height
            r = pymupdf.Rect(
                r.x0 + w * a.left, r.y0 + h * a.top, r.x1 - w * a.right, r.y1 - h * a.bottom
            )
        target = os.path.join(a.out, f"{a.prefix}-{p}.png")
        render(page, target, dpi=a.dpi, clip=r)
        schnitte = zerschnitten(page, r, template)
        merke_crop(target, a.pdf, page, r, schnitte)
        px = (round(r.width * a.dpi / 72), round(r.height * a.dpi / 72))
        # Breitenanteil, nicht Flaechenanteil: er geht direkt als anteil= in pic().
        # So ist das Bild im Lernblatt so breit wie auf der Folie.
        anteil = r.width / page.rect.width
        drin = (
            ""
            if (a.full or a.rect or a.keep_title or title_cut(page, template))
            else "  ACHTUNG Titel bleibt im Bild (Inhalt steht daneben)"
        )
        print(
            f"OK {os.path.basename(target)} {px[0]}x{px[1]}px "
            f"| anteil={anteil:.2f} (so breit wie auf der Folie) "
            f"| Titel: {page_title(page, 60)!r}{drin}"
        )
        for m in schnitte:
            print(f"   WARN {m}")
    doc.close()


if __name__ == "__main__":
    # Folientext enthaelt Umlaute und Mathe-Zeichen; ohne das bricht die Ausgabe
    # unter Windows an der Konsolen-Codepage ab.
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    main()
