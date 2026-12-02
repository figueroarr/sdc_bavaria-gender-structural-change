# Datenprojekt: Strukturwandelregionen und Geschlechterverhältnisse

Dieses Projekt untersucht Geschlechterverhältnisse in **96 bayerischen Kreisen** (25 kreisfreie Städte, 71 Landkreise) aus einer datenfeministischen Perspektive — im Querschnitt (**2023**) sowie im **Zehnjahresvergleich (2013–2023)**. Im Mittelpunkt steht die Frage, wie sich geschlechtsspezifische Wanderungs-, Arbeitsmarkt- und Care-Muster in bayerischen Strukturwandelregionen entwickeln und welche Gleichstellungsdimensionen in amtlichen Regionaldaten systematisch fehlen.

---

## Zentrale Ergebnisse im Überblick

- **Wanderung (2013–2023):** Männer weisen in allen 96 bayerischen Kreisen höhere Fortzugsraten auf als Frauen (Median 2023: −9,95 je 1.000 Einwohner:innen). Im unkontrollierten Gesamtvergleich unterscheidet sich die Veränderung zwischen 2013 und 2023 nicht signifikant zwischen Strukturwandel- und Vergleichskreisen ($p = 0{,}175$). Im **1:1-Matching strukturell ähnlicher Landkreise** ($n = 12$ Paare) sinkt der Fortzugsrate-Gap in Strukturwandel-Landkreisen hingegen deutlich (Median −4,09 vs. +0,05; $p = 0{,}019$).
- **Einkommen & Care als flächendeckendes Muster:** Die Lohnlücke (Frauen verdienen im Median rund 85 % der Männerlöhne bzw. ca. −571 €) sowie hohe weibliche Teilzeitquoten betreffen ganz Bayern gleichermaßen und sind kein isoliertes Phänomen einzelner Industrieregionen.
- **Amtliche Datenlücken:** Unbezahlte Care-Arbeit und Mental Load sind auf Kreisebene nicht messbar; bestehende Infrastrukturquoten erfassen lediglich das Angebot, nicht die tatsächliche Belastungsverteilung.

---

## Projektordner

- `RawData/` — unveränderte Ausgangsdaten und zugehörige Dokumentation
- `DatenProjekt_Report/scripts/` — Skripte (`00` bis `20`) zur Bereinigung, Analyse und Visualisierung
- `DatenProjekt_Report/data/processed/` — verarbeitete Datensätze, GeoJSON und Ergebnistabellen
- `DatenProjekt_Report/data/metadata/` — Metadaten, Indikatoren-, Kreis- und Branchentabellen
- `DatenProjekt_Report/figures/` — generierte Abbildungen (`abb1` bis `abb9`, 300 dpi)
- `DatenProjekt_Report/Report.qmd` — Quarto-Bericht (HTML)
- `DatenProjekt_Report/midterm.qmd` — Quarto-Midterm-Präsentation (Reveal.js)
- `Dokumentation/`, `Studien/` — Projektunterlagen, Fachliteratur, Quellen

---

## Verwendete Ausgangsdaten

Alle Rohdaten liegen in `RawData/` bzw. den zugehörigen Metadaten-Unterordnern und bleiben dort unverändert. Verarbeitete und abgeleitete Dateien werden in `DatenProjekt_Report/data/` abgelegt.

### INKAR — Indikatoren und Karten zur Raum- und Stadtentwicklung

- Quelle: Bundesinstitut für Bau-, Stadt- und Raumforschung (BBSR), Ausgabe 07/2025
- Dateien: `Tabelle 20261007.csv`, `inkar-2.xls` (Querschnitt 2023) sowie INKAR-Zeitreihen-Exporte (2013 und 2023)
- Liefert: **43 Querschnitts-Indikatoren** (Bevölkerung, Wanderung, Bildung, Ausbildung, Raumstruktur) sowie **Zeitreihen-Indikatoren** (Wanderung, Erwerbsbeteiligung, Teilzeit/Minijobs, Einkommen, Care-Infrastruktur, Prekarität, politische Repräsentation, Sekundärer Sektor)[cite: 2].

