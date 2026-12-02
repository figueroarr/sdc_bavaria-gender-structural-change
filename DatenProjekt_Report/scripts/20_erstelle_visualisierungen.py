"""
20_erstelle_visualisierungen.py

Erzeugt publikationsreife Abbildungen (300 dpi) direkt im Ordner `figures/`
aus den Ergebnistabellen der Skripte 08, 15, 16, 17, 18, 19 und dem
Bayern-GeoJSON aus Skript 06:

Kern-Auswertungen:
1. abb1_karte_fortzugsgap_veraenderung.png
2. abb2_zeitverlauf_und_matching.png
3. abb3_forest_plot_robustheit.png
4. abb4_care_einkommen_prekaritaet.png

Feministische & zugespitzte Perspektiven:
5. abb5_mental_load_datenluecken.png
   "Was nicht gezählt wird, zählt nicht": Amtliche Statistik vs. Mental Load & Care.
6. abb6_strukturwandel_zange.png
   "Die Strukturwandel-Zange": Mehr Teilzeit & Pflegebedarf, gebremster Kita-Ganztag.
7. abb7_zwillingstest_poster.png
   "Hinter dem Landesdurchschnitt versteckt": 1:1-Zwillingstest der 12 Landkreis-Paare.
8. abb8_preis_und_machtluecke.png
   "Wer entscheidet, wer zahlt?": Einkommenslücke in Euro/Jahr & Frauenanteil im Kreistag.
9. abb9_mobilitaets_bleibefalle.png
   "Gehen können vs. hängen bleiben": Teilzeitdruck, Fortzugs-Gap und Ganztags-Ausbau.
"""
import geopandas as gpd
import matplotlib.lines as mlines
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from config import JAHR_ENDE, JAHR_START, PROCESSED_DIR

# Pfade
GEOJSON_FILE = PROCESSED_DIR / "bayern_kreise_2023.geojson"
DATENLUECKEN_FILE = PROCESSED_DIR / "analyse_datenluecken.csv"
MASTER_FINAL_FILE = PROCESSED_DIR / "inkar_bayern_2023_master_final.csv"
ZEITREIHE_FILE = PROCESSED_DIR / "inkar_bayern_zeitreihe.csv"
GAPS_ZR_FILE = PROCESSED_DIR / "gaps_zeitreihe_kreise.csv"
ANALYSE_ZR_FILE = PROCESSED_DIR / "analyse_gaps_zeitreihe.csv"
ANALYSE_INKAR_FILE = PROCESSED_DIR / "analyse_strukturwandel_inkar.csv"
CARE_GRUPPEN_FILE = PROCESSED_DIR / "analyse_care_einkommen_gruppen.csv"
REG_FILE = PROCESSED_DIR / "analyse_kontrolle_regression.csv"
MATCH_FILE = PROCESSED_DIR / "analyse_kontrolle_matching.csv"
PAARE_FILE = PROCESSED_DIR / "matching_paare_landkreise.csv"

# Direkt in den Quarto-Ordner `figures/` speichern
OUT_DIR = PROCESSED_DIR.parents[1] / "figures"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# Einheitliches, kontrastreiches Farbschema (Feminist Data Palette)
COL_SW = "#C0392B"        # Signalrot (Strukturwandel / Benachteiligung)
COL_FEM = "#8E44AD"       # Kräftiges Violett (Feministischer Fokus / Care / Lücken)
COL_NEIN = "#2C3E50"      # Dunkelblaugrau (Übrige Kreise / Kontrollgruppe)
COL_NEUTRAL = "#7F8C8D"   # Neutralgrau
COL_GEHEIM = "#BDC3C7"    # Geheimhaltung
COL_ACCENT = "#1F618D"    # Akzentblau
COL_WARN = "#D35400"      # Warn-Orange

plt.rcParams.update({
    "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"],
    "axes.edgecolor": "#333333",
    "axes.linewidth": 0.85,
    "axes.titlesize": 12,
    "axes.titleweight": "bold",
    "axes.labelsize": 10,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
})

# Basisdaten laden
gdf = gpd.read_file(GEOJSON_FILE)
gdf["Kennziffer"] = gdf["Kennziffer"].astype(str).str.zfill(5)

gaps = pd.read_csv(GAPS_ZR_FILE, sep=";", dtype={"Kennziffer": str})
gaps["Kennziffer"] = gaps["Kennziffer"].str.zfill(5)

zr = pd.read_csv(ZEITREIHE_FILE, sep=";", dtype={"Kennziffer": str})
zr["Kennziffer"] = zr["Kennziffer"].str.zfill(5)

master = pd.read_csv(MASTER_FINAL_FILE, sep=";", dtype={"Kennziffer": str})
master["Kennziffer"] = master["Kennziffer"].str.zfill(5)

karte_df = gdf.merge(
    gaps.drop(columns=[c for c in ("kreisname", "kreistyp") if c in gaps.columns]),
    on="Kennziffer",
    how="left",
)

