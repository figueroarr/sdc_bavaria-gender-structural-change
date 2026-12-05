"""
19_kontrolle_hochschule_stadtland.py

Kontrolliert den Zusammenhang zwischen Strukturwandel und der Veränderung
des Fortzugsrate-Gaps auf Stadt-Land-Struktur und Hochschulstandorte.

Warum nötig?
Hochschulstädte und kreisfreie Städte haben eine völlig andere Alters- und
Bildungswanderung als Flächenlandkreise. Ohne Kontrolle ist der Effekt des
Strukturwandels nicht sauber von Stadt-Land- oder Hochschul-Effekten
trennbar.

Zwei komplementäre Methoden (bei n = 96 Kreisen):
1. Multivariate OLS-Regressionen mit HC3-robusten Standardfehlern:
   - M1: nur Strukturwandel
   - M2: + Kreistyp (kreisfreie Stadt), LEP (ländlicher Raum), Studierende
   - M3 (ANCOVA): Gap 2023 ~ Strukturwandel + Gap 2013 + Kontrollen
2. Gematchte Landkreise-Stichprobe (1:1 Nearest-Neighbor ohne Zurücklegen):
   Ordnet jedem Strukturwandel-Landkreis den ähnlichsten übrigen Landkreis
   nach Studierendendichte, LEP-Kategorie und Ausgangs-Gap 2013 zu.
   Bei kleinen Stichproben robuster als komplexe Regressionsmodelle.

Ausgaben:
- analyse_kontrolle_regression.csv
- analyse_kontrolle_matching.csv
- matching_paare_landkreise.csv
"""
import numpy as np
import pandas as pd
from scipy import stats
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist

from config import INKAR_ZEITREIHE_FILE, JAHR_ENDE, JAHR_START, N_BOOT, PROCESSED_DIR, SEED
from stats_utils import make_rng, ols_hc3, vergleiche_gruppen

MASTER_FINAL = PROCESSED_DIR / "inkar_bayern_2023_master_final.csv"
GAPS_ZR = PROCESSED_DIR / "gaps_zeitreihe_kreise.csv"

REG_OUT = PROCESSED_DIR / "analyse_kontrolle_regression.csv"
MATCH_OUT = PROCESSED_DIR / "analyse_kontrolle_matching.csv"
PAARE_OUT = PROCESSED_DIR / "matching_paare_landkreise.csv"

PRIMAER = "Fortzugsrate-Gap Veränderung"
RNG = make_rng(SEED)

# ============================================================
# 1. DATEN LADEN & KONTROLLVARIABLEN AUFBEREITEN
# ============================================================
g = pd.read_csv(GAPS_ZR, sep=";", dtype={"Kennziffer": str})
m = pd.read_csv(MASTER_FINAL, sep=";", dtype={"Kennziffer": str})
z = pd.read_csv(INKAR_ZEITREIHE_FILE, sep=";", dtype={"Kennziffer": str})

for t in (g, m, z):
    t["Kennziffer"] = t["Kennziffer"].str.zfill(5)

meta_cols = [
    c for c in ("Kennziffer", "lep_gebietskategorie", "rmbh", "Delta_WZ08-BF")
    if c in m.columns
]
df = g.merge(m[meta_cols], on="Kennziffer", how="left", validate="one_to_one")

# Studierenden-Indikator aus INKAR-Zeitreihe finden (Block G)
stud_spalten = [
    c for c in z.columns
    if "studierende" in c.lower() and c.endswith(f"__{JAHR_ENDE}")
]
if not stud_spalten:
    # Fallback: jüngstes verfügbares Jahr nehmen
    alle_stud = sorted(c for c in z.columns if "studierende" in c.lower())
    if not alle_stud:
        raise KeyError("Kein 'Studierende'-Indikator in INKAR_ZEITREIHE_FILE gefunden.")
    stud_col = alle_stud[-1]
else:
    stud_col = stud_spalten[0]

print(f"Nutze Hochschul-Indikator: {stud_col}")
df = df.merge(
    z[["Kennziffer", stud_col]].rename(columns={stud_col: "studierende"}),
    on="Kennziffer",
    how="left",
    validate="one_to_one",
)

# Indikatorvariablen für Regressionen
df["sw_ja"] = np.where(
    df["strukturwandelregion"] == "Ja", 1.0,
    np.where(df["strukturwandelregion"] == "Nein", 0.0, np.nan),
)
df["ist_kreisfrei"] = (df["kreistyp"] == "Kreisfreie Stadt").astype(float)
df["ist_lr"] = (df["lep_gebietskategorie"] == "LR").astype(float)
df["hat_hochschule"] = (df["studierende"].fillna(0) > 0).astype(float)

