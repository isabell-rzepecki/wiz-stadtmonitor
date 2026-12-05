"""Unterseiten zum Block „Aktuell in <Stadt>“ im Startfenster (Übernahme aus dem Ratsatlas, Entscheidungen des
Auftraggebers vom 30.11.2026, für den Stadtmonitor angepasst am 05.12.2026):

- naechste-sitzungen/: alle angekündigten Sitzungen ab dem Datenstand bis SITZUNGEN_TAGE Tage danach, nach Tag und
  Uhrzeit, je Woche eine Karte; je Sitzung Datumskachel, Gremium, Uhrzeit, Ort, Zahl der Tagesordnungspunkte und
  Einladung. Die Stadt lädt etwa ein bis zwei Wochen vorher ein; spätere Sitzungen kennt der Stadtmonitor noch nicht.
- neu-auf-der-tagesordnung/: alle Vorgänge, die in den letzten NEU_TAGE Tagen bis zum Datenstand zum ersten Mal auf
  einer Einladung standen (Tag der Veröffentlichung der Einladung, `veroeffentlicht`), neueste zuerst, je Tag eine
  Karte; je Vorgang Titel (mit Link auf die Seite je Vorgang), Gremium und Ortsteil als Chips, Vorgangsnummer. Die Stadt
  veröffentlicht keine Vorlagen; „neu“ heißt hier: zum ersten Mal auf einer Tagesordnung, nicht „neu eingereicht“.

Grundlage ist data/export/vorgaenge.json, dieselben Daten wie die Karte; Titel sind bereits durch den Namensfilter
gelaufen. Verfahrenspunkte (Eröffnung, Niederschrift usw.) zählen nicht. Eine Frist für Anträge nennt die Seite nicht:
Die Geschäftsordnung der Stadtverordnetenversammlung liegt nicht als belegte Quelle vor (Entscheidung 05.12.2026).
"""
from collections import defaultdict
from datetime import date, timedelta

from . import config, vorgangsseiten
from .ortsteilseiten import _daten, _seite, _stand, e

NEU_PFAD = "neu-auf-der-tagesordnung/"
SITZUNGEN_PFAD = "naechste-sitzungen/"
NEU_TAGE = 30
SITZUNGEN_TAGE = 56   # 8 Wochen
WOCHENTAG = ("Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag")
STADTWEIT = "stadtweit"


def _kurz(iso):
    return f"{iso[8:10]}.{iso[5:7]}.{iso[:4]}"


def _tag(iso):
    return f"{WOCHENTAG[date.fromisoformat(iso).weekday()]}, {_kurz(iso)}"


def _vorgaenge(daten):
    """Vorgänge mit Seite (ohne Verfahrenspunkte, mit Vorgangsnummer), wie vorgangsseiten.erzeugen."""
    return [v for v in daten.get("vorgaenge") or () if not v.get("verfahrenspunkt") and v.get("reference")]


def erstmals(v, sitzungen):
    """(Tag der ersten veröffentlichten Einladung, Sitzung) eines Vorgangs; ohne Einladung mit Datum None."""
    treffer = [(sitzungen[s["sitzung"]]["veroeffentlicht"], sitzungen[s["sitzung"]]) for s in v.get("process") or ()
               if s.get("sitzung") in sitzungen and sitzungen[s["sitzung"]].get("veroeffentlicht")]
    return min(treffer, key=lambda t: (t[0], t[1]["date"], t[1]["id"])) if treffer else None


def ortsteile(v):
    """Ortsteile eines Vorgangs in der Reihenfolge der Ortsbezüge, ohne Doppelte."""
    namen = []
    for loc in v.get("locations") or ():
        if loc.get("ortsteil") and loc["ortsteil"] not in namen:
            namen.append(loc["ortsteil"])
    return namen


def ort_text(v):
    namen = ortsteile(v)
    if not namen:
        return STADTWEIT
    return namen[0] if len(namen) == 1 else f"{len(namen)} Ortsteile"


