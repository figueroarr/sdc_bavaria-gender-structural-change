"""
scripts/plots/17_zve_zeitvergleich.py
"""
import sys
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[2]

PLOTS_DIR = Path(__file__).resolve().parent
if str(PLOTS_DIR) not in sys.path:
    sys.path.insert(0, str(PLOTS_DIR))
import praesentation_stil as STIL

STIL.aktivieren()
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
FIGURES_DIR = PROJECT_ROOT / "figures"
FIGURES_DIR.mkdir(parents=True, exist_ok=True)

FILE_2013 = PROCESSED_DIR / "zve_2012_2013_bereinigt.csv"
FILE_2022 = PROCESSED_DIR / "zve_2022_bereinigt.csv"
OUTPUT_FILE = FIGURES_DIR / "17_zve_zeitvergleich.png"

# Farben
COL_FRAUEN_22 = STIL.LILA      # Dunkles Lila (2022)
COL_FRAUEN_13 = STIL.FLIEDER   # Helles Lila (2012/13)
COL_MAENNER_22 = STIL.GRAU     # Dunkles Grau (2022)
COL_MAENNER_13 = STIL.HELLGRAU # Helles Grau (2012/13)
TRACK_COL = STIL.WEISS         # Hintergrund-Ring
INK = STIL.INK

MAX_MIN = 300.0             # 300 Min. = voller Kreis
FULL_SPAN = 2 * np.pi       # Bei Bedarf 1.5 * np.pi für 270°-Bogen


def draw_radial_circle(ax, title: str, frauen_val: float, maenner_val: float, col_f: str, col_m: str):
    ax.set_theta_zero_location("N")
    ax.set_theta_direction(-1)
    ax.set_ylim(0, 1.15)
    ax.set_axis_off()

    # Außen = Frauen, Innen = Männer
    rings = [
        ("Frauen", frauen_val, col_f, 0.72, 0.16),
        ("Männer", maenner_val, col_m, 0.48, 0.16),
    ]

    for label, val, color, r_bottom, ring_h in rings:
        angle = np.clip(val / MAX_MIN, 0, 1) * FULL_SPAN

        # Hintergrund-Track
        ax.bar(
            x=0,
            height=ring_h,
            width=FULL_SPAN,
            bottom=r_bottom,
            align="edge",
            color=TRACK_COL,
            edgecolor="none",
            zorder=1,
        )

        # Fortschritts-Ring
        ax.bar(
            x=0,
            height=ring_h,
            width=angle,
            bottom=r_bottom,
            align="edge",
            color=color,
            edgecolor="none",
            zorder=2,
        )

    # Jahreszahl im Zentrum des Kreises
    ax.text(0, 0.0, title, ha="center", va="center", fontfamily=STIL.TITEL, fontsize=19, fontweight="bold", color=INK)

    # Werte kompakt unterhalb des Kreises anzeigen
    ax.text(
        np.pi,
        1.02,
        f"Frauen: {frauen_val:.0f} Min.  ·  Männer: {maenner_val:.0f} Min.",
        ha="center",
        va="center",
        fontsize=10.5,
        color=INK,
    )


def main():
    if not FILE_2013.exists() or not FILE_2022.exists():
        raise FileNotFoundError("Bereinigte ZVE-Daten fehlen. Bitte Skript 21 ausführen.")

    df_2013 = pd.read_csv(FILE_2013, sep=";")
    df_2022 = pd.read_csv(FILE_2022, sep=";")

    f_13 = float(df_2013.iloc[0]["Frauen_Min"])
    m_13 = float(df_2013.iloc[0]["Maenner_Min"])
    f_22 = float(df_2022[df_2022["Altersgruppe"] == "Insgesamt"].iloc[0]["Frauen_Min"])
    m_22 = float(df_2022[df_2022["Altersgruppe"] == "Insgesamt"].iloc[0]["Maenner_Min"])

    fig, (ax_13, ax_22) = plt.subplots(
        1,
        2,
        figsize=(11, 6.5),
        subplot_kw={"projection": "polar"},
        facecolor=STIL.BG,
    )
    fig.subplots_adjust(top=0.80, bottom=0.18, wspace=0.25)

    draw_radial_circle(ax_13, "2012/13", f_13, m_13, COL_FRAUEN_13, COL_MAENNER_13)
    draw_radial_circle(ax_22, "2022", f_22, m_22, COL_FRAUEN_22, COL_MAENNER_22)

    # Oberer Titel & Untertitel
    fig.text(
        0.5,
        0.93,
        "Tägliche unbezahlte Care-Arbeit im Zeitvergleich",
        ha="center",
        va="center",
        fontfamily=STIL.TITEL, fontsize=20,
        fontweight="bold",
        color=INK,
    )
    fig.text(
        0.5,
        0.88,
        f"Außenring: Frauen · Innenring: Männer · 100 % = {MAX_MIN:.0f} Min./Tag",
        ha="center",
        va="center",
        fontsize=10.5,
        color=STIL.MUTED,
    )

    # Legende unten
    legend_elements = [
        Line2D([0], [0], color=COL_FRAUEN_22, lw=6, label="Frauen (2022)"),
        Line2D([0], [0], color=COL_FRAUEN_13, lw=6, label="Frauen (2012/13)"),
        Line2D([0], [0], color=COL_MAENNER_22, lw=6, label="Männer (2022)"),
        Line2D([0], [0], color=COL_MAENNER_13, lw=6, label="Männer (2012/13)"),
    ]
    fig.legend(
        handles=legend_elements,
        loc="lower center",
        bbox_to_anchor=(0.5, 0.06),
        ncol=4,
        frameon=False,
        fontsize=10,
    )

    # Quellenangabe
    fig.text(
        0.5,
        0.015,
        "Quelle: Statistisches Bundesamt (Destatis), ZVE 2012/13 und 2022. Eigene Darstellung.",
        ha="center",
        fontsize=9,
        color=STIL.MUTED,
    )

    fig.savefig(OUTPUT_FILE, dpi=300, bbox_inches="tight", facecolor=STIL.BG)
    plt.close(fig)
    print(f"Gespeichert: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()