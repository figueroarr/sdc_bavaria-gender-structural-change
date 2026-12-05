"""
scripts/plots/12_care_geschlecht_donut.py

Konzentrischer Donut: Wer trägt Care in Bayern (2023)?

Zeigt NUR die geschlechterdifferenzierten Paare, die in INKAR wirklich
als Frauen- UND Männer-Wert vorliegen:
  1. Bevölkerung gesamt
  2. Grundsicherung im Alter (Altersarmut)

Die Info-Box benennt explizit, welche zentralen Care-Dimensionen in
INKAR NICHT geschlechterdifferenziert sind — das ist der feministische
Kern: "Was nicht gezählt wird, zählt nicht."

WICHTIG: Teilzeit wird NICHT als Ring gezeigt, weil die verfügbaren
Spalten ('Teilzeitbeschäftige Frauen__2023' = 39-59 % und
'Teilzeitbeschäftigte__2023' = 20-37 %) QUOTEN sind, keine Anzahlen.
Aus Quoten allein lässt sich der Frauen-Anteil an allen Teilzeit-
beschäftigten nicht berechnen, ohne die absoluten Beschäftigtenzahlen
nach Geschlecht (die in INKAR fehlen).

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

COL_FRAUEN = "#6d28d9"
COL_MAENNER = "#9ca3af"


def fmt_deutsch(val, decimals=0):
    if pd.isna(val):
        return "–"
    return f"{val:,.{decimals}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def summiere(df, col):
    if df is not None and col in df.columns:
        return pd.to_numeric(df[col], errors="coerce").sum()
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

    # --- Ring 2: Grundsicherung im Alter ---
    f_gr = summiere(zr, f"Weibliche Empfänger von Grundsicherung im Alter (Altersarmut)__{JAHR}")
    m_gr = summiere(zr, f"Männliche Empfänger von Grundsicherung im Alter (Altersarmut)__{JAHR}")
    if pd.notna(f_gr) and pd.notna(m_gr) and (f_gr + m_gr) > 0:
        ringe.append({
            "label": "Grundsicherung im Alter",
            "frauen": f_gr, "maenner": m_gr,
            "anteil_frauen": f_gr / (f_gr + m_gr) * 100,
        })
        print(f"  ✓ Grundsicherung im Alter: {fmt_deutsch(f_gr)} Frauen, "
              f"{fmt_deutsch(m_gr)} Männer "
              f"({f_gr / (f_gr + m_gr) * 100:.1f} %)")
    else:
        print("  ⚠ Grundsicherung im Alter: keine Paare.")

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
    # Fehlende Dimensionen für Info-Box
    # ------------------------------------------------------------
    pflege = summiere(zr, f"Pflegebedürftige__{JAHR}")
    allein = summiere(zr, f"Alleinerziehende erwerbsfähige Leistungsberechtigte__{JAHR}")
    sgb2_f = summiere(zr, f"Weibliche SGB II-Empfänger__{JAHR}")
    alg1_f = summiere(zr, f"ALG I-Leistungen Frauen__{JAHR}")
    tz_f_avg = pd.to_numeric(zr.get(f"Teilzeitbeschäftige Frauen__{JAHR}"), errors="coerce").mean() \
        if f"Teilzeitbeschäftige Frauen__{JAHR}" in zr.columns else np.nan
    tz_ges_avg = pd.to_numeric(zr.get(f"Teilzeitbeschäftigte__{JAHR}"), errors="coerce").mean() \
        if f"Teilzeitbeschäftigte__{JAHR}" in zr.columns else np.nan

    info_zeilen = [
        ("Pflegebedürftige", f"{fmt_deutsch(pflege)} – nur Gesamtzahl", "geschlechtsblind"),
        ("Alleinerziehende (Leistungsberechtigte)", f"{fmt_deutsch(allein)} – nur Gesamtzahl", "geschlechtsblind"),
        ("SGB II-Empfänger:innen", f"{fmt_deutsch(sgb2_f)} Frauen – Männer fehlt", "unvollständig"),
        ("ALG I-Leistungen", f"{fmt_deutsch(alg1_f)} € Frauen – Männer fehlt", "unvollständig"),
        ("Teilzeit",
         f"Frauen-Quote ⌀{tz_f_avg:.1f} % vs. Gesamt ⌀{tz_ges_avg:.1f} %"
         if pd.notna(tz_f_avg) and pd.notna(tz_ges_avg) else "–",
         "kein Paar (nur Quoten)"),
        ("Mental Load / unbezahlte Sorgearbeit", "–", "nicht erfasst"),
    ]

    # ------------------------------------------------------------
    # Plot
    # ------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(11.5, 9.5), facecolor="#ffffff")
    ax.set_facecolor("#ffffff")

    outer_radius = 1.0
    ring_width = 0.28
    gap = 0.05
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
            wedgeprops=dict(width=ring_width, edgecolor="#ffffff", linewidth=2.0),
        )

        mid_angle_rad = np.deg2rad(90 - anteil_f / 2)
        r_mid = radius - ring_width / 2
        ax.text(
            r_mid * np.cos(mid_angle_rad),
            r_mid * np.sin(mid_angle_rad),
            f"{anteil_f:.1f} %".replace(".", ","),
            ha="center", va="center",
            fontsize=14, fontweight="bold", color="#ffffff",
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
            color="#111114",
            arrowprops=dict(arrowstyle="-", color="#9ca3af", linewidth=0.8),
        )

    # Mitte
    ax.text(0, 0.08, "Wer trägt", ha="center", va="center",
            fontsize=14, fontweight="bold", color="#111114")
    ax.text(0, -0.06, "Care?", ha="center", va="center",
            fontsize=14, fontweight="bold", color="#111114")
    ax.text(0, -0.22, "Bayern 2023", ha="center", va="center",
            fontsize=9.5, color="#52525b")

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
    info_text = "NICHT geschlechterdifferenziert in INKAR:\n"
    for name, detail, status in info_zeilen:
        info_text += f"  ✗  {name}\n     {detail}  ·  {status}\n"

    info_text += "\n→ Die größten Care-Kategorien sind geschlechtsblind erfasst."

    ax.text(
        0.5, -0.18, info_text,
        transform=ax.transAxes,
        ha="center", va="top",
        fontsize=9.0, color="#374151",
        linespacing=1.5,
        bbox=dict(
            boxstyle="round,pad=0.7",
            facecolor="#f9fafb", edgecolor="#e5e7eb", linewidth=1.0,
        ),
    )

    fig.suptitle(
        "«Wer trägt Care?» — Geschlechterverteilung in Bayern 2023",
        x=0.5, y=1.00, ha="center",
        fontsize=15, fontweight="bold", color="#111114",
    )
    ax.text(
        0.5, 1.04,
        f"Anteil Frauen (violett) vs. Männer (grau) — {len(ringe)} von 8 Care-Dimensionen sind geschlechterdifferenziert",
        transform=ax.transAxes, ha="center", va="bottom",
        fontsize=10, color="#52525b",
    )

    ax.set_xlim(-1.15, 2.3)
    ax.set_ylim(-1.15, 1.15)
    ax.set_aspect("equal")
    ax.axis("off")

    fig.savefig(OUTPUT_FILE, dpi=300, bbox_inches="tight")
    plt.close(fig)

    print(f"\nGespeichert: {OUTPUT_FILE}")
    print(f"  Ringe im Donut: {len(ringe)}")
    print(f"  Fehlende Dimensionen in Info-Box: {len(info_zeilen)}")


if __name__ == "__main__":
    main()