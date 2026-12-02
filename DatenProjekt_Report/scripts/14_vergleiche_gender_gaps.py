"""
14_vergleiche_gender_gaps.py

Vergleicht geschlechtsspezifische Wanderungsindikatoren zwischen
Strukturwandelregionen und den übrigen Kreisen (Querschnitt 2023, deskriptiv).

Gap = Frauen - Männer. Ein NEGATIVER Gap heißt: der Männerwert ist höher.
Verglichen wird, wie sich der Gap zwischen den Gruppen unterscheidet
(Gruppe "Ja" minus Gruppe "Nein"), nicht der Betrag des Gaps.

Zielgrößen
- Fortzugsrate-Gap (Brutto),
- Zuzugsrate-Gap,
- Binnenwanderungssaldo-Gap (Netto, direkte Antwort auf Abwanderung),
- Außenwanderungssaldo-Gap,
- Fortzugsrate-Verhältnis Frauen/Männer (relatives Maß: unabhängig davon,
  wie mobil ein Kreis insgesamt ist),
- Frauenanteil der 20- bis unter 40-Jährigen (Niveau, kein Gap).

Robustheit: Kreise mit extremen Außenwanderungs-Gaps (|Gap| > Schwelle)
sind verdächtig, vom INKAR-Asylbewerber-Effekt verzerrt zu sein
(Außenwanderungsgewinn in Aufnahmeeinrichtungen, spätere Fortzüge als
Binnenwanderungsverlust). Sie werden in einer eigenen Teilmenge
ausgeschlossen. Medianwerte stehen neben den Mittelwerten, weil einzelne
Ausreißer den Mittelwert stark bewegen können.

Je Zielgröße und Definition von "Strukturwandelregion":
Mittelwert/Median beider Gruppen, Differenz, 95-%-Bootstrap-Intervall der
Mittelwertdifferenz, Mann-Whitney-U-Test, Benjamini-Hochberg-korrigierter
q-Wert (je Definition x Teilmenge) und Cliff's Delta (Effektstärke).

Ausgaben:
- analyse_strukturwandel_vergleich.csv
- abbildungen/boxplot_<zielgroesse>.png (falls matplotlib vorhanden)

Hinweis: Querschnittsvergleich 2023 (deskriptiv / flankierend zur
Zeitreihenanalyse in Skript 16). Zusammenhänge, keine Ursachen.
"""
import numpy as np
import pandas as pd
from scipy import stats

from config import INKAR_ZEITREIHE_FILE, PROCESSED_DIR

MASTER_FINAL = PROCESSED_DIR / "inkar_bayern_2023_master_final.csv"
GAPS_FILE = PROCESSED_DIR / "analyse_gaps_kreise.csv"
OUTPUT_FILE = PROCESSED_DIR / "analyse_strukturwandel_vergleich.csv"
FIGURE_DIR = PROCESSED_DIR / "abbildungen"

N_BOOTSTRAP = 5000
SEED = 42

# Anzeigename -> Spaltenname
ZIELGROESSEN = {
    "Fortzugsrate-Gap (F-M)": "gap_Fortzugsrate",
    "Zuzugsrate-Gap (F-M)": "gap_Zuzugsrate",
    "Binnenwanderungssaldo-Gap (F-M)": "gap_Binnenwanderungssaldo",
    "Außenwanderungssaldo-Gap (F-M)": "gap_Außenwanderungssaldo",
    "Fortzugsrate-Verhältnis (F/M)": "ratio_Fortzugsrate",
    "Frauenanteil 20-40 J. (Niveau)": "Frauenanteil 20 bis unter 40 Jahre",
}

# Anzeigename -> Spalte aus Skript 13
DEFINITIONEN = {
    "Haupt: Anteil <= -2 Pp UND Beschäftigte absolut runter":
        "strukturwandelregion",
    "Sensitivität: nur Anteil <= -1 Pp": "sw_anteil_1pp",
    "Sensitivität: nur Anteil <= -2 Pp": "sw_anteil_2pp",
    "Sensitivität: nur Anteil <= -3 Pp": "sw_anteil_3pp",
}

HAUPTDEFINITION = "strukturwandelregion"

# Kreise mit |Außenwanderungssaldo-Gap| über dieser Schwelle gelten als
# verdächtig verzerrt (siehe Docstring).
AUSREISSER_SCHWELLE = 10.0
HAUPTZIEL = "gap_Fortzugsrate"