# ============================================================
# ABBILDUNG 1: CHOROPLETHENKARTE BAYERN (GAP-VERÄNDERUNG)
# ============================================================
fig, ax = plt.subplots(figsize=(9.5, 9.5))

vmin, vmax = -20.0, 10.0
karte_df["plot_val"] = karte_df["Fortzugsrate-Gap Veränderung"].clip(vmin, vmax)

karte_df.plot(
    column="plot_val",
    cmap="RdBu",
    vmin=vmin,
    vmax=vmax,
    edgecolor="#666666",
    linewidth=0.45,
    ax=ax,
    legend=True,
    legend_kwds={
        "label": f"Veränderung Fortzugsrate-Gap {JAHR_START}–{JAHR_ENDE} (Pp, gekappt bei -20 / +10)",
        "shrink": 0.68,
        "pad": 0.02,
    },
)

geheim = karte_df[karte_df["strukturwandelregion"] == "Keine Daten (Geheimhaltung)"]
if not geheim.empty:
    geheim.plot(
        ax=ax,
        facecolor="none",
        edgecolor="#333333",
        hatch="///",
        linewidth=0.6,
    )

sw_kreise = karte_df[karte_df["strukturwandelregion"] == "Ja"]
sw_kreise.boundary.plot(ax=ax, edgecolor="#111111", linewidth=2.1)
sw_kreise.boundary.plot(ax=ax, edgecolor="#F1C40F", linewidth=0.9, linestyle="--")

ax.set_title(
    f"Veränderung des Fortzugsrate-Gaps (Frauen − Männer) in Bayern, {JAHR_START}–{JAHR_ENDE}\n"
    "Negativ = Fortzugsrate der Frauen sinkt relativ zu Männern (bzw. Männer-Fortzug steigt stärker)",
    pad=12,
)
ax.set_axis_off()

legend_handles = [
    mpatches.Patch(
        facecolor="none", edgecolor="#111111", linewidth=2.0,
        label=f"Strukturwandelregion (n = {len(sw_kreise)}, BA-Definition)"
    ),
    mpatches.Patch(
        facecolor="none", edgecolor="#333333", hatch="///", linewidth=0.6,
        label=f"Keine BA-Einstufung / Geheimhaltung (n = {len(geheim)})"
    ),
]
ax.legend(handles=legend_handles, loc="lower left", frameon=True, facecolor="white", framealpha=0.92, fontsize=9)

fig.text(
    0.5, 0.015,
    "Quelle: INKAR & Bundesagentur für Arbeit (2013–2023), GeoBasis-DE / BKG (VG250). Eigene Berechnung.",
    ha="center", fontsize=8, color="#555555",
)
plt.tight_layout(rect=[0, 0.03, 1, 1])
abb1_path = OUT_DIR / "abb1_karte_fortzugsgap_veraenderung.png"
fig.savefig(abb1_path, dpi=300)
plt.close(fig)
print(f"Gespeichert: {abb1_path}")

# ============================================================
# ABBILDUNG 2: ZEITVERLAUF (2013 -> 2023) & 1:1-MATCHING
# ============================================================
paare = pd.read_csv(PAARE_FILE, sep=";", dtype={"SW_Kennziffer": str, "Kontroll_Kennziffer": str})

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 6.2), gridspec_kw={"width_ratios": [1.1, 1.0]})

g13 = f"Fortzugsrate-Gap {JAHR_START}"
g23 = f"Fortzugsrate-Gap {JAHR_ENDE}"

sub_nein = gaps[gaps["strukturwandelregion"] == "Nein"]
sub_ja = gaps[gaps["strukturwandelregion"] == "Ja"]
sub_gh = gaps[gaps["strukturwandelregion"] == "Keine Daten (Geheimhaltung)"]

ax1.scatter(sub_nein[g13], sub_nein[g23], color=COL_NEIN, alpha=0.55, s=42, label=f"Übrige Kreise (n={len(sub_nein)})")
ax1.scatter(sub_gh[g13], sub_gh[g23], color=COL_GEHEIM, edgecolor="#555555", s=42, label=f"Geheimhaltung (n={len(sub_gh)})")
ax1.scatter(sub_ja[g13], sub_ja[g23], color=COL_SW, edgecolor="white", linewidth=0.6, s=68, zorder=4, label=f"Strukturwandel (n={len(sub_ja)})")

lims = [-105, 5]
ax1.plot(lims, lims, linestyle="--", color="#777777", linewidth=1.0, label="Unverändert (2013 = 2023)")
ax1.set_xlim(lims)
ax1.set_ylim(lims)

extrem = gaps[gaps["Fortzugsrate-Gap Veränderung"] < -35]
for _, r in extrem.iterrows():
    ax1.annotate(
        r["kreisname"],
        (r[g13], r[g23]),
        xytext=(5, -4),
        textcoords="offset points",
        fontsize=8,
        color="#222222",
    )

