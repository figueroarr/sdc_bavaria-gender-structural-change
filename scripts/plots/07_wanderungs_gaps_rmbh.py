"""
scripts/plots/07_wanderungs_gaps_rmbh.py

Erzeugt die Abbildung zu den Gender-Gaps der Zu- und Fortzugsrate nach
RmbH-Status (Raum mit besonderem Handlungsbedarf: Nein vs. Ja,
Frauen − Männer je 1.000 Einwohner:innen).

Datenquellen:
- data/processed/analyse_gaps_kreise.csv (Skript 07) — Spalten
  gap_Fortzugsrate, gap_Zuzugsrate
- data/processed/inkar_bayern_2023_master_final.csv (Skript 13) — Spalte rmbh
  (optional; ohne Master wird rmbh direkt aus dem Gap-File gelesen, falls vorhanden)

Ausgabe: figures/07_wanderungs_gaps_rmbh.png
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
OUTPUT_FILE = FIGURES_DIR / "07_wanderungs_gaps_rmbh.png"

WANDER_SPALTEN = [
    ("gap_Fortzugsrate", "Fortzugsrate"),
    ("gap_Zuzugsrate", "Zuzugsrate"),
]

PALETTE = {"Nein": STIL.FLIEDER, "Ja": STIL.LILA}
LEGEND_LABEL = {
    "Nein": "Ohne besonderen Handlungsbedarf (RmbH: Nein)",
    "Ja": "Raum mit besonderem Handlungsbedarf (RmbH: Ja)",
}


def norm_rmbh(val):
    if pd.isna(val):
        return None
    s = str(val).strip().lower()
    if s in {"ja", "yes", "true", "1", "rmbh"}:
        return "Ja"
    if s in {"nein", "no", "false", "0", "kein"}:
        return "Nein"
    return str(val).strip()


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
    # 2. Master laden (optional, für rmbh-Spalte)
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
            f"rmbh-Spalte wird direkt aus {GAPS_FILE.name} gelesen (falls vorhanden)."
        )

    # ------------------------------------------------------------
    # 3. RmbH-Spalte finden
    # ------------------------------------------------------------
    rmbh_col = next(
        (c for c in ["rmbh", "RmbH", "raum_mit_besonderem_handlungsbedarf"] if c in df.columns),
        None,
    )
    if rmbh_col is None:
        raise KeyError(
            f"Keine Spalte für RmbH gefunden. "
            f"Vorhandene Spalten: {list(df.columns)}"
        )

    df = df.copy()
    df["_rmbh"] = df[rmbh_col].apply(norm_rmbh)

    if df["_rmbh"].isna().all():
        raise ValueError(
            f"Spalte '{rmbh_col}' enthält nur NaN. Prüfe, ob der Master korrekt "
            f"mit StMWi-Raumstruktur gemergt wurde (Skript 13)."
        )

    unbekannt = sorted(set(df["_rmbh"].dropna()) - {"Ja", "Nein"})
    if unbekannt:
        print(f"WARNUNG: Unbekannte RmbH-Werte (werden ignoriert): {unbekannt}")

    # ------------------------------------------------------------
    # 4. Wanderungs-Gap-Spalten prüfen
    # ------------------------------------------------------------
    verfuegbar = [(col, label) for col, label in WANDER_SPALTEN if col in df.columns]
    if not verfuegbar:
        # enger Fallback: nur gap_-Spalten mit Wanderungsbezug
        fallback_cols = [
            c for c in df.columns
            if c.startswith("gap_")
            and any(k in c.lower() for k in ("fortzug", "zuzug", "wander"))
        ]
        if not fallback_cols:
            raise KeyError(
                "Keine Wanderungs-Gap-Spalten gefunden. Erwartet mindestens eine von:\n"
                + "\n".join(f"  - {c}" for c, _ in WANDER_SPALTEN)
                + f"\nVorhandene Spalten: {list(df.columns)}"
            )
        verfuegbar = [
            (c, c.replace("gap_", "").strip()) for c in fallback_cols
        ]
        print(f"HINWEIS: Standard-Spalten fehlen, nutze Fallback: {fallback_cols}")

    print(f"Gezeichnete Wanderungs-Gaps: {[c for c, _ in verfuegbar]}")
    print(f"RmbH-Gruppen: {df['_rmbh'].value_counts().to_dict()}")

    # ------------------------------------------------------------
    # 5. Zeichnen
    # ------------------------------------------------------------
    gruppen = ["Nein", "Ja"]

    fig, ax = plt.subplots(figsize=(12.5, 6.4), facecolor=STIL.BG)
    ax.set_facecolor(STIL.BG)
    ax.grid(axis="y", color=STIL.LINIE, linewidth=1.0, zorder=0)

    rng = np.random.default_rng(42)
    x_ticks = []
    group_gap = 1.45
    item_offset = 0.24

    # n = Zahl der Kreise (nicht der Punkte über beide Indikatoren)
    gap_cols = [c for c, _ in verfuegbar]
    n_per_group = {
        g: int(df.loc[df["_rmbh"] == g, gap_cols].notna().any(axis=1).sum()) for g in gruppen
    }
    for idx_g, (col, label) in enumerate(verfuegbar):
        center = idx_g * group_gap
        x_ticks.append((center, label))

        for idx_r, grp in enumerate(gruppen):
            pos = center + (-item_offset if idx_r == 0 else item_offset)
            vals = pd.to_numeric(
                df.loc[df["_rmbh"] == grp, col], errors="coerce"
            ).dropna().to_numpy()
            if len(vals) == 0:
                continue

            col_hex = PALETTE[grp]

            jitter = rng.uniform(-0.04, 0.04, size=len(vals))
            ax.scatter(
                np.full(len(vals), pos - 0.13) + jitter,
                vals,
                s=18,
                color=col_hex,
                alpha=0.92,
                zorder=3,
            )

            bp = ax.boxplot(
                [vals],
                positions=[pos + 0.04],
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
    ax.set_xticklabels([t[1] for t in x_ticks], fontsize=10, color=STIL.MUTED)
    ax.set_xlabel("Indikator", fontsize=11, color=STIL.MUTED, labelpad=10)
    ax.set_ylabel("Frauen − Männer (je 1.000 Ew.)", fontsize=11, color=STIL.MUTED, labelpad=10)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.spines["bottom"].set_visible(False)
    ax.tick_params(axis="both", length=0, labelsize=9.5, labelcolor=STIL.MUTED)

    # Legende mit ausgeschriebenen Labels
    handles = [
        mpatches.Patch(
            facecolor=PALETTE[g], edgecolor=PALETTE[g], alpha=0.65,
            label=f"{LEGEND_LABEL[g]} ({n_per_group[g]} Kreise)",
        )
        for g in gruppen
    ]
    leg = ax.legend(
        handles=handles,
        title="Raum mit besonderem Handlungsbedarf (RmbH)",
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