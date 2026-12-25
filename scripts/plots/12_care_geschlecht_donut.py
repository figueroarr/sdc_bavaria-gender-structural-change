"""
scripts/plots/12_care_geschlecht_donut.py

Konzentrischer Donut: Was lässt sich in Bayern 2023 nach Geschlecht messen?

Ringe (Frauenanteil, aus INKAR):
  1. Bevölkerung gesamt (Vergleichswert, keine Care-Dimension)
  2. SGB II-Empfänger:innen
  3. Grundsicherung im Alter (Altersarmut)

ACHTUNG Einheiten: Fast alle INKAR-Werte sind QUOTEN je Kreis (%, je 100
Einwohner, Euro je Person), keine Personenzahlen. Sie dürfen nicht über die
Kreise summiert werden. Ring 2 und 3 und die Info-Box zeigen deshalb den
ungewichteten Mittelwert der 96 Kreise. Nur die Bevölkerung wird summiert.

Datenquellen:
- data/processed/inkar_bayern_zeitreihe.csv (Skript 15)
- data/processed/inkar_bayern_2023_master_final.csv (Skript 13)

Ausgabe: figures/12_care_geschlecht_donut.png
"""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Patch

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

ZEITREIHE_FILE = PROCESSED_DIR / "inkar_bayern_zeitreihe.csv"
MASTER_FILE = PROCESSED_DIR / "inkar_bayern_2023_master_final.csv"
OUTPUT_FILE = FIGURES_DIR / "12_care_geschlecht_donut.png"

JAHR = 2023

COL_FRAUEN = STIL.LILA
COL_MAENNER = STIL.GRAU


def fmt_deutsch(val, decimals=0):
    if pd.isna(val):
        return "–"
    return f"{val:,.{decimals}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def mittel(df, col):
    """Ungewichteter Mittelwert der Kreise (INKAR liefert Quoten)."""
    if df is not None and col in df.columns:
        return pd.to_numeric(df[col], errors="coerce").mean()
    return np.nan


def baue_ringe(zr, master):
    """Donut-Ringe aus echten Frauen/Männer-Paaren."""
    ringe = []

    # --- Ring 1: Bevölkerung ---
    f_bev = m_bev = np.nan
    if master is not None:
        for f_col, m_col in [
            ("Bevölkerung weiblich", "Bevölkerung männlich"),
            (f"Bevölkerung weiblich__{JAHR}", f"Bevölkerung männlich__{JAHR}"),
        ]:
            if f_col in master.columns and m_col in master.columns:
                f_bev = pd.to_numeric(master[f_col], errors="coerce").sum()
                m_bev = pd.to_numeric(master[m_col], errors="coerce").sum()
                break

    if pd.notna(f_bev) and pd.notna(m_bev) and (f_bev + m_bev) > 0:
        ringe.append({
            "label": "Bevölkerung gesamt",
            "frauen": f_bev, "maenner": m_bev,
            "anteil_frauen": f_bev / (f_bev + m_bev) * 100,
        })
        print(f"  ✓ Bevölkerung: {fmt_deutsch(f_bev)} Frauen, "
              f"{fmt_deutsch(m_bev)} Männer "
              f"({f_bev / (f_bev + m_bev) * 100:.1f} %)")
    else:
        print("  ⚠ Bevölkerung: keine Frauen/Männer-Paare gefunden.")

    # --- Ring 2 und 3: Frauenanteil in %, Mittelwert der Kreise ---
    for label, col in [
        ("SGB II-Empfänger:innen", f"Weibliche SGB II-Empfänger__{JAHR}"),
        ("Grundsicherung im Alter",
         f"Weibliche Empfänger von Grundsicherung im Alter (Altersarmut)__{JAHR}"),
    ]:
        anteil = mittel(zr, col)
        if pd.notna(anteil):
            ringe.append({"label": label, "anteil_frauen": anteil})
            print(f"  ✓ {label}: {anteil:.1f} % Frauen (Mittel der Kreise)")
        else:
            print(f"  ⚠ {label}: Spalte '{col}' fehlt.")

    return ringe


