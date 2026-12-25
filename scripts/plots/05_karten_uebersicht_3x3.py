"""
scripts/plots/05_karten_uebersicht_3x1.py

Erzeugt drei separate 3x1-Bilder (untereinander), jeweils für ein Thema:
  A) 05a_fortzugsrate_3x1.png
  B) 05b_abitur_3x1.png
  C) 05c_veraenderung_3x1.png

Jedes Bild zeigt das Thema als: 1. Choropleth, 2. Tile-Grid, 3. Vektor-Fokus.
"""
import sys
from pathlib import Path

import geopandas as gpd
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, Normalize, TwoSlopeNorm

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
GAPS_23_FILE = PROCESSED_DIR / "analyse_gaps_kreise.csv"
GAPS_ZR_FILE = PROCESSED_DIR / "gaps_zeitreihe_kreise.csv"

PURPLE_DARK = STIL.DIVERGENT[6]   # positiv / hohe Werte
PURPLE_LIGHT = STIL.LINIE
GOLD_DARK = STIL.DIVERGENT[0]     # negativ
INK = STIL.INK

def finde_spalte(df: pd.DataFrame, kandidaten: list[str], fallback_fn) -> str | None:
    for col in kandidaten:
        if col in df.columns:
            return col
    for col in df.columns:
        if fallback_fn(col.lower()):
            return col
    return None

def make_div_cmap(neg_hex: str, pos_hex: str) -> LinearSegmentedColormap:
    return LinearSegmentedColormap.from_list("custom_div", [neg_hex, *STIL.DIVERGENT[1:6], pos_hex], N=256)

def make_seq_cmap(light_hex: str, dark_hex: str) -> LinearSegmentedColormap:
    return LinearSegmentedColormap.from_list("custom_seq", [light_hex, STIL.FLIEDER, dark_hex], N=256)

def div_color(val: float, vmin: float, vmax: float, cmap: LinearSegmentedColormap) -> str | None:
    if pd.isna(val): return None
    if val <= 0: pos = float(np.clip((val - vmin) / (0.0 - vmin) * 0.5, 0.0, 0.5))
    else: pos = float(np.clip(0.5 + (val / vmax) * 0.5, 0.5, 1.0))
    rgba = cmap(pos)
    return "#{:02x}{:02x}{:02x}".format(int(rgba[0] * 255), int(rgba[1] * 255), int(rgba[2] * 255))

def seq_color(val: float, vmin: float, vmax: float, cmap: LinearSegmentedColormap) -> str | None:
    if pd.isna(val): return None
    pos = float(np.clip((val - vmin) / max(vmax - vmin, 1e-9), 0.0, 1.0))
    rgba = cmap(pos)
    return "#{:02x}{:02x}{:02x}".format(int(rgba[0] * 255), int(rgba[1] * 255), int(rgba[2] * 255))

def berechne_skalen(series: pd.Series, mode: str) -> tuple[float, float]:
    vals = pd.to_numeric(series, errors="coerce").dropna()
    if vals.empty: return (-1.0, 1.0) if mode == "div" else (0.0, 1.0)
    if mode == "div":
        vmin = float(np.nanpercentile(vals, 2)); vmax = float(np.nanpercentile(vals, 98))
        return min(vmin, -1.0), max(vmax, 1.0)
    else:
        return 0.0, max(float(np.nanpercentile(vals, 98)), 1.0)

