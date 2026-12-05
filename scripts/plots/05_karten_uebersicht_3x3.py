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
from matplotlib.colors import LinearSegmentedColormap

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
MASTER_FINAL_FILE = PROCESSED_DIR / "inkar_bayern_2023_master_final.csv"
MASTER_VAL_FILE = PROCESSED_DIR / "inkar_bayern_2023_master_validiert.csv"
GAPS_23_FILE = PROCESSED_DIR / "analyse_gaps_kreise.csv"
GAPS_ZR_FILE = PROCESSED_DIR / "gaps_zeitreihe_kreise.csv"

PURPLE_DARK = "#581c6b"
PURPLE_MID = "#8e5bb0"
PURPLE_LIGHT = "#f3eef7"
GREY_POS = "#4b5563"
INK = "#111114"

def finde_spalte(df: pd.DataFrame, kandidaten: list[str], fallback_fn) -> str | None:
    for col in kandidaten:
        if col in df.columns:
            return col
    for col in df.columns:
        if fallback_fn(col.lower()):
            return col
    return None

def make_div_cmap(neg_hex: str, pos_hex: str) -> LinearSegmentedColormap:
    return LinearSegmentedColormap.from_list("custom_div", [neg_hex, "#f7f6f9", pos_hex], N=256)

def make_seq_cmap(light_hex: str, dark_hex: str) -> LinearSegmentedColormap:
    return LinearSegmentedColormap.from_list("custom_seq", [light_hex, "#c9b3d9", dark_hex], N=256)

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

def kuerzel(s: str) -> str:
    s = str(s).replace(",", "").strip()
    if len(s) <= 5: return s.upper()
    parts = s.split()
    if len(parts) >= 2: return "".join(w[0].upper() for w in parts[:2])
    return s[:3].upper()

def draw_choropleth(ax, gdf, col, mode, vmin, vmax, cmap):
    ax.set_facecolor("#ffffff")
    for _, row in gdf.iterrows():
        val = row[col]
        fc = div_color(val, vmin, vmax, cmap) if mode == "div" else seq_color(val, vmin, vmax, cmap)
        if fc is None:
            gpd.GeoSeries([row.geometry]).plot(ax=ax, facecolor="#ffffff", edgecolor="#6b7280", linewidth=0.5, hatch="////")
        else:
            gpd.GeoSeries([row.geometry]).plot(ax=ax, facecolor=fc, edgecolor="#9ca3af", linewidth=0.35)
    sw_gdf = gdf[gdf["_is_sw"]]
    if not sw_gdf.empty: sw_gdf.boundary.plot(ax=ax, color=INK, linewidth=1.6)
    ax.set_axis_off()

def draw_tile_grid(ax, gdf, col, mode, vmin, vmax, cmap):
    ax.set_facecolor("#ffffff")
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
                ax.add_patch(mpatches.Rectangle((x_left + 0.05, y_bot + 0.05), 0.90, 0.90, facecolor="#f5f4f8", edgecolor="none"))
                continue
            row = gdf.loc[g_idx]; val = row[col]
            fc = div_color(val, vmin, vmax, cmap) if mode == "div" else seq_color(val, vmin, vmax, cmap)
            is_sw = bool(row["_is_sw"])
            edge_col = INK if is_sw else "#ffffff"; edge_w = 1.6 if is_sw else 0.6
            if fc is None:
                rect = mpatches.Rectangle((x_left + 0.04, y_bot + 0.04), 0.92, 0.92, facecolor="#f9fafb", edgecolor="#6b7280", linewidth=0.9, hatch="////")
            else:
                rect = mpatches.Rectangle((x_left + 0.04, y_bot + 0.04), 0.92, 0.92, facecolor=fc, edgecolor=edge_col, linewidth=edge_w)
            ax.add_patch(rect)
            abbr = str(row["_kuerzel"])[:5]
            txt_col = "#ffffff" if (fc is not None and fc.lower() in {PURPLE_DARK, GREY_POS}) else INK
            ax.text(x_left + 0.50, y_bot + 0.50, abbr, ha="center", va="center", fontsize=5.2, fontweight="bold" if is_sw else "normal", color=txt_col)
    ax.set_xlim(0, ncols); ax.set_ylim(0, nrows); ax.set_aspect("equal"); ax.set_axis_off()