def main() -> None:
    if not ZEITREIHE_FILE.exists():
        raise FileNotFoundError(
            f"Zeitreihen-Datei nicht gefunden: {ZEITREIHE_FILE}\n"
            f"Bitte zuerst 15_lese_inkar_zeitreihe.py ausführen."
        )

    zr = pd.read_csv(ZEITREIHE_FILE, sep=";", dtype={"Kennziffer": str})
    zr["Kennziffer"] = zr["Kennziffer"].str.zfill(5)

    master = None
    if MASTER_FILE.exists():
        master = pd.read_csv(MASTER_FILE, sep=";", dtype={"Kennziffer": str})
        master["Kennziffer"] = master["Kennziffer"].str.zfill(5)

    print("Baue Donut-Ringe aus echten Frauen/Männer-Paaren...")
    ringe = baue_ringe(zr, master)

    if len(ringe) < 2:
        raise ValueError(
            f"Zu wenige geschlechterdifferenzierte Paare verfügbar "
            f"(nur {len(ringe)}). Mindestens 2 nötig für den Donut."
        )

    # ------------------------------------------------------------
    # Info-Box: was sonst vorliegt und was fehlt (Mittelwerte der Kreise)
    # ------------------------------------------------------------
    pflege = mittel(zr, f"Pflegebedürftige__{JAHR}")
    allein = mittel(zr, f"Alleinerziehende erwerbsfähige Leistungsberechtigte__{JAHR}")
    alg1_f = mittel(zr, f"ALG I-Leistungen Frauen__{JAHR}")
    alg1_m = mittel(zr, f"ALG I-Leistungen Männer__{JAHR}")
    tz_f = mittel(zr, f"Teilzeitbeschäftige Frauen__{JAHR}")
    tz_ges = mittel(zr, f"Teilzeitbeschäftigte__{JAHR}")

    info_bloecke = [
        ("Nicht erfasst", [
            "Unbezahlte Sorgearbeit und Mental Load",
        ]),
        ("Nur als Gesamtwert, ohne Geschlecht", [
            f"Pflegebedürftige: {fmt_deutsch(pflege, 1)} je 100 Einwohner:innen",
            f"Alleinerziehende: {fmt_deutsch(allein, 1)} % der erwerbsfähigen Leistungsberechtigten (SGB II)",
        ]),
        ("Nach Geschlecht vorhanden, aber nicht als Anteil", [
            f"Teilzeitquote: Frauen {fmt_deutsch(tz_f, 1)} %, alle Beschäftigten {fmt_deutsch(tz_ges, 1)} %",
            f"Arbeitslosengeld I im Monat: Frauen {fmt_deutsch(alg1_f)} €, Männer {fmt_deutsch(alg1_m)} €",
        ]),
    ]

    # ------------------------------------------------------------
    # Plot
    # ------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(11.5, 9.5), facecolor=STIL.BG)
    ax.set_facecolor(STIL.BG)

    outer_radius = 1.0
    ring_width = 0.19
    gap = 0.04
    label_positions = []

    for i, ring in enumerate(ringe):
        radius = outer_radius - i * (ring_width + gap)
        anteil_f = ring["anteil_frauen"]
        anteil_m = 100 - anteil_f

        wedges, _ = ax.pie(
            [anteil_f, anteil_m],
            radius=radius,
            startangle=90,
            counterclock=False,
            colors=[COL_FRAUEN, COL_MAENNER],
            wedgeprops=dict(width=ring_width, edgecolor=STIL.BG, linewidth=2.0),
        )

        mid_angle_rad = np.deg2rad(90 - anteil_f / 2)
        r_mid = radius - ring_width / 2
        ax.text(
            r_mid * np.cos(mid_angle_rad),
            r_mid * np.sin(mid_angle_rad),
            f"{anteil_f:.1f} %".replace(".", ","),
            ha="center", va="center",
            fontsize=12, fontweight="bold", color=STIL.WEISS,
        )

        label_positions.append((ring, radius))

    # Ringlabels rechts
    for i, (ring, radius) in enumerate(label_positions):
        y_pos = radius - ring_width / 2
        ax.annotate(
            f"{ring['label']}\n{ring['anteil_frauen']:.1f} % Frauen".replace(".", ","),
            xy=(0, y_pos),
            xytext=(1.15, y_pos),
            ha="left", va="center",
            fontsize=10.5, fontweight="bold",
            color=STIL.INK,
            arrowprops=dict(arrowstyle="-", color=STIL.MUTED, linewidth=0.8),
        )

    # Mitte
    ax.text(0, 0.09, "Wer trägt", ha="center", va="center",
            fontfamily=STIL.TITEL, fontsize=15, fontweight="bold", color=STIL.INK)
    ax.text(0, -0.06, "Care?", ha="center", va="center",
            fontfamily=STIL.TITEL, fontsize=15, fontweight="bold", color=STIL.INK)
    ax.text(0, -0.22, "Bayern 2023", ha="center", va="center",
            fontsize=9.5, color=STIL.MUTED)

    ax.legend(
        handles=[
            Patch(facecolor=COL_FRAUEN, label="Frauen"),
            Patch(facecolor=COL_MAENNER, label="Männer"),
        ],
        loc="lower center", bbox_to_anchor=(0.5, -0.02),
        ncol=2, frameon=False, fontsize=10,
    )

    # ------------------------------------------------------------
    # Info-Box: was fehlt und warum
    # ------------------------------------------------------------
    info_text = "Was INKAR zu Care und Armut sonst liefert (Mittelwert der 96 Kreise)\n"
    for titel, zeilen in info_bloecke:
        info_text += f"\n{titel}\n" + "\n".join(f"   ·  {z}" for z in zeilen) + "\n"
    info_text = info_text.rstrip("\n")

    ax.text(
        0.5, -0.10, info_text,
        transform=ax.transAxes,
        ha="center", va="top", multialignment="left",
        fontsize=9.5, color=STIL.INK,
        linespacing=1.5,
        bbox=dict(
            boxstyle="square,pad=1.0",
            facecolor=STIL.GELB, edgecolor="none", linewidth=1.0,
        ),
    )

    fig.suptitle(
        "Wer trägt Care? Die Daten zeigen es kaum",
        x=0.5, y=0.94, ha="center",
        fontfamily=STIL.TITEL, fontsize=19, fontweight="bold", color=STIL.INK,
    )
    ax.text(
        0.5, 1.04,
        "Frauenanteil in Bayern 2023 (INKAR). Messbar sind Bevölkerung und Armut, unbezahlte Sorgearbeit fehlt.",
        transform=ax.transAxes, ha="center", va="bottom",
        fontsize=10, color=STIL.MUTED,
    )

    ax.set_xlim(-1.15, 2.3)
    ax.set_ylim(-1.15, 1.15)
    ax.set_aspect("equal")
    ax.axis("off")

    fig.savefig(OUTPUT_FILE, dpi=300, bbox_inches="tight", pad_inches=0.35)
    plt.close(fig)

    print(f"\nGespeichert: {OUTPUT_FILE}")
    print(f"  Ringe im Donut: {len(ringe)}")
    print(f"  Blöcke in der Info-Box: {len(info_bloecke)}")


if __name__ == "__main__":
    main()