def neu_auf_der_tagesordnung(daten, heute):
    """Vorgänge, deren erste Einladung in den letzten NEU_TAGE Tagen bis `heute` (ISO-Tag) erschienen ist, neueste
    zuerst (Tag der Einladung, Sitzungstag, Vorgangsnummer)."""
    sitzungen = {s["id"]: s for s in daten.get("sitzungen") or ()}
    ab = (date.fromisoformat(heute) - timedelta(days=NEU_TAGE - 1)).isoformat()
    liste = []
    for v in _vorgaenge(daten):
        erst = erstmals(v, sitzungen)
        if erst and ab <= erst[0] <= heute:
            liste.append({"reference": v["reference"], "name": v["name"], "tag": erst[0], "sitzung": erst[1]["date"],
                          "gremium": erst[1]["gremium"], "ort": ort_text(v), "ortsteile": ortsteile(v)})
    return sorted(liste, key=lambda x: (x["tag"], x["sitzung"], x["reference"]), reverse=True)


def naechste_sitzungen(daten, heute):
    """Sitzungen von `heute` bis SITZUNGEN_TAGE Tage danach, nach Tag und Uhrzeit, mit der Zahl der Vorgänge auf der
    Tagesordnung (ohne Verfahrenspunkte)."""
    bis = (date.fromisoformat(heute) + timedelta(days=SITZUNGEN_TAGE)).isoformat()
    punkte = defaultdict(set)
    for v in _vorgaenge(daten):
        for s in v.get("process") or ():
            punkte[s.get("sitzung")].add(v["reference"])
    liste = [{**s, "punkte": len(punkte.get(s["id"], ()))} for s in daten.get("sitzungen") or ()
             if heute <= s["date"] <= bis]
    return sorted(liste, key=lambda s: (s["date"], s.get("time") or "99", s["gremium"]))


# --- Seiten ---------------------------------------------------------------------------------------------------------

# Symbole wie im Startfenster (site/index.html), hier eingebettet: Textseiten laden kein Symbolblatt, die CSP erlaubt
# keine Skripte
SYMBOL = {
    "doc": '<path d="M14 3H6.5A2.5 2.5 0 0 0 4 5.5v13A2.5 2.5 0 0 0 6.5 21h11a2.5 2.5 0 0 0 2.5-2.5V9z"/>'
           '<path d="M14 3v6h6M8 13h8M8 17h5"/>',
    "calendar": '<rect x="3.5" y="5" width="17" height="15.5" rx="2.5"/><path d="M3.5 10h17M8 3v4M16 3v4"/>',
    "external": '<path d="M14 4h6v6M20 4l-9 9"/><path d="M18 14v4.5a1.5 1.5 0 0 1-1.5 1.5h-11A1.5 1.5 0 0 1 4 18.5v-11'
                'A1.5 1.5 0 0 1 5.5 6H10"/>',
}


def _symbol(name):
    return (f'<svg class="akts-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{SYMBOL[name]}</svg>')


def _kopf(symbol, titel, zusatz, anker):
    return (f'<h2 class="akts-h" id="{anker}"><span class="akts-icon">{_symbol(symbol)}</span>{titel}'
            f' <span class="akts-zusatz">· {zusatz}</span></h2>')


def _gruppiert(eintraege, schluessel):
    gruppen = defaultdict(list)
    for x in eintraege:
        gruppen[schluessel(x)].append(x)
    return gruppen


def _woche(iso):
    """Montag der Kalenderwoche."""
    d = date.fromisoformat(iso)
    return (d - timedelta(days=d.weekday())).isoformat()


def _vorgang(x, vor):
    orte = f' title="{e(", ".join(x["ortsteile"]))}"' if len(x["ortsteile"]) > 1 else ""
    return (f'<li><a class="akts-titel" href="{vor}{vorgangsseiten.pfad(x["reference"])}">{e(x["name"])}</a>'
            f'<span class="akts-chips"><span class="akts-chip">{e(x["gremium"])}</span>'
            f'<span class="akts-chip akts-chip-ort"{orte}>{e(x["ort"])}</span>'
            f'<span class="akts-ref">Sitzung {_kurz(x["sitzung"])} · {e(x["reference"])}</span></span></li>')


