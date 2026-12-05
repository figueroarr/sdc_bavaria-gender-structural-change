"""
17_strukturwandel_inkar.py

Zweite, unabhängige Messung des Strukturwandels aus INKAR (Block G) als
Robustheitsprüfung für die BA-Definition aus 11-13.

Messgröße: Veränderung "Beschäftigte Sekundärer Sektor" 2013 -> 2023
(Anteil an allen SV-Beschäftigten in Prozent; Primär + Sekundär + Tertiär = 100).
Sekundärer Sektor = Produzierendes Gewerbe inkl. Bau, entspricht B-F.

Hinweise zu den Daten
- "Industriequote" ist KEIN Beschäftigtenanteil (Werte bis 83 bei Summe
  der Sektoren = 100), sie wird hier nicht verwendet.
- Der Sektoranteil sinkt fast überall (Median etwa -2 Pp). Eine feste
  Schwelle von -2 Pp trennt daher kaum. Deshalb zwei relative Definitionen:
  untere Quartilsgrenze (stärkster Rückgang) und Schwelle -3 Pp.
- 4 Kreise ohne 2023-Wert (INKAR-Geheimhaltung): bleiben NaN, nie 0.
- INKAR-Daten enthalten keine absoluten Zahlen, die Zusatzbedingung
  "absolute Beschäftigung sinkt" ist hier nicht prüfbar.

Teil 1: Wie gut stimmen BA- und INKAR-Definition überein (Kreuztabelle,
        Spearman-Korrelation der Veränderungen)?
Teil 2: Gap-Vergleich (Fortzugsrate-Gap-Veränderung, F/M-Verhältnis) mit
        beiden INKAR-Definitionen, wie in 16 (inkl. BH-Korrektur).
Teil 3: Explorativ, kontinuierlich: Spearman-Korrelation der
        Sektor-Veränderung mit Frauen-relevanten Indikatoren (inkl. BH-Korrektur).

Zusammenhänge, keine Ursachen.
Ausgaben: strukturwandel_inkar_kreise.csv, analyse_strukturwandel_inkar.csv,
          analyse_korrelationen_sektor.csv
"""
import numpy as np
import pandas as pd
from scipy import stats

from config import INKAR_ZEITREIHE_FILE, JAHR_ENDE, JAHR_START, N_BOOT, PROCESSED_DIR, SEED
from stats_utils import bh, make_rng, vergleiche_gruppen

MASTER_FINAL = PROCESSED_DIR / "inkar_bayern_2023_master_final.csv"
GAPS = PROCESSED_DIR / "gaps_zeitreihe_kreise.csv"
RNG = make_rng(SEED)

z = pd.read_csv(INKAR_ZEITREIHE_FILE, sep=";", dtype={"Kennziffer": str})
m = pd.read_csv(MASTER_FINAL, sep=";", dtype={"Kennziffer": str})
g = pd.read_csv(GAPS, sep=";", dtype={"Kennziffer": str})
for t in (z, m, g):
    t["Kennziffer"] = t["Kennziffer"].str.zfill(5)

S = "Beschäftigte Sekundärer Sektor"
df = g.merge(
    m[["Kennziffer", "Delta_WZ08-BF"]], on="Kennziffer", how="left", validate="one_to_one"
)
df["sek_veraenderung"] = (
    z.set_index("Kennziffer")[f"{S}__{JAHR_ENDE}"]
    - z.set_index("Kennziffer")[f"{S}__{JAHR_START}"]
).reindex(df["Kennziffer"]).values

v = df["sek_veraenderung"]
q25 = v.quantile(0.25)
KEIN = "Keine Daten"
df["sw_inkar_quartil"] = np.where(v.isna(), KEIN, np.where(v <= q25, "Ja", "Nein"))
df["sw_inkar_3pp"] = np.where(v.isna(), KEIN, np.where(v <= -3, "Ja", "Nein"))
df.to_csv(PROCESSED_DIR / "strukturwandel_inkar_kreise.csv", sep=";", index=False, encoding="utf-8-sig")

print(f"INKAR-Sektorveränderung: n={v.notna().sum()}, Median {v.median():.2f} Pp, "
      f"unteres Quartil {q25:.2f} Pp")
print(f"  sw_inkar_quartil Ja: {(df.sw_inkar_quartil == 'Ja').sum()}, "
      f"sw_inkar_3pp Ja: {(df.sw_inkar_3pp == 'Ja').sum()}, ohne Daten: {v.isna().sum()}")

# ------------------------------------------------------------
# Teil 1: Übereinstimmung mit BA-Definition
# ------------------------------------------------------------
ok = df[["sek_veraenderung", "Delta_WZ08-BF"]].dropna()
rho, p = stats.spearmanr(ok["sek_veraenderung"], ok["Delta_WZ08-BF"])
print(f"\nTeil 1: Spearman BA-Delta B-F vs. INKAR-Sektorveränderung: rho={rho:.2f}, p={p:.4f}, n={len(ok)}")
print("Kreuztabelle BA-Hauptdefinition x INKAR-Quartil:")
print(pd.crosstab(df["strukturwandelregion"], df["sw_inkar_quartil"]).to_string())
ueber = df[(df.strukturwandelregion == "Ja") & (df.sw_inkar_quartil == "Ja")]["kreisname"].tolist()
print(f"Von beiden Definitionen als Strukturwandel eingestuft ({len(ueber)}): {', '.join(ueber)}")

