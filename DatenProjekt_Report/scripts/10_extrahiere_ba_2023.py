from pathlib import Path
import csv
import pandas as pd

# ============================================================
# 1. PFADE
# ============================================================
from config import BRANCHEN_2023_DIR, GEHEIM_STELLEN_SCHWELLE

ordner_2023 = BRANCHEN_2023_DIR
ziel_datei = ordner_2023 / "branchen_2023_bereinigt.csv"

# ============================================================
# 2. MAPPING (Versteht grobe und detaillierte Formate)
# ============================================================
def ordne_zu(branchenname):
    name = branchenname.strip()
    name_lower = name.lower()
    
    # --- 1. Grobe Struktur (z.B. Ingolstadt) ---
    if name.startswith("A "):
        return "WZ08-A"
    elif name.startswith("BCDE") or name.startswith("F "):
        return "WZ08-BF"
    elif name.startswith("GHI"):
        return "WZ08-GI"
    elif any(name.startswith(p) for p in ["J ", "K ", "L ", "MN "]):
        return "WZ08-JN"
    elif any(name.startswith(p) for p in ["OPQ", "RSTU"]):
        return "WZ08-OU"
        
    # --- 2. Detaillierte Struktur (z.B. Nürnberg) ---
    # Wir prüfen, ob die Zeile mit einer zweistelligen Zahl beginnt
    prefix = name[:2]
    if prefix.isdigit():
        zahl = int(prefix)
        if 1 <= zahl <= 3:
            return "WZ08-A"
        elif (5 <= zahl <= 39) or (41 <= zahl <= 43):
            return "WZ08-BF"
        elif 45 <= zahl <= 56:
            return "WZ08-GI"
        elif 58 <= zahl <= 82:
            return "WZ08-JN"
        elif 84 <= zahl <= 99:
            return "WZ08-OU"
            
    # --- 3. Fallback (falls Text) ---
    if "land- und forstwirtschaft" in name_lower:
        return "WZ08-A"
    elif "produzierendes gewerbe" in name_lower or "baugewerbe" in name_lower:
        return "WZ08-BF"
    elif "handel" in name_lower or "verkehr" in name_lower or "gastgewerbe" in name_lower:
        return "WZ08-GI"
    elif "information" in name_lower or "finanz" in name_lower or "grundstück" in name_lower or "wirtschaftl" in name_lower:
        return "WZ08-JN"
    elif "verwaltung" in name_lower or "gesundh" in name_lower or "sonstige dienstleistungen" in name_lower:
        return "WZ08-OU"

    return None

# ============================================================
# 3. ALLE DATEIEN EINLESEN UND AGGREGIEREN
# ============================================================
dateien = sorted(ordner_2023.rglob("statistik_branchen_*.csv"))
print(f"Gefundene Dateien: {len(dateien)}")

ergebnisse = []

