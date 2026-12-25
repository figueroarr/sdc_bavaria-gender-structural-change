"""
scripts/plots/praesentation_stil.py

Gemeinsames Design aller Abbildungen, abgeleitet aus DP_präsentation.pptx
(Farbschema "Lila Bewegung"; Überschriften Bricolage Grotesque, Text Arial).
Enthält nur Farben und Schriften, keine Daten und keine Berechnungen.
Wer das Design ändern will, ändert es hier einmal für alle Skripte.
"""
from pathlib import Path

import matplotlib as mpl
from matplotlib import font_manager
from matplotlib.colors import to_rgb

# --- Flächen und Text
BG = "#F6F0FC"           # Folienhintergrund
WEISS = "#FFFFFF"
INK = "#2B0F4A"          # Überschriften, Werte, Umrandungen
MUTED = "#6F6879"        # Untertitel, Fußnoten, Quellen
LINIE = "#E4DFEA"        # Gitterlinien

# --- Akzentfarben
LILA = "#5A2391"         # Hauptfarbe: Frauen, Strukturwandel, Hervorhebung
FLIEDER = "#BFA3DE"      # zurückgenommenes Lila
GELB = "#FFD43B"         # Signalfarbe (Datenlücken)
GOLD = "#E0A400"         # zweite Kategorie
GRAU = "#6F6879"         # Männer, Vergleichsgruppe
HELLGRAU = "#CBC5D3"     # zurückgenommenes Grau

# --- Karten: 7 Stufen, negativ (Gold) -> neutral (Grau) -> positiv (Lila)
DIVERGENT = ["#966200", "#E0A400", "#FFDD78", "#DEDEDB", "#D0B8E8", "#9262C4", "#4B1882"]
KARTE_RAND = "#A49DAE"   # Kreisgrenzen
KARTE_LEER = "#EDEAF1"   # Kreise ohne Angabe (schraffiert)

# --- Schriften
TITEL = ["Arial"]        # wird in aktivieren() gesetzt


def aktivieren() -> None:
    """Setzt Schriften und Grundfarben für matplotlib."""
    for datei in (Path(__file__).resolve().parent / "schriften").glob("*.ttf"):
        font_manager.fontManager.addfont(str(datei))

    vorhanden = {f.name for f in font_manager.fontManager.ttflist}
    text = [f for f in ["Arial", "Liberation Sans", "Helvetica"] if f in vorhanden]
    text.append("DejaVu Sans")  # liefert Sonderzeichen, die Arial fehlen
    TITEL[:] = [f for f in ["Bricolage Grotesque"] if f in vorhanden] + text

    mpl.rcParams.update({
        "font.family": text,
        "figure.facecolor": BG,
        "axes.facecolor": BG,
        "savefig.facecolor": BG,
        "text.color": INK,
        "axes.labelcolor": INK,
        "axes.edgecolor": HELLGRAU,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "xtick.labelcolor": INK,
        "ytick.labelcolor": INK,
        "hatch.color": MUTED,
        "hatch.linewidth": 0.6,
    })


def textfarbe(hintergrund: str) -> str:
    """Weiß auf dunklen, INK auf hellen Flächen."""
    r, g, b = to_rgb(hintergrund)
    return WEISS if 0.299 * r + 0.587 * g + 0.114 * b < 0.5 else INK