# ------------------------------------------------------------
# Teil 2: Gap-Vergleich mit INKAR-Gruppen (inkl. BH-Korrektur)
# ------------------------------------------------------------
ZIELE = ["Fortzugsrate-Gap Veränderung", "Zuzugsrate-Gap Veränderung", "Fortzugsrate F/M Veränderung"]
TEIL = {
    "alle Kreise": df,
    "nur Landkreise": df[df["kreistyp"].str.contains("Landkreis", na=False)],
    "ohne Ausreißer": df[~df["ausreisser"]],
}
teil_tabellen = []
for gruppe in ("strukturwandelregion", "sw_inkar_quartil", "sw_inkar_3pp"):
    for teil, d in TEIL.items():
        sub = []
        for ziel in ZIELE:
            ja = d.loc[d[gruppe] == "Ja", ziel].dropna()
            nein = d.loc[d[gruppe] == "Nein", ziel].dropna()
            r = vergleiche_gruppen(ja, nein, RNG, N_BOOT)
            if r is None:
                continue
            sub.append({
                "Definition": gruppe,
                "Zielgröße": ziel,
                "Teilmenge": teil,
                "n Ja": r["n_ja"],
                "n Nein": r["n_nein"],
                "Median Ja": r["median_ja"],
                "Median Nein": r["median_nein"],
                "Differenz (Mittel)": r["diff_mittel"],
                "CI95 unten": r["ci95_unten"],
                "CI95 oben": r["ci95_oben"],
                "Mann-Whitney p": r["p_mannwhitney"],
                "Cliffs delta": r["cliffs_delta"],
            })
        if sub:
            t = pd.DataFrame(sub)
            t["q (BH)"] = bh(t["Mann-Whitney p"])
            teil_tabellen.append(t)

erg = pd.concat(teil_tabellen, ignore_index=True)
erg.to_csv(
    PROCESSED_DIR / "analyse_strukturwandel_inkar.csv",
    sep=";", index=False, encoding="utf-8-sig", float_format="%.4f",
)
pd.set_option("display.width", 220)
print("\nTeil 2: Fortzugsrate-Gap-Veränderung (Ja minus Nein; q = BH je Definition x Teilmenge):")
print(erg[erg["Zielgröße"] == "Fortzugsrate-Gap Veränderung"][
    ["Definition", "Teilmenge", "n Ja", "n Nein", "Median Ja", "Median Nein",
     "Differenz (Mittel)", "CI95 unten", "CI95 oben", "Mann-Whitney p", "q (BH)", "Cliffs delta"]
].round(3).to_string(index=False))

# ------------------------------------------------------------
# Teil 3: kontinuierlich, explorativ (inkl. BH-Korrektur)
# ------------------------------------------------------------
def veraenderung(name):
    zz = z.set_index("Kennziffer")
    return (zz[f"{name}__{JAHR_ENDE}"] - zz[f"{name}__{JAHR_START}"]).reindex(df["Kennziffer"]).values


def niveau(name, jahr):
    return z.set_index("Kennziffer")[f"{name}__{jahr}"].reindex(df["Kennziffer"]).values


merkmale = {
    "Veränd. Fortzugsrate-Gap (F-M)": df["Fortzugsrate-Gap Veränderung"].values,
    "Veränd. Erwerbsquote Frauen": veraenderung("Erwerbsquote Frauen"),
    "Veränd. Erwerbsquote-Gap (F-M)": df["Erwerbsquote-Gap Veränderung"].values,
    "Veränd. Teilzeit Frauen": veraenderung("Teilzeitbeschäftige Frauen"),
    "Veränd. Minijobs Frauen": veraenderung("Anteil Minijobs (Frauen)"),
    "Veränd. Arbeitslosenquote Frauen": veraenderung("Arbeitslosenquote Frauen"),
    "Veränd. Betreuungsquote Vorschulkinder": veraenderung("Betreuungsquote Vorschulkinder"),
    "Veränd. Betreuungsquote Kleinkinder": veraenderung("Betreuungsquote Kleinkinder"),
    "Veränd. Alleinerziehende (Leistungsberechtigte)": veraenderung("Alleinerziehende erwerbsfähige Leistungsberechtigte"),
    "Veränd. Weibl. SGB II-Empfänger": veraenderung("Weibliche SGB II-Empfänger"),
    "Veränd. Frauenanteil Stadtrat/Kreistag": (
        z.set_index("Kennziffer")["(SDG 5) Frauenanteil im Stadtrat bzw. Kreistag__2024"]
        - z.set_index("Kennziffer")["(SDG 5) Frauenanteil im Stadtrat bzw. Kreistag__2013"]
    ).reindex(df["Kennziffer"]).values,
    "Verdienstabstand 2023 (Niveau)": niveau("Verdienstabstand zwischen Frauen und Männern", 2023),
    "Gender-Index 2022 (Niveau)": niveau("Gender-Index", 2022),
}
zeilen = []
for name, werte in merkmale.items():
    t = pd.DataFrame({"x": v.values, "y": np.asarray(werte, dtype=float)}).dropna()
    rho, p = stats.spearmanr(t["x"], t["y"])
    zeilen.append({"Merkmal": name, "n": len(t), "Spearman rho": rho, "p": p})
kor = pd.DataFrame(zeilen)
kor["q (BH)"] = bh(kor["p"])
kor.to_csv(
    PROCESSED_DIR / "analyse_korrelationen_sektor.csv",
    sep=";", index=False, encoding="utf-8-sig", float_format="%.4f",
)
print("\nTeil 3: Spearman mit Veränderung Sekundärer Sektor (Pp, negativ = stärkerer Rückgang)")
print("        rho > 0: je stärker der Rückgang, desto kleiner die Veränderung des Merkmals")
print(kor.round(3).to_string(index=False))
print("\nHinweis: 13 Tests mit Benjamini-Hochberg-Korrektur (q (BH)).")