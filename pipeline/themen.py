"""Themenseiten (thema/<key>/ und die Übersicht thema/; Übernahme aus dem Ratsatlas, Entscheidungen des Auftraggebers
vom 05.12.2026): je Thema die Vorgänge aus den Einladungen in wenigen Strängen, mit Grund der Zuordnung, Stand-Chip,
nächsten Sitzungen, Beratungen je Monat und Kalender.

Zuordnung (config/stadt.json → themen.liste): feste Regeln aus Gremium und Wörtern im Titel; die erste passende Regel
eines Themas gilt, ohne Treffer der Strang `sonst`, wenn der Vorgang in einem Gremium des Themas beraten wurde und
keine Regel eines anderen Themas auf ihn zutrifft (sonst steht er dort, nicht als „weiterer Vorgang“ hier). `ohne`
schließt Vorgänge nach Wörtern im Titel aus: am Thema (gar nicht in diesem Thema) oder an einer Regel (diese Regel
gilt nicht). Ein Vorgang steht je Thema in höchstens einem Strang, in mehreren Themen darf er stehen. Die Regeln sind
nach der Prüfung einer Stichprobe von Hand (06.12.2026) angepasst. Die Einladungen nennen kein
federführendes Amt; die Zuordnung ist deshalb ungenauer als in den Ratsatlassen und je Vorgang mit Grund angegeben.

Seiten und Kalender entstehen nur für Themen in themen.freigegeben, nach Prüfung einer Stichprobe von Hand
(tools/themen_pruefbogen.py). Grundlage ist data/export/vorgaenge.json, dieselben Daten wie die Karte; Titel sind
bereits durch den Namensfilter gelaufen. Verfahrenspunkte zählen nicht.
"""
import hashlib
import re
from collections import Counter, defaultdict
from datetime import date

from . import abo, config
from .symbole import icon, sprite
from .ortsteilseiten import (MONATE, _daten, _seite, _sitzung, _punkte, _stand, datum, e, monatsname, nav, zeile)

PFAD = "thema/"


def _cfg():
    return config.STADT.get("themen") or {"liste": [], "freigegeben": []}


def themen():
    return list(_cfg().get("liste") or ())


def freigegeben():
    frei = set(_cfg().get("freigegeben") or ())
    return [t for t in themen() if t["key"] in frei]


def _wahlperiode_beginn():
    perioden = [p for p in config.STADT.get("wahlperioden") or () if p.get("start")]
    return max((p["start"] for p in perioden), default=None)


def _gremien_je_sitzung(daten):
    return {s["id"]: s.get("gremium_id") or "" for s in daten.get("sitzungen") or ()}


def _titel(v):
    """Titel des Vorgangs und die Titel seiner Tagesordnungspunkte (eine Zeile je Titel)."""
    return "\n".join([v.get("name") or ""] + [s.get("titel") or "" for s in v.get("process") or ()])


def passt(regel, v, gremien_v):
    """Trifft eine Regel auf einen Vorgang zu? `gremien_v`: Kennungen der Gremien, in denen er beraten wurde."""
    if regel.get("plaene") and not v.get("plans"):
        return False
    if regel.get("titel") and not re.search(regel["titel"], _titel(v), re.I):
        return False
    if regel.get("gremien") and not set(regel["gremien"]) & gremien_v:
        return False
    if regel.get("ohne") and re.search(regel["ohne"], _titel(v), re.I):
        return False
    return bool(regel.get("plaene") or regel.get("titel") or regel.get("gremien"))


def _vorgaenge(daten):
    seit = _cfg().get("seit") or ""
    out = []
    for v in daten.get("vorgaenge") or ():
        if v.get("verfahrenspunkt") or not v.get("process"):
            continue
        letzte = max((s.get("date") or "" for s in v["process"]), default="")
        if letzte >= seit:
            out.append(v)
    return out


def _ausgeschlossen(thema, v):
    return bool(thema.get("ohne") and re.search(thema["ohne"], _titel(v), re.I))


def _merkmal(thema, v, gremien_v):
    """Strang der ersten passenden Regel des Themas, ohne `sonst`; None, wenn keine passt oder das Thema ihn ausschließt."""
    if _ausgeschlossen(thema, v):
        return None
    return next((r["strang"] for r in thema["regeln"] if passt(r, v, gremien_v)), None)