print("\nVerteilung Strukturwandel x Kreistyp / LEP / Hochschule:")
sub_valid = df[df["strukturwandelregion"].isin(["Ja", "Nein"])]
print(pd.crosstab(sub_valid["strukturwandelregion"], sub_valid["kreistyp"]).to_string())
print()
print(pd.crosstab(sub_valid["strukturwandelregion"], sub_valid["lep_gebietskategorie"]).to_string())
print()
print(
    sub_valid.groupby("strukturwandelregion")[["studierende", "hat_hochschule"]]
    .agg(["count", "mean", "median", "max"])
    .round(2)
    .to_string()
)

# ============================================================
# 2. MULTIVARIATE REGRESSIONEN (HC3)
# ============================================================
teilmengen = {
    "alle Kreise": df,
    "ohne Ausreißer": df[~df["ausreisser"]],
    "nur Landkreise": df[df["kreistyp"] == "Landkreis"],
}

modelle = [
    ("M1: Baseline (nur SW)", PRIMAER, ["sw_ja"], ["Strukturwandel (Ja=1)"]),
    (
        "M2: + Kreistyp, LEP & Studierende",
        PRIMAER,
        ["sw_ja", "ist_kreisfrei", "ist_lr", "studierende"],
        ["Strukturwandel (Ja=1)", "Kreisfreie Stadt", "Ländlicher Raum (LR)", "Studierende"],
    ),
    (
        "M3: ANCOVA (Gap 2023 + Kontrollen)",
        f"Fortzugsrate-Gap {JAHR_ENDE}",
        ["sw_ja", f"Fortzugsrate-Gap {JAHR_START}", "ist_kreisfrei", "ist_lr", "studierende"],
        [
            "Strukturwandel (Ja=1)",
            f"Fortzugsrate-Gap {JAHR_START}",
            "Kreisfreie Stadt",
            "Ländlicher Raum (LR)",
            "Studierende",
        ],
    ),
]

reg_zeilen = []
for tname, d in teilmengen.items():
    for mname, y_col, x_cols, namen in modelle:
        # In "nur Landkreise" ist ist_kreisfrei konstant 0 -> entfernen
        aktive_cols = []
        aktive_namen = []
        for col, label in zip(x_cols, namen):
            if d[col].dropna().nunique() > 1:
                aktive_cols.append(col)
                aktive_namen.append(label)
        try:
            res = ols_hc3(d[y_col].to_numpy(), d[aktive_cols].to_numpy(), aktive_namen)
        except (ValueError, np.linalg.LinAlgError) as e:
            print(f"Regression übersprungen ({mname}, {tname}): {e}")
            continue
        res.insert(0, "Modell", mname)
        res.insert(1, "Teilmenge", tname)
        reg_zeilen.append(res)

reg_df = pd.concat(reg_zeilen, ignore_index=True)
reg_df.to_csv(REG_OUT, sep=";", index=False, encoding="utf-8-sig", float_format="%.4f")

pd.set_option("display.width", 220)
print("\n" + "=" * 75)
print("MULTIVARIATE REGRESSIONEN: EFFEKT VON STRUKTURWANDEL (HC3-SE)")
print("=" * 75)
print(
    reg_df.loc[
        reg_df["term"] == "Strukturwandel (Ja=1)",
        ["Modell", "Teilmenge", "n", "koeff", "se_hc3", "ci95_unten", "ci95_oben", "p"],
    ]
    .round(3)
    .to_string(index=False)
)

# ============================================================
# 3. GEMATCHTE STICHPROBE INNERHALB DER LANDKREISE (1:1)
# ============================================================
lk = df[
    (df["kreistyp"] == "Landkreis")
    & (df["strukturwandelregion"].isin(["Ja", "Nein"]))
].copy().reset_index(drop=True)

match_vars = ["studierende", "ist_lr", f"Fortzugsrate-Gap {JAHR_START}"]
lk_clean = lk.dropna(subset=match_vars + [PRIMAER]).copy().reset_index(drop=True)

# Z-Standardisierung für euklidische Distanz (Mahalanobis-Äquivalent auf diagonaler Kovarianz)
X_std = pd.DataFrame(index=lk_clean.index)
for v in match_vars:
    sd = lk_clean[v].std(ddof=1)
    X_std[v] = (lk_clean[v] - lk_clean[v].mean()) / (sd if sd > 0 else 1.0)

