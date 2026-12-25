"""
scripts/plots/04_fortzugsgap_veraenderung_karte.py

Erzeugt die Bayern-Karte zur Veränderung des Fortzugsrate-Gaps (Frauen − Männer)
von 2013 bis 2023 inkl. Strukturwandel-Umrandung und Geheimhaltungs-Schraffur.

Datenquellen:
- data/processed/bayern_kreise_2023.geojson (Skript 06)
- data/processed/gaps_zeitreihe_kreise.csv (Skript 16) — Spalte
  "Fortzugsrate-Gap Veränderung"
- Fallback: master_final / master_validiert / analyse_gaps_kreise

Farbskala: dynamisch aus 2. und 98. Perzentil der Ist-Werte, 0 bleibt
in der Mitte. Damit werden einzelne Extremkreise (z. B. Bamberg mit
Asyl-Artefakt) optisch gekappt, ohne die Darstellung zu sprengen.

Ausgabe: figures/04_fortzugsgap_veraenderung_karte.png
"""
import sys
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, ListedColormap, TwoSlopeNorm, to_rgba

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
GAPS_ZR_FILE = PROCESSED_DIR / "gaps_zeitreihe_kreise.csv"
GAPS_23_FILE = PROCESSED_DIR / "analyse_gaps_kreise.csv"
OUTPUT_FILE = FIGURES_DIR / "04_fortzugsgap_veraenderung_karte.png"


def finde_veraenderung_spalte(df: pd.DataFrame) -> str | None:
    kandidaten = [
        "Fortzugsrate-Gap Veränderung",
        "fortzugsrate_gap_veraenderung",
        "delta_fortzugsrate_gap",
        "veraenderung_fortzugsrate_gap",
    ]
    for col in kandidaten:
        if col in df.columns:
            return col
    for col in df.columns:
        low = col.lower()
        if "fortzug" in low and "gap" in low and (
            "veränder" in low or "veraender" in low or "delta" in low or "diff" in low or "2013" in low
        ):
            return col
    return None