# Kfz-Kennzeichen als eindeutige Kürzel. "-S" = kreisfreie Stadt, wenn Stadt und
# Landkreis dasselbe Kennzeichen haben (z. B. RO-S = Rosenheim Stadt, RO = Landkreis).
KFZ = {
    "09161": "IN", "09162": "M-S", "09163": "RO-S", "09171": "AÖ", "09172": "BGL", "09173": "TÖL",
    "09174": "DAH", "09175": "EBE", "09176": "EI", "09177": "ED", "09178": "FS", "09179": "FFB",
    "09180": "GAP", "09181": "LL", "09182": "MB", "09183": "MÜ", "09184": "M", "09185": "ND",
    "09186": "PAF", "09187": "RO", "09188": "STA", "09189": "TS", "09190": "WM", "09261": "LA-S",
    "09262": "PA-S", "09263": "SR-S", "09271": "DEG", "09272": "FRG", "09273": "KEH", "09274": "LA",
    "09275": "PA", "09276": "REG", "09277": "PAN", "09278": "SR", "09279": "DGF", "09361": "AM",
    "09362": "R-S", "09363": "WEN", "09371": "AS", "09372": "CHA", "09373": "NM", "09374": "NEW",
    "09375": "R", "09376": "SAD", "09377": "TIR", "09461": "BA-S", "09462": "BT-S", "09463": "CO-S",
    "09464": "HO-S", "09471": "BA", "09472": "BT", "09473": "CO", "09474": "FO", "09475": "HO",
    "09476": "KC", "09477": "KU", "09478": "LIF", "09479": "WUN", "09561": "AN-S", "09562": "ER",
    "09563": "FÜ-S", "09564": "N", "09565": "SC", "09571": "AN", "09572": "ERH", "09573": "FÜ",
    "09574": "LAU", "09575": "NEA", "09576": "RH", "09577": "WUG", "09661": "AB-S", "09662": "SW-S",
    "09663": "WÜ-S", "09671": "AB", "09672": "KG", "09673": "NES", "09674": "HAS", "09675": "KT",
    "09676": "MIL", "09677": "MSP", "09678": "SW", "09679": "WÜ", "09761": "A-S", "09762": "KF",
    "09763": "KE", "09764": "MM", "09771": "AIC", "09772": "A", "09773": "DLG", "09774": "GZ",
    "09775": "NU", "09776": "LI", "09777": "OAL", "09778": "MN", "09779": "DON", "09780": "OA",
}

def add_skala(fig, ax, cmap, mode: str, vmin: float, vmax: float, label: str) -> None:
    """Farbskala unter der Karte, mit derselben Normierung wie div_color/seq_color."""
    if mode == "div":
        norm = TwoSlopeNorm(vmin=vmin, vcenter=0.0, vmax=vmax)
        ticks = [vmin, vmin / 2, 0.0, vmax / 2, vmax]
    else:
        norm = Normalize(vmin=vmin, vmax=vmax)
        ticks = list(np.linspace(vmin, vmax, 4))
    sm = plt.cm.ScalarMappable(norm=norm, cmap=cmap)
    cbar = fig.colorbar(sm, ax=ax, orientation="horizontal", fraction=0.045, pad=0.02, shrink=0.75)
    cbar.set_ticks(ticks)
    labels = ["0" if abs(t) < 1e-9 else f"{t:+.1f}".replace("-", "−").replace(".", ",") for t in ticks]
    if mode == "seq":
        labels[0] = "≤ 0"
    cbar.set_ticklabels(labels)
    cbar.ax.minorticks_off()
    cbar.ax.tick_params(labelsize=8.5)
    cbar.outline.set_visible(False)
    cbar.set_label(label, fontsize=8.5, color=STIL.MUTED)


def draw_choropleth(ax, gdf, col, mode, vmin, vmax, cmap):
    ax.set_facecolor(STIL.BG)
    for _, row in gdf.iterrows():
        val = row[col]
        fc = div_color(val, vmin, vmax, cmap) if mode == "div" else seq_color(val, vmin, vmax, cmap)
        if fc is None:
            gpd.GeoSeries([row.geometry]).plot(ax=ax, facecolor=STIL.KARTE_LEER, edgecolor=STIL.MUTED, linewidth=0.5, hatch="////")
        else:
            gpd.GeoSeries([row.geometry]).plot(ax=ax, facecolor=fc, edgecolor=STIL.KARTE_RAND, linewidth=0.35)
    sw_gdf = gdf[gdf["_is_sw"]]
    if not sw_gdf.empty: sw_gdf.boundary.plot(ax=ax, color=INK, linewidth=1.6)
    ax.set_axis_off()