ja_idx = lk_clean.index[lk_clean["strukturwandelregion"] == "Ja"].to_numpy()
nein_idx = lk_clean.index[lk_clean["strukturwandelregion"] == "Nein"].to_numpy()

if len(ja_idx) >= 3 and len(nein_idx) >= len(ja_idx):
    dist_matrix = cdist(X_std.loc[ja_idx], X_std.loc[nein_idx], metric="euclidean")
    row_ind, col_ind = linear_sum_assignment(dist_matrix)

    matched_ja = ja_idx[row_ind]
    matched_nein = nein_idx[col_ind]
    paare_dist = dist_matrix[row_ind, col_ind]

    paare = pd.DataFrame({
        "SW_Kennziffer": lk_clean.loc[matched_ja, "Kennziffer"].values,
        "SW_Landkreis": lk_clean.loc[matched_ja, "kreisname"].values,
        "SW_Gap_Veränderung": lk_clean.loc[matched_ja, PRIMAER].values,
        "SW_Studierende": lk_clean.loc[matched_ja, "studierende"].values,
        "SW_LEP": lk_clean.loc[matched_ja, "lep_gebietskategorie"].values,
        "Kontroll_Kennziffer": lk_clean.loc[matched_nein, "Kennziffer"].values,
        "Kontroll_Landkreis": lk_clean.loc[matched_nein, "kreisname"].values,
        "Kontroll_Gap_Veränderung": lk_clean.loc[matched_nein, PRIMAER].values,
        "Kontroll_Studierende": lk_clean.loc[matched_nein, "studierende"].values,
        "Kontroll_LEP": lk_clean.loc[matched_nein, "lep_gebietskategorie"].values,
        "Paar_Differenz": (
            lk_clean.loc[matched_ja, PRIMAER].values
            - lk_clean.loc[matched_nein, PRIMAER].values
        ),
        "Distanz_z": paare_dist,
    })
    paare.to_csv(PAARE_OUT, sep=";", index=False, encoding="utf-8-sig", float_format="%.4f")

    # Covariate Balance prüfen (Standardized Mean Difference, SMD)
    print("\n" + "=" * 75)
    print(f"1:1-MATCHING INNERHALB DER LANDKREISE (n = {len(paare)} Paare)")
    print("=" * 75)
    print("\nCovariate Balance (Standardized Mean Difference, Ziel |SMD| < 0.10):")
    for v in match_vars:
        m1_vor = lk_clean.loc[ja_idx, v].mean()
        m0_vor = lk_clean.loc[nein_idx, v].mean()
        s_pool = np.sqrt(
            (lk_clean.loc[ja_idx, v].var(ddof=1) + lk_clean.loc[nein_idx, v].var(ddof=1)) / 2
        )
        smd_vor = (m1_vor - m0_vor) / s_pool if s_pool > 0 else 0.0

        m1_nach = lk_clean.loc[matched_ja, v].mean()
        m0_nach = lk_clean.loc[matched_nein, v].mean()
        smd_nach = (m1_nach - m0_nach) / s_pool if s_pool > 0 else 0.0
        print(
            f"  {v:28s} | SMD vorher: {smd_vor:+.3f} -> SMD nachher: {smd_nach:+.3f}"
        )

    # Gruppenvergleich + gepaarter Wilcoxon-Test auf den gematchten Paaren
    vergleich_match = vergleiche_gruppen(
        paare["SW_Gap_Veränderung"].to_numpy(),
        paare["Kontroll_Gap_Veränderung"].to_numpy(),
        RNG,
        N_BOOT,
    )
    w_stat, w_p = stats.wilcoxon(paare["Paar_Differenz"].to_numpy())
    vergleich_match["p_wilcoxon_gepaart"] = w_p

    match_res = pd.DataFrame([{"Vergleich": "1:1 Matched Landkreise", **vergleich_match}])
    match_res.to_csv(MATCH_OUT, sep=";", index=False, encoding="utf-8-sig", float_format="%.4f")

    print("\nErgebnis Matched Landkreise (SW minus Kontroll-Landkreis):")
    print(match_res.round(3).to_string(index=False))
    print("\nZugeordnete Landkreis-Paare:")
    print(
        paare[
            [
                "SW_Landkreis", "Kontroll_Landkreis",
                "SW_Gap_Veränderung", "Kontroll_Gap_Veränderung",
                "Paar_Differenz", "Distanz_z",
            ]
        ]
        .round(2)
        .to_string(index=False)
    )
else:
    print("\nWARNUNG: Zu wenige Landkreise für 1:1-Matching.")

print(f"\nGespeichert: {REG_OUT}\n             {MATCH_OUT}\n             {PAARE_OUT}")