"""
scripts/plots/14_hochschulreife_gap_2023_karte.py

Bayernkarte des Abitur-Gender-Gaps 2023 (Frauen − Männer, Prozentpunkte)
Farbskala: Gold (Männer mehr) -> Grau (Gleichstand) -> Lila (Frauen mehr).
"""
import sys
from pathlib import Path

import geopandas as gpd
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import BoundaryNorm, ListedColormap

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = PROJECT_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

PLOTS_DIR = Path(__file__).resolve().parent
if str(PLOTS_DIR) not in sys.path:
    sys.path.insert(0, str(PLOTS_DIR))
import praesentation_stil as STIL

STIL.aktivieren()

try:
    import config as CFG
    PROCESSED_DIR = Path(getattr(CFG, "PROCESSED_DIR", PROJECT_ROOT / "data" / "processed"))
    FIGURES_DIR = Path(getattr(CFG, "FIGURES_DIR", PROJECT_ROOT / "figures"))
except Exception:
    PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
    FIGURES_DIR = PROJECT_ROOT / "figures"

FIGURES_DIR.mkdir(parents=True, exist_ok=True)

GEO_FILE = PROCESSED_DIR / "bayern_kreise_2023.geojson"
GAPS_FILE = PROCESSED_DIR / "analyse_gaps_kreise.csv"
MASTER_FILE = PROCESSED_DIR / "inkar_bayern_2023_master_final.csv"
OUTPUT_FILE = FIGURES_DIR / "14_hochschulreife_gap_2023_karte.png"

GAP_COL = "gap_Schulabgänger mit allgemeiner Hochschulreife"
FARBE_SW_BOUNDARY = STIL.INK


def add_custom_legend(fig, limit, cmap, desc_left, desc_mid, desc_right):
    ax_leg = fig.add_axes([0.1, 0.02, 0.8, 0.12])
    ax_leg.set_xlim(0, 1)
    ax_leg.set_ylim(0, 1)
    ax_leg.axis("off")

    box = mpatches.FancyBboxPatch(
        (0.02, 0.05), 0.96, 0.9,
        boxstyle="round,pad=0.02,rounding_size=0.03",
        facecolor=STIL.BG, edgecolor=STIL.BG, linewidth=1.2
    )
    ax_leg.add_patch(box)

    ax_leg.text(0.05, 0.75, "Frauen − Männer, Prozentpunkte (Enden gekappt) · dunkel umrandet: Strukturwandelregionen · schraffiert: kein Wert", 
                fontsize=9.5, fontweight="bold", color=STIL.INK)

    n_steps = 7
    bar_x0, bar_w = 0.05, 0.90
    step_w = bar_w / n_steps
    for i in range(n_steps):
        rect = mpatches.Rectangle(
            (bar_x0 + i * step_w + 0.002, 0.45), step_w - 0.004, 0.16,
            facecolor=cmap(i), edgecolor=STIL.BG, linewidth=0.5
        )
        ax_leg.add_patch(rect)

    ax_leg.text(0.05, 0.30, f"−{limit:.1f}".replace(".", ","), fontsize=9.5, fontweight="bold", color=STIL.INK, ha="left")
    ax_leg.text(0.05 + bar_w/2, 0.30, "0", fontsize=9.5, fontweight="bold", color=STIL.INK, ha="center")
    ax_leg.text(0.05 + bar_w, 0.30, f"+{limit:.1f}".replace(".", ","), fontsize=9.5, fontweight="bold", color=STIL.INK, ha="right")

    ax_leg.text(0.05, 0.15, desc_left, fontsize=8.3, color=STIL.MUTED, ha="left")
    ax_leg.text(0.05 + bar_w/2, 0.15, desc_mid, fontsize=8.3, color=STIL.MUTED, ha="center")
    ax_leg.text(0.05 + bar_w, 0.15, desc_right, fontsize=8.3, color=STIL.MUTED, ha="right")


