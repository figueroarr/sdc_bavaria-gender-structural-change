"""
scripts/plots/11_care_last_index.py

Care-Last-Index (Näherung für unbezahlte Sorgearbeit) und sein Zusammenhang
mit der Teilzeitquote von Frauen. Beide Panels ausschließlich aus INKAR-Daten
(2023, Level — nicht Veränderung).

Panel A: Karte Care-Last-Index 2023 mit diskreter feministischer Farbskala.
Panel B: Streudiagramm Care-Last-Index vs. Teilzeitquote Frauen 2023.

Ausgabe: figures/11_care_last_index.png
"""
import sys
from pathlib import Path

import geopandas as gpd
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import BoundaryNorm, ListedColormap
from scipy import stats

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
ZEITREIHE_FILE = PROCESSED_DIR / "inkar_bayern_zeitreihe.csv"
MASTER_FILE = PROCESSED_DIR / "inkar_bayern_2023_master_final.csv"
OUTPUT_FILE = FIGURES_DIR / "11_care_last_index.png"

JAHR = 2023
MIN_BELASTUNG = 3
MIN_ENTLASTUNG = 2

INDIKATOREN = [
    # Belastung (+1)
    ("Pflegebedürftige", +1, True,  "Pflegebedarf"),
    ("Alleinerziehende erwerbsfähige Leistungsberechtigte", +1, True, "Alleinerziehende"),
    ("Haushalte mit Kindern", +1, True, "Familienhaushalte"),
    # Entlastung (−1)
    ("Betreuungsquote Kleinkinder", -1, False, "U3-Betreuung"),
    ("Ganztags-Betreuungsquote Vorschulkinder", -1, False, "Ganztag Vorschule"),
    ("Ambulante Pflege", -1, True, "Ambulante Pflege"),
    ("Pflegeheimplätze", -1, True, "Pflegeheimplätze"),
]

FARBE_SW_BOUNDARY = "#111114"
FARBE_SW_HALO = "#F1C40F"

# Farben für das Streudiagramm (Panel B)
COL_NEIN = "#e08214"  # Orange (übrige Kreise)
COL_SW = "#762a83"    # Lila (Strukturwandel)


def add_custom_legend(fig, limit, cmap, desc_left, desc_mid, desc_right, ax_pos):
    ax_leg = fig.add_axes(ax_pos)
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


def lade_und_indexiere_zeitreihe() -> pd.DataFrame:
    if not ZEITREIHE_FILE.exists():
        raise FileNotFoundError(f"Zeitreihen-Datei nicht gefunden: {ZEITREIHE_FILE}")
    zr = pd.read_csv(ZEITREIHE_FILE, sep=";", dtype={"Kennziffer": str})
    zr["Kennziffer"] = zr["Kennziffer"].str.zfill(5)
    return zr.set_index("Kennziffer")


