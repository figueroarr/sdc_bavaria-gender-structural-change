from pathlib import Path
import csv
from collections import Counter

import pandas as pd


# Ordner mit den unveränderten BA-CSV-Downloads
ordner = Path(
    "/Users/renatafigueroa/Dokumente/ohm/5.Semester/"
    "DatenProjekt/DatenProjekt_Report/data/metadata/Branchenstruktur_BA"
)

# Projektordner aus dem Speicherort dieses Skripts ableiten
projektordner = Path(__file__).resolve().parents[2]

# Kreisliste mit den erwarteten 96 bayerischen Kreisen
kreisliste_datei = (
    projektordner
    / "DatenProjekt_Report"
    / "data"
    / "metadata"
    / "kreisliste.csv"
)


# Prüfen, ob beide Ordner und Dateien vorhanden sind
if not ordner.is_dir():
    raise FileNotFoundError(f"Download-Ordner nicht gefunden:\n{ordner}")

if not kreisliste_datei.is_file():
    raise FileNotFoundError(f"Kreisliste nicht gefunden:\n{kreisliste_datei}")


# Alle passenden BA-CSV-Dateien im Ordner und seinen Unterordnern finden
dateien = sorted(ordner.rglob("statistik_branchen_*.csv"))

print("Gefundene Dateien:", len(dateien))

if not dateien:
    raise FileNotFoundError(
        f"Keine Dateien mit dem Namen 'statistik_branchen_*.csv' gefunden in:\n{ordner}"
    )


ags_liste = []
fehlerhafte_dateien = []
branchensignaturen = {}


# Jede heruntergeladene CSV einzeln prüfen
for datei in dateien:
    try:
        with datei.open(
            encoding="utf-8-sig",
            newline="",
        ) as datei_inhalt:
            leser = csv.reader(datei_inhalt, delimiter=";")
            erste_zeile = next(leser)
            zeilen = list(leser)

    except (OSError, UnicodeError, csv.Error, StopIteration) as fehler:
        fehlerhafte_dateien.append(
            (datei.name, f"Datei konnte nicht gelesen werden: {fehler}")
        )
        continue

    # In der ersten Zeile stehen Kreisname und BA-Regionsschlüssel
    if len(erste_zeile) < 4:
        fehlerhafte_dateien.append(
            (datei.name, "Erste Zeile hat nicht die erwartete Struktur.")
        )
        continue

    gebietsart = erste_zeile[0].strip()
    kreisname = erste_zeile[1].strip()
    regionsschluessel = erste_zeile[3].strip()

    if len(regionsschluessel) < 5 or not regionsschluessel[:5].isdigit():
        fehlerhafte_dateien.append(
            (datei.name, f"Ungültiger Regionsschlüssel: {regionsschluessel}")
        )
        continue

    # Die ersten fünf Stellen entsprechen dem AGS in deiner Kreisliste
    ags = regionsschluessel[:5]
    ags_liste.append(ags)

    # Berichtsmonat aus den Metadaten der BA-Datei lesen
    berichtsmonat = next(
        (
            zeile[1].strip()
            for zeile in zeilen
            if len(zeile) > 1
            and zeile[0].strip() == "Berichtsmonat"
        ),
        "FEHLT",
    )

    # Prüfen, ob in der Datei eine Branchentabelle enthalten ist
    hat_branchen = any(
        zeile
        and zeile[0].strip().startswith("Wirtschaftszweig")
        for zeile in zeilen
    )

    branchennamen = []
    im_branchenblock = False

    for zeile in zeilen:
        if zeile and zeile[0].strip().startswith("Wirtschaftszweig"):
            im_branchenblock = True
            continue

        if im_branchenblock:
            if not zeile or not zeile[0].strip():
                break

            branchennamen.append(zeile[0].strip())

    branchensignaturen[datei.name] = tuple(branchennamen)

    if berichtsmonat != "Juni 2023":
        fehlerhafte_dateien.append(
            (datei.name, f"Falscher oder fehlender Berichtsmonat: {berichtsmonat}")
        )

    if not hat_branchen:
        fehlerhafte_dateien.append(
            (datei.name, "Keine Tabelle mit Wirtschaftszweigen gefunden.")
        )

    print(gebietsart, kreisname, regionsschluessel)


# Anzahl der Dateien und verschiedene Kreise berechnen
anzahl_pro_ags = Counter(ags_liste)
doppelte_ags = {
    ags: anzahl
    for ags, anzahl in anzahl_pro_ags.items()
    if anzahl > 1
}

print()
print("Dateien mit gültigem Regionsschlüssel:", len(ags_liste))
print("Verschiedene Kreise:", len(anzahl_pro_ags))
print("Doppelte AGS und Anzahl der Exporte:", doppelte_ags)


# Erwartete Kreise aus der Projekt-Kreisliste laden
kreise = pd.read_csv(
    kreisliste_datei,
    dtype={"ags": "string"},
)

kreise["ags"] = (
    kreise["ags"]
    .str.strip()
    .str.zfill(5)
)

erwartete_ags = set(kreise["ags"].dropna())
vorhandene_ags = set(ags_liste)

fehlende_ags = erwartete_ags - vorhandene_ags
zusaetzliche_ags = vorhandene_ags - erwartete_ags

fehlende_kreise = kreise[
    kreise["ags"].isin(fehlende_ags)
]

print()
print("Kreise in der Projektliste:", len(erwartete_ags))
print("Verschiedene heruntergeladene Kreise:", len(vorhandene_ags))
print("Fehlende Kreise:", len(fehlende_ags))

if fehlende_ags:
    print("\nDiese Kreise fehlen:")
    print(
        fehlende_kreise[["ags", "kreisname"]]
        .to_string(index=False)
    )
else:
    print("Alle Kreise aus der Projektliste sind vorhanden.")

if zusaetzliche_ags:
    print("\nDiese AGS stehen nicht in der Projekt-Kreisliste:")
    print(sorted(zusaetzliche_ags))

if fehlerhafte_dateien:
    print("\nDateien, die geprüft werden müssen:")
    for dateiname, grund in fehlerhafte_dateien:
        print(f"- {dateiname}: {grund}")
else:
    print("\nAlle Dateien haben Berichtsmonat Juni 2023 und eine Branchentabelle.")