ax1.set_title("A) Ausgangsniveau 2013 vs. 2023 (alle 96 Kreise)")
ax1.set_xlabel(f"Fortzugsrate-Gap {JAHR_START} (F − M, je 1.000 Ew.)")
ax1.set_ylabel(f"Fortzugsrate-Gap {JAHR_ENDE} (F − M, je 1.000 Ew.)")
ax1.grid(True, linestyle=":", alpha=0.45)
ax1.legend(loc="upper left", fontsize=8.5, frameon=True)

paare_sorted = paare.sort_values("Paar_Differenz", ascending=True).reset_index(drop=True)
y_pos = np.arange(len(paare_sorted))

for idx, r in paare_sorted.iterrows():
    ax2.plot(
        [r["Kontroll_Gap_Veränderung"], r["SW_Gap_Veränderung"]],
        [idx, idx],
        color="#999999",
        linewidth=1.4,
        zorder=2,
    )

ax2.scatter(
    paare_sorted["Kontroll_Gap_Veränderung"], y_pos,
    color=COL_NEIN, s=55, zorder=3, label="Gematchter Kontroll-Landkreis"
)
ax2.scatter(
    paare_sorted["SW_Gap_Veränderung"], y_pos,
    color=COL_SW, s=65, zorder=4, label="Strukturwandel-Landkreis"
)
ax2.axvline(0, color="#666666", linestyle="--", linewidth=1.0)

ylabels = [
    f"{r['SW_Landkreis']}\nvs. {r['Kontroll_Landkreis']}"
    for _, r in paare_sorted.iterrows()
]
ax2.set_yticks(y_pos)
ax2.set_yticklabels(ylabels, fontsize=8)
ax2.set_title("B) 1:1-Matching innerhalb der Landkreise (n = 12 Paare)")
ax2.set_xlabel(f"Veränderung Fortzugsrate-Gap {JAHR_START}–{JAHR_ENDE} (Pp)")
ax2.grid(True, axis="x", linestyle=":", alpha=0.45)
ax2.legend(loc="lower left", fontsize=8.5, frameon=True)

plt.tight_layout()
abb2_path = OUT_DIR / "abb2_zeitverlauf_und_matching.png"
fig.savefig(abb2_path, dpi=300)
plt.close(fig)
print(f"Gespeichert: {abb2_path}")

# ============================================================
# ABBILDUNG 3: FOREST PLOT DER METHODEN- & ROBUSTHEITSTESTS
# ============================================================
zr_df = pd.read_csv(ANALYSE_ZR_FILE, sep=";")
inkar_df = pd.read_csv(ANALYSE_INKAR_FILE, sep=";")
reg_df = pd.read_csv(REG_FILE, sep=";")
match_df = pd.read_csv(MATCH_FILE, sep=";")

forest_rows = []

for tm in ("alle Kreise", "ohne Ausreißer", "nur Landkreise"):
    r = zr_df[(zr_df["Zielgröße"] == "Fortzugsrate-Gap Veränderung") & (zr_df["Teilmenge"] == tm)].iloc[0]
    forest_rows.append((
        f"BA-Definition: {tm} (n={int(r['n Strukturwandel'])})",
        r["Differenz (Mittel)"], r["CI95 unten"], r["CI95 oben"], "Bivariat (Zeitreihe)"
    ))

for tm in ("alle Kreise", "ohne Ausreißer", "nur Landkreise"):
    r = inkar_df[(inkar_df["Definition"] == "sw_inkar_quartil") & (inkar_df["Teilmenge"] == tm)].iloc[0]
    forest_rows.append((
        f"INKAR-Quartil: {tm} (n={int(r['n Ja'])})",
        r["Differenz (Mittel)"], r["CI95 unten"], r["CI95 oben"], "Bivariat (Zeitreihe)"
    ))

for m_label, kurz in [
    ("M2: + Kreistyp, LEP & Studierende", "HC3-Regression M2 (alle Kreise)"),
    ("M3: ANCOVA (Gap 2023 + Kontrollen)", "HC3-ANCOVA M3 (alle Kreise)"),
]:
    r = reg_df[(reg_df["Modell"] == m_label) & (reg_df["Teilmenge"] == "alle Kreise") & (reg_df["term"] == "Strukturwandel (Ja=1)")].iloc[0]
    forest_rows.append((kurz, r["koeff"], r["ci95_unten"], r["ci95_oben"], "Multivariat (HC3)"))

r_m2_oa = reg_df[(reg_df["Modell"] == "M2: + Kreistyp, LEP & Studierende") & (reg_df["Teilmenge"] == "ohne Ausreißer") & (reg_df["term"] == "Strukturwandel (Ja=1)")].iloc[0]
forest_rows.append(("HC3-Regression M2 (ohne Ausreißer)", r_m2_oa["koeff"], r_m2_oa["ci95_unten"], r_m2_oa["ci95_oben"], "Multivariat (HC3)"))

rm = match_df.iloc[0]
forest_rows.append((
    "1:1-Matching Landkreise (n=12 Paare)",
    rm["diff_mittel"], rm["ci95_unten"], rm["ci95_oben"], "Matching"
))

