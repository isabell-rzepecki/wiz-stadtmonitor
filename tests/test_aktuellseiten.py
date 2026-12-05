"""Unterseiten „Nächste Sitzungen“ und „Neu auf der Tagesordnung“ (pipeline/aktuellseiten.py; Übernahme aus dem Ratsatlas,
05.12.2026) mit erfundenen Daten: Zeiträume, Reihenfolge, erste Einladung, Ortsteile, keine Frist."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from pipeline import aktuellseiten as ak
from pipeline import config, site


def _s(sid, datum, veroeffentlicht, gremium, **kw):
    return {"id": sid, "date": datum, "veroeffentlicht": veroeffentlicht, "gremium": gremium, "time": "19:00",
            "ort": "Rathaussaal", "pdf": f"https://example.org/{sid}.pdf", **kw}


def _v(ref, name, stationen, orte=(), **kw):
    return {"reference": ref, "name": name, "process": [{"sitzung": s, "date": "", "gremium": ""} for s in stationen],
            "locations": [{"ortsteil": o} for o in orte], **kw}


DATEN = {
    "meta": {"generated_at": "2026-12-05T04:30:00+00:00"},
    "sitzungen": [
        _s("s1", "2026-11-10", "2026-11-02", "Ortsbeirat Gertenbach"),
        _s("s2", "2026-12-08", "2026-11-25", "Ausschuss für Stadtentwicklung"),
        _s("s3", "2026-12-15", "2026-11-25", "Stadtverordnetenversammlung", time=None),
        _s("s4", "2026-12-07", "2026-11-30", "Jugendrat", oeffentlich=False),
        _s("s5", "2026-10-01", "2026-09-20", "Stadtverordnetenversammlung"),
        _s("s6", "2027-03-01", "2026-12-01", "Seniorenrat"),
    ],
    "vorgaenge": [
        _v("A/1", "[Test] Erst im Ausschuss, dann in der StVV", ["s2", "s3"], ["Gertenbach"]),
        _v("A/2", "[Test] Früher schon beraten", ["s5", "s3"]),
        _v("A/3", "[Test] Im Ortsbeirat", ["s1"], ["Gertenbach", "Gertenbach"]),
        _v("A/4", "[Test] Jugendrat", ["s4"], ["Gertenbach", "Kernstadt"]),
        _v("A/5", "[Test] Eröffnung", ["s2"], verfahrenspunkt=True),
    ],
}


class Daten(unittest.TestCase):
    def test_neu_auf_der_tagesordnung(self):
        liste = ak.neu_auf_der_tagesordnung(DATEN, "2026-12-05")
        # A/2 stand schon im September auf einer Einladung, A/5 ist ein Verfahrenspunkt, A/3 (02.11.) liegt vor dem
        # Fenster (06.11. bis 05.12.)
        self.assertEqual([(x["reference"], x["tag"], x["gremium"], x["ort"]) for x in liste], [
            ("A/4", "2026-11-30", "Jugendrat", "2 Ortsteile"),
            ("A/1", "2026-11-25", "Ausschuss für Stadtentwicklung", "Gertenbach")])
        # 30 Tage: 02.11. gehört am 01.12. noch dazu, am 02.12. nicht mehr
        self.assertIn("A/3", [x["reference"] for x in ak.neu_auf_der_tagesordnung(DATEN, "2026-12-01")])
        self.assertNotIn("A/3", [x["reference"] for x in ak.neu_auf_der_tagesordnung(DATEN, "2026-12-02")])

    def test_naechste_sitzungen(self):
        liste = ak.naechste_sitzungen(DATEN, "2026-12-05")
        # 8 Wochen: 01.03.2027 liegt dahinter; ohne Uhrzeit hinter denen mit Uhrzeit am selben Tag
        self.assertEqual([(s["date"], s["gremium"], s["punkte"]) for s in liste], [
            ("2026-12-07", "Jugendrat", 1), ("2026-12-08", "Ausschuss für Stadtentwicklung", 1),
            ("2026-12-15", "Stadtverordnetenversammlung", 2)])


class Seiten(unittest.TestCase):
    def test_seiten_und_sitemap(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            export = tmp / "export"
            export.mkdir()
            (export / "vorgaenge.json").write_text(json.dumps(DATEN), encoding="utf-8")
            out = tmp / "out"
            with mock.patch.object(config, "EXPORT", export):
                pfade = ak.erzeugen(out)
            neu = (out / "neu-auf-der-tagesordnung" / "index.html").read_text(encoding="utf-8")
            sitz = (out / "naechste-sitzungen" / "index.html").read_text(encoding="utf-8")
            seiten = site.oeffentliche_seiten(out)
        self.assertEqual(pfade, ["naechste-sitzungen/index.html", "neu-auf-der-tagesordnung/index.html"])
        self.assertIn("naechste-sitzungen/index.html", seiten)
        self.assertIn("neu-auf-der-tagesordnung/index.html", seiten)
        # Link auf die Seite je Vorgang, Gremium und Ortsteil als Chips
        self.assertIn('<a class="akts-titel" href="../vorgang/a-1/">[Test] Erst im Ausschuss, dann in der StVV</a>', neu)
        self.assertIn('<span class="akts-chip">Ausschuss für Stadtentwicklung</span>'
                      '<span class="akts-chip akts-chip-ort">Gertenbach</span>', neu)
        self.assertIn('title="Gertenbach, Kernstadt">2 Ortsteile</span>', neu)
        self.assertLess(neu.index("Montag, 30.11.2026"), neu.index("Mittwoch, 25.11.2026"))
        self.assertNotIn("Früher schon beraten", neu)
        self.assertIn("2 Vorgänge bis 05.12.2026", neu)
        self.assertNotIn("Im Ortsbeirat", neu)
        # Sitzungen: Woche, Datumskachel, Einladung, nicht öffentlich, Zahl der Vorgänge, keine Frist
        self.assertIn("Woche vom 07.12. bis 13.12.2026", sitz)
        self.assertIn("<b>7</b>Mo</span>", sitz)
        self.assertIn('href="https://example.org/s2.pdf"', sitz)
        self.assertIn('<span class="akts-chip">nicht öffentlich</span>', sitz)
        self.assertIn("2 Vorgänge auf der Tagesordnung", sitz)
        self.assertNotIn("Seniorenrat", sitz)
        self.assertNotIn("Frist für Anträge:", sitz)   # nur der Hinweis in den Grenzen, keine berechnete Frist
        self.assertIn("<summary>Grenzen</summary>", sitz)

    def test_ohne_daten_keine_seiten(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(ak.erzeugen(Path(tmp), mit_daten=False), [])
            with mock.patch.object(config, "EXPORT", Path(tmp) / "fehlt"):
                self.assertEqual(ak.erzeugen(Path(tmp) / "out"), [])


if __name__ == "__main__":
    unittest.main()
