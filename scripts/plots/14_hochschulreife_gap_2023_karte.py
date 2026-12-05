"""
scripts/plots/14_hochschulreife_gap_2023_karte.py

Bayernkarte des Abitur-Gender-Gaps 2023 (Frauen − Männer, Prozentpunkte)
Farbskala: Orange (Männer mehr) -> Grau (Gleichstand) -> Lila (Frauen mehr).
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
FARBE_SW_BOUNDARY = "#111114"
FARBE_SW_HALO = "#F1C40F"


def add_custom_legend(fig, limit, cmap, desc_left, desc_mid, desc_right):
    ax_leg = fig.add_axes([0.1, 0.02, 0.8, 0.12])
    ax_leg.set_xlim(0, 1)
    ax_leg.set_ylim(0, 1)
    ax_leg.axis("off")

    box = mpatches.FancyBboxPatch(
        (0.02, 0.05), 0.96, 0.9,
        boxstyle="round,pad=0.02,rounding_size=0.03",
        facecolor="#ffffff", edgecolor="#e5e7eb", linewidth=1.2
    )
    ax_leg.add_patch(box)

    ax_leg.text(0.05, 0.75, "Vorgeschlagene Farbskala", 
                fontsize=9.5, fontweight="bold", color="#18181b")

    n_steps = 7
    bar_x0, bar_w = 0.05, 0.90
    step_w = bar_w / n_steps
    for i in range(n_steps):
        rect = mpatches.Rectangle(
            (bar_x0 + i * step_w + 0.002, 0.45), step_w - 0.004, 0.16,
            facecolor=cmap(i), edgecolor="white", linewidth=0.5
        )
        ax_leg.add_patch(rect)

    ax_leg.text(0.05, 0.30, f"{-limit:.1f}", fontsize=9.5, fontweight="bold", color="#111114", ha="left")
    ax_leg.text(0.05 + bar_w/2, 0.30, "0", fontsize=9.5, fontweight="bold", color="#111114", ha="center")
    ax_leg.text(0.05 + bar_w, 0.30, f"+{limit:.1f}", fontsize=9.5, fontweight="bold", color="#111114", ha="right")

    ax_leg.text(0.05, 0.15, desc_left, fontsize=8.3, color="#71717a", ha="left")
    ax_leg.text(0.05 + bar_w/2, 0.15, desc_mid, fontsize=8.3, color="#71717a", ha="center")
    ax_leg.text(0.05 + bar_w, 0.15, desc_right, fontsize=8.3, color="#71717a", ha="right")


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

    # GLEICHE Palette wie Skript 13 (Orange -> Grau -> Lila)
    colors = ["#b35806", "#e08214", "#fdb863", "#d9d9d9", "#e7d4e8", "#af8dc3", "#762a83"]
    cmap = ListedColormap(colors)
    norm = BoundaryNorm(np.linspace(-limit, limit, 8), cmap.N)

    fig, ax = plt.subplots(figsize=(10.5, 11.5), facecolor="#ffffff")
    ax.set_position([0.02, 0.20, 0.96, 0.70])
    ax.set_facecolor("#f0f4f8")

    plot_df.plot(
        column=GAP_COL,
        cmap=cmap, norm=norm,
        edgecolor="#888888", linewidth=0.55,
        ax=ax,
        missing_kwds={"color": "#e5e7eb", "edgecolor": "#6b7280", "hatch": "////"},
    )

    sw_gdf = plot_df[plot_df["_is_sw"]]
    if not sw_gdf.empty:
        sw_gdf.boundary.plot(ax=ax, color=FARBE_SW_BOUNDARY, linewidth=2.1)
        sw_gdf.boundary.plot(ax=ax, color=FARBE_SW_HALO, linewidth=0.9, linestyle="--")

    ax.set_axis_off()

    ax.text(0.5, 1.06, "Gender-Gap bei der allgemeinen Hochschulreife in Bayern 2023",
            transform=ax.transAxes, ha="center", fontsize=12, fontweight="bold", color="#111114")
    ax.text(0.5, 1.02, "Frauen − Männer in Prozentpunkten · positive Werte = mehr Frauen mit Abitur",
            transform=ax.transAxes, ha="center", fontsize=9.5, color="#52525b")

    # WICHTIG: Links (Orange) = Männer, Rechts (Lila) = Frauen
    add_custom_legend(fig, limit, cmap, 
                      "Männer mehr Abitur", "Gleichstand", "Frauen mehr Abitur")

    fig.savefig(OUTPUT_FILE, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Gespeichert: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()