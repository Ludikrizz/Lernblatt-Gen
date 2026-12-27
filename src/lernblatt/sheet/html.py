"""HTML-Builder fuer Lernblaetter: 1 scrollbarer Foliensatz, zentriert, mit
A4-Marker links. Bilder werden relativ verlinkt, save(bundle=True) bettet sie
als base64 ein (eine Datei zum Verschicken).

Stil-Spez: docs/html-style-guide.md.
"""

import base64
import html
import json
import os
import re
import shutil
import unicodedata
from contextlib import contextmanager
from functools import cache
from pathlib import Path

from PIL import Image

from lernblatt.paths import ausgabe
from lernblatt.paths import cache as cache_pfad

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


SCHRIFTORDNER = Path(__file__).with_name("schriften")


@cache
def schriften_css(bundle=False):
    """@font-face je Schrift. Die Dateien liegen in schriften/ neben dem Lernblatt.

    Nur `bundle=True` schreibt die Schriftdaten selbst in die Seite. Firefox sperrt
    verlinkte Schriften bei lokal geoeffneten Seiten und zeigt dann eine Ersatzschrift.
    """

    def quelle(datei):
        if bundle:
            return f"data:font/woff2;base64,{b64_of(SCHRIFTORDNER / f'{datei}.woff2')}"
        return f"schriften/{datei}.woff2"

    return "".join(
        f'@font-face{{ font-family:"{name}"; font-weight:{gewicht}; '
        f'src:url({quelle(datei)}) format("woff2"); }}\n'
        for name, datei, gewicht in SCHRIFTEN
    )


