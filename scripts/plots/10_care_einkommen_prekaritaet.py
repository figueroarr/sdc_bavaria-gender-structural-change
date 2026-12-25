"""
scripts/plots/10_care_einkommen_prekaritaet.py

Horizontaler Balkenplot zu Einkommen, Care-Infrastruktur und Prekarität
in Strukturwandelregionen — dargestellt als Cliff's δ
(Strukturwandelregionen minus übrige Kreise) mit Mann-Whitney-p-Wert.

KEINE fiktiven Fallbacks: Jede Kennzahl muss in der CSV vorhanden sein
und einen numerischen δ- und p-Wert haben. Sonst wird sie mit Warnung
übersprungen. Wenn keine Kennzahl geladen werden kann, bricht das
Skript ab.

Definition: Standardmäßig BA-Hauptdefinition "strukturwandelregion"
(konsistent mit Skript 03, 14, 16). Fallback auf "sw_inkar_quartil" nur,
wenn strukturwandelregion fehlt — mit Hinweis in Konsole und Titel.

Datenquelle: data/processed/analyse_care_einkommen_gruppen.csv (Skript 18)
Ausgabe: figures/10_care_einkommen_prekaritaet.png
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

CARE_FILE = PROCESSED_DIR / "analyse_care_einkommen_gruppen.csv"
OUTPUT_FILE = FIGURES_DIR / "10_care_einkommen_prekaritaet.png"

# Reihenfolge im Plot (von oben nach unten) — nur Kennzahl-Namen.
# Werte kommen ausschließlich aus der CSV (keine fiktiven Fallbacks mehr).
REIHENFOLGE = [
    "Einkommens-Gap 2023 in Euro (F-M)",
    "Medianeinkommen Frauen 2023 (Euro)",
    "Verdienstabstand 2023 (Frauen in % Männer)",
    "Veränd. Ambulante Pflege",
    "Veränd. Pädagogisches Personal Kitas",
    "Veränd. Betreuungsquote Vorschulkinder",
    "Veränd. Einpersonenhaushalte",
    "Veränd. Pflegebedürftige",
    "Veränd. Alleinerziehende (Leistungsberechtigte)",
    "Veränd. Pflegeheimplätze",
    "Veränd. Haushalte mit Kindern",
    "Veränd. Betreuungsquote Kleinkinder (U3)",
    "Veränd. Ganztags-Betreuung Kleinkinder",
    "Veränd. Ganztags-Betreuung Vorschulkinder",
    "Veränd. Teilzeitquote Frauen",
    "ALG-I-Gap 2023 in Euro (F-M)",
    "Veränd. Frauenanteil Grundsicherung im Alter",
    "Veränd. Langzeitarbeitslosenquote",
    "Veränd. ALG-I-Gap (F-M)",
    "Veränd. Frauenanteil SGB-II-Empfänger",
]

DIM_FARBEN = {
    "Einkommen": STIL.LILA,
    "Care": STIL.FLIEDER,
    "Prekarität": STIL.GOLD,
}


def main() -> None:
    # ------------------------------------------------------------
    # 1. Datei prüfen und laden
    # ------------------------------------------------------------
    if not CARE_FILE.exists():
        raise FileNotFoundError(
            f"Care/Einkommen/Prekarität-Datei nicht gefunden: {CARE_FILE}\n"
            f"Bitte zuerst 18_care_einkommen_prekaritaet.py ausführen."
        )

    df = pd.read_csv(CARE_FILE, sep=";")

    if "Teilmenge" not in df.columns:
        raise KeyError(
            f"Spalte 'Teilmenge' fehlt in {CARE_FILE.name}. "
            f"Vorhandene Spalten: {list(df.columns)}"
        )

    sub = df[df["Teilmenge"] == "alle Kreise"].copy()
    if sub.empty:
        raise ValueError(
            f"Keine Zeilen mit Teilmenge='alle Kreise' in {CARE_FILE.name}."
        )

    # ------------------------------------------------------------
    # 2. Spalten erkennen
    # ------------------------------------------------------------
    delta_col = next(
        (c for c in ["Cliffs delta", "cliffs_delta", "delta", "Cliff's delta"]
         if c in sub.columns),
        None,
    )
    p_col = next(
        (c for c in ["Mann-Whitney p", "p_mw", "p_wert", "p"] if c in sub.columns),
        None,
    )
    dim_col = next(
        (c for c in ["Dimension", "dimension"] if c in sub.columns),
        None,
    )
    kz_col = next(
        (c for c in ["Kennzahl", "kennzahl", "Indikator"] if c in sub.columns),
        None,
    )
    def_col = next(
        (c for c in ["Definition", "definition"] if c in sub.columns),
        None,
    )
    n_ja_col = next(
        (c for c in ["n Ja", "n_ja"] if c in sub.columns),
        None,
    )
    n_nein_col = next(
        (c for c in ["n Nein", "n_nein"] if c in sub.columns),
        None,
    )

    if delta_col is None or p_col is None:
        raise KeyError(
            f"δ-Spalte oder p-Spalte fehlt in {CARE_FILE.name}. "
            f"Vorhandene Spalten: {list(sub.columns)}"
        )
    if kz_col is None:
        raise KeyError(
            f"Kennzahl-Spalte fehlt in {CARE_FILE.name}. "
            f"Vorhandene Spalten: {list(sub.columns)}"
        )

    # ------------------------------------------------------------
    # 3. Definition wählen: strukturwandelregion (BA) bevorzugt
    # ------------------------------------------------------------
    definition_used = None
    if def_col is not None and "strukturwandelregion" in sub[def_col].unique():
        sub = sub[sub[def_col] == "strukturwandelregion"].copy()
        definition_used = "strukturwandelregion"
    elif def_col is not None and "sw_inkar_quartil" in sub[def_col].unique():
        sub = sub[sub[def_col] == "sw_inkar_quartil"].copy()
        definition_used = "sw_inkar_quartil"
        print(
            "HINWEIS: 'strukturwandelregion' nicht in der CSV — "
            "verwende stattdessen 'sw_inkar_quartil'."
        )
    else:
        print(
            "WARNUNG: Keine Definition-Spalte gefunden — verwende alle Zeilen "
            "mit Teilmenge='alle Kreise' ungefiltert."
        )

    # ------------------------------------------------------------
    # 4. Kennzahlen sammeln, fehlende/NaN überspringen (keine Fallbacks!)
    # ------------------------------------------------------------
    rows = []
    uebersprungen = []
    for kennzahl in REIHENFOLGE:
        hit = sub[sub[kz_col].astype(str).str.strip() == kennzahl]
        if hit.empty:
            uebersprungen.append((kennzahl, "nicht in CSV"))
            continue
        r = hit.iloc[0]
        d_val = pd.to_numeric(r[delta_col], errors="coerce")
        p_val = pd.to_numeric(r[p_col], errors="coerce")
        if pd.isna(d_val) or pd.isna(p_val):
            uebersprungen.append((kennzahl, "NaN in δ oder p"))
            continue
        dim_final = (
            str(r[dim_col])
            if dim_col is not None and pd.notna(r[dim_col])
            else "Care"
        )
        n_ja = int(r[n_ja_col]) if n_ja_col and pd.notna(r[n_ja_col]) else None
        n_nein = int(r[n_nein_col]) if n_nein_col and pd.notna(r[n_nein_col]) else None
        rows.append((kennzahl, dim_final, float(d_val), float(p_val), n_ja, n_nein))

    # Konsolen-Ausgabe: was geladen, was übersprungen
    print(f"\nGeladene Kennzahlen: {len(rows)}/{len(REIHENFOLGE)}")
    if uebersprungen:
        print("Übersprungen:")
        for kz, grund in uebersprungen:
            print(f"  - '{kz}'  ({grund})")

    if not rows:
        raise ValueError(
            f"Keine der {len(REIHENFOLGE)} Kennzahlen konnte geladen werden. "
            f"Prüfe, ob {CARE_FILE.name} die erwarteten Namen enthält."
        )

    # ------------------------------------------------------------
    # 5. Zeichnen
    # ------------------------------------------------------------
    plot_rows = list(reversed(rows))
    labels = [r[0] for r in plot_rows]
    dims = [r[1] for r in plot_rows]
    deltas = [r[2] for r in plot_rows]
    pvals = [r[3] for r in plot_rows]
    colors = [DIM_FARBEN.get(d, STIL.FLIEDER) for d in dims]

    fig, ax = plt.subplots(
        figsize=(13.5, max(6.5, 0.32 * len(labels) + 2.5)),
        facecolor=STIL.BG,
    )
    ax.set_facecolor(STIL.BG)
    ax.axvline(0, linestyle="--", color=STIL.INK, linewidth=1.1, zorder=2)

    y_pos = np.arange(len(labels))
    ax.barh(y_pos, deltas, height=0.68, color=colors, edgecolor="none", zorder=3)

    for idx, (d_val, p_val) in enumerate(zip(deltas, pvals)):
        d_str = f"{d_val:+.2f}"
        p_str = f"p={p_val:.2f}" if p_val >= 0.01 else "p<0.01"
        txt = f"δ={d_str} ({p_str})"
        if d_val >= 0:
            ax.text(
                d_val + 0.012, idx, txt,
                va="center", ha="left",
                fontsize=7.8, color=STIL.INK,
            )
        else:
            ax.text(
                d_val - 0.012, idx, txt,
                va="center", ha="right",
                fontsize=7.8, color=STIL.INK,
            )

    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels, fontsize=8.3, color=STIL.INK)

    # X-Achse: dynamisch um 0, plus 25 % Puffer
    max_abs = max(abs(min(deltas)), abs(max(deltas)), 0.1)
    ax.set_xlim(-max_abs * 1.25, max_abs * 1.25)

    # X-Achsen-Ticks und -Label (im Original komplett leer)
    tick_step = max(0.1, round(max_abs / 2, 1))
    ticks = np.arange(-tick_step * 2, tick_step * 2 + 1e-6, tick_step)
    ticks = ticks[np.abs(ticks) <= max_abs * 1.25]
    ax.set_xticks(ticks)
    ax.set_xticklabels([f"{t:+.1f}" if t != 0 else "0" for t in ticks],
                       fontsize=9, color=STIL.MUTED)
    ax.set_xlabel(
        "Cliff's δ (Strukturwandelregionen − übrige Kreise; 0 = kein Unterschied)",
        fontsize=10, color=STIL.INK, labelpad=8,
    )

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(STIL.MUTED)
    ax.spines["bottom"].set_color(STIL.MUTED)

    # ------------------------------------------------------------
    # 6. Titel + Subtitle (mit n pro Gruppe + Definition)
    # ------------------------------------------------------------
    titel = "Einkommen, Care-Infrastruktur und Prekarität in Strukturwandelregionen"
    if definition_used == "sw_inkar_quartil":
        titel += "  [INKAR-Quartil]"

    n_ja_sample = plot_rows[0][4]
    n_nein_sample = plot_rows[0][5]
    if n_ja_sample is not None and n_nein_sample is not None:
        if definition_used == "strukturwandelregion":
            subtitle = (
                f"Cliff's δ (Ja minus Nein) · "
                f"n = {n_ja_sample} Strukturwandelregionen vs. "
                f"{n_nein_sample} übrige Kreise · BA-Hauptdefinition"
            )
        else:
            subtitle = (
                f"Cliff's δ (Ja minus Nein) · "
                f"n = {n_ja_sample} vs. {n_nein_sample} · INKAR-Quartil"
            )
    else:
        subtitle = "Cliff's δ (Ja minus Nein)"

    ax.set_title(titel, fontfamily=STIL.TITEL, fontsize=17, fontweight="bold", loc="left",
                 color=STIL.INK, pad=30)
    ax.text(
        0.0, 1.02, subtitle,
        transform=ax.transAxes, ha="left",
        fontsize=10.5, color=STIL.MUTED,
    )

    # Legende
    legend_handles = [
        mpatches.Patch(color=DIM_FARBEN[d], label=d)
        for d in DIM_FARBEN
    ]
    ax.legend(
        handles=legend_handles,
        loc="lower right",
        fontsize=8.5,
        frameon=True,
        facecolor=STIL.BG,
        edgecolor=STIL.BG,
    )

    fig.tight_layout()
    fig.savefig(OUTPUT_FILE, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"\nGespeichert: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()