fdf = pd.DataFrame(forest_rows, columns=["Label", "Effekt", "CI_lo", "CI_hi", "Kategorie"]).iloc[::-1].reset_index(drop=True)

farb_kat = {
    "Bivariat (Zeitreihe)": COL_NEIN,
    "Multivariat (HC3)": COL_ACCENT,
    "Matching": COL_SW,
}

fig, ax = plt.subplots(figsize=(10.5, 5.8))
ax.axvline(0, color="#333333", linestyle="--", linewidth=1.1, zorder=1)

for i, r in fdf.iterrows():
    c = farb_kat[r["Kategorie"]]
    ax.errorbar(
        r["Effekt"], i,
        xerr=[[r["Effekt"] - r["CI_lo"]], [r["CI_hi"] - r["Effekt"]]],
        fmt="o", color=c, ecolor=c, elinewidth=2.0, capsize=4, markersize=7, zorder=3
    )
    ax.text(
        r["CI_hi"] + 0.5, i,
        f"{r['Effekt']:+.2f} [{r['CI_lo']:.1f}; {r['CI_hi']:.1f}]",
        va="center", fontsize=8.5, color="#222222"
    )

ax.set_yticks(range(len(fdf)))
ax.set_yticklabels(fdf["Label"], fontsize=9)
ax.set_xlim(-22, 16)
ax.set_xlabel("Effekt von Strukturwandel auf Veränderung des Fortzugsrate-Gaps (Pp, 95-%-CI)")
ax.set_title("Robustheitsvergleich: Strukturwandel und Veränderung des Fortzugsrate-Gaps (2013–2023)")
ax.grid(True, axis="x", linestyle=":", alpha=0.45)

kat_handles = [
    mlines.Line2D([], [], color=col, marker="o", linestyle="-", label=kat)
    for kat, col in farb_kat.items()
]
ax.legend(handles=kat_handles, loc="lower left", frameon=True, fontsize=8.5)

plt.tight_layout()
abb3_path = OUT_DIR / "abb3_forest_plot_robustheit.png"
fig.savefig(abb3_path, dpi=300)
plt.close(fig)
print(f"Gespeichert: {abb3_path}")

# ============================================================
# ABBILDUNG 4: CARE, EINKOMMEN & PREKARITÄT (CLIFF'S DELTA)
# ============================================================
care_df = pd.read_csv(CARE_GRUPPEN_FILE, sep=";")
sub_care = care_df[
    (care_df["Definition"] == "strukturwandelregion")
    & (care_df["Teilmenge"] == "alle Kreise")
].copy()

dim_order = {"Einkommen": 0, "Care": 1, "Prekarität": 2}
sub_care["dim_rank"] = sub_care["Dimension"].map(dim_order)
sub_care = sub_care.sort_values(["dim_rank", "Cliffs delta"], ascending=[False, True]).reset_index(drop=True)

dim_colors = {
    "Einkommen": "#1F618D",
    "Care": "#117A65",
    "Prekarität": "#B9770E",
}

fig, ax = plt.subplots(figsize=(10.5, 7.2))
ax.axvline(0, color="#333333", linestyle="--", linewidth=1.0)

ax.barh(
    range(len(sub_care)),
    sub_care["Cliffs delta"],
    color=[dim_colors[d] for d in sub_care["Dimension"]],
    alpha=0.88,
    height=0.68,
)

for i, r in sub_care.iterrows():
    offset = 0.015 if r["Cliffs delta"] >= 0 else -0.015
    ha = "left" if r["Cliffs delta"] >= 0 else "right"
    ax.text(
        r["Cliffs delta"] + offset, i,
        f"δ={r['Cliffs delta']:+.2f} (p={r['Mann-Whitney p']:.2f})",
        va="center", ha=ha, fontsize=8, color="#222222"
    )

ax.set_yticks(range(len(sub_care)))
ax.set_yticklabels(sub_care["Kennzahl"], fontsize=8.5)
ax.set_xlim(-0.55, 0.55)
ax.set_xlabel("Cliff's Delta (Strukturwandelregionen minus übrige Kreise; nach BH-Korrektur alle q > 0,70)")
ax.set_title("Einkommen, Care-Infrastruktur und Prekarität in Strukturwandelregionen (2013–2023)")
ax.grid(True, axis="x", linestyle=":", alpha=0.45)

dim_handles = [mpatches.Patch(color=col, label=dim) for dim, col in dim_colors.items()]
ax.legend(handles=dim_handles, loc="lower right", frameon=True, fontsize=9)

plt.tight_layout()
abb4_path = OUT_DIR / "abb4_care_einkommen_prekaritaet.png"
fig.savefig(abb4_path, dpi=300)
plt.close(fig)
print(f"Gespeichert: {abb4_path}")

# ============================================================
# ABBILDUNG 5 (FEMINISTISCH 1): DAS MENTAL-LOAD- & DATENLÜCKEN-MANIFEST
# ============================================================
dl_df = pd.read_csv(DATENLUECKEN_FILE, sep=";")
dl_df = dl_df.iloc[::-1].reset_index(drop=True)

