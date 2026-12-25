"""
scripts/plots/09b_strukturwandel_einfluss.py

Vereinfachter Forest-Plot für Folie 5: Wächst der Abstand beim Fortzug in
Strukturwandelregionen stärker als anderswo?

Zeile 1 bis 3: Modell M3 (ANCOVA) für alle Kreise, ohne Ausreißer, nur Landkreise
Zeile 4:       1:1-Matching

Die Spalte "Ergebnis" folgt aus den Daten: Enthält das 95-%-Konfidenzintervall
die Null, steht dort "offen", sonst "schwacher Hinweis" (gelb).

Datenquellen (beide Skript 19):
- data/processed/analyse_kontrolle_regression.csv
- data/processed/analyse_kontrolle_matching.csv

Ausgabe: figures/09b_strukturwandel_einfluss.png (16:9, Foliengröße)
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

REG_FILE = PROCESSED_DIR / "analyse_kontrolle_regression.csv"
MATCH_FILE = PROCESSED_DIR / "analyse_kontrolle_matching.csv"
OUTPUT_FILE = FIGURES_DIR / "09b_strukturwandel_einfluss.png"

# False: ohne Titel, Frage und Quelle, falls diese als Text auf der Folie stehen
MIT_TITEL = True

TITEL = "Kein klarer Einfluss des Strukturwandels"
FRAGE = "Wächst der Abstand beim Fortzug in Strukturwandelregionen stärker als anderswo?"
ACHSE = "Unterschied in der Veränderung 2013 bis 2023, je 1.000 Einwohner:innen"
QUELLE = ("Balken: 95-%-Konfidenzintervall. Zeile 1 bis 3: Modell M3 (ANCOVA). "
          "Quelle: INKAR, Bundesagentur für Arbeit. Eigene Berechnung.")

TEILMENGEN = [
    ("alle Kreise", "Alle Kreise"),
    ("ohne Ausreißer", "Ohne Ausreißer"),
    ("nur Landkreise", "Nur Landkreise"),
]
ZAHLWORT = {8: "Acht", 9: "Neun", 10: "Zehn", 11: "Elf", 12: "Zwölf"}

# Layout in Zoll auf einer Folie von 13,33 x 7,5
BREITE, HOEHE = 13.333, 7.5
X_LINKS, X_ERGEBNIS = 0.89, 9.85
PLOT_X = (4.08, 9.45)          # Bereich für die Balken
Y_ZEILEN = [4.75, 3.93, 3.11, 2.29]
BALKEN_H = 0.30


def finde(spalten, kandidaten, datei):
    col = next((c for c in kandidaten if c in spalten), None)
    if col is None:
        raise KeyError(f"Keine der Spalten {kandidaten} in {datei.name}. "
                       f"Vorhandene Spalten: {list(spalten)}")
    return col


def lade_zeilen() -> list[dict]:
    for f in (REG_FILE, MATCH_FILE):
        if not f.exists():
            raise FileNotFoundError(f"Datei nicht gefunden: {f}\nBitte zuerst Skript 19 ausführen.")

    unten, oben = ["CI95 unten", "ci95_unten"], ["CI95 oben", "ci95_oben"]
    zeilen = []

    # Zeile 1 bis 3: Strukturwandel-Koeffizient aus M3
    reg = pd.read_csv(REG_FILE, sep=";")
    m3 = reg[reg["Modell"].astype(str).str.startswith("M3")
             & reg["term"].astype(str).str.startswith("Strukturwandel")]
    lo, hi = finde(reg.columns, unten, REG_FILE), finde(reg.columns, oben, REG_FILE)
    for teilmenge, label in TEILMENGEN:
        hit = m3[m3["Teilmenge"].astype(str).str.strip() == teilmenge]
        if hit.empty:
            raise ValueError(f"M3 für Teilmenge '{teilmenge}' fehlt in {REG_FILE.name}. "
                             f"Vorhanden: {m3['Teilmenge'].tolist()}")
        r = hit.iloc[0]
        zeilen.append({"label": label, "est": r["koeff"], "low": r[lo], "high": r[hi]})

    # Zeile 4: Matching (gleiche Auswahl wie in Skript 09)
    mt = pd.read_csv(MATCH_FILE, sep=";")
    if "Zielgröße" in mt.columns:
        mt = mt[mt["Zielgröße"].astype(str).str.contains("Fortzug", na=False)]
    if mt.empty:
        raise ValueError(f"{MATCH_FILE.name} enthält keine Fortzugs-Zeile.")
    r = mt.iloc[0]
    est = finde(mt.columns, ["diff_mittel", "Differenz (Mittel)", "koeff", "differenz"], MATCH_FILE)
    n_col = finde(mt.columns, ["n_ja", "n Paare", "n_paare", "n"], MATCH_FILE)
    lo, hi = finde(mt.columns, unten, MATCH_FILE), finde(mt.columns, oben, MATCH_FILE)
    n = int(r[n_col])
    zeilen.append({"label": f"{ZAHLWORT.get(n, n)} ähnliche Paare\n(Matching)",
                   "est": r[est], "low": r[lo], "high": r[hi]})

    for z in zeilen:
        for k in ("est", "low", "high"):
            z[k] = float(z[k])
            if not np.isfinite(z[k]):
                raise ValueError(f"Fehlender Wert ({k}) in Zeile '{z['label']}'.")
        z["offen"] = z["low"] <= 0 <= z["high"]
    return zeilen


def main() -> None:
    zeilen = lade_zeilen()

    # Werte -> Zoll; die Skala wächst mit, falls ein Intervall weiter reicht
    vmin = min(-16.4, min(z["low"] for z in zeilen))
    vmax = max(9.5, max(z["high"] for z in zeilen))

    def px(v: float) -> float:
        return PLOT_X[0] + (v - vmin) / (vmax - vmin) * (PLOT_X[1] - PLOT_X[0])

    fig = plt.figure(figsize=(BREITE, HOEHE), facecolor=STIL.BG)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, BREITE)
    ax.set_ylim(0, HOEHE)
    ax.axis("off")

    if MIT_TITEL:
        ax.text(X_LINKS, 6.48, TITEL, fontfamily=STIL.TITEL, fontsize=32, fontweight="bold", va="center")
        ax.text(X_LINKS, 5.96, FRAGE, fontsize=16, va="center")
        ax.text(X_LINKS, 0.44, QUELLE, fontsize=11, color=STIL.MUTED, va="center")

    # Nulllinie und Spaltenköpfe
    x0 = px(0)
    ax.plot([x0, x0], [1.80, 5.35], color=STIL.INK, linewidth=2.0, solid_capstyle="butt", zorder=3)
    ax.text(x0 - 0.20, 5.19, "wächst stärker", fontsize=14, fontweight="bold",
            color=STIL.LILA, ha="right", va="center")
    ax.text(x0 + 0.20, 5.19, "wächst schwächer", fontsize=14, fontweight="bold",
            color=STIL.MUTED, ha="left", va="center")
    ax.text(X_ERGEBNIS, 5.19, "Ergebnis", fontsize=14, fontweight="bold", va="center")

    for y, z in zip(Y_ZEILEN, zeilen):
        x_low, x_high = px(z["low"]), px(z["high"])
        farbe = STIL.FLIEDER if z["offen"] else STIL.GELB
        # Balken mit halbrunden Enden, die genau an den Intervallgrenzen aufhören
        rad = min(BALKEN_H, x_high - x_low) / 2
        ax.add_patch(mpatches.Rectangle((x_low + rad, y - rad), x_high - x_low - 2 * rad, 2 * rad,
                                        facecolor=farbe, edgecolor="none", zorder=2))
        for x_ende in (x_low + rad, x_high - rad):
            ax.add_patch(mpatches.Circle((x_ende, y), rad, facecolor=farbe, edgecolor="none", zorder=2))
        ax.scatter([px(z["est"])], [y], s=330, color=STIL.LILA,
                   edgecolors=STIL.WEISS, linewidths=2.0, zorder=4)
        einzeilig = "\n" not in z["label"]
        ax.text(X_LINKS, y - 0.095 if einzeilig else y, z["label"], fontsize=18, fontweight="bold",
                va="baseline" if einzeilig else "center", linespacing=1.35)
        ax.text(X_ERGEBNIS, y - 0.095, "offen" if z["offen"] else "schwacher Hinweis", fontsize=18,
                fontweight="normal" if z["offen"] else "bold", va="baseline")

    # Achse
    for t in np.arange(np.ceil(vmin / 5) * 5, vmax + 0.1, 5):
        txt = "0" if t == 0 else f"{t:+.0f}".replace("-", "−")
        ax.text(px(t), 1.61, txt, fontsize=12, color=STIL.MUTED, ha="center", va="center")
    ax.text(sum(PLOT_X) / 2 - 0.12, 1.31, ACHSE, fontsize=12, color=STIL.MUTED, ha="center", va="center")

    # Kein bbox_inches="tight": das Bild behält exakt das Folienformat 16:9
    fig.savefig(OUTPUT_FILE, dpi=300)
    plt.close(fig)

    print(f"Gespeichert: {OUTPUT_FILE}")
    for z in zeilen:
        print(f"  {z['label'].splitlines()[0]}: {z['est']:+.2f} [{z['low']:.2f}; {z['high']:.2f}] "
              f"-> {'offen' if z['offen'] else 'schwacher Hinweis'}")
    if not all(z["offen"] for z in zeilen[:3]):
        print("WARNUNG: Mindestens ein M3-Intervall enthält die Null nicht. "
              "Bitte prüfen, ob der Titel noch stimmt.")


if __name__ == "__main__":
    main()