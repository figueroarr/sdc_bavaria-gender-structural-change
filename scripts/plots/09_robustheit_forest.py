"""
scripts/plots/09_robustheit_forest.py

Forest-Plot zum Robustheitsvergleich über alle verfügbaren Spezifikationen:
  1. Bivariat BA-Definition (Zeitreihe)
  2. Bivariat INKAR-Quartil
  3. Multivariat HC3-Regressionen (M1, M2, M3) bzw. ANCOVA
  4. 1:1-Matching (falls vorhanden)

Datenquellen (alle optional, aber mindestens eine muss existieren):
- data/processed/analyse_gaps_zeitreihe.csv       (Skript 16)
- data/processed/analyse_strukturwandel_inkar.csv (Skript 17)
- data/processed/analyse_kontrolle_regression.csv (Skript 19)
  oder data/processed/analyse_gaps_ancova.csv    (Skript 19)
- data/processed/analyse_kontrolle_matching.csv   (Skript 19)

Ausgabe: figures/09_robustheit_forest.png
"""
import sys
from pathlib import Path

import matplotlib.lines as mlines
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

ZR_FILE = PROCESSED_DIR / "analyse_gaps_zeitreihe.csv"
INKAR_FILE = PROCESSED_DIR / "analyse_strukturwandel_inkar.csv"
ANC_FILE = PROCESSED_DIR / "analyse_gaps_ancova.csv"
REG_FILE = PROCESSED_DIR / "analyse_kontrolle_regression.csv"
MATCH_FILE = PROCESSED_DIR / "analyse_kontrolle_matching.csv"
OUTPUT_FILE = FIGURES_DIR / "09_robustheit_forest.png"

PRIM = "Fortzugsrate-Gap Veränderung"

COL_BI = STIL.GRAU
COL_MV = STIL.FLIEDER
COL_MATCH = STIL.LILA

# Kurzlabels für die drei Regressionsmodelle
MODELL_LABEL = {
    "M1: Baseline (nur SW)": "M1 Baseline",
    "M2: + Kreistyp, LEP & Studierende": "M2 +Kontrollen",
    "M3: ANCOVA (Gap 2023 + Kontrollen)": "M3 ANCOVA",
}


def _ci_spalten(r: pd.Series):
    """Robuste CI-Spalten-Erkennung (mit/ohne Leerzeichen, groß/klein)."""
    low = next(
        (c for c in ["CI95 unten", "ci95_unten"] if c in r.index),
        None,
    )
    high = next(
        (c for c in ["CI95 oben", "ci95_oben"] if c in r.index),
        None,
    )
    return low, high


