"""
18_care_einkommen_prekaritaet.py

Care, Einkommen und Prekarität nach Strukturwandel: die Dimensionen, die die
feministische Perspektive (Care, bezahlte/unbezahlte Arbeit, Einkommen)
fordert, aber die Wanderungsdaten allein nicht zeigen.

Kennzahlen (Name, Quelle, Lesart)
Einkommen
- Verdienstabstand 2023: Medianeinkommen Frauen in % des Männereinkommens.
  Höher = kleinerer Abstand.
- Einkommens-Gap in Euro 2023 = Median Frauen - Median Männer (negativ = Männer höher).
Care / Vereinbarkeit (jeweils Veränderung 2013 -> 2023)
- Betreuungsquote Kleinkinder (U3), Vorschulkinder, jeweils Ganztags
- Pädagogisches Personal in Kitas, Pflegebedürftige, Pflegeheimplätze,
  ambulante Pflege, Alleinerziehende, Haushalte mit Kindern, Einpersonenhaushalte
Prekarität
- Teilzeitquote Frauen, ALG-I-Gap (Frauen - Männer, Euro/Monat),
  Frauenanteil unter Grundsicherungsempfängern im Alter, Frauenanteil unter
  SGB-II-Empfängern, Langzeitarbeitslosenquote.
  ACHTUNG: "Anteil weiblich/männlich" sind ANTEILE an den Empfängern
  (summieren sich zu 100), keine Quoten je Geschlecht.

Gruppen
- sw_inkar_quartil: stärkster Rückgang des Sekundären Sektors (unteres Quartil)
- strukturwandelregion: BA-Hauptdefinition aus Skript 13
Teilmengen: alle Kreise, nur Landkreise.

Statistik: Median Ja/Nein, Differenz der Mittelwerte mit 95-%-Bootstrap,
Mann-Whitney-U, Cliff's Delta, Spearman mit der kontinuierlichen
Sektorveränderung. Benjamini-Hochberg-q-Werte je Definition und Teilmenge.

Ausgaben: analyse_care_einkommen_gruppen.csv, analyse_care_einkommen_spearman.csv
"""
import numpy as np
import pandas as pd
from scipy import stats

from config import INKAR_ZEITREIHE_FILE, JAHR_ENDE, JAHR_START, N_BOOT, PROCESSED_DIR, SEED
from stats_utils import bh, make_rng, vergleiche_gruppen

MASTER_FINAL = PROCESSED_DIR / "inkar_bayern_2023_master_final.csv"
SW_INKAR = PROCESSED_DIR / "strukturwandel_inkar_kreise.csv"
RNG = make_rng(SEED)

z = pd.read_csv(INKAR_ZEITREIHE_FILE, sep=";", dtype={"Kennziffer": str}).set_index("Kennziffer")
m = pd.read_csv(MASTER_FINAL, sep=";", dtype={"Kennziffer": str})
sw = pd.read_csv(SW_INKAR, sep=";", dtype={"Kennziffer": str})
m["Kennziffer"] = m["Kennziffer"].str.zfill(5)
sw["Kennziffer"] = sw["Kennziffer"].str.zfill(5)
z.index = z.index.str.zfill(5)

df = sw[["Kennziffer", "kreisname", "kreistyp", "sw_inkar_quartil", "sek_veraenderung", "ausreisser"]].merge(
    m[["Kennziffer", "strukturwandelregion"]], on="Kennziffer", how="left", validate="one_to_one"
)
idx = df["Kennziffer"]


def aend(name):
    return (z[f"{name}__{JAHR_ENDE}"] - z[f"{name}__{JAHR_START}"]).reindex(idx).values


def niv(name, jahr=JAHR_ENDE):
    return z[f"{name}__{jahr}"].reindex(idx).values


