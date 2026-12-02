from pathlib import Path

# ============================================================
# PROJEKTPFADE
# ============================================================

# config.py liegt in:
# DatenProjekt/DatenProjekt_Report/scripts/
#
# parents[2] führt zurück zu:
# DatenProjekt/

PROJEKT_DIR = Path(__file__).resolve().parents[2]

REPORT_DIR = PROJEKT_DIR / "DatenProjekt_Report"

DATA_DIR = REPORT_DIR / "data"

PROCESSED_DIR = DATA_DIR / "processed"

METADATA_DIR = DATA_DIR / "metadata"

RAW_DIR = PROJEKT_DIR / "RawData"

# Branchendaten der Bundesagentur für Arbeit / Genesis
BRANCHEN_2013_DIR = METADATA_DIR / "Branchenstruktur_2013"
BRANCHEN_2023_DIR = METADATA_DIR / "Branchenstruktur_BA"

# Zentrale Rohdateien (vorher in 01 und 02b fest eingetragen)
INKAR_ROHDATEI = RAW_DIR / "Tabelle 20261007.csv"
INKAR_METADATEN_XLS = RAW_DIR / "inkar-2.xls"
VG250_FILE = (
    RAW_DIR / "vg250_01-01.utm32s.gpkg.ebenen"
    / "vg250_ebenen_0101" / "DE_VG250.gpkg"
)

# Erwartete Kreiszahlen Bayern (05, 06, 15)
ERWARTET_KREISE = 96
ERWARTET_KREISFREI = 25
ERWARTET_LANDKREISE = 71


# ============================================================
# STATISTIK (gemeinsam für 14, 16, 17, 18, 19; siehe stats_utils.py)
# ============================================================

SEED = 42
N_BOOT = 5000

# Robuste Ausreißer-Erkennung (Median/MAD) für die Veränderung des
# Fortzugsrate-Gaps (16, 17, 18).
MAD_SCHWELLE = 3.5


# ============================================================
# STRUKTURWANDEL-DEFINITION
# ============================================================

# Hauptdefinition: Der Anteil von Produzierendem Gewerbe + Bau (WZ08 B-F)
# an allen SV-Beschäftigten sinkt um mindestens so viele Prozentpunkte
# UND die Beschäftigtenzahl in B-F sinkt absolut um mindestens den
# Mindestverlust (siehe unten).
STRUKTURWANDEL_SCHWELLE = -2.0

# Mindestverlust an Beschäftigten in B-F. Die 2023er-Zahlen der BA sind auf
# 10 gerundet und kommen aus einer anderen Quelle als die exakten
# Genesis-Zahlen 2013. Ein kleiner Rückgang kann daher reines Rundungs- bzw.
# Quellenartefakt sein. Es gilt der GRÖSSERE der beiden Werte:
#   - absolut: mindestens MIN_VERLUST_ABS Beschäftigte
#   - relativ: mindestens MIN_VERLUST_REL Prozent der B-F-Beschäftigten 2013
MIN_VERLUST_ABS = 50
MIN_VERLUST_REL = 1.0

# Sensitivitätsanalyse: nur Anteilsverlust, verschiedene Schwellen
SCHWELLEN_SENSITIVITAET = [-1.0, -2.0, -3.0]


# ============================================================
# GEHEIMHALTUNG BA 2023
# ============================================================

# Enthält eine Branchengruppe geheime Zellen ('*'), wird die Summe der
# bekannten Zellen nur verwendet, wenn die geheimen Zellen höchstens diesen
# Anteil der gemeldeten Arbeitsstellen der Gruppe tragen (grobe Näherung für
# ihre Größe). Sonst bleibt die Gruppe leer (NaN).
GEHEIM_STELLEN_SCHWELLE = 0.05


# ============================================================
# INKAR-ZEITREIHE (CSV-Exporte von inkar.de, in RawData/)
# ============================================================

# Beide Dateien: Zeile 1 = Indikator, Zeile 2 = Jahr, deutsches Zahlenformat
# (Tausenderpunkt, Dezimalkomma). Nur Kreise, Kennziffer 5-stellig mit "09".
INKAR_DATEIEN = [
    RAW_DIR / "inkar_A_wanderung_erwerb_2013_2023.csv",
    RAW_DIR / "inkar_B_struktur_einkommen_care_2013_2023.csv",
]
INKAR_ZEITREIHE_FILE = PROCESSED_DIR / "inkar_bayern_zeitreihe.csv"
INKAR_INDIKATOREN_FILE = PROCESSED_DIR / "inkar_zeitreihe_indikatoren.csv"

# Vergleichsjahre für die Veränderungsanalyse
JAHR_START = 2013
JAHR_ENDE = 2023

# Indikatoren, bei denen INKAR geheime/fehlende Werte als 0,00 ausgibt
# (z. B. Beschäftigte nach Sektor 2023 in Ingolstadt, Rosenheim Stadt,
# Aschaffenburg Stadt, Schweinfurt Stadt). Dort wird 0 zu NaN.
# Nicht dazu gehören Studierende und Erreichbarkeit: dort ist 0 ein echter Wert.
# Skript 15 prüft, dass jeder Name hier in den Daten vorkommt.
NULL_IST_FEHLEND = [
    "Beschäftigte Pimärer Sektor",
    "Beschäftigte Sekundärer Sektor",
    "Beschäftigte Tertiärer Sektor",
    "Industriequote",
    "Beschäftigte im Baugewerbe",
    "Medianeinkommen akademischer Berufsabschluss",
]