for datei in dateien:
    try:
        with datei.open(encoding="utf-8-sig", newline="") as f:
            leser = csv.reader(f, delimiter=";")
            zeilen = list(leser)
            
            erste_zeile = zeilen[0]
            kreisname = erste_zeile[1].strip()
            regionsschluessel = erste_zeile[3].strip()
            ags = regionsschluessel[:5] 
            
            # Prüfen, ob die Datei aus Juni 2023 ist
            berichtsmonat = ""
            for zeile in zeilen[:10]:
                if len(zeile) > 1 and zeile[0].strip() == "Berichtsmonat":
                    berichtsmonat = zeile[1].strip()
                    break
            
            if berichtsmonat != "Juni 2023":
                continue

            # Hinweis: "WZ08-XX" wird in den 2023er-Dateien nie befüllt und
            # bleibt daher 0.0 (Skript 11 behandelt XX bewusst als 0).
            # Pro Gruppe: Summe der bekannten Zellen, Zahl der geheimen Zellen
            # und gemeldete Arbeitsstellen (die BA geheim hält diese Spalte nie)
            # in geheimen bzw. allen Zellen. Die Arbeitsstellen dienen als
            # grober Hinweis, wie groß die geheimen Zellen sind.
            gruppen = ["WZ08-A", "WZ08-BF", "WZ08-GI", "WZ08-JN", "WZ08-OU"]
            summen = {g: 0.0 for g in gruppen}
            n_geheim = {g: 0 for g in gruppen}
            stellen_geheim = {g: 0.0 for g in gruppen}
            stellen_alle = {g: 0.0 for g in gruppen}
            
            im_branchenblock = False
            for zeile in zeilen:
                if len(zeile) < 2: continue
                
                if zeile[0].strip().startswith("Wirtschaftszweig"):
                    im_branchenblock = True
                    continue
                
                if im_branchenblock:
                    if not zeile[0].strip(): 
                        break
                    
                    branchenname = zeile[0].strip()
                    wert_str = zeile[1].strip().replace(".", "").replace(",", ".")
                    
                    try:
                        wert = float(wert_str)
                    except ValueError:
                        wert = float("nan")   # '*' = Geheimhaltung

                    try:
                        stellen = float(
                            zeile[3].strip().replace(".", "").replace(",", ".")
                        )
                    except (ValueError, IndexError):
                        stellen = 0.0

                    kategorie = ordne_zu(branchenname)

                    if kategorie in summen:
                        stellen_alle[kategorie] += stellen
                        if pd.isna(wert):
                            n_geheim[kategorie] += 1
                            stellen_geheim[kategorie] += stellen
                        else:
                            summen[kategorie] += wert

            # Entscheidung je Gruppe:
            # - keine geheime Zelle -> exakte Summe
            # - geheime Zellen, aber nur ein kleiner Teil der Arbeitsstellen
            #   (<= GEHEIM_STELLEN_SCHWELLE) -> Summe der bekannten Zellen
            #   (Untergrenze), mit Hinweis in den Zusatzspalten
            # - sonst -> NaN (Gruppe nicht verlässlich bestimmbar)
            # Vorher wurde die ganze Gruppe NaN, sobald EINE Abteilung ein '*'
            # hatte. Bei der detaillierten 2-Steller-Struktur (z. B. Nürnberg)
            # betraf das fast jede Gruppe.
            zusatz = {}
            for g in gruppen:
                anteil = (
                    stellen_geheim[g] / stellen_alle[g]
                    if stellen_alle[g] > 0 else
                    (1.0 if n_geheim[g] > 0 else 0.0)
                )
                zusatz[f"{g}_n_geheim"] = n_geheim[g]
                zusatz[f"{g}_stellenanteil_geheim"] = round(anteil, 3)
                if n_geheim[g] > 0 and anteil > GEHEIM_STELLEN_SCHWELLE:
                    summen[g] = float("nan")
            summen["WZ08-XX"] = 0.0
            summen.update(zusatz)
            
            summen["Kennziffer"] = ags.zfill(5)
            summen["Kreisname"] = kreisname
            ergebnisse.append(summen)

    except Exception as e:
        print(f"Fehler bei {datei.name}: {e}")

# ============================================================
# 4. IN DATAFRAME UMWANDELN UND SPEICHERN
# ============================================================
df_2023 = pd.DataFrame(ergebnisse)

spalten_reihenfolge = ["Kennziffer", "Kreisname", "WZ08-A", "WZ08-BF", "WZ08-GI", "WZ08-JN", "WZ08-OU", "WZ08-XX"]
zusatz_spalten = [c for c in df_2023.columns
                  if c.endswith("_n_geheim") or c.endswith("_stellenanteil_geheim")]
df_2023 = df_2023[spalten_reihenfolge + zusatz_spalten]

# Duplikate entfernen: Wir behalten die Zeile mit den meisten Daten
df_2023 = df_2023.sort_values(by=["WZ08-BF", "WZ08-JN"], ascending=False)
df_2023 = df_2023.drop_duplicates(subset=["Kennziffer"], keep="first")
df_2023 = df_2023.sort_values("Kennziffer")

print(f"\nErfolgreich aggregierte Kreise: {len(df_2023)}")

# Kreise, bei denen mindestens eine Gruppe nur als Untergrenze vorliegt
untergrenze = df_2023[
    [f"{g}_n_geheim" for g in ["WZ08-A", "WZ08-BF", "WZ08-GI", "WZ08-JN", "WZ08-OU"]]
].gt(0).any(axis=1)
print(f"Kreise mit geheimen Zellen in mindestens einer Gruppe: {int(untergrenze.sum())}")
if "WZ08-BF_n_geheim" in df_2023:
    bf = df_2023[df_2023["WZ08-BF_n_geheim"] > 0]
    if len(bf):
        print("\nB-F nur als Untergrenze (oder leer) wegen geheimer Zellen:")
        print(bf[["Kennziffer", "Kreisname", "WZ08-BF",
                  "WZ08-BF_n_geheim", "WZ08-BF_stellenanteil_geheim"]].to_string(index=False))

df_2023.to_csv(ziel_datei, sep=";", index=False, encoding="utf-8-sig")
print(f"\nDatei erfolgreich gespeichert unter:\n{ziel_datei}")