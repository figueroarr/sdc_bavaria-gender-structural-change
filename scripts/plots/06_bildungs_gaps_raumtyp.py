"""
scripts/plots/06_bildungs_gaps_raumtyp.py

Erzeugt die Abbildung zu den Bildungs-Gaps nach LEP-Gebietskategorie
(Verdichtungsraum VR vs. Ländlicher Raum LR, Frauen − Männer in Pp).

Datenquellen:
- data/processed/analyse_gaps_kreise.csv (Skript 07) — Spalten
  gap_Schulabgänger mit {allgemeiner Hochschulreife, mittlerem Abschluss,
  Hauptschulabschluss, ohne Abschluss}
- data/processed/inkar_bayern_2023_master_final.csv (Skript 13) — Spalte
  lep_gebietskategorie (optional; ohne Master wird nur nach gap gruppiert,
  wenn LEP im Gap-File vorhanden ist)

Ausgabe: figures/06_bildungs_gaps_raumtyp.png
"""
import sys
from pathlib import Path

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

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

GAPS_FILE = PROCESSED_DIR / "analyse_gaps_kreise.csv"
MASTER_FILE = PROCESSED_DIR / "inkar_bayern_2023_master_final.csv"
OUTPUT_FILE = FIGURES_DIR / "06_bildungs_gaps_raumtyp.png"

BILDUNGS_SPALTEN = [
    ("gap_Schulabgänger mit allgemeiner Hochschulreife", "mit allgemeiner Hochschulreife"),
    ("gap_Schulabgänger mit mittlerem Abschluss", "mit mittlerem Abschluss"),
    ("gap_Schulabgänger mit Hauptschulabschluss", "mit Hauptschulabschluss"),
    ("gap_Schulabgänger ohne Abschluss", "ohne Abschluss"),
]

PALETTE = {"VR": STIL.LILA, "LR": STIL.GOLD}
LEGEND_LABEL = {"VR": "Verdichtungsraum (VR)", "LR": "Ländlicher Raum (LR)"}


def norm_lep(v):
    if pd.isna(v):
        return None
    s = str(v).strip()
    if "vr" in s.lower() or "verdicht" in s.lower():
        return "VR"
    if "lr" in s.lower() or "ländl" in s.lower() or "laendl" in s.lower():
        return "LR"
    return s


