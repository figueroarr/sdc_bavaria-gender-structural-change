"""
15_lese_inkar_zeitreihe.py

Liest die INKAR-CSV-Exporte (config.INKAR_DATEIEN), verbindet sie über die
Kennziffer und schreibt:

1. inkar_bayern_zeitreihe.csv       eine Zeile pro Kreis, Spalten "<Indikator>__<Jahr>"
2. inkar_zeitreihe_indikatoren.csv Verzeichnis (Datei, Jahr, fehlend, Nullwerte)

Format der Rohdateien: Zeile 1 Indikatorname, Zeile 2 Jahr, deutsches
Zahlenformat ("5.636,72"). Tausenderpunkt wird entfernt, Komma wird Punkt.
(Wichtig: nur Komma zu Punkt zu ersetzen macht aus 5.636,72 einen fehlenden Wert.)

Harte Kontrollen: 96 Kreise, Kennziffer eindeutig und "09xxx", Jahr je Spalte,
eindeutige Spaltennamen je Datei, gleiche Kreise in allen Dateien.

Warnungen:
- Indikator in mehreren Dateien -> erste Datei gilt, Abweichung wird gemeldet
- Nullwerte, fehlende Werte
- NULL_IST_FEHLEND (config): 0,00 wird zu NaN, weil INKAR dort geheime Werte
  als 0 ausgibt
- Spalten ohne einen einzigen Wert (z. B. nach Ersetzung nicht verfügbar) werden gemeldet

Fehlende Werte bleiben NaN, nie 0.
"""
import pandas as pd

from config import (
    INKAR_DATEIEN,
    INKAR_INDIKATOREN_FILE,
    INKAR_ZEITREIHE_FILE,
    NULL_IST_FEHLEND,
)

ERWARTET_KREISE = 96

ERWARTET = {
    "A Wanderung nach Geschlecht": ["Fortzugsrate Frauen", "Zuzugsrate Männer", "Bildungswanderer"],
    "B Erwerbsarbeit nach Geschlecht": ["Erwerbsquote Frauen", "Beschäftigtenquote Frauen", "Arbeitslosenquote Frauen"],
    "B Einkommen": ["Medianeinkommen Frauen", "Medianeinkommen Männer", "Verdienstabstand"],
    "C Care / Betreuung": ["Betreuungsquote Vorschulkinder", "Pflegebedürftige", "Pflegeheimplätze", "Alleinerziehende"],
    "D Prekarität": ["Grundsicherung im Alter", "SGB II", "Langzeitarbeitslosenquote"],
    "E Gender-Index": ["Gender-Index"],
    "F Alltagsmobilität": ["Hausarzt", "Supermarkt", "Apotheke", "Auspendler", "Erreichbarkeit"],
    "G Strukturwandel / Kontrolle": ["Industriequote", "Sekundärer Sektor", "Baugewerbe", "Tertiärer Sektor", "Studierende"],
}


def lese_datei(pfad):
    if not pfad.exists():
        raise FileNotFoundError(f"INKAR-Datei nicht gefunden: {pfad}")
    roh = pd.read_csv(pfad, sep=";", header=None, dtype=str, encoding="utf-8-sig")
    if roh.shape[0] < 3 or roh.shape[1] < 4:
        raise ValueError(f"{pfad.name}: Unerwartete Struktur ({roh.shape[0]} Zeilen, {roh.shape[1]} Spalten)")

    namen = roh.iloc[0].ffill()
    jahre = roh.iloc[1]
    daten = roh.iloc[2:].dropna(subset=[0]).reset_index(drop=True)

    spalten = ["Kennziffer", "Raumeinheit", "Aggregat"]
    gesehen = set()
    for i in range(3, roh.shape[1]):
        ind_name = str(namen[i]).strip() if pd.notna(namen[i]) else ""
        if not ind_name or ind_name.lower() == "nan":
            raise ValueError(f"{pfad.name}: Spalte {i} ohne Indikatornamen.")
        jahr = str(jahre[i]).strip() if pd.notna(jahre[i]) else ""
        if not jahr.isdigit():
            raise ValueError(f"{pfad.name}: Spalte {i} ({ind_name}) ohne Jahr: {jahre[i]!r}")
        spaltenname = f"{ind_name}__{jahr}"
        if spaltenname in gesehen:
            raise ValueError(f"{pfad.name}: Doppelte Spalte innerhalb derselben Datei: {spaltenname}")
        gesehen.add(spaltenname)
        spalten.append(spaltenname)

    daten.columns = spalten
    daten["Kennziffer"] = daten["Kennziffer"].str.strip().str.zfill(5)
    daten["Raumeinheit"] = daten["Raumeinheit"].str.strip()

    for s in spalten[3:]:
        daten[s] = pd.to_numeric(
            daten[s].str.strip().str.replace(".", "", regex=False).str.replace(",", ".", regex=False),
            errors="coerce",
        )

    assert len(daten) == ERWARTET_KREISE, f"{pfad.name}: {len(daten)} Zeilen statt {ERWARTET_KREISE}"
    assert daten["Kennziffer"].is_unique, f"{pfad.name}: Kennziffer nicht eindeutig"
    assert daten["Kennziffer"].str.fullmatch(r"09\d{3}").all(), f"{pfad.name}: Kennziffer nicht 09xxx"
    print(f"{pfad.name}: {len(daten)} Kreise, {len(spalten) - 3} Spalten")
    return daten