def main() -> None:
    if not GEO_FILE.exists():
        raise FileNotFoundError(f"GeoJSON nicht gefunden: {GEO_FILE}")
    if not GAPS_FILE.exists():
        raise FileNotFoundError(f"Gap-Datei nicht gefunden: {GAPS_FILE}")

    gdf = gpd.read_file(GEO_FILE)
    ags_col = next((c for c in ["Kennziffer", "AGS", "ags", "RS"] if c in gdf.columns), None)
    gdf = gdf.copy()
    gdf["_ags"] = gdf[ags_col or "Kennziffer"].astype(str).str.zfill(5)

    gaps = pd.read_csv(GAPS_FILE, sep=";", dtype={"Kennziffer": str})
    gaps["Kennziffer"] = gaps["Kennziffer"].str.zfill(5)

    if GAP_COL not in gaps.columns:
        raise KeyError(f"Spalte '{GAP_COL}' fehlt.")

    plot_df = gdf.merge(
        gaps[["Kennziffer", GAP_COL]].rename(columns={"Kennziffer": "_ags"}),
        on="_ags", how="left",
    )

    plot_df["_is_sw"] = False
    if MASTER_FILE.exists():
        master = pd.read_csv(MASTER_FILE, sep=";", dtype={"Kennziffer": str})
        master["Kennziffer"] = master["Kennziffer"].str.zfill(5)
        sw_col = next((c for c in ["strukturwandelregion", "sw_region"] if c in master.columns), None)
        if sw_col is not None:
            sw_renamed = master[["Kennziffer", sw_col]].rename(columns={"Kennziffer": "_ags"})
            plot_df = plot_df.merge(sw_renamed, on="_ags", how="left")
            plot_df["_is_sw"] = (
                plot_df[sw_col].astype(str).str.strip().str.lower()
                .isin({"ja", "yes", "true", "1", "strukturwandel", "strukturwandelregion"})
            )

    vals = pd.to_numeric(plot_df[GAP_COL], errors="coerce").dropna()
    if vals.empty:
        raise ValueError(f"Keine gültigen Werte in {GAP_COL}.")
    
    vmin = float(np.nanpercentile(vals, 2))
    vmax = float(np.nanpercentile(vals, 98))
    limit = max(abs(vmin), abs(vmax), 1.0)
    print(f"Symmetrische Skala: {-limit:.2f} bis +{limit:.2f}, n={len(vals)}")

    # GLEICHE Palette wie Skript 13 (Gold -> Grau -> Lila)
    colors = STIL.DIVERGENT
    cmap = ListedColormap(colors)
    norm = BoundaryNorm(np.linspace(-limit, limit, 8), cmap.N)

    fig, ax = plt.subplots(figsize=(10.5, 11.5), facecolor=STIL.BG)
    ax.set_position([0.02, 0.20, 0.96, 0.70])
    ax.set_facecolor(STIL.BG)

    plot_df.plot(
        column=GAP_COL,
        cmap=cmap, norm=norm,
        edgecolor=STIL.KARTE_RAND, linewidth=0.55,
        ax=ax,
        missing_kwds={"color": STIL.KARTE_LEER, "edgecolor": STIL.MUTED, "hatch": "////"},
    )

    sw_gdf = plot_df[plot_df["_is_sw"]]
    if not sw_gdf.empty:
        sw_gdf.boundary.plot(ax=ax, color=FARBE_SW_BOUNDARY, linewidth=2.1)

    ax.set_axis_off()

    ax.text(0.0, 1.06, "Gender-Gap bei der allgemeinen Hochschulreife in Bayern 2023",
            transform=ax.transAxes, ha="left", fontfamily=STIL.TITEL, fontsize=17, fontweight="bold", color=STIL.INK)
    ax.text(0.0, 1.02, "Frauen − Männer in Prozentpunkten · positive Werte = mehr Frauen mit Abitur",
            transform=ax.transAxes, ha="left", fontsize=10.5, color=STIL.MUTED)

    # WICHTIG: Links (Gold) = Männer, Rechts (Lila) = Frauen
    add_custom_legend(fig, limit, cmap, 
                      "Männer mehr Abitur", "Gleichstand", "Frauen mehr Abitur")

    fig.savefig(OUTPUT_FILE, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Gespeichert: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()