# ============================================================
# 1. DATEN LADEN & KONSISTENZ PRÜFEN
# ============================================================
df_master = pd.read_csv(MASTER_FINAL, sep=";", dtype={"Kennziffer": str})
df_gaps = pd.read_csv(GAPS_FILE, sep=";", dtype={"Kennziffer": str})

df_master["Kennziffer"] = df_master["Kennziffer"].str.zfill(5)
df_gaps["Kennziffer"] = df_gaps["Kennziffer"].str.zfill(5)

gap_spalten = [c for c in df_gaps.columns if c.startswith("gap_")]

master_spalten = ["Kennziffer", "kreisname", "kreistyp", "lep_gebietskategorie"]
master_spalten += [c for c in DEFINITIONEN.values() if c in df_master.columns]
master_spalten += [
    c for c in ZIELGROESSEN.values()
    if c in df_master.columns and c not in master_spalten
]
master_spalten += [
    c for c in ("Fortzugsrate Frauen", "Fortzugsrate Männer")
    if c in df_master.columns
]

df = df_master[master_spalten].merge(
    df_gaps[["Kennziffer"] + gap_spalten],
    on="Kennziffer",
    how="inner",
    validate="one_to_one",
)

# Division-by-Zero-Guard für das relative Fortzugsrate-Verhältnis
if {"Fortzugsrate Frauen", "Fortzugsrate Männer"} <= set(df.columns):
    frauen = df["Fortzugsrate Frauen"]
    maenner = df["Fortzugsrate Männer"]
    null_maenner = int((maenner == 0).sum())
    if null_maenner > 0:
        print(
            f"WARNUNG: {null_maenner} Kreis(e) mit Fortzugsrate Männer == 0 "
            "-> ratio_Fortzugsrate auf NaN gesetzt."
        )
    df["ratio_Fortzugsrate"] = np.where(
        maenner > 0, frauen / maenner, np.nan
    )

# Konsistenz-Check 2023er-Fortzugsrate-Gap gegen Zeitreihen-Export (Skript 15)
if INKAR_ZEITREIHE_FILE.exists() and "gap_Fortzugsrate" in df.columns:
    df_zr = pd.read_csv(INKAR_ZEITREIHE_FILE, sep=";", dtype={"Kennziffer": str})
    df_zr["Kennziffer"] = df_zr["Kennziffer"].str.zfill(5)
    if {"Fortzugsrate Frauen__2023", "Fortzugsrate Männer__2023"} <= set(df_zr.columns):
        df_zr["gap_zr_2023"] = (
            df_zr["Fortzugsrate Frauen__2023"] - df_zr["Fortzugsrate Männer__2023"]
        )
        check = df[["Kennziffer", "kreisname", "gap_Fortzugsrate"]].merge(
            df_zr[["Kennziffer", "gap_zr_2023"]], on="Kennziffer", how="inner"
        )
        diff = (check["gap_Fortzugsrate"] - check["gap_zr_2023"]).abs()
        if diff.max() > 0.01:
            print(
                f"WARNUNG: Abweichung zwischen Skript 07 und Zeitreihe 2023 "
                f"(max. Diff = {diff.max():.4f})."
            )
        else:
            print(
                f"OK: 2023er Fortzugsrate-Gap konsistent zwischen Skript 07 "
                f"und Zeitreihe (max. Diff = {diff.max():.4f})."
            )

ziele = {
    name: spalte for name, spalte in ZIELGROESSEN.items() if spalte in df.columns
}
fehlende_ziele = [n for n, s in ZIELGROESSEN.items() if s not in df.columns]
if fehlende_ziele:
    print("HINWEIS: Zielgrößen nicht gefunden und übersprungen:")
    for n in fehlende_ziele:
        print(f"  - {n}")
    print("Verfügbare Gap-Spalten:", gap_spalten)

definitionen = {
    name: spalte for name, spalte in DEFINITIONEN.items() if spalte in df.columns
}

if HAUPTDEFINITION not in df.columns:
    raise SystemExit(
        "Spalte 'strukturwandelregion' fehlt. Zuerst 11 und 13 ausführen."
    )

# ============================================================
# 2. STRUKTURWANDELREGIONEN, FEHLENDE & AUSREISSER AUSWEISEN
# ============================================================
sw_ja = df[df[HAUPTDEFINITION] == "Ja"].sort_values("kreisname")
ohne = df[~df[HAUPTDEFINITION].isin(["Ja", "Nein"])]