def zuordnen(thema, daten):
    """{Strang: [Vorgang, …]} eines Themas, je Strang neueste zuerst (Datum der letzten Beratung)."""
    gremium = _gremien_je_sitzung(daten)
    straenge = {s["key"]: [] for s in thema["straenge"]}
    eigene = set(thema.get("gremien") or ())
    andere = [t for t in themen() if t["key"] != thema["key"]]
    for v in _vorgaenge(daten):
        if _ausgeschlossen(thema, v):
            continue
        gremien_v = {gremium.get(s.get("sitzung"), "") for s in v["process"]}
        treffer = _merkmal(thema, v, gremien_v)
        if (not treffer and thema.get("sonst") and eigene & gremien_v
                and not any(_merkmal(t, v, gremien_v) for t in andere)):
            treffer = thema["sonst"]
        if treffer:
            straenge[treffer].append(v)
    for liste in straenge.values():
        liste.sort(key=lambda v: (_letzte(v)[0], v.get("reference") or ""), reverse=True)
    return straenge


def _letzte(v):
    """(Datum, Station) der letzten Beratung."""
    schritte = sorted(v.get("process") or (), key=lambda s: (s.get("date") or "", s.get("time") or ""))
    letzter = schritte[-1] if schritte else {}
    return letzter.get("date") or v.get("date") or "", letzter


# --- Seiten ---------------------------------------------------------------------------------------------------------

def _monate(straenge):
    """Beratungen (Stationen der zugeordneten Vorgänge) je Monat, als einfaches Balkendiagramm (SVG ohne Skript)."""
    zahl = Counter()
    for liste in straenge.values():
        for v in liste:
            for s in v.get("process") or ():
                if s.get("date"):
                    zahl[s["date"][:7]] += 1
    if not zahl:
        return ""
    erster, letzter = min(zahl), max(zahl)
    monate, j, m = [], int(erster[:4]), int(erster[5:7])
    while f"{j:04d}-{m:02d}" <= letzter:
        monate.append(f"{j:04d}-{m:02d}")
        j, m = (j + 1, 1) if m == 12 else (j, m + 1)
    hoch, breit = max(zahl.values()), 14
    balken = "".join(
        f'<rect x="{i * breit + 2}" y="{100 - round(88 * zahl[mo] / hoch)}" width="{breit - 4}" '
        f'height="{round(88 * zahl[mo] / hoch)}" rx="2"><title>{MONATE[int(mo[5:7]) - 1]} {mo[:4]}: {zahl[mo]}</title></rect>'
        for i, mo in enumerate(monate) if zahl[mo])
    zeilen = "".join(f"<tr><td>{MONATE[int(mo[5:7]) - 1]} {mo[:4]}</td><td>{zahl[mo]}</td></tr>" for mo in monate if zahl[mo])
    return (f'    <figure class="thema-monate"><svg viewBox="0 0 {len(monate) * breit} 104" role="img" '
            f'aria-label="Beratungen je Monat von {monatsname(erster)} bis {monatsname(letzter)}, höchstens {hoch}">'
            f'{balken}</svg><figcaption>Beratungen je Monat, {monatsname(erster)} bis {monatsname(letzter)}</figcaption></figure>\n'
            f'    <details class="sitzung akts-mehr"><summary>Beratungen je Monat als Tabelle</summary>'
            f'<table class="thema-tabelle"><thead><tr><th scope="col">Monat</th><th scope="col">Beratungen</th></tr></thead>'
            f'<tbody>{zeilen}</tbody></table></details>')


def _beteiligung(straenge, heute):
    """Laufende Beteiligungsverfahren der Bauleitplanung (Frist noch nicht abgelaufen) aus den zugeordneten Vorgängen."""
    zeilen = []
    for liste in straenge.values():
        for v in liste:
            for b in v.get("beteiligung") or ():
                for st in b.get("stufen") or ():
                    if st.get("bis") and st["bis"] >= heute and st.get("von"):
                        zeilen.append(f'<li>{e(v["name"])}: {e(st.get("titel", ""))}, {e(datum(st["von"]))} bis '
                                      f'{e(datum(st["bis"]))} · <a href="{e(b["pdf"])}" rel="noopener">Bekanntmachung Nr. '
                                      f'{e(b.get("nr", ""))} (PDF)</a></li>')
    return sorted(set(zeilen))