fig, ax = plt.subplots(figsize=(11.5, 6.6))
y_idx = np.arange(len(dl_df))

# Vorhandene Indikatoren: geschlechterdifferenziert vs. nur gesamt
ax.barh(y_idx, dl_df["geschlechterdifferenziert"], color=COL_ACCENT, height=0.62, label="Geschlechterdifferenziert erfasst (n = 22)")
ax.barh(
    y_idx, dl_df["nur gesamt"], left=dl_df["geschlechterdifferenziert"],
    color="#95A5A6", height=0.62, label="Nur geschlechtsneutral / gesamt (n = 21)"
)

# Fehlende feministische Dimensionen provokant als leere Geister-Balken markieren
for i, r in dl_df.iterrows():
    if r["gesamt"] == 0:
        ax.barh(
            i, 14.5, left=0.2,
            facecolor="#F5EEF8", edgecolor=COL_FEM, linestyle="--", linewidth=1.6, height=0.62
        )
        hinweis = "0 amtliche Indikatoren — BLINDER FLECK"
        if "Mental Load" in r["dimension"] or "Ehrenamt" in r["dimension"]:
            hinweis = "0 kreisscharfe Daten — unbezahlte Sorge- & Denkarbeit unsichtbar"
        elif "Care" in r["dimension"]:
            hinweis = "0 Indikatoren in Querschnittsauswahl — unbezahlte Pflege unsichtbar"
        ax.text(
            0.6, i, f"✖  {hinweis}",
            va="center", ha="left", fontsize=8.5, fontweight="bold", color=COL_FEM
        )
    else:
        ax.text(
            r["gesamt"] + 0.3, i,
            f"{int(r['gesamt'])} Indikatoren ({int(r['geschlechterdifferenziert'])} nach Geschlecht)",
            va="center", ha="left", fontsize=8.5, color="#222222"
        )

ax.set_yticks(y_idx)
ax.set_yticklabels(dl_df["dimension"], fontsize=9.5, fontweight="bold")
ax.set_xlim(0, 21)
ax.set_xlabel("Anzahl der Indikatoren in der INKAR-Querschnittsauswahl (96 bayerische Kreise)")
ax.set_title(
    "«Was nicht gezählt wird, zählt nicht»: Der blinde Fleck bayerischer Regionalstatistik\n"
    "Flächen, Abiturquoten und Pendlerströme werden exakt gemessen — Mental Load & unbezahlte Care-Arbeit fehlen",
    pad=12, color="#1A1A1A"
)
ax.grid(True, axis="x", linestyle=":", alpha=0.4)

ghost_patch = mpatches.Patch(
    facecolor="#F5EEF8", edgecolor=COL_FEM, linestyle="--", linewidth=1.5,
    label="Nicht in der Auswahl / amtlich unsichtbar (Mental Load, Care, Gender Pay Gap)"
)
handles, labels = ax.get_legend_handles_labels()
ax.legend(handles=handles + [ghost_patch], loc="lower right", frameon=True, fontsize=8.5)

plt.tight_layout()
abb5_path = OUT_DIR / "abb5_mental_load_datenluecken.png"
fig.savefig(abb5_path, dpi=300)
plt.close(fig)
print(f"Gespeichert: {abb5_path}")

# ============================================================
# ABBILDUNG 6 (FEMINISTISCH 2): DIE STRUKTURWANDEL-ZANGE
# ============================================================
zange_items = [
    ("Veränd. Teilzeitquote Frauen (Pp)", "strukturwandelregion", "alle Kreise", "Belastung steigt ↑"),
    ("Veränd. Pflegebedürftige (je 1.000 Ew.)", "strukturwandelregion", "nur Landkreise", "Care-Bedarf steigt ↑"),
    ("Veränd. Ambulante Pflege (je 1.000 Ew.)", "strukturwandelregion", "nur Landkreise", "Häusliche Pflege ↑"),
    ("Veränd. Kleinkind-Betreuung U3 (Pp)", "strukturwandelregion", "alle Kreise", "Ausbau bremst ↓"),
    ("Veränd. Ganztags-Betreuung U3 (Pp)", "strukturwandelregion", "alle Kreise", "Ganztag bremst ↓"),
    ("Veränd. Ganztags-Betreuung Vorschule (Pp)", "strukturwandelregion", "nur Landkreise", "Ganztag bremst ↓"),
]

z_rows = []
for kennz, defn, tm, richtung in zange_items:
    m = care_df[
        (care_df["Kennzahl"].str.contains(kennz.split(" (")[0], regex=False))
        & (care_df["Definition"] == defn)
        & (care_df["Teilmenge"] == tm)
    ]
    if not m.empty:
        r = m.iloc[0]
        # Mittelwerte aus Medianen / Differenz rekonstruieren für visuelles Dumbbell
        med_nein = r["Median Nein"]
        med_ja = r["Median Ja"]
        z_rows.append((f"{kennz}\n[{tm}]", med_nein, med_ja, r["Differenz (Mittel)"], r["Mann-Whitney p"], richtung))

