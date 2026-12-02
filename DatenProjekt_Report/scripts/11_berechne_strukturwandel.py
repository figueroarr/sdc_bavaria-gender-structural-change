"""
11_berechne_strukturwandel.py

Vergleicht die Branchenstruktur 2013 und 2023 je Kreis.

Wichtig zur Bezeichnung: "WZ08-BF" umfasst Produzierendes Gewerbe UND Bau
(WZ08 B-F), nicht nur die Industrie. Die 2013er-Daten liegen nur in dieser
gröberen Gliederung vor.

Berechnet werden
- Anteile je Branche (2013, 2023) und die Veränderung in Prozentpunkten,
- die absolute und relative Veränderung der Beschäftigten in B-F,
- die relative Veränderung der Gesamtbeschäftigung (Boom- vs. Krisenregion).

Fehlende Werte (NaN) bedeuten Geheimhaltung bzw. keine Angabe und werden nie
durch 0 ersetzt. Ausnahme: "WZ08-XX" (nicht zuordenbar) zählt als 0.
"""
import numpy as np
import pandas as pd

from config import BRANCHEN_2013_DIR, BRANCHEN_2023_DIR, PROCESSED_DIR

# ============================================================
# 1. PFADE
# ============================================================
datei_2013 = BRANCHEN_2013_DIR / "branchen_2013_bereinigt.csv"
datei_2023 = BRANCHEN_2023_DIR / "branchen_2023_bereinigt.csv"
ziel_datei = PROCESSED_DIR / "strukturwandel_2013_2023.csv"

BRANCHEN_KERN = ["WZ08-A", "WZ08-BF", "WZ08-GI", "WZ08-JN", "WZ08-OU"]
BRANCHE_XX = "WZ08-XX"
BRANCHEN = BRANCHEN_KERN + [BRANCHE_XX]

# ============================================================
# 2. DATEN LADEN UND BEREINIGEN
# ============================================================
df_2013 = pd.read_csv(datei_2013, sep=";", dtype={"Kennziffer": str})
df_2023 = pd.read_csv(datei_2023, sep=";", dtype={"Kennziffer": str})

for df in (df_2013, df_2023):
    df["Kennziffer"] = df["Kennziffer"].str.strip().str.zfill(5)

    for b in BRANCHEN:
        if b in df.columns:
            # Text (z. B. '*') wird zu NaN
            df[b] = pd.to_numeric(df[b], errors="coerce")

    # "nicht zuordenbar" ist keine echte Branche: fehlend = 0
    if BRANCHE_XX not in df.columns:
        df[BRANCHE_XX] = 0.0
    df[BRANCHE_XX] = df[BRANCHE_XX].fillna(0.0)

    fehlt = [b for b in BRANCHEN_KERN if b not in df.columns]
    if fehlt:
        raise ValueError(f"Branchenspalten fehlen: {fehlt}")

# ============================================================
# 3. ZUSAMMENFÜHREN
# ============================================================
df_2013 = df_2013.add_suffix("_2013")
df_2023 = df_2023.add_suffix("_2023")

ags_2013 = set(df_2013["Kennziffer_2013"])
ags_2023 = set(df_2023["Kennziffer_2023"])

if ags_2013 != ags_2023:
    print("WARNUNG: Kreise nur 2013:", sorted(ags_2013 - ags_2023))
    print("WARNUNG: Kreise nur 2023:", sorted(ags_2023 - ags_2013))

df = df_2013.merge(
    df_2023,
    left_on="Kennziffer_2013",
    right_on="Kennziffer_2023",
    how="inner",
    validate="one_to_one",
)

df["Kennziffer"] = df["Kennziffer_2023"]
df["Kreisname"] = df["Kreisname_2023"]
df = df.drop(
    columns=[
        "Kennziffer_2013", "Kennziffer_2023",
        "Kreisname_2013", "Kreisname_2023",
    ]
)