# Gruende und Belege fuer diese Gestaltung: docs/gestaltung.md
CSS = """
:root{ --blau:#1F549B; --rot:#C0000C; --gruen:#1B6E53; --ocker:#8A5A00; --text:#111; --grau:#555;
       --rail:3.2rem; --col:1077px; }  /* gleicher Zeilenumbruch wie im Druck */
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
.sublabel{ font-weight:600; margin:.4em 0 .1em; }
.text{ margin:.15em 0 .3em; }
ul.text{ padding-left:1.3em; }
ul.text li{ margin:.1em 0; }
ul.text li::marker{ color:var(--blau); }
li.nr{ list-style:none; }
li.red{ color:var(--rot); font-weight:600; }
.akzent{ color:var(--rot); margin:.7em 0 .2em; }
/* Farbe zeigt die Art des Inhalts, das Etikett sagt sie auch ohne Farbe. */
/* Den Rand zeichnet ::before. So liegt das Etikett im Kasten statt darueber und
   wird beim Seitenumbruch nicht abgetrennt. */
.kasten{ --f:var(--blau); position:relative; isolation:isolate; margin:.15em 0 .45em;
         padding:1.25em .7em .25em; }
.kasten::before{ content:""; position:absolute; inset:.65em 0 0; z-index:-1;
         border:1px solid var(--f); border-radius:4px;
         background:color-mix(in srgb, var(--f) 5%, #fff); }
.beispiel{ --f:var(--gruen); }
.ergaenzt{ --f:var(--ocker); }
.etikett{ position:absolute; top:0; left:.6em; margin:0; padding:0 .45em;
          border:1px solid var(--f); border-radius:3px; background:#fff;
          color:var(--f); font-size:.76em; font-weight:600; }
.definition ul.text{ list-style:none; padding:0; margin:0; }
.definition li + li{ margin-top:.15em; }
.definition li > b:first-child::after{ content:": "; }
.definition li > b:first-child{ color:var(--blau); }
/* Text links, Bild rechts. So bleibt neben schmalen Bildern keine leere Flaeche. */
.neben{ display:grid; grid-template-columns:minmax(0,1fr) var(--b); column-gap:1em;
        align-items:center; }
.neben figure{ margin:.2em 0; }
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
table.lb.titel td:first-child{ font-weight:600; }
table.lb img{ display:block; max-width:100%; height:auto; }
.knopf{ position:fixed; top:12px; right:12px; z-index:9; display:flex; gap:8px; }
.knopf summary{ list-style:none; }
.knopf summary::-webkit-details-marker{ display:none; }
.knopf nav{ position:absolute; top:calc(100% + 8px); right:0; width:min(22rem,calc(100vw - 42px));
         max-height:75vh; overflow-y:auto; padding:.5rem; background:#fff; font-size:.9rem;
         border:1px solid #cfd4dc; border-radius:6px; box-shadow:0 4px 16px rgba(0,0,0,.2); }
.knopf a{ display:block; padding:.3rem .5rem .3rem 1.3rem; color:var(--text);
         text-decoration:none; border-radius:4px; }
.knopf a.deck{ padding-left:.5rem; color:var(--blau); font-weight:600; }
.knopf a:hover{ background:#eef2f9; }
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
.kurz .neben{ display:block; }
@media print, (min-width:900px){
  .kurz .inhalt{ columns:2; column-gap:1.6em; column-rule:1px solid #ccc; }
}

/* Selbst abrufen: nur am Bildschirm, gedruckt steht immer alles da. */
@media screen{
  .abfrage .def{ cursor:pointer; }
  .abfrage .def:not(.offen){ background:#d5dbe3; border-radius:4px; user-select:none; }
  .abfrage .def:not(.offen),.abfrage .def:not(.offen) *{ color:transparent !important; }
}
@media screen and (max-width:640px){
  body{ font-size:18px; }
  .page{ padding:1rem 1rem 2rem; }
  #rail{ display:none; }
  .neben{ display:block; }
  .knopf{ top:auto; bottom:12px; }
  .knopf nav{ top:auto; bottom:calc(100% + 8px); }
  /* Eine breite Tabelle scrollt fuer sich, nicht die ganze Seite. */
  table.lb{ display:block; overflow-x:auto; }
  /* Bilder nutzen am Handy die ganze Breite, aber nie mehr als ihre eigene. */
  img.shot{ width:auto; max-width:100% !important; }
}
@media print{
  body{ background:#fff; font-size:10.5pt; }
  body.kurz{ font-size:9.5pt; }
  .page{ max-width:none; padding:0; box-shadow:none; }
  #rail,.knopf{ display:none; }
  .formel{ overflow:visible; }
  /* Kaesten laufen auf der naechsten Seite weiter, sonst bleibt unten viel leer. */
  h1,h2,h3,.sublabel,figure,img.shot,table.lb tr,ul.text li,.neben{ break-inside:avoid; }
  img.shot{ width:auto; max-height:85mm; }
  /* Ragt ein Bild über den Rand, verkleinert Chrome das ganze Blatt. */
  .neben img.shot,table.lb img{ max-width:100% !important; }
  h1,h2,h3,.akzent,.sublabel,.etikett{ break-after:avoid; }
  /* Ein Hinweis am Ende eines Themas gehört zu seinem Thema, nicht zum nächsten. */
  .akzent:has(+ h2),.akzent:has(+ h3){ break-after:auto; }
  /* Über beide Spalten gesetzt, stünde ein Kapiteltitel allein am Seitenende. */
  .kurz h2.deck{ column-span:none; }
  /* Kein einzelner Listenpunkt, keine einzelne Zeile, kein Bild ohne seinen Vorspann. */
  ul.text li:first-child:not(:last-child),ul.text li:nth-last-child(2),
  table.lb tr:first-child:not(:last-child),table.lb tr:nth-last-child(2),
  .text:has(+ figure),.text:has(+ .formel),p.text:has(+ ul.text){ break-after:avoid; }
}
"""