def draw_vector_focus(ax, gdf, col, mode, arrow_len):
    ax.set_facecolor("#ffffff")
    gdf.plot(ax=ax, facecolor="#f4f3f7", edgecolor="#d4d4d8", linewidth=0.45)
    sw_gdf = gdf[gdf["_is_sw"]].copy()
    if not sw_gdf.empty:
        sw_gdf.plot(ax=ax, facecolor="#dfd2e8", edgecolor=INK, linewidth=1.2)
        for _, row in sw_gdf.iterrows():
            val = row[col]
            if pd.isna(val): continue
            pt = row.geometry.representative_point()
            if mode == "seq":
                ax.annotate("", xy=(pt.x, pt.y + arrow_len), xytext=(pt.x, pt.y - arrow_len), arrowprops=dict(arrowstyle="->", color=INK, lw=1.6))
            else:
                if val < 0:
                    ax.annotate("", xy=(pt.x, pt.y - arrow_len), xytext=(pt.x, pt.y + arrow_len), arrowprops=dict(arrowstyle="->", color="#6d28d9", lw=1.6))
                else:
                    ax.annotate("", xy=(pt.x, pt.y + arrow_len), xytext=(pt.x, pt.y - arrow_len), arrowprops=dict(arrowstyle="->", color=GREY_POS, lw=1.5))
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
    plot_gdf["_kuerzel"] = plot_gdf["_name"].apply(kuerzel)

    vmin_f, vmax_f = berechne_skalen(plot_gdf["_fortzug"], "div")
    vmin_a, vmax_a = berechne_skalen(plot_gdf["_abi"], "seq")
    vmin_v, vmax_v = berechne_skalen(plot_gdf["_ver"], "div")

    xmin, ymin, xmax, ymax = gdf.total_bounds
    arrow_len = float((xmax - xmin) * 0.008)

    cmap_div = make_div_cmap(PURPLE_DARK, GREY_POS)
    cmap_seq = make_seq_cmap(PURPLE_LIGHT, PURPLE_DARK)

    # -------------------------------------------------------------
    # Bild A: Fortzugsrate-Gap 2023 (3x1)
    # -------------------------------------------------------------
    fig, axes = plt.subplots(3, 1, figsize=(6.5, 18), facecolor="#ffffff")
    
    draw_choropleth(axes[0], plot_gdf, "_fortzug", "div", vmin_f, vmax_f, cmap_div)
    axes[0].set_title("1A. Choroplethe: Fortzugsrate-Gap 2023", fontsize=11, fontweight="bold", loc="left")
    
    draw_tile_grid(axes[1], plot_gdf, "_fortzug", "div", vmin_f, vmax_f, cmap_div)
    axes[1].set_title("2A. Tile-Grid: Fortzugsrate-Gap 2023", fontsize=11, fontweight="bold", loc="left")
    
    draw_vector_focus(axes[2], plot_gdf, "_fortzug", "div", arrow_len)
    axes[2].set_title("3A. Vektor-Fokus: Fortzugsrate-Gap 2023", fontsize=11, fontweight="bold", loc="left")
    
    plt.tight_layout(h_pad=3.0)
    fig.savefig(FIGURES_DIR / "05a_fortzugsrate_3x1.png", dpi=250, bbox_inches="tight")
    plt.close(fig)

    # -------------------------------------------------------------
    # Bild B: Abitur-Gap 2023 (3x1)
    # -------------------------------------------------------------
    fig, axes = plt.subplots(3, 1, figsize=(6.5, 18), facecolor="#ffffff")
    
    draw_choropleth(axes[0], plot_gdf, "_abi", "seq", vmin_a, vmax_a, cmap_seq)
    axes[0].set_title("1B. Choroplethe: Abitur-Gap 2023", fontsize=11, fontweight="bold", loc="left")
    
    draw_tile_grid(axes[1], plot_gdf, "_abi", "seq", vmin_a, vmax_a, cmap_seq)
    axes[1].set_title("2B. Tile-Grid: Abitur-Gap 2023", fontsize=11, fontweight="bold", loc="left")
    
    draw_vector_focus(axes[2], plot_gdf, "_abi", "seq", arrow_len)
    axes[2].set_title("3B. Vektor-Fokus: Abitur-Gap 2023", fontsize=11, fontweight="bold", loc="left")
    
    plt.tight_layout(h_pad=3.0)
    fig.savefig(FIGURES_DIR / "05b_abitur_3x1.png", dpi=250, bbox_inches="tight")
    plt.close(fig)

    # -------------------------------------------------------------
    # Bild C: Veränderung 2013-2023 (3x1)
    # -------------------------------------------------------------
    fig, axes = plt.subplots(3, 1, figsize=(6.5, 18), facecolor="#ffffff")
    
    draw_choropleth(axes[0], plot_gdf, "_ver", "div", vmin_v, vmax_v, cmap_div)
    axes[0].set_title("1C. Choroplethe: Veränderung 2013–2023", fontsize=11, fontweight="bold", loc="left")
    
    draw_tile_grid(axes[1], plot_gdf, "_ver", "div", vmin_v, vmax_v, cmap_div)
    axes[1].set_title("2C. Tile-Grid: Veränderung 2013–2023", fontsize=11, fontweight="bold", loc="left")
    
    draw_vector_focus(axes[2], plot_gdf, "_ver", "div", arrow_len)
    axes[2].set_title("3C. Vektor-Fokus: Veränderung 2013–2023", fontsize=11, fontweight="bold", loc="left")
    
    plt.tight_layout(h_pad=3.0)
    fig.savefig(FIGURES_DIR / "05c_veraenderung_3x1.png", dpi=250, bbox_inches="tight")
    plt.close(fig)

    print("Gespeichert:")
    print(f"  {FIGURES_DIR / '05a_fortzugsrate_3x1.png'}")
    print(f"  {FIGURES_DIR / '05b_abitur_3x1.png'}")
    print(f"  {FIGURES_DIR / '05c_veraenderung_3x1.png'}")

if __name__ == "__main__":
    main()