def main() -> None:
    # ------------------------------------------------------------
    # 1. Gap-Datei laden (Pflicht)
    # ------------------------------------------------------------
    if not GAPS_FILE.exists():
        raise FileNotFoundError(
            f"Gap-Datei nicht gefunden: {GAPS_FILE}\n"
            f"Bitte zuerst 07_analysiere_gender_gaps.py ausführen."
        )

    gaps = pd.read_csv(GAPS_FILE, sep=";", dtype={"Kennziffer": str})
    gaps["Kennziffer"] = gaps["Kennziffer"].str.zfill(5)

    # ------------------------------------------------------------
    # 2. Master laden (optional, für LEP-Spalte)
    # ------------------------------------------------------------
    if MASTER_FILE.exists():
        master = pd.read_csv(MASTER_FILE, sep=";", dtype={"Kennziffer": str})
        master["Kennziffer"] = master["Kennziffer"].str.zfill(5)
        overlap = [c for c in master.columns if c in gaps.columns and c != "Kennziffer"]
        df = gaps.merge(master.drop(columns=overlap), on="Kennziffer", how="left")
    else:
        df = gaps
        print(
            f"HINWEIS: {MASTER_FILE.name} nicht gefunden — "
            f"LEP-Spalte wird direkt aus {GAPS_FILE.name} gelesen (falls vorhanden)."
        )

    # ------------------------------------------------------------
    # 3. LEP-Spalte finden
    # ------------------------------------------------------------
    lep_col = next(
        (c for c in ["lep_gebietskategorie", "LEP_Gebietskategorie", "raumtyp", "lep"]
         if c in df.columns),
        None,
    )
    if lep_col is None:
        raise KeyError(
            f"Keine Spalte für LEP-Gebietskategorie gefunden. "
            f"Vorhandene Spalten: {list(df.columns)}"
        )

    df = df.copy()
    df["_lep"] = df[lep_col].apply(norm_lep)

    if df["_lep"].isna().all():
        raise ValueError(
            f"Spalte '{lep_col}' enthält nur NaN. Prüfe, ob der Master korrekt "
            f"mit StMWi-Raumstruktur gemergt wurde (Skript 13)."
        )

    unbekannt = sorted(set(df["_lep"].dropna()) - {"VR", "LR"})
    if unbekannt:
        print(f"WARNUNG: Unbekannte LEP-Werte (werden ignoriert): {unbekannt}")

    # ------------------------------------------------------------
    # 4. Bildungs-Gap-Spalten prüfen
    # ------------------------------------------------------------
    verfuegbar = [(col, label) for col, label in BILDUNGS_SPALTEN if col in df.columns]
    if not verfuegbar:
        # enger Fallback: nur Spalten, die explizit als Schulabgänger-Gap markiert sind
        fallback_cols = [
            c for c in df.columns
            if c.startswith("gap_Schulabgänger")
        ]
        if not fallback_cols:
            raise KeyError(
                "Keine Bildungs-Gap-Spalten gefunden. Erwartet mindestens eine von:\n"
                + "\n".join(f"  - {c}" for c, _ in BILDUNGS_SPALTEN)
                + f"\nVorhandene Spalten: {list(df.columns)}"
            )
        verfuegbar = [
            (c, c.replace("gap_Schulabgänger ", "").strip()) for c in fallback_cols
        ]
        print(f"HINWEIS: Standard-Spalten fehlen, nutze Fallback: {fallback_cols}")

    print(f"Gezeichnete Bildungs-Gaps: {[c for c, _ in verfuegbar]}")
    print(f"LEP-Gruppen: {df['_lep'].value_counts().to_dict()}")

    # ------------------------------------------------------------
    # 5. Zeichnen
    # ------------------------------------------------------------
    raumtypen = ["VR", "LR"]

    fig, ax = plt.subplots(figsize=(13.0, 6.6), facecolor=STIL.BG)
    ax.set_facecolor(STIL.BG)
    ax.grid(axis="y", color=STIL.LINIE, linewidth=1.0, zorder=0)

    rng = np.random.default_rng(42)
    x_positions = []
    x_ticks = []
    group_gap = 1.65
    item_offset = 0.24

    # n = Zahl der Kreise (nicht der Punkte über alle Abschlüsse)
    gap_cols = [c for c, _ in verfuegbar]
    n_per_group = {
        r: int(df.loc[df["_lep"] == r, gap_cols].notna().any(axis=1).sum()) for r in raumtypen
    }
    for idx_g, (col, label) in enumerate(verfuegbar):
        center = idx_g * group_gap
        x_ticks.append((center, label))

        for idx_r, rtyp in enumerate(raumtypen):
            pos = center + (-item_offset if idx_r == 0 else item_offset)
            vals = pd.to_numeric(
                df.loc[df["_lep"] == rtyp, col], errors="coerce"
            ).dropna().to_numpy()
            if len(vals) == 0:
                continue

            col_hex = PALETTE[rtyp]

            # Punkte links neben den Boxplot setzen
            jitter = rng.uniform(-0.045, 0.045, size=len(vals))
            ax.scatter(
                np.full(len(vals), pos - 0.14) + jitter,
                vals,
                s=18,
                color=col_hex,
                alpha=0.9,
                zorder=3,
            )

            bp = ax.boxplot(
                [vals],
                positions=[pos + 0.03],
                widths=0.22,
                patch_artist=True,
                showfliers=False,
                zorder=4,
            )
            for box in bp["boxes"]:
                box.set_facecolor(col_hex)
                box.set_alpha(0.35)
                box.set_edgecolor(col_hex)
                box.set_linewidth(1.5)
            for median in bp["medians"]:
                median.set_color(col_hex)
                median.set_linewidth(1.8)
            for whisker in bp["whiskers"]:
                whisker.set_color(col_hex)
                whisker.set_linewidth(1.4)
            for cap in bp["caps"]:
                cap.set_color(col_hex)
                cap.set_linewidth(1.4)

    ax.set_xticks([t[0] for t in x_ticks])
    ax.set_xticklabels([t[1] for t in x_ticks], fontsize=9.8, color=STIL.MUTED)
    ax.set_xlabel("Schulabschluss", fontsize=11, color=STIL.MUTED, labelpad=10)
    ax.set_ylabel("Frauen − Männer (Pp)", fontsize=11, color=STIL.MUTED, labelpad=10)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.spines["bottom"].set_visible(False)
    ax.tick_params(axis="both", length=0, labelsize=9.5, labelcolor=STIL.MUTED)

    # Legende mit ausgeschriebenen Labels
    handles = [
        mpatches.Patch(
            facecolor=PALETTE[r], edgecolor=PALETTE[r], alpha=0.55,
            label=f"{LEGEND_LABEL[r]} ({n_per_group[r]} Kreise)",
        )
        for r in raumtypen
    ]
    leg = ax.legend(
        handles=handles,
        title="LEP-Gebietskategorie",
        loc="upper left",
        bbox_to_anchor=(1.01, 0.96),
        frameon=False,
        fontsize=9.5,
        title_fontsize=10,
    )
    leg._legend_box.align = "left"

    fig.tight_layout()
    fig.savefig(OUTPUT_FILE, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Gespeichert: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()