if not INKAR_DATEIEN:
    raise ValueError("config.INKAR_DATEIEN ist leer.")

# ------------------------------------------------------------
# 1. Dateien einlesen und verbinden
# ------------------------------------------------------------
quelle = {}  # Spalte -> Dateiname
gesamt = None
for pfad in INKAR_DATEIEN:
    d = lese_datei(pfad)
    if gesamt is None:
        gesamt = d
        for s in d.columns[3:]:
            quelle[s] = pfad.name
        continue
    assert set(d["Kennziffer"]) == set(gesamt["Kennziffer"]), "Kreise unterscheiden sich zwischen Dateien"
    d = d.set_index("Kennziffer").reindex(gesamt["Kennziffer"]).reset_index()
    assert (d["Raumeinheit"].values == gesamt["Raumeinheit"].values).all(), "Namen passen nicht zur Kennziffer"
    neu = []
    for s in d.columns[3:]:
        if s in gesamt.columns:
            diff = (d[s].fillna(-9999) - gesamt[s].fillna(-9999)).abs().max()
            print(f"  doppelt in {pfad.name}: {s} (max. Abweichung {diff:.3f}) -> erste Datei gilt")
        else:
            neu.append(s)
            quelle[s] = pfad.name
    gesamt = pd.concat([gesamt, d[neu]], axis=1)

daten = gesamt
print(f"\nGesamt: {len(daten)} Kreise, {daten.shape[1] - 3} Wertespalten")

# ------------------------------------------------------------
# 2. Nullwerte, die in Wahrheit fehlende Werte sind
# ------------------------------------------------------------
vorhandene_indikatoren = {s.rpartition("__")[0] for s in daten.columns[3:]}
unbekannt = [n for n in NULL_IST_FEHLEND if n not in vorhandene_indikatoren]
if unbekannt:
    # Hart abbrechen: sonst bleiben INKAR-Nullen (geheime Werte) still als 0
    # stehen und verfälschen Anteile und Veränderungen.
    aehnlich = sorted(
        i for i in vorhandene_indikatoren
        if any(w.lower() in i.lower() for n in unbekannt for w in n.split()[1:2])
    )
    raise ValueError(
        "NULL_IST_FEHLEND enthält Namen, die in den INKAR-Daten nicht "
        f"vorkommen: {unbekannt}\nÄhnliche Indikatoren in den Daten: {aehnlich}"
    )

for s in daten.columns[3:]:
    ind = s.rpartition("__")[0]
    if ind in NULL_IST_FEHLEND:
        n = int((daten[s] == 0).sum())
        if n:
            kreise = daten.loc[daten[s] == 0, "Raumeinheit"].tolist()
            print(f"0 -> NaN: {s}: {n} Kreise ({', '.join(kreise)})")
            daten.loc[daten[s] == 0, s] = float("nan")

# ------------------------------------------------------------
# 3. Verzeichnis & Qualitätskontrollen
# ------------------------------------------------------------
zeilen = []
for s in daten.columns[3:]:
    ind, _, jahr = s.rpartition("__")
    zeilen.append({
        "Spalte": s,
        "Indikator": ind,
        "Jahr": int(jahr),
        "Datei": quelle[s],
        "fehlend": int(daten[s].isna().sum()),
        "nullwerte": int((daten[s] == 0).sum()),
        "min": daten[s].min(skipna=True),
        "max": daten[s].max(skipna=True),
    })
verzeichnis = pd.DataFrame(zeilen)

leer = verzeichnis.loc[verzeichnis["fehlend"] == ERWARTET_KREISE, "Spalte"].tolist()
if leer:
    print("\nWARNUNG: Spalten ohne einen einzigen Wert (komplett NaN):", leer)

print("\nSpalten mit fehlenden Werten:")
fehlende_df = verzeichnis.loc[verzeichnis["fehlend"] > 0, ["Spalte", "fehlend"]]
if fehlende_df.empty:
    print("  Keine.")
else:
    print(fehlende_df.to_string(index=False))

print("\nSpalten mit verbleibenden Nullwerten (echt oder Platzhalter?):")
null_df = verzeichnis.loc[verzeichnis["nullwerte"] > 0, ["Spalte", "nullwerte"]]
if null_df.empty:
    print("  Keine.")
else:
    print(null_df.to_string(index=False))

print("\nBlockprüfung:")
alle = " | ".join(verzeichnis["Indikator"].unique()).lower()
for block, woerter in ERWARTET.items():
    fehlt = [w for w in woerter if w.lower() not in alle]
    status = "OK" if not fehlt else ("TEILWEISE" if len(fehlt) < len(woerter) else "FEHLT")
    print(f"  [{status:9}] {block}" + (f" -> fehlt: {', '.join(fehlt)}" if fehlt else ""))

# ------------------------------------------------------------
# 4. Speichern
# ------------------------------------------------------------
INKAR_ZEITREIHE_FILE.parent.mkdir(parents=True, exist_ok=True)
daten.to_csv(INKAR_ZEITREIHE_FILE, sep=";", index=False, encoding="utf-8-sig")
verzeichnis.to_csv(INKAR_INDIKATOREN_FILE, sep=";", index=False, encoding="utf-8-sig")
print(f"\nGespeichert: {INKAR_ZEITREIHE_FILE}\nGespeichert: {INKAR_INDIKATOREN_FILE}")