def body(thema, straenge, daten, heute, vor="../../"):
    stadt = config.STADT["stadt"]["name"]
    gremien_namen = {g["id"]: g["name"] for g in config.STADT["gremien"]}
    alle = [v for liste in straenge.values() for v in liste]
    beginn = _wahlperiode_beginn()
    seit_wp = sum(1 for v in alle if beginn and _letzte(v)[0] >= beginn)
    titel_je = {s["key"]: s for s in thema["straenge"]}
    teile = [""]   # Kopf, sobald die nächste Sitzung feststeht
    # nächste Sitzungen: Gremien des Themas und Sitzungen mit einem zugeordneten Vorgang auf der Tagesordnung
    refs = {v.get("reference") for v in alle}
    je_sitzung = defaultdict(list)
    for v in daten.get("vorgaenge") or ():
        for s in v.get("process") or ():
            je_sitzung[s.get("sitzung")].append(v)
    eigene = set(thema.get("gremien") or ())
    kommend = [s for s in sorted(daten.get("sitzungen") or (), key=lambda s: (s["date"], s.get("time") or ""))
               if s["date"] >= heute and (s.get("gremium_id") in eigene
                                          or any(x.get("reference") in refs for x in je_sitzung.get(s["id"], ())))]
    teile[0] = kopf(thema, len(alle), seit_wp, beginn, kommend[0] if kommend else None)
    teile.append(f'    <h2 id="sitzungen">Nächste Sitzungen ({len(kommend)})</h2>')
    # Sitzungen anderer Gremien (etwa der Stadtverordnetenversammlung) nur mit den Punkten zum Thema
    def sitzung(s, offen):
        alle_p = _punkte(s, je_sitzung.get(s["id"], []))
        if s.get("gremium_id") in eigene:
            return _sitzung(s, alle_p, vor, offen)
        return _sitzung(s, [p for p in alle_p if p[2] in refs], vor, offen, gesamt=len(alle_p))
    teile += [sitzung(s, i == 0) for i, s in enumerate(kommend)] or \
             ["    <p>Zurzeit ist keine passende Sitzung angekündigt. Die Stadt lädt etwa ein bis zwei Wochen vorher ein.</p>"]
    teile.append(f'    <p class="klein"><a href="termine.ics">Termine zu diesem Thema abonnieren (Kalender, .ics)</a></p>')
    teile.append('    <h2 id="verlauf">Beratungen im Verlauf</h2>')
    teile.append(_monate(straenge) or "    <p>Keine Beratungen im Datenbestand.</p>")
    laufend = _beteiligung(straenge, heute)
    if laufend:
        teile.append('    <h2 id="beteiligung">Laufende Beteiligung der Öffentlichkeit</h2>')
        teile.append(f'    <ul class="vorgaenge">{"".join(laufend)}</ul>')
    teile.append('    <h2 id="vorgaenge">Vorgänge nach Strang</h2>')
    teile.append('    <p class="klein">Zuordnung abgeleitet: feste Regeln aus dem beratenden Gremium und Wörtern im Titel, der '
                 'Grund steht je Strang dabei. Stand je Vorgang: „Ergebnis bekanntgemacht“ nur bei einer bekanntgemachten '
                 'Satzung, einem Haushalt oder Plan; die Stadt veröffentlicht keine Beschlüsse.</p>')
    karte = f"{vor}"
    for key, liste in straenge.items():
        s = titel_je[key]
        teile.append(f'    <section class="vl-monat" aria-labelledby="s-{key}"><h3 id="s-{key}">'
                     f'{icon(s.get("symbol"), "icon strang-icon")}{e(s["titel"])} '
                     f'<span class="anzahl">{len(liste)}</span></h3><p class="klein">Grund: {e(s["grund"])}</p>')
        if liste:
            zeilen, getrennt = [], False
            for v in liste:
                d, letzter = _letzte(v)
                if beginn and d < beginn and not getrennt and zeilen:
                    zeilen.append(f'<li class="vl-trenner">Vor der Wahlperiode ab {e(datum(beginn))}</li>')
                    getrennt = True
                zeilen.append(zeile(v, d, letzter, vor, karte, date.fromisoformat(heute)))
            teile.append(f'    <ol class="vliste">{"".join(zeilen)}</ol>')
        else:
            teile.append("    <p>Kein Vorgang.</p>")
        teile.append("    </section>")
    gremien = ", ".join(gremien_namen[g] for g in thema.get("gremien") or () if g in gremien_namen)
    teile.append('    <details class="sitzung akts-mehr"><summary>Was diese Seite nicht zeigt</summary><ul>'
                 "<li>Beschlüsse und Niederschriften: Die Stadt veröffentlicht sie nicht. Ein Ergebnis steht nur dort, wo "
                 "eine Satzung, ein Haushalt oder ein Plan bekanntgemacht wurde.</li>"
                 "<li>Beträge, Vorlagentexte und das federführende Amt: Die Einladungen nennen sie nicht.</li>"
                 "<li>Vorgänge, deren Titel keines der Merkmale nennt und die nicht in den Gremien des Themas beraten "
                 "wurden; nichtöffentliche Punkte ohne Titel.</li>"
                 "<li>Sitzungen vor Juli 2024.</li></ul></details>")
    teile.append('    <details class="sitzung akts-mehr"><summary>Quellen und Methode</summary>'
                 f"<p>Einladungen in den amtlichen Bekanntmachungen der Stadt {e(stadt)}; Ergebnisse aus bekanntgemachten "
                 "Satzungen und Plänen. Zuordnung zu Strängen abgeleitet (feste Regeln, Stichprobe von Hand geprüft)"
                 + (f"; Gremien des Themas: {e(gremien)}" if gremien else "") + ". Die Seite bewertet keine "
                 "Entscheidungen; maßgeblich sind die verlinkten Einladungen und Bekanntmachungen.</p></details>")
    teile.append(f'    <p><a href="{vor}">Zur Karte</a> · <a href="../">Alle Themen</a></p>')
    abschnitte = [("sitzungen", "Nächste Sitzungen"), ("verlauf", "Verlauf")] + \
                 ([("beteiligung", "Beteiligung")] if laufend else []) + [("vorgaenge", "Vorgänge")]
    teile.insert(1, nav(abschnitte, [(f"s-{k}", titel_je[k]["titel"], len(x), icon(titel_je[k].get("symbol")))
                                     for k, x in straenge.items()], "Vorgänge nach Strang", "Vorgänge filtern"))
    namen = [thema.get("symbol")] + [s.get("symbol") for s in thema["straenge"]]
    return "\n".join([f'    <div class="thema"{_farbe(thema)}>', sprite(namen)] + teile + ["    </div>"]), len(alle)


