"""HTML-Builder fuer Lernblaetter: 1 scrollbarer Foliensatz, zentriert, mit
A4-Marker links. Bilder werden relativ verlinkt, save(bundle=True) bettet sie
als base64 ein (eine Datei zum Verschicken).

Stil-Spez: docs/html-style-guide.md.
"""

import base64
import hashlib
import html
import json
import os
import re
import unicodedata
from contextlib import contextmanager
from functools import cache
from pathlib import Path

from PIL import Image

from lernblatt.paths import ausgabe, kursordner

# Platzhalter im Body; save() ersetzt ihn durch relativen Pfad oder data:-URI.
IMG_MARKE = "\x00IMG\x00"

# Laengen von kurz nach lang, dazu der Zusatz im Browser-Titel. Der Browser schlaegt
# den Titel als PDF-Namen vor, ohne Zusatz ueberschreiben sich die Drucke.
PROFILE = {"kurz": " (kurz)", "standard": "", "ausfuehrlich": " (ausführlich)"}


def _profil_pruefen(*namen):
    falsch = sorted(set(namen) - set(PROFILE))
    if falsch or not namen:
        raise ValueError(f"Länge fehlt oder unbekannt {falsch}, erlaubt: {', '.join(PROFILE)}")


def b64_of(path):
    return base64.b64encode(open(path, "rb").read()).decode()


# Unveraenderte Originaldateien. Die Lizenz verbietet den Namen "Source" fuer
# geaenderte Fassungen, deshalb kein Subsetting. Lexend hat keine griechischen
# Buchstaben, der Browser nimmt dafuer Source Sans 3.
SCHRIFTEN = (
    ("Lexend", "Lexend-Regular", "400"),
    ("Lexend", "Lexend-SemiBold", "600 700"),
    ("Source Sans 3", "SourceSans3-Regular", "400"),
    ("Source Sans 3", "SourceSans3-Bold", "600 700"),
)


@cache
def schriften_css():
    """@font-face mit eingebetteten Schriften.

    Als eigene Stildatei neben dem Lernblatt bleibt die .html klein. Direkt verlinkte
    Schriftdateien sperrt Firefox bei lokal geoeffneten Seiten, data:-URIs nicht.
    """
    ordner = Path(__file__).with_name("schriften")
    return "".join(
        f'@font-face{{ font-family:"{name}"; font-weight:{gewicht}; src:url(data:font/woff2;'
        f'base64,{b64_of(ordner / f"{datei}.woff2")}) format("woff2"); }}\n'
        for name, datei, gewicht in SCHRIFTEN
    )