def _sitzung(s, heute):
    d = date.fromisoformat(s["date"])
    tag = "heute" if s["date"] == heute else WOCHENTAG[d.weekday()]
    uhr = f' · {e(s["time"])} Uhr' if s.get("time") else ""
    ort = f' · {e(s["ort"])}' if s.get("ort") else ""
    chips = []
    if s.get("oeffentlich") is False:
        chips.append('<span class="akts-chip">nicht öffentlich</span>')
    if s["punkte"]:
        chips.append(f'<span class="akts-chip">{s["punkte"]} {"Vorgang" if s["punkte"] == 1 else "Vorgänge"} auf der '
                     f'Tagesordnung</span>')
    chips = f'<span class="akts-chips">{"".join(chips)}</span>' if chips else ""
    pdf = (f'<a class="akts-to" href="{e(s["pdf"])}" rel="noopener" title="Einladung (PDF)">{_symbol("external")}'
           f'<span class="visually-hidden">Einladung {e(s["gremium"])}, {_kurz(s["date"])} (PDF)</span></a>'
           if s.get("pdf") else "")
    return (f'<li class="akts-sitzung"><span class="akts-cal" aria-hidden="true"><b>{d.day}</b>'
            f'{WOCHENTAG[d.weekday()][:2]}</span><span class="akts-body"><span class="akts-name">{e(s["gremium"])}'
            f'</span><span class="akts-meta"><span class="visually-hidden">{_kurz(s["date"])}, </span>{tag}{uhr}{ort}'
            f'</span>{chips}</span>{pdf}</li>')


def _mehr(grenzen, quellen, vor):
    punkte = "".join(f"<li>{g}</li>" for g in grenzen)
    return (f'    <details class="sitzung akts-mehr"><summary>Grenzen</summary><ul>{punkte}</ul></details>\n'
            f'    <details class="sitzung akts-mehr"><summary>Quellen</summary><p>{quellen}</p></details>\n'
            f'    <p><a href="{vor}">Zur Karte</a> · <a href="{vor}sitzungen/">Alle Sitzungen</a></p>')


QUELLE = "Einladungen in den amtlichen Bekanntmachungen der Stadt {stadt}; Zuordnung zu Vorgängen und Ortsteilen abgeleitet."


def body_neu(liste, heute, vor="../"):
    stadt = config.STADT["stadt"]["name"]
    tage = _gruppiert(liste, lambda x: x["tag"])
    karten = "".join(
        f'    <section class="akts-card akts-card-neu" aria-labelledby="t{t}">'
        f'{_kopf("doc", _tag(t), "1 Vorgang" if len(vs) == 1 else f"{len(vs)} Vorgänge", "t" + t)}'
        f'<ul class="akts-liste">{"".join(_vorgang(x, vor) for x in vs)}</ul></section>\n'
        for t, vs in tage.items())
    leer = "" if liste else "    <p>In diesem Zeitraum ist kein Vorgang neu auf eine Tagesordnung gekommen.</p>\n"
    anzahl = "1 Vorgang" if len(liste) == 1 else f"{len(liste)} Vorgänge"
    return f"""    <h1>Neu auf der Tagesordnung</h1>
    <p class="einleitung">Alle Vorgänge, die in den letzten {NEU_TAGE} Tagen zum ersten Mal auf einer Einladung eines Gremiums der Stadt {e(stadt)} standen, die neuesten zuerst: {anzahl} bis {_kurz(heute)}. Ein Klick öffnet die Seite des Vorgangs mit allen Beratungen.</p>
{karten}{leer}{_mehr([
        "Geordnet nach dem Tag, an dem die Einladung in den amtlichen Bekanntmachungen erschienen ist.",
        "Die Stadt veröffentlicht keine Vorlagen. „Neu“ heißt hier: zum ersten Mal auf einer Tagesordnung, nicht "
        "„neu eingereicht“. Was vor Juli 2024 schon beraten wurde, kann als neu erscheinen.",
        "Der Ortsteil ist abgeleitet; „stadtweit“ heißt: ohne erkannten Ortsbezug. Namen von Personen sind aus den Titeln "
        "entfernt."], QUELLE.format(stadt=e(stadt)), vor)}"""