def _farbe(thema):
    """Farbe des Themas als CSS-Variable (nur Hexwerte aus der Konfiguration)."""
    farbe = thema.get("farbe") or ""
    return f' style="--thema: {farbe}"' if re.fullmatch(r"#[0-9a-fA-F]{6}", farbe) else ""


def kopf(thema, n, seit_wp, beginn, naechste):
    """Kopf der Themenseite: Band über die volle Breite der Inhaltskarte, Farbe des Themas, Icon groß als Wasserzeichen,
    Titel, Einleitung und Kennzahlen."""
    stadt = config.STADT["stadt"]["name"]
    zahlen = [f'<li><b>{n}</b> Vorgänge seit {e(datum(_cfg().get("seit") or "2024-07-01"))}</li>']
    if beginn:
        zahlen.append(f'<li><b>{seit_wp}</b> mit Beratung seit Beginn der Wahlperiode am {e(datum(beginn))}</li>')
    if naechste:
        zahlen.append(f'<li>nächste Sitzung <b>{e(datum(naechste["date"]))}</b></li>')
    return (f'    <header class="thema-kopf">{icon(thema.get("symbol"), "thema-wasserzeichen")}\n'
            f'      <p class="thema-ober"><a href="../">Themen</a></p>\n'
            f'      <div class="thema-titel"><span class="thema-icon">{icon(thema.get("symbol"))}</span>'
            f'<h1>{e(thema["titel"])}</h1></div>\n'
            f'      <p class="einleitung">{e(thema["lead"].format(stadt=stadt))}</p>\n'
            f'      <ul class="thema-zahlen">{"".join(zahlen)}</ul>\n    </header>')


def _kalender(thema, straenge, daten, stand):
    """Termine zu einem Thema (.ics): Sitzungen der Gremien des Themas und Sitzungen mit einem zugeordneten Vorgang."""
    refs = {v.get("reference") for liste in straenge.values() for v in liste}
    je_sitzung = defaultdict(list)
    for v in daten.get("vorgaenge") or ():
        for s in v.get("process") or ():
            je_sitzung[s.get("sitzung")].append(v)
    eigene = set(thema.get("gremien") or ())
    eintraege = [(s, None) for s in sorted(daten.get("sitzungen") or (), key=lambda s: s["date"])
                 if s.get("gremium_id") in eigene or any(x.get("reference") in refs for x in je_sitzung.get(s["id"], ()))]
    return abo.ics(thema["titel"], eintraege, je_sitzung, stand)


