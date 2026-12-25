"""
scripts/21_bereinige_nationale_daten.py
"""
import pandas as pd
import numpy as np
from pathlib import Path
import datetime

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "metadata"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

def bereinige_hkk():
    print("Bereinige hkk Mental-Load-Daten...")
    daten = {
        "Kategorie": [
            "Arzttermine der Kinder", "Kleidung der Kinder kaufen", "Kita-/Schulangelegenheiten",
            "Freizeit organisieren", "Überblick Haushaltsvorräte", "Reparaturen im Haushalt"
        ],
        "Muetter": [90, 88, 81, 76, 73, 18],
        # Väterwerte: hkk-Gesundheitsreport 2025, S. 7 und 13
        "Vaeter": [12, 5, 13, 12, 23, 87]
    }
    df = pd.DataFrame(daten)
    df.to_csv(PROCESSED_DIR / "hkk_mental_load.csv", sep=";", index=False, encoding="utf-8-sig")
    print(f"  -> hkk_mental_load.csv")

def bereinige_zve_2022():
    print("Bereinige ZVE 2022...")
    csv_file = RAW_DIR / "zve_2022_zeitverwendung.csv"
    if not csv_file.exists():
        print(f"  WARNUNG: {csv_file} nicht gefunden.")
        return

    df = pd.read_csv(csv_file, sep=";", skiprows=6, header=None)
    df.columns = [
        "Jahr", "Altersgruppe", "Aktivitaet_Code", "Aktivitaet", 
        "Maenner_Alle", "Maenner_Flag", "Maenner_Aktiv", "Maenner_Flag2", "Maenner_Pct", "Maenner_Flag3",
        "Frauen_Alle", "Frauen_Flag", "Frauen_Aktiv", "Frauen_Flag2", "Frauen_Pct", "Frauen_Flag3",
        "Gesamt_Alle", "Gesamt_Flag", "Gesamt_Aktiv", "Gesamt_Flag2", "Gesamt_Pct", "Gesamt_Flag3"
    ]
    df_care = df[df["Aktivitaet_Code"] == "AKT-4"].copy()
    df_care["Maenner_Min"] = pd.to_numeric(df_care["Maenner_Alle"], errors="coerce")
    df_care["Frauen_Min"] = pd.to_numeric(df_care["Frauen_Alle"], errors="coerce")
    
    altersgruppen = ["10 bis unter 14 Jahre", "14 bis unter 18 Jahre", "18 bis unter 30 Jahre", 
                     "30 bis unter 45 Jahre", "45 bis unter 65 Jahre", "65 Jahre und mehr", "Insgesamt"]
    df_clean = df_care[df_care["Altersgruppe"].isin(altersgruppen)][["Altersgruppe", "Maenner_Min", "Frauen_Min"]]
    
    df_clean.to_csv(PROCESSED_DIR / "zve_2022_bereinigt.csv", sep=";", index=False, encoding="utf-8-sig")
    print(f"  -> zve_2022_bereinigt.csv")

def time_to_min(t):
    """Robuste Umwandlung: String '3:49', datetime.time, oder float."""
    if pd.isna(t):
        return np.nan
    if isinstance(t, str) and ":" in t:
        parts = t.strip().split(":")
        try:
            return int(parts[0]) * 60 + int(parts[1])
        except ValueError:
            return np.nan
    if isinstance(t, (datetime.time, datetime.datetime)):
        return t.hour * 60 + t.minute
    try:
        return float(t)
    except (ValueError, TypeError):
        return np.nan

def bereinige_zve_2013():
    print("Bereinige ZVE 2012/2013...")
    xlsx_file = RAW_DIR / "zve_2012_2013.xlsx"
    if not xlsx_file.exists():
        print(f"  WARNUNG: {xlsx_file} nicht gefunden.")
        return

    df = pd.read_excel(xlsx_file, sheet_name="1.0", header=None)
    
    # Suche die Zeile mit dem Label "Haushaltsführung und Betreuung der"
    mask = df.apply(lambda r: r.astype(str).str.contains("Haushaltsführung und Betreuung der", na=False).any(), axis=1)
    row_idx = df.index[mask]
    
    if len(row_idx) == 0:
        print("  WARNUNG: AKT-4 Label in Excel nicht gefunden.")
        return
    
    # Die Zahlen stehen in der NÄCHSTEN Zeile
    data_row = df.iloc[row_idx[0] + 1]
    
    # Spalte F (Index 5) = Männlich Alle, Spalte I (Index 8) = Weiblich Alle
    maenner_raw = data_row[5]
    frauen_raw = data_row[8]
    
    print(f"  Debug: Männer raw = '{maenner_raw}' (Typ: {type(maenner_raw).__name__})")
    print(f"  Debug: Frauen raw = '{frauen_raw}' (Typ: {type(frauen_raw).__name__})")
    
    maenner_min = time_to_min(maenner_raw)
    frauen_min = time_to_min(frauen_raw)
    
    df_clean = pd.DataFrame([{
        "Altersgruppe": "Insgesamt",
        "Maenner_Min": maenner_min,
        "Frauen_Min": frauen_min
    }])
    df_clean.to_csv(PROCESSED_DIR / "zve_2012_2013_bereinigt.csv", sep=";", index=False, encoding="utf-8-sig")
    print(f"  -> zve_2012_2013_bereinigt.csv (Männer: {maenner_min} Min, Frauen: {frauen_min} Min)")

if __name__ == "__main__":
    bereinige_hkk()
    bereinige_zve_2022()
    bereinige_zve_2013()
    print("\nFertig.")