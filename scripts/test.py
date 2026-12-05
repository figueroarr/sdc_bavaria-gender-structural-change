"""
test.py

Eigenständiges Test-Skript für die vier Sankey-/Alluvial-Diagramme
im Swiss-Editorial-Stil (feministisches Violett + Off-White + Anthrazit).
Schreibt NUR eine Vorschau unter `scripts/preview_sankey_vier_themen.png`
und verändert oder löscht keine bestehenden Dateien in `figures/`.
"""
import matplotlib.patches as mpatches
import matplotlib.path as mpath
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from config import PROCESSED_DIR

# Pfade (schreibt NUR eine Vorschau in scripts/, fasst figures/ nicht an)
MASTER_FILE = PROCESSED_DIR / "inkar_bayern_2023_master_final.csv"
GAPS_2023_FILE = PROCESSED_DIR / "analyse_gaps_kreise.csv"
GAPS_ZR_FILE = PROCESSED_DIR / "gaps_zeitreihe_kreise.csv"
SW_FILE = PROCESSED_DIR / "strukturwandel_2013_2023.csv"
DL_FILE = PROCESSED_DIR / "analyse_datenluecken.csv"
ZWILLING_FILE = PROCESSED_DIR / "zwillingstest_paare.csv"
OUT_PREVIEW = PROCESSED_DIR.parents[1] / "scripts" / "preview_sankey_vier_themen.png"

# Farbschema (Feministisches Violett + Off-White + Anthrazit)
PURPLE_DARK = "#641a7b"
PURPLE_MID = "#9d7bb0"
PURPLE_LIGHT = "#dfd2e8"
PAPER_WHITE = "#f6f5f8"
INK_DARK = "#18181b"
GREY_MID = "#71717a"

plt.rcParams.update({
    "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"],
    "axes.titlesize": 11.5,
    "axes.titleweight": "bold",
})


def zeichne_ribbon(ax, x0, x1, y0_bot, y0_top, y1_bot, y1_top, color, alpha=0.80):
    """Zeichnet ein weich geschwungenes Bézier-Flussband zwischen links und rechts."""
    xm = (x0 + x1) / 2.0
    Path = mpath.Path
    verts = [
        (x0, y0_bot),
        (xm, y0_bot),
        (xm, y1_bot),
        (x1, y1_bot),
        (x1, y1_top),
        (xm, y1_top),
        (xm, y0_top),
        (x0, y0_top),
        (x0, y0_bot),
    ]
    codes = [
        Path.MOVETO,
        Path.CURVE4,
        Path.CURVE4,
        Path.CURVE4,
        Path.LINETO,
        Path.CURVE4,
        Path.CURVE4,
        Path.CURVE4,
        Path.CLOSEPOLY,
    ]
    patch = mpatches.PathPatch(
        Path(verts, codes),
        facecolor=color,
        edgecolor="none",
        alpha=alpha,
        zorder=2,
    )
    ax.add_patch(patch)


def zeichne_sankey(ax, left_nodes, right_nodes, flows, title, subtitle, left_header="", right_header=""):
    """
    Zeichnet ein komplettes 2-spaltiges Sankey-/Alluvial-Diagramm.
    left_nodes:  Liste von (label, value, color)
    right_nodes: Liste von (label, value, color)
    flows:       Liste von (left_idx, right_idx, value, color, alpha)
    """
    x0, x1 = 0.29, 0.71
    bar_w = 0.030
    gap = 0.038

    def layout_nodes(nodes):
        total = max(sum(v for _, v, _ in nodes), 1e-6)
        avail = 1.0 - gap * max(len(nodes) - 1, 0)
        scale = avail / total
        pos = []
        y = 1.0
        for label, val, col in nodes:
            h = max(val * scale, 0.012)
            pos.append({"label": label, "val": val, "col": col, "y_top": y, "y_bot": y - h, "scale": scale})
            y -= h + gap
        return pos

    l_pos = layout_nodes(left_nodes)
    r_pos = layout_nodes(right_nodes)
    l_cursor = [p["y_top"] for p in l_pos]
    r_cursor = [p["y_top"] for p in r_pos]

    for li, ri, fval, fcol, falpha in flows:
        if fval <= 0:
            continue
        lh = fval * l_pos[li]["scale"]
        rh = fval * r_pos[ri]["scale"]
        y0_top = l_cursor[li]
        y0_bot = y0_top - lh
        y1_top = r_cursor[ri]
        y1_bot = y1_top - rh

        zeichne_ribbon(ax, x0 + bar_w, x1, y0_bot, y0_top, y1_bot, y1_top, color=fcol, alpha=falpha)
        l_cursor[li] = y0_bot
        r_cursor[ri] = y1_bot

    for p in l_pos:
        ax.add_patch(
            mpatches.Rectangle(
                (x0, p["y_bot"]), bar_w, p["y_top"] - p["y_bot"],
                facecolor=p["col"], edgecolor=INK_DARK, linewidth=1.2, zorder=4
            )
        )
        ymid = (p["y_top"] + p["y_bot"]) / 2.0
        ax.text(x0 - 0.018, ymid, p["label"], ha="right", va="center", fontsize=8.4, fontweight="bold", color=INK_DARK)

    for p in r_pos:
        ax.add_patch(
            mpatches.Rectangle(
                (x1, p["y_bot"]), bar_w, p["y_top"] - p["y_bot"],
                facecolor=p["col"], edgecolor=INK_DARK, linewidth=1.2, zorder=4
            )
        )
        ymid = (p["y_top"] + p["y_bot"]) / 2.0
        ax.text(x1 + bar_w + 0.018, ymid, p["label"], ha="left", va="center", fontsize=8.4, fontweight="bold", color=INK_DARK)

    if left_header:
        ax.text(x0 + bar_w, 1.03, left_header, ha="right", va="bottom", fontsize=8.0, fontweight="bold", color=GREY_MID)
    if right_header:
        ax.text(x1, 1.03, right_header, ha="left", va="bottom", fontsize=8.0, fontweight="bold", color=GREY_MID)

    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(-0.04, 1.12)
    ax.axis("off")
    ax.set_title(f"{title}\n", loc="left", fontsize=11.0, fontweight="bold", color=INK_DARK)
    ax.text(0.0, 1.01, subtitle, transform=ax.transAxes, fontsize=8.2, color="#52505a")