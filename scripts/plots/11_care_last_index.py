"""
scripts/plots/11_care_last_index.py

Care-Last-Index (Näherung für unbezahlte Sorgearbeit) und sein Zusammenhang
mit der Teilzeitquote von Frauen. Beide Panels ausschließlich aus INKAR-Daten
(2023, Level — nicht Veränderung).

Panel A: Karte Care-Last-Index 2023 mit diskreter feministischer Farbskala.
Alle sieben Indikatoren sind in INKAR schon Quoten (z. B. Pflegebedürftige je 100
Einwohner, Pflegeheimplätze je 10.000 Einwohner). Sie werden NICHT noch einmal
durch die Bevölkerung geteilt, sonst misst der Index vor allem die Kreisgröße.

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
ZEITREIHE_FILE = PROCESSED_DIR / "inkar_bayern_zeitreihe.csv"
MASTER_FILE = PROCESSED_DIR / "inkar_bayern_2023_master_final.csv"
OUTPUT_FILE = FIGURES_DIR / "11_care_last_index.png"

JAHR = 2023
MIN_BELASTUNG = 3
MIN_ENTLASTUNG = 2

INDIKATOREN = [
    # Belastung (+1)
    ("Pflegebedürftige", +1, "Pflegebedarf"),
    ("Alleinerziehende erwerbsfähige Leistungsberechtigte", +1, "Alleinerziehende"),
    ("Haushalte mit Kindern", +1, "Familienhaushalte"),
    # Entlastung (−1)
    ("Betreuungsquote Kleinkinder", -1, "U3-Betreuung"),
    ("Ganztags-Betreuungsquote Vorschulkinder", -1, "Ganztag Vorschule"),
    ("Ambulante Pflege", -1, "Ambulante Pflege"),
    ("Pflegeheimplätze", -1, "Pflegeheimplätze"),
]

FARBE_SW_BOUNDARY = STIL.INK

# Farben für das Streudiagramm (Panel B)
COL_NEIN = STIL.FLIEDER  # übrige Kreise
COL_SW = STIL.LILA       # Strukturwandel


def add_custom_legend(fig, limit, cmap, desc_left, desc_mid, desc_right, ax_pos):
    ax_leg = fig.add_axes(ax_pos)
    ax_leg.set_xlim(0, 1)
    ax_leg.set_ylim(0, 1)
    ax_leg.axis("off")

    box = mpatches.FancyBboxPatch(
        (0.02, 0.05), 0.96, 0.9,
        boxstyle="round,pad=0.02,rounding_size=0.03",
        facecolor=STIL.BG, edgecolor=STIL.BG, linewidth=1.2
    )
    ax_leg.add_patch(box)

    ax_leg.text(0.05, 0.75, "Care-Last-Index (Enden gekappt, 98. Perzentil)", 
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


def lade_und_indexiere_zeitreihe() -> pd.DataFrame:
    if not ZEITREIHE_FILE.exists():
        raise FileNotFoundError(f"Zeitreihen-Datei nicht gefunden: {ZEITREIHE_FILE}")
    zr = pd.read_csv(ZEITREIHE_FILE, sep=";", dtype={"Kennziffer": str})
    zr["Kennziffer"] = zr["Kennziffer"].str.zfill(5)
    return zr.set_index("Kennziffer")


def baue_care_last_index(zr: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    belastung_zs = []
    entlastung_zs = []
    verwendet = []
    fehlend = []

    for name, richtung, anzeige in INDIKATOREN:
        col = next((c for c in [f"{name}__{JAHR}", name] if c in zr.columns), None)
        if col is None:
            fehlend.append(f"{anzeige} ('{name}__{JAHR}')")
            continue

        s = pd.to_numeric(zr[col], errors="coerce")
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
    care, _ = baue_care_last_index(zr)

    sw_col = next((c for c in ["strukturwandelregion", "sw_region"] if c in master.columns), None)
    if sw_col is None:
        care["_is_sw"] = False
        care["_geheim"] = False
    else:
        care = care.merge(master[["Kennziffer", sw_col]], on="Kennziffer", how="left")
        care["_is_sw"] = care[sw_col].astype(str).str.strip().str.lower().isin({"ja", "yes", "true", "1"})
        care["_geheim"] = ~care[sw_col].isin(["Ja", "Nein"])

    # Teilzeit für Panel B (Anteil an allen beschäftigten Frauen, schon in %)
    teilzeit_candidates = [f"Teilzeitquote Frauen__{JAHR}", f"Teilzeitbeschäftige Frauen__{JAHR}"]
    teilzeit_col = next((c for c in teilzeit_candidates if c in zr.columns), None)
    if teilzeit_col is None:
        raise KeyError("Keine Teilzeit-Spalte für Frauen gefunden.")

    teilzeit = pd.to_numeric(zr[teilzeit_col], errors="coerce").rename("teilzeit_frauen")

    plot_df = care.merge(teilzeit.reset_index().rename(columns={"index": "Kennziffer"}), on="Kennziffer", how="left")
    plot_gdf = gdf.merge(care[["Kennziffer", "care_last", "_is_sw"]].rename(columns={"Kennziffer": "_ags"}), on="_ags", how="left")

    vals = plot_gdf["care_last"].dropna()
    vmin = float(np.nanpercentile(vals, 2))
    vmax = float(np.nanpercentile(vals, 98))
    limit = max(abs(vmin), abs(vmax), 1.0)
    print(f"\nSymmetrische Skala: {-limit:.2f} bis +{limit:.2f} (n={len(vals)})")

    # 7-stufige Palette der Präsentation (Gold -> Grau -> Lila)
    colors = STIL.DIVERGENT
    cmap = ListedColormap(colors)
    norm = BoundaryNorm(np.linspace(-limit, limit, 8), cmap.N)

    # Layout
    fig = plt.figure(figsize=(15.5, 8.5), facecolor=STIL.BG)
    gs = fig.add_gridspec(1, 2, width_ratios=[1.15, 1.0], wspace=0.12)
    
    # Panel A: Karte
    ax_map = fig.add_subplot(gs[0])
    ax_map.set_facecolor(STIL.BG)
    
    plot_gdf.plot(
        column="care_last", cmap=cmap, norm=norm,
        edgecolor=STIL.KARTE_RAND, linewidth=0.55, ax=ax_map,
        missing_kwds={"color": STIL.KARTE_LEER, "edgecolor": STIL.MUTED, "hatch": "////"},
    )

    sw_gdf = plot_gdf[plot_gdf["_is_sw"]]
    if not sw_gdf.empty:
        sw_gdf.boundary.plot(ax=ax_map, color=FARBE_SW_BOUNDARY, linewidth=2.0)

    ax_map.set_axis_off()
    ax_map.set_title("A) Care-Last-Index 2023 (Näherung für unbezahlte Sorgearbeit)", fontfamily=STIL.TITEL, fontsize=13, fontweight="bold", loc="left", pad=10)

    # Panel A: Legende unten
    add_custom_legend(fig, limit, cmap, 
                      "Niedrige Care-Last", "Durchschnitt", "Hohe Care-Last",
                      ax_pos=[0.06, 0.02, 0.40, 0.12])

    # Panel B: Scatter
    ax_sc = fig.add_subplot(gs[1])
    ax_sc.set_facecolor(STIL.BG)
    ax_sc.grid(True, linestyle=":", linewidth=0.6, color=STIL.LINIE, zorder=0)

    valid_sc = plot_df.dropna(subset=["care_last", "teilzeit_frauen"]).copy()
    rho, p_val = stats.spearmanr(valid_sc["care_last"], valid_sc["teilzeit_frauen"])

    m_nein = valid_sc[~valid_sc["_is_sw"] & ~valid_sc["_geheim"]]
    m_geheim = valid_sc[valid_sc["_geheim"]]
    m_ja = valid_sc[valid_sc["_is_sw"]]

    ax_sc.scatter(m_nein["care_last"], m_nein["teilzeit_frauen"], color=COL_NEIN, alpha=0.85, s=45, label=f"Übrige Kreise (n={len(m_nein)})", zorder=3)
    if not m_geheim.empty:
        ax_sc.scatter(m_geheim["care_last"], m_geheim["teilzeit_frauen"], color=STIL.WEISS, edgecolor=STIL.MUTED, linewidth=0.9, s=45, label=f"Geheimhaltung (n={len(m_geheim)})", zorder=3)
    ax_sc.scatter(m_ja["care_last"], m_ja["teilzeit_frauen"], color=COL_SW, edgecolor=STIL.BG, linewidth=0.6, s=70, label=f"Strukturwandelregionen (n={len(m_ja)})", zorder=4)

    z_ = np.polyfit(valid_sc["care_last"], valid_sc["teilzeit_frauen"], 1)
    x_fit = np.linspace(valid_sc["care_last"].min(), valid_sc["care_last"].max(), 50)
    ax_sc.plot(x_fit, np.polyval(z_, x_fit), color=STIL.MUTED, linestyle="--", linewidth=1.0, alpha=0.7, zorder=2)

    ax_sc.axvline(0, color=STIL.MUTED, linewidth=0.6, zorder=1)

    ax_sc.set_xlabel("Care-Last-Index (z-Score; höher = mehr Sorge-Last)", fontsize=10, color=STIL.INK)
    ax_sc.set_ylabel("Teilzeitquote der Frauen 2023 (in %)", fontsize=10, color=STIL.INK)

    # Titel folgt aus dem Ergebnis (Faustregel: |ρ| < 0,3 schwach, < 0,5 mittel)
    if p_val >= 0.05:
        befund = "Kein gesicherter Zusammenhang"
    elif abs(rho) < 0.3:
        befund = "Schwacher Zusammenhang"
    elif abs(rho) < 0.5:
        befund = "Mittlerer Zusammenhang"
    else:
        befund = "Starker Zusammenhang"
    rho_txt = f"{rho:.2f}".replace(".", ",").replace("-", "−")
    p_txt = "p < 0,001" if p_val < 0.001 else f"p = {p_val:.3f}".replace(".", ",")
    ax_sc.set_title(
        f"B) {befund} zwischen Care-Last und Teilzeit\n"
        f"Spearman ρ = {rho_txt}, {p_txt} (n = {len(valid_sc)})",
        fontfamily=STIL.TITEL, fontsize=13, fontweight="bold", loc="left", pad=10,
    )

    ax_sc.legend(loc="upper left", fontsize=8.5, frameon=True, facecolor=STIL.BG, edgecolor=STIL.BG)

    ax_sc.text(
        0.0, -0.12,
        "Querschnittskorrelation, keine Kausalität. Ob Care-Last zu Teilzeit führt\n"
        "oder umgekehrt, lässt sich aus diesen Daten nicht bestimmen.",
        transform=ax_sc.transAxes, fontsize=8.0, color=STIL.MUTED, va="top",
    )

    fig.suptitle("Care-Last und Teilzeit von Frauen in Bayern (2023)", x=0.06, y=1.0, ha="left", fontfamily=STIL.TITEL, fontsize=20, fontweight="bold", color=STIL.INK)

    fig.savefig(OUTPUT_FILE, dpi=300, bbox_inches="tight")
    plt.close(fig)

    print(f"\nGespeichert: {OUTPUT_FILE}")
    print(f"  Panel B: Spearman ρ = {rho:.2f}, p = {p_val:.3f}, n = {len(valid_sc)}")


if __name__ == "__main__":
    main()