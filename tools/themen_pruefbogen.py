"""Prüfbogen der Themenseiten: Stichprobe der Zuordnung zur Prüfung von Hand (Excel), vor der Freischaltung eines Themas.

Zweck: Die Themenseiten (pipeline/themen.py) ordnen Vorgänge nur über Gremium und Wörter im Titel zu. Bevor ein Thema
online geht (config/stadt.json → themen.freigegeben), prüft eine ortskundige Person eine Stichprobe: je Strang einige
zugeordnete Vorgänge (passt die Zuordnung?) und eine Gegenprobe nicht zugeordneter Vorgänge (fehlt dort etwas?).

Aufruf aus dem Wurzelverzeichnis des Repositorys, mit data/export/vorgaenge.json:
  python tools/themen_pruefbogen.py ZIEL.xlsx [--thema KEY …]
Die Datei enthält nur öffentliche Angaben aus den Einladungen (Titel nach dem Namensfilter, Gremium, Datum); sie gehört
trotzdem nicht ins Repository. Das Ergebnis der Prüfung fließt als Änderung der Regeln in config/stadt.json ein.
"""
import argparse
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from pipeline import config, themen, vorgangsseiten  # noqa: E402
from pipeline.ortsteilseiten import _daten, datum  # noqa: E402

SPALTEN = [  # (Überschrift, Breite, auszufüllen)
    ("Nr.", 5, False), ("Art", 24, False), ("Strang", 30, False), ("Grund der Zuordnung", 40, False),
    ("Vorgang", 16, False), ("Titel", 70, False), ("Letzte Beratung", 34, False), ("Seite des Vorgangs", 40, False),
    ("Passt? (ja/nein)", 14, True), ("Besser in Strang oder Thema", 28, True), ("Anmerkung", 40, True),
]
ANLEITUNG = [
    "Prüfbogen der Themenseiten des Stadtmonitors",
    "",
    "Je Thema ein Blatt. Oben stehen zugeordnete Vorgänge (passt die Zuordnung zum Strang?), unten eine Gegenprobe nicht "
    "zugeordneter Vorgänge (gehört einer davon doch zum Thema?).",
    "Bitte je Zeile „ja“ oder „nein“ eintragen; bei „nein“ gern, wohin der Vorgang besser passt, und eine kurze Anmerkung.",
    "Keine Namen von Personen eintragen. Der Titel stammt aus der Einladung; die Seite des Vorgangs zeigt alle Beratungen.",
    "Aus den Antworten werden die Regeln angepasst; erst danach wird ein Thema freigeschaltet.",
]


def _zeile(nr, z, basis):
    v = z["v"]
    d, letzter = themen._letzte(v)
    seite = f"{basis}{vorgangsseiten.pfad(v['reference'])}" if v.get("reference") else ""
    return [nr, z["art"], z["strang"], z["grund"], v.get("vorlage") or v.get("reference") or "", v.get("name") or "",
            f"{letzter.get('gremium', '')}, {datum(d)}" if d else "", seite, "", "", ""]


def erstellen(ziel, keys=None):
    daten = _daten()
    if not daten.get("vorgaenge"):
        raise SystemExit("Keine Daten: zuerst python -m pipeline build (data/export/vorgaenge.json)")
    basis = config.SITE_URL or "https://stadtmonitor-witzenhausen.de/"
    wb = Workbook()
    info = wb.active
    info.title = "Anleitung"
    for i, text in enumerate(ANLEITUNG, 1):
        info.cell(row=i, column=1, value=text).alignment = Alignment(wrap_text=True)
    info["A1"].font = Font(bold=True, size=13)
    info.column_dimensions["A"].width = 110
    gelb = PatternFill("solid", fgColor="FFF3C4")
    gesamt = 0
    for t in themen.themen():
        if keys and t["key"] not in keys:
            continue
        zeilen = themen.stichprobe(t, daten)
        ws = wb.create_sheet(t["titel"][:31])
        for c, (kopf, breite, _) in enumerate(SPALTEN, 1):
            zelle = ws.cell(row=1, column=c, value=kopf)
            zelle.font = Font(bold=True)
            ws.column_dimensions[zelle.column_letter].width = breite
        auswahl = DataValidation(type="list", formula1='"ja,nein"', allow_blank=True)
        ws.add_data_validation(auswahl)
        for i, z in enumerate(zeilen, 1):
            for c, wert in enumerate(_zeile(i, z, basis), 1):
                zelle = ws.cell(row=i + 1, column=c, value=wert)
                zelle.alignment = Alignment(wrap_text=True, vertical="top")
                if SPALTEN[c - 1][2]:
                    zelle.fill = gelb
            auswahl.add(f"I{i + 1}")
        ws.freeze_panes = "A2"
        gesamt += len(zeilen)
    wb.save(ziel)
    return gesamt


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("ziel", type=Path)
    ap.add_argument("--thema", action="append", help="nur diese Themen (Schlüssel aus config/stadt.json)")
    a = ap.parse_args(argv)
    n = erstellen(a.ziel, a.thema)
    print(f"Prüfbogen mit {n} Zeilen → {a.ziel}")


if __name__ == "__main__":
    main()