def main() -> None:
    rows = []
    sources = []
    match_info = None  # für Konsolen-Ausgabe

    # ============================================================
    # 1. Bivariat: BA-Definition (Zeitreihe)
    # ============================================================
    if ZR_FILE.exists():
        zr = pd.read_csv(ZR_FILE, sep=";")
        if "Zielgröße" not in zr.columns or "Teilmenge" not in zr.columns:
            print(f"WARNUNG: {ZR_FILE.name} hat unerwartete Spalten: {list(zr.columns)}")
        else:
            sub = zr[zr["Zielgröße"] == PRIM]
            label_map = {
                "alle Kreise": "BA-Definition: alle Kreise",
                "ohne Ausreißer": "BA-Definition: ohne Ausreißer",
                "nur Landkreise": "BA-Definition: nur Landkreise",
            }
            n_before = len(rows)
            for tm, prefix in label_map.items():
                hit = sub[sub["Teilmenge"] == tm]
                if hit.empty:
                    continue
                r = hit.iloc[0]
                rows.append({
                    "label": f"{prefix} (n={int(r['n Strukturwandel'])})",
                    "est": float(r["Differenz (Mittel)"]),
                    "low": float(r["CI95 unten"]),
                    "high": float(r["CI95 oben"]),
                    "typ": "bivariat",
                })
            if len(rows) > n_before:
                sources.append(f"BA-Bivariat: {len(rows) - n_before} Spezifikationen")
    else:
        print(f"HINWEIS: {ZR_FILE.name} fehlt — BA-Bivariat wird übersprungen.")

    # ============================================================
    # 2. Bivariat: INKAR-Quartil
    # ============================================================
    if INKAR_FILE.exists():
        ink = pd.read_csv(INKAR_FILE, sep=";")
        required = {"Zielgröße", "Definition", "Teilmenge", "Differenz (Mittel)",
                    "CI95 unten", "CI95 oben", "n Ja"}
        if not required.issubset(ink.columns):
            print(
                f"WARNUNG: {INKAR_FILE.name} hat unerwartete Spalten. "
                f"Fehlend: {required - set(ink.columns)}"
            )
        else:
            sub = ink[(ink["Zielgröße"] == PRIM)
                      & (ink["Definition"] == "sw_inkar_quartil")]
            label_map = {
                "alle Kreise": "INKAR-Quartil: alle Kreise",
                "ohne Ausreißer": "INKAR-Quartil: ohne Ausreißer",
                "nur Landkreise": "INKAR-Quartil: nur Landkreise",
            }
            n_before = len(rows)
            for tm, prefix in label_map.items():
                hit = sub[sub["Teilmenge"] == tm]
                if hit.empty:
                    continue
                r = hit.iloc[0]
                rows.append({
                    "label": f"{prefix} (n={int(r['n Ja'])})",
                    "est": float(r["Differenz (Mittel)"]),
                    "low": float(r["CI95 unten"]),
                    "high": float(r["CI95 oben"]),
                    "typ": "bivariat",
                })
            if len(rows) > n_before:
                sources.append(f"INKAR-Bivariat: {len(rows) - n_before} Spezifikationen")
    else:
        print(f"HINWEIS: {INKAR_FILE.name} fehlt — INKAR-Bivariat wird übersprungen.")

    # ============================================================
    # 3. Multivariat: HC3-Regression (bevorzugt) oder ANCOVA (Fallback)
    # ============================================================
    reg_used = False
    if REG_FILE.exists():
        reg = pd.read_csv(REG_FILE, sep=";")
        if not {"term", "Modell", "Teilmenge"}.issubset(reg.columns):
            print(
                f"WARNUNG: {REG_FILE.name} hat unerwartete Spalten. "
                f"Vorhanden: {list(reg.columns)}"
            )
        else:
            sw_terms = reg[reg["term"].astype(str).str.startswith("Strukturwandel")]
            n_before = len(rows)
            for _, r in sw_terms.iterrows():
                mod_full = str(r["Modell"])
                tm = str(r["Teilmenge"])
                mod_short = MODELL_LABEL.get(mod_full, mod_full.split(":")[0].strip())
                lbl = f"{mod_short} ({tm})" if tm else mod_short
                low_col, high_col = _ci_spalten(r)
                if low_col is None or high_col is None or pd.isna(r["koeff"]):
                    continue
                rows.append({
                    "label": lbl,
                    "est": float(r["koeff"]),
                    "low": float(r[low_col]),
                    "high": float(r[high_col]),
                    "typ": "multivariat",
                })
            if len(rows) > n_before:
                sources.append(f"HC3-Regression: {len(rows) - n_before} Spezifikationen")
                reg_used = True

    if not reg_used and ANC_FILE.exists():
        anc = pd.read_csv(ANC_FILE, sep=";")
        if not {"Zielgröße", "Teilmenge", "term"}.issubset(anc.columns):
            print(
                f"WARNUNG: {ANC_FILE.name} hat unerwartete Spalten. "
                f"Vorhanden: {list(anc.columns)}"
            )
        else:
            sub = anc[
                (anc["Zielgröße"] == "Fortzugsrate-Gap 2023")
                & (anc["term"].astype(str).str.startswith("Strukturwandel"))
            ]
            n_before = len(rows)
            for _, r in sub.iterrows():
                low_col, high_col = _ci_spalten(r)
                if low_col is None or high_col is None or pd.isna(r["koeff"]):
                    continue
                rows.append({
                    "label": f"ANCOVA ({r['Teilmenge']})",
                    "est": float(r["koeff"]),
                    "low": float(r[low_col]),
                    "high": float(r[high_col]),
                    "typ": "multivariat",
                })
            if len(rows) > n_before:
                sources.append(f"ANCOVA: {len(rows) - n_before} Spezifikationen")

    if not reg_used and not ANC_FILE.exists():
        print(f"HINWEIS: Weder {REG_FILE.name} noch {ANC_FILE.name} vorhanden — "
              f"Multivariat wird übersprungen.")

    # ============================================================
    # 4. 1:1-Matching
    # ============================================================
    if MATCH_FILE.exists():
        mt = pd.read_csv(MATCH_FILE, sep=";")
        # Falls eine Zielgröße-Spalte existiert, nur Fortzug wählen
        if "Zielgröße" in mt.columns:
            hit = mt[mt["Zielgröße"].astype(str).str.contains("Fortzug", na=False)]
        else:
            hit = mt

        if not hit.empty:
            r = hit.iloc[0]
            est_col = next(
                (c for c in ["diff_mittel", "Differenz (Mittel)", "koeff", "differenz"]
                 if c in r.index),
                None,
            )
            low_col, high_col = _ci_spalten(r)
            # n: zuerst n_ja (Standard in analyse_kontrolle_matching.csv),
            # dann alte Kandidaten
            n_col = next(
                (c for c in ["n_ja", "n Paare", "n_paare", "n"] if c in r.index),
                None,
            )

            if est_col is not None and low_col is not None and high_col is not None \
                    and pd.notna(r[est_col]):
                n_p = int(r[n_col]) if n_col is not None and pd.notna(r[n_col]) else None
                label = (
                    f"1:1-Matching Landkreise (n={n_p} Paare)"
                    if n_p is not None
                    else "1:1-Matching Landkreise"
                )
                rows.append({
                    "label": label,
                    "est": float(r[est_col]),
                    "low": float(r[low_col]),
                    "high": float(r[high_col]),
                    "typ": "matching",
                })
                sources.append(f"Matching: {n_p} Paare" if n_p else "Matching: 1 Spezifikation")
                match_info = f"Matching-Spalten: {list(mt.columns)}"
        else:
            print(f"HINWEIS: {MATCH_FILE.name} enthält keine Fortzugs-Zeile.")
    else:
        print(f"HINWEIS: {MATCH_FILE.name} fehlt — Matching wird übersprungen.")
        match_info = f"Matching-Datei fehlt: {MATCH_FILE.name}"

    # ============================================================
    # 5. Prüfen
    # ============================================================
    if not rows:
        raise ValueError(
            "Keine Robustheits-Ergebnisse in den CSV-Dateien gefunden. "
            "Mindestens eine von: "
            f"{[p.name for p in [ZR_FILE, INKAR_FILE, REG_FILE, ANC_FILE, MATCH_FILE]]}"
        )

    df_plot = pd.DataFrame(rows).iloc[::-1].reset_index(drop=True)
    n_specs = len(df_plot)

    color_map = {
        "bivariat": COL_BI,
        "multivariat": COL_MV,
        "matching": COL_MATCH,
    }

    # ============================================================
    # 6. Zeichnen
    # ============================================================
    title = (
        "Robustheitsvergleich: Strukturwandel und Veränderung des "
        f"Fortzugsrate-Gaps (2013–2023), {n_specs} Spezifikationen"
    )

    # Höhe dynamisch: ~0,42 Zoll pro Zeile + Grundhöhe
    fig_h = max(5.8, 0.42 * n_specs + 2.5)
    fig, ax = plt.subplots(figsize=(11.5, fig_h), facecolor=STIL.BG)
    ax.set_facecolor(STIL.BG)
    ax.grid(True, linestyle=":", linewidth=0.6, color=STIL.LINIE, zorder=0)
    ax.axvline(0, linestyle="--", color=STIL.MUTED, linewidth=1.1, zorder=2)

    for idx, r in df_plot.iterrows():
        col = color_map.get(r["typ"], COL_BI)
        ax.errorbar(
            x=r["est"], y=idx,
            xerr=[[r["est"] - r["low"]], [r["high"] - r["est"]]],
            fmt="o", color=col, ecolor=col,
            elinewidth=1.8, capsize=4, capthick=1.5, markersize=6.5,
            zorder=4,
        )
        txt = f"{r['est']:+.2f} [{r['low']:.1f}; {r['high']:.1f}]"
        ax.text(
            r["high"] + 0.55, idx, txt,
            va="center", ha="left", fontsize=8.2, color=STIL.INK,
        )

    ax.set_yticks(range(len(df_plot)))
    ax.set_yticklabels(df_plot["label"], fontsize=9.0, color=STIL.INK)

    xmin = min(-22.0, float(df_plot["low"].min()) - 3.0)
    xmax = max(16.0, float(df_plot["high"].max()) + 9.5)
    ax.set_xlim(xmin, xmax)

    ax.set_xlabel(
        "Strukturwandelregionen − übrige Kreise: Veränderung des "
        "Fortzugsrate-Gaps (je 1.000 Ew., 95-%-KI)",
        fontsize=9.8, color=STIL.INK,
    )
    ax.set_title(title, fontfamily=STIL.TITEL, fontsize=13.5, fontweight="bold", color=STIL.INK, pad=14, loc="left", x=-0.27)

    legend_handles = [
        mlines.Line2D([], [], color=COL_BI, marker="o", lw=1.8,
                      label="Bivariat (Zeitreihe)"),
        mlines.Line2D([], [], color=COL_MV, marker="o", lw=1.8,
                      label="Multivariat (HC3)"),
        mlines.Line2D([], [], color=COL_MATCH, marker="o", lw=1.8,
                      label="Matching"),
    ]
    ax.legend(
        handles=legend_handles, loc="lower left",
        fontsize=8.3, frameon=True,
        facecolor=STIL.BG, edgecolor=STIL.BG,
    )

    fig.tight_layout()
    fig.savefig(OUTPUT_FILE, dpi=300, bbox_inches="tight")
    plt.close(fig)

    # ============================================================
    # 7. Konsolen-Zusammenfassung
    # ============================================================
    print(f"\nGespeichert: {OUTPUT_FILE}")
    print(f"  Zeilen im Plot: {n_specs}")
    print("  Quellen:")
    for s in sources:
        print(f"    - {s}")
    if match_info:
        print(f"  {match_info}")


if __name__ == "__main__":
    main()