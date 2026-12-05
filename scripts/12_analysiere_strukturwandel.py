"""
12_analysiere_strukturwandel.py

Übersicht: Wo ändert sich die Beschäftigtenstruktur von Produzierendem
Gewerbe + Bau (WZ08 B-F) am stärksten? Zeigt Anteils- UND absolute
Veränderung, damit sinkende Anteile bei Beschäftigungswachstum sichtbar
werden.
"""
import pandas as pd

from config import PROCESSED_DIR

pfad = PROCESSED_DIR / "strukturwandel_2013_2023.csv"
df = pd.read_csv(pfad, sep=";", dtype={"Kennziffer": "string"})

# Kreise ohne Daten (Geheimhaltung) herausnehmen, aber ausweisen
ohne_daten = df[df["Delta_WZ08-BF"].isna()]
df_clean = df.dropna(subset=["Delta_WZ08-BF"]).copy()

df_clean = df_clean[
    [
        "Kreisname",
        "Anteil_WZ08-BF_2013",
        "Anteil_WZ08-BF_2023",
        "Delta_WZ08-BF",
        "Veraenderung_BF_abs",
        "Veraenderung_BF_rel",
        "Veraenderung_Gesamt_rel",
    ]
]
df_clean.columns = [
    "Kreisname",
    "Anteil 2013 (%)",
    "Anteil 2023 (%)",
    "Veränderung Anteil (Pp)",
    "Veränderung Beschäftigte (abs.)",
    "Veränderung Beschäftigte (%)",
    "Veränderung Gesamt (%)",
]

geschrumpft = df_clean.sort_values("Veränderung Anteil (Pp)").head(10)
gewachsen = df_clean.sort_values(
    "Veränderung Anteil (Pp)", ascending=False
).head(10)

print("\n--- TOP 10: STÄRKSTER ANTEILSRÜCKGANG PRODUZIERENDES GEWERBE + BAU ---")
print(geschrumpft.to_string(index=False))

print("\n--- TOP 10: STÄRKSTER ANTEILSZUWACHS PRODUZIERENDES GEWERBE + BAU ---")
print(gewachsen.to_string(index=False))

# Diagnose: Anteil sinkt, aber Beschäftigte in B-F wachsen absolut
anteil_runter_aber_mehr_jobs = df_clean[
    (df_clean["Veränderung Anteil (Pp)"] < 0)
    & (df_clean["Veränderung Beschäftigte (abs.)"] > 0)
]
print(
    f"\nKreise mit sinkendem Anteil, aber MEHR Beschäftigten in B-F: "
    f"{len(anteil_runter_aber_mehr_jobs)} von {len(df_clean)}"
)
print("(Dort ist der Anteilsrückgang Folge von Dienstleistungswachstum, "
      "kein Industrieverlust.)")

print(f"\nKreise ohne Daten (Geheimhaltung): {len(ohne_daten)}")
if not ohne_daten.empty:
    print(ohne_daten[["Kennziffer", "Kreisname"]].to_string(index=False))