zdf = pd.DataFrame(z_rows, columns=["Label", "Nein", "Ja", "Diff_Mittel", "p", "Richtung"]).iloc[::-1].reset_index(drop=True)

fig, ax = plt.subplots(figsize=(11.2, 6.0))
ax.axvline(0, color="#666666", linestyle="--", linewidth=1.0)

for i, r in zdf.iterrows():
    line_col = COL_SW if "bremst" in r["Richtung"] else COL_FEM
    ax.plot([r["Nein"], r["Ja"]], [i, i], color=line_col, linewidth=2.6, zorder=2)
    ax.scatter(r["Nein"], i, color=COL_NEIN, s=75, zorder=3, label="Übriges Bayern (Median)" if i == 0 else "")
    ax.scatter(r["Ja"], i, color=line_col, s=90, zorder=4, label="Strukturwandelregionen (Median)" if i == 0 else "")

    x_max = max(r["Nein"], r["Ja"])
    ax.text(
        x_max + 0.35, i,
        f"Δ Mittel: {r['Diff_Mittel']:+.2f} (p={r['p']:.2f}) · {r['Richtung']}",
        va="center", fontsize=8.5, fontweight="bold", color=line_col
    )

ax.set_yticks(range(len(zdf)))
ax.set_yticklabels(zdf["Label"], fontsize=9)
ax.set_xlim(-4.5, 15.5)
ax.set_xlabel("Veränderung 2013–2023 (Median je Gruppe)")
ax.set_title(
    "«Die Strukturwandel-Zange»: Mehr Teilzeit & Pflegebedarf, gebremster Kita-Ganztag\n"
    "Wenn Erwerbsarbeit prekarisiert und öffentliche Entlastung stockt, wird Care-Arbeit & Mental Load privatisiert",
    pad=12
)
ax.grid(True, axis="x", linestyle=":", alpha=0.45)
ax.legend(loc="lower right", frameon=True, fontsize=9)

plt.tight_layout()
abb6_path = OUT_DIR / "abb6_strukturwandel_zange.png"
fig.savefig(abb6_path, dpi=300)
plt.close(fig)
print(f"Gespeichert: {abb6_path}")

# ============================================================
# ABBILDUNG 7 (FEMINISTISCH 3): DER 1:1-ZWILLINGSTEST (POSTER)
# ============================================================
fig, ax = plt.subplots(figsize=(11.0, 6.8))

# Sortieren nach Paar-Differenz
p_sort = paare.sort_values("Paar_Differenz", ascending=True).reset_index(drop=True)

for idx, r in p_sort.iterrows():
    ist_neg = r["Paar_Differenz"] < 0
    col = COL_SW if ist_neg else "#1E8449"
    lw = 2.3 if ist_neg else 1.5
    alpha = 0.9 if ist_neg else 0.75

    ax.plot([0, 1], [r["Kontroll_Gap_Veränderung"], r["SW_Gap_Veränderung"]], color=col, linewidth=lw, alpha=alpha)
    ax.scatter(0, r["Kontroll_Gap_Veränderung"], color=COL_NEIN, s=55, zorder=4)
    ax.scatter(1, r["SW_Gap_Veränderung"], color=col, s=70, zorder=5)

    # Rechts beschriften (mit kleinem Jitter für enge Werte)
    y_right = r["SW_Gap_Veränderung"]
    if r["SW_Landkreis"] == "Passau":
        y_right -= 0.45
    elif r["SW_Landkreis"] == "Regensburg":
        y_right += 0.35
    elif r["SW_Landkreis"] == "Wunsiedel i.Fichtelgebirge":
        y_right -= 0.85

    ax.text(
        1.03, y_right,
        f"{r['SW_Landkreis']} ({r['SW_Gap_Veränderung']:+.1f} Pp | Δ {r['Paar_Differenz']:+.1f})",
        va="center", ha="left", fontsize=8.5, fontweight="bold" if ist_neg else "normal", color=col
    )
    ax.text(
        -0.03, r["Kontroll_Gap_Veränderung"],
        f"{r['Kontroll_Landkreis']} ({r['Kontroll_Gap_Veränderung']:+.1f})",
        va="center", ha="right", fontsize=8, color="#333333"
    )

ax.axhline(0, color="#777777", linestyle="--", linewidth=0.9)
ax.set_xticks([0, 1])
ax.set_xticklabels([
    "Struktureller Zwillings-Landkreis\n(gleiche Uni-Dichte, gleiche Raumstruktur, gleiches Gap 2013)",
    "Strukturwandel-Landkreis\n(Industrieverlust 2013–2023)"
], fontsize=10, fontweight="bold")
ax.set_xlim(-0.58, 1.72)
ax.set_ylim(-22, 10)
ax.set_ylabel(f"Veränderung des Fortzugsrate-Gaps {JAHR_START}–{JAHR_ENDE} (Pp)")
ax.set_title(
    "«Hinter dem Landesdurchschnitt versteckt»: Im 1:1-Zwillingstest fallen 10 von 12 Landkreisen ab\n"
    "Mittlere Paar-Differenz: −5,06 Pp (95-%-CI [−9,48; −0,77], Mann-Whitney p = 0,019, Wilcoxon p = 0,027)",
    pad=12
)
ax.grid(True, axis="y", linestyle=":", alpha=0.4)