# ============================================================
# 4. GESAMTZAHL UND ANTEILE
# ============================================================
# Land- und Forstwirtschaft (A) ist in Städten winzig, wird dort aber oft
# geheimgehalten und würde dann die ganze Gesamtzahl blockieren (so bei
# Nürnberg 2023). Ist A in EINEM Jahr unbekannt, im anderen Jahr aber
# kleiner als A_MAX_ANTEIL der Gesamtbeschäftigung, wird A im unbekannten
# Jahr als 0 gesetzt (Untergrenze, Fehler < A_MAX_ANTEIL) und markiert.
A_MAX_ANTEIL = 0.01
kerne_ohne_a = [b for b in BRANCHEN if b != "WZ08-A"]
df["A_als_0_gesetzt"] = ""
for jahr, anderes in (("2013", "2023"), ("2023", "2013")):
    rest_anderes = df[[f"{b}_{anderes}" for b in kerne_ohne_a]].sum(
        axis=1, skipna=False
    )
    a_anderes = df[f"WZ08-A_{anderes}"]
    a_anteil = a_anderes / (a_anderes + rest_anderes)
    regel = df[f"WZ08-A_{jahr}"].isna() & (a_anteil < A_MAX_ANTEIL)
    df.loc[regel, f"WZ08-A_{jahr}"] = 0.0
    df.loc[regel, "A_als_0_gesetzt"] += jahr + " "
df["A_als_0_gesetzt"] = df["A_als_0_gesetzt"].str.strip()
if (df["A_als_0_gesetzt"] != "").any():
    print("\nWZ08-A unbekannt und als 0 (Untergrenze) gesetzt, weil klein:")
    print(df.loc[df["A_als_0_gesetzt"] != "",
                 ["Kennziffer", "Kreisname", "A_als_0_gesetzt"]]
          .to_string(index=False))

for jahr in ("2013", "2023"):
    spalten = [f"{b}_{jahr}" for b in BRANCHEN]
    # skipna=False: Ist auch nur eine Branche geheim (NaN), ist die
    # Gesamtzahl nicht bestimmbar.
    df[f"Insgesamt_{jahr}"] = df[spalten].sum(axis=1, skipna=False)

for jahr in ("2013", "2023"):
    gesamt = df[f"Insgesamt_{jahr}"].replace(0, np.nan)
    for b in BRANCHEN:
        df[f"Anteil_{b}_{jahr}"] = df[f"{b}_{jahr}"] / gesamt * 100

# ============================================================
# 5. VERÄNDERUNGEN
# ============================================================
# Anteilsveränderung in Prozentpunkten
for b in BRANCHEN:
    df[f"Delta_{b}"] = df[f"Anteil_{b}_2023"] - df[f"Anteil_{b}_2013"]

# Absolute und relative Veränderung der Beschäftigten in B-F.
# Das trennt echten Beschäftigungsverlust von einem bloß sinkenden Anteil
# (der auch bei kräftigem Dienstleistungswachstum entsteht).
bf13 = df["WZ08-BF_2013"]
bf23 = df["WZ08-BF_2023"]

df["Veraenderung_BF_abs"] = bf23 - bf13
df["Veraenderung_BF_rel"] = (bf23 - bf13) / bf13.replace(0, np.nan) * 100

ges13 = df["Insgesamt_2013"].replace(0, np.nan)
df["Veraenderung_Gesamt_rel"] = (df["Insgesamt_2023"] - ges13) / ges13 * 100

# ============================================================
# 6. SPEICHERN
# ============================================================
spalten_behalten = ["Kennziffer", "Kreisname", "Insgesamt_2013", "Insgesamt_2023"]
for b in BRANCHEN:
    spalten_behalten.extend(
        [f"Anteil_{b}_2013", f"Anteil_{b}_2023", f"Delta_{b}"]
    )
spalten_behalten += [
    "A_als_0_gesetzt",
    "WZ08-BF_2013", "WZ08-BF_2023",
    "Veraenderung_BF_abs", "Veraenderung_BF_rel", "Veraenderung_Gesamt_rel",
]

df_final = df[spalten_behalten].round(2)
df_final.to_csv(ziel_datei, sep=";", index=False, encoding="utf-8-sig")

print(f"Fertig! Die Analysetabelle wurde gespeichert unter:\n{ziel_datei}\n")
print(f"Kreise: {len(df_final)}")

geheim = df_final[df_final["Delta_WZ08-BF"].isna()]
print(f"\nKreise ohne Delta (Geheimhaltung/keine Angabe): {len(geheim)}")
if not geheim.empty:
    print(geheim[["Kennziffer", "Kreisname"]].to_string(index=False))

print("\n--- BEISPIEL: Ingolstadt ---")
print(
    df_final[df_final["Kennziffer"] == "09161"][
        [
            "Kreisname", "Insgesamt_2023",
            "Anteil_WZ08-BF_2013", "Anteil_WZ08-BF_2023", "Delta_WZ08-BF",
            "Veraenderung_BF_abs", "Veraenderung_BF_rel",
        ]
    ].to_string(index=False)
)