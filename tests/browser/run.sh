#!/usr/bin/env bash
# Browser-Prüfung: Seite zweimal zusammenstellen (ohne Daten und mit den Testdaten aus tests/fixtures),
# je einen lokalen Server starten und die Tests ausführen. Aufruf aus dem Wurzelverzeichnis:
#   bash tests/browser/run.sh      (einmalig vorher: npm install --prefix tests/browser und
#                                   cd tests/browser && npx playwright install chromium, oder CHROMIUM=<Pfad> setzen)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
TMP="$(mktemp -d)"
trap 'kill $(jobs -p) 2>/dev/null || true; rm -rf "$TMP"' EXIT
cd "$ROOT"
python3 -c "from pathlib import Path; from pipeline import site; site.build(Path('$TMP/leer'), mit_daten=False)"
# Menü „Themen“ bleibt stehen (Themenseiten folgen unten zu den Testdaten und füllen es)
python3 -c "from pathlib import Path; from unittest import mock; from pipeline import site; mock.patch.object(site, 'themen_link_entfernen', lambda seite: None).start(); site.build(Path('$TMP/test'), mit_daten=False)"
cp tests/fixtures/vorgaenge.json "$TMP/test/data/export/vorgaenge.json"
# Seiten je Vorgang zu den Testdaten (pipeline/vorgangsseiten.py)
python3 -c "from pathlib import Path; from unittest import mock; from pipeline import config, vorgangsseiten; mock.patch.object(config, 'EXPORT', Path('$TMP/test/data/export')).start(); vorgangsseiten.erzeugen(Path('$TMP/test'))"
# Seiten je Ortsteil und je Gremium zu den Testdaten (kompakte Zeilen, Navigation „Auf dieser Seite“)
python3 -c "from pathlib import Path; from unittest import mock; from pipeline import config, ortsteilseiten; mock.patch.object(config, 'EXPORT', Path('$TMP/test/data/export')).start(); ortsteilseiten.erzeugen(Path('$TMP/test')); ortsteilseiten.gremien_erzeugen(Path('$TMP/test'))"
# Themenseiten zu den Testdaten, nur hier alle Themen freigeschaltet (im Repository noch keins; pipeline/themen.py)
python3 -c "import copy; from pathlib import Path; from unittest import mock; from pipeline import config, themen; c = copy.deepcopy(config.STADT); c['themen']['freigegeben'] = [t['key'] for t in c['themen']['liste']]; mock.patch.object(config, 'STADT', c).start(); mock.patch.object(config, 'EXPORT', Path('$TMP/test/data/export')).start(); themen.erzeugen(Path('$TMP/test'))"
# Unterseiten zum Block „Aktuell“ zu den Testdaten (pipeline/aktuellseiten.py; Stand der Testdaten 23.10.2026)
python3 -c "from pathlib import Path; from unittest import mock; from pipeline import config, aktuellseiten; mock.patch.object(config, 'EXPORT', Path('$TMP/test/data/export')).start(); aktuellseiten.erzeugen(Path('$TMP/test'))"
# Teilen-Knopf und -Zeile in die eben erzeugten Seiten (pipeline/site.py, teilen_einsetzen; sonst im Build)
python3 -c "from pathlib import Path; from pipeline import site; site.teilen_einsetzen(Path('$TMP/test'))"
# Kalender und Feeds zu den Testdaten (pipeline/abo.py), Stand fest wie die Uhr im Browsertest
python3 -c "import json; from pathlib import Path; from pipeline import abo; abo.schreiben(json.load(open('tests/fixtures/vorgaenge.json', encoding='utf-8')), '2026-10-24T10:00:00Z', Path('$TMP/test/data/export/abo'))"
# Kartenebene Bauleitplanung: eine erfundene Testfläche (keine Daten der Stadt; deren Umringe liegen nicht im Repository)
# Ortsbezirksflächen (Gemarkungen, HVBG, dl-de/zero-2.0; im Repository)
cp data/geo/dl-de-zero/ortsbezirke.geojson "$TMP/test/data/export/flaechen.json"
mkdir -p "$TMP/test/data/export/karte" && cp tests/fixtures/bauleitplanung_test.json "$TMP/test/data/export/karte/bauleitplanung.json"
# Umweltebene Schutzgebiete Natur: erfundene Testflächen
cp tests/fixtures/umwelt_natur_test.json "$TMP/test/data/export/karte/umwelt_natur.json"
# Wohnen und Boden: Kennzahlen aus dem Export (Bodenrichtwerte 2024, Zensus 2022; öffentliche Daten)
cp tests/fixtures/wohnen.json "$TMP/test/data/export/wohnen.json"
# Wahlen: amtliche Ergebnisse aus dem Export (ohne Personennamen)
cp tests/fixtures/wahlen.json "$TMP/test/data/export/wahlen.json"
# Beteiligung: erfundenes Testverfahren mit laufender Frist
cp tests/fixtures/beteiligung_test.json "$TMP/test/data/export/beteiligung.json"
# Eigentum: Unternehmen aus dem Beteiligungsbericht (ohne Personen)
cp tests/fixtures/eigentum.json "$TMP/test/data/export/eigentum.json"
# Gebäude 2D/3D: Kacheln eines Ortsteils aus dem Stand im Repository (ALKIS und LoD2, HVBG, Geobasisdaten)
python3 -c "from pathlib import Path; from pipeline import gebaeude; gebaeude.export(Path('$TMP/test/data/export/karte/gebaeude.pmtiles'), nur='gertenbach')" >/dev/null
# Bodenrichtwertzonen 2022 und 2024 (HVBG, Datendienst; im Repository) für die Seite Wohnen und Eigentum
python3 -c "from pathlib import Path; from pipeline import wohnen; wohnen.zonen_kacheln(['2022-01-01', '2024-01-01'], Path('$TMP/test/data/export/karte/bodenrichtwerte_zonen.pmtiles'))" >/dev/null
# Zuzug und Wegzug: amtliche Zahlen (HSL) und Gemeindegrenzen (HVBG) aus dem Repository, wie im Export zusammengeführt
python3 -c "import json; d=json.load(open('data/wanderung/wanderung.json')); d['geo']=json.load(open('data/geo/dl-de-zero/wanderung_geo.json')); json.dump(d, open('$TMP/test/data/export/wanderung.json','w'), ensure_ascii=False)"
# Strukturdaten: Datenvertrag „Strukturdaten v1“ aus dem Repository (Zensus 2022, Wegweiser Kommune; offene Lizenzen)
cp -r data/strukturdaten "$TMP/test/data/strukturdaten"
# freie Ports (ein belegter Port hätte sonst einen fremden Server getestet), dann warten, bis beide Server antworten
frei() { python3 -c "import socket; s=socket.socket(); s.bind(('127.0.0.1', 0)); print(s.getsockname()[1])"; }
P_LEER="$(frei)"; P_TEST="$(frei)"
while [ "$P_TEST" = "$P_LEER" ]; do P_TEST="$(frei)"; done
python3 tests/browser/server.py "$P_LEER" "$TMP/leer" >"$TMP/server_leer.log" 2>&1 &
python3 tests/browser/server.py "$P_TEST" "$TMP/test" >"$TMP/server_test.log" 2>&1 &
for p in "$P_LEER" "$P_TEST"; do
  for _ in $(seq 50); do curl -sf -o /dev/null "http://127.0.0.1:$p/stadt.json" && break; sleep 0.1; done
  curl -sf -o /dev/null "http://127.0.0.1:$p/stadt.json" || { echo "Testserver auf Port $p antwortet nicht"; cat "$TMP"/server_*.log; exit 1; }
done
SITE_LEER="http://127.0.0.1:$P_LEER/" SITE="http://127.0.0.1:$P_TEST/" node --test tests/browser/smoke.test.mjs