# Callout-Box
ax.text(
    0.02, 0.04,
    "Warum sah man das im Gesamtdurchschnitt nicht?\n"
    "Weil Ausreißer-Städte (Asyl-Erstaufnahme, Hochschulzentren)\n"
    "den Effekt im ländlichen Raum statistisch überlagert haben.",
    transform=ax.transAxes, fontsize=8.5,
    bbox=dict(boxstyle="round,pad=0.5", facecolor="#FDEDEC", edgecolor=COL_SW, alpha=0.95)
)

plt.tight_layout()
abb7_path = OUT_DIR / "abb7_zwillingstest_poster.png"
fig.savefig(abb7_path, dpi=300)
plt.close(fig)
print(f"Gespeichert: {abb7_path}")

# ============================================================
# ABBILDUNG 8 (FEMINISTISCH 4): EQUAL-PAY- & MACHTLÜCKE (16 SW-REGIONEN)
# ============================================================
sw_meta = master[master["strukturwandelregion"] == "Ja"][["Kennziffer", "kreisname", "kreistyp"]].merge(
    zr, on="Kennziffer", how="left"
)

# Einkommens-Gap in Euro/Monat (Vollzeit) & Frauenanteil Stadtrat/Kreistag 2024
sw_meta["eink_gap_monat"] = (
    sw_meta["Medianeinkommen Frauen__2023"] - sw_meta["Medianeinkommen Männer__2023"]
)
sw_meta["eink_gap_jahr"] = sw_meta["eink_gap_monat"] * 12
sw_meta["frauen_rat"] = sw_meta["(SDG 5) Frauenanteil im Stadtrat bzw. Kreistag__2024"]

sw_meta = sw_meta.sort_values("eink_gap_monat", ascending=True).reset_index(drop=True)

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 6.5), sharey=True, gridspec_kw={"width_ratios": [1.2, 1.0]})
y_sw = np.arange(len(sw_meta))

# Links: Monatlicher & jährlicher Einkommens-Gap (Vollzeit)
bars1 = ax1.barh(y_sw, sw_meta["eink_gap_monat"], color=COL_SW, alpha=0.88, height=0.65)
ax1.axvline(sw_meta["eink_gap_monat"].median(), color="#111111", linestyle="--", linewidth=1.1,
            label=f"Median SW-Regionen: {sw_meta['eink_gap_monat'].median():.0f} €/Monat")

for i, r in sw_meta.iterrows():
    ax1.text(
        r["eink_gap_monat"] - 18, i,
        f"{r['eink_gap_monat']:.0f} € ({r['eink_gap_jahr']:,.0f} €/J.)".replace(",", "."),
        va="center", ha="right", fontsize=8, color="white", fontweight="bold"
    )

ax1.set_yticks(y_sw)
ax1.set_yticklabels(sw_meta["kreisname"], fontsize=9, fontweight="bold")
ax1.set_xlim(-1050, 0)
ax1.set_xlabel("Monatlicher Einkommens-Gap Vollzeit 2023 (Frauen − Männer in €)")
ax1.set_title("A) Der Preis der Arbeit: Vollzeit-Lohnlücke 2023")
ax1.grid(True, axis="x", linestyle=":", alpha=0.45)
ax1.legend(loc="lower left", fontsize=8.5)

# Rechts: Frauenanteil in den kommunalen Parlamenten (Kreistag / Stadtrat)
ax2.barh(y_sw, sw_meta["frauen_rat"], color=COL_FEM, alpha=0.88, height=0.65)
ax2.axvline(50, color="#111111", linestyle="--", linewidth=1.2, label="Parität (50 %)")
ax2.axvline(sw_meta["frauen_rat"].median(), color="#F1C40F", linestyle="-", linewidth=1.5,
            label=f"Median SW-Regionen: {sw_meta['frauen_rat'].median():.1f} %")

for i, r in sw_meta.iterrows():
    ax2.text(
        r["frauen_rat"] + 0.8, i,
        f"{r['frauen_rat']:.1f} %",
        va="center", ha="left", fontsize=8.5, color="#222222", fontweight="bold"
    )

ax2.set_xlim(0, 58)
ax2.set_xlabel("Frauenanteil im Stadtrat bzw. Kreistag 2024 (%)")
ax2.set_title("B) Wer entscheidet über Fördergelder & Kitas?")
ax2.grid(True, axis="x", linestyle=":", alpha=0.45)
ax2.legend(loc="lower right", fontsize=8.5)