# Gruende und Belege fuer diese Gestaltung: docs/gestaltung.md
CSS = """
:root{ --blau:#1F549B; --rot:#C0000C; --gruen:#1B6E53; --text:#111; --grau:#555;
       --rail:3.2rem; --col:780px; }
*{ box-sizing:border-box; }
html,body{ margin:0; }
body{ background:#f4f4f6; color:var(--text);
      font-family:Lexend,"Source Sans 3","Segoe UI",system-ui,Arial,sans-serif;
      font-size:19px; line-height:1.42;
      print-color-adjust:exact; -webkit-print-color-adjust:exact; }
.page{ position:relative; max-width:var(--col); margin:0 auto; background:#fff;
       padding:1.6rem var(--rail) 3rem;
       box-shadow:0 0 0 1px #e3e3e8, 0 6px 24px rgba(0,0,0,.06); }
h1,h2.deck,h3{ color:var(--blau); font-weight:600; line-height:1.25; }
h1{ font-size:1.75em; margin:0 0 .5em; }
h2.deck{ font-size:1.45em; margin:1.6em 0 .5em; padding-bottom:.15em;
         border-bottom:2px solid var(--blau); }
h2.deck:first-child{ margin-top:0; }
h3{ font-size:1.22em; margin:1.1em 0 .1em; }
b,strong{ font-weight:600; }
sub,sup{ line-height:0; }
u{ text-decoration-thickness:1.5px; text-underline-offset:2px; }
.kern{ margin:0 0 .35em; }
.sublabel{ font-weight:600; margin:.4em 0 .1em; }
.text{ margin:.15em 0 .3em; }
ul.text{ padding-left:1.3em; }
ul.text li{ margin:.1em 0; }
ul.text li::marker{ color:var(--blau); }
.def{ display:block; }
li.red{ color:var(--rot); font-weight:600; }
.akzent{ color:var(--rot); font-weight:600; margin:.7em 0 .2em; }
/* Farbe zeigt die Art des Inhalts, das Etikett sagt sie auch ohne Farbe. */
/* Den Rand zeichnet ::before. So liegt das Etikett im Kasten statt darueber und
   wird beim Seitenumbruch nicht abgetrennt. */
.kasten{ --f:var(--blau); position:relative; isolation:isolate; margin:.2em 0 .6em;
         padding:1.4em .75em .4em; }
.kasten::before{ content:""; position:absolute; inset:.65em 0 0; z-index:-1;
         border:1px solid var(--f); border-radius:4px;
         background:color-mix(in srgb, var(--f) 5%, #fff); }
.beispiel{ --f:var(--gruen); }
.fehler{ --f:var(--rot); }
.etikett{ position:absolute; top:0; left:.6em; margin:0; padding:0 .45em;
          border:1px solid var(--f); border-radius:3px; background:#fff;
          color:var(--f); font-size:.76em; font-weight:600; }
.definition ul.text{ list-style:none; padding:0; margin:0; }
.definition li + li{ margin-top:.4em; }
/* Hohe Formeln ragen etwas ueber ihre Zeile, sonst zeigt overflow-x auch einen
   senkrechten Rollbalken. */
.formel{ margin:0 0 2px; padding:4px 0; overflow-x:auto; overflow-y:hidden;
         text-align:center; }
.formel math{ font-size:1.15em; }
figure{ margin:.35em auto .5em; text-align:center; }
img.shot{ display:block; margin:0 auto; width:100%; height:auto; }
.kasten img{ mix-blend-mode:multiply; }
figcaption{ color:var(--grau); font-size:.82em; font-style:italic; margin-top:2px; }
table.lb{ border-collapse:collapse; width:100%; margin:.3em 0 .5em; font-size:.92em; }
table.lb th{ color:var(--blau); font-weight:600; text-align:left; padding:.25em .5em;
             border-bottom:2px solid var(--blau); }
table.lb td{ border-bottom:1px solid #cfd4dc; padding:.25em .5em; vertical-align:top; }
table.lb td:first-child{ font-weight:600; }
table.lb img{ display:block; max-width:100%; height:auto; }
.knopf{ position:fixed; top:12px; right:12px; z-index:9; display:flex; gap:8px; }
.knopf summary{ list-style:none; }
.knopf summary::-webkit-details-marker{ display:none; }
.knopf nav,.knopf .feld{ position:absolute; top:calc(100% + 8px); right:0; width:min(22rem,calc(100vw - 24px));
         max-height:75vh; overflow-y:auto; padding:.5rem; background:#fff; font-size:.9rem;
         border:1px solid #cfd4dc; border-radius:6px; box-shadow:0 4px 16px rgba(0,0,0,.2); }
.knopf a{ display:block; padding:.3rem .5rem .3rem 1.3rem; color:var(--text);
         text-decoration:none; border-radius:4px; }
.knopf a.deck{ padding-left:.5rem; color:var(--blau); font-weight:600; }
.knopf a:hover{ background:#eef2f9; }
#notizen form,#notizen label{ display:grid; gap:.3rem; }
#notizen form{ gap:.6rem; }
#notizen select,#notizen textarea{ width:100%; padding:.3rem; border:1px solid #767b85;
         border-radius:4px; background:#fff; color:inherit; font:inherit; }
#notizen blockquote{ margin:0; padding:.2rem .5rem; max-height:6rem; overflow-y:auto;
         border-left:3px solid #e0b400; background:#fff8d6; }
#notizen ol{ margin:.6rem 0; padding:0; list-style:none; }
#notizen li{ padding:.4rem 0; border-top:1px solid #cfd4dc; }
#notizen li p{ margin:.1rem .5rem .3rem; overflow-wrap:anywhere; }
#notizen li a{ padding-left:.5rem; font-style:italic; }
#notizen li button{ margin-left:.5rem; padding:.15rem .5rem; background:#fff;
         color:var(--rot); border:1px solid var(--rot); box-shadow:none; }
#notizen [role=status]{ margin:.5rem 0; min-height:1.3em; }
::highlight(notiz){ background-color:#ffe98a; }
:focus-visible{ outline:3px solid var(--blau); outline-offset:2px; }
h2,h3{ scroll-margin-top:.6rem; }
.knopf button,.knopf summary{ background:var(--blau); color:#fff; border:0; border-radius:6px;
         padding:.5rem .9rem; font:inherit; font-size:.9rem; font-weight:600;
         cursor:pointer; box-shadow:0 2px 8px rgba(0,0,0,.2); }
#rail{ position:absolute; top:0; left:0; width:var(--rail); height:100%;
       pointer-events:none; }
.a4mark{ position:absolute; left:0; width:var(--rail);
         display:flex; flex-direction:column; align-items:center; }
.a4mark .tick{ width:0; height:22px; border-left:3px solid var(--blau); }
.a4mark .num{ font-size:.95rem; font-weight:600; color:var(--blau);
              background:#fff; padding:1px 4px; border-radius:4px;
              font-variant-numeric:tabular-nums; }

/* kurz: kompakt in zwei Spalten, farbige Linie statt Kasten */
.kurz{ --col:1180px; font-family:"Source Sans 3","Segoe UI",system-ui,Arial,sans-serif;
       line-height:1.3; }
.kurz h1,.kurz h2.deck{ font-size:1.4em; }
.kurz h2.deck{ margin:.9em 0 .4em; column-span:all; }
.kurz h3{ font-size:1.08em; margin:.6em 0 .15em; padding:.08em .3em;
          background:color-mix(in srgb, var(--blau) 12%, #fff); }
.kurz h2.deck + h3{ margin-top:0; }
.kurz ul.text{ padding-left:1em; }
.kurz .kasten{ margin:.25em 0; padding:0 0 0 .5em; border-left:2px solid var(--f); }
.kurz .kasten::before{ display:none; }
.kurz .etikett{ position:static; border:0; padding:0; background:none; font-size:1em; }
.kurz .definition{ border:0; padding:0; }
.kurz .definition .etikett{ display:none; }
.kurz .definition ul.text{ padding:0; }
.kurz .definition li + li{ margin-top:.1em; }
.kurz .definition li > b:first-child{ color:var(--blau); }
.kurz .definition li > b:first-child::after{ content:": "; }
.kurz .def{ display:inline; }
@media print, (min-width:900px){
  .kurz .inhalt{ columns:2; column-gap:1.6em; column-rule:1px solid #ccc; }
}

@media screen and (max-width:640px){
  body{ font-size:18px; }
  .page{ padding:1rem 1rem 2rem; }
  #rail{ display:none; }
  .knopf{ top:auto; bottom:12px; }
  .knopf nav,.knopf .feld{ top:auto; bottom:calc(100% + 8px); }
  /* Bilder nutzen am Handy die ganze Breite, aber nie mehr als ihre eigene. */
  img.shot{ width:auto; max-width:100% !important; }
}
@media print{
  body{ background:#fff; font-size:10.5pt; }
  body.kurz{ font-size:9.5pt; }
  .page{ max-width:none; padding:0; box-shadow:none; }
  #rail,.knopf{ display:none; }
  ::highlight(notiz){ background-color:transparent; }
  .formel{ overflow:visible; }
  figure,img.shot,table.lb tr,ul.text li,.kasten{ break-inside:avoid; }
  h1,h2,h3,.akzent,.kern,.sublabel{ break-after:avoid; }
  h2.deck{ break-before:page; }
  h2.deck:first-child,.kurz h2.deck{ break-before:auto; }
}
"""


