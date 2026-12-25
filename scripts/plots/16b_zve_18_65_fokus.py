"""
scripts/plots/16b_zve_18_65_doppelring.py

Zeigt den Durchschnitt der Altersgruppen 18 bis unter 65 Jahre in zwei
Doppelringen (Frauen vs. Männer):
- "schlafen" oben rechts mit Punkt am Ring, nicht fett
- "wach sein" unten links mit Punkt am Ring, nicht fett
- Innen im Kreis: "Frauen" bzw. "Männer" + Care-Arbeit & Rest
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
OUTPUT_FILE = FIGURES_DIR / "16b_zve_18_65_doppelring.png"

DAY_MIN = 1440.0
SLEEP_MIN = 480.0   # 8 Std. Schlaf (0..480 Min. ab 12 Uhr im Uhrzeigersinn)
WORK_MIN = 480.0    # 8 Std. Arbeitszeit

BG_COL = STIL.BG
COL_SLEEP = STIL.FLIEDER      # Schlafen (Außenring)
COL_AWAKE = STIL.LINIE      # Wach sein (Außenring)
COL_WORK = STIL.HELLGRAU       # Arbeitszeit (Innenring)
COL_FREE = STIL.WEISS       # Übrige Wachzeit (Innenring)
COL_FRAUEN = STIL.LILA     # Care-Arbeit Frauen (Innenring)
COL_MAENNER = STIL.GRAU    # Care-Arbeit Männer (Innenring)
INK = STIL.INK
MUTED = STIL.MUTED


def cw_min_to_rad(minutes: float) -> float:
    """Wandelt Minuten ab 12 Uhr im Uhrzeigersinn in Matplotlib-Radiant um."""
    cw_deg = (minutes / DAY_MIN) * 360.0
    return math.radians(90.0 - cw_deg)


def add_cw_wedge(ax, center, r_inner, r_outer, start_min, end_min, color, lw=1.5, zorder=3):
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


def select_18_to_65(df: pd.DataFrame) -> pd.DataFrame:
    """Wählt gezielt Altersgruppen zwischen 18 und unter 65 Jahren aus."""
    target_labels = {
        "18 bis unter 30 Jahre",
        "30 bis unter 45 Jahre",
        "45 bis unter 65 Jahre",
        "18–30 J.",
        "30–45 J.",
        "45–65 J.",
    }
    sub = df[df["Altersgruppe"].isin(target_labels)].copy()
    if sub.empty:
        sub = df[
            df["Altersgruppe"].str.contains("18|30|45", regex=True)
            & ~df["Altersgruppe"].str.contains("14|10|65\\+", regex=True)
        ].copy()
    return sub


def draw_concentric_day(ax, cx, cy, center_label, care_min, care_color):
    """Zeichnet Außenring (Schlafen/Wach sein) und Innenring (Nutzung der Wachzeit)."""
    r_out_outer = 0.215
    r_out_inner = 0.173
    r_in_outer = 0.162
    r_in_inner = 0.115

    awake_min = DAY_MIN - SLEEP_MIN
    free_min = max(0.0, awake_min - WORK_MIN - care_min)

    # 1. AUSSENRING (1.440 Min.): Schlafen (0..480) + Wach sein (480..1440)
    add_cw_wedge(ax, (cx, cy), r_out_inner, r_out_outer, 0.0, SLEEP_MIN, COL_SLEEP, zorder=3)
    add_cw_wedge(ax, (cx, cy), r_out_inner, r_out_outer, SLEEP_MIN, DAY_MIN, COL_AWAKE, zorder=3)

    # 2. INNENRING (innerhalb der Wachzeit 480..1440): Arbeit + Care-Arbeit + Rest
    t0 = SLEEP_MIN
    t1 = t0 + WORK_MIN
    t2 = t1 + care_min
    add_cw_wedge(ax, (cx, cy), r_in_inner, r_in_outer, t0, t1, COL_WORK, zorder=4)
    add_cw_wedge(ax, (cx, cy), r_in_inner, r_in_outer, t1, t2, care_color, zorder=4)
    add_cw_wedge(ax, (cx, cy), r_in_inner, r_in_outer, t2, DAY_MIN, COL_FREE, zorder=4)

    r_mid_out = (r_out_inner + r_out_outer) / 2.0

    # "schlafen" OBEN RECHTS mit Punkt auf dem Ring (nicht fett)
    ang_sleep = cw_min_to_rad(280.0)
    sx, sy = cx + r_mid_out * math.cos(ang_sleep), cy + r_mid_out * math.sin(ang_sleep)
    tx_s, ty_s = cx + 0.165, cy + 0.225
    ax.plot([sx, tx_s], [sy, ty_s], color=INK, linewidth=1.1, zorder=6)
    ax.scatter([sx], [sy], s=22, color=INK, zorder=7)
    ax.text(
        tx_s + 0.006,
        ty_s,
        "schlafen",
        ha="left",
        va="center",
        fontsize=11,
        fontweight="normal",
        color=INK,
        zorder=7,
    )

    # "wach sein" UNTEN LINKS mit Punkt auf dem Ring (nicht fett)
    ang_awake = cw_min_to_rad(1020.0)
    wx, wy = cx + r_mid_out * math.cos(ang_awake), cy + r_mid_out * math.sin(ang_awake)
    tx_w, ty_w = cx - 0.145, cy - 0.225
    ax.plot([wx, tx_w], [wy, ty_w], color=INK, linewidth=1.1, zorder=6)
    ax.scatter([wx], [wy], s=22, color=INK, zorder=7)
    ax.text(
        tx_w - 0.006,
        ty_w,
        "wach sein",
        ha="right",
        va="center",
        fontsize=11,
        fontweight="normal",
        color=INK,
        zorder=7,
    )

    # Zentrumstext: schlicht "Frauen" / "Männer" + Care-Arbeit, Anteil & Rest
    care_pct_awake = (care_min / awake_min * 100.0) if awake_min > 0 else 0.0
    ax.text(cx, cy + 0.042, center_label, ha="center", va="center", fontfamily=STIL.TITEL, fontsize=15, fontweight="bold", color=INK)
    ax.text(
        cx,
        cy + 0.012,
        f"Care-Arbeit: {care_min:.0f} Min.",
        ha="center",
        va="center",
        fontsize=10.2,
        fontweight="bold",
        color=INK,
    )
    ax.text(
        cx,
        cy - 0.013,
        f"({care_pct_awake:.0f} % der Wachzeit)",
        ha="center",
        va="center",
        fontsize=8.8,
        fontweight="normal",
        color=INK,
    )
    ax.text(
        cx,
        cy - 0.038,
        f"Übrige Wachzeit: {free_min:.0f} Min.",
        ha="center",
        va="center",
        fontsize=8.3,
        color=MUTED,
    )


def main():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"Daten nicht gefunden: {INPUT_FILE}. Bitte Skript 21 ausführen.")

    df = pd.read_csv(INPUT_FILE, sep=";")
    df_18_65 = select_18_to_65(df)

    if df_18_65.empty:
        raise ValueError("Keine Altersgruppen für 18–65 Jahre gefunden. Bitte 'Altersgruppe'-Werte prüfen.")

    f_care = float(df_18_65["Frauen_Min"].mean())
    m_care = float(df_18_65["Maenner_Min"].mean())
    gap_min = f_care - m_care

    fig = plt.figure(figsize=(13.5, 8.2), facecolor=BG_COL)
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor=BG_COL)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_aspect("equal")
    ax.axis("off")

    draw_concentric_day(ax, cx=0.255, cy=0.51, center_label="Frauen", care_min=f_care, care_color=COL_FRAUEN)
    draw_concentric_day(ax, cx=0.745, cy=0.51, center_label="Männer", care_min=m_care, care_color=COL_MAENNER)

    # Titel & Untertitel
    ax.text(
        0.05,
        0.94,
        "18–65 Jahre: Wie viel Raum nimmt Care-Arbeit im 24h-Tag ein?",
        fontfamily=STIL.TITEL, fontsize=20,
        fontweight="bold",
        color=INK,
    )
    ax.text(
        0.05,
        0.898,
        f"Durchschnitt 18–65 J. · Außenring: Schlafen ({SLEEP_MIN:.0f} Min.) & Wach sein ({DAY_MIN - SLEEP_MIN:.0f} Min.) · Innenring: Arbeit ({WORK_MIN:.0f} Min.), Care-Arbeit & Rest (Gap: +{gap_min:.0f} Min./Tag)",
        fontsize=9.5,
        color=MUTED,
    )

    # Legende unten
    ax.text(0.05, 0.155, "Außenring (24-Std.-Tag):", fontsize=9, fontweight="bold", color=INK, va="center")
    outer_leg = [
        (f"Schlafen ({SLEEP_MIN:.0f} Min.)", COL_SLEEP, 0.27),
        (f"Wach sein ({DAY_MIN - SLEEP_MIN:.0f} Min.)", COL_AWAKE, 0.50),
    ]
    for lbl, col, x_pos in outer_leg:
        ax.add_patch(plt.Rectangle((x_pos, 0.144), 0.018, 0.022, facecolor=col, edgecolor=STIL.HELLGRAU, linewidth=0.6))
        ax.text(x_pos + 0.025, 0.155, lbl, fontsize=9, color=INK, va="center")

    ax.text(0.05, 0.105, "Innenring (Wachzeit):", fontsize=9, fontweight="bold", color=INK, va="center")
    inner_leg = [
        (f"Arbeitszeit ({WORK_MIN:.0f} Min.)", COL_WORK, 0.27),
        ("Care-Arbeit Frauen", COL_FRAUEN, 0.48),
        ("Care-Arbeit Männer", COL_MAENNER, 0.67),
        ("Übrige Wachzeit", COL_FREE, 0.85),
    ]
    for lbl, col, x_pos in inner_leg:
        ax.add_patch(plt.Rectangle((x_pos, 0.094), 0.018, 0.022, facecolor=col, edgecolor=STIL.HELLGRAU, linewidth=0.6))
        ax.text(x_pos + 0.025, 0.105, lbl, fontsize=9, color=INK, va="center")

    gruppen_text = ", ".join(df_18_65["Altersgruppe"].astype(str).tolist())
    ax.text(
        0.05,
        0.035,
        f"Quelle: Statistisches Bundesamt (Destatis), ZVE 2022 · Mittelwert aus: {gruppen_text}. Modellrechnung: 8 Std. Schlaf und 8 Std. Arbeit sind angenommen, nicht gemessen.",
        fontsize=8.2,
        color=STIL.MUTED,
    )

    fig.savefig(OUTPUT_FILE, dpi=300, bbox_inches="tight", facecolor=BG_COL)
    plt.close(fig)
    print(f"Gespeichert: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()