print("=" * 70)
print("DATENBASIS (QUERSCHNITT 2023)")
print("=" * 70)
print(f"Kreise gesamt: {len(df)}")
print(f"Strukturwandelregionen ('Ja'): {len(sw_ja)}")
if not sw_ja.empty:
    print(
        sw_ja[["Kennziffer", "kreisname", "kreistyp", "lep_gebietskategorie"]]
        .to_string(index=False)
    )

print(f"\nOhne Strukturwandel-Einstufung (Geheimhaltung): {len(ohne)}")
if not ohne.empty:
    print(ohne["kreistyp"].value_counts().to_string())
    print("-> Fehlen vor allem kreisfreie Städte, ist der Vergleich "
          "nicht für Städte aussagekräftig.")

if "gap_Außenwanderungssaldo" in df.columns:
    ausreisser = df[
        df["gap_Außenwanderungssaldo"].abs() > AUSREISSER_SCHWELLE
    ]
    print(
        f"\nKreise mit |Außenwanderungs-Gap| > {AUSREISSER_SCHWELLE:g} "
        f"(Verdacht auf Asyl-Verzerrung): {len(ausreisser)}"
    )
    print(
        ausreisser[
            ["kreisname", "gap_Außenwanderungssaldo", HAUPTDEFINITION]
        ].to_string(index=False)
    )

# ============================================================
# 3. STATISTIK (MIT BENJAMINI-HOCHBERG-KORREKTUR)
# ============================================================
rng = np.random.default_rng(SEED)

TEILMENGEN = {
    "alle Kreise": lambda d: d,
    "nur Landkreise": lambda d: d[d["kreistyp"] == "Landkreis"],
    "nur ländlicher Raum (LR)": lambda d: d[d["lep_gebietskategorie"] == "LR"],
    "ohne Wanderungs-Ausreißer": lambda d: d[
        d["gap_Außenwanderungssaldo"].abs() <= AUSREISSER_SCHWELLE
    ],
    "Landkreise ohne Wanderungs-Ausreißer": lambda d: d[
        (d["kreistyp"] == "Landkreis")
        & (d["gap_Außenwanderungssaldo"].abs() <= AUSREISSER_SCHWELLE)
    ],
}


def vergleiche(ja, nein):
    """Kennzahlen für zwei Gruppen (Arrays ohne NaN)."""
    ergebnis = {
        "n_ja": len(ja),
        "n_nein": len(nein),
        "mittel_ja": ja.mean(),
        "mittel_nein": nein.mean(),
        "median_ja": np.median(ja),
        "median_nein": np.median(nein),
    }
    ergebnis["diff_mittel"] = ergebnis["mittel_ja"] - ergebnis["mittel_nein"]
    ergebnis["diff_median"] = ergebnis["median_ja"] - ergebnis["median_nein"]

    # Bootstrap-Intervall der Mittelwertdifferenz
    boot = np.empty(N_BOOTSTRAP)
    for i in range(N_BOOTSTRAP):
        boot[i] = (
            rng.choice(ja, len(ja)).mean() - rng.choice(nein, len(nein)).mean()
        )
    ergebnis["ci95_unten"], ergebnis["ci95_oben"] = np.percentile(
        boot, [2.5, 97.5]
    )

    # Mann-Whitney-U und Cliff's Delta
    u, p = stats.mannwhitneyu(ja, nein, alternative="two-sided")
    ergebnis["p_mannwhitney"] = p
    ergebnis["cliffs_delta"] = 2 * u / (len(ja) * len(nein)) - 1
    return ergebnis


zeilen = []

for ziel_name, ziel_col in ziele.items():
    for def_name, def_col in definitionen.items():
        for teil_name, teil_fkt in TEILMENGEN.items():
            teil = teil_fkt(df)
            teil = teil[teil[def_col].isin(["Ja", "Nein"])]

            ja = teil.loc[teil[def_col] == "Ja", ziel_col].dropna().to_numpy()
            nein = teil.loc[teil[def_col] == "Nein", ziel_col].dropna().to_numpy()

            if len(ja) < 3 or len(nein) < 3:
                continue

            zeile = {
                "zielgroesse": ziel_name,
                "definition": def_name,
                "teilmenge": teil_name,
            }
            zeile.update(vergleiche(ja, nein))
            zeilen.append(zeile)