fig.suptitle(
    "«Frauen zahlen den Preis, Männer entscheiden»: Lohnlücke & politische Unterrepräsentation in den 16 Strukturwandelregionen",
    fontsize=12.5, fontweight="bold", y=0.99
)
plt.tight_layout(rect=[0, 0, 1, 0.95])
abb8_path = OUT_DIR / "abb8_preis_und_machtluecke.png"
fig.savefig(abb8_path, dpi=300)
plt.close(fig)
print(f"Gespeichert: {abb8_path}")

# ============================================================
# ABBILDUNG 9 (FEMINISTISCH 5): MOBILITÄTS- & BLEIBEFALLE (QUADRANTEN)
# ============================================================
spalten_zr_abb9 = [
    "Teilzeitbeschäftige Frauen__2013",
    "Teilzeitbeschäftige Frauen__2023",
    "Ganztags-Betreuungsquote Vorschulkinder__2013",
    "Ganztags-Betreuungsquote Vorschulkinder__2023",
]
fehlende_spalten = [s for s in spalten_zr_abb9 if s not in zr.columns]
if fehlende_spalten:
    raise KeyError(f"Fehlende Spalten in zr für Abb. 9: {fehlende_spalten}")

mob = gaps[
    ["Kennziffer", "kreisname", "kreistyp", "strukturwandelregion", "Fortzugsrate-Gap Veränderung"]
].merge(
    zr[["Kennziffer"] + spalten_zr_abb9],
    on="Kennziffer",
    how="left",
)
mob["delta_tz_frauen"] = (
    mob["Teilzeitbeschäftige Frauen__2023"] - mob["Teilzeitbeschäftige Frauen__2013"]
)
mob["delta_ganztag"] = (
    mob["Ganztags-Betreuungsquote Vorschulkinder__2023"]
    - mob["Ganztags-Betreuungsquote Vorschulkinder__2013"]
)

# Ausreißer-Clip auf Y für bessere Lesbarkeit der Quadranten (mit Hinweis)
mob["y_plot"] = mob["Fortzugsrate-Gap Veränderung"].clip(-25, 12)

fig, ax = plt.subplots(figsize=(10.8, 6.8))

med_x = mob["delta_tz_frauen"].median()
med_y = mob["Fortzugsrate-Gap Veränderung"].median()

ax.axvline(med_x, color="#777777", linestyle="--", linewidth=1.0)
ax.axhline(med_y, color="#777777", linestyle="--", linewidth=1.0)

m_nein = mob[mob["strukturwandelregion"] == "Nein"]
m_ja = mob[mob["strukturwandelregion"] == "Ja"]

ax.scatter(
    m_nein["delta_tz_frauen"], m_nein["y_plot"],
    color=COL_NEIN, alpha=0.45, s=45, label="Übrige Kreise"
)
ax.scatter(
    m_ja["delta_tz_frauen"], m_ja["y_plot"],
    color=COL_SW, edgecolor="white", linewidth=0.7, s=85, zorder=4, label="Strukturwandelregionen (n=16)"
)

for _, r in m_ja.iterrows():
    ax.annotate(
        r["kreisname"],
        (r["delta_tz_frauen"], r["y_plot"]),
        xytext=(4, 3), textcoords="offset points",
        fontsize=7.8, color="#111111"
    )

# Quadranten-Labels
ax.text(0.98, 0.96, "PREKARISIERUNG BEI RELATIVEM FRAUEN-FORTZUG\n(Teilzeit ↑ & Fortzugs-Gap über Median)",
        transform=ax.transAxes, ha="right", va="top", fontsize=8, fontweight="bold", color=COL_WARN,
        bbox=dict(boxstyle="round,pad=0.3", facecolor="#FEF5E7", edgecolor=COL_WARN, alpha=0.85))
ax.text(0.98, 0.04, "«BLEIBEFALLE» / SORGE-ANKER\n(Teilzeit ↑↑, aber Fortzugs-Gap sinkt → Frauen bleiben gebunden)",
        transform=ax.transAxes, ha="right", va="bottom", fontsize=8, fontweight="bold", color=COL_FEM,
        bbox=dict(boxstyle="round,pad=0.3", facecolor="#F5EEF8", edgecolor=COL_FEM, alpha=0.85))

ax.set_xlabel("Veränderung der Frauen-Teilzeitquote 2013–2023 (Pp)")
ax.set_ylabel("Veränderung des Fortzugsrate-Gaps 2013–2023 (Pp, gekappt bei −25)")
ax.set_title(
    "«Gehen können vs. hängen bleiben»: Teilzeitdruck und räumliche Mobilität im Strukturwandel\n"
    "Viele Strukturwandelregionen liegen rechts der Medianlinie (überdurchschnittlicher Teilzeitanstieg bei Frauen)",
    pad=12
)
ax.grid(True, linestyle=":", alpha=0.4)
ax.legend(loc="upper left", frameon=True, fontsize=9)

plt.tight_layout()
abb9_path = OUT_DIR / "abb9_mobilitaets_bleibefalle.png"
fig.savefig(abb9_path, dpi=300)
plt.close(fig)
print(f"Gespeichert: {abb9_path}")

print("\nAlle 9 Abbildungen erfolgreich in figures/ gespeichert.")