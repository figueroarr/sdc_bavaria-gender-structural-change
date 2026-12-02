"""
09_extrahiere_ba_2013.py

Lädt die BA-Branchendaten (Stichtag 30.06.2013) aus GENESIS-Online Bayern
(Tabelle 13111-006z) oder verwendet den lokalen Cache, bereinigt die
Struktur und speichert die pivotierte Kreistabelle.

Aufruf:
    python 09_extrahiere_ba_2013.py           # nutzt Cache falls vorhanden
    python 09_extrahiere_ba_2013.py --force   # lädt neu aus dem Netz
"""
import argparse
import sys
import pandas as pd
import requests

from config import BRANCHEN_2013_DIR

parser = argparse.ArgumentParser(description="BA-Branchendaten 2013 laden und bereinigen")
parser.add_argument(
    "--force",
    action="store_true",
    help="Erzwingt erneuten Download trotz vorhandenem lokalem Cache.",
)
args = parser.parse_args()

# 1. Zielordner und Dateien festlegen
ziel_ordner = BRANCHEN_2013_DIR
ziel_ordner.mkdir(parents=True, exist_ok=True)
ziel_datei = ziel_ordner / "branchen_2013_alle_kreise.csv"
fertige_datei = ziel_ordner / "branchen_2013_bereinigt.csv"

# Schutz: Vorhandene bereinigte Kreistabelle nicht unnötig neu von GENESIS laden
if fertige_datei.exists() and not args.force:
    print(f"Bereinigte Datei bereits vorhanden: {fertige_datei} (Download übersprungen).")
    sys.exit(0)

# 2. Download nur wenn kein Cache existiert oder --force gesetzt wurde
url = (
    "https://www.statistikdaten.bayern.de/genesis/online"
    "?operation=download"
    "&code=13111-006z"
    "&option=ffcsv"
    "®ionalmerkmal=KREISE"
    "®ionalschluessel=09*"
)

if ziel_datei.exists() and not args.force:
    print(f"Nutze lokalen Cache: {ziel_datei} (für Neu-Download: --force)")
    raw_text = ziel_datei.read_text(encoding="utf-8-sig")
else:
    print("Lade Daten von GENESIS-Online Bayern herunter...")
    response = requests.get(url, timeout=60)
    response.raise_for_status()
    raw_text = response.text
    ziel_datei.write_text(raw_text, encoding="utf-8-sig")
    print(f"Rohdaten gespeichert: {ziel_datei}")

# 3. Tabellenbeginn suchen (Guard gegen start_zeile == 0 / nicht gefunden)
text_lines = raw_text.splitlines()
start_zeile = None
for i, line in enumerate(text_lines):
    if "30.06.2013" in line:
        start_zeile = i
        break

if start_zeile is None or start_zeile < 1:
    raise ValueError(
        f"Stichtag '30.06.2013' nicht ab Zeile >= 1 in {ziel_datei} gefunden "
        f"(start_zeile={start_zeile}). GENESIS-Exportformat prüfen."
    )

df_raw = pd.read_csv(
    ziel_datei, sep=";", skiprows=start_zeile - 1, encoding="utf-8-sig"
)

# 4. Tabelle umformen und bereinigen
spalten = [
    "1_variable_attribute_code",
    "1_variable_attribute_label",
    "2_variable_attribute_code",
    "value",
    "value_variable_label",
]
fehlende = [c for c in spalten if c not in df_raw.columns]
if fehlende:
    raise KeyError(f"Erwartete GENESIS-Spalten fehlen: {fehlende}")

df_clean = df_raw[spalten].copy()
df_clean.columns = [
    "Kennziffer", "Kreisname", "Branche", "Beschaeftigte", "Variable_Label"
]

# Nur Arbeitsort-Daten filtern
df_clean = df_clean[
    df_clean["Variable_Label"].str.contains("Arbeitsort", na=False, case=False)
]
df_clean["Beschaeftigte"] = pd.to_numeric(df_clean["Beschaeftigte"], errors="coerce")

# Pivotieren (breite Tabelle)
df_pivot = df_clean.pivot_table(
    index=["Kennziffer", "Kreisname"],
    columns="Branche",
    values="Beschaeftigte",
    aggfunc="first",
).reset_index()

df_pivot.columns.name = None

# 1. Kennziffer als 5-stelligen Text formatieren
df_pivot["Kennziffer"] = df_pivot["Kennziffer"].astype(str).str.strip().str.zfill(5)

# 2. Fehlende Werte NICHT mit 0 füllen: NaN bedeutet Geheimhaltung bzw.
#    keine Angabe (wie in Skript 10). Nur "WZ08-XX" (nicht zuordenbar)
#    wird mit 0 gefüllt, weil es keine echte Branche ist.
if "WZ08-XX" in df_pivot.columns:
    df_pivot["WZ08-XX"] = df_pivot["WZ08-XX"].fillna(0)

# 5. Ergebnis speichern
df_pivot.to_csv(fertige_datei, sep=";", index=False, encoding="utf-8-sig")

print("\n--- DATEN ERFOLGREICH BEREINIGT ---")
print(f"Kreise: {len(df_pivot)}, Spalten: {len(df_pivot.columns)}")
print(df_pivot.head(3))
print(f"\nDie Tabelle für 2013 liegt hier:\n{fertige_datei}")