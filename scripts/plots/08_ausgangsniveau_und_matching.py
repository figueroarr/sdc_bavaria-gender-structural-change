"""
scripts/plots/08_ausgangsniveau_und_matching.py

2-Panel-Abbildung:
  A) Ausgangsniveau 2013 vs. 2023 (alle 96 Kreise) — immer gezeichnet
  B) 1:1-Matching innerhalb der Landkreise (n Paare) — nur wenn
     matching_paare_landkreise.csv oder zwillingstest_paare.csv existiert

Falls die paarweise Matching-Datei fehlt, wird Panel B übersprungen und
eine klare Meldung mit den erwarteten Spalten ausgegeben (siehe Skript 19).

Datenquellen:
- data/processed/inkar_bayern_2023_master_final.csv (Skript 13)
- data/processed/gaps_zeitreihe_kreise.csv (Skript 16)
- data/processed/analyse_gaps_kreise.csv (Skript 07)
- OPTIONAL: data/processed/matching_paare_landkreise.csv
             oder data/processed/zwillingstest_paare.csv

Ausgabe: figures/08_ausgangsniveau_und_matching.png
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
GAPS_ZR_FILE = PROCESSED_DIR / "gaps_zeitreihe_kreise.csv"
GAPS_23_FILE = PROCESSED_DIR / "analyse_gaps_kreise.csv"
MATCHING_CANDIDATES = [
    PROCESSED_DIR / "matching_paare_landkreise.csv",
    PROCESSED_DIR / "zwillingstest_paare.csv",
]
OUTPUT_FILE = FIGURES_DIR / "08_ausgangsniveau_und_matching.png"

# Farben
COL_NEIN = STIL.GRAU
COL_GEHEIM = STIL.HELLGRAU
COL_SW = STIL.LILA
COL_CTRL = STIL.GRAU


def lade_matching_paare():
    """Lädt die paarweise Matching-Datei, falls vorhanden. Sonst None."""
    match_file = next((p for p in MATCHING_CANDIDATES if p.exists()), None)
    if match_file is None:
        print(
            "\n⚠️  KEINE MATCHING-PAARE-DATEI GEFUNDEN.\n"
            f"   Erwartet: {MATCHING_CANDIDATES[0].name} "
            f"oder {MATCHING_CANDIDATES[1].name}\n"
            "   → Panel B wird übersprungen.\n"
            "   → Erwartete Spalten (flexibel erkannt):\n"
            "        SW_Landkreis, Kontroll_Landkreis,\n"
            "        SW_Gap_Veränderung, Kontroll_Gap_Veränderung,\n"
            "        Paar_Differenz (optional)\n"
            "   Bitte in Skript 19 die Paar-Tabelle exportieren.\n"
        )
        return None

    paare = pd.read_csv(match_file, sep=";")
    print(f"Matching-Datei geladen: {match_file.name} ({len(paare)} Paare)")

    # Namen-Spalten erkennen
    sw_name_col = next(
        (c for c in paare.columns
         if ("sw" in c.lower() or "treat" in c.lower() or "behandelt" in c.lower())
         and "name" in c.lower()),
        None,
    )
    ctrl_name_col = next(
        (c for c in paare.columns
         if ("kontr" in c.lower() or "ctrl" in c.lower() or "zwilling" in c.lower()
             or "control" in c.lower())
         and "name" in c.lower()),
        None,
    )
    # Fallbacks, falls keine *_name-Spalten existieren
    if sw_name_col is None:
        sw_name_col = next(
            (c for c in paare.columns
             if c.lower() in ("sw_landkreis", "sw_kreis", "behandelt_name", "sw")),
            paare.columns[0],
        )
    if ctrl_name_col is None:
        ctrl_name_col = next(
            (c for c in paare.columns
             if c.lower() in ("kontroll_landkreis", "kontroll_kreis",
                              "kontrolle_name", "control", "zwilling")),
            paare.columns[1] if paare.shape[1] > 1 else paare.columns[0],
        )

    # Numerische Spalten erkennen
    num_cols = [c for c in paare.columns if pd.api.types.is_numeric_dtype(paare[c])]
    sw_val_col = next(
        (c for c in num_cols
         if ("sw" in c.lower() or "treat" in c.lower() or "_ja" in c.lower())
         and ("gap" in c.lower() or "wert" in c.lower() or "veränder" in c.lower()
              or "veraender" in c.lower())),
        None,
    )
    ctrl_val_col = next(
        (c for c in num_cols
         if ("kontr" in c.lower() or "ctrl" in c.lower() or "zwilling" in c.lower()
             or "_nein" in c.lower() or "control" in c.lower())
         and ("gap" in c.lower() or "wert" in c.lower() or "veränder" in c.lower()
              or "veraender" in c.lower())),
        None,
    )
    # Fallback: erste beiden numerischen Spalten
    if sw_val_col is None and len(num_cols) >= 1:
        sw_val_col = num_cols[0]
    if ctrl_val_col is None and len(num_cols) >= 2:
        ctrl_val_col = num_cols[1]

    if sw_val_col is None or ctrl_val_col is None:
        print(
            f"⚠️  Konnte numerische Vergleichsspalten in {match_file.name} nicht erkennen.\n"
            f"   Vorhandene Spalten: {list(paare.columns)}\n"
            "   → Panel B wird übersprungen."
        )
        return None

    # Einheitliches Format
    out = pd.DataFrame({
        "SW_Landkreis": paare[sw_name_col].astype(str),
        "Kontroll_Landkreis": paare[ctrl_name_col].astype(str),
        "SW_Gap_Veränderung": pd.to_numeric(paare[sw_val_col], errors="coerce"),
        "Kontroll_Gap_Veränderung": pd.to_numeric(paare[ctrl_val_col], errors="coerce"),
    })
    out["Paar_Differenz"] = out["SW_Gap_Veränderung"] - out["Kontroll_Gap_Veränderung"]
    out = out.dropna(subset=["SW_Gap_Veränderung", "Kontroll_Gap_Veränderung"]).reset_index(drop=True)

    if out.empty:
        print(f"⚠️  Keine gültigen Paare nach Drop von NaN in {match_file.name}.")
        return None

    return out


def main() -> None:
    # ------------------------------------------------------------
    # 1. Pflichtdateien prüfen
    # ------------------------------------------------------------
    for f in (MASTER_FILE, GAPS_ZR_FILE, GAPS_23_FILE):
        if not f.exists():
            raise FileNotFoundError(
                f"Pflichtdatei nicht gefunden: {f}\n"
                f"Bitte zuerst 13_integriere_master_strukturwandel.py, "
                f"16_gaps_zeitreihe.py und 07_analysiere_gender_gaps.py ausführen."
            )

    master = pd.read_csv(MASTER_FILE, sep=";", dtype={"Kennziffer": str})
    master["Kennziffer"] = master["Kennziffer"].str.zfill(5)

    gzr = pd.read_csv(GAPS_ZR_FILE, sep=";", dtype={"Kennziffer": str})
    gzr["Kennziffer"] = gzr["Kennziffer"].str.zfill(5)

    g23 = pd.read_csv(GAPS_23_FILE, sep=";", dtype={"Kennziffer": str})
    g23["Kennziffer"] = g23["Kennziffer"].str.zfill(5)

    df = master.merge(
        gzr.drop(columns=[c for c in gzr.columns if c in master.columns and c != "Kennziffer"]),
        on="Kennziffer", how="left",
    ).merge(
        g23.drop(columns=[c for c in g23.columns if c in master.columns and c != "Kennziffer"]),
        on="Kennziffer", how="left", suffixes=("", "_g23"),
    )

    # ------------------------------------------------------------
    # 2. Gap-Spalten 2013/2023 bestimmen
    # ------------------------------------------------------------
    col_2013 = next(
        (c for c in ["Fortzugsrate-Gap 2013", "gap_Fortzugsrate_2013"] if c in df.columns),
        None,
    )
    col_2023 = next(
        (c for c in ["Fortzugsrate-Gap 2023", "gap_Fortzugsrate"] if c in df.columns),
        None,
    )
    col_ver = next(
        (c for c in ["Fortzugsrate-Gap Veränderung", "fortzugsrate_gap_veraenderung"] if c in df.columns),
        None,
    )

    if col_2013 is not None and col_2023 is not None:
        df["_g13"] = pd.to_numeric(df[col_2013], errors="coerce")
        df["_g23"] = pd.to_numeric(df[col_2023], errors="coerce")
    elif col_2023 is not None and col_ver is not None:
        df["_g23"] = pd.to_numeric(df[col_2023], errors="coerce")
        df["_g13"] = df["_g23"] - pd.to_numeric(df[col_ver], errors="coerce")
    else:
        raise KeyError(
            "Spalten für Fortzugsrate-Gap 2013/2023 nicht gefunden.\n"
            f"Vorhandene Spalten: {list(df.columns)}"
        )

    # ------------------------------------------------------------
    # 3. Gruppen-Zuordnung
    # ------------------------------------------------------------
    sw_col = next(
        (c for c in ["strukturwandelregion", "Strukturwandelregion", "sw_region"]
         if c in df.columns),
        None,
    )
    if sw_col is None:
        raise KeyError(
            "Spalte 'strukturwandelregion' nicht gefunden. "
            "Bitte Skript 13 ausführen."
        )

    name_col = next(
        (c for c in ["kreisname", "Kreisname", "name"] if c in df.columns),
        "Kennziffer",
    )

    def gruppe(val):
        if pd.isna(val):
            return "Geheimhaltung"
        s = str(val).strip()
        if s == "Ja":
            return "Strukturwandel"
        if s == "Nein":
            return "Übrige Kreise"
        return "Geheimhaltung"

    df["_grp"] = df[sw_col].apply(gruppe)

    # ------------------------------------------------------------
    # 4. Matching-Paare laden (optional)
    # ------------------------------------------------------------
    paare = lade_matching_paare()

    # ------------------------------------------------------------
    # 5. Abbildung: 1 Panel (ohne Paare) oder 2 Panels (mit Paaren)
    # ------------------------------------------------------------
    if paare is None:
        fig, ax1 = plt.subplots(1, 1, figsize=(9.5, 8.0), facecolor=STIL.BG)
        axes = (ax1,)
    else:
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.5, 7.2), facecolor=STIL.BG)
        fig.subplots_adjust(wspace=0.46)
        axes = (ax1, ax2)

    # ==========================================================
    # PANEL A: Ausgangsniveau 2013 vs. 2023
    # ==========================================================
    ax1.set_facecolor(STIL.BG)
    ax1.grid(True, linestyle=":", linewidth=0.6, color=STIL.LINIE, zorder=0)

    valid = df.dropna(subset=["_g13", "_g23"]).copy()
    if valid.empty:
        raise ValueError("Keine gültigen Gap-Werte für 2013 und 2023 vorhanden.")

    # Dynamische Achsen (5 % Puffer, mind. ±5)
    all_vals = pd.concat([valid["_g13"], valid["_g23"]])
    pad = max((all_vals.max() - all_vals.min()) * 0.05, 5.0)
    lim_min = float(all_vals.min() - pad)
    lim_max = float(all_vals.max() + pad)

    ax1.plot([lim_min, lim_max], [lim_min, lim_max],
             linestyle="--", color=STIL.MUTED, linewidth=1.0,
             label="Unverändert (2013 = 2023)", zorder=1)

    style_map = {
        "Übrige Kreise": (COL_NEIN, f"Übrige Kreise (n={(df['_grp'] == 'Übrige Kreise').sum()})"),
        "Geheimhaltung": (COL_GEHEIM, f"Geheimhaltung (n={(df['_grp'] == 'Geheimhaltung').sum()})"),
        "Strukturwandel": (COL_SW, f"Strukturwandel (n={(df['_grp'] == 'Strukturwandel').sum()})"),
    }

    for grp_key in ["Übrige Kreise", "Geheimhaltung", "Strukturwandel"]:
        sub = valid[valid["_grp"] == grp_key]
        if sub.empty:
            continue
        col_hex, lbl = style_map[grp_key]
        ax1.scatter(
            sub["_g13"], sub["_g23"],
            s=36, color=col_hex,
            edgecolors=STIL.MUTED if grp_key == "Geheimhaltung" else "none",
            linewidths=0.8, alpha=0.88,
            label=lbl,
            zorder=4 if grp_key == "Strukturwandel" else 3,
        )

    # Ausreißer beschriften (Top 5 nach Betrag von 2023)
    top5 = valid.reindex(valid["_g23"].abs().sort_values(ascending=False).index).head(5)
    for _, r in top5.iterrows():
        # Namen links vom Punkt, sonst ragen sie über den rechten Rand hinaus
        ax1.text(
            r["_g13"] - 1.2, r["_g23"],
            str(r[name_col]), fontsize=7.6, color=STIL.MUTED, va="center", ha="right",
        )

    ax1.set_xlim(lim_min, lim_max)
    ax1.set_ylim(lim_min, lim_max)
    ax1.set_xlabel("Fortzugsrate-Gap 2013 (F − M, je 1.000 Ew.)", fontsize=9.5, color=STIL.INK)
    ax1.set_ylabel("Fortzugsrate-Gap 2023 (F − M, je 1.000 Ew.)", fontsize=9.5, color=STIL.INK)
    ax1.set_title(
        f"A) Ausgangsniveau 2013 vs. 2023 (n={len(valid)} Kreise)",
        fontfamily=STIL.TITEL, fontsize=13, fontweight="bold", color=STIL.INK, pad=12, loc="left",
    )
    ax1.tick_params(labelsize=8.8)
    ax1.legend(loc="upper left", fontsize=8.0, frameon=True,
               facecolor=STIL.BG, edgecolor=STIL.BG)

    # ==========================================================
    # PANEL B: 1:1-Matching (nur wenn Paare vorhanden)
    # ==========================================================
    if paare is not None:
        ax2.set_facecolor(STIL.BG)
        ax2.grid(axis="x", linestyle=":", linewidth=0.6, color=STIL.LINIE, zorder=0)
        ax2.axvline(0, linestyle="--", color=STIL.MUTED, linewidth=1.0, zorder=2)

        paare_sorted = paare.sort_values("Paar_Differenz", ascending=True).reset_index(drop=True)
        y_pos = np.arange(len(paare_sorted))

        for i, r in paare_sorted.iterrows():
            ax2.plot(
                [r["Kontroll_Gap_Veränderung"], r["SW_Gap_Veränderung"]],
                [i, i],
                color=STIL.MUTED, linewidth=1.5, zorder=2,
            )

        ax2.scatter(
            paare_sorted["Kontroll_Gap_Veränderung"], y_pos,
            s=48, color=COL_CTRL,
            label="Gematchter Kontroll-Landkreis", zorder=4,
        )
        ax2.scatter(
            paare_sorted["SW_Gap_Veränderung"], y_pos,
            s=48, color=COL_SW,
            label="Strukturwandel-Landkreis", zorder=5,
        )

        ylabels = [
            f"{r['SW_Landkreis']}\nvs. {r['Kontroll_Landkreis']}"
            for _, r in paare_sorted.iterrows()
        ]
        ax2.set_yticks(y_pos)
        ax2.set_yticklabels(ylabels, fontsize=7.6, color=STIL.INK)
        ax2.set_xlabel("Veränderung Fortzugsrate-Gap 2013–2023 (je 1.000 Ew.)",
                       fontsize=9.5, color=STIL.INK)
        ax2.set_title(
            f"B) 1:1-Matching innerhalb der Landkreise (n = {len(paare_sorted)} Paare)",
            fontfamily=STIL.TITEL, fontsize=13, fontweight="bold", color=STIL.INK, pad=12, loc="left",
        )
        ax2.tick_params(axis="x", labelsize=8.8)
        ax2.legend(loc="upper left", fontsize=8.0, frameon=True,
                   facecolor=STIL.BG, edgecolor=STIL.BG)
    else:
        # Panel-A-Fußnote, dass B fehlt
        ax1.text(
            0.0, -0.14,
            "Panel B (1:1-Matching) wurde übersprungen, "
            "weil keine paarweise Matching-Datei vorliegt.\n"
            "Bitte Skript 19 so erweitern, dass es matching_paare_landkreise.csv exportiert.",
            transform=ax1.transAxes, fontsize=8.5, color=STIL.MUTED, va="top",
        )

    fig.savefig(OUTPUT_FILE, dpi=300, bbox_inches="tight")
    plt.close(fig)

    print(f"\nGespeichert: {OUTPUT_FILE}")
    print(f"  Panel A: n={len(valid)} Kreise, Achse {lim_min:.1f} bis {lim_max:.1f}")
    if paare is not None:
        print(f"  Panel B: {len(paare)} Paare")


if __name__ == "__main__":
    main()