# (Dimension, Kennzahl, Werte, Lesart)
K = [
    ("Einkommen", "Verdienstabstand 2023 (Frauen in % Männer)", niv("Verdienstabstand zwischen Frauen und Männern"), "höher = kleinerer Abstand"),
    ("Einkommen", "Einkommens-Gap 2023 in Euro (F-M)", niv("Medianeinkommen Frauen") - niv("Medianeinkommen Männer"), "negativ = Männer höher"),
    ("Einkommen", "Medianeinkommen Frauen 2023 (Euro)", niv("Medianeinkommen Frauen"), "Niveau"),
    ("Care", "Veränd. Betreuungsquote Kleinkinder (U3)", aend("Betreuungsquote Kleinkinder"), "Ausbau der Betreuung"),
    ("Care", "Veränd. Ganztags-Betreuung Kleinkinder", aend("Ganztags-Betreuungsquote Kleinkinder"), "Ausbau der Ganztagsbetreuung"),
    ("Care", "Veränd. Betreuungsquote Vorschulkinder", aend("Betreuungsquote Vorschulkinder"), "Ausbau der Betreuung"),
    ("Care", "Veränd. Ganztags-Betreuung Vorschulkinder", aend("Ganztags-Betreuungsquote Vorschulkinder"), "Ausbau der Ganztagsbetreuung"),
    ("Care", "Veränd. Pädagogisches Personal Kitas", aend("Pädagogisches Personal in Tageseinrichtungen"), "Personal je Kinder"),
    ("Care", "Veränd. Pflegebedürftige", aend("Pflegebedürftige"), "Pflegebedarf (Care-Last)"),
    ("Care", "Veränd. Pflegeheimplätze", aend("Pflegeheimplätze"), "stationäre Entlastung"),
    ("Care", "Veränd. Ambulante Pflege", aend("Ambulante Pflege"), "ambulante Entlastung"),
    ("Care", "Veränd. Alleinerziehende (Leistungsberechtigte)", aend("Alleinerziehende erwerbsfähige Leistungsberechtigte"), "Anteil Alleinerziehende"),
    ("Care", "Veränd. Haushalte mit Kindern", aend("Haushalte mit Kindern"), "Familienhaushalte"),
    ("Care", "Veränd. Einpersonenhaushalte", aend("Einpersonenhaushalte"), "Haushaltsstruktur"),
    ("Prekarität", "Veränd. Teilzeitquote Frauen", aend("Teilzeitbeschäftige Frauen"), "mehr Teilzeit"),
    ("Prekarität", "ALG-I-Gap 2023 in Euro (F-M)", niv("ALG I-Leistungen Frauen") - niv("ALG I-Leistungen Männer"), "negativ = Frauen niedriger"),
    ("Prekarität", "Veränd. ALG-I-Gap (F-M)", (z[f"ALG I-Leistungen Frauen__{JAHR_ENDE}"] - z[f"ALG I-Leistungen Männer__{JAHR_ENDE}"]
        - z[f"ALG I-Leistungen Frauen__{JAHR_START}"] + z[f"ALG I-Leistungen Männer__{JAHR_START}"]).reindex(idx).values, "negativ = Abstand wächst"),
    ("Prekarität", "Veränd. Frauenanteil Grundsicherung im Alter", aend("Weibliche Empfänger von Grundsicherung im Alter (Altersarmut)"), "Anteil an den Empfängern"),
    ("Prekarität", "Veränd. Frauenanteil SGB-II-Empfänger", aend("Weibliche SGB II-Empfänger"), "Anteil an den Empfängern"),
    ("Prekarität", "Veränd. Langzeitarbeitslosenquote", aend("(SDG 8) Langzeitarbeitslosenquote"), "Langzeitarbeitslosigkeit"),
]
KENN = pd.DataFrame(K, columns=["Dimension", "Kennzahl", "werte", "Lesart"])


# ------------------------------------------------------------
# Gruppenvergleich
# ------------------------------------------------------------
teilmengen = {
    "alle Kreise": np.ones(len(df), bool),
    "nur Landkreise": df["kreistyp"].str.contains("Landkreis", na=False).values,
}
zeilen = []
for gruppe in ("sw_inkar_quartil", "strukturwandelregion"):
    for tname, tmask in teilmengen.items():
        sub = []
        for _, k in KENN.iterrows():
            y = pd.Series(np.asarray(k["werte"], float))
            ja = y[(df[gruppe] == "Ja").values & tmask].dropna()
            nein = y[(df[gruppe] == "Nein").values & tmask].dropna()
            r = vergleiche_gruppen(ja, nein, RNG, N_BOOT)
            if r is None:
                continue
            sub.append({
                "Definition": gruppe,
                "Teilmenge": tname,
                "Dimension": k["Dimension"],
                "Kennzahl": k["Kennzahl"],
                "Lesart": k["Lesart"],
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
            zeilen.append(t)
gruppen = pd.concat(zeilen, ignore_index=True)
gruppen.to_csv(
    PROCESSED_DIR / "analyse_care_einkommen_gruppen.csv",
    sep=";", index=False, encoding="utf-8-sig", float_format="%.4f",
)

# ------------------------------------------------------------
# Spearman mit kontinuierlicher Sektorveränderung
# ------------------------------------------------------------
sp = []
for tname, tmask in teilmengen.items():
    sub = []
    for _, k in KENN.iterrows():
        t = pd.DataFrame({
            "x": df["sek_veraenderung"].values[tmask],
            "y": np.asarray(k["werte"], float)[tmask],
        }).dropna()
        rho, p = stats.spearmanr(t["x"], t["y"])
        sub.append({
            "Teilmenge": tname,
            "Dimension": k["Dimension"],
            "Kennzahl": k["Kennzahl"],
            "n": len(t),
            "Spearman rho": rho,
            "p": p,
        })
    t = pd.DataFrame(sub)
    t["q (BH)"] = bh(t["p"])
    sp.append(t)
spearman = pd.concat(sp, ignore_index=True)
spearman.to_csv(
    PROCESSED_DIR / "analyse_care_einkommen_spearman.csv",
    sep=";", index=False, encoding="utf-8-sig", float_format="%.4f",
)

pd.set_option("display.width", 250)
print(
    f"Kreise: {len(df)}; INKAR-Quartil Ja {(df.sw_inkar_quartil == 'Ja').sum()}, "
    f"BA-Strukturwandel Ja {(df.strukturwandelregion == 'Ja').sum()}"
)
cols = [
    "Dimension", "Kennzahl", "n Ja", "n Nein", "Median Ja", "Median Nein",
    "Differenz (Mittel)", "CI95 unten", "CI95 oben", "Mann-Whitney p", "q (BH)", "Cliffs delta",
]
for (gr, tn), t in gruppen.groupby(["Definition", "Teilmenge"], sort=False):
    print(f"\n=== {gr} / {tn} (Ja minus Nein) ===")
    print(t[cols].round(3).to_string(index=False))
print("\n=== Spearman mit Sektorveränderung (alle Kreise) ===")
print(
    spearman[spearman["Teilmenge"] == "alle Kreise"][
        ["Dimension", "Kennzahl", "n", "Spearman rho", "p", "q (BH)"]
    ].round(3).to_string(index=False)
)
print("\nq (BH) = p-Wert korrigiert für die Zahl der Vergleiche. Nur q < 0,10 verdient mehr als einen Hinweis.")