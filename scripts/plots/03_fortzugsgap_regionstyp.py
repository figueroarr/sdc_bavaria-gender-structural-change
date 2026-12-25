"""
scripts/plots/03_fortzugsgap_regionstyp.py

Balkenvergleich zum Gender-Gap bei der Fortzugsrate (Frauen − Männer, je
1.000 Einwohner:innen) 2023, getrennt nach Regionstyp
(Stabile Regionen = strukturwandelregion "Nein" vs. Strukturwandelregionen = "Ja").

WICHTIG: Der Gruppenunterschied ist laut Mann-Whitney-Test NICHT signifikant.
Die Abbildung weist den p-Wert im Untertitel aus und die Fußnote ordnet den
Befund entsprechend ein (keine Kausalaussage, kein "verstärkt").

Datenquellen:
- data/processed/inkar_bayern_2023_master_final.csv (Spalte strukturwandelregion)
- data/processed/analyse_gaps_kreise.csv (Spalte gap_Fortzugsrate, 2023)
- data/processed/analyse_gaps_zeitreihe.csv (Mann-Whitney p, optional)

Ausgabe: figures/03_fortzugsgap_regionstyp.png
"""
import sys
from pathlib import Path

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

MASTER_FILE = PROCESSED_DIR / "inkar_bayern_2023_master_final.csv"
GAPS_FILE = PROCESSED_DIR / "analyse_gaps_kreise.csv"
ZR_FILE = PROCESSED_DIR / "analyse_gaps_zeitreihe.csv"
OUTPUT_FILE = FIGURES_DIR / "03_fortzugsgap_regionstyp.png"