def _seite(profil):
    """Seitenrand (links Platz zum Lochen) und Seitenzahl. Andere Browser als Chrome
    und Edge lassen die Seitenzahl weg."""
    rand = "12mm 10mm 13mm 17mm" if profil == "kurz" else "16mm 20mm 17mm 25mm"
    return (
        f"@page{{ size:A4; margin:{rand}; @bottom-center{{ content:counter(page); "
        'font:9pt "Source Sans 3",sans-serif; color:#555; } }\n'
    )


DRUCK_JS = """
function lbDruck(){ window.print(); }
(function(){
  var menues=document.querySelectorAll('.knopf details');
  document.addEventListener('click',function(e){
    // composedPath, weil ein geloeschter Listeneintrag schon aus der Seite ist.
    var pfad=e.composedPath();
    menues.forEach(function(m){
      if(pfad[0].closest('.knopf a') || !pfad.includes(m)) m.open=false;
    });
  });
  document.addEventListener('keydown',function(e){
    menues.forEach(function(m){
      if(e.key==='Escape' && m.open){ m.open=false; m.querySelector('summary').focus(); }
    });
  });
})();
"""

# Bildschirmhoehe, die etwa einer gedruckten A4-Seite entspricht. Gemessen, denn der
# Druck nutzt eine kleinere Schrift und andere Breite. Nur eine Orientierung.
A4_PX = {"kurz": 1580, "standard": 1390, "ausfuehrlich": 1390}
RAIL_JS = """
(function(){
  var rail=document.getElementById('rail'), A4=+rail.dataset.a4,
      page=document.querySelector('.page');
  function draw(){
    rail.innerHTML='';
    var n=Math.ceil(page.scrollHeight/A4);
    for(var i=0;i<n;i++){
      var m=document.createElement('div'); m.className='a4mark';
      m.style.top=(i*A4)+'px';
      m.innerHTML='<span class="num">'+(i+1)+'</span><span class="tick"></span>';
      rail.appendChild(m);
    }
  }
  window.addEventListener('load',draw);
  window.addEventListener('resize',draw);
})();
"""