def main() -> None:
    # ------------------------------------------------------------
    # 1. Geodaten laden
    # ------------------------------------------------------------
    if not GEO_FILE.exists():
        raise FileNotFoundError(
            f"GeoJSON nicht gefunden: {GEO_FILE}\n"
            f"Bitte zuerst 06_erstelle_geojson.py ausführen."
        )

    gdf = gpd.read_file(GEO_FILE)
    ags_col = next((c for c in ["Kennziffer", "AGS", "ags", "RS"] if c in gdf.columns), None)
    if ags_col is None:
        raise KeyError(f"Keine AGS-Spalte in {GEO_FILE.name}. Spalten: {list(gdf.columns)}")
    gdf = gdf.copy()
    gdf["_ags"] = gdf[ags_col].astype(str).str.zfill(5)

    # ------------------------------------------------------------
    # 2. Datenquellen laden
    # ------------------------------------------------------------
    if not any(p.exists() for p in [MASTER_FINAL_FILE, MASTER_VAL_FILE, GAPS_ZR_FILE, GAPS_23_FILE]):
        raise FileNotFoundError(
            "Keine Datenquelle gefunden. Erwartet mindestens eine von:\n"
            f"  - {GAPS_ZR_FILE}\n"
            f"  - {MASTER_FINAL_FILE}\n"
            f"  - {MASTER_VAL_FILE}\n"
            f"  - {GAPS_23_FILE}\n"
            "Bitte zuerst 16_gaps_zeitreihe.py bzw. 13_integriere_master_strukturwandel.py ausführen."
        )

    frames = []
    for path in [GAPS_ZR_FILE, MASTER_FINAL_FILE, MASTER_VAL_FILE, GAPS_23_FILE]:
        if path.exists():
            tmp = pd.read_csv(path, sep=";", dtype={"Kennziffer": str, "AGS": str})
            key = next(
                (c for c in ["Kennziffer", "AGS", "ags", "RS"] if c in tmp.columns),
                tmp.columns[0],
            )
            tmp["_ags"] = tmp[key].astype(str).str.zfill(5)
            frames.append(tmp)

    merged = frames[0]
    for extra in frames[1:]:
        overlap = [c for c in extra.columns if c in merged.columns and c != "_ags"]
        merged = merged.merge(extra.drop(columns=overlap), on="_ags", how="left")

    # ------------------------------------------------------------
    # 3. Veränderungsspalte bestimmen
    # ------------------------------------------------------------
    ver_col = finde_veraenderung_spalte(merged)
    if ver_col is not None:
        merged["_val"] = pd.to_numeric(merged[ver_col], errors="coerce")
    elif "Fortzugsrate-Gap 2023" in merged.columns and "Fortzugsrate-Gap 2013" in merged.columns:
        merged["_val"] = (
            pd.to_numeric(merged["Fortzugsrate-Gap 2023"], errors="coerce")
            - pd.to_numeric(merged["Fortzugsrate-Gap 2013"], errors="coerce")
        )
    else:
        raise KeyError(
            "Keine Spalte für die Veränderung des Fortzugsrate-Gaps gefunden.\n"
            f"Vorhandene Spalten: {list(merged.columns)}"
        )

    # ------------------------------------------------------------
    # 4. Strukturwandel-Markierung
    # ------------------------------------------------------------
    sw_col = next(
        (c for c in ["strukturwandelregion", "Strukturwandelregion", "sw_region"] if c in merged.columns),
        None,
    )
    if sw_col is not None:
        merged["_is_sw"] = (
            merged[sw_col].astype(str).str.strip().str.lower()
            .isin({"ja", "yes", "true", "1", "strukturwandel", "strukturwandelregion"})
        )
    else:
        merged["_is_sw"] = False

    plot_gdf = gdf.merge(
        merged[["_ags", "_val", "_is_sw"]].drop_duplicates("_ags"),
        on="_ags",
        how="left",
    )
    plot_gdf["_is_sw"] = plot_gdf["_is_sw"].fillna(False)

    # ------------------------------------------------------------
    # 5. Dynamische Skala (2. und 98. Perzentil, 0 in der Mitte)
    # ------------------------------------------------------------
    vals = plot_gdf["_val"].dropna()
    if vals.empty:
        raise ValueError(
            "Keine numerischen Werte für die Gap-Veränderung. "
            "Prüfe die Datenquelle."
        )

    vmin = float(np.nanpercentile(vals, 2))
    vmax = float(np.nanpercentile(vals, 98))
    # Mindestspanne, damit 0 sauber in der Mitte liegt
    vmin = min(vmin, -1.0)
    vmax = max(vmax, 1.0)

    print(
        f"Skala: vmin={vmin:.2f}, vmax={vmax:.2f}, "
        f"n={len(vals)} (Median {vals.median():.2f} je 1.000 Ew.)"
    )

    # ------------------------------------------------------------
    # 6. Farbskala (asymmetrisch um 0, weicher Nullbereich)
    # ------------------------------------------------------------
    norm_neg = np.linspace(0.0, 0.44, 128)
    norm_zero = np.linspace(0.45, 0.55, 20)
    norm_pos = np.linspace(0.56, 1.0, 108)
    sample_positions = np.concatenate([norm_neg, norm_zero, norm_pos])
    base_cmap = LinearSegmentedColormap.from_list("praesentation", STIL.DIVERGENT)
    colors_list = base_cmap(sample_positions)
    # 0-Bereich hell neutral halten
    colors_list[len(norm_neg):len(norm_neg) + len(norm_zero)] = to_rgba(STIL.DIVERGENT[3])
    custom_cmap = ListedColormap(colors_list)

    def val_to_norm(v):
        if pd.isna(v):
            return None
        if v <= 0:
            return float(np.clip((v - vmin) / (0.0 - vmin) * 0.5, 0.0, 0.5))
        return float(np.clip(0.5 + (v / vmax) * 0.5, 0.5, 1.0))

    # ------------------------------------------------------------
    # 7. Zeichnen
    # ------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(10.5, 9.5), facecolor=STIL.BG)
    ax.set_facecolor(STIL.BG)

    for _, row in plot_gdf.iterrows():
        n_pos = val_to_norm(row["_val"])
        if n_pos is None:
            # Geheimhaltung / fehlende Daten → schraffiert
            gpd.GeoSeries([row.geometry]).plot(
                ax=ax,
                facecolor=STIL.KARTE_LEER,
                edgecolor=STIL.MUTED,
                linewidth=0.7,
                hatch="////",
            )
        else:
            gpd.GeoSeries([row.geometry]).plot(
                ax=ax,
                facecolor=custom_cmap(n_pos),
                edgecolor=STIL.KARTE_RAND,
                linewidth=0.7,
            )

    # Umrisse aller Kreise fein nachziehen & Strukturwandel hervorheben
    plot_gdf.boundary.plot(ax=ax, color=STIL.KARTE_RAND, linewidth=0.55)
    sw_gdf = plot_gdf[plot_gdf["_is_sw"]]
    if not sw_gdf.empty:
        sw_gdf.boundary.plot(ax=ax, color=STIL.INK, linewidth=1.8)

    ax.set_axis_off()

    # Titel & Untertitel
    ax.text(
        0.0, 1.07,
        "Veränderung des Fortzugsrate-Gaps (Frauen − Männer) in Bayern, 2013–2023",
        transform=ax.transAxes, ha="left",
        fontfamily=STIL.TITEL, fontsize=16, fontweight="bold", color=STIL.INK,
    )
    ax.text(
        0.0, 1.025,
        "Je 1.000 Einwohner:innen · Gold: Männer ziehen 2023 noch häufiger weg als 2013 · dunkel umrandet: Strukturwandelregionen",
        transform=ax.transAxes, ha="left",
        fontsize=10.5, color=STIL.MUTED,
    )

    # Colorbar: dieselbe geknickte Skala wie val_to_norm (0 = Mitte = Grau).
    # Mit plt.Normalize läge Grau fälschlich in der Mitte zwischen vmin und vmax.
    sm = plt.cm.ScalarMappable(cmap=custom_cmap, norm=TwoSlopeNorm(vmin=vmin, vcenter=0.0, vmax=vmax))
    sm.set_array([])
    cbar = fig.colorbar(sm, ax=ax, fraction=0.032, pad=0.02, shrink=0.72)

    ticks = [vmin, vmin / 2, 0.0, vmax / 2, vmax]
    cbar.set_ticks(ticks)
    cbar.set_ticklabels(
        ["0" if t == 0 else f"{t:+.1f}".replace("-", "−").replace(".", ",") for t in ticks]
    )
    cbar.ax.minorticks_off()

    cbar.set_label(
        "Veränderung des Gaps 2013–2023 (je 1.000 Ew.; Enden gekappt)",
        fontsize=9.5, color=STIL.INK, labelpad=10,
    )
    cbar.ax.tick_params(labelsize=9)
    cbar.outline.set_visible(False)

    fig.savefig(OUTPUT_FILE, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Gespeichert: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()