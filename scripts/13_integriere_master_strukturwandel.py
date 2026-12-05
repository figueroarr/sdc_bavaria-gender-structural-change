"""
13_integriere_master_strukturwandel.py

Definiert Strukturwandelregionen und hängt sie an den Master.

Hauptdefinition (Spalte "strukturwandelregion"):
    Ja    = Anteil von B-F (Produzierendes Gewerbe + Bau) sinkt um
            mindestens |STRUKTURWANDEL_SCHWELLE| Prozentpunkte
            UND die Zahl der Beschäftigten in B-F sinkt absolut um
            mindestens MINDESTVERLUST_BF_ABS Beschäftigte (Guard gegen
            10er-Rundungsartefakte in der BA-Statistik)
    Nein  = sonst
    Keine Daten (Geheimhaltung) = Delta oder absolute Veränderung fehlt

Sensitivitätsspalten (nur Anteilsverlust, verschiedene Schwellen):
    sw_anteil_1pp, sw_anteil_2pp, sw_anteil_3pp

Diagnosespalte:
    anteil_runter_bei_jobzuwachs = Ja, wenn der Anteil sinkt, die
    Beschäftigtenzahl in B-F aber steigt (Dienstleistungs-Boom, kein
    Industrieverlust).
"""
import pandas as pd

from config import (
    PROCESSED_DIR,
    SCHWELLEN_SENSITIVITAET,
    STRUKTURWANDEL_SCHWELLE,
)

MASTER_FILE = PROCESSED_DIR / "inkar_bayern_2023_master_validiert.csv"
STRUKTURWANDEL_FILE = PROCESSED_DIR / "strukturwandel_2013_2023.csv"
OUTPUT_FILE = PROCESSED_DIR / "inkar_bayern_2023_master_final.csv"

KEINE_DATEN = "Keine Daten (Geheimhaltung)"

# Mindestverlust in Personen: schließt reine 10er-Rundungsartefakte
# (z. B. -10 Beschäftigte) aus.
MINDESTVERLUST_BF_ABS = 50

# ============================================================
# 1. DATEN LADEN
# ============================================================
print("Lade Master und Strukturwandel-Daten...")
master = pd.read_csv(MASTER_FILE, sep=";", dtype={"Kennziffer": str})
struktur = pd.read_csv(STRUKTURWANDEL_FILE, sep=";", dtype={"Kennziffer": str})

master["Kennziffer"] = master["Kennziffer"].str.zfill(5)
struktur["Kennziffer"] = struktur["Kennziffer"].str.zfill(5)

delta = struktur["Delta_WZ08-BF"]
abs_veraenderung = struktur["Veraenderung_BF_abs"]


# ============================================================
# 2. DEFINITIONEN
# ============================================================
def ja_nein(bedingung, fehlend):
    """Ja/Nein, aber 'Keine Daten' wo die Eingangswerte fehlen."""
    ergebnis = pd.Series(
        bedingung.map({True: "Ja", False: "Nein"}), index=bedingung.index
    )
    ergebnis[fehlend] = KEINE_DATEN
    return ergebnis


# Hauptdefinition: Anteil sinkt deutlich UND absolute Beschäftigung sinkt
# über die Rundungs-Toleranz hinaus (<= -MINDESTVERLUST_BF_ABS)
fehlend_haupt = delta.isna() | abs_veraenderung.isna()
struktur["strukturwandelregion"] = ja_nein(
    (delta <= STRUKTURWANDEL_SCHWELLE)
    & (abs_veraenderung <= -MINDESTVERLUST_BF_ABS),
    fehlend_haupt,
)

# Sensitivität: nur Anteilsverlust mit verschiedenen Schwellen
for schwelle in SCHWELLEN_SENSITIVITAET:
    spalte = f"sw_anteil_{abs(schwelle):g}pp"
    struktur[spalte] = ja_nein(delta <= schwelle, delta.isna())

# Diagnose: Anteil sinkt, aber mehr Beschäftigte in B-F
struktur["anteil_runter_bei_jobzuwachs"] = ja_nein(
    (delta < 0) & (abs_veraenderung > 0), fehlend_haupt
)

sw_spalten = (
    ["strukturwandelregion"]
    + [f"sw_anteil_{abs(s):g}pp" for s in SCHWELLEN_SENSITIVITAET]
    + ["anteil_runter_bei_jobzuwachs"]
)

# ============================================================
# 3. IN MASTER INTEGRIEREN
# ============================================================
struktur_merge = struktur[
    ["Kennziffer", "Delta_WZ08-BF", "Veraenderung_BF_abs",
     "Veraenderung_BF_rel", "Veraenderung_Gesamt_rel"]
    + sw_spalten
]

master_final = master.merge(
    struktur_merge, on="Kennziffer", how="left", validate="one_to_one"
)

# ============================================================
# 4. SPEICHERN UND PRÜFEN
# ============================================================
master_final.to_csv(OUTPUT_FILE, sep=";", index=False, encoding="utf-8-sig")

print(f"\nFertig! Der neue Master wurde gespeichert unter:\n{OUTPUT_FILE}")

print(
    f"\nHauptdefinition: Anteil <= {STRUKTURWANDEL_SCHWELLE:g} Pp "
    f"UND Beschäftigte B-F <= -{MINDESTVERLUST_BF_ABS} Personen"
)
for spalte in sw_spalten:
    print(f"\n{spalte}:")
    print(master_final[spalte].value_counts(dropna=False).to_string())

# Grenzfall-Check: Kreise mit Anteilsverlust und leichtem Rückgang (< 0, aber > -50)
rundungs_grenzfaelle = master_final[
    (master_final["Delta_WZ08-BF"] <= STRUKTURWANDEL_SCHWELLE)
    & (master_final["Veraenderung_BF_abs"] < 0)
    & (master_final["Veraenderung_BF_abs"] > -MINDESTVERLUST_BF_ABS)
]
print(
    f"\nGrenzfall-Check (Anteil <= {STRUKTURWANDEL_SCHWELLE:g} Pp, aber "
    f"Verlust kleiner als {MINDESTVERLUST_BF_ABS} Personen): {len(rundungs_grenzfaelle)}"
)
if not rundungs_grenzfaelle.empty:
    print(
        rundungs_grenzfaelle[
            ["Kennziffer", "kreisname", "Delta_WZ08-BF", "Veraenderung_BF_abs"]
        ].to_string(index=False)
    )

nur_anteil = master_final[
    (master_final["sw_anteil_2pp"] == "Ja")
    & (master_final["strukturwandelregion"] == "Nein")
]
print(
    f"\nKreise, die nur nach reinem Anteilskriterium (<= -2 Pp) als "
    f"Strukturwandel gälten, aber kein Strukturwandel nach Hauptdefinition sind: "
    f"{len(nur_anteil)}"
)
if not nur_anteil.empty:
    print(
        nur_anteil[
            ["Kennziffer", "kreisname", "Delta_WZ08-BF",
             "Veraenderung_BF_abs", "Veraenderung_Gesamt_rel"]
        ].to_string(index=False)
    )

print("\nKreise mit Strukturwandel laut Hauptdefinition:")
print(
    master_final[master_final["strukturwandelregion"] == "Ja"][
        ["Kennziffer", "kreisname", "Delta_WZ08-BF",
         "Veraenderung_BF_abs", "Veraenderung_BF_rel"]
    ].to_string(index=False)
)

print("\nKreise ohne Daten (Geheimhaltung):")
print(
    master_final[master_final["strukturwandelregion"] == KEINE_DATEN][
        ["Kennziffer", "kreisname", "kreistyp"]
    ].to_string(index=False)
)