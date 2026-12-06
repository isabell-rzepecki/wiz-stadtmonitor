"""Themenseiten (pipeline/themen.py; Übernahme aus dem Ratsatlas, 05.12.2026) mit erfundenen Daten: Regeln aus
Gremium und Titel, erste passende Regel, Strang „sonst“, Ausschlüsse, Pläne, Zeitraum, Seiten nur mit Freigabe,
Stichprobe; Fälle aus der Prüfung der Stichprobe von Hand (06.12.2026)."""
import copy
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from pipeline import config, site, themen


def _s(sid, datum, gremium_id, gremium="Gremium", **kw):
    return {"id": sid, "date": datum, "gremium_id": gremium_id, "gremium": gremium, "time": "19:00",
            "veroeffentlicht": datum, "pdf": f"https://example.org/{sid}.pdf", **kw}


def _v(ref, name, stationen, **kw):
    return {"reference": ref, "name": name, "locations": [], "verfahrenspunkt": False,
            "process": [{"sitzung": s, "date": d, "gremium": "Gremium", "top": "1", "titel": name} for s, d in stationen],
            **kw}


DATEN = {
    "meta": {"generated_at": "2026-12-05T04:30:00+00:00"},
    "sitzungen": [_s("s1", "2026-11-10", "BV", "Bau-, Verkehrs-, Umwelt- und Energieausschuss"),
                  _s("s2", "2026-12-15", "STVV", "Stadtverordnetenversammlung"),
                  _s("s3", "2025-02-01", "BV-2021", "Bau- und Verkehrsausschuss"),
                  _s("s4", "2024-03-01", "BV-2021", "Bau- und Verkehrsausschuss")],
    "vorgaenge": [
        _v("A/1", "[Test] Sanierung der Brücke über die Werra", [("s1", "2026-11-10"), ("s2", "2026-12-15")]),
        _v("A/2", "[Test] Photovoltaik auf dem Rathausdach", [("s1", "2026-11-10")]),
        _v("A/3", "[Test] Bericht des Bauamts", [("s3", "2025-02-01")]),
        _v("A/4", "[Test] Bericht ohne Bezug", [("s2", "2026-12-15")]),
        _v("A/5", "[Test] Ein Plan", [("s2", "2026-12-15")], plans=[{"key": "bplan:1"}]),
        _v("A/6", "[Test] Eröffnung", [("s1", "2026-11-10")], verfahrenspunkt=True),
        _v("A/7", "[Test] Straße vor Beginn der Daten", [("s4", "2024-03-01")]),
        _v("A/9", "[Test] Gehweg am Markt", [("s3", "2025-02-01")]),
    ],
}


def _thema(key):
    return next(t for t in themen.themen() if t["key"] == key)


class Konfiguration(unittest.TestCase):
    def test_themen(self):
        liste = themen.themen()
        self.assertEqual([t["key"] for t in liste], ["bauen-verkehr-umwelt", "soziales-familie-jugend-sport",
                                                     "stadtentwicklung-tourismus-kultur", "haushalt-finanzen",
                                                     "feuerwehr-sicherheit"])
        gremien = {g["id"] for g in config.STADT["gremien"]}
        for t in liste:
            straenge = {s["key"] for s in t["straenge"]}
            self.assertTrue(all(r["strang"] in straenge for r in t["regeln"]), t["key"])
            self.assertTrue(t["sonst"] is None or t["sonst"] in straenge, t["key"])
            self.assertLessEqual(set(t["gremien"]), gremien, t["key"])
            for r in t["regeln"]:
                for feld in ("titel", "ohne"):
                    if r.get(feld):
                        re.compile(r[feld])
            re.compile(t["kandidat"])
            re.compile(t.get("ohne") or "")
            self.assertIn("{stadt}", t["lead"])
        # alle fünf Themen nach Prüfung der Stichprobe von Hand freigegeben (06.12.2026)
        self.assertEqual([t["key"] for t in themen.freigegeben()], [t["key"] for t in liste])


