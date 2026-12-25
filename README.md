# Who benefits from structural change? Gender gaps in Bavarian districts

Data project by Renata Figueroa (TH Nürnberg). The report and the dashboard are in German.

- Report: https://figueroarr.github.io/sdc_bavaria-gender-structural-change/
- Dashboard: https://figueroarr.github.io/sdc_bavaria-gender-structural-change/dashboard.html

## Goal

In industrial regions, jobs in manufacturing and construction are disappearing. The project asks what this means for women and men, and what official statistics cannot tell us about it.

Research question: *To what extent do available regional data capture gender differences in Bavarian districts, and which relevant dimensions remain invisible from a data-feminist perspective?*

The project works on two levels. The quantitative level tests gender gaps (women minus men) in all 96 Bavarian districts, as a cross-section for 2023 and as a change from 2013 to 2023. The reflexive level follows D'Ignazio and Klein's *Data Feminism* and asks which parts of life the data leave out.

## Approach

1. Gender gaps for 43 INKAR indicators in 2023, by district and by type of region.
2. Definition of 16 structural-change districts: the share of employment in manufacturing and construction (WZ08 B–F) fell by at least 2 percentage points between 2013 and 2023, and jobs were lost in absolute numbers.
3. Main test: did the out-migration gap change more in these 16 districts than in the others? Mann-Whitney U, Cliff's delta and bootstrap confidence intervals, with robustness checks (rural districts only, without outliers, a second INKAR-based definition, HC3 regression models, 1:1 matching of rural districts).
4. An audit of which dimensions of gender equality are missing from the regional data. National data (time-use survey 2022, hkk mental load report) show the size of what is missing.

## Main findings

- In all 96 districts, men move away more often than women (2023 median: −9.95 per 1,000 inhabitants).
- The pre-specified main test finds no reliable difference between structural-change districts and the others (p = 0.175). With only 16 such districts, a small effect would be hard to detect.
- Only the matching of 12 pairs of similar rural districts shows a significantly stronger shift towards male out-migration (p = 0.019). This is one specification out of 16, without correction for multiple testing, so it is a hint, not proof.
- The pay gap (women earn about 85 % of men's median wage) and high female part-time rates are found all over Bavaria, not just in structural-change districts.
- Unpaid care work, mental load and volunteering are not measured at district level. Nationally, women do about 43 % more unpaid work than men (time-use survey 2022). This gap is itself a result of the project.

## Data

| Source | Used for |
|---|---|
| INKAR (BBSR, edition 07/2025) | 43 indicators for 2023, time series 2013/2023 |
| Federal Employment Agency, Genesis-Online Bavaria (table 13111-006z) | Employment by sector 2013 and 2023, to define structural change |
| VG250 (BKG) | District boundaries |
| StMWi Bavaria | Administrative region and spatial category |
| Destatis time-use survey 2012/13 and 2022, hkk health report 2025 | National figures on care work and mental load |

All sources are joined through the 5-digit district key (AGS).

## Repository

```
report.qmd           Report (Quarto); the published version is index.html
dashboard.qmd/.scss  Interactive dashboard (Quarto dashboard, rendered to dashboard.html)
scripts/             Pipeline 00–21: cleaning, analysis; config.py, stats_utils.py
scripts/plots/       One script per figure
data/processed/      Cleaned data, GeoJSON, result tables
data/metadata/       Indicator lists, district lists, sector tables
figures/             Figures used in the report
```

## Reproduce

```bash
pip install -r requirements.txt plotly
python3 scripts/00_run_all.py --skip 09_extrahiere_ba_2013.py,10_extrahiere_ba_2023.py
quarto render report.qmd
quarto render dashboard.qmd
```

Scripts 09 and 10 download sector data from Genesis-Online and are skipped here because their results are already in `data/metadata/`. Paths and thresholds are set in `scripts/config.py`.