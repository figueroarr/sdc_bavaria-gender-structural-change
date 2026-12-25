"""
scripts/plots/16_zve_altersgruppen_doppelringe.py

Zeigt für jede Altersgruppe aus der ZVE 2022 einen Doppelring-Vergleich
(Frauen vs. Männer), mit "Schlafen" und "Wach sein" direkt am Außenring.
"""
import sys
from pathlib import Path
import math
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import Wedge

PROJECT_ROOT = Path(__file__).resolve().parents[2]

PLOTS_DIR = Path(__file__).resolve().parent
if str(PLOTS_DIR) not in sys.path:
    sys.path.insert(0, str(PLOTS_DIR))
import praesentation_stil as STIL

STIL.aktivieren()
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
FIGURES_DIR = PROJECT_ROOT / "figures"
FIGURES_DIR.mkdir(parents=True, exist_ok=True)

INPUT_FILE = PROCESSED_DIR / "zve_2022_bereinigt.csv"
OUTPUT_FILE = FIGURES_DIR / "16_zve_altersgruppen_doppelringe.png"

DAY_MIN = 1440.0
SLEEP_MIN = 480.0   # 8 Std. Schlaf
WORK_MIN = 480.0    # 8 Std. Arbeitszeit

BG_COL = STIL.BG
COL_SLEEP = STIL.FLIEDER
COL_AWAKE = STIL.LINIE
COL_WORK = STIL.HELLGRAU
COL_FREE = STIL.WEISS
COL_FRAUEN = STIL.LILA
COL_MAENNER = STIL.GRAU
INK = STIL.INK
MUTED = STIL.MUTED


def cw_min_to_rad(minutes: float) -> float:
    """Wandelt Minuten ab 12 Uhr im Uhrzeigersinn in Standard-Matplotlib-Radiant um."""
    cw_deg = (minutes / DAY_MIN) * 360.0
    return math.radians(90.0 - cw_deg)


def add_cw_wedge(ax, center, r_inner, r_outer, start_min, end_min, color, lw=1.0, zorder=3):
    if end_min <= start_min:
        return
    a1_cw = (start_min / DAY_MIN) * 360.0
    a2_cw = (end_min / DAY_MIN) * 360.0
    w1 = 90.0 - a2_cw
    w2 = 90.0 - a1_cw
    ax.add_patch(
        Wedge(
            center=center,
            r=r_outer,
            theta1=w1,
            theta2=w2,
            width=(r_outer - r_inner),
            facecolor=color,
            edgecolor=BG_COL,
            linewidth=lw,
            zorder=zorder,
        )
    )


def draw_mini_double_ring(ax, cx, cy, r_out, care_min, care_color, show_outer_labels=False):
    """Kleiner Doppelring für eine Gruppe (Frauen oder Männer)."""
    r_out_in = r_out * 0.80
    r_in_out = r_out * 0.75
    r_in_in = r_out * 0.52

    awake_min = DAY_MIN - SLEEP_MIN
    free_min = max(0.0, awake_min - WORK_MIN - care_min)

    # Außenring: Schlafen (0..480) + Wach sein (480..1440)
    add_cw_wedge(ax, (cx, cy), r_out_in, r_out, 0.0, SLEEP_MIN, COL_SLEEP, lw=0.8, zorder=3)
    add_cw_wedge(ax, (cx, cy), r_out_in, r_out, SLEEP_MIN, DAY_MIN, COL_AWAKE, lw=0.8, zorder=3)

    # Innenring: Arbeit + Care-Arbeit + Rest (nur in Wachzeit)
    t0 = SLEEP_MIN
    t1 = t0 + WORK_MIN
    t2 = t1 + care_min
    add_cw_wedge(ax, (cx, cy), r_in_in, r_in_out, t0, t1, COL_WORK, lw=0.8, zorder=4)
    add_cw_wedge(ax, (cx, cy), r_in_in, r_in_out, t1, t2, care_color, lw=0.8, zorder=4)
    add_cw_wedge(ax, (cx, cy), r_in_in, r_in_out, t2, DAY_MIN, COL_FREE, lw=0.8, zorder=4)

    if show_outer_labels:
        # Markierung & Label für "Schlafen" (rechts über dem Ring)
        ang_sleep = cw_min_to_rad(100.0)
        r_mid_out = (r_out_in + r_out) / 2.0
        sx, sy = cx + r_mid_out * math.cos(ang_sleep), cy + r_mid_out * math.sin(ang_sleep)
        ax.scatter([sx], [sy], s=10, color=INK, zorder=6)
        ax.text(
            cx + (r_out + 0.012) * math.cos(ang_sleep),
            cy + (r_out + 0.012) * math.sin(ang_sleep),
            "Schlafen",
            fontsize=7.5,
            color=INK,
            ha="left",
            va="bottom",
            zorder=6,
        )

        # Markierung & Label für "Wach sein" (links über dem Ring)
        ang_awake = cw_min_to_rad(DAY_MIN - 100.0)
        wx, wy = cx + r_mid_out * math.cos(ang_awake), cy + r_mid_out * math.sin(ang_awake)
        ax.scatter([wx], [wy], s=10, color=INK, zorder=6)
        ax.text(
            cx + (r_out + 0.012) * math.cos(ang_awake),
            cy + (r_out + 0.012) * math.sin(ang_awake),
            "Wach sein",
            fontsize=7.5,
            color=INK,
            ha="right",
            va="bottom",
            zorder=6,
        )

    # Care-Minuten in die Mitte schreiben
    ax.text(cx, cy + 0.007, f"{care_min:.0f}m", ha="center", va="center", fontsize=10.5, fontfamily=STIL.TITEL, fontweight="bold", color=INK, zorder=5)
    ax.text(cx, cy - 0.014, "Care", ha="center", va="center", fontsize=8, color=MUTED, zorder=5)