def draw_tile_grid(ax, gdf, col, mode, vmin, vmax, cmap):
    ax.set_facecolor(STIL.BG)
    centroids = gdf.geometry.representative_point()
    coords = pd.DataFrame({"idx": gdf.index, "x": centroids.x, "y": centroids.y})
    n_kreise = len(coords); ncols = 11; nrows = int(np.ceil(n_kreise / ncols))
    coords = coords.sort_values(by=["y", "x"], ascending=[False, True]).reset_index(drop=True)
    grid = np.full((nrows, ncols), -1, dtype=int)
    x_min, x_max = coords["x"].min(), coords["x"].max()
    x_bins = np.linspace(x_min - 1e-6, x_max + 1e-6, ncols + 1)
    coords["col_bucket"] = np.clip(np.digitize(coords["x"], x_bins) - 1, 0, ncols - 1)
    for _, r in coords.iterrows():
        c0 = int(r["col_bucket"])
        placed = False
        for radius in range(ncols):
            for dc in [0, -1, 1, -2, 2, -3, 3, -4, 4]:
                c = c0 + dc
                if 0 <= c < ncols:
                    for row_i in range(nrows):
                        if grid[row_i, c] == -1:
                            grid[row_i, c] = int(r["idx"]); placed = True; break
                if placed: break
            if placed: break
    for row_i in range(nrows):
        for col_i in range(ncols):
            g_idx = grid[row_i, col_i]
            x_left = col_i; y_bot = nrows - 1 - row_i
            if g_idx == -1:
                ax.add_patch(mpatches.Rectangle((x_left + 0.05, y_bot + 0.05), 0.90, 0.90, facecolor="#EFE8F6", edgecolor="none"))
                continue
            row = gdf.loc[g_idx]; val = row[col]
            fc = div_color(val, vmin, vmax, cmap) if mode == "div" else seq_color(val, vmin, vmax, cmap)
            is_sw = bool(row["_is_sw"])
            edge_col = INK if is_sw else STIL.BG; edge_w = 1.6 if is_sw else 0.6
            if fc is None:
                rect = mpatches.Rectangle((x_left + 0.04, y_bot + 0.04), 0.92, 0.92, facecolor=STIL.KARTE_LEER, edgecolor=STIL.MUTED, linewidth=0.9, hatch="////")
            else:
                rect = mpatches.Rectangle((x_left + 0.04, y_bot + 0.04), 0.92, 0.92, facecolor=fc, edgecolor=edge_col, linewidth=edge_w)
            ax.add_patch(rect)
            abbr = str(row["_kuerzel"])[:5]
            txt_col = STIL.textfarbe(fc) if fc is not None else INK
            ax.text(x_left + 0.50, y_bot + 0.50, abbr, ha="center", va="center", fontsize=5.2, fontweight="bold" if is_sw else "normal", color=txt_col)
    ax.set_xlim(0, ncols); ax.set_ylim(0, nrows); ax.set_aspect("equal"); ax.set_axis_off()

def draw_vector_focus(ax, gdf, col, mode, arrow_len):
    ax.set_facecolor(STIL.BG)
    gdf.plot(ax=ax, facecolor=STIL.DIVERGENT[3], edgecolor=STIL.BG, linewidth=0.45)
    sw_gdf = gdf[gdf["_is_sw"]].copy()
    if not sw_gdf.empty:
        sw_gdf.plot(ax=ax, facecolor=STIL.DIVERGENT[4], edgecolor=INK, linewidth=1.2)
        for _, row in sw_gdf.iterrows():
            val = row[col]
            if pd.isna(val): continue
            pt = row.geometry.representative_point()
            if mode == "seq":
                ax.annotate("", xy=(pt.x, pt.y + arrow_len), xytext=(pt.x, pt.y - arrow_len), arrowprops=dict(arrowstyle="->", color=INK, lw=1.6))
            else:
                if val < 0:
                    ax.annotate("", xy=(pt.x, pt.y - arrow_len), xytext=(pt.x, pt.y + arrow_len), arrowprops=dict(arrowstyle="->", color=GOLD_DARK, lw=1.6))
                else:
                    ax.annotate("", xy=(pt.x, pt.y + arrow_len), xytext=(pt.x, pt.y - arrow_len), arrowprops=dict(arrowstyle="->", color=PURPLE_DARK, lw=1.5))
    ax.set_axis_off()

