"""Seiten je Ortsteil (/ortsteil/<slug>/) und Übersicht (/ortsteile/): reiner Text ohne JavaScript, damit Menschen und
Suchmaschinen finden, was in einem Ortsteil beraten wird. Inhalt: nächste Sitzungen mit Ortsbezug (wie das Kalender-Abo,
pipeline/abo.py), Vorgänge mit Ortsbezug der letzten zwölf Monate (wie die Karte: Ortsbezug über locations.ortsteil, ohne
Verfahrenspunkte) und Strukturdaten des Ortsbezirks (Datenvertrag „Strukturdaten v1“). Die Seiten zeigen nur, was die
Karte ohnehin öffentlich zeigt; sie entstehen bei jedem Seitenbau neu.
"""
import csv
import html
import json
from datetime import date, timedelta
from urllib.parse import quote

from . import abo, config


def _vorgang(ref, vor):
    from .vorgangsseiten import pfad
    return pfad(ref, vor)

TAGE = 365          # Vorgänge der letzten zwölf Monate
SITZUNGEN_MAX = 6   # nächste Sitzungen je Ortsteil
STRUKTUR = ("zensus_einwohner", "zensus_anteil_unter18", "zensus_anteil_ab65", "zensus_durchschnittsalter",
            "zensus_wohnungen", "zensus_anteil_wohnungen_efh_zfh")
MONATE = ("Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember")

e = html.escape


def datum(iso):
    d = date.fromisoformat(iso[:10])
    return f"{d.day}. {MONATE[d.month - 1]} {d.year}"


def zahl(wert, einheit):
    try:
        x = float(wert)
    except (TypeError, ValueError):
        return "nicht ausgewiesen"
    if einheit in ("Personen", "Wohnungen"):
        return f"{round(x):,}".replace(",", ".")
    s = f"{x:.1f}".replace(".", ",")
    return {"%": f"{s} %", "Jahre": f"{s} Jahre"}.get(einheit, s)