ergebnisse = pd.DataFrame(zeilen)

# Benjamini-Hochberg-Korrektur (FDR) je Definition x Teilmenge über alle Zielgrößen
ergebnisse["q_benjamini_hochberg"] = np.nan
for (def_name, teil_name), idx in ergebnisse.groupby(
    ["definition", "teilmenge"]
).groups.items():
    p_vals = ergebnisse.loc[idx, "p_mannwhitney"].to_numpy()
    ergebnisse.loc[idx, "q_benjamini_hochberg"] = stats.false_discovery_control(
        p_vals, method="bh"
    )

ergebnisse.to_csv(OUTPUT_FILE, sep=";", index=False, encoding="utf-8-sig")

# ============================================================
# 4. AUSGABE
# ============================================================
print("\n" + "=" * 70)
print("VERGLEICH: STRUKTURWANDELREGIONEN (Ja) vs. ÜBRIGE KREISE (Nein)")
print("Gap = Frauen - Männer; negativ = Männerwert höher.")
print("diff = Wert der Gruppe 'Ja' minus Wert der Gruppe 'Nein'.")
print("=" * 70)

anzeige = [
    "zielgroesse", "teilmenge", "n_ja", "n_nein",
    "mittel_ja", "mittel_nein", "median_ja", "median_nein",
    "diff_mittel", "ci95_unten", "ci95_oben",
    "p_mannwhitney", "q_benjamini_hochberg", "cliffs_delta",
]

HAUPT_NAME = next(k for k, v in DEFINITIONEN.items() if v == HAUPTDEFINITION)
haupt = ergebnisse[ergebnisse["definition"] == HAUPT_NAME]

print("\n--- Hauptdefinition ---")
print(haupt[anzeige].round(3).to_string(index=False))

print("\n--- Sensitivität der Schwelle (Zielgröße Fortzugsrate-Gap, "
      "alle Kreise) ---")
sens = ergebnisse[
    (ergebnisse["zielgroesse"] == "Fortzugsrate-Gap (F-M)")
    & (ergebnisse["teilmenge"] == "alle Kreise")
]
print(
    sens[[
        "definition", "n_ja", "n_nein", "diff_mittel",
        "ci95_unten", "ci95_oben", "p_mannwhitney", "q_benjamini_hochberg"
    ]]
    .round(3).to_string(index=False)
)

print(
    "\nHinweis: Querschnittsanalyse 2023 (Zusammenhänge, keine Kausalität). "
    "q_benjamini_hochberg korrigiert nach Benjamini-Hochberg über die "
    "Zielgrößen innerhalb jeder Kombination aus Definition und Teilmenge."
)

# ============================================================
# 5. BOXPLOTS
# ============================================================
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
except ImportError:
    print("\nmatplotlib nicht installiert: Boxplots übersprungen.")
else:
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)

    for ziel_name, ziel_col in ziele.items():
        teil = df[df[HAUPTDEFINITION].isin(["Ja", "Nein"])]
        gruppen = [
            teil.loc[teil[HAUPTDEFINITION] == w, ziel_col].dropna()
            for w in ("Ja", "Nein")
        ]
        if min(len(g) for g in gruppen) < 3:
            continue

        fig, ax = plt.subplots(figsize=(6, 4.5))
        ax.boxplot(
            gruppen,
            tick_labels=[
                f"Strukturwandel\n(n={len(gruppen[0])})",
                f"übrige Kreise\n(n={len(gruppen[1])})",
            ],
            showmeans=True,
        )
        for i, g in enumerate(gruppen, start=1):
            ax.scatter(
                rng.normal(i, 0.04, len(g)), g, alpha=0.45, s=14, zorder=3
            )
        ax.set_title(f"{ziel_name} (2023)")
        ax.set_ylabel(ziel_name)
        ax.axhline(0, color="grey", linewidth=0.6)
        fig.tight_layout()

        name = (
            ziel_col.replace(" ", "_").replace("ä", "ae").replace("ö", "oe")
            .replace("ü", "ue").replace("ß", "ss")
        )
        fig.savefig(FIGURE_DIR / f"boxplot_{name}.png", dpi=150)
        plt.close(fig)

    print(f"\nBoxplots gespeichert in: {FIGURE_DIR}")

print(f"\nErgebnistabelle gespeichert: {OUTPUT_FILE}")