"""
scripts/plots/02_strukturwandel_karte.py

Erzeugt die Bayern-Karte zum Strukturwandel der Industrie (Veränderung des
Anteils des produzierenden Gewerbes 2013–2023 in Prozentpunkten).
Farbskala: Gold (geschrumpft) -> Grau (stabil) -> Lila (gewachsen).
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
MASTER_FINAL_FILE = PROCESSED_DIR / "inkar_bayern_2023_master_final.csv"
MASTER_VAL_FILE = PROCESSED_DIR / "inkar_bayern_2023_master_validiert.csv"
SW_FILE = PROCESSED_DIR / "strukturwandel_2013_2023.csv"
OUTPUT_FILE = FIGURES_DIR / "02_strukturwandel_karte.png"


def finde_delta_spalte(df: pd.DataFrame) -> str | None:
    kandidaten = [
        "Delta_WZ08-BF", "delta_wz08_bf", "delta_anteil_bf",
        "veraenderung_anteil_bf", "anteil_bf_diff",
        "delta_sekundaer", "veraenderung_sekundaer",
    ]
    for col in kandidaten:
        if col in df.columns:
            return col

    for col in df.columns:
        low = col.lower()
        if ("wz08" in low or "sekund" in low or "gewerbe" in low or "bf" in low) and (
            "delta" in low or "veränder" in low or "veraender" in low or "diff" in low or "2013" in low
        ):
            return col
    return None


def main() -> None:
    if not GEO_FILE.exists():
        raise FileNotFoundError(f"GeoJSON nicht gefunden: {GEO_FILE}")

    gdf = gpd.read_file(GEO_FILE)
    ags_col = next((c for c in ["Kennziffer", "AGS", "ags", "RS"] if c in gdf.columns), None)
    if ags_col is None:
        raise KeyError(f"Keine AGS-Spalte in {GEO_FILE.name}. Spalten: {list(gdf.columns)}")
    
    gdf = gdf.copy()
    gdf["_ags"] = gdf[ags_col].astype(str).str.zfill(5)

    if not SW_FILE.exists() and not MASTER_FINAL_FILE.exists() and not MASTER_VAL_FILE.exists():
        raise FileNotFoundError("Keine Strukturwandel-Datei gefunden.")

    frames = []
    for path in [SW_FILE, MASTER_FINAL_FILE, MASTER_VAL_FILE]:
        if path.exists():
            tmp = pd.read_csv(path, sep=";", dtype={"Kennziffer": str, "AGS": str})
            key = next((c for c in ["Kennziffer", "AGS", "ags", "RS"] if c in tmp.columns), tmp.columns[0])
            tmp["_ags"] = tmp[key].astype(str).str.zfill(5)
            frames.append(tmp)

    merged_df = frames[0]
    for extra in frames[1:]:
        overlap = [c for c in extra.columns if c in merged_df.columns and c != "_ags"]
        merged_df = merged_df.merge(extra.drop(columns=overlap), on="_ags", how="left")

    delta_col = finde_delta_spalte(merged_df)
    if delta_col is None:
        raise KeyError(f"Keine Spalte für die Veränderung des Anteils gefunden. Spalten: {list(merged_df.columns)}")

    merged_df["_delta"] = pd.to_numeric(merged_df[delta_col], errors="coerce")
    plot_gdf = gdf.merge(merged_df[["_ags", "_delta"]].drop_duplicates("_ags"), on="_ags", how="left")

    vals = plot_gdf["_delta"].dropna()
    if vals.empty:
        raise ValueError(f"Keine numerischen Werte in Spalte '{delta_col}'.")

    # Symmetrische Skala um 0
    vmax = float(np.nanpercentile(np.abs(vals), 98))
    vmax = max(vmax, 1.0)
    vmin = -vmax
    print(f"Symmetrische Skala: {vmin:.2f} bis +{vmax:.2f}, n={len(vals)}")

    # 7-stufige Palette der Präsentation (Gold -> Grau -> Lila)
    colors = STIL.DIVERGENT
    cmap = ListedColormap(colors)
    norm = BoundaryNorm(np.linspace(vmin, vmax, 8), cmap.N)

    fig = plt.figure(figsize=(10.5, 11.2), facecolor=STIL.BG)
    gs = fig.add_gridspec(2, 1, height_ratios=[4.6, 1.15], hspace=0.14)

    # --- Karte
    ax_map = fig.add_subplot(gs[0])
    ax_map.set_facecolor(STIL.BG)

    plot_gdf.plot(
        column="_delta", cmap=cmap, norm=norm,
        edgecolor=STIL.KARTE_RAND, linewidth=0.55, # Graue Ränder
        ax=ax_map,
        missing_kwds={"color": STIL.KARTE_LEER, "edgecolor": STIL.MUTED, "hatch": "////"},
    )
    ax_map.set_axis_off()

    # Titel
    ax_map.text(0.0, 1.06, "Strukturwandel: Produzierendes Gewerbe und Bau", transform=ax_map.transAxes,
                fontfamily=STIL.TITEL, fontsize=20, fontweight="bold", color=STIL.INK)
    ax_map.text(0.0, 1.015, "Veränderung des Anteils an allen Beschäftigten (WZ08 B–F), 2013–2023, in Prozentpunkten",
                transform=ax_map.transAxes, fontsize=10.2, color=STIL.MUTED)

    # --- Legende
    ax_leg = fig.add_subplot(gs[1])
    ax_leg.set_facecolor(STIL.BG)
    ax_leg.set_xlim(0, 1)
    ax_leg.set_ylim(0, 1)
    ax_leg.axis("off")

    box = mpatches.FancyBboxPatch(
        (0.02, 0.08), 0.96, 0.84,
        boxstyle="round,pad=0.02,rounding_size=0.03",
        facecolor=STIL.BG, edgecolor=STIL.BG, linewidth=1.2,
    )
    ax_leg.add_patch(box)

    ax_leg.text(0.05, 0.74, f"Veränderung in Prozentpunkten (gekappt bei ±{vmax:.1f}, 98. Perzentil) · schraffiert: Geheimhaltung".replace(".", ",", 1),
                transform=ax_leg.transAxes, fontsize=9.5, fontweight="bold", color=STIL.INK)

    n_steps = 7
    bar_x0, bar_w = 0.05, 0.90
    step_w = bar_w / n_steps
    for i in range(n_steps):
        rect = mpatches.FancyBboxPatch(
            (bar_x0 + i * step_w + 0.002, 0.46),
            step_w - 0.004, 0.16,
            boxstyle="round,pad=0.0,rounding_size=0.015",
            facecolor=cmap(i), edgecolor="none",
            transform=ax_leg.transAxes,
        )
        ax_leg.add_patch(rect)

    ax_leg.text(0.05, 0.31, f"−{vmax:.1f}".replace(".", ","), transform=ax_leg.transAxes, fontsize=9.5, fontweight="bold", color=STIL.INK, ha="left")
    ax_leg.text(0.05, 0.17, "Anteil gesunken", transform=ax_leg.transAxes, fontsize=8.3, color=STIL.MUTED, ha="left")

    ax_leg.text(0.50, 0.31, "0", transform=ax_leg.transAxes, fontsize=9.5, fontweight="bold", color=STIL.INK, ha="center")
    ax_leg.text(0.50, 0.17, "Stabil", transform=ax_leg.transAxes, fontsize=8.3, color=STIL.MUTED, ha="center")

    ax_leg.text(0.95, 0.31, f"+{vmax:.1f}".replace(".", ","), transform=ax_leg.transAxes, fontsize=9.5, fontweight="bold", color=STIL.INK, ha="right")
    ax_leg.text(0.95, 0.17, "Anteil gestiegen", transform=ax_leg.transAxes, fontsize=8.3, color=STIL.MUTED, ha="right")

    fig.savefig(OUTPUT_FILE, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Gespeichert: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()