# Der Knopf "Notizen". Ablauf und Format: docs/rueckmeldungen.md
NOTIZEN = """<details id="notizen"><summary>Notizen</summary><div class="feld">
<form><blockquote hidden></blockquote>
<label>Abschnitt <select></select></label>
<label>Notiz <textarea rows="3" placeholder="z. B. Diesen Schritt genauer erklären"></textarea></label>
<button>Speichern</button></form>
<p role="status">Markiere zuerst Text im Lernblatt, wenn die Notiz eine genaue Stelle meint.</p>
<ol></ol>
<button type="button" class="export">Exportieren</button>
<button type="button" class="import">Importieren</button>
<input type="file" accept=".json" hidden></div></details>"""


@cache
def _notizen_js():
    return Path(__file__).with_name("notizen.js").read_text(encoding="utf-8")


def notizdatei(fach):
    """Uebernommene Notizen eines Fachs. Legt nichts an."""
    return Path(kursordner(fach), "work", "planning", "rueckmeldungen.json")


def ausgabedatei(fach, profil):
    return ausgabe(fach, f"Lernblatt_{fach}{'' if profil == 'standard' else '_' + profil}.html")


def abschnitte(doc):
    """{Abschnitts-ID: Markup} aus einem fertigen Lernblatt."""
    _, _, rest = doc.partition('<div class="inhalt">\n')
    koerper = rest.rpartition("\n</div>\n</div>\n<script")[0]
    teile = re.split(r'(?=<h[23][^>]* id="[a-z0-9-]+")', koerper)[1:]
    return {t.split(' id="', 1)[1].split('"', 1)[0]: t.strip() for t in teile}


def _klartext(markup):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", markup)).split())


def _kennung(titel):
    """Titel als ID-Teil: Kleinbuchstaben, Ziffern und Bindestriche."""
    t = _klartext(titel).lower().translate({ord("ä"): "ae", ord("ö"): "oe", ord("ü"): "ue"})
    t = unicodedata.normalize("NFKD", t.replace("ß", "ss")).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-") or "abschnitt"


