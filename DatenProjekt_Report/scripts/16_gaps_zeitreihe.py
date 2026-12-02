"""
16_gaps_zeitreihe.py

Gender-Gaps in der Wanderung für 2013 UND 2023 und ihre Veränderung,
verglichen zwischen Strukturwandelregionen und den übrigen Kreisen.

Gap = Frauen - Männer. NEGATIV heißt: Männerwert ist höher.
Veränderung = Gap 2023 - Gap 2013 (positiv = Gap wurde weniger negativ,
negativ = Männer sind relativ noch stärker vorn).

PRIMÄRE GRÖSSE: "Fortzugsrate-Gap Veränderung". Nur sie wird inferenz-
statistisch gelesen. Alle anderen Zielgrößen sind ergänzend/explorativ;
für sie steht je Teilmenge ein BH-korrigierter q-Wert in der Ausgabe.

Zielgrößen (aus dem INKAR-Zeitreihen-Export):
- Fortzugsrate-Gap, Zuzugsrate-Gap (je 2013, 2023, Veränderung)
- Fortzugsrate-Verhältnis F/M (relativ, unabhängig vom Mobilitätsniveau)
- Gap Erwerbsquote, Beschäftigtenquote, Arbeitslosenquote (Kontext:
  Erwerbsbeteiligung von Frauen im Strukturwandel)

Robustheit:
- Ausreißer: Kreise, deren Veränderung des Fortzugsrate-Gaps robust
  (Median/MAD) mehr als config.MAD_SCHWELLE Streuungseinheiten vom Median
  abweicht. Diese Kreise sind meist vom INKAR-Asyleffekt betroffen; sie
  werden in der Teilmenge "ohne Ausreißer" ausgeschlossen und namentlich
  aufgelistet.
- Teilmengen: alle Kreise, nur Landkreise, ohne Ausreißer.
- Konsistenzcheck: Der 2023er Fortzugsrate-Gap hier (Zeitreihen-Export) wird
  gegen den aus Skript 07 (Master) geprüft. Autoritativ für die Analyse ist
  der Zeitreihen-Export; Abweichungen werden gemeldet.

ANCOVA (zusätzlich): Gap 2023 ~ Strukturwandel + Gap 2013, HC3-robuste
Standardfehler. Die Differenz "2023 minus 2013" hängt mechanisch am
Ausgangswert (Regression zur Mitte) und ist bei instabilem Gap besonders
verrauscht; die ANCOVA rechnet den Ausgangswert heraus.

Je Zielgröße: Mittelwert/Median beider Gruppen, Differenz, 95-%-Bootstrap,
Mann-Whitney-U, Cliff's Delta. Zusammenhänge, keine Ursachen.

Ausgaben: gaps_zeitreihe_kreise.csv, analyse_gaps_zeitreihe.csv,
          analyse_gaps_ancova.csv
"""
import numpy as np
import pandas as pd

from config import (
    INKAR_ZEITREIHE_FILE,
    JAHR_ENDE,
    JAHR_START,
    MAD_SCHWELLE,
    N_BOOT,
    PROCESSED_DIR,
    SEED,
)
from stats_utils import (
    bh,
    make_rng,
    ols_hc3,
    robuste_ausreisser,
    sicherer_quotient,
    vergleiche_gruppen,
)

MASTER_FINAL = PROCESSED_DIR / "inkar_bayern_2023_master_final.csv"
GAPS_07 = PROCESSED_DIR / "analyse_gaps_kreise.csv"
KREISE_OUT = PROCESSED_DIR / "gaps_zeitreihe_kreise.csv"
ANALYSE_OUT = PROCESSED_DIR / "analyse_gaps_zeitreihe.csv"
ANCOVA_OUT = PROCESSED_DIR / "analyse_gaps_ancova.csv"

PRIMAER = "Fortzugsrate-Gap Veränderung"
RNG = make_rng(SEED)
KONSISTENZ_TOLERANZ = 0.01

