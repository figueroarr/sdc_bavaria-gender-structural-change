"""
scripts/plots/01_datenverfuegbarkeit.py

Erzeugt die Abbildung zur Datenverfügbarkeit im Überblick (thematische
Verteilung sowie Anteil geschlechterdifferenzierter vs. Gesamtwert-Indikatoren)
und speichert sie unter `figures/01_datenverfuegbarkeit.png`.

Datenquelle: data/processed/analyse_datenluecken.csv (aus Skript 08).
"""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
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

INPUT_FILE = PROCESSED_DIR / "analyse_datenluecken.csv"
OUTPUT_FILE = FIGURES_DIR / "01_datenverfuegbarkeit.png"

# Reihenfolge der Themen im oberen Balkendiagramm
THEMEN_ORDER = ["Raum", "Demografie", "Mobilität", "Bildung", "Geschlecht"]


def main() -> None:
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Datenlücken-Datei nicht gefunden: {INPUT_FILE}\n"
            f"Bitte zuerst 08_analysiere_datenluecken.py ausführen."
        )

    df = pd.read_csv(INPUT_FILE, sep=";")

    # Spalten flexibel erkennen, aber bei fehlenden Spalten hart abbrechen
    dim_col = next(
        (c for c in ["dimension", "Dimension", "themenfeld", "bereich"] if c in df.columns),
        None,
    )
    diff_col = next(
        (c for c in ["geschlechterdifferenziert", "geschlechtsspezifisch", "mit_geschlecht"] if c in df.columns),
        None,
    )
    ges_col = next(
        (c for c in ["nur gesamt", "nur_gesamt", "gesamt_only", "ohne_geschlecht"] if c in df.columns),
        None,
    )

    if dim_col is None:
        raise KeyError(
            f"Keine Dimensionsspalte in {INPUT_FILE.name}. "
            f"Vorhandene Spalten: {list(df.columns)}"
        )
    if diff_col is None or ges_col is None:
        raise KeyError(
            f"Spalten '{diff_col}' und '{ges_col}' müssen beide vorhanden sein. "
            f"Vorhandene Spalten: {list(df.columns)}"
        )

    # Gesamtzahlen datengetrieben
    n_diff = int(df[diff_col].fillna(0).sum())
    n_ges = int(df[ges_col].fillna(0).sum())
    gesamt_n = n_diff + n_ges
    if gesamt_n == 0:
        raise ValueError(f"Keine Indikatoren in {INPUT_FILE.name} gefunden.")

    pct_diff = round(n_diff / gesamt_n * 100)
    pct_ges = 100 - pct_diff

    # Themen-Mapping (explizit, keine Schlüsselwortsuche)
    def map_label(val: str) -> str:
        low = str(val).lower()
        if "raum" in low or "struktur" in low:
            return "Raum"
        if "demograf" in low or "bevölker" in low:
            return "Demografie"
        if "wander" in low or "mobilität" in low:
            return "Mobilität"
        if "bild" in low or "ausbild" in low or "arbeit" in low:
            return "Bildung"
        if "geschlecht" in low or "gleichstell" in low:
            return "Geschlecht"
        return str(val)

    df = df.copy()
    df["_gesamt_ind"] = df[diff_col].fillna(0) + df[ges_col].fillna(0)
    df["_kurz"] = df[dim_col].apply(map_label)

    # Aggregation pro Kurzlabel, nur Themen mit > 0 Indikatoren
    by_kurz = (
        df.groupby("_kurz", as_index=False)["_gesamt_ind"]
          .sum()
    )
    by_kurz = by_kurz[by_kurz["_gesamt_ind"] > 0]

    if by_kurz.empty:
        raise ValueError(
            f"Keine Dimension mit Indikatoren > 0 in {INPUT_FILE.name}. "
            f"Dimensionen: {df[dim_col].tolist()}"
        )

    # Reihenfolge: bekannte Themen zuerst, dann Rest
    ordered_rows = []
    for k in THEMEN_ORDER:
        hit = by_kurz.loc[by_kurz["_kurz"] == k, "_gesamt_ind"]
        if not hit.empty:
            ordered_rows.append((k, int(round(hit.iloc[0]))))
    for _, row in by_kurz.iterrows():
        if row["_kurz"] not in THEMEN_ORDER:
            ordered_rows.append((str(row["_kurz"]), int(round(row["_gesamt_ind"]))))

    labels_top = [x[0] for x in ordered_rows]
    vals_top = [x[1] for x in ordered_rows]

    # ============================================================
    # Abbildung
    # ============================================================
    fig = plt.figure(figsize=(11.5, 7.6), facecolor=STIL.BG)
    gs = fig.add_gridspec(2, 1, height_ratios=[1.25, 0.95], hspace=0.52)

    # --- Oben: thematische Verteilung
    ax1 = fig.add_subplot(gs[0])
    ax1.set_facecolor(STIL.BG)
    bars = ax1.bar(labels_top, vals_top, color=STIL.LILA, width=0.45, edgecolor="none")
    for bar, v in zip(bars, vals_top):
        ax1.text(
            bar.get_x() + bar.get_width() / 2,
            v + max(vals_top) * 0.04,
            f"{v}",
            ha="center",
            va="bottom",
            fontsize=13,
            fontweight="bold",
            color=STIL.INK,
        )
    ax1.set_ylim(0, max(vals_top) * 1.25)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.spines["left"].set_visible(False)
    ax1.spines["bottom"].set_color(STIL.LINIE)
    ax1.set_yticks([])
    ax1.tick_params(axis="x", length=0, labelsize=10.5, labelcolor=STIL.INK, pad=8)
    ax1.set_title(
        "01 · THEMATISCHE VERTEILUNG (ANZAHL DER INDIKATOREN)",
        loc="left",
        fontsize=9.5,
        fontweight="bold",
        color=STIL.MUTED,
        pad=12,
    )

    # --- Unten: Geschlechterdifferenzierung
    ax2 = fig.add_subplot(gs[1])
    ax2.set_facecolor(STIL.BG)
    ax2.barh([0], [pct_diff], color=STIL.LILA, height=0.55)
    ax2.barh([0], [pct_ges], left=[pct_diff], color=STIL.HELLGRAU, height=0.55)

    ax2.text(
        pct_diff / 2,
        0,
        f"{pct_diff} %",
        ha="center",
        va="center",
        fontsize=18,
        fontweight="bold",
        color=STIL.WEISS,
    )
    ax2.text(
        pct_diff + pct_ges / 2,
        0,
        f"{pct_ges} %",
        ha="center",
        va="center",
        fontsize=18,
        fontweight="bold",
        color=STIL.INK,
    )

    ax2.set_xlim(0, 100)
    ax2.set_ylim(-0.6, 0.75)
    ax2.axis("off")
    ax2.text(
        0.0,
        1.08,
        "02 · GESCHLECHTERDIFFERENZIERUNG",
        transform=ax2.transAxes,
        fontsize=9.5,
        fontweight="bold",
        color=STIL.MUTED,
    )
    ax2.text(
        0.0,
        0.86,
        f"Anteil der Indikatoren mit geschlechtsspezifischen Daten (n={gesamt_n})",
        transform=ax2.transAxes,
        fontsize=11,
        fontweight="bold",
        color=STIL.INK,
    )

    ax2.plot([0.01], [-0.48], marker="s", markersize=9, color=STIL.LILA,
             linestyle="None", transform=ax2.transAxes, clip_on=False)
    ax2.text(0.025, -0.48, "Geschlechterdifferenziert (Frauen & Männer getrennt)",
             va="center", fontsize=9.2, color=STIL.MUTED, transform=ax2.transAxes)

    ax2.plot([0.62], [-0.48], marker="s", markersize=9, color=STIL.HELLGRAU,
             linestyle="None", transform=ax2.transAxes, clip_on=False)
    ax2.text(0.635, -0.48, "Nur Gesamtwerte (keine Trennung)",
             va="center", fontsize=9.2, color=STIL.MUTED, transform=ax2.transAxes)

    ax2.text(
        0.0,
        -0.78,
        'Hinweis: "Geschlechterdifferenziert" bedeutet, dass der Indikator entweder getrennte Werte für Frauen und Männer oder einen Frauenanteil\n'
        f'ausweist. Bei den übrigen {pct_ges} % der Indikatoren (z.B. Einwohnerdichte oder Bodenfläche) liegen nur Gesamtwerte vor.',
        va="top",
        fontsize=8.5,
        color=STIL.MUTED,
        transform=ax2.transAxes,
    )

    fig.suptitle(
        "Datenverfügbarkeit im Überblick",
        x=0.125,
        y=0.985,
        ha="left",
        fontsize=20,
        fontfamily=STIL.TITEL,
        fontweight="bold",
        color=STIL.INK,
    )

    fig.savefig(OUTPUT_FILE, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Gespeichert: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()