class LernblattHTML:
    def __init__(self, titel, img_dir=".", profil="standard"):
        """`titel` ist der Fachname, sonst nichts. Dozent, Quelle und
        Ground-Truth-Hinweis gehoeren nicht aufs Blatt — sie kosten die erste
        Zeile und helfen beim Lernen nicht. Woher ein Abschnitt stammt, sagt der
        Foliensatz-Trenner `h_deck`."""
        _profil_pruefen(profil)
        self.titel = titel
        self.profil = profil
        self.img_dir = img_dir
        self.body = []
        self.bilder = set()  # benutzte Bildpfade, fuer den Bericht in save()
        self.ohne_anker = []  # Kernaussagen ohne fettes Schluesselwort, fuer baue()
        self.abschnitte = {}  # id -> (Ebene, Titel) in Lesereihenfolge
        self.notizstatus = None  # {Notiz-ID: Status}, nur baue() schaltet Notizen ein
        self.doppelt = []  # IDs mit Nummer, weil der Titel schon vorkam
        self._deck = ""  # ID des laufenden Foliensatzes
        self._li = []  # offene Liste puffern
        self._li_def = False  # die offene Liste sammelt Definitionen
        self._block = False  # in einem fuer()-Block
        self._aus = False  # der Block gehoert nicht zu dieser Laenge

    def _flush(self):
        if self._li:
            liste = '<ul class="text">' + "".join(self._li) + "</ul>"
            if self._li_def:
                liste = self._kasten("definition", "Definition") + liste + "</div>"
            self.body.append(liste)
            self._li = []

    @staticmethod
    def _kasten(art, etikett):
        return f'<div class="kasten {art}"><p class="etikett">{etikett}</p>'

    def _add(self, markup):
        if not self._aus:
            self._flush()
            self.body.append(markup)

    def _punkt(self, markup, definition=False):
        if not self._aus:
            if definition != self._li_def:
                self._flush()
            self._li_def = definition
            self._li.append(markup)

    def _pflicht(self, was):
        if self._block:
            raise ValueError(f"{was} steht in jeder Länge und gehört nicht in fuer()")

    @contextmanager
    def fuer(self, *profile):
        """Bausteine nur fuer die genannten Laengen, z.B. `with lb.fuer("kurz"):`.

        Alles ausserhalb steht in jeder Laenge. Themen, Kernaussagen und
        Definitionen sind hier verboten, damit keine Laenge ein freigegebenes Thema
        verliert oder eine Definition kuerzt.
        """
        _profil_pruefen(*profile)
        vorher = self._block, self._aus
        self._block, self._aus = True, self._aus or self.profil not in profile
        try:
            yield
        finally:
            self._block, self._aus = vorher

    @contextmanager
    def beispiel(self, titel):
        """Gruener Kasten um ein Beispiel, z.B. `with lb.beispiel("Negation"):`."""
        self._add(self._kasten("beispiel", "Beispiel") + f'<p class="sublabel">{titel}</p>')
        yield
        self._add("</div>")

    def fehler(self, t):
        """Roter Kasten fuer einen typischen Fehler."""
        self._add(self._kasten("fehler", "Typischer Fehler") + f'<p class="text">{t}</p></div>')

    def _abschnitt(self, ebene, titel, id, vorsatz=""):
        """Vergibt eine ID, die nicht von der Reihenfolge abhaengt."""
        if id is not None:
            if not re.fullmatch(r"[a-z0-9]+(-+[a-z0-9]+)*", id):
                raise ValueError(f"id={id!r}: nur Kleinbuchstaben, Ziffern und Bindestriche")
            if id in self.abschnitte:
                raise ValueError(f"id={id!r} ist schon vergeben")
        else:
            id = basis = vorsatz + _kennung(titel)
            nr = 1
            while id in self.abschnitte:
                nr += 1
                id = f"{basis}-{nr}"
            if nr > 1:
                self.doppelt.append(id)
        self.abschnitte[id] = ebene, _klartext(titel)
        return id

    def h_deck(self, t, id=None):
        """Trenner je Vorlesung. Ohne ihn verschwimmen mehrere Foliensaetze in
        einem Blatt zu einem Strom — beim Lernen will man wissen, aus welcher
        Vorlesung ein Abschnitt kommt. Nur der Foliensatz-Name, kein Zusatz.
        `id` siehe h_topic."""
        self._pflicht("h_deck")
        self._deck = self._abschnitt("deck", t, id)
        self._add(f'<h2 class="deck" id="{self._deck}">{t}</h2>')

    def h_topic(self, t, id=None):
        """Thema mit fester Sprungmarke aus Foliensatz und Titel.

        Aendert sich der Titel spaeter, haelt `id="<alte ID>"` die Marke fest, damit
        Links und Rueckmeldungen weiter treffen.
        """
        self._pflicht("h_topic")
        id = self._abschnitt("thema", t, id, self._deck and self._deck + "--")
        self._add(f'<h3 id="{id}">{t}</h3>')

    def kern(self, t):
        """Kernaussage in normaler Schrift. Fett ist nur ihr Schluesselwort: `<b>..</b>`."""
        self._pflicht("kern")
        if "<b>" not in t:
            self.ohne_anker.append(t)
        self._add(f'<p class="kern">{t}</p>')

    def sublabel(self, t):
        self._add(f'<p class="sublabel">{t}</p>')

    def para(self, t):
        self._add(f'<p class="text">{t}</p>')

    def akzent(self, t):
        self._add(f'<p class="akzent">{t}</p>')

    def formel(self, mathml, aria="Formel"):
        """MathML als gesetzte Formel. Browser rendern es offline ohne JS-Bibliothek."""
        self._add(
            '<div class="formel"><math xmlns="http://www.w3.org/1998/Math/MathML" '
            f'display="block" aria-label="{html.escape(aria)}">{mathml}</math></div>'
        )

    def glossar(self, term, definition):
        """Definition im blauen Kasten, der Begriff steht fett ueber der Erklaerung.

        Aufeinanderfolgende Definitionen teilen sich einen Kasten. So bildet die linke
        Kante eine Spalte aus Begriffen, die man senkrecht abscannen kann.
        """
        self._pflicht("glossar")
        self._punkt(f'<li><b>{term}</b><span class="def">{definition}</span></li>', True)

    def bullet(self, text, color=None):
        # Labels before a colon are always study anchors, not disposable prose.
        m = re.match(r"^(?!<)([^:<>]{1,80}:)(.*)$", text, re.S)
        if m:
            text = f"<b>{m.group(1)}</b>{m.group(2)}"
        cls = ' class="red"' if color == "red" else ""
        self._punkt(f"<li{cls}>{text}</li>")

    def img_tag(self, fname, width=None, alt="", anteil=None):
        """<img> mit Platzhalter statt Bilddaten — auch fuer eine Tabellenzelle.

        Der echte `src` kommt erst in `save()` rein: normal ein relativer Pfad,
        mit `bundle=True` ein data:-URI. Warum nicht direkt base64: eine Seite mit
        fuenf Screenshots wird so 631 KB gross. Das ist auf der Platte egal, aber
        die Datei ist dann nicht mehr lesbar — wer sie oeffnet, zieht sich rund
        160.000 Token Bildmuell in den Context. Mit externen Bildern sind es 12 KB.

        `anteil` ist der Breitenanteil, den die Grafik auf der Folie hatte
        (lernblatt crop gibt ihn aus). Nimmt ein Bild auf der Folie ein Drittel
        der Breite ein, soll es das im Lernblatt auch — auf volle Spaltenbreite
        aufgeblasen wirkt eine Randgrafik wichtiger als sie ist und frisst eine
        halbe Seite. Nie ueber die native Pixelbreite hinaus, sonst wird es
        unscharf.
        """
        p = fname if os.path.isabs(fname) else os.path.join(self.img_dir, fname)
        w, _ = Image.open(p).size  # nur die Breite, lokal, gratis
        if anteil and self.profil == "kurz":
            anteil = min(1, 2 * anteil)  # halbe Spaltenbreite, gleiche Bildgroesse
        cap = min(width, w) if width else w
        pct = f",{round(anteil * 100)}%" if anteil else ""
        mw = f"min({cap}px{pct})" if pct else f"{cap}px"
        if not self._aus:
            self.bilder.add(p)
        return (
            f'<img class="shot" alt="{html.escape(alt)}" '
            f'style="max-width:{mw}" src="{IMG_MARKE}{p}{IMG_MARKE}">'
        )

    def pic(self, fname, width=None, alt="", anteil=None, hinweis=None):
        """Bild als eigene Abbildung. `anteil` siehe img_tag.

        `hinweis` nur setzen, wenn das Bild NICHT von den Folien stammt (selbst
        gezeichnet oder recherchiert) — Folien-Screenshots bleiben ohne Caption,
        so bleibt sichtbar, was Vorlesungsstoff ist und was Zutat. Halt ihn auf
        einen Halbsatz: er erklaert die Herkunft, nicht den Inhalt.
        """
        cap = f"<figcaption>{html.escape(hinweis)}</figcaption>" if hinweis else ""
        self._add(f"<figure>{self.img_tag(fname, width, alt, anteil)}{cap}</figure>")

    def tabelle(self, kopf, zeilen):
        """Tabelle aus Kopfzeile und Zeilen. Zellen duerfen HTML enthalten —
        `img_tag()` setzt ein Bild hinein. Eine Zuordnung (Verfahren -> Paradigma
        -> Beispiel -> Grafik) liest sich als Tabelle deutlich schneller als als
        Fliesstext, und genau danach fragen die Notizen im PDF meistens.
        """
        k = "".join(f"<th>{c}</th>" for c in kopf)
        z = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in zeilen)
        self._add(f'<table class="lb"><thead><tr>{k}</tr></thead><tbody>{z}</tbody></table>')

    def raw(self, markup):
        """Roh-HTML, z.B. ein inline-SVG. Sparsam nutzen — alles, wofuer es oben
        eine Methode gibt, gehoert dorthin, sonst driftet der Stil auseinander."""
        self._add(markup)

    def html(self, basis=None, bundle=False):
        """Fertiges HTML. `basis` = Ordner, relativ zu dem die Bilder verlinkt
        werden. `bundle=True` bettet sie stattdessen als data:-URI ein."""
        self._flush()
        links = "".join(
            f'<a class="{ebene}" href="#{id}">{html.escape(titel, quote=False)}</a>'
            for id, (ebene, titel) in self.abschnitte.items()
        )
        menue = (
            f'<details><summary>Inhalt</summary><nav aria-label="Inhalt">{links}</nav></details>'
        )
        koerper = "\n".join(self.body)
        notizen = skript = ""
        if links and self.notizstatus is not None:
            stand = hashlib.sha256(koerper.encode()).hexdigest()[:12]
            daten = {"fach": self.titel, "laenge": self.profil, "stand": stand}
            daten = json.dumps({**daten, "status": self.notizstatus}, ensure_ascii=False)
            daten = daten.replace("<", "\\u003c")
            notizen = NOTIZEN
            skript = f'<script type="application/json" id="lb-daten">{daten}</script>\n'
            skript += f"<script>{_notizen_js()}</script>\n"
        knopf = (
            f'<div class="knopf">{menue if links else ""}{notizen}'
            '<button onclick="lbDruck()" title="Druckdialog für A4 öffnen">A4</button></div>'
        )
        fonts = (
            f"<style>{schriften_css()}</style>"
            if bundle
            else '<link rel="stylesheet" href="schriften.css">'
        )
        doc = (
            f'<!doctype html>\n<html lang="de"><head><meta charset="utf-8">\n'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            f"<title>{html.escape(self.titel + PROFILE[self.profil])}</title>\n{fonts}\n"
            f"<style>{CSS}{_seite(self.profil)}</style>\n"
            f"</head>\n"
            f'<body class="{self.profil}">\n{knopf}\n<div class="page">\n'
            f'<div id="rail" data-a4="{A4_PX[self.profil]}"></div>\n'
            f'<h1>{self.titel}</h1>\n<div class="inhalt">\n'
            + koerper
            + f"\n</div>\n</div>\n<script>{DRUCK_JS}{RAIL_JS}</script>\n{skript}</body></html>"
        )

        def src(m):
            p = m.group(1)
            if bundle:
                return f"data:image/png;base64,{b64_of(p)}"
            try:
                ziel = os.path.relpath(p, basis or ".").replace(os.sep, "/")
            except ValueError:
                # Bild und .html auf verschiedenen Laufwerken — dann gibt es keinen
                # relativen Pfad. Absolut verlinken ist haesslich, aber die Seite
                # zeigt Bilder statt kaputter Icons.
                ziel = "file:///" + os.path.abspath(p).replace(os.sep, "/")
            return html.escape(ziel)

        return re.sub(f"{IMG_MARKE}(.*?){IMG_MARKE}", src, doc, flags=re.S)

    def save(self, out_path, bundle=False):
        """Schreibt die Datei und meldet ihre Groesse.

        Ohne `bundle` liegen die Bilder daneben und werden relativ verlinkt — die
        .html bleibt bei rund 12 KB und damit lesbar. `bundle=True` erzeugt die
        Ein-Datei-Fassung zum Verschicken; die ist um ein Vielfaches groesser und
        soll niemand mehr oeffnen ausser einem Browser.
        """
        out_path = os.path.abspath(out_path)
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        doc = self.html(os.path.dirname(out_path), bundle)
        open(out_path, "w", encoding="utf-8").write(doc)
        if not bundle:
            Path(out_path).with_name("schriften.css").write_text(schriften_css(), encoding="utf-8")
        kb = len(doc.encode()) / 1024
        art = "eingebettet" if bundle else f"{len(self.bilder)} Bilder verlinkt"
        print(f"{out_path}  {kb:.0f} KB  ({art})")
        return out_path

    def woerter(self):
        """Sichtbare Woerter ohne Formeln."""
        self._flush()
        text = re.sub(r"<math.*?</math>|<[^>]+>", " ", "\n".join(self.body), flags=re.S)
        return len(re.findall(r"\w+", html.unescape(text)))