### Bundesagentur für Arbeit & Statistik Bayern (Genesis-Online) — Branchenbeschäftigung

- Quellen: Statistik Bayern, Genesis-Online Tabelle `13111-006z` (Stichtag 30.06.2013) und Bundesagentur für Arbeit (Stichtag Juni 2023)
- Liefert: Sozialversicherungspflichtig Beschäftigte nach Wirtschaftszweigen (WZ08 B–F: Produzierendes Gewerbe inkl. Bau) zur Abgrenzung der **16 bayerischen Strukturwandelregionen**.

### VG250 — Verwaltungsgebiete 1:250 000

- Quelle: Bundesamt für Kartographie und Geodäsie (BKG)[cite: 2]
- Datei: `vg250_01-01.utm32s.gpkg.ebenen/vg250_ebenen_0101/DE_VG250.gpkg`[cite: 2]
- Liefert: **Kreisgrenzen** als Geometrien, bundesweit 430 Kreise, davon 96 in Bayern[cite: 2].

### StMWi — Raumstruktur nach LEP-Gebietskategorien

- Quelle: Bayerisches Staatsministerium für Wirtschaft, Landesentwicklung und Energie, Stand 1. Juni 2023[cite: 2]
- Liefert pro Kreis: **Regierungsbezirk**, **LEP-Gebietskategorie** (LR = Ländlicher Raum, VR = Verdichtungsraum) und **RmbH-Status** (Raum mit besonderem Handlungsbedarf)[cite: 2].

Die Quellen werden über die **AGS** (Amtliche Gemeindekennziffer, 5-stellig) zusammengeführt[cite: 2].

---

## Verarbeitungskette