z = pd.read_csv(INKAR_ZEITREIHE_FILE, sep=";", dtype={"Kennziffer": str})
m = pd.read_csv(MASTER_FINAL, sep=";", dtype={"Kennziffer": str})
z["Kennziffer"] = z["Kennziffer"].str.zfill(5)
m["Kennziffer"] = m["Kennziffer"].str.zfill(5)

# Nur Gruppierung aus dem Master übernehmen; Join nur über Kennziffer
gruppen = m[["Kennziffer", "kreisname", "kreistyp", "strukturwandelregion"]]
df = z[["Kennziffer"]].merge(gruppen, on="Kennziffer", how="left", validate="one_to_one")
assert df["strukturwandelregion"].notna().all(), "Kreise ohne Gruppe im Master"


def spalte(name, jahr):
    schluessel = f"{name}__{jahr}"
    if schluessel not in z.columns:
        raise KeyError(
            f"Spalte '{schluessel}' fehlt im Zeitreihen-Export. "
            "Indikatorname oder Jahr in config/Skript 15 prüfen."
        )
    return z[schluessel]


# ------------------------------------------------------------
# 1. Gaps je Jahr
# ------------------------------------------------------------
PAARE = {
    "Fortzugsrate": ("Fortzugsrate Frauen", "Fortzugsrate Männer"),
    "Zuzugsrate": ("Zuzugsrate Frauen", "Zuzugsrate Männer"),
    "Erwerbsquote": ("Erwerbsquote Frauen", "Erwerbsquote Männer"),
    "Beschäftigtenquote": ("Beschäftigtenquote Frauen", "Beschäftigtenquote Männer"),
    "Arbeitslosenquote": ("Arbeitslosenquote Frauen", "Arbeitslosenquote Männer"),
}
ziele = []
for ziel, (f, mn) in PAARE.items():
    for j in (JAHR_START, JAHR_ENDE):
        df[f"{ziel}-Gap {j}"] = spalte(f, j) - spalte(mn, j)
    df[f"{ziel}-Gap Veränderung"] = df[f"{ziel}-Gap {JAHR_ENDE}"] - df[f"{ziel}-Gap {JAHR_START}"]
    ziele += [f"{ziel}-Gap {JAHR_START}", f"{ziel}-Gap {JAHR_ENDE}", f"{ziel}-Gap Veränderung"]

# F/M-Verhältnis: NaN statt inf, wenn der Männerwert 0 oder fehlend ist
for j in (JAHR_START, JAHR_ENDE):
    maenner = spalte("Fortzugsrate Männer", j)
    n_null = int((maenner <= 0).sum())
    if n_null:
        print(f"HINWEIS: Fortzugsrate Männer {j} <= 0 bei {n_null} Kreisen: F/M wird NaN.")
    df[f"Fortzugsrate F/M {j}"] = sicherer_quotient(spalte("Fortzugsrate Frauen", j), maenner)
df["Fortzugsrate F/M Veränderung"] = (
    df[f"Fortzugsrate F/M {JAHR_ENDE}"] - df[f"Fortzugsrate F/M {JAHR_START}"]
)
ziele += [f"Fortzugsrate F/M {JAHR_START}", f"Fortzugsrate F/M {JAHR_ENDE}", "Fortzugsrate F/M Veränderung"]