def baue(fach, inhalt, profile=None):
    """Baut das Lernblatt eines Fachs in einer oder mehreren Laengen.

    `inhalt(lb)` schreibt alle Bausteine, `lb.fuer(...)` grenzt einzelne auf Laengen
    ein. Ohne `profile` entstehen standard und jede Laenge, deren Datei es schon gibt,
    damit nach einer Ergaenzung keine alte Fassung liegen bleibt.
    """
    _profil_pruefen(*(profile or PROFILE))

    status = {}
    if notizdatei(fach).is_file():
        notizen = json.loads(notizdatei(fach).read_text(encoding="utf-8"))
        status = {n["id"]: n["status"] for n in notizen if n["status"] != "offen"}
    blaetter = {}
    for p in PROFILE:
        blaetter[p] = LernblattHTML(fach, img_dir=ausgabe(fach, "bilder"), profil=p)
        blaetter[p].notizstatus = status
        inhalt(blaetter[p])
    alte_ids = {}
    for p, lb in blaetter.items():
        ziel = Path(ausgabedatei(fach, p))
        alt = abschnitte(ziel.read_text(encoding="utf-8")) if ziel.is_file() else {}
        if p == "standard":
            alte_ids = alt
        if p in profile if profile else p == "standard" or ziel.is_file():
            lb.save(ziel)
            neu = abschnitte(ziel.read_text(encoding="utf-8"))
            if alt and (anders := [i for i in neu if alt.get(i) != neu[i]]):
                print(f"Geändert in {p}: {', '.join(anders)}")

    worte = {p: lb.woerter() for p, lb in blaetter.items()}
    print("Länge: " + ", ".join(f"{p} {n} Wörter" for p, n in worte.items()))
    if list(worte.values()) != sorted(worte.values()):
        print("WARN Eine kürzere Länge hat mehr Wörter als die nächste.")
    for kern in blaetter["standard"].ohne_anker:
        print(f"Kernaussage ohne fettes Schlüsselwort: {kern}")
    for id in blaetter["standard"].doppelt:
        print(f'Abschnitt mit gleichem Titel: gib ihm eine feste id, sonst heißt er "{id}"')
    for id in alte_ids:
        if id not in blaetter["standard"].abschnitte:
            print(f'Abschnitt entfallen: War es nur ein neuer Titel, setze id="{id}"')
    if fehlt := blaetter["standard"].bilder - blaetter["kurz"].bilder:
        namen = ", ".join(sorted(os.path.basename(p) for p in fehlt))
        print(f"Nicht in kurz: {namen}. Steht die Aussage des Bildes dort als Text?")


