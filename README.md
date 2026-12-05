# Data Project: Structural Change Regions and Gender Disparities in Bavaria

This project examines gender disparities across **96 Bavarian districts** (25 independent cities, 71 rural districts) from a data-feminist perspective—both in cross-section (**2023**) and over a **ten-year comparison (2013–2023)**. It investigates how gender-specific migration, labor market, and care patterns evolve in Bavarian regions undergoing industrial structural change, and which dimensions of gender equality remain systematically absent from official regional statistics.

---

## Key Findings at a Glance

- **Migration (2013–2023):** Across all 96 Bavarian districts, men exhibit higher out-migration rates than women (2023 median: −9.95 per 1,000 inhabitants). In the uncontrolled overall comparison, the ten-year shift does not differ significantly between structural-change and comparison districts ($p = 0.175$). However, in **1:1 nearest-neighbor matching of structurally similar rural districts** ($n = 12$ pairs), the out-migration gender gap widens significantly more toward higher male out-migration in structural-change districts (median −4.09 vs. +0.05; $p = 0.019$).
- **Income & Care as Statewide Patterns:** The gender pay gap (women earn a median of ~85% of men's wages, or roughly −€571/month) and high female part-time employment rates occur uniformly across Bavaria rather than being confined to industrial restructuring regions.
- **Official Data Gaps:** Unpaid care work and mental load cannot be measured at the district level; existing institutional indicators (childcare coverage, nursing care capacity) capture service supply rather than the actual distribution of unpaid labor.

---

## Repository Structure

- `RawData/` — Unmodified source datasets and documentation
- `DatenProjekt_Report/scripts/` — Modular Python pipeline (`00` to `20`) for cleaning, statistical analysis, and visualization
- `DatenProjekt_Report/data/processed/` — Cleaned datasets, GeoJSON geometries, and analytical result tables
- `DatenProjekt_Report/data/metadata/` — Metadata catalogs, district classifications, and sector employment tables
- `DatenProjekt_Report/figures/` — Generated publication-ready figures (`abb1` to `abb9`, 300 dpi)
- `DatenProjekt_Report/Report.qmd` — Main Quarto report (HTML)
- `DatenProjekt_Report/midterm.qmd` — Quarto midterm presentation (Reveal.js)
- `Dokumentation/`, `Studien/` — Project documentation, literature, and references

---

## Data Sources

All raw files reside in `RawData/` or the respective metadata subdirectories and remain unmodified. Processed and derived outputs are stored in `DatenProjekt_Report/data/`.

### INKAR — Indicators and Maps on Spatial and Urban Development

- **Source:** Federal Institute for Research on Building, Urban Affairs and Spatial Development (BBSR), Edition 07/2025
- **Files:** `Tabelle 20261007.csv`, `inkar-2.xls` (2023 cross-section) and INKAR time-series exports (2013 and 2023)
- **Provides:** **43 cross-sectional indicators** (demographics, migration, education, vocational training, spatial structure) plus **time-series indicators** (migration, labor force participation, part-time/mini-jobs, median income, childcare & nursing care infrastructure, precariousness, political representation, secondary sector employment).

### Federal Employment Agency (BA) & Bavarian State Office for Statistics (Genesis-Online)

- **Sources:** Genesis-Online Bavaria Table `13111-006z` (as of June 30, 2013) and Federal Employment Agency (as of June 2023)
- **Provides:** Employees subject to social security contributions by economic sector (`WZ08 B–F`: Manufacturing & Construction) to identify the **16 Bavarian structural-change districts**.

### VG250 — Administrative Areas 1:250,000

- **Source:** Federal Agency for Cartography and Geodesy (BKG)
- **File:** `vg250_01-01.utm32s.gpkg.ebenen/vg250_ebenen_0101/DE_VG250.gpkg`
- **Provides:** District boundary geometries (96 districts in Bavaria).

### StMWi — Bavarian Spatial Structure Categories

- **Source:** Bavarian State Ministry of Economic Affairs, Regional Development and Energy (as of June 1, 2023)
- **Provides:** Administrative district (*Regierungsbezirk*), LEP spatial category (`LR` = Rural Area, `VR` = Urban/Densified Area), and special action area status (`RmbH`).

All sources are joined via the 5-digit Official Municipality Key (**AGS / Kennziffer**).

---

## Processing Pipeline

The numbered scripts in `DatenProjekt_Report/scripts/` run sequentially and can be executed end-to-end via `00_run_all.py`. Paths, thresholds, and parameters are centralized in `config.py`, while shared statistical routines (Mann-Whitney U, Cliff's Delta, bootstrap confidence intervals, HC3-robust OLS/ANCOVA, Benjamini-Hochberg FDR correction) are implemented in `stats_utils.py`.

### Part A: 2023 Cross-Section & Data Gap Audit

| Script | Description | Output |
|---|---|---|
| `01_bereinige_inkar.py` | Cleans INKAR CSV, standardizes AGS codes, converts German decimal formats, checks duplicates & missing values | `processed/inkar_bayern_2023_bereinigt.csv` |
| `02_erstelle_metadaten.py` | Extracts indicator and district lists from cleaned data | `metadata/indikatorenliste.csv`, `metadata/kreisliste.csv` |
| `02b_ergaenze_indikatorenliste.py` | Reconciles CSV with INKAR metadata (`.xls`), adds units, gender breakdown, and methodological notes | `metadata/indikatorenliste_final.csv` |
| `03_erstelle_stmwi_raumstruktur.py` | Assigns administrative region, LEP category (`LR`/`VR`), and `RmbH` status | `metadata/stmwi_raumstruktur_2023.csv` |
| `04_erstelle_master.py` | Merges INKAR, district list, and spatial structure via AGS | `processed/inkar_bayern_2023_master.csv` |
| `05_validieren_master.py` | Validates 96 districts, AGS uniqueness, district types, and completeness (`VALIDIERUNG BESTANDEN`) | `processed/inkar_bayern_2023_master_validiert.csv` |
| `06_erstelle_geojson.py` | Joins master data with VG250 geometries, simplifies polygons, exports to WGS84 | `processed/bayern_kreise_2023.geojson` |
| `07_analysiere_gender_gaps.py` | Computes gender gaps (Women − Men) by district and spatial type (2023) | `processed/analyse_gaps_kreise.csv`, `analyse_gaps_regionen.csv`, `analyse_rankings.csv` |
| `08_analysiere_datenluecken.py` | Quantifies which equality dimensions are present vs. missing in official data | `processed/analyse_datenluecken.csv` |

### Part B: Sectoral Employment & Structural Change Definition (2013–2023)

| Script | Description | Output |
|---|---|---|
| `09_extrahiere_ba_2013.py` | Fetches and cleans Genesis sector data (June 30, 2013, Table `13111-006z`) with local caching | `metadata/Branchenstruktur_2013/branchen_2013_bereinigt.csv` |
| `10_extrahiere_ba_2023.py` | Harmonizes coarse and detailed BA sector classifications (June 2023) into WZ08 groups | `metadata/Branchenstruktur_BA/branchen_2023_bereinigt.csv` |
| `11_berechne_strukturwandel.py` | Computes percentage-point share shifts and absolute employment changes in WZ08 B–F (2013–2023) | `processed/strukturwandel_2013_2023.csv` |
| `12_analysiere_strukturwandel.py` | Descriptive overview separating true industrial job losses from service-sector growth | Console summary |
| `13_integriere_master_strukturwandel.py` | Defines structural-change districts (share drop $\le -2\text{ pp}$ & absolute job loss) | `processed/inkar_bayern_2023_master_final.csv` |
| `14_vergleiche_gender_gaps.py` | Compares 2023 migration gender gaps between structural-change and comparison districts | `processed/analyse_strukturwandel_vergleich.csv` |

### Part C: Ten-Year Comparison (2013–2023), Robustness, Care & Visualizations

| Script | Description | Output |
|---|---|---|
| `15_lese_inkar_zeitreihe.py` | Converts INKAR time series (2013/2023) into a unified panel table (`<Indicator>__<Year>`) | `processed/inkar_bayern_zeitreihe.csv`, `inkar_zeitreihe_indikatoren.csv` |
| `16_gaps_zeitreihe.py` | Computes 10-year gap changes (2013–2023), MAD outlier filters, and HC3-robust ANCOVA models | `processed/gaps_zeitreihe_kreise.csv`, `analyse_gaps_zeitreihe.csv`, `analyse_gaps_ancova.csv` |
| `17_strukturwandel_inkar.py` | Independent robustness check using the INKAR *Secondary Sector* indicator | `processed/strukturwandel_inkar_kreise.csv`, `analyse_strukturwandel_inkar.csv` |
| `18_care_einkommen_prekaritaet.py` | Analyzes gender pay gap (2023), childcare/eldercare changes (2013–2023), and precarious employment | `processed/analyse_care_einkommen_gruppen.csv`, `analyse_care_einkommen_spearman.csv` |
| `19_kontrolle_hochschule_stadtland.py` | Controls for urban-rural structure & university towns (HC3 OLS/ANCOVA and 1:1 district matching) | `processed/analyse_kontrolle_regression.csv`, `analyse_kontrolle_matching.csv` |
| `20_erstelle_visualisierungen.py` | Generates all 9 publication-ready figures (`abb1` to `abb9`, 300 dpi) | `figures/abb1_*.png` to `figures/abb9_*.png` |

### Running the Pipeline

```bash
cd DatenProjekt_Report/scripts
python3 00_run_all.py --skip 09_extrahiere_ba_2013.py,10_extrahiere_ba_2023.py