def _seite(profil):
    """Schmaler Rand, damit der Text die ganze A4-Breite nutzt, und die Seitenzahl.
    Andere Browser als Chrome und Edge lassen die Seitenzahl weg.

    Sie nutzt die Schrift des Blatts. Eine Schrift, die nur hier vorkommt, lädt Chrome in
    der Ein-Datei-Fassung zu spät, und die Seitenzahl fehlt."""
    schrift = "Source Sans 3" if profil == "kurz" else "Lexend"
    return (
        "@page{ size:A4; margin:10mm 10mm 13mm; @bottom-center{ content:counter(page); "
        f'font:9pt "{schrift}",sans-serif; color:#555; }} }}\n'
    )


DRUCK_JS = """
function lbDruck(){ window.print(); }
(function(){
  var menue=document.querySelector('.knopf details');
  if(!menue) return;
  document.addEventListener('click',function(e){
    if(e.target.closest('.knopf a') || !menue.contains(e.target)) menue.open=false;
  });
  // Tab hinter den letzten Link: das offene Menue wuerde sonst den Text verdecken.
  menue.addEventListener('focusout',function(e){
    if(e.relatedTarget && !menue.contains(e.relatedTarget)) menue.open=false;
  });
  document.addEventListener('keydown',function(e){
    if(e.key==='Escape' && menue.open){
      menue.open=false; menue.querySelector('summary').focus();
    }
  });
})();
"""

# Bildschirmhoehe, die etwa einer gedruckten A4-Seite entspricht. Gemessen, denn der
# Druck nutzt eine kleinere Schrift und andere Breite. Nur eine Orientierung.
A4_PX = {"kurz": 1520, "standard": 1400, "ausfuehrlich": 1400}
# Verdeckt die Definitionen. Ein Klick oder Enter deckt eine auf. Nichts wird gespeichert.
ABFRAGE_JS = """
function lbAbfrage(knopf){
  var an=document.body.classList.toggle('abfrage');
  knopf.setAttribute('aria-pressed',an);
  document.querySelectorAll('.def').forEach(function(d){
    d.classList.remove('offen');
    if(an) d.tabIndex=0; else d.removeAttribute('tabindex');
    d.onclick=an?function(){ d.classList.toggle('offen'); }:null;
    d.onkeydown=an?function(e){ if(e.key==='Enter') d.classList.toggle('offen'); }:null;
  });
}
"""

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


# Ein Label endet am Doppelpunkt vor einem Leerzeichen. "Nutzer:innen" und "10:30" sind keins.
LABEL = re.compile(r"^(?!<)((?:[^:<>]|:(?=\w)){1,80}:)(?=\s|<|$)")
NUMMER = re.compile(r"(?:<b>)?\d+\.\s")


def _mit_label(text):
    """Setzt das Label vor dem Doppelpunkt fett. Labels sind Anker beim Lernen."""
    return LABEL.sub(r"<b>\1</b>", text)


def _unterliste(punkte):
    """Eingerückte Liste unter einem Stichpunkt, beliebig tief."""
    if not punkte:
        return ""
    paare = [(p, ()) if isinstance(p, str) else p for p in punkte]
    inhalt = "".join(f"<li>{_mit_label(t)}{_unterliste(u)}</li>" for t, u in paare)
    return f'<ul class="text">{inhalt}</ul>'


def _klartext(markup):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", markup)).split())


def _kennung(titel):
    """Titel als ID-Teil: Kleinbuchstaben, Ziffern und Bindestriche."""
    t = _klartext(titel).lower().translate({ord("ä"): "ae", ord("ö"): "oe", ord("ü"): "ue"})
    t = unicodedata.normalize("NFKD", t.replace("ß", "ss")).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-") or "abschnitt"