def _selftest():
    import shutil

    tmp = os.path.join(os.environ.get("TEMP", "."), "lb_selftest")
    bild = os.path.join(tmp, "bilder")
    os.makedirs(bild, exist_ok=True)
    Image.new("RGB", (400, 200), "white").save(os.path.join(bild, "x.png"))

    lb = LernblattHTML("T", img_dir=bild)
    lb.h_deck("Deck 01")
    lb.h_topic("Thema")
    lb.glossar("a", "b")  # Bullet, Definition umgebrochen
    lb.bullet("c")  # eigene Liste ausserhalb des Definitionskastens
    lb.formel("<mrow><mi>x</mi><mo>=</mo><mn>1</mn></mrow>", "x gleich 1")
    lb.pic("x.png", anteil=0.5)
    lb.tabelle(["K"], [[lb.img_tag("x.png", 100)]])

    a = open(lb.save(os.path.join(tmp, "a.html")), encoding="utf-8").read()
    b = open(lb.save(os.path.join(tmp, "b.html"), bundle=True), encoding="utf-8").read()
    assert 'src="bilder/x.png"' in a, a[a.find("<img") :][:120]
    assert "base64," not in a, "verlinkte Fassung enthaelt doch Bilddaten"
    assert "data:image/png;base64," in b
    assert a.count("<ul") == 2 and a.count("<li>") == 2, "Definition und Bullet nicht getrennt"
    assert '<li><b>a</b><span class="def">b</span></li>' in a, "Glossar-Form falsch"
    assert "max-width:min(400px,50%)" in a, "anteil nicht gesetzt"
    assert '<h2 class="deck" id="deck-01">' in a and '<h3 id="deck-01--thema">' in a
    assert '<div class="formel"><math' in a and "<mi>x</mi>" in a, "MathML fehlt"
    assert "lbDruck()" in a, "Druckknopf fehlt"
    assert "durchgehend" not in a, "Einseiten-Druck ist noch enthalten"
    faktor = len(b) / len(a)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"selftest ok - verlinkt {len(a) / 1024:.1f} KB, gebuendelt {faktor:.0f}x so gross")


if __name__ == "__main__":
    _selftest()