def main() -> None:
    # ------------------------------------------------------------
    # 1. Daten laden (mit klaren Fehlermeldungen)
    # ------------------------------------------------------------
    if not MASTER_FILE.exists():
        raise FileNotFoundError(
            f"Master-Datei nicht gefunden: {MASTER_FILE}\n"
            f"Bitte zuerst 13_integriere_master_strukturwandel.py ausführen."
        )
    if not GAPS_FILE.exists():
        raise FileNotFoundError(
            f"Gap-Datei nicht gefunden: {GAPS_FILE}\n"
            f"Bitte zuerst 07_analysiere_gender_gaps.py ausführen."
        )

    master = pd.read_csv(MASTER_FILE, sep=";", dtype={"Kennziffer": str})
    master["Kennziffer"] = master["Kennziffer"].str.zfill(5)

    gaps = pd.read_csv(GAPS_FILE, sep=";", dtype={"Kennziffer": str})
    gaps["Kennziffer"] = gaps["Kennziffer"].str.zfill(5)

    overlap = [c for c in gaps.columns if c in master.columns and c != "Kennziffer"]
    df = master.merge(gaps.drop(columns=overlap), on="Kennziffer", how="left")

    sw_col = next(
        (c for c in ["strukturwandelregion", "Strukturwandelregion", "sw_region"] if c in df.columns),
        None,
    )
    gap_col = next(
        (c for c in ["gap_Fortzugsrate", "Fortzugsrate-Gap 2023", "fortzugsrate_gap"] if c in df.columns),
        None,
    )

    if sw_col is None:
        raise KeyError(
            f"Spalte 'strukturwandelregion' nicht gefunden. "
            f"Vorhandene Spalten: {list(df.columns)}"
        )
    if gap_col is None:
        raise KeyError(
            f"Spalte 'gap_Fortzugsrate' nicht gefunden. "
            f"Vorhandene Spalten: {list(df.columns)}"
        )

    sub = df[df[sw_col].isin(["Ja", "Nein"])].copy()
    n_geheim = int((~df[sw_col].isin(["Ja", "Nein"])).sum())
    sub["_gap"] = pd.to_numeric(sub[gap_col], errors="coerce")
    sub = sub.dropna(subset=["_gap"])

    if (sub[sw_col] == "Nein").sum() < 2 or (sub[sw_col] == "Ja").sum() < 2:
        raise ValueError(
            f"Zu wenige Kreise pro Gruppe: "
            f"Nein={(sub[sw_col] == 'Nein').sum()}, Ja={(sub[sw_col] == 'Ja').sum()}"
        )

    mean_stabil = float(sub.loc[sub[sw_col] == "Nein", "_gap"].mean())
    mean_sw = float(sub.loc[sub[sw_col] == "Ja", "_gap"].mean())
    diff = mean_sw - mean_stabil

    # ------------------------------------------------------------
    # 2. p-Wert aus der Zeitreihen-Analyse laden (optional)
    # ------------------------------------------------------------
    p_val = None
    if ZR_FILE.exists():
        try:
            zr = pd.read_csv(ZR_FILE, sep=";")
            hit = zr[
                (zr["Zielgröße"] == "Fortzugsrate-Gap 2023")
                & (zr["Teilmenge"] == "alle Kreise")
            ]
            if not hit.empty:
                p_val = float(hit.iloc[0]["Mann-Whitney p"])
        except Exception as e:
            print(f"Hinweis: p-Wert konnte nicht aus {ZR_FILE.name} gelesen werden: {e}")

    n_nein = int((sub[sw_col] == "Nein").sum())
    n_ja = int((sub[sw_col] == "Ja").sum())
    diff_txt = f"{diff:+.1f}".replace("-", "−").replace(".", ",")

    if p_val is not None:
        signif = "signifikant" if p_val < 0.05 else "nicht signifikant"
        p_txt = f"{p_val:.2f}".replace(".", ",")
        untertitel = (
            "Durchschnittlicher Gender-Gap 2023 (Frauen − Männer, je 1.000 Ew.) "
            f"· Differenz {diff_txt} · Mann-Whitney p = {p_txt} ({signif})"
        )
    else:
        untertitel = (
            "Durchschnittlicher Gender-Gap 2023 (Frauen − Männer, je 1.000 Ew.) "
            f"· Differenz {diff_txt}"
        )

    # ------------------------------------------------------------
    # 3. Zeichnen
    # ------------------------------------------------------------
    labels = ["Stabile Regionen", "Strukturwandelregionen"]
    values = [mean_stabil, mean_sw]
    colors = [STIL.FLIEDER, STIL.LILA]

    fig, ax = plt.subplots(figsize=(10.5, 6.2), facecolor=STIL.BG)
    ax.set_facecolor(STIL.BG)

    bars = ax.bar(labels, values, color=colors, width=0.40, zorder=3)

    ax.axhline(0, color=STIL.INK, linewidth=1.6, zorder=4)
    ax.grid(axis="y", linestyle="--", linewidth=0.7, color=STIL.LINIE, zorder=0)

    # Dynamische y-Achse: mindestens 15 % Puffer unter dem kleinsten Wert,
    # aber wenigstens 1,5 Einheiten, damit das Wertelabel Platz hat.
    ymin = min(values) - max(abs(min(values)) * 0.15, 1.5)
    ymax = max(0.5, max(values) * 0.15 + 0.5)
    ax.set_ylim(ymin, ymax)

    ax.set_ylabel(
        "Gender-Gap Fortzugsrate (Frauen − Männer, je 1.000 Ew.)",
        fontsize=10.5, color=STIL.INK, labelpad=10,
    )

    for bar, val in zip(bars, values):
        val_text = f"{val:.1f}".replace(".", ",").replace("-", "−")
        if val < 0:
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                val - abs(ymin - min(values)) * 0.03,
                val_text,
                ha="center", va="top",
                fontsize=12.5, fontweight="bold", color=STIL.INK,
            )
        else:
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                val + abs(ymin - min(values)) * 0.03,
                val_text,
                ha="center", va="bottom",
                fontsize=12.5, fontweight="bold", color=STIL.INK,
            )

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.spines["bottom"].set_color(STIL.LINIE)
    ax.tick_params(axis="y", length=0, labelsize=9.5, labelcolor=STIL.MUTED)
    ax.tick_params(axis="x", length=0, labelsize=11, pad=10)
    for tick in ax.get_xticklabels():
        tick.set_fontweight("bold")
        tick.set_color(STIL.INK)

    # ------------------------------------------------------------
    # 4. Titel & Fußnote (ehrlich formuliert)
    # ------------------------------------------------------------
    ax.text(
        -0.07, 1.14,
        "Gender-Gap bei der Fortzugsrate 2023 nach Regionstyp",
        transform=ax.transAxes,
        fontfamily=STIL.TITEL, fontsize=19, fontweight="bold", color=STIL.INK,
    )
    ax.text(
        -0.07, 1.06,
        untertitel,
        transform=ax.transAxes,
        fontsize=10.0, color=STIL.MUTED,
    )

    fussnote = (
        "Ein negativer Wert bedeutet, dass die Fortzugsrate der Männer höher ist als die der Frauen. "
        "Je weiter der Wert unter null liegt, desto größer ist der Abstand. "
        f"Verglichen werden {n_ja} Strukturwandelregionen und {n_nein} übrige Kreise (Mittelwerte)."
    )
    if n_geheim > 0:
        fussnote += f" {n_geheim} Kreise ohne BA-Einstufung (Geheimhaltung) ausgeschlossen."
    ax.text(
        -0.07, -0.16,
        fussnote,
        transform=ax.transAxes,
        fontsize=8.8, color=STIL.MUTED, va="top", wrap=True,
    )

    fig.savefig(OUTPUT_FILE, dpi=300, bbox_inches="tight")
    plt.close(fig)

    print(
        f"Gespeichert: {OUTPUT_FILE}\n"
        f"  Stabile Regionen (n={(sub[sw_col] == 'Nein').sum()}): "
        f"{mean_stabil:+.2f}\n"
        f"  Strukturwandel  (n={(sub[sw_col] == 'Ja').sum()}):   "
        f"{mean_sw:+.2f}\n"
        f"  Differenz: {diff:+.2f}"
        + (f"  |  Mann-Whitney p = {p_val:.3f}" if p_val is not None else "")
    )


if __name__ == "__main__":
    main()