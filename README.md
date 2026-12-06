# Stadtmonitor Witzenhausen (wiz-stadtmonitor)

Der Stadtmonitor erschließt die Sitzungsinformationen der Stadt Witzenhausen in drei Dimensionen: **räumlich** (Karte und Liste nach Ortsbezirk), **zeitlich** (Sitzungskalender, Zeitleiste, Prozesslinie über die Vorlagennummer) und **nach Gremien**. Jede Angabe ist auf ein Quelldokument rückführbar.

**Stand:** Die Pipeline ruft täglich alle Einladungen ab, liest Kopf und Tagesordnung, fasst TOPs über die Vorlagennummer zu Vorgängen zusammen und verortet nach Stufe A (Ortsbeirat → Ortsteil) sowie über Plannummern der Bauleitplanung. Stufe B gleicht die Titel mit Straßen- und Lagenamen (Hauskoordinaten und Lagebezeichnungen der HVBG), Gemarkungen, Ortsteilnamen und Flurstücksangaben ab.

## Quellen und Grenzen

- **Grundlage** sind die Einladungen (PDF) in den [amtlichen Bekanntmachungen](https://www.witzenhausen.eu/amtliche-bekanntmachungen/), veröffentlicht ab Juli 2024.
- **Was fehlt:** Beschlussergebnisse, Niederschriften und Vorlagentexte sind dort nicht veröffentlicht. Die Prozesslinie kennzeichnet sie als Lücke.
- **Ergebnis über Bekanntmachungen:** Satzungen, Gebührenordnungen, Haushalt, Jahresabschlüsse und Bebauungspläne muss die Stadt nach dem Beschluss bekannt machen (`pipeline/rechtsakte.py`). Die meisten Bekanntmachungen nennen das Datum des Beschlusses der Stadtverordnetenversammlung; über dieses Datum und den Gegenstand werden sie dem Tagesordnungspunkt zugeordnet („sicher“). Ohne Beschlussdatum gilt ein eindeutiger Treffer nur als „möglicherweise“. Haushalt und Jahresabschluss werden über Art und Jahr zugeordnet. Die Prüfliste steht im Audit `rechtsakte.tsv` (Zuordnung, Grund, Kandidaten); von Hand bestätigte Zuordnungen stehen in `config/rechtsakte_geprueft.tsv`.
- **Stellungnahmen der Ortsbeiräte** (`pipeline/stellungnahmen.py`): Ortsbeiratspunkte zu Haushalt, Nachtrag, Investitionsprogramm und Bauleitplänen tragen keine Vorlagennummer. Sie erscheinen als abgeleitete Station im Vorgang der Stadtverordnetenversammlung, zugeordnet nur über eindeutige Schlüssel (Haushaltsjahr, Jahr der Beratung, Planverfahren) und nur zu einem Beschluss nach der Beratung im Ortsbeirat. Gezählt wird, wie viele der 16 Ortsbezirke die Angelegenheit auf der Tagesordnung hatten, nicht was sie beschlossen. Audit: `stellungnahmen.tsv`.
- **Termine abonnieren** (`pipeline/abo.py`): Kalender (iCalendar, `.ics`) und Feed (Atom) unter `data/export/abo/`, je Ortsteil (Ortsbeirat mit ganzer Tagesordnung, von den Stadtgremien nur Punkte mit Ortsbezug), für die Stadtgremien (`stadt`) und für alle (`alle`). Links im Fenster „Termine“; der Kalender reicht ein Jahr zurück.
- **Aktuell im Startfenster** (übernommen aus dem Ratsatlas, Stand 05.12.2026): „Los geht's“ beginnt mit „Aktuell in Witzenhausen“, den drei nächsten Sitzungen und den drei Vorgängen, die zuletzt zum ersten Mal auf einer Einladung standen (Tag der Veröffentlichung der Einladung); auf dem Telefon eingeklappt. Darunter je ein Knopf zu den Unterseiten `naechste-sitzungen/` (8 Wochen, je Woche eine Karte) und `neu-auf-der-tagesordnung/` (30 Tage, je Tag eine Karte, Link auf die Seite je Vorgang), beide in der Sitemap (`pipeline/aktuellseiten.py`). „Neu“ heißt zum ersten Mal auf einer Tagesordnung, nicht „neu eingereicht“: Die Stadt veröffentlicht keine Vorlagen. Eine Frist für Anträge nennt die Seite nicht, solange die Geschäftsordnung der Stadtverordnetenversammlung nicht als belegte Quelle vorliegt.
- **Seiten je Ortsteil und je Gremium** (Layout der Themenseiten aus dem Ratsatlas, Stand 05.12.2026): Vorgänge als kompakte Zeilen nach Monat (Kopf mit Datum, Gremium, Nummer und Stand, darunter der Titel mit Link auf die Seite je Vorgang, dann „Karte“, „Einladung“ und „Mehr“ mit Beratungsfolge und Ortsbezug). Stand als Chip: „Ergebnis bekanntgemacht“ (grün, nur mit bekanntgemachter Satzung, Haushalt oder Plan), „angekündigt“ (gelb), sonst „beraten, Ergebnis nicht veröffentlicht“ (grau); „entschieden“ steht nirgends, weil die Stadt keine Beschlüsse veröffentlicht. Navigation „Auf dieser Seite“ mit Filter (`site/seitennav.js`, nur mit Skript; ß wie ss, Umlaute wie ihr Grundbuchstabe), ab 1260 px als Leiste links, darunter oben als wischbare Leiste; die Seiten der Gremien gliedern die Sitzungen der letzten zwölf Monate nach Monat und filtern die Tagesordnungspunkte.
- **Themenseiten** (`pipeline/themen.py`, Regeln in `config/stadt.json` → `themen`; vorbereitet 05.12.2026, alle fünf Themen freigeschaltet 06.12.2026 nach Prüfung einer Stichprobe von 132 Vorgängen von Hand): fünf Themen (Bauen, Verkehr und Umwelt; Soziales, Familie, Jugend und Sport; Stadtentwicklung, Tourismus und Kultur; Haushalt und Finanzen; Feuerwehr und Sicherheit) mit je zwei bis fünf Strängen. Zuordnung nur über das beratende Gremium und Wörter im Titel (die Einladungen nennen kein Amt), je Strang mit Grund; „Weitere Vorgänge“ eines Ausschusses nur, wenn kein Merkmal eines anderen Themas zutrifft; Ausschlüsse (`ohne`) am Thema oder an einer Regel, etwa über- und außerplanmäßige Ausgaben nur unter Haushalt und Finanzen; Vorgänge seit Juli 2024, Trenner zur Wahlperiode ab April 2026. Kopf über die volle Breite der Inhaltskarte in der Farbe des Themas, mit Icon und Kennzahlen; Icons auch je Strang und in der Navigation (`pipeline/symbole.py`, als eingebettetes SVG-Sprite), Übersicht `thema/` als Kacheln. Je Seite nächste Sitzungen (bei Sitzungen anderer Gremien nur die Punkte zum Thema), Beratungen je Monat, laufende Beteiligung, Kalender `thema/<key>/termine.ics`. Wege dorthin (06.12.2026): Menüpunkt „Themen“ der Karte mit einer Karte je Thema (Farbe, Icon, Zahl der Vorgänge), „Themen“ in der Fußzeile, und auf jeder Ortsteil- und Gremienseite unter der Einleitung die Themen mit der Zahl ihrer Vorgänge dort (Ortsbezug bzw. beraten im Gremium). Seiten, Übersicht `thema/`, Menüpunkt und Links entstehen erst, wenn das Thema in `themen.freigegeben` steht, nach Prüfung einer Stichprobe von Hand: `python tools/themen_pruefbogen.py ZIEL.xlsx` (die Datei gehört nicht ins Repository).
- **Teilen** (06.12.2026; `site/teilen-knopf.js`, eingesetzt von `pipeline/site.py` → `teilen_einsetzen`): auf allen öffentlichen Textseiten ein Knopf „Teilen“ neben „Zur Karte“ (Aufklappfeld) und die Zeile „Diese Seite teilen“ am Ende des Inhalts; auf der Karte das Menü „Teilen“ mit der aktuellen Ansicht (Adresse mit Gebiet, Zeitraum, Ebenen und gewähltem Vorgang) und dem Material unter `teilen/`. „Per E-Mail senden“ öffnet das eigene Mailprogramm (mailto mit Titel und Adresse) und funktioniert auch ohne Skript; „Link kopieren“ und „Weitere Apps …“ (Teilen-Menü des Geräts, wo vorhanden) erscheinen nur mit Skript. Geteilt wird die kanonische Adresse auf der eigenen Domain, auf Karte und Wohnen die Ansicht im Moment des Klicks. Kein fremder Dienst, kein Zähler. Nicht im internen Bereich, auf der Erfassung und der Fehlerseite.
- **Quellwache** (`pipeline/quellwache.py`): erkennt Sitzungen, die in späteren Tagesordnungen („Genehmigung der Niederschrift … vom …“) oder als Beschlussdatum einer Satzung erwähnt werden, deren Einladung aber fehlt, und warnt, wenn lange keine neue Einladung kommt oder die Liste der Stadt nicht abrufbar ist. Neue Funde öffnen im Workflow ein Issue (`tools/quellwache_issue.py`); bekannte Lücken stehen in `config/quellwache_bekannt.tsv` und auf der Seite unter „Quellen, Lizenzen und Datenstand“.
- **SessionNet** wird nicht automatisiert abgerufen, nur verlinkt.
- **Ortsbezüge** sind abgeleitet. Jeder trägt Stufe (A Gremium, B Regel), Methode, Konfidenz und Fundstelle. Stufe C (Sprachmodell, `pipeline/sprachmodell.py`) ist vorbereitet, aber nicht im Ablauf.
- **Kartenhintergrund:** basemap.de (BKG, CC BY 4.0).
- **Lizenzen:** siehe [`data/LICENSE-DATA.md`](data/LICENSE-DATA.md), Recherche in [`docs/Datenquellen_Geodaten_Witzenhausen.md`](docs/Datenquellen_Geodaten_Witzenhausen.md).

## Grenzen der Daten

- **Zeitraum:** Einladungen sind ab Juli 2024 veröffentlicht; ältere Sitzungen fehlen.
- **Ergebnisse:** Beschlüsse, Niederschriften und Vorlagentexte stehen nicht in den Bekanntmachungen. Die Prozesslinie zeigt je Station „Ergebnis nicht veröffentlicht“. Nur bei Satzungen, Haushalt und Plänen belegt die Bekanntmachung des Rechtsakts den Beschluss; Anträge, Anfragen und Berichte bleiben ohne Ergebnis.
- **Nichtöffentliche Sitzungen** erscheinen ohne Tagesordnung.
- **Namen in Titeln:** Personennamen werden durch „[Name entfernt]“ ersetzt: nach Anrede oder Funktion („Frau …“, „Stadtverordnete …“), in Klammern und nach „mit“ oder „durch“ ohne Anrede („Gespräch mit Vorname Name“, „Vortrag durch Dr. Vorname Name“); typische Endungen von Hauptwörtern („durch Wassereintritt Feuerwehrhaus“) schließen einen Treffer aus. Wörter, mit denen dort ein Ort beginnt („Schloss“, „Bad“), stehen unter `namensfilter.kein_name` in `config/stadt.json`. Jede Ersetzung steht ohne den Namen im Audit `namensfilter.tsv`; ein Muster erkennt nicht jeden Namen.
- **Ortsbezirke:** Die Flächen sind aus den 17 Gemarkungen abgeleitet (HVBG, dl-de/zero-2.0, `data/geo/dl-de-zero/ortsbezirke.geojson`). § 6 der Hauptsatzung (2014, selbst eingesehen) bestimmt für jeden der 16 Ortsbezirke „das Gebiet der ehemaligen Gemeinde“; die Kernstadt ist kein Ortsbezirk. Bischhausen gehört zur Kernstadt (Gemarkung Witzenhausen, 1928 eingemeindet), Hübenthal zu Berlepsch-Ellerode (Gemarkung Berlepsch-Ellerode); Beleg: Historisches Ortslexikon Hessen (LAGIS). Dass die Gemarkungsgrenzen überall den Grenzen der ehemaligen Gemeinden entsprechen, ist eine Annahme; die Seite kennzeichnet sie als solche.
- **Stufe B:** Straßennamen, die in mehreren Ortsteilen vorkommen, werden nur über das beratende Gremium, einen genannten Ortsteil, eine Gemarkung oder eine weitere eindeutige Straße im Titel eingegrenzt; sonst bleiben sie ohne Ort und stehen im Audit `verortung_stufe_b.tsv` als „mehrdeutig“. Für einzelne Namen legt `verortung.vorrang` in `config/stadt.json` einen Ortsteil fest, wenn nichts eingrenzt. Hausnummern werden nicht ausgewertet.
- **Ortsprüfung:** `python tools/ortspruefung.py erstellen ZIEL.xlsx` gibt unklare und mehrdeutige Ortsbezüge als Excel-Tabelle für Ortskundige aus; `einlesen DATEI.xlsx` übernimmt die ausgefüllte Tabelle nach einer Prüfung (keine Namen, keine Hausnummern) in `config/verortung_geprueft.tsv`. Der Seitenbau wendet sie an: bestätigte Orte erhalten die Konfidenz „hoch“, korrigierte die Methode „geprüft“. `lage ZIEL.xlsx --ortsteil Kernstadt` gibt geprüfte Orte ohne Straße als Nachtrag aus, mit Auswahlliste der amtlichen Straßennamen; mit Straße erscheinen sie als Punkt. Die Excel-Datei selbst gehört nicht ins Repository.
- **Verortung:** Stufe A ordnet den Ortsbezug des Gremiums zu, nicht zwingend den des Gegenstands. Plan-Abgleiche, deren Änderung noch nicht im Datensatz der Stadt steht, zeigen auf den Ursprungsplan und sind als „mittel“ gekennzeichnet.
- **Bauleitplanung (Bebauungspläne, Flächennutzungsplan):**
  - Die Umringe der Stadt stehen unter der Nutzungsbedingung „Die Nutzung ohne vertragliche Vereinbarung mit der Stadt Witzenhausen ist nur für nicht kommerzielle Zwecke erlaubt.“ Eine gesonderte Freigabe gibt es nicht.
  - Der Stadtmonitor nutzt sie deshalb nur im Build. Die Rohgeometrien liegen in `data/geo/restricted/`; der Ordner ist von der Versionierung ausgeschlossen.
  - Ausgeliefert werden sie nur als Kartenebene mit dem Hinweis „Geltungsbereiche Bauleitplanung: Magistrat der Stadt Witzenhausen – Nutzung nur für nicht kommerzielle Zwecke“; die Datei der Ebene trägt denselben Hinweis. Es gibt keinen Download in der Oberfläche und keine Flächen im Datenpaket.
  - Punkte im Geltungsbereich, Plantitel und Überschneidungen von Planflächen mit Umweltebenen nutzt nur die Seite. Im Repository und im Datenpaket bleibt nur die Zuordnung Vorgang → Plannummer (`audit/verortung_bauleitplanung.tsv`, ohne Plantitel).
- **Umweltebenen (Hochwasser, Wasserschutz, Schutzgebiete):**
  - Zuschaltbare Kartenebenen aus den INSPIRE-Diensten des Landes (HLNUG, CC BY 4.0; HMLU, frei nutzbar ohne Weiterveräußerung), zugeschnitten auf das Stadtgebiet. Sie sind nicht rechtsverbindlich.
  - Eine „räumliche Überschneidung“ wird nur für Flurstückspunkte und Geltungsbereiche von Plänen (mindestens 1 % der Fläche) angegeben, nicht für Straßen oder Ortsteile. Sie sagt nichts über den Inhalt eines Vorgangs aus (`audit/ueberschneidung_umwelt.tsv`).
  - Der Naturpark umfasst das ganze Stadtgebiet und wird daher nicht als Überschneidung ausgewiesen.
- **Wohnen und Boden:**
  - Es gibt keinen Mietspiegel für Witzenhausen, also keine ortsübliche Vergleichsmiete. Angebotsmieten erscheinen nur als Kreiswert des BBSR aus der Datentabelle des Deutschlandatlas (Datenbasis Inserate, IDN ImmoDaten), getrennt von der Bestandsmiete; eigene Abrufe aus Immobilienportalen gibt es nicht. Die drei Begriffe stehen getrennt im Glossar und nie in einer Zahl.
  - Mietwerte stammen nur aus dem Zensus 2022 (Bestandsmiete, Stichtag 15.05.2022).
  - Bodenrichtwerte stehen immer mit ihrem Stichtag. Zonen und Spannen beruhen auf dem Stichtag 01.01.2024 (Datendienst); für den Verlauf kommen die Spannen zum 01.01.2022 hinzu (`bodenrichtwerte_2022.geojson`). Zonengrenzen können sich zwischen Stichtagen ändern, verglichen werden nur Spannen je Gemarkung. Den Stichtag 01.01.2026 gibt es nur als Kartendienst der HVBG; er erscheint als eigene Bildebene ohne Spannen und wird nicht mit 2024 vermischt.
  - Werte je Ortsbezirk aus Gitterzellen sind Näherungen. Die Zellen werden über ihren Mittelpunkt einer Gemarkung zugeordnet; geheim gehaltene Zellen zählen nicht als null; unter 5 Zellen mit Wert wird nichts ausgewiesen. Die Leerstandsquote steht nur für die Gemeinde.
  - Rechtlicher Kontext (Mietenstufe, Mieterschutzverordnung, KdU) ist datierter Text mit Quelle, kein Datensatz. KdU-Beträge werden nicht genannt, weil kein aktueller Stand belegt ist.
- **Wahlen und Gremien:**
  - Nur amtliche Ergebnisse: 2026 aus den Bekanntmachungen Nr. 043 und 044/2026; 2016 und 2021 aus der Ergebnispräsentation der Gemeindewahlleitung (Stufe „Schnellmeldung“; 2016 mit 31 Sitzen, seit 2020 37); Bundestags- und Europawahlen aus der Wahlbezirksstatistik der Bundeswahlleiterin.
  - Keine Personennamen. Die Sitzverteilung folgt dem Wahlergebnis; Fraktionswechsel und Koalitionen sind nicht abgebildet.
- **Beteiligung der Öffentlichkeit:** Stufen und Fristen der Bauleitplanung stammen aus den amtlichen Bekanntmachungen (ab 2024 als PDF, ab 10/2025 als eigener Inhaltstyp). Verknüpft wird über Plannummer, Änderung und Gemarkung; Ansprechpersonen und E-Mail-Adressen werden nicht übernommen.
- **Gebäude und Eigentum:** Gezeigt werden nur die Gebäudefunktion „öffentliche Zwecke“ (ALKIS, Nutzung statt Eigentum) und die Unternehmen des Beteiligungsberichts. Kommunale Liegenschaften sind nicht online veröffentlicht; Privateigentum wird nicht dargestellt.
- **Weitere Kartenebenen:** Windvorranggebiete (Regionalplan Nordhessen) und Kulturdenkmäler (DenkXweb, nicht flächendeckend erfasst) nur als Kartenebene; Bodendenkmäler nicht.
- **Gebäude 2D/3D** (`wohnen.html`, Seite „Wohnen und Eigentum“): alle 21 924 Gebäude der Stadt als Grundriss aus ALKIS vereinfacht, mit gemessener Höhe aus den 3D-Gebäudemodellen LoD2 und den Bauwerken der HVBG, ohne Dachformen und Geländehöhe. Schlüssel ist die ALKIS-OID; LoD2 trägt dieselbe Kennung ohne den Zusatz „BL“. Ohne passendes Modell gilt eine Standardhöhe von 4 m, schraffiert als „Höhe geschätzt“; die Zuordnung steht im Audit `lod2_alkis_zuordnung.tsv`. Ausgeliefert als Vektorkacheln in einer Datei (`gebaeude.pmtiles`), die der Browser über HTTP-Range-Abfragen lädt. `3d.html` leitet dorthin weiter.
- **Zuzug und Wegzug:**
  - Amtliche Zahlen des Hessischen Statistischen Landesamts: je Gemeinde nur Zu- und Fortzüge über die Gemeindegrenze (2015–2024); Herkunft und Ziel nur für den Werra-Meißner-Kreis insgesamt und nur über die Kreisgrenze (2024).
  - Zahlen je Ortsteil und Ströme zwischen einzelnen Gemeinden sind nicht veröffentlicht und werden nicht geschätzt. Umzüge innerhalb der Stadt fehlen.
  - Witzenhausen ist Hochschulstandort; Zu- und Fortzüge von Studierenden erhöhen beide Ströme. Raten je 1 000 Einwohner beziehen sich auf den Mittelwert aus Jahresanfang und -ende; bis 2023 Bevölkerung auf Basis Zensus 2011, ab 2024 Zensus 2022.
- **Strukturdaten** (Datenvertrag „Strukturdaten v1“, gemeinsam mit den Ratsatlas-Instanzen; `data/strukturdaten/`, `pipeline/strukturdaten.py`):
  - Zensus 2022, aus dem 100-m-Gitter auf die Ortsbezirke übertragen (Zellmittelpunkt, Zuordnung in `zuordnung.tsv`): Einwohner, Altersgruppen, Durchschnittsalter, Wohnungen. Alle Werte tragen „abgeleitet“; Anteile nur ab 50 im Nenner und bei höchstens 10 % Abweichung der Teilgruppen (Geheimhaltung durch die Cell-Key-Methode), sonst „nicht ausgewiesen“. Stichtag 15.05.2022, keine Zeitreihe.
  - Vergleich mit Kommunen desselben Demografietyps aus dem Wegweiser Kommune (CC0), zwölf Kennzahlen mit Verlauf; Sozial- und Arbeitsmarktdaten nur für die ganze Stadt.
  - Fenster „Strukturdaten“, Kartenebene der Ortsbezirke (fünf Quantile oder feste Grenzen, Tabelle) und Hinweis im Vorgang; Gleichzeitigkeit am selben Ort begründet keinen Zusammenhang. Berichte und Quellenprüfung in `docs/strukturdaten/`.
- **Einreicher:** Antrag oder Anfrage einer Fraktion wird aus dem TOP-Titel erkannt und als Angabe und Filter gezeigt, ohne Zählung je Fraktion. Eine fehlende Nennung im Titel sagt nichts über die Aktivität einer Fraktion.
- **Quellen:**
  - Das Quellenregister mit Prüfstatus steht in [`data/quellen_register.tsv`](data/quellen_register.tsv), lesbar in [`DATA_SOURCES.md`](DATA_SOURCES.md), erzeugt mit `python tools/datenquellen.py`.
  - Die Namensnennungen auf der Seite kommen aus [`data/attribution.tsv`](data/attribution.tsv), nur für die tatsächlich genutzten Quellen.

## Wohnen und Eigentum: Zweck, Methode, Datenschutz, Grenzen

**Zweck.** Für die Stadt gibt es keinen Mietspiegel. Die Seite `wohnen.html` schafft eine Vergleichsgrundlage für tatsächlich gezahlte Mieten. Dafür braucht es Mietangaben von Mietenden und das Wissen, wer welche Gebäude vermietet: So lassen sich Mietende über das Gebäude ansprechen und Mieten je Vermieter vergleichen.

**Methode.**
- Öffentliche Grundlage (Pipeline): alle Gebäude aus ALKIS mit Höhe aus LoD2 (2D und 3D), Zensus 2022 (Gemeinde; Ortsbezirke als Näherung aus dem Gitter), Bodenrichtwerte 2022 und 2024, rechtlicher Rahmen als datierte Textbausteine.
- Zwei getrennte Erfassungen in `erfassen.html` (nicht öffentlich verlinkt, Zugang über Einladungscode): Eigentum und Vermietung durch das Team; Mietangaben freiwillig mit Einwilligung. Getrennt wegen unterschiedlicher Betroffener und Rechtsgrundlagen.
- Prüfung lokal bei der Prüfgruppe (`tools/pruefen.py`): entschlüsseln, gegen die Schemata prüfen, Dubletten, Vermieter-Schlüssel (`V-017` statt Namen; juristische Personen `JP:<Name>`), Freigabe durch die Prüfgruppe (Anzahl: `freigaben_noetig`). Im Browser: interner Bereich `/intern/` mit Prüfseite (Arbeitsdatei mit Passwort) und Seite für Einladungskarten (QR-Code). Veröffentlichung (`tools/veroeffentlichen.py`) nur zusammengefasst nach `docs/uebergabe-v0.4.2/veroeffentlichungsregeln.tsv`.

**Datenschutz.**
- Kein Server, keine Datenbank. Jeder Eintrag wird im Gerät mit dem öffentlichen Schlüssel der Prüfgruppe versiegelt (libsodium sealed box); kein automatischer Upload, nur verschlüsselte Exportdateien.
- Namen von Privatpersonen nur verschlüsselt, nie veröffentlicht; jede Entschlüsselung protokolliert.
- Keine Rohdaten in ein Git-Repository: `.gitignore`, Pre-Commit-Hook und CI-Prüfung (`tools/sperre.py`) lehnen Exportdateien und Felder einzelner Erfassungen ab. Hook einrichten: `git config core.hooksPath .githooks`.
- Verantwortliche Stelle (benannt am 26.10.2026) und Kontakt stehen in `config/stadt.json`; Datenschutzseite, Impressum, Aushang und App übernehmen sie. Namen von Privatpersonen bleiben per Konfiguration aus (`privat_namen_aktiv`); ein Einschalten verlangt eine neue Prüfung der DSFA. Mietangaben (`mietangaben_aktiv`) sind seit 26.10.2026 freigegeben (Entscheidung der Projektleitung, abweichend von der Übergabe v0.4.2); gespeichert wird in der App erst, wenn öffentlicher Schlüssel (Issue 29) und verantwortliche Stelle (Issue 28) eingetragen sind, weil Einwilligung und Information der Eigentümer:innen die Stelle nennen müssen. Stelle und Kontakt (eine Funktionsadresse) stehen an einer Stelle, `wohnen_eigentum.erfassung.datenschutz` in `config/stadt.json`; Datenschutzseite und App übernehmen sie.
- Inbetriebnahme: Ablaufkarten je Rolle in [`docs/inbetriebnahme/`](docs/inbetriebnahme/); vorher `python tools/generalprobe.py` (ganze Kette mit Wegwerf-Schlüssel, nichts landet im Repository).
- Einrichtung lokal mit `tools/einrichten.py` (Schlüssel durch die Prüfgruppe, Einladungscodes durch die Ausgabestelle); die Seite trägt nur öffentlichen Schlüssel und Code-Hashes. Probemodus „Ohne Code ausprobieren“: Formulare wie echt, nichts wird gespeichert.

**Grenzen.**
- Kein Mietspiegel: Die Angaben ersetzen keine ortsübliche Vergleichsmiete nach § 558 BGB.
- Mietangaben sind freiwillig und nicht repräsentativ.
- Zensus-Werte haben den Stichtag 15.05.2022.
- Die Eigentumskarte ist unvollständig: Sie zeigt nur, was belegt erfasst und geprüft wurde; der Erfassungsstand steht je Ortsbezirk dabei.

Unterlagen zum Datenschutz (Interessenabwägung und DSFA-Vorprüfung, Datenschutz-Folgenabschätzung (bestätigt am 26.10.2026), Verarbeitungsverzeichnis, Löschverfahren, Information für Vermieter:innen, Prüfgruppe und Schlüsselverfahren, Einladungscodes; keine Rechtsberatung): [`docs/datenschutz/`](docs/datenschutz/).

Prüfschritte auf Geräten (Android, iOS, Screenreader): [`docs/pruefung-wohnen.md`](docs/pruefung-wohnen.md).

## Aktualisierung

Der Workflow `.github/workflows/pages.yml` läuft täglich um 04:17 und 15:17 UTC (GitHub startet geplante Läufe oft mit Verzögerung) und bei jedem Push. Er führt `python -m pipeline all` aus (Schritte: `python -m pipeline` ohne Angabe):

1. Abruf und Ableitung je Quelle: Einladungen, Bauleitplanung, Gemarkungen, Lagebezeichnungen, Gebäude und Gesellschaften, Umwelt, Wohnen, Wahlen, Beteiligung, Wanderung, 3D-Gebäude. Scheitert ein Abruf oder liefert er einen Fehlerbericht, bleibt der letzte Stand;
2. Aufbau der Vorgänge;
3. Prüfung (Rückführbarkeit, Datenschutz, Lizenzgrenzen);
4. Datenpaket;
5. Seite.

Nur vom Hauptzweig veröffentlicht er die Seite: mit den Secrets `PLESK_*` per SFTP auf https://stadtmonitor-witzenhausen.de/ (GitHub Pages zeigt dann nur eine Weiterleitung; `docs/betrieb/plesk.md`), sonst auf GitHub Pages. Auf anderen Zweigen ist der Lauf eine Probe. Die Rohdaten liegen nur im Zwischenspeicher des Workflows. Voraussetzung: In den Repository-Einstellungen unter „Pages“ ist als Quelle „GitHub Actions“ gewählt.

Pull Requests und den Hauptzweig prüft `.github/workflows/tests.yml` mit Python-Tests, Kontrastprüfung und Browser-Tests mit axe-core.

## Aufbau

```
config/stadt.json   Alle stadtspezifischen Werte (Name, Gremien, Ortsbezirke, Karte, Farben, Texte)
site/               Seite (Leaflet, Zeitleiste, Liste, Prozesslinie; Tour in tour.js; Wohnen und Eigentum mit MapLibre GL und PMTiles), ohne Build-Schritt
pipeline/           Python-Pipeline, je Quelle Abruf und Ableitung, dann build, check, package, site (python -m pipeline all)
tools/kontrast.py   WCAG-Kontrastprüfung der Farb-Tokens aus config/stadt.json
tools/einrichten.py, generalprobe.py, einladung.py, pruefen.py, veroeffentlichen.py   Erfassung Wohnen und Eigentum: Einrichtung, Generalprobe, Einladungscodes, Prüfung, Veröffentlichung (nur lokal)
tools/sperre.py     Sperre gegen personenbezogene Rohdaten (Pre-Commit-Hook .githooks/pre-commit, CI)
tests/              Python-Tests, Browser-Tests (Playwright, axe-core), Testdaten
phase0/             Bestandsaufnahme: Bericht, Stichprobe (TSV), Explorationsskripte
docs/               Projektprompts (v0.1, Übergabe v0.2 mit Material), Recherche zu Datenquellen
data/quellen_register.tsv   Quellenregister mit Prüfstatus
mietmonitor/        Früherer Inhalt des Repositorys (Mietdaten-Erfassung), unverändert lauffähig
```

## Prüfen

```
python3 -m unittest discover -s tests -t .     # Konfiguration, Kontrast, Zusammenstellen
python3 tools/kontrast.py                       # Kontraste der Farbwerte (nur heller Modus)
python3 tools/kontrast_karte.py                 # Nicht-Text-Kontrast der Kartengrafik (Pillow nötig)
npm install --prefix tests/browser && (cd tests/browser && npx playwright install chromium)
bash tests/browser/run.sh                       # Browser und Barrierefreiheit (oder CHROMIUM=<Pfad> für ein vorhandenes Chromium)
```

## Gestaltung

Die Grundfarbe ist `#f4726b`. Auf ihr steht nur dunkler Text (6,2:1). Für Text und Links dient die Ableitung `#b8352e` (5,9:1 auf Weiß), im Dunkelmodus `#f8a29d`.

Schriften: Lilita One für Überschriften (ohne künstliches Fetten), Space Mono für den Text, beide selbst gehostet mit OFL-Lizenz (`site/fonts/`).

## Herkunft und Lizenz

Code unter MIT ([`LICENSE`](LICENSE)). Seite, Zeitleiste und Pipeline-Grundmodule stammen aus der [RIS-Karte Bonn](https://github.com/daimpad/allris-test) von [Damian Paderta](https://paderta.com/) (MIT); Umsetzung: [nozilla – bits and bytes with heart](https://nozilla.de/). Es handelt sich um eine unabhängige Kopie ohne gemeinsame Codebasis.

Weitere Lizenzen:

- Leaflet: BSD-2
- Leaflet.markercluster: MIT
- MapLibre GL JS 4.7.1 (CSP-Fassung, `site/vendor/maplibre/`): BSD-3
- PMTiles 4.4.1 (`site/vendor/pmtiles/`): BSD-3
- libsodium.js 0.8.4 (`site/vendor/libsodium/`, Verschlüsselung in der Erfassung): ISC
- libsodium.js 0.8.4, Fassung „sumo“ mit Argon2id (`site/vendor/libsodium-sumo/`, nur Einrichtungsseite): ISC
- qrcode-generator 1.4.4 von Kazuhiko Arase (`site/vendor/qrcode/`, QR-Codes der Einladungskarten): MIT
- Schriften: SIL OFL 1.1
