import pandas as pd
from pathlib import Path

pfad = Path("/Users/renatafigueroa/Dokumente/ohm/5.Semester/DatenProjekt/DatenProjekt_Report/data/processed/inkar_bayern_2023_master_final.csv")
df = pd.read_csv(pfad, sep=";", nrows=1) # Nur 1 Zeile laden, um Spalten zu sehen

# Zeige alle Spalten, die mit "gap_" anfangen
gap_spalten = [col for col in df.columns if col.startswith("gap_")]
print("Diese Gap-Spalten gibt es im Master:")
for spalte in gap_spalten:
    print("-", spalte)