# ------------------------------------------------------------
# 2. Konsistenz mit Skript 07
# ------------------------------------------------------------
print("\nKonsistenzcheck Fortzugsrate-Gap 2023: Zeitreihe (15/16) vs. Master (07)")
if GAPS_07.exists():
    g7 = pd.read_csv(GAPS_07, sep=";", dtype={"Kennziffer": str})
    g7["Kennziffer"] = g7["Kennziffer"].str.zfill(5)
    if "gap_Fortzugsrate" not in g7.columns:
        print("  WARNUNG: 'gap_Fortzugsrate' fehlt in analyse_gaps_kreise.csv.")
    else:
        vgl = df[["Kennziffer", "kreisname", f"Fortzugsrate-Gap {JAHR_ENDE}"]].merge(
            g7[["Kennziffer", "gap_Fortzugsrate"]], on="Kennziffer", how="inner"
        )
        diff = (vgl[f"Fortzugsrate-Gap {JAHR_ENDE}"] - vgl["gap_Fortzugsrate"]).abs()
        print(f"  verglichen: {int(diff.notna().sum())} Kreise, max. Abweichung {diff.max():.4f}")
        if diff.max() > KONSISTENZ_TOLERANZ:
            vgl["abweichung"] = diff
            print(f"  WARNUNG: Abweichung > {KONSISTENZ_TOLERANZ}. Betroffene Kreise:")
            print(vgl.loc[diff > KONSISTENZ_TOLERANZ].round(3).to_string(index=False))
            print("  Autoritativ ist der Zeitreihen-Export (15). Zahlen aus 07 und 16 "
                  "dürfen im Report nicht gemischt werden.")
        else:
            print("  OK: beide Quellen stimmen überein.")
else:
    print(f"  WARNUNG: {GAPS_07.name} nicht gefunden (Skript 07 vorher ausführen).")

# ------------------------------------------------------------
# 3. Ausreißer (robust mit MAD == 0 Guard)
# ------------------------------------------------------------
s_prim = df[PRIMAER].dropna()
mad_check = float(np.median(np.abs(s_prim - np.median(s_prim)))) if len(s_prim) else 0.0
if mad_check == 0.0:
    print(f"\nWARNUNG: MAD == 0 in {PRIMAER} -> Ausreißer-Erkennung übersprungen.")
    df["ausreisser"] = False
else:
    df["ausreisser"] = robuste_ausreisser(df[PRIMAER], MAD_SCHWELLE)

print(f"\nAusreißer (|robustes z| > {MAD_SCHWELLE}) in {PRIMAER}: {int(df['ausreisser'].sum())}")
if df["ausreisser"].any():
    print(df.loc[df["ausreisser"], ["kreisname", PRIMAER]].round(1).to_string(index=False))

sw_ja = df.loc[df["strukturwandelregion"] == "Ja", "kreisname"].tolist()
print(f"\nStrukturwandelregionen laut Hauptdefinition ({len(sw_ja)}): {', '.join(sw_ja)}")

df.to_csv(KREISE_OUT, sep=";", index=False, encoding="utf-8-sig")

# ------------------------------------------------------------
# 4. Gruppenvergleiche
# ------------------------------------------------------------
UMBENENNUNG = {
    "n_ja": "n Strukturwandel",
    "n_nein": "n übrige",
    "mittel_ja": "Mittel Strukturwandel",
    "mittel_nein": "Mittel übrige",
    "median_ja": "Median Strukturwandel",
    "median_nein": "Median übrige",
    "diff_mittel": "Differenz (Mittel)",
    "ci95_unten": "CI95 unten",
    "ci95_oben": "CI95 oben",
    "p_mannwhitney": "Mann-Whitney p",
    "cliffs_delta": "Cliffs delta",
}

teilmengen = {
    "alle Kreise": df,
    "nur Landkreise": df[df["kreistyp"].str.contains("Landkreis", na=False)],
    "ohne Ausreißer": df[~df["ausreisser"]],
}

