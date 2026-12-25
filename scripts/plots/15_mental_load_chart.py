"""
scripts/plots/15_mental_load_chart.py

Visualisiert das Ungleichgewicht bei der Mental Load (Planung & Organisation)
basierend auf den bereinigten Daten der hkk-Studie.
"""
import sys
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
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

INPUT_FILE = PROCESSED_DIR / "hkk_mental_load.csv"
OUTPUT_FILE = FIGURES_DIR / "15_mental_load.png"

COL_FRAUEN = STIL.LILA
COL_MAENNER = STIL.GRAU
INK = STIL.INK

def main():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"Daten nicht gefunden: {INPUT_FILE}. Bitte Skript 21 ausführen.")
    
    df = pd.read_csv(INPUT_FILE, sep=";")
    
    fig, ax = plt.subplots(figsize=(10, 6.5), facecolor=STIL.BG)
    ax.set_facecolor(STIL.BG)
    
    y_pos = np.arange(len(df))
    
    # Linke Seite (Mütter)
    ax.barh(y_pos, [-v for v in df["Muetter"]], color=COL_FRAUEN, height=0.6, label="Mütter")
    # Rechte Seite (Väter)
    ax.barh(y_pos, df["Vaeter"], color=COL_MAENNER, height=0.6, label="Väter")
    
    for i, (v_m, v_v) in enumerate(zip(df["Muetter"], df["Vaeter"])):
        ax.text(-v_m - 2, i, f"{v_m} %", va='center', ha='right', fontsize=12, color=INK)
        ax.text(v_v + 2, i, f"{v_v} %", va='center', ha='left', fontsize=12, color=INK)
    
    ax.axvline(0, color=INK, linewidth=1.0)
    ax.tick_params(axis="y", length=0)
    ax.set_yticks(y_pos)
    ax.set_yticklabels(df["Kategorie"], fontsize=11.5, color=INK)
    ax.set_xlim(-110, 110)
    ax.set_xticks([])
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['bottom'].set_visible(False)
    ax.spines['left'].set_visible(False)
    
    ax.text(-110, len(df) - 0.4, "Mütter", fontsize=14, fontweight='bold', color=COL_FRAUEN, ha='left')
    ax.text(110, len(df) - 0.4, "Väter", fontsize=14, fontweight='bold', color=COL_MAENNER, ha='right')
    
    ax.set_title("Wer managed den Familienalltag? (Mental Load)", fontfamily=STIL.TITEL, fontsize=20, fontweight='bold', loc='left', pad=50, x=-0.28)
    ax.text(-0.28, 1.085, "Anteil der Eltern, die sich ausschließlich oder überwiegend selbst kümmern (in %)", 
            transform=ax.transAxes, fontsize=11, color=STIL.MUTED, va='bottom')
    
    fig.text(0.01, 0.01, "Quelle: hkk Gesundheitsreport 2025 (forsa-Befragung, 1.002 Mütter und 502 Väter).", fontsize=9, color=STIL.MUTED)
    plt.tight_layout()
    fig.savefig(OUTPUT_FILE, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Gespeichert: {OUTPUT_FILE}")

if __name__ == "__main__":
    main()