def _strukturdaten():
    """{slug: [(Name, Wert als Text)]} und die Namensnennung des Zensus."""
    ordner = config.ROOT / "data" / "strukturdaten"
    if not (ordner / "werte.tsv").exists():
        return {}, ""
    with open(ordner / "indikatoren.tsv", encoding="utf-8") as f:
        ind = {r["indikator_id"]: r for r in csv.DictReader(f, delimiter="\t")}
    out = {}
    with open(ordner / "werte.tsv", encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            if r["raumebene"] == "ortsbezirk" and r["indikator_id"] in STRUKTUR:
                out.setdefault(r["raum_id"], {})[r["indikator_id"]] = r["wert"]
    tabelle = {slug: [(ind[i]["name"], zahl(werte.get(i), ind[i]["einheit"])) for i in STRUKTUR if i in ind]
               for slug, werte in out.items()}
    quelle = ind.get("zensus_einwohner", {}).get("namensnennung", "")
    return tabelle, quelle


def _daten():
    datei = config.EXPORT / "vorgaenge.json"
    if not datei.exists():
        return {"sitzungen": [], "vorgaenge": [], "meta": {}}
    return json.loads(datei.read_text(encoding="utf-8"))


def _stand(daten):
    g = (daten.get("meta") or {}).get("generated_at") or date.today().isoformat()
    return date.fromisoformat(g[:10])


def _vorgaenge(daten, name, heute):
    grenze = (heute - timedelta(days=TAGE)).isoformat()
    treffer = []
    for v in daten["vorgaenge"]:
        if v.get("verfahrenspunkt") or not any(l.get("ortsteil") == name for l in v.get("locations", [])):
            continue
        schritte = sorted(v.get("process", []), key=lambda s: s.get("date") or "")
        letzter = schritte[-1] if schritte else {}
        if (letzter.get("date") or v.get("date") or "") >= grenze:
            treffer.append((letzter.get("date") or v.get("date") or "", v, letzter))
    return sorted(treffer, key=lambda t: t[0], reverse=True)


# --- Vorgänge als kompakte Zeilen und klebende Navigation „Auf dieser Seite“ (Übernahme aus dem Ratsatlas,
# Entscheidungen des Auftraggebers 05.12.2026; site/seitennav.js, site/ortsteil.css) --------------------------------

def stand(v, heute):
    """(Klasse, Text) des Stand-Chips. Die Stadt veröffentlicht keine Beschlüsse; „Ergebnis bekanntgemacht“ nur, wenn
    eine bekanntgemachte Satzung, ein Haushalt oder ein Plan zum Vorgang gehört (`ergebnisse`), „angekündigt“, wenn eine
    Beratung noch bevorsteht, sonst „beraten, Ergebnis nicht veröffentlicht“."""
    if v.get("ergebnisse"):
        return "st-erg", "Ergebnis bekanntgemacht"
    if any((s.get("date") or "") >= heute.isoformat() for s in v.get("process") or ()):
        return "st-ank", "angekündigt"
    return "st-ber", "beraten, Ergebnis nicht veröffentlicht"


def _grund(v, name):
    """Grund der Zuordnung zum Ortsteil `name`: Ebene, Name und Sicherheit der Ortsbezüge in diesem Ortsteil."""
    from .vorgangsseiten import EBENE, ORT
    teile = []
    for l in v.get("locations") or ():
        if l.get("ortsteil") != name:
            continue
        text = f'{EBENE.get(l.get("level"), "Ort")}: {e(l.get("name") or name)}'
        if ORT.get(l.get("confidence")):
            text += f' ({ORT[l["confidence"]]})'
        if text not in teile:
            teile.append(text)
    return "; ".join(teile)


def zeile(v, d, letzter, vor, karte, heute, ortsteil=None):
    """Ein Vorgang als kompakte Zeile: Kopf mit Datum, Gremium, Nummer und Stand, darunter der Titel (Link auf die Seite
    je Vorgang), dann „Karte“, „Einladung“ und „Mehr“ (Beratungsfolge wörtlich aus den Einladungen, Grund der
    Zuordnung)."""
    ref = v.get("reference") or ""
    klasse, text = stand(v, heute)
    nr = v.get("vorlage") or ref
    link = _vorgang(ref, vor) if ref else karte
    folge = "".join(
        f'<li>{e(datum(s["date"])) if s.get("date") else "ohne Datum"} · {e(s.get("gremium", ""))}, TOP {e(str(s.get("top", "")))}'
        + (" · nichtöffentlich" if s.get("oeffentlich") is False else "") + "</li>"
        for s in sorted(v.get("process") or (), key=lambda s: (s.get("date") or "", s.get("time") or "")))
    grund = _grund(v, ortsteil) if ortsteil else ""
    mehr = (f'<p>Beratungsfolge laut Einladungen:</p><ol>{folge}</ol>' if folge else "") + \
           (f"<p>Ortsbezug: {grund}</p>" if grund else "")
    links = (f'<a href="{e(karte)}#{quote(ref)}">Karte</a>' if ref else "") + \
            (f'<a href="{e(letzter["pdf"])}" rel="noopener">Einladung (PDF)</a>' if letzter.get("pdf") else "")
    return (f'<li class="vl"><p class="vl-kopf"><span>{e(datum(d)) if d else "ohne Datum"}</span>'
            f'<span>{e(letzter.get("gremium", ""))}</span>' + (f'<span class="vl-ref">{e(nr)}</span>' if nr else "")
            + f'<span class="vl-stand {klasse}">{text}</span></p>'
            f'<p class="vl-titel"><a href="{e(link)}">{e(v["name"])}</a></p>'
            f'<div class="vl-links">{links}' + (f'<details class="vl-mehr"><summary>Mehr</summary>{mehr}</details>' if mehr else "")
            + "</div></li>")


def nav(abschnitte, gruppen, trenner, filter_text):
    """Navigation „Auf dieser Seite“: Filterfeld (nur mit Skript sichtbar), Abschnitte der Seite und, nach dem Trenner,
    die Gruppen (Monate) mit Zahl. `abschnitte`: [(Anker, Text)], `gruppen`: [(Anker, Text, Zahl)] oder
    [(Anker, Text, Zahl, Icon)] mit fertigem SVG-Verweis (Themenseiten)."""
    weitere = "".join(f'<li class="sn-weitere"><a href="#{k}">{e(t)}</a></li>' for k, t in abschnitte)
    teile = "".join(f'<li><a href="#{g[0]}">{g[3] if len(g) > 3 else ""}{e(g[1])} <span>{g[2]}</span></a></li>'
                    for g in gruppen)
    trenn = f'<li class="sn-trenner" aria-hidden="true">{e(trenner)}</li>' if gruppen else ""
    return (f'    <nav class="seiten-nav" aria-labelledby="sn-h"><h2 id="sn-h">Auf dieser Seite</h2>\n'
            f'      <p class="sn-filter" hidden><label for="sn-suche">{e(filter_text)}</label><input id="sn-suche" type="search" '
            f'placeholder="Suchwort" autocomplete="off"><span class="sn-treffer" aria-live="polite"></span></p>\n'
            f'      <ul class="sn-liste">{weitere}{trenn}{teile}</ul></nav>')


def monatsname(monat):
    return f"{MONATE[int(monat[5:7]) - 1]} {monat[:4]}" if len(monat) == 7 else "ohne Datum"


def _seite(titel, beschreibung, vor, inhalt):
    # Filter und Hervorhebung der Navigation „Auf dieser Seite“ nur auf Seiten mit Navigation (CSP: Skript der eigenen
    # Domain, kein Inline-Skript)
    skript = f'\n  <script src="{vor}seitennav.js" defer></script>' if 'class="seiten-nav"' in inhalt else ""
    return f"""<!doctype html>
<html lang="de">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta http-equiv="Content-Security-Policy" content="default-src 'self'; style-src 'self' 'unsafe-inline'; font-src 'self'; img-src 'self'; object-src 'none'; base-uri 'self'; form-action 'none'">
  <title>{e(titel)} – Stadtmonitor</title>
  <meta name="description" content="{e(beschreibung)}">
  <link rel="icon" href="{vor}favicon.svg" type="image/svg+xml">
  <link rel="apple-touch-icon" href="{vor}apple-touch-icon.png">
  <link rel="stylesheet" href="{vor}page.css">
  <link rel="stylesheet" href="{vor}ortsteil.css">
</head>
<body>
  <header class="page-head">
    <a class="page-brand" href="{vor}"><img src="{vor}favicon.svg" width="32" height="32" alt="">Stadtmonitor <span data-cfg="stadt.name"></span></a>
    <a class="page-back" href="{vor}">Zur Karte</a>
  </header>
  <main class="page" id="inhalt">
{inhalt}
  </main>{skript}
  <footer class="page-foot"><a href="{vor}ortsteile/">Ortsteile</a> · <a href="{vor}sitzungen/">Sitzungen</a> · <a href="{vor}gremien/">Gremien</a> · <a href="{vor}einfache-sprache.html">Einfache Sprache</a> · <a href="{vor}barrierefreiheit.html">Barrierefreiheit</a> · <a href="{vor}impressum.html">Impressum</a> · <a href="{vor}datenschutz.html">Datenschutz</a></footer>
</body>
</html>
"""


def _ortsteil(o, daten, je_sitzung, auswahl, struktur, quelle, heute, mit_abo):
    slug, name, vor = o["slug"], o["name"], "../../"
    karte = f"{vor}?gebiet=ortsteil:{quote(slug)}"
    teile = [f"    <h1>{e(name)}</h1>",
             f'    <p class="einleitung">Was in {e(name)} beraten wird: die nächsten Sitzungen, die Vorgänge mit Bezug zu {e(name)} '
             f'aus den letzten zwölf Monaten und Zahlen zum Ortsteil. Alles mit Quellenangabe; die ganze Übersicht steht auf der '
             f'<a href="{karte}">Karte von {e(name)}</a>.</p>']
    # Nächste Sitzungen (eigenes Gremium mit ganzer Tagesordnung, Stadtgremien nur mit Punkten zu diesem Ortsteil)
    kommend = [(s, f) for s, f in auswahl if s["date"] >= heute.isoformat()][:SITZUNGEN_MAX]
    teile.append('    <h2 id="sitzungen">Nächste Sitzungen</h2>')
    if kommend:
        # je Sitzung ein Akkordeon (details/summary, ohne JavaScript): Kopfzeile mit Datum, Gremium und Zahl der Punkte,
        # aufgeklappt Ort, Einladung und die Tagesordnungspunkte; die nächste Sitzung ist geöffnet
        for i, (s, filt) in enumerate(kommend):
            punkte = abo.tagesordnung(s, je_sitzung.get(s["id"], []), filt)
            zeit = f", {e(s['time'])} Uhr" if s.get("time") else ""
            anzahl = f'<span class="anzahl">{len(punkte)} {"Punkt" if len(punkte) == 1 else "Punkte"}</span>' if punkte else ""
            ort = e(s["ort"]) if s.get("ort") else ""
            pdf = f'<a href="{e(s["pdf"])}" rel="noopener">Einladung (PDF)</a>' if s.get("pdf") else ""
            info = " · ".join(x for x in (ort, pdf) if x)
            tops = "".join(f'<li><span class="top">TOP {e(t)}</span> {e(x)}</li>' for t, x in punkte)
            teile.append(f'    <details class="sitzung"{" open" if i == 0 else ""}><summary><strong>{e(datum(s["date"]))}{zeit}</strong> '
                         f'<span class="gremium">{e(s["gremium"])}</span>{anzahl}</summary>'
                         f'{f"<p class=klein>{info}</p>" if info else ""}{f"<ol class=tops>{tops}</ol>" if tops else ""}</details>')
    else:
        teile.append("    <p>Zurzeit sind keine Sitzungen mit Bezug zu diesem Ortsteil angekündigt.</p>")
    if mit_abo:
        teile.append(f'    <p class="klein">Termine abonnieren: <a href="{vor}data/export/abo/{quote(slug)}.ics">Kalender (.ics)</a> · '
                     f'<a href="{vor}data/export/abo/{quote(slug)}.atom">Feed (Atom)</a></p>')
    # Vorgänge der letzten zwölf Monate als kompakte Zeilen, nach Monat (Überschrift mit Anker für die Navigation)
    vorgaenge = _vorgaenge(daten, name, heute)
    teile.append(f'    <h2 id="vorgaenge">Vorgänge der letzten zwölf Monate ({len(vorgaenge)})</h2>')
    monate = {}
    for d, v, s in vorgaenge:
        monate.setdefault(d[:7] or "ohne", []).append((d, v, s))
    if vorgaenge:
        teile.append('    <p class="klein">Stand je Vorgang: „Ergebnis bekanntgemacht“ nur bei einer bekanntgemachten Satzung, '
                     'einem Haushalt oder Plan; die Stadt veröffentlicht keine Beschlüsse.</p>')
        for monat, eintraege in monate.items():
            zeilen = "".join(zeile(v, d, s, vor, karte, heute, name) for d, v, s in eintraege)
            teile.append(f'    <section class="vl-monat" aria-labelledby="m{monat}"><h3 id="m{monat}">{e(monatsname(monat))} '
                         f'<span class="anzahl">{len(eintraege)}</span></h3><ol class="vliste">{zeilen}</ol></section>')
    else:
        teile.append("    <p>In den letzten zwölf Monaten gab es keine Vorgänge mit Bezug zu diesem Ortsteil.</p>")
    teile.append(f'    <p><a class="mehr-link" href="{karte}">Alle Vorgänge zu {e(name)} auf der Karte</a></p>')
    # Strukturdaten
    werte = struktur.get(slug)
    if werte:
        teile.append('    <h2 id="zahlen">Zahlen zum Ortsteil</h2>')
        teile.append('    <dl class="zahlen">' + "".join(f"<dt>{e(k)}</dt><dd>{e(w)}</dd>" for k, w in werte) + "</dl>")
        teile.append(f'    <p class="klein">Stichtag 15. Mai 2022. {e(quelle.rstrip('.'))}. Werte aus dem 100-Meter-Gitter, dem Ortsbezirk zugeordnet; '
                     f'kleine Zahlen sind geheim gehalten. Mehr dazu unter „Strukturdaten“ auf der <a href="{karte}">Karte</a>.</p>')
    teile.append(f'    <p>Gebäude, Mieten und Bodenrichtwerte in {e(name)}: '
                 f'<a href="{vor}wohnen.html?gebiet=ortsteil:{quote(slug)}">Wohnen und Eigentum</a></p>')
    abschnitte = [("sitzungen", "Nächste Sitzungen"), ("vorgaenge", "Vorgänge")] + ([("zahlen", "Zahlen zum Ortsteil")] if werte else [])
    teile.insert(2, nav(abschnitte, [(f"m{m}", monatsname(m), len(x)) for m, x in monate.items()], "Vorgänge nach Monat",
                        "Vorgänge filtern"))
    beschreibung = (f"{name}: nächste Sitzungen, Vorgänge der letzten zwölf Monate und Zahlen zum Ortsteil – "
                    f"Stadtverordnete, Ausschüsse und Ortsbeirat, mit Quellenangabe.")
    return _seite(f"{name}: Sitzungen, Vorgänge und Zahlen", beschreibung, vor, "\n".join(teile))


def erzeugen(out, mit_daten=True):
    """Schreibt out/ortsteil/<slug>/index.html und out/ortsteile/index.html; gibt die Pfade relativ zu out zurück."""
    daten = _daten() if mit_daten else {"sitzungen": [], "vorgaenge": [], "meta": {}}
    heute = _stand(daten) if daten.get("meta") else date.today()
    auswahl, je_sitzung = abo.auswahl(daten)
    struktur, quelle = _strukturdaten()
    mit_abo = mit_daten and (config.EXPORT / "abo").exists()
    ortsteile = sorted(config.STADT["ortsteile"], key=lambda o: (o["slug"] != "kernstadt", o["name"]))
    pfade, liste = [], []
    for o in ortsteile:
        ziel = out / "ortsteil" / o["slug"] / "index.html"
        ziel.parent.mkdir(parents=True, exist_ok=True)
        ziel.write_text(_ortsteil(o, daten, je_sitzung, auswahl.get(o["slug"], ("", []))[1], struktur, quelle, heute, mit_abo),
                        encoding="utf-8")
        pfade.append(f"ortsteil/{o['slug']}/index.html")
        n = len(_vorgaenge(daten, o["name"], heute))
        art = "Kernstadt" if not o.get("ortsbezirk") else "Ortsbezirk"
        liste.append(f'      <li><a href="../ortsteil/{quote(o["slug"])}/">{e(o["name"])}</a> '
                     f'<span class="klein">{art} · {n} Vorgänge in zwölf Monaten</span></li>')
    inhalt = ("    <h1>Ortsteile</h1>\n"
              '    <p class="einleitung">Für jeden Ortsteil eine eigene Seite: die nächsten Sitzungen, die Vorgänge mit Ortsbezug '
              "aus den letzten zwölf Monaten und Zahlen aus dem Zensus 2022.</p>\n"
              '    <ul class="ortsteile">\n' + "\n".join(liste) + "\n    </ul>")
    ziel = out / "ortsteile" / "index.html"
    ziel.parent.mkdir(parents=True, exist_ok=True)
    ziel.write_text(_seite("Ortsteile im Überblick", "Seiten zu allen Ortsteilen: nächste Sitzungen, Vorgänge der letzten zwölf "
                           "Monate und Zahlen zum Ortsteil.", "../", inhalt), encoding="utf-8")
    pfade.append("ortsteile/index.html")
    return pfade


def _punkte(sitzung, vorgaenge):
    """[(TOP, Titel, Vorgangsnummer)] einer Sitzung ohne Verfahrenspunkte, nach TOP geordnet."""
    out = []
    for v in vorgaenge:
        if v.get("verfahrenspunkt"):
            continue
        out += [(s["top"], s.get("titel") or v["name"], v.get("reference") or "") for s in v["process"] if s["sitzung"] == sitzung["id"]]
    return sorted(out, key=lambda t: [int(x) if x.isdigit() else 0 for x in str(t[0]).split(".")])


def _sitzung(s, punkte, vor, offen, gesamt=None):
    """`gesamt`: Zahl aller Punkte, wenn `punkte` nur eine Auswahl ist (Themenseiten)."""
    zeit = f", {e(s['time'])} Uhr" if s.get("time") else ""
    if gesamt and gesamt != len(punkte):
        text = f"{len(punkte)} von {gesamt} Punkten zum Thema"
    else:
        text = f'{len(punkte)} {"Punkt" if len(punkte) == 1 else "Punkte"}'
    anzahl = f'<span class="anzahl">{text}</span>' if punkte else ""
    info = " · ".join(x for x in (e(s["ort"]) if s.get("ort") else "",
                                  f'<a href="{e(s["pdf"])}" rel="noopener">Einladung (PDF)</a>' if s.get("pdf") else "") if x)
    tops = "".join(f'<li><span class="top">TOP {e(str(t))}</span> '
                   + (f'<a href="{_vorgang(ref, vor)}">{e(x)}</a>' if ref else e(x)) + "</li>" for t, x, ref in punkte)
    return (f'    <details class="sitzung"{" open" if offen else ""}><summary><strong>{e(datum(s["date"]))}{zeit}</strong> '
            f'<span class="gremium">{e(s["gremium"])}</span>{anzahl}</summary>'
            f'{f"<p class=klein>{info}</p>" if info else ""}{f"<ol class=tops>{tops}</ol>" if tops else ""}</details>')


def sitzungen_erzeugen(out, mit_daten=True):
    """out/sitzungen/index.html: kommende Sitzungen aller Gremien und die der letzten zwölf Monate, je Sitzung aufklappbar
    mit Tagesordnung (Link auf den Vorgang in der Karte) und Einladung."""
    daten = _daten() if mit_daten else {"sitzungen": [], "vorgaenge": [], "meta": {}}
    heute = _stand(daten) if daten.get("meta") else date.today()
    vor = "../"
    je_sitzung = {}
    for v in daten["vorgaenge"]:
        for s in v["process"]:
            je_sitzung.setdefault(s["sitzung"], []).append(v)
    alle = sorted(daten["sitzungen"], key=lambda s: (s["date"], s.get("time") or ""))
    kommend = [s for s in alle if s["date"] >= heute.isoformat()]
    grenze = (heute - timedelta(days=TAGE)).isoformat()
    vergangen = [s for s in reversed(alle) if grenze <= s["date"] < heute.isoformat()]
    teile = ["    <h1>Sitzungen</h1>",
             '    <p class="einleitung">Alle Sitzungen der Stadtverordnetenversammlung, der Ausschüsse, Ortsbeiräte und Beiräte: '
             "die kommenden und die der letzten zwölf Monate, jeweils mit Tagesordnung und Einladung. Ein Klick auf einen "
             'Punkt öffnet die Seite des Vorgangs; alles zusammen zeigt die <a href="../">Karte</a>.</p>',
             f"    <h2>Kommende Sitzungen ({len(kommend)})</h2>"]
    if kommend:
        teile += [_sitzung(s, _punkte(s, je_sitzung.get(s["id"], [])), vor, i == 0) for i, s in enumerate(kommend)]
    else:
        teile.append("    <p>Zurzeit sind keine Sitzungen angekündigt.</p>")
    if (config.EXPORT / "abo").exists() and mit_daten:
        teile.append(f'    <p class="klein">Termine abonnieren: <a href="{vor}data/export/abo/alle.ics">Kalender (.ics)</a> · '
                     f'<a href="{vor}data/export/abo/alle.atom">Feed (Atom)</a> · je Ortsteil auf den <a href="{vor}ortsteile/">Seiten der Ortsteile</a></p>')
    teile.append(f"    <h2>Vergangene Sitzungen der letzten zwölf Monate ({len(vergangen)})</h2>")
    monat = None
    for s in vergangen:
        if s["date"][:7] != monat:
            monat = s["date"][:7]
            teile.append(f'    <h3>{MONATE[int(monat[5:7]) - 1]} {monat[:4]}</h3>')
        teile.append(_sitzung(s, _punkte(s, je_sitzung.get(s["id"], [])), vor, False))
    if not vergangen:
        teile.append("    <p>Keine Sitzungen in den letzten zwölf Monaten im Datenbestand.</p>")
    ziel = out / "sitzungen" / "index.html"
    ziel.parent.mkdir(parents=True, exist_ok=True)
    ziel.write_text(_seite("Sitzungen der Stadtverordneten, Ausschüsse und Ortsbeiräte",
                           "Kommende und vergangene Sitzungen der Stadtverordnetenversammlung, der Ausschüsse, Ortsbeiräte und "
                           "Beiräte mit Tagesordnung, Einladung und Quellenangabe.", vor, "\n".join(teile)), encoding="utf-8")
    return ["sitzungen/index.html"]


ARTEN = {"stvv": "Stadtverordnetenversammlung", "ausschuss": "Ausschuss", "beirat": "Beirat"}


def gremien_erzeugen(out, mit_daten=True):
    """out/gremium/<id>/index.html je Gremium aus stadt.json (Stadtverordnetenversammlung, Ausschüsse, Beiräte; auch
    frühere Ausschüsse) und die Übersicht out/gremien/index.html. Ortsbeiräte stehen auf den Seiten der Ortsteile."""
    daten = _daten() if mit_daten else {"sitzungen": [], "vorgaenge": [], "meta": {}}
    heute = _stand(daten) if daten.get("meta") else date.today()
    grenze = (heute - timedelta(days=TAGE)).isoformat()
    je_sitzung = {}
    for v in daten["vorgaenge"]:
        for s in v["process"]:
            je_sitzung.setdefault(s["sitzung"], []).append(v)
    pfade, gruppen = [], {"aktuell": [], "frueher": []}
    mit_abo = mit_daten and (config.EXPORT / "abo").exists()
    for g in config.STADT["gremien"]:
        slug, vor = g["id"].lower(), "../../"
        sitz = sorted((s for s in daten["sitzungen"] if s.get("gremium_id") == g["id"]), key=lambda s: (s["date"], s.get("time") or ""))
        kommend = [s for s in sitz if s["date"] >= heute.isoformat()]
        vergangen = [s for s in reversed(sitz) if grenze <= s["date"] < heute.isoformat()]
        zeit = " ".join(([f"seit {datum(g['seit'])}"] if g.get("seit") else []) + ([f"bis {datum(g['bis'])}"] if g.get("bis") else []))
        karte = f"{vor}?gremium={quote(g['name'])}"
        teile = [f"    <h1>{e(g['name'])}</h1>",
                 f'    <p class="einleitung">{e(ARTEN.get(g.get("typ"), "Gremium"))} der Stadt {e(config.STADT["stadt"]["name"])}'
                 f'{" (" + e(zeit) + ")" if zeit else ""}. Hier stehen die nächsten Sitzungen und die Sitzungen der letzten zwölf '
                 f'Monate mit Tagesordnung und Einladung. Ein Klick auf einen Punkt öffnet die Seite des Vorgangs.</p>']
        if g.get("hinweis"):
            teile.append(f'    <p class="klein">{e(g["hinweis"])}</p>')
        teile.append(f'    <h2 id="sitzungen">Nächste Sitzungen ({len(kommend)})</h2>')
        teile += [_sitzung(s, _punkte(s, je_sitzung.get(s["id"], [])), vor, i == 0) for i, s in enumerate(kommend)] or \
                 ["    <p>Zurzeit ist keine Sitzung angekündigt.</p>"]
        teile.append(f'    <h2 id="vergangen">Sitzungen der letzten zwölf Monate ({len(vergangen)})</h2>')
        # nach Monat (Überschrift mit Anker für die Navigation „Auf dieser Seite“; Übernahme aus dem Ratsatlas, 05.12.2026)
        monate = {}
        for x in vergangen:
            monate.setdefault(x["date"][:7], []).append(x)
        for monat, sitz_m in monate.items():
            teile.append(f'    <section class="vl-monat" aria-labelledby="m{monat}"><h3 id="m{monat}">{e(monatsname(monat))} '
                         f'<span class="anzahl">{len(sitz_m)}</span></h3>')
            teile += [_sitzung(x, _punkte(x, je_sitzung.get(x["id"], [])), vor, False) for x in sitz_m]
            teile.append("    </section>")
        if not vergangen:
            teile.append("    <p>Keine Sitzung in den letzten zwölf Monaten im Datenbestand.</p>")
        teile.insert(2, nav([("sitzungen", "Nächste Sitzungen"), ("vergangen", "Sitzungen der letzten zwölf Monate")],
                            [(f"m{m}", monatsname(m), len(x)) for m, x in monate.items()], "Sitzungen nach Monat",
                            "Tagesordnungen filtern"))
        if mit_abo:
            a = quote(abo.gremium_slug(g["id"]))
            teile.append(f'    <p class="klein">Termine abonnieren: <a href="{vor}data/export/abo/{a}.ics">Kalender (.ics)</a> · '
                         f'<a href="{vor}data/export/abo/{a}.atom">Feed (Atom)</a></p>')
        teile.append(f'    <p><a class="mehr-link" href="{e(karte)}">Alle Vorgänge dieses Gremiums auf der Karte</a></p>')
        ziel = out / "gremium" / slug / "index.html"
        ziel.parent.mkdir(parents=True, exist_ok=True)
        ziel.write_text(_seite(f"{g['name']}: Sitzungen und Tagesordnungen",
                               f"{g['name']}: nächste Sitzungen und Sitzungen der letzten zwölf Monate mit Tagesordnung, Einladung "
                               "und Quellenangabe.", vor, "\n".join(teile)), encoding="utf-8")
        pfade.append(f"gremium/{slug}/index.html")
        eintrag = (f'      <li><a href="../gremium/{quote(slug)}/">{e(g["name"])}</a> '
                   f'<span class="klein">{len(kommend)} angekündigt · {len(vergangen)} in zwölf Monaten</span></li>')
        gruppen["frueher" if g.get("bis") and g["bis"] < heute.isoformat() else "aktuell"].append(eintrag)
    ortsbeiraete = "".join(f'<li><a href="../ortsteil/{quote(o["slug"])}/">{e(o["name"])}</a></li>'
                           for o in sorted(config.STADT["ortsteile"], key=lambda o: o["name"]) if o.get("ortsbezirk"))
    inhalt = ("    <h1>Gremien</h1>\n"
              '    <p class="einleitung">Für jedes Gremium eine eigene Seite mit den nächsten Sitzungen und den Sitzungen der letzten '
              "zwölf Monate, jeweils mit Tagesordnung und Einladung.</p>\n"
              '    <h2>Stadtverordnetenversammlung, Ausschüsse und Beiräte</h2>\n    <ul class="ortsteile">\n' + "\n".join(gruppen["aktuell"]) + "\n    </ul>\n"
              + ('    <h2>Frühere Ausschüsse</h2>\n    <ul class="ortsteile">\n' + "\n".join(gruppen["frueher"]) + "\n    </ul>\n" if gruppen["frueher"] else "")
              + '    <h2>Ortsbeiräte</h2>\n    <p>Die Ortsbeiräte stehen auf den Seiten der Ortsteile:</p>\n'
              f'    <ul class="ortsteile spalten">{ortsbeiraete}</ul>')
    ziel = out / "gremien" / "index.html"
    ziel.parent.mkdir(parents=True, exist_ok=True)
    ziel.write_text(_seite("Gremien im Überblick", "Seiten zu allen Gremien der Stadt: Stadtverordnetenversammlung, Ausschüsse und "
                           "Beiräte mit Sitzungen und Tagesordnungen.", "../", inhalt), encoding="utf-8")
    pfade.append("gremien/index.html")
    return pfade