def _feste_klammern(mathml):
    """Klammern wachsen nur um hohen Inhalt.

    Der Browser streckt jede Klammer auf die Höhe der ganzen Zeile. Neben einem
    Summenzeichen wird so aus r(t) eine Klammer über drei Zeilen.
    """
    teile = re.split(r"(<mo>[()\[\]⌊⌋]</mo>|<(?:mfrac|munder|munderover|mover|mtable)\b)", mathml)
    offen = []  # [Index, hoher Inhalt]
    for i, teil in enumerate(teile):
        if i % 2 == 0:
            continue
        if not teil.startswith("<mo>"):
            offen = [[j, True] for j, _ in offen]
        elif teil[4] in "([⌊":
            offen.append([i, False])
        elif offen:
            j, hoch = offen.pop()
            if not hoch:
                for k in (i, j):
                    teile[k] = teile[k].replace("<mo>", '<mo stretchy="false">')
    return "".join(teile)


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
        self.abschnitte = {}  # id -> (Ebene, Titel) in Lesereihenfolge
        self.doppelt = []  # IDs mit Nummer, weil der Titel schon vorkam
        self.auftraege = {}  # Markierung -> Abschnitt, nur fuer die Pruefung
        self.luecken = {}  # Kasten -> Grund, warum etwas davon fehlt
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

        Alles ausserhalb steht in jeder Laenge. Themen und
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
    def beispiel(self, titel=""):
        """Gruener Kasten um ein Beispiel, z.B. `with lb.beispiel("Negation"):`."""
        kopf = f'<p class="sublabel">{titel}</p>' if titel else ""
        self._add(self._kasten("beispiel", "Beispiel") + kopf)
        yield
        self._add("</div>")

    @contextmanager
    def ergaenzt(self, titel):
        """Ockerfarbener Kasten fuer alles, was nicht auf den Folien steht.

        Nur wenn ein Textmarker oder eine Notiz es verlangt, und nur mit belegtem Inhalt.
        `lernblatt check` meldet jeden anderen Satz, der nicht aus den Folien kommt.
        """
        self._add(self._kasten("ergaenzt", "Ergänzt") + f'<p class="sublabel">{titel}</p>')
        yield
        self._add("</div>")

    def auftrag(self, *orte):
        """Haelt fest, dass hier ein Textmarker oder eine Notiz erledigt ist.

        `lb.auftrag("04b_bdi p6 m2")` nennt Deck, Seite und Kennung aus markierungen.md.
        Nichts davon steht im Lernblatt. `lernblatt check` meldet Auftraege ohne Einbauort.
        """
        if not self.abschnitte:
            raise ValueError("auftrag() gehört unter eine Überschrift")
        if not self._aus:
            self.auftraege |= dict.fromkeys(orte, list(self.abschnitte)[-1])

    def weggelassen(self, ort, grund):
        """Haelt fest, warum ein Teil eines Kastens mit Absicht fehlt.

        `lb.weggelassen("07a_mas p15 m1", "Fußzeile liegt im Kasten")`. Der Grund steht nur
        im Build-Skript und in der Ausgabe von `lernblatt check`, nie im Lernblatt.
        """
        if len(grund.split()) < 2:
            raise ValueError(f"weggelassen({ort!r}) braucht einen Grund")
        self.luecken[ort] = grund

    @contextmanager
    def neben(self, fname, anteil=0.4, alt=""):
        """Text links, Bild rechts mit `anteil` der Breite: `with lb.neben("x.png", 0.3):`."""
        self._add(f'<div class="neben" style="--b:{round(anteil * 100)}%"><div>')
        yield
        self._add(f"</div><figure>{self.img_tag(fname, alt=alt)}</figure></div>")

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

    def sublabel(self, t):
        self._add(f'<p class="sublabel">{t}</p>')

    def para(self, t):
        self._add(f'<p class="text">{t}</p>')

    def akzent(self, t):
        m = _mit_label(t)
        self._add(f'<p class="akzent">{m if m != t else f"<b>{t}</b>"}</p>')

    def formel(self, mathml, aria="Formel"):
        """MathML als gesetzte Formel. Browser rendern es offline ohne JS-Bibliothek."""
        # Leerzeichen am Rand von <mtext> verschluckt der Browser: aus „mit b" wird „mitb".
        mathml = re.sub(
            r"<mtext>( *)([^<]*?)( *)</mtext>",
            lambda m: f"<mtext>{'&nbsp;' * len(m[1])}{m[2]}{'&nbsp;' * len(m[3])}</mtext>",
            mathml,
        )
        mathml = _feste_klammern(mathml)
        self._add(
            '<div class="formel"><math xmlns="http://www.w3.org/1998/Math/MathML" '
            f'display="block" aria-label="{html.escape(aria)}">{mathml}</math></div>'
        )

    def glossar(self, term, definition):
        """Definition im blauen Kasten, der Begriff steht fett vor der Erklaerung.

        Aufeinanderfolgende Definitionen teilen sich einen Kasten. So bildet die linke
        Kante eine Spalte aus Begriffen, die man senkrecht abscannen kann.
        """
        self._pflicht("glossar")
        self._punkt(f'<li><b>{term}</b><span class="def">{definition}</span></li>', True)

    def bullet(self, text, color=None, unter=()):
        """Stichpunkt. `unter` sind seine Unterpunkte: Text oder (Text, [Unterpunkte])."""
        text = _mit_label(text)
        # Ein Schritt "1. ..." traegt seine Nummer selbst und braucht keinen Punkt davor.
        arten = [a for a, ja in (("red", color == "red"), ("nr", NUMMER.match(text))) if ja]
        cls = f' class="{" ".join(arten)}"' if arten else ""
        self._punkt(f"<li{cls}>{text}{_unterliste(unter)}</li>")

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

    def tabelle(self, kopf, zeilen, zeilentitel=True):
        """Tabelle aus Kopfzeile und Zeilen. Zellen duerfen HTML enthalten —
        `img_tag()` setzt ein Bild hinein. Eine Zuordnung (Verfahren -> Paradigma
        -> Beispiel -> Grafik) liest sich als Tabelle deutlich schneller als als
        Fliesstext, und genau danach fragen die Notizen im PDF meistens.
        Die erste Spalte ist fett. Stehen dort keine Zeilentitel: `zeilentitel=False`.
        """
        art = "lb titel" if zeilentitel else "lb"
        k = "".join(f"<th>{c}</th>" for c in kopf)
        z = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in zeilen)
        self._add(f'<table class="{art}"><thead><tr>{k}</tr></thead><tbody>{z}</tbody></table>')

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
        abfrage = (
            '<button onclick="lbAbfrage(this)" aria-pressed="false" '
            'title="Definitionen verdecken und selbst abrufen">Abfragen</button>'
            if any('class="def"' in b for b in self.body)
            else ""
        )
        knopf = (
            f'<div class="knopf">{menue if links else ""}{abfrage}'
            '<button onclick="lbDruck()" title="Druckdialog für A4 öffnen">A4</button></div>'
        )
        doc = (
            f'<!doctype html>\n<html lang="de"><head><meta charset="utf-8">\n'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            f"<title>{html.escape(self.titel + PROFILE[self.profil])}</title>\n"
            f"<style>{schriften_css(bundle)}{CSS}{_seite(self.profil)}</style>\n"
            f"</head>\n"
            f'<body class="{self.profil}">\n{knopf}\n<main class="page">\n'
            f'<div id="rail" data-a4="{A4_PX[self.profil]}"></div>\n'
            f'<h1>{self.titel}</h1>\n<div class="inhalt">\n'
            + "\n".join(self.body)
            + f"\n</div>\n</main>\n<script>{DRUCK_JS}{RAIL_JS}{ABFRAGE_JS}</script>\n</body></html>"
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
            ziel = Path(out_path).with_name("schriften")
            shutil.copytree(SCHRIFTORDNER, ziel, dirs_exist_ok=True)
        kb = len(doc.encode()) / 1024
        art = "eingebettet" if bundle else f"{len(self.bilder)} Bilder verlinkt"
        print(f"{out_path}  {kb:.0f} KB  ({art})")
        return out_path

    def woerter(self):
        """Sichtbare Woerter ohne Formeln."""
        self._flush()
        text = re.sub(r"<math.*?</math>|<[^>]+>", " ", "\n".join(self.body), flags=re.S)
        return len(re.findall(r"\w+", html.unescape(text)))


_KOPF = r'<h[23][^>]* id="([^"]+)"'


def _abschnitte(doc):
    """{Abschnitts-ID: Markup} eines fertigen Lernblatts."""
    # Bis Dezember 2026 endete das Blatt mit </div> statt </main>.
    koerper = re.split(r"\n</div>\n</(?:div|main)>\n<script", doc)[0]
    teile = re.split(f"(?={_KOPF.replace('(', '(?:')})", koerper)[1:]
    return {t.split(' id="', 1)[1].split('"', 1)[0]: t.strip() for t in teile}


def _offene_marks(doc, neu):
    """Eigene <mark>-Korrekturen in `doc`, die nicht aus dem Build-Skript stammen."""
    for m in re.finditer(r"<mark\b[^>]*>(?:.*?</mark>)?", doc, re.S):
        if m.group() not in neu:
            ids = re.findall(_KOPF, doc[: m.start()])
            yield f"{ids[-1] if ids else 'Anfang'}: {' '.join(m.group().split())}"


def baue(fach, inhalt, profile=None):
    """Baut das Lernblatt eines Fachs in einer oder mehreren Laengen.

    `inhalt(lb)` schreibt alle Bausteine, `lb.fuer(...)` grenzt einzelne auf Laengen
    ein. Ohne `profile` entstehen standard und jede Laenge, deren Datei es schon gibt,
    damit nach einer Ergaenzung keine alte Fassung liegen bleibt.

    Steht in einer Datei noch ein eigenes <mark>, bricht der Bau ab, bevor er etwas
    ueberschreibt.
    """
    _profil_pruefen(*(profile or PROFILE))

    def ziel(p):
        return ausgabe(fach, f"Lernblatt_{fach}{'' if p == 'standard' else '_' + p}.html")

    blaetter = {}
    for p in PROFILE:
        blaetter[p] = LernblattHTML(fach, img_dir=ausgabe(fach, "bilder"), profil=p)
        inhalt(blaetter[p])
    alt = {p: Path(ziel(p)).read_text(encoding="utf-8") for p in PROFILE if os.path.exists(ziel(p))}
    bauen = [p for p in PROFILE if (p in profile if profile else p == "standard" or p in alt)]
    offen = []
    for p in bauen:
        blaetter[p]._flush()
        marks = _offene_marks(alt.get(p, ""), "\n".join(blaetter[p].body))
        offen += [f"  {os.path.basename(ziel(p))}, {m}" for m in marks]
    if offen:
        raise SystemExit(
            "Nicht gebaut, denn der Bau würde offene Korrekturen löschen:\n"
            + "\n".join(offen)
            + "\nArbeite sie ins Build-Skript ein und lösche dann das <mark> in der HTML-Datei."
        )
    for p in bauen:
        neu = _abschnitte(Path(blaetter[p].save(ziel(p))).read_text(encoding="utf-8"))
        vorher = _abschnitte(alt.get(p, ""))
        if vorher and (anders := [i for i in neu if vorher.get(i) != neu[i]]):
            print(f"Geändert in {p}: {', '.join(anders)}")

    Path(cache_pfad(fach, "auftraege.json")).write_text(
        json.dumps(blaetter["standard"].auftraege, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    Path(cache_pfad(fach, "weggelassen.json")).write_text(
        json.dumps(blaetter["standard"].luecken, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    worte = {p: lb.woerter() for p, lb in blaetter.items()}
    print("Länge: " + ", ".join(f"{p} {n} Wörter" for p, n in worte.items()))
    if list(worte.values()) != sorted(worte.values()):
        print("WARN Eine kürzere Länge hat mehr Wörter als die nächste.")
    for id in blaetter["standard"].doppelt:
        print(f'Abschnitt mit gleichem Titel: gib ihm eine feste id, sonst heißt er "{id}"')
    for id in re.findall(_KOPF, alt.get("standard", "")):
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