class Zuordnung(unittest.TestCase):
    def test_regeln_reihenfolge_sonst_plaene_zeitraum(self):
        st = themen.zuordnen(_thema("bauen-verkehr-umwelt"), DATEN)
        refs = {k: [v["reference"] for v in x] for k, x in st.items()}
        # Plan vor Titel; erste passende Regel (Energie vor Verkehr: „Brücke“ nur Verkehr); „sonst“ nur aus den Gremien
        self.assertEqual(refs["bauleitplanung"], ["A/5"])
        self.assertEqual(refs["energie-umwelt"], ["A/2"])
        self.assertEqual(refs["verkehr"], ["A/1", "A/9"])   # neueste zuerst
        self.assertEqual(refs["bauen-weitere"], ["A/3"])   # Vorgängerausschuss BV-2021 zählt
        alle = [r for x in refs.values() for r in x]
        self.assertNotIn("A/4", alle)                       # weder Merkmal noch Gremium des Themas
        self.assertNotIn("A/6", alle)                       # Verfahrenspunkt
        self.assertNotIn("A/7", alle)                       # vor Beginn der Daten (Juli 2024)

    def test_ausschluesse_und_merkmal_anderer_themen(self):
        daten = copy.deepcopy(DATEN)
        daten["vorgaenge"] += [
            _v("B/1", "[Test] Pumptrack am Werraufer", [("s1", "2026-11-10")]),
            _v("B/2", "[Test] Kenntnisgabe einer überplanmäßigen Ausgabe für die Sanierung der Brücke", [("s1", "2026-11-10")]),
            _v("B/3", "[Test] Verkauf eines Grundstücks im Baugebiet „Alter Sportplatz“", [("s1", "2026-11-10")]),
            _v("B/4", "[Test] Perspektive Gebäude Kampstraße 3 / Jugendraum", [("s1", "2026-11-10")]),
            _v("B/5", "[Test] Pflege Rundwanderweg", [("s1", "2026-11-10")]),
        ]
        wo = {}
        for t in themen.themen():
            for k, liste in themen.zuordnen(t, daten).items():
                for v in liste:
                    wo.setdefault(v["reference"], set()).add(k)
        # im Bauausschuss beraten, aber Merkmal eines anderen Themas: dort, nicht unter „Weitere Vorgänge“
        self.assertEqual(wo["B/1"], {"sport"})
        # über- und außerplanmäßige Ausgaben nur unter Haushalt und Finanzen
        self.assertEqual(wo["B/2"], {"ausgaben"})
        # Regel „Sport“ gilt nicht für ein Baugebiet dieses Namens
        self.assertEqual(wo["B/3"], {"bauvorhaben"})
        # Straße nur als Adresse ist kein Verkehrsthema; Jugendraum zählt
        self.assertEqual(wo["B/4"], {"kinder-jugend"})
        # „Pflege“ eines Wegs ist keine Pflege im sozialen Sinn
        self.assertEqual(wo["B/5"], {"tourismus-kultur"})

    def test_stichprobe_fest_mit_gegenprobe(self):
        daten = copy.deepcopy(DATEN)
        daten["vorgaenge"].append(_v("A/8", "[Test] Neuer Spielplatz am Bauhof", [("s2", "2026-12-15")]))
        a = themen.stichprobe(_thema("bauen-verkehr-umwelt"), daten)
        b = themen.stichprobe(_thema("bauen-verkehr-umwelt"), daten)
        self.assertEqual([z["v"]["reference"] for z in a], [z["v"]["reference"] for z in b])
        gegen = [z["v"]["reference"] for z in a if z["art"].startswith("nicht")]
        self.assertIn("A/8", gegen)                         # „bau“ im Titel, aber keine Regel


class Symbole(unittest.TestCase):
    def test_jedes_symbol_vorhanden(self):
        from pipeline.symbole import SYMBOLE, icon, sprite
        for t in themen.themen():
            self.assertIn(t["symbol"], SYMBOLE, t["key"])
            self.assertRegex(t["farbe"], r"^#[0-9a-f]{6}$")
            for st in t["straenge"]:
                self.assertIn(st["symbol"], SYMBOLE, st["key"])
        self.assertEqual(icon("gibt-es-nicht"), "")
        self.assertEqual(sprite(["gibt-es-nicht"]), "")
        self.assertEqual(sprite(["herz", "herz"]).count("<symbol"), 1)

    def test_farbe_nur_hexwert(self):
        self.assertEqual(themen._farbe({"farbe": "red;background:url(x)"}), "")
        self.assertEqual(themen._farbe({"farbe": "#1f7a4d"}), ' style="--thema: #1f7a4d"')