def main():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"Daten nicht gefunden: {INPUT_FILE}. Bitte Skript 21 ausführen.")

    df = pd.read_csv(INPUT_FILE, sep=";")
    df_ages = df[df["Altersgruppe"] != "Insgesamt"].copy().reset_index(drop=True)

    n_groups = len(df_ages)
    cols = 3
    rows = math.ceil(n_groups / cols)

    fig = plt.figure(figsize=(15, 4.8 * rows + 1.5), facecolor=BG_COL)
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor=BG_COL)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_aspect("equal")
    ax.axis("off")

    x_centers = np.linspace(0.18, 0.82, cols) if n_groups >= 3 else [0.3, 0.7]
    y_top_margin = 0.86
    y_bot_margin = 0.12
    y_centers = np.linspace(y_top_margin - 0.12, y_bot_margin + 0.12, rows) if rows > 1 else [0.50]

    for idx, row in df_ages.iterrows():
        r_i = idx // cols
        c_i = idx % cols
        gx = x_centers[c_i]
        gy = y_centers[r_i]

        altersgruppe = str(row["Altersgruppe"])
        f_min = float(row["Frauen_Min"])
        m_min = float(row["Maenner_Min"])
        diff = f_min - m_min

        # Kartenrahmen / Überschrift der Altersgruppe
        ax.text(gx, gy + 0.135, altersgruppe, ha="center", va="center", fontfamily=STIL.TITEL, fontsize=13.5, fontweight="bold", color=INK)
        sign = "+" if diff >= 0 else ""
        ax.text(gx, gy + 0.112, f"Differenz Frauen − Männer: {sign}{diff:.0f} Min./Tag", ha="center", va="center", fontsize=9.2, color=MUTED)

        # Links: Frauen, Rechts: Männer
        draw_mini_double_ring(ax, gx - 0.076, gy, r_out=0.069, care_min=f_min, care_color=COL_FRAUEN, show_outer_labels=(idx == 0))
        draw_mini_double_ring(ax, gx + 0.076, gy, r_out=0.069, care_min=m_min, care_color=COL_MAENNER, show_outer_labels=False)

        ax.text(gx - 0.076, gy - 0.080, "Frauen", ha="center", va="top", fontsize=10, color=INK)
        ax.text(gx + 0.076, gy - 0.080, "Männer", ha="center", va="top", fontsize=10, color=INK)

    ax.text(
        0.04,
        0.955,
        "24h-Tagesstruktur & Care-Arbeit nach Altersgruppen (ZVE 2022)",
        fontfamily=STIL.TITEL, fontsize=20,
        fontweight="bold",
        color=INK,
    )
    ax.text(
        0.04,
        0.922,
        f"Nur die Care-Minuten sind gemessen. Schlaf ({SLEEP_MIN / 60:.0f} Std., Außenring) und Arbeit ({WORK_MIN / 60:.0f} Std., Innenring) sind für alle gleich angenommen, auch für Kinder und ab 65.",
        fontsize=9.8,
        color=MUTED,
    )
    ax.text(
        0.04,
        0.03,
        "Quelle: Statistisches Bundesamt (Destatis), Zeitverwendungserhebung (ZVE) 2022, AKT-4. Modellrechnung mit 8 Std. Schlaf und 8 Std. Arbeit. Eigene Darstellung.",
        fontsize=8.3,
        color=STIL.MUTED,
    )

    fig.savefig(OUTPUT_FILE, dpi=300, bbox_inches="tight", facecolor=BG_COL)
    plt.close(fig)
    print(f"Gespeichert: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()