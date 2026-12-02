"""
stats_utils.py

Gemeinsame Statistik-Bausteine für die Skripte 14, 16, 17, 18 und 19.
Vorher standen cliffs/bh/Bootstrap/Gruppenvergleich in jedem Skript einzeln.

Konventionen
- Gruppe "Ja" minus Gruppe "Nein" (Differenz = Ja - Nein).
- Fehlende Werte (NaN) werden vor dem Aufruf entfernt, nie mit 0 gefüllt.
- Zusammenhänge im Querschnitt, keine Ursachen. p-Werte sind nur dann
  interpretierbar, wenn die Zahl der Vergleiche mitgedacht wird (siehe bh).
"""
import numpy as np
import pandas as pd
from scipy import stats

SEED = 42
N_BOOT = 5000
MIN_GRUPPE = 3


def make_rng(seed=SEED):
    return np.random.default_rng(seed)


def cliffs_delta(a, b):
    """Cliff's Delta über die Mann-Whitney-U-Statistik (speicherschonend).

    Gleichwertig zu (#a>b - #a<b) / (n_a * n_b), Bindungen zählen halb.
    """
    a, b = np.asarray(a, float), np.asarray(b, float)
    u = stats.mannwhitneyu(a, b, alternative="two-sided").statistic
    return 2 * u / (len(a) * len(b)) - 1


def bh(p):
    """Benjamini-Hochberg-q-Werte (FDR). NaN bleibt NaN."""
    p = np.asarray(p, float)
    q = np.full(len(p), np.nan)
    ok = ~np.isnan(p)
    if not ok.any():
        return q
    pv = p[ok]
    n = len(pv)
    o = np.argsort(pv)
    korr = np.minimum.accumulate((pv[o] * n / np.arange(1, n + 1))[::-1])[::-1]
    qq = np.empty(n)
    qq[o] = korr
    q[ok] = np.minimum(qq, 1.0)
    return q


def bootstrap_diff_ci(ja, nein, rng, n_boot=N_BOOT, alpha=0.05):
    """Perzentil-Bootstrap-Intervall der Mittelwertdifferenz (Ja - Nein)."""
    ja, nein = np.asarray(ja, float), np.asarray(nein, float)
    m_ja = rng.choice(ja, size=(n_boot, len(ja))).mean(axis=1)
    m_nein = rng.choice(nein, size=(n_boot, len(nein))).mean(axis=1)
    lo, hi = np.percentile(m_ja - m_nein, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    return lo, hi


def vergleiche_gruppen(ja, nein, rng, n_boot=N_BOOT):
    """Kennzahlen für zwei Gruppen (Arrays/Series ohne NaN).

    Gibt None zurück, wenn eine Gruppe kleiner als MIN_GRUPPE ist.
    """
    ja = np.asarray(ja, float)
    nein = np.asarray(nein, float)
    if min(len(ja), len(nein)) < MIN_GRUPPE:
        return None
    lo, hi = bootstrap_diff_ci(ja, nein, rng, n_boot)
    u = stats.mannwhitneyu(ja, nein, alternative="two-sided")
    return {
        "n_ja": len(ja),
        "n_nein": len(nein),
        "mittel_ja": ja.mean(),
        "mittel_nein": nein.mean(),
        "median_ja": np.median(ja),
        "median_nein": np.median(nein),
        "diff_mittel": ja.mean() - nein.mean(),
        "diff_median": np.median(ja) - np.median(nein),
        "ci95_unten": lo,
        "ci95_oben": hi,
        "p_mannwhitney": u.pvalue,
        "cliffs_delta": 2 * u.statistic / (len(ja) * len(nein)) - 1,
    }


def robuste_ausreisser(werte, schwelle=3.5):
    """Median/MAD-Ausreißer. Gibt eine boolesche Series zurück.

    Ist die MAD 0 (mehr als die Hälfte der Werte identisch), ist das robuste
    z nicht definiert: dann wird kein Kreis als Ausreißer markiert.
    """
    v = pd.Series(werte)
    med = v.median()
    mad = (v - med).abs().median()
    if not np.isfinite(mad) or mad == 0:
        print("HINWEIS: MAD = 0, Ausreißer-Erkennung übersprungen.")
        return pd.Series(False, index=v.index)
    return ((v - med).abs() / (1.4826 * mad)) > schwelle


def ols_hc3(y, X, namen):
    """OLS mit heteroskedastie-robusten Standardfehlern (HC3).

    y: Zielgröße, X: Matrix OHNE Konstante (Spalten in der Reihenfolge von
    `namen`), die Konstante wird ergänzt. Zeilen mit NaN werden entfernt.
    """
    y = np.asarray(y, float)
    X = np.asarray(X, float).reshape(len(y), -1)
    ok = ~(np.isnan(y) | np.isnan(X).any(axis=1))
    y, X = y[ok], X[ok]
    n = len(y)
    A = np.column_stack([np.ones(n), X])
    k = A.shape[1]
    if n <= k:
        raise ValueError(f"Zu wenige Beobachtungen (n={n}) für {k} Parameter")
    if np.linalg.matrix_rank(A) < k:
        raise ValueError("Designmatrix nicht vollraengig (Kollinearitaet).")
    xtx_inv = np.linalg.inv(A.T @ A)
    beta = xtx_inv @ A.T @ y
    resid = y - A @ beta
    h = np.einsum("ij,jk,ik->i", A, xtx_inv, A)
    denom = np.clip(1.0 - h, 1e-8, None) ** 2
    meat = A.T @ (A * (resid ** 2 / denom)[:, None])
    cov = xtx_inv @ meat @ xtx_inv
    se = np.sqrt(np.diag(cov))
    t = beta / se
    df_res = n - k
    p = 2 * stats.t.sf(np.abs(t), df_res)
    tkrit = stats.t.ppf(0.975, df_res)
    return pd.DataFrame({
        "term": ["Konstante"] + list(namen),
        "koeff": beta, "se_hc3": se, "t": t, "p": p,
        "ci95_unten": beta - tkrit * se, "ci95_oben": beta + tkrit * se,
        "n": n,
    })


def sicherer_quotient(zaehler, nenner):
    """zaehler / nenner, NaN statt inf/Fehler bei nenner <= 0 oder NaN."""
    z = np.asarray(zaehler, float)
    n = np.asarray(nenner, float)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where((n > 0) & np.isfinite(z) & np.isfinite(n), z / n, np.nan)