def baue_care_last_index(zr: pd.DataFrame, master: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    if "Bevölkerung gesamt" not in master.columns:
        raise KeyError("Spalte 'Bevölkerung gesamt' fehlt im Master.")
    
    bev = master.set_index("Kennziffer")["Bevölkerung gesamt"].astype(float).replace(0, np.nan)

    belastung_zs = []
    entlastung_zs = []
    verwendet = []
    fehlend = []

    for name, richtung, norm_pop, anzeige in INDIKATOREN:
        col = next((c for c in [f"{name}__{JAHR}", name] if c in zr.columns), None)
        if col is None:
            fehlend.append(f"{anzeige} ('{name}__{JAHR}')")
            continue

        s = pd.to_numeric(zr[col], errors="coerce")
        if norm_pop:
            s = s / bev.reindex(s.index) * 1000.0

        valid = s.dropna()
        if len(valid) < 10:
            fehlend.append(f"{anzeige} (zu wenige Werte: {len(valid)})")
            continue
        mu = valid.mean()
        sd = valid.std(ddof=0)
        if sd == 0 or np.isnan(sd):
            fehlend.append(f"{anzeige} (keine Varianz)")
            continue
        z = (s - mu) / sd

        if richtung > 0:
            belastung_zs.append(z.rename(anzeige))
        else:
            entlastung_zs.append(z.rename(anzeige))
        verwendet.append(anzeige)

    if len(belastung_zs) < MIN_BELASTUNG or len(entlastung_zs) < MIN_ENTLASTUNG:
        raise ValueError(f"Zu wenige Indikatoren. Fehlend: {fehlend}")

    belastung = pd.concat(belastung_zs, axis=1).mean(axis=1)
    entlastung = pd.concat(entlastung_zs, axis=1).mean(axis=1)

    result = pd.DataFrame({"care_belastung": belastung, "care_entlastung": entlastung})
    result["care_last"] = result["care_belastung"] - result["care_entlastung"]

    if fehlend:
        print("HINWEIS — folgende Indikatoren fehlen oder sind unbrauchbar:")
        for f in fehlend:
            print(f"  - {f}")

    print(f"Care-Last-Index aus {len(belastung_zs)} Belastungs- und {len(entlastung_zs)} Entlastungs-Indikatoren gebaut.")
    return result.reset_index(), verwendet


def main() -> None:
    for f in (GEO_FILE, MASTER_FILE):
        if not f.exists():
            raise FileNotFoundError(f"Datei nicht gefunden: {f}")

    gdf = gpd.read_file(GEO_FILE)
    ags_col = next((c for c in ["Kennziffer", "AGS", "ags", "RS"] if c in gdf.columns), None)
    gdf = gdf.copy()
    gdf["_ags"] = gdf[ags_col or "Kennziffer"].astype(str).str.zfill(5)

    master = pd.read_csv(MASTER_FILE, sep=";", dtype={"Kennziffer": str})
    master["Kennziffer"] = master["Kennziffer"].str.zfill(5)

    zr = lade_und_indexiere_zeitreihe()
    care, _ = baue_care_last_index(zr, master)

    sw_col = next((c for c in ["strukturwandelregion", "sw_region"] if c in master.columns), None)
    if sw_col is None:
        care["_is_sw"] = False
    else:
        care = care.merge(master[["Kennziffer", sw_col]], on="Kennziffer", how="left")
        care["_is_sw"] = care[sw_col].astype(str).str.strip().str.lower().isin({"ja", "yes", "true", "1"})

    # Teilzeit für Panel B
    teilzeit_candidates = [f"Teilzeitquote Frauen__{JAHR}", f"Teilzeitbeschäftige Frauen__{JAHR}"]
    teilzeit_col = next((c for c in teilzeit_candidates if c in zr.columns), None)
    if teilzeit_col is None:
        raise KeyError("Keine Teilzeit-Spalte für Frauen gefunden.")

    teilzeit = pd.to_numeric(zr[teilzeit_col], errors="coerce").rename("teilzeit_frauen")
    if "quote" not in teilzeit_col.lower():
        bev = master.set_index("Kennziffer")["Bevölkerung gesamt"].astype(float).replace(0, np.nan)
        teilzeit = (teilzeit / bev.reindex(teilzeit.index) * 1000.0).rename("teilzeit_frauen")

    plot_df = care.merge(teilzeit.reset_index().rename(columns={"index": "Kennziffer"}), on="Kennziffer", how="left")
    plot_gdf = gdf.merge(care[["Kennziffer", "care_last", "_is_sw"]].rename(columns={"Kennziffer": "_ags"}), on="_ags", how="left")

    vals = plot_gdf["care_last"].dropna()
    vmin = float(np.nanpercentile(vals, 2))
    vmax = float(np.nanpercentile(vals, 98))
    limit = max(abs(vmin), abs(vmax), 1.0)
    print(f"\nSymmetrische Skala: {-limit:.2f} bis +{limit:.2f} (n={len(vals)})")

    # Feministische 7-stufige Palette (Orange -> Grau -> Lila)
    colors = ["#b35806", "#e08214", "#fdb863", "#d9d9d9", "#e7d4e8", "#af8dc3", "#762a83"]
    cmap = ListedColormap(colors)
    norm = BoundaryNorm(np.linspace(-limit, limit, 8), cmap.N)

    # Layout
    fig = plt.figure(figsize=(15.5, 8.5), facecolor="#ffffff")
    gs = fig.add_gridspec(1, 2, width_ratios=[1.15, 1.0], wspace=0.12)
    
    # Panel A: Karte
    ax_map = fig.add_subplot(gs[0])
    ax_map.set_facecolor("#f0f4f8")
    
    plot_gdf.plot(
        column="care_last", cmap=cmap, norm=norm,
        edgecolor="#888888", linewidth=0.55, ax=ax_map,
        missing_kwds={"color": "#e5e7eb", "edgecolor": "#6b7280", "hatch": "////"},
    )

    sw_gdf = plot_gdf[plot_gdf["_is_sw"]]
    if not sw_gdf.empty:
        sw_gdf.boundary.plot(ax=ax_map, color=FARBE_SW_BOUNDARY, linewidth=2.0)
        sw_gdf.boundary.plot(ax=ax_map, color=FARBE_SW_HALO, linewidth=0.9, linestyle="--")

    ax_map.set_axis_off()
    ax_map.set_title("A) Care-Last-Index 2023 (Näherung für unbezahlte Sorgearbeit)", fontsize=11.5, fontweight="bold", loc="left", pad=10)

    # Panel A: Legende unten
    add_custom_legend(fig, limit, cmap, 
                      "Niedrige Care-Last (Gute Entlastung)", "Durchschnitt", "Hohe Care-Last (Viel Sorgearbeit)",
                      ax_pos=[0.06, 0.02, 0.40, 0.12])

    # Panel B: Scatter
    ax_sc = fig.add_subplot(gs[1])
    ax_sc.set_facecolor("#ffffff")
    ax_sc.grid(True, linestyle=":", linewidth=0.6, color="#e5e7eb", zorder=0)

    valid_sc = plot_df.dropna(subset=["care_last", "teilzeit_frauen"]).copy()
    rho, p_val = stats.spearmanr(valid_sc["care_last"], valid_sc["teilzeit_frauen"])

    m_nein = valid_sc[~valid_sc["_is_sw"]]
    m_ja = valid_sc[valid_sc["_is_sw"]]

    ax_sc.scatter(m_nein["care_last"], m_nein["teilzeit_frauen"], color=COL_NEIN, alpha=0.6, s=45, label=f"Übrige Kreise (n={len(m_nein)})", zorder=3)
    ax_sc.scatter(m_ja["care_last"], m_ja["teilzeit_frauen"], color=COL_SW, edgecolor="white", linewidth=0.6, s=70, label=f"Strukturwandelregionen (n={len(m_ja)})", zorder=4)

    z_ = np.polyfit(valid_sc["care_last"], valid_sc["teilzeit_frauen"], 1)
    x_fit = np.linspace(valid_sc["care_last"].min(), valid_sc["care_last"].max(), 50)
    ax_sc.plot(x_fit, np.polyval(z_, x_fit), color="#9ca3af", linestyle="--", linewidth=1.0, alpha=0.7, zorder=2)

    ax_sc.axhline(0, color="#9ca3af", linewidth=0.6, zorder=1)
    ax_sc.axvline(0, color="#9ca3af", linewidth=0.6, zorder=1)

    ax_sc.set_xlabel("Care-Last-Index (z-Score; höher = mehr Sorge-Last)", fontsize=10, color="#111114")
    ax_sc.set_ylabel("Teilzeitbeschäftigung Frauen 2023", fontsize=10, color="#111114")

    ax_sc.set_title(
        f"B) Je höher die Care-Last, desto häufiger arbeiten Frauen Teilzeit\n"
        f"Spearman ρ = {rho:.2f}, p = {p_val:.3f} (n = {len(valid_sc)})",
        fontsize=11.0, fontweight="bold", loc="left", pad=10,
    )

    ax_sc.legend(loc="upper left", fontsize=8.5, frameon=True, facecolor="#ffffff", edgecolor="#e5e7eb")

    ax_sc.text(
        0.0, -0.12,
        "Querschnittskorrelation, keine Kausalität. Teilzeit ist Proxy für unbezahlte Sorgearbeit — die Richtung\n"
        "der Kausalität (Care-Last → Teilzeit oder umgekehrt) ist aus diesen Daten nicht bestimmbar.",
        transform=ax_sc.transAxes, fontsize=8.0, color="#71717a", va="top",
    )

    fig.suptitle("Care-Last und weibliche Erwerbsbeteiligung in Bayern (2023)", x=0.06, y=0.98, ha="left", fontsize=15, fontweight="bold", color="#111114")

    fig.savefig(OUTPUT_FILE, dpi=300, bbox_inches="tight")
    plt.close(fig)

    print(f"\nGespeichert: {OUTPUT_FILE}")
    print(f"  Panel B: Spearman ρ = {rho:.2f}, p = {p_val:.3f}, n = {len(valid_sc)}")


if __name__ == "__main__":
    main()