Die nummerierten Skripte in `DatenProjekt_Report/scripts/` bauen aufeinander auf und lassen sich gesammelt über `00_run_all.py` ausführen[cite: 2]. Pfade, Schwellenwerte und Parameter sind zentral in `config.py`, gemeinsame Statistikfunktionen (Mann-Whitney-U, Cliff's Delta, Bootstrap, HC3, Benjamini-Hochberg) in `stats_utils.py` gebündelt[cite: 2].

### Teil A: INKAR-Querschnitt 2023 & Datenlücken

| Skript | Aufgabe | Ausgabe |
|---|---|---|
| `01_bereinige_inkar.py` | Liest die INKAR-CSV, vereinheitlicht AGS, wandelt deutsche Zahlenformate, prüft auf doppelte AGS und fehlende Werte[cite: 2] | `processed/inkar_bayern_2023_bereinigt.csv`[cite: 2] |
| `02_erstelle_metadaten.py` | Erstellt Indikatoren- und Kreisliste aus den bereinigten Daten[cite: 2] | `metadata/indikatorenliste.csv`, `metadata/kreisliste.csv`[cite: 2] |
| `02b_ergaenze_indikatorenliste.py` | Gleicht CSV und INKAR-Metadaten ab, ergänzt Einheit, Geschlechtsbezug, Berechnung, Datenhinweise[cite: 2] | `metadata/indikatorenliste_final.csv`[cite: 2] |
| `03_erstelle_stmwi_raumstruktur.py` | Ordnet jedem Kreis Regierungsbezirk, LEP-Kategorie (LR/VR) und RmbH-Status zu[cite: 2] | `metadata/stmwi_raumstruktur_2023.csv`[cite: 2] |
| `04_erstelle_master.py` | Führt INKAR, Kreisliste und Raumstruktur über den AGS zusammen[cite: 2] | `processed/inkar_bayern_2023_master.csv`[cite: 2] |
| `05_validieren_master.py` | Prüft 96 Kreise, AGS-Eindeutigkeit, Kreistyp, Metadaten-Vollständigkeit (`VALIDIERUNG BESTANDEN`)[cite: 2] | `processed/inkar_bayern_2023_master_validiert.csv`[cite: 2] |
| `06_erstelle_geojson.py` | Verbindet Master mit VG250-Geometrien, vereinfacht Grenzen, exportiert nach WGS84[cite: 2] | `processed/bayern_kreise_2023.geojson`[cite: 2] |
| `07_analysiere_gender_gaps.py` | Berechnet Gender-Gaps (Frauen − Männer) pro Kreis und Regionstyp (2023)[cite: 2] | `processed/analyse_gaps_kreise.csv`, `analyse_gaps_regionen.csv`, `analyse_rankings.csv`[cite: 2] |
| `08_analysiere_datenluecken.py` | Quantifiziert, welche Gleichstellungsdimensionen in den Daten vorliegen und welche fehlen[cite: 2] | `processed/analyse_datenluecken.csv`[cite: 2] |

### Teil B: Branchenstruktur & Strukturwandel-Definition (2013–2023)

| Skript | Aufgabe | Ausgabe |
|---|---|---|
| `09_extrahiere_ba_2013.py` | Lädt und bereinigt Genesis-Branchendaten (30.06.2013, Tab. `13111-006z`) inkl. lokalem Cache | `metadata/Branchenstruktur_2013/branchen_2013_bereinigt.csv` |
| `10_extrahiere_ba_2023.py` | Harmonisiert grobe und detaillierte BA-Branchenstrukturen (Juni 2023) auf WZ08-Gruppen | `metadata/Branchenstruktur_BA/branchen_2023_bereinigt.csv` |
| `11_berechne_strukturwandel.py` | Berechnet Anteils- und absolute Beschäftigungsveränderungen in WZ08 B–F (2013–2023) | `processed/strukturwandel_2013_2023.csv` |
| `12_analysiere_strukturwandel.py` | Deskriptive Übersicht des sektoralen Wandels (Anteilsverlust vs. Dienstleistungs-Boom) | Konsolenauswertung |
| `13_integriere_master_strukturwandel.py` | Definiert Strukturwandelregionen (Anteilsrückgang $\le -2\text{ Pp}$ & absoluter Jobverlust) | `processed/inkar_bayern_2023_master_final.csv` |
| `14_vergleiche_gender_gaps.py` | Vergleicht 2023er Wanderungs-Gaps zwischen Strukturwandel- und Vergleichskreisen | `processed/analyse_strukturwandel_vergleich.csv` |

### Teil C: Zeitvergleich (2013–2023), Robustheit, Care & Visualisierungen

| Skript | Aufgabe | Ausgabe |
|---|---|---|
| `15_lese_inkar_zeitreihe.py` | Konvertiert INKAR-Zeitreihen (2013/2023) in eine einheitliche Panel-Tabelle (`<Indikator>__<Jahr>`) | `processed/inkar_bayern_zeitreihe.csv`, `inkar_zeitreihe_indikatoren.csv` |
| `16_gaps_zeitreihe.py` | Berechnet Gap-Veränderungen (2013–2023), Ausreißer-Filter und ANCOVA-Modelle (HC3) | `processed/gaps_zeitreihe_kreise.csv`, `analyse_gaps_zeitreihe.csv`, `analyse_gaps_ancova.csv` |
| `17_strukturwandel_inkar.py` | Unabhängige Robustheitsprüfung über den INKAR-Indikator *Sekundärer Sektor* | `processed/strukturwandel_inkar_kreise.csv`, `analyse_strukturwandel_inkar.csv` |
| `18_care_einkommen_prekaritaet.py` | Untersucht Verdienstabstand (2023), Kita-/Pflege-Ausbau (2013–2023) und Prekaritätsindikatoren | `processed/analyse_care_einkommen_gruppen.csv`, `analyse_care_einkommen_spearman.csv` |
| `19_kontrolle_hochschule_stadtland.py` | Kontrolliert auf Stadt-Land & Hochschulstandorte (OLS/ANCOVA mit HC3 sowie 1:1-Landkreis-Matching) | `processed/analyse_kontrolle_regression.csv`, `analyse_kontrolle_matching.csv` |
| `20_erstelle_visualisierungen.py` | Erzeugt alle 9 Abbildungen (`abb1` bis `abb9`, 300 dpi) für den Bericht | `figures/abb1_*.png` bis `figures/abb9_*.png` |

### Pipeline ausführen

```bash
cd DatenProjekt_Report/scripts
python3 00_run_all.py --skip 09_extrahiere_ba_2013.py,10_extrahiere_ba_2023.py