def erzeugen(out, mit_daten=True):
    """Schreibt thema/<key>/ (Seite und termine.ics) für die freigegebenen Themen und die Übersicht thema/; gibt die
    Pfade der Seiten zurück. Ohne freigegebenes Thema oder ohne Daten nichts."""
    frei = freigegeben()
    if not mit_daten or not frei:
        return []
    daten = _daten()
    if not daten.get("meta"):
        return []
    heute = _stand(daten).isoformat()
    stand = (daten.get("meta") or {}).get("generated_at") or f"{heute}T00:00:00Z"
    pfade, karten, zuordnung = [], [], {}
    for t in frei:
        straenge = zuordnen(t, daten)
        zuordnung[t["key"]] = {v.get("reference") or id(v): v for liste in straenge.values() for v in liste}
        inhalt, n = body(t, straenge, daten, heute)
        ziel = out / PFAD / t["key"] / "index.html"
        ziel.parent.mkdir(parents=True, exist_ok=True)
        ziel.write_text(_seite(t["titel"], f"{t['titel']} in {config.STADT['stadt']['name']}: {n} Vorgänge aus den "
                               "Einladungen der Gremien, nach Strang geordnet, mit nächsten Sitzungen und Quellenangabe.",
                               "../../", inhalt), encoding="utf-8")
        (ziel.parent / "termine.ics").write_text(_kalender(t, straenge, daten, stand), encoding="utf-8", newline="")
        pfade.append(f"{PFAD}{t['key']}/index.html")
        karten.append(f'      <li class="thema-kachel"{_farbe(t)}><a href="{t["key"]}/">'
                      f'<span class="thema-icon">{icon(t.get("symbol"))}</span>'
                      f'<span class="kachel-titel">{e(t["titel"])}</span>'
                      f'<span class="kachel-zahl">{n} Vorgänge</span></a></li>')
    inhalt = ('    <div class="thema">\n' + sprite(["themen"] + [t.get("symbol") for t in frei]) + "\n"
              f'    <header class="thema-kopf">{icon("themen", "thema-wasserzeichen")}\n'
              f'      <div class="thema-titel"><span class="thema-icon">{icon("themen")}</span><h1>Themen</h1></div>\n'
              '      <p class="einleitung">Je Thema eine Seite: welche Vorgänge die Gremien der Stadt dazu beraten haben und '
              "beraten werden, in wenigen Strängen, mit den nächsten Sitzungen und Quellenangabe. Die Zuordnung ist "
              "abgeleitet und je Strang begründet.</p>\n    </header>\n"
              '    <ul class="thema-kacheln">\n' + "\n".join(karten) + "\n    </ul>\n    </div>")
    ziel = out / PFAD / "index.html"
    ziel.write_text(_seite("Themen", "Themenseiten: Vorgänge der Gremien nach Thema, mit nächsten Sitzungen und "
                           "Quellenangabe.", "../", inhalt), encoding="utf-8")
    menue_einsetzen(out / "index.html", frei, zuordnung)
    verweise_einsetzen(out, frei, zuordnung, daten)
    return [f"{PFAD}index.html"] + pfade


# --- Wege zu den Themenseiten (Entscheidung des Auftraggebers 06.12.2026): Menü „Themen“ der Karte, Fußzeile
# (pipeline/site.py) und je Ortsteil und Gremium die Themen mit ihren Vorgängen ------------------------------------

def _seit_text():
    seit = _cfg().get("seit")
    return f" seit {datum(seit)}" if seit else ""


def menue_einsetzen(seite, frei, zuordnung):
    """Karten der freigegebenen Themen in das Menü „Themen“ der Karte (Platzhalter <!-- themen-kacheln -->)."""
    if not seite.exists():
        return
    karten = [f'        <a class="card thema-karte" href="{PFAD}{t["key"]}/"{_farbe(t)}>'
              f'<span class="card-icon">{icon(t.get("symbol"))}</span>'
              f'<span class="card-title">{e(t["titel"])}</span>'
              f'<span class="card-text">{len(zuordnung[t["key"]])} Vorgänge{_seit_text()}</span></a>' for t in frei]
    karten.append(f'        <a class="card thema-karte" href="{PFAD}"><span class="card-icon">{icon("themen")}</span>'
                  '<span class="card-title">Alle Themen</span>'
                  '<span class="card-text">Übersicht der Themenseiten mit nächsten Sitzungen und Kalender</span></a>')
    inhalt = (sprite(["themen"] + [t.get("symbol") for t in frei]).strip() + '\n      <div class="cards cards-3">\n'
              + "\n".join(karten) + "\n      </div>")
    text = seite.read_text(encoding="utf-8")
    seite.write_text(text.replace("<!-- themen-kacheln -->", inhalt, 1), encoding="utf-8")


def _verweis(frei, zuordnung, passt, satz, vor="../../"):
    """Zeile mit den Themen, in denen Vorgänge dieser Seite stehen (mit Anzahl); leer, wenn es keine gibt."""
    zahlen = [(t, sum(1 for v in zuordnung[t["key"]].values() if passt(v))) for t in frei]
    zahlen = [(t, n) for t, n in zahlen if n]
    if not zahlen:
        return ""
    punkte = "".join(f'<li{_farbe(t)}><a href="{vor}{PFAD}{t["key"]}/">{icon(t.get("symbol"))}{e(t["titel"])}'
                     f'<span class="thema-anzahl">{n}</span></a></li>' for t, n in zahlen)
    return (f'\n    <nav class="themen-verweis" aria-label="Themen">{sprite([t.get("symbol") for t, _ in zahlen]).strip()}'
            f'<p>{satz}</p><ul>{punkte}</ul></nav>')


def _nach_einleitung(seite, block):
    """Block nach dem ersten Absatz „einleitung“ der Seite einsetzen (einmal)."""
    if not block or not seite.exists():
        return
    text = seite.read_text(encoding="utf-8")
    if 'class="themen-verweis"' in text:
        return
    text = re.sub(r'(<p class="einleitung">.*?</p>)', lambda m: m.group(1) + block, text, count=1, flags=re.S)
    seite.write_text(text, encoding="utf-8")


def verweise_einsetzen(out, frei, zuordnung, daten):
    """Je Ortsteil und je Gremium die Themen mit Anzahl der Vorgänge (Ortsbezug bzw. beraten im Gremium)."""
    gremium = _gremien_je_sitzung(daten)
    seit = _seit_text()
    for o in config.STADT.get("ortsteile") or ():
        name = o["name"]
        _nach_einleitung(out / "ortsteil" / o["slug"] / "index.html", _verweis(
            frei, zuordnung, lambda v: any(l.get("ortsteil") == name for l in v.get("locations") or ()),
            f"Vorgänge mit Bezug zu {e(name)} nach Thema{seit}. Die Themenseiten zeigen die ganze Stadt."))
    for g in config.STADT.get("gremien") or ():
        gid = g["id"]
        _nach_einleitung(out / "gremium" / gid.lower() / "index.html", _verweis(
            frei, zuordnung, lambda v: any(gremium.get(s.get("sitzung")) == gid for s in v.get("process") or ()),
            f"Vorgänge dieses Gremiums nach Thema{seit}. Die Themenseiten zeigen alle Gremien."))


# --- Prüfbogen ------------------------------------------------------------------------------------------------------

def stichprobe(thema, daten, je_strang=5, ohne=8):
    """Stichprobe zur Prüfung von Hand: je Strang bis zu `je_strang` zugeordnete Vorgänge und bis zu `ohne` nicht
    zugeordnete, deren Titel ein Wort aus `kandidat` nennt (Gegenprobe: fehlt dort etwas?). Feste Auswahl (Hash der
    Vorgangsnummer), damit ein erneuter Lauf dieselbe Stichprobe ergibt."""
    schluessel = lambda v: hashlib.sha256(f'{thema["key"]}|{v.get("reference")}'.encode()).hexdigest()
    straenge = zuordnen(thema, daten)
    zeilen = []
    titel_je = {s["key"]: s for s in thema["straenge"]}
    for key, liste in straenge.items():
        for v in sorted(liste, key=schluessel)[:je_strang]:
            zeilen.append({"thema": thema["titel"], "art": "zugeordnet", "strang": titel_je[key]["titel"],
                           "grund": titel_je[key]["grund"], "v": v})
    drin = {v.get("reference") for liste in straenge.values() for v in liste}
    # Gegenprobe: nicht zugeordnete Vorgänge, deren Titel ein Wort aus `kandidat` nennt (weiter gefasst als die Regeln)
    kandidaten = [v for v in _vorgaenge(daten) if v.get("reference") not in drin and thema.get("kandidat")
                  and re.search(thema["kandidat"], v.get("name") or "", re.I)]
    for v in sorted(kandidaten, key=schluessel)[:ohne]:
        zeilen.append({"thema": thema["titel"], "art": "nicht zugeordnet (Gegenprobe)", "strang": "", "grund": "", "v": v})
    return zeilen