def main() -> None:
    if not GEO_FILE.exists(): raise FileNotFoundError(f"GeoJSON fehlt: {GEO_FILE}")
    gdf = gpd.read_file(GEO_FILE)
    ags_col = next((c for c in ["Kennziffer", "AGS", "ags", "RS"] if c in gdf.columns), None)
    name_col = next((c for c in ["kreisname", "GEN", "name", "Kreisname"] if c in gdf.columns), None)
    gdf = gdf.copy()
    gdf["_ags"] = gdf[ags_col].astype(str).str.zfill(5)
    gdf["_name"] = gdf[name_col].astype(str) if name_col else gdf["_ags"]

    frames = []
    for path in [MASTER_FINAL_FILE, MASTER_VAL_FILE, GAPS_23_FILE, GAPS_ZR_FILE]:
        if path.exists():
            tmp = pd.read_csv(path, sep=";", dtype={"Kennziffer": str, "AGS": str})
            key = next((c for c in ["Kennziffer", "AGS", "ags", "RS"] if c in tmp.columns), tmp.columns[0])
            tmp["_ags"] = tmp[key].astype(str).str.zfill(5)
            frames.append(tmp)

    merged = frames[0]
    for extra in frames[1:]:
        overlap = [c for c in extra.columns if c in merged.columns and c != "_ags"]
        merged = merged.merge(extra.drop(columns=overlap), on="_ags", how="left")

    col_fortzug = finde_spalte(merged, ["gap_Fortzugsrate"], lambda l: "fortzug" in l and "gap" in l and "2013" not in l and "veränder" not in l and "veraender" not in l)
    col_abi = finde_spalte(merged, ["gap_Schulabgänger mit allgemeiner Hochschulreife"], lambda l: "hochschul" in l or "abitur" in l)
    col_ver = finde_spalte(merged, ["Fortzugsrate-Gap Veränderung"], lambda l: "fortzug" in l and "gap" in l and ("veränder" in l or "veraender" in l or "delta" in l))

    merged["_fortzug"] = pd.to_numeric(merged[col_fortzug], errors="coerce")
    merged["_abi"] = pd.to_numeric(merged[col_abi], errors="coerce")
    merged["_ver"] = pd.to_numeric(merged[col_ver], errors="coerce") if col_ver else np.nan

    sw_col = next((c for c in ["strukturwandelregion", "sw_region"] if c in merged.columns), None)
    merged["_is_sw"] = merged[sw_col].astype(str).str.strip().str.lower().isin({"ja", "yes", "true", "1"}) if sw_col else False

    plot_gdf = gdf.merge(merged[["_ags", "_fortzug", "_abi", "_ver", "_is_sw"]].drop_duplicates("_ags"), on="_ags", how="left")
    plot_gdf["_is_sw"] = plot_gdf["_is_sw"].fillna(False)
    plot_gdf["_kuerzel"] = plot_gdf["_ags"].map(KFZ).fillna(plot_gdf["_ags"])

    vmin_f, vmax_f = berechne_skalen(plot_gdf["_fortzug"], "div")
    vmin_a, vmax_a = berechne_skalen(plot_gdf["_abi"], "seq")
    vmin_v, vmax_v = berechne_skalen(plot_gdf["_ver"], "div")

    xmin, ymin, xmax, ymax = gdf.total_bounds
    arrow_len = float((xmax - xmin) * 0.008)

    cmap_div = make_div_cmap(GOLD_DARK, PURPLE_DARK)
    cmap_seq = make_seq_cmap(PURPLE_LIGHT, PURPLE_DARK)

    # -------------------------------------------------------------
    # Bild A: Fortzugsrate-Gap 2023 (3x1)
    # -------------------------------------------------------------
    fig, axes = plt.subplots(3, 1, figsize=(6.5, 18), facecolor=STIL.BG)
    
    draw_choropleth(axes[0], plot_gdf, "_fortzug", "div", vmin_f, vmax_f, cmap_div)
    axes[0].set_title("1A. Choroplethe: Fortzugsrate-Gap 2023", fontfamily=STIL.TITEL, fontsize=13, fontweight="bold", loc="left")
    
    add_skala(fig, axes[0], cmap_div, "div", vmin_f, vmax_f, "Frauen − Männer, je 1.000 Ew. (Enden gekappt) · dunkel umrandet: Strukturwandelregionen")

    draw_tile_grid(axes[1], plot_gdf, "_fortzug", "div", vmin_f, vmax_f, cmap_div)
    axes[1].set_title("2A. Tile-Grid: Fortzugsrate-Gap 2023", fontfamily=STIL.TITEL, fontsize=13, fontweight="bold", loc="left")
    
    draw_vector_focus(axes[2], plot_gdf, "_fortzug", "div", arrow_len)
    axes[2].set_title("3A. Vektor-Fokus: Fortzugsrate-Gap 2023", fontfamily=STIL.TITEL, fontsize=13, fontweight="bold", loc="left")
    
    plt.tight_layout(h_pad=3.0)
    fig.savefig(FIGURES_DIR / "05a_fortzugsrate_3x1.png", dpi=250, bbox_inches="tight")
    plt.close(fig)

    # -------------------------------------------------------------
    # Bild B: Abitur-Gap 2023 (3x1)
    # -------------------------------------------------------------
    fig, axes = plt.subplots(3, 1, figsize=(6.5, 18), facecolor=STIL.BG)
    
    draw_choropleth(axes[0], plot_gdf, "_abi", "seq", vmin_a, vmax_a, cmap_seq)
    axes[0].set_title("1B. Choroplethe: Abitur-Gap 2023", fontfamily=STIL.TITEL, fontsize=13, fontweight="bold", loc="left")
    
    add_skala(fig, axes[0], cmap_seq, "seq", vmin_a, vmax_a, "Frauen − Männer, Prozentpunkte (oberes Ende gekappt) · dunkel umrandet: Strukturwandelregionen")

    draw_tile_grid(axes[1], plot_gdf, "_abi", "seq", vmin_a, vmax_a, cmap_seq)
    axes[1].set_title("2B. Tile-Grid: Abitur-Gap 2023", fontfamily=STIL.TITEL, fontsize=13, fontweight="bold", loc="left")
    
    draw_vector_focus(axes[2], plot_gdf, "_abi", "seq", arrow_len)
    axes[2].set_title("3B. Vektor-Fokus: Abitur-Gap 2023", fontfamily=STIL.TITEL, fontsize=13, fontweight="bold", loc="left")
    
    plt.tight_layout(h_pad=3.0)
    fig.savefig(FIGURES_DIR / "05b_abitur_3x1.png", dpi=250, bbox_inches="tight")
    plt.close(fig)

    # -------------------------------------------------------------
    # Bild C: Veränderung 2013-2023 (3x1)
    # -------------------------------------------------------------
    fig, axes = plt.subplots(3, 1, figsize=(6.5, 18), facecolor=STIL.BG)
    
    draw_choropleth(axes[0], plot_gdf, "_ver", "div", vmin_v, vmax_v, cmap_div)
    axes[0].set_title("1C. Choroplethe: Veränderung 2013–2023", fontfamily=STIL.TITEL, fontsize=13, fontweight="bold", loc="left")
    
    add_skala(fig, axes[0], cmap_div, "div", vmin_v, vmax_v, "Veränderung des Fortzugs-Gaps, je 1.000 Ew. (Enden gekappt) · dunkel umrandet: Strukturwandelregionen")

    draw_tile_grid(axes[1], plot_gdf, "_ver", "div", vmin_v, vmax_v, cmap_div)
    axes[1].set_title("2C. Tile-Grid: Veränderung 2013–2023", fontfamily=STIL.TITEL, fontsize=13, fontweight="bold", loc="left")
    
    draw_vector_focus(axes[2], plot_gdf, "_ver", "div", arrow_len)
    axes[2].set_title("3C. Vektor-Fokus: Veränderung 2013–2023", fontfamily=STIL.TITEL, fontsize=13, fontweight="bold", loc="left")
    
    plt.tight_layout(h_pad=3.0)
    fig.savefig(FIGURES_DIR / "05c_veraenderung_3x1.png", dpi=250, bbox_inches="tight")
    plt.close(fig)

    print("Gespeichert:")
    print(f"  {FIGURES_DIR / '05a_fortzugsrate_3x1.png'}")
    print(f"  {FIGURES_DIR / '05b_abitur_3x1.png'}")
    print(f"  {FIGURES_DIR / '05c_veraenderung_3x1.png'}")

if __name__ == "__main__":
    main()