class Seiten(unittest.TestCase):
    def _bauen(self, frei):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        export = Path(tmp.name) / "export"
        export.mkdir()
        (export / "vorgaenge.json").write_text(json.dumps(DATEN), encoding="utf-8")
        out = Path(tmp.name) / "out"
        cfg = copy.deepcopy(config.STADT)
        cfg["themen"]["freigegeben"] = frei
        with mock.patch.object(config, "EXPORT", export), mock.patch.object(config, "STADT", cfg):
            return out, themen.erzeugen(out)

    def test_alle_freigegeben(self):
        out, pfade = self._bauen(copy.deepcopy(config.STADT["themen"]["freigegeben"]))
        self.assertEqual(len(pfade), 6)
        self.assertTrue(all((out / p).is_file() for p in pfade))

    def test_ohne_freigabe_keine_seiten(self):
        out, pfade = self._bauen([])
        self.assertEqual(pfade, [])
        self.assertFalse((out / "thema").exists())

    def test_seite_mit_freigabe(self):
        out, pfade = self._bauen(["bauen-verkehr-umwelt"])
        self.assertEqual(pfade, ["thema/index.html", "thema/bauen-verkehr-umwelt/index.html"])
        seite = (out / "thema" / "bauen-verkehr-umwelt" / "index.html").read_text(encoding="utf-8")
        self.assertIn("<h1>Bauen, Verkehr und Umwelt</h1>", seite)
        # Kopf: Farbe und Icon des Themas, Kennzahlen; Icons nur als eingebettetes Sprite (kein Bild, kein Skript)
        self.assertIn('<div class="thema" style="--thema: #9a5200">', seite)
        self.assertIn('<header class="thema-kopf">', seite)
        self.assertIn('<ul class="thema-zahlen"><li><b>5</b> Vorgänge seit 1. Juli 2024</li><li><b>3</b> mit Beratung '
                      'seit Beginn der Wahlperiode am 1. April 2026</li><li>nächste Sitzung <b>15. Dezember 2026</b></li>',
                      seite)
        for name in ("bauen", "plan", "blatt", "strasse", "gebaeude", "weitere"):
            self.assertIn(f'<symbol id="sym-{name}" viewBox="0 0 24 24">', seite)
        self.assertNotIn("<img", seite.split('<main')[1])
        self.assertIn('<li><a href="#s-verkehr"><svg class="icon" aria-hidden="true" focusable="false"><use '
                      'href="#sym-strasse"/></svg>Straßen, Wege und Verkehr <span>2</span></a></li>', seite)
        self.assertIn("Grund: Titel nennt Straße", seite)
        # Trenner zwischen den Vorgängen seit Beginn der Wahlperiode und den älteren im selben Strang
        verkehr = seite[seite.index('id="s-verkehr"'):seite.index('id="s-bauvorhaben"')]
        self.assertLess(verkehr.index("Brücke"), verkehr.index('<li class="vl-trenner">Vor der Wahlperiode ab 1. April 2026</li>'))
        self.assertLess(verkehr.index("vl-trenner"), verkehr.index("Gehweg am Markt"))
        self.assertIn('href="../../vorgang/a-1/"', seite)
        self.assertIn("Nächste Sitzungen (1)", seite)       # Stadtverordnetenversammlung mit A/1, A/5 auf der Tagesordnung
        # Sitzung eines anderen Gremiums: nur die Punkte zum Thema (A/4 steht dort, gehört nicht zum Thema)
        self.assertIn('<span class="anzahl">2 von 3 Punkten zum Thema</span>', seite)
        self.assertNotIn("Bericht ohne Bezug", seite)
        self.assertIn('<figure class="thema-monate">', seite)
        self.assertNotIn("entschieden", seite.lower())
        self.assertEqual(re.findall(r"<script[^>]*>", seite), ['<script src="../../seitennav.js" defer>'])
        ics = (out / "thema" / "bauen-verkehr-umwelt" / "termine.ics").read_text(encoding="utf-8")
        self.assertIn("BEGIN:VCALENDAR", ics)
        self.assertIn("X-WR-CALNAME:Stadtmonitor: Bauen\\, Verkehr und Umwelt", ics)
        uebersicht = (out / "thema" / "index.html").read_text(encoding="utf-8")
        self.assertIn('<li class="thema-kachel" style="--thema: #9a5200"><a href="bauen-verkehr-umwelt/">', uebersicht)
        self.assertIn('<span class="kachel-titel">Bauen, Verkehr und Umwelt</span><span class="kachel-zahl">5 Vorgänge</span>',
                      uebersicht)

    def test_wege_zu_den_themen(self):
        # Menü „Themen“ der Karte mit je einer Karte pro Thema; je Ortsteil und Gremium die Themen mit Anzahl (06.12.2026)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        daten = copy.deepcopy(DATEN)
        daten["vorgaenge"][0]["locations"] = [{"ortsteil": "Gertenbach"}]
        export, out = Path(tmp.name) / "export", Path(tmp.name) / "out"
        export.mkdir()
        (export / "vorgaenge.json").write_text(json.dumps(daten), encoding="utf-8")
        out.mkdir()
        (out / "index.html").write_text((config.SITE_SRC / "index.html").read_text(encoding="utf-8"), encoding="utf-8")
        einleitung = '<main class="page" id="inhalt">\n    <h1>X</h1>\n    <p class="einleitung">Text.</p>\n  </main>'
        for pfad in ("ortsteil/gertenbach", "ortsteil/albshausen", "gremium/bv", "gremium/stvv"):
            (out / pfad).mkdir(parents=True)
            (out / pfad / "index.html").write_text(einleitung, encoding="utf-8")
        cfg = copy.deepcopy(config.STADT)
        cfg["themen"]["freigegeben"] = ["bauen-verkehr-umwelt", "haushalt-finanzen"]
        with mock.patch.object(config, "EXPORT", export), mock.patch.object(config, "STADT", cfg):
            themen.erzeugen(out)
            themen.erzeugen(out)  # ein zweiter Lauf setzt nichts doppelt ein
        index = (out / "index.html").read_text(encoding="utf-8")
        self.assertIn('data-mega="mega-themen"', index)
        self.assertNotIn("<!-- themen-kacheln -->", index)
        self.assertIn('<a class="card thema-karte" href="thema/bauen-verkehr-umwelt/" style="--thema: #9a5200">', index)
        self.assertIn('<span class="card-text">5 Vorgänge seit 1. Juli 2024</span>', index)
        self.assertIn('<a class="card thema-karte" href="thema/">', index)
        self.assertNotIn("soziales-familie", index.split('id="mega-themen"')[1].split("</section>")[0])
        self.assertIn('<symbol id="sym-muenzen"', index)
        # Gertenbach: A/1 (Brücke) steht unter Bauen; Albshausen ohne Vorgang ohne Zeile
        ortsteil = (out / "ortsteil" / "gertenbach" / "index.html").read_text(encoding="utf-8")
        self.assertEqual(ortsteil.count('<nav class="themen-verweis" aria-label="Themen">'), 1)
        self.assertLess(ortsteil.index('class="einleitung"'), ortsteil.index("themen-verweis"))
        self.assertIn('<li style="--thema: #9a5200"><a href="../../thema/bauen-verkehr-umwelt/">', ortsteil)
        self.assertIn('Bauen, Verkehr und Umwelt<span class="thema-anzahl">1</span>', ortsteil)
        self.assertIn("Vorgänge mit Bezug zu Gertenbach nach Thema seit 1. Juli 2024", ortsteil)
        self.assertNotIn("themen-verweis", (out / "ortsteil" / "albshausen" / "index.html").read_text(encoding="utf-8"))
        # Bauausschuss: A/1, A/2 (BV) und A/3, A/9 nur im früheren Ausschuss (BV-2021), also 2 Vorgänge hier
        gremium = (out / "gremium" / "bv" / "index.html").read_text(encoding="utf-8")
        self.assertIn('Bauen, Verkehr und Umwelt<span class="thema-anzahl">2</span>', gremium)
        self.assertIn("Vorgänge dieses Gremiums nach Thema", gremium)

    def test_fusszeile_mit_themen(self):
        self.assertIn('href="../thema/">Themen</a>', site.fusszeile("../", "", mit_themen=True))
        self.assertNotIn("thema/", site.fusszeile("../", ""))
        self.assertIn('href="thema/" aria-current="page">Themen', site.fusszeile("", "thema/", mit_themen=True))

    def test_menue_und_sitemap_ohne_freigabe(self):
        cfg = copy.deepcopy(config.STADT)
        cfg["themen"]["freigegeben"] = []
        with tempfile.TemporaryDirectory() as d, mock.patch.object(config, "STADT", cfg):
            out = site.build(Path(d) / "_site", mit_daten=False)
            index = (out / "index.html").read_text(encoding="utf-8")
            self.assertNotIn('href="thema/"', index)
            self.assertNotIn("<!-- themen -->", index)
            self.assertNotIn("mega-themen", index)
            self.assertNotIn('href="thema/"', (out / "impressum.html").read_text(encoding="utf-8"))
            self.assertNotIn("/thema/", (out / "sitemap.xml").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
