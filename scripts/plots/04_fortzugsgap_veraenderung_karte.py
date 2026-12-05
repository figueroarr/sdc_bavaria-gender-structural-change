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
from matplotlib.colors import ListedColormap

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
        f"n={len(vals)} (Median {vals.median():.2f} Pp)"
    )

    # ------------------------------------------------------------
    # 6. Farbskala (asymmetrisch um 0, weicher Nullbereich)
    # ------------------------------------------------------------
    norm_neg = np.linspace(0.0, 0.44, 128)
    norm_zero = np.linspace(0.45, 0.55, 20)
    norm_pos = np.linspace(0.56, 1.0, 108)
    sample_positions = np.concatenate([norm_neg, norm_zero, norm_pos])
    base_cmap = plt.get_cmap("RdBu")
    colors_list = base_cmap(sample_positions)
    # 0-Bereich hell neutral halten
    colors_list[len(norm_neg):len(norm_neg) + len(norm_zero)] = np.array([0.97, 0.96, 0.96, 1.0])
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
    fig, ax = plt.subplots(figsize=(10.5, 9.5), facecolor="#ffffff")
    ax.set_facecolor("#ffffff")

    for _, row in plot_gdf.iterrows():
        n_pos = val_to_norm(row["_val"])
        if n_pos is None:
            # Geheimhaltung / fehlende Daten → schraffiert
            gpd.GeoSeries([row.geometry]).plot(
                ax=ax,
                facecolor="#e5e7eb",
                edgecolor="#6b7280",
                linewidth=0.7,
                hatch="////",
            )
        else:
            gpd.GeoSeries([row.geometry]).plot(
                ax=ax,
                facecolor=custom_cmap(n_pos),
                edgecolor="#ffffff",
                linewidth=0.7,
            )

    # Umrisse aller Kreise fein nachziehen & Strukturwandel hervorheben
    plot_gdf.boundary.plot(ax=ax, color="#4b5563", linewidth=0.55)
    sw_gdf = plot_gdf[plot_gdf["_is_sw"]]
    if not sw_gdf.empty:
        sw_gdf.boundary.plot(ax=ax, color="#ca8a04", linewidth=2.2)
        sw_gdf.boundary.plot(ax=ax, color="#111114", linewidth=0.9, linestyle="--")

    ax.set_axis_off()

    # Titel & Untertitel
    ax.text(
        0.52, 1.07,
        "Veränderung des Fortzugsrate-Gaps (Frauen − Männer) in Bayern, 2013–2023",
        transform=ax.transAxes, ha="center",
        fontsize=11.5, fontweight="bold", color="#111114",
    )
    ax.text(
        0.52, 1.03,
        "− = Fortzugsrate der Frauen sinkt relativ zu Männern (bzw. Männer-Fortzug steigt stärker)",
        transform=ax.transAxes, ha="center",
        fontsize=9.5, fontweight="bold", color="#111114",
    )

    # Colorbar (Ticks dynamisch, inkl. 0)
    sm = plt.cm.ScalarMappable(cmap=custom_cmap, norm=plt.Normalize(vmin=vmin, vmax=vmax))
    sm.set_array([])
    cbar = fig.colorbar(sm, ax=ax, fraction=0.032, pad=0.02, shrink=0.72)

    # 5 Ticks gleichmäßig zwischen vmin und vmax, 0 wird aufgenommen falls
    # es in der Spanne liegt (was es durch die Mindestspanne immer tut).
    tick_candidates = np.linspace(vmin, vmax, 5)
    tick_candidates = np.unique(np.round(np.concatenate([tick_candidates, [0.0]]), 1))
    tick_candidates = tick_candidates[(tick_candidates >= vmin) & (tick_candidates <= vmax)]
    cbar.set_ticks(tick_candidates)

    cbar.set_label(
        f"Fortzugsrate-Gap 2013–2023 (Pp, gekappt bei {vmin:.0f} / +{vmax:.0f})",
        fontsize=9.5, color="#111114", labelpad=10,
    )
    cbar.ax.tick_params(labelsize=9)

    fig.savefig(OUTPUT_FILE, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Gespeichert: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()