def body_sitzungen(liste, heute, vor="../"):
    stadt = config.STADT["stadt"]["name"]
    wochen = _gruppiert(liste, lambda s: _woche(s["date"]))

    def kopf(montag, ss):
        sonntag = (date.fromisoformat(montag) + timedelta(days=6)).isoformat()
        return _kopf("calendar", f"Woche vom {_kurz(montag)[:6]} bis {_kurz(sonntag)}",
                     "1 Sitzung" if len(ss) == 1 else f"{len(ss)} Sitzungen", "w" + montag)
    karten = "".join(f'    <section class="akts-card akts-card-sitzungen" aria-labelledby="w{w}">{kopf(w, ss)}'
                     f'<ul class="akts-liste">{"".join(_sitzung(s, heute) for s in ss)}</ul></section>\n'
                     for w, ss in wochen.items())
    leer = "" if liste else "    <p>Zurzeit ist keine Sitzung angekündigt.</p>\n"
    anzahl = "1 Sitzung" if len(liste) == 1 else f"{len(liste)} Sitzungen"
    abo = (f'    <p><a class="mehr-link" href="{vor}data/export/abo/alle.ics">Alle Termine in den Kalender (.ics)</a></p>\n'
           if (config.EXPORT / "abo").exists() else "")
    return f"""    <h1>Nächste Sitzungen</h1>
    <p class="einleitung">Alle angekündigten Sitzungen der Stadtverordnetenversammlung, der Ausschüsse, Ortsbeiräte und Beiräte der Stadt {e(stadt)} in den nächsten 8 Wochen: {anzahl} ab {_kurz(heute)}.</p>
{abo}{karten}{leer}{_mehr([
        "Die Stadt veröffentlicht die Einladung etwa ein bis zwei Wochen vor der Sitzung. Spätere Sitzungen kennt der "
        "Stadtmonitor erst dann; die Liste ist deshalb meist kurz.",
        "Die Zahl der Vorgänge zählt die Punkte der Tagesordnung ohne Verfahrenspunkte (Eröffnung, Niederschrift usw.).",
        "Eine Frist für Anträge nennt diese Seite nicht. Maßgeblich ist die Geschäftsordnung der "
        "Stadtverordnetenversammlung.",
        "Absagen und kurzfristige Änderungen erscheinen erst, wenn die Stadt sie bekanntmacht, und dann mit der nächsten "
        "Aktualisierung."], QUELLE.format(stadt=e(stadt)), vor)}"""


def erzeugen(out, mit_daten=True):
    """Schreibt out/naechste-sitzungen/ und out/neu-auf-der-tagesordnung/; gibt die Pfade zurück. Ohne Daten keine
    Seiten."""
    if not mit_daten:
        return []
    daten = _daten()
    if not daten.get("meta") or not daten.get("sitzungen"):
        return []
    heute = _stand(daten).isoformat()
    seiten = [
        (SITZUNGEN_PFAD, "Nächste Sitzungen",
         "Alle angekündigten Sitzungen der Stadtverordnetenversammlung, Ausschüsse, Ortsbeiräte und Beiräte der nächsten "
         "8 Wochen, mit Einladung und Quellenangabe.", body_sitzungen(naechste_sitzungen(daten, heute), heute)),
        (NEU_PFAD, "Neu auf der Tagesordnung",
         "Alle Vorgänge, die in den letzten 30 Tagen zum ersten Mal auf einer Tagesordnung der Gremien standen, nach Tag "
         "der Einladung geordnet.", body_neu(neu_auf_der_tagesordnung(daten, heute), heute)),
    ]
    pfade = []
    for pfad, titel, beschreibung, inhalt in seiten:
        ziel = out / pfad / "index.html"
        ziel.parent.mkdir(parents=True, exist_ok=True)
        ziel.write_text(_seite(titel, beschreibung, "../", inhalt), encoding="utf-8")
        pfade.append(f"{pfad}index.html")
    return pfade