teil_tabellen = []
for name, d in teilmengen.items():
    zeilen = []
    for ziel in ziele:
        ja = d.loc[d["strukturwandelregion"] == "Ja", ziel].dropna()
        nein = d.loc[d["strukturwandelregion"] == "Nein", ziel].dropna()
        r = vergleiche_gruppen(ja, nein, RNG, N_BOOT)
        if r is None:
            continue
        r = {UMBENENNUNG[k]: v for k, v in r.items() if k in UMBENENNUNG}
        zeilen.append({"Zielgröße": ziel, "Teilmenge": name, **r})
    if zeilen:
        t = pd.DataFrame(zeilen)
        # BH über alle Zielgrößen einer Teilmenge; die primäre Größe wird
        # trotzdem unkorrigiert gelesen (a priori festgelegt).
        t["q (BH)"] = bh(t["Mann-Whitney p"])
        t["primär"] = t["Zielgröße"] == PRIMAER
        teil_tabellen.append(t)

erg = pd.concat(teil_tabellen, ignore_index=True)
erg.to_csv(ANALYSE_OUT, sep=";", index=False, encoding="utf-8-sig", float_format="%.4f")

# ------------------------------------------------------------
# 5. ANCOVA: Gap 2023 ~ Strukturwandel + Gap 2013
# ------------------------------------------------------------
ANCOVA_ZIELE = {
    "Fortzugsrate-Gap": ("Fortzugsrate-Gap 2013", "Fortzugsrate-Gap 2023"),
    "Zuzugsrate-Gap": ("Zuzugsrate-Gap 2013", "Zuzugsrate-Gap 2023"),
    "Fortzugsrate F/M": ("Fortzugsrate F/M 2013", "Fortzugsrate F/M 2023"),
}
anc_zeilen = []
for tname, d in teilmengen.items():
    d = d[d["strukturwandelregion"].isin(["Ja", "Nein"])]
    sw = (d["strukturwandelregion"] == "Ja").astype(float).to_numpy()
    for label, (start, ende) in ANCOVA_ZIELE.items():
        try:
            res = ols_hc3(
                d[ende].to_numpy(),
                np.column_stack([sw, d[start].to_numpy()]),
                ["Strukturwandel (Ja=1)", f"{label} {JAHR_START}"],
            )
        except (ValueError, np.linalg.LinAlgError) as e:
            print(f"ANCOVA übersprungen ({label}, {tname}): {e}")
            continue
        res.insert(0, "Zielgröße", f"{label} {JAHR_ENDE}")
        res.insert(1, "Teilmenge", tname)
        anc_zeilen.append(res)
ancova = pd.concat(anc_zeilen, ignore_index=True)
ancova.to_csv(ANCOVA_OUT, sep=";", index=False, encoding="utf-8-sig", float_format="%.4f")

# ------------------------------------------------------------
# 6. Ausgabe
# ------------------------------------------------------------
pd.set_option("display.width", 220)
spalten = [
    "Zielgröße", "Teilmenge", "n Strukturwandel", "Median Strukturwandel",
    "Median übrige", "Differenz (Mittel)", "CI95 unten", "CI95 oben",
    "Mann-Whitney p", "q (BH)", "Cliffs delta",
]
print(f"\nPRIMÄR: {PRIMAER} (Ja minus Nein)")
print(erg.loc[erg["primär"], spalten].round(3).to_string(index=False))
print("\nErgänzend/explorativ (Veränderungen und F/M; q = BH je Teilmenge):")
print(
    erg.loc[~erg["primär"] & erg["Zielgröße"].str.contains("Veränderung|F/M"), spalten]
    .round(3).to_string(index=False)
)

print("\nANCOVA, Koeffizient Strukturwandel (Gap 2023 bei gleichem Gap 2013):")
print(
    ancova.loc[
        ancova["term"] == "Strukturwandel (Ja=1)",
        ["Zielgröße", "Teilmenge", "n", "koeff", "se_hc3", "ci95_unten", "ci95_oben", "p"],
    ].round(3).to_string(index=False)
)
print("Koeffizient des Ausgangsgaps < 1 deutet auf Regression zur Mitte hin.")
print(f"\nGespeichert: {KREISE_OUT}\n             {ANALYSE_OUT}\n             {ANCOVA_OUT}")