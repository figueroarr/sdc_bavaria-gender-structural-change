#!/usr/bin/env python
"""
00_run_all.py – führt die komplette Pipeline nacheinander aus.

Aufruf (aus dem scripts/-Ordner):
    python 00_run_all.py                 # stoppt beim ersten Fehler
    python 00_run_all.py --continue      # läuft weiter, zeigt alle Fehler
    python 00_run_all.py --skip 09_extrahiere_ba_2013.py,10_extrahiere_ba_2023.py
    python 00_run_all.py --from 15_lese_inkar_zeitreihe.py
"""
import argparse
import subprocess
import sys
import time
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent

# Reihenfolge = Abhängigkeiten
SCRIPTS = [
    # --- Teil A: INKAR-Querschnitt 2023 & Metadaten ---
    "01_bereinige_inkar.py",
    "02_erstelle_metadaten.py",
    "02b_ergaenze_indikatorenliste.py",
    "03_erstelle_stmwi_raumstruktur.py",
    "04_erstelle_master.py",
    "05_validieren_master.py",
    "06_erstelle_geojson.py",
    "07_analysiere_gender_gaps.py",
    "08_analysiere_datenluecken.py",
    # --- Teil B: BA-Branchendaten & Strukturwandel-Definition ---
    "09_extrahiere_ba_2013.py",
    "10_extrahiere_ba_2023.py",
    "11_berechne_strukturwandel.py",
    "12_analysiere_strukturwandel.py",
    "13_integriere_master_strukturwandel.py",
    "14_vergleiche_gender_gaps.py",
    # --- Teil C: Zeitreihen-Analyse (2013 -> 2023) & Kontrollen ---
    "15_lese_inkar_zeitreihe.py",
    "16_gaps_zeitreihe.py",
    "17_strukturwandel_inkar.py",
    "18_care_einkommen_prekaritaet.py",
    "19_kontrolle_hochschule_stadtland.py",
]


def run_one(script: str) -> tuple[bool, float]:
    pfad = SCRIPTS_DIR / script
    if not pfad.exists():
        print(f"  ✗ Datei fehlt: {script}")
        return False, 0.0

    print(f"\n{'=' * 60}\n▶ {script}\n{'=' * 60}")
    start = time.time()
    result = subprocess.run([sys.executable, str(pfad)], cwd=str(SCRIPTS_DIR))
    dauer = time.time() - start

    ok = result.returncode == 0
    print(f"  {'✓ OK' if ok else f'✗ FEHLER (exit={result.returncode})'}  ({dauer:.1f}s)")
    return ok, dauer


def main():
    ap = argparse.ArgumentParser(description="Führt die gesamte Analyse-Pipeline aus.")
    ap.add_argument("--continue", dest="cont", action="store_true",
                    help="Nach Fehler weitermachen")
    ap.add_argument("--skip", default="",
                    help="Komma-getrennte Skriptnamen zum Überspringen")
    ap.add_argument("--from", dest="start_from", default="",
                    help="Pipeline erst ab diesem Skriptnamen starten")
    ap.add_argument("--only", default="",
                    help="Nur diese Komma-getrennten Skripte ausführen")
    args = ap.parse_args()

    skip = {s.strip() for s in args.skip.split(",") if s.strip()}
    only = {s.strip() for s in args.only.split(",") if s.strip()}

    gefiltert = list(SCRIPTS)
    if args.start_from:
        if args.start_from not in gefiltert:
            print(f"FEHLER: --from '{args.start_from}' nicht in SCRIPTS gefunden.")
            sys.exit(1)
        gefiltert = gefiltert[gefiltert.index(args.start_from):]
    if only:
        gefiltert = [s for s in gefiltert if s in only]

    gesamt_start = time.time()
    ergebnisse = []
    for script in gefiltert:
        if script in skip:
            print(f"\n⏭  {script}  (übersprungen)")
            ergebnisse.append((script, None, 0.0))
            continue
        ok, dauer = run_one(script)
        ergebnisse.append((script, ok, dauer))
        if not ok and not args.cont:
            print("\nAbbruch. Mit --continue läuft die Pipeline weiter.")
            break

    gesamt_dauer = time.time() - gesamt_start

    # Zusammenfassung
    print(f"\n{'=' * 60}\nZUSAMMENFASSUNG (Gesamtdauer: {gesamt_dauer:.1f}s)\n{'=' * 60}")
    print(f"{'Status':<8}{'Zeit':>8}  Skript")
    for script, ok, dauer in ergebnisse:
        status = "SKIP" if ok is None else ("OK" if ok else "FEHLER")
        print(f"{status:<8}{dauer:>7.1f}s  {script}")

    fehler = [s for s, ok, _ in ergebnisse if ok is False]
    if fehler:
        print(f"\n{len(fehler)} Skript(e) fehlgeschlagen:")
        for s in fehler:
            print(f"  - {s}")
        sys.exit(1)
    print("\nAlle ausgeführten Skripte erfolgreich durchgelaufen.")


if __name__ == "__main__":
    main()