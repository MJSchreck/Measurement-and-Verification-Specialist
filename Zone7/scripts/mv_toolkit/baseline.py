"""Independent baseline check: change-point regression of energy use on outdoor temperature.

Fits the standard ASHRAE Guideline 14 / CalTRACK model shapes and keeps the best by adjusted R2:
  2P  use = b0 + b1*T
  3PH use = b0 + bh*max(Tbh - T, 0)                      (heating)
  3PC use = b0 + bc*max(T - Tbc, 0)                      (cooling)
  5P  use = b0 + bh*max(Tbh - T, 0) + bc*max(T - Tbc, 0)  (heating and cooling, Tbh <= Tbc)
Balance points are found by grid search. Every coefficient and fit statistic is returned, so the
COR can show exactly how the Government number was computed.

Goodness-of-fit limits default to the commonly cited ASHRAE Guideline 14 calibration criteria
(monthly: NMBE within 5%, CV(RMSE) at most 15%; daily/hourly: NMBE within 10%, CV(RMSE) at most 30%).
The site-specific M&V plan governs: pass its own limits with --cv-max / --nmbe-max when it sets them.
"""
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
import statsmodels.api as sm

LIMITS = {"monthly": (15.0, 5.0), "daily": (30.0, 10.0), "hourly": (30.0, 10.0)}


@dataclass
class Fit:
    shape: str
    params: dict
    balance_heat: float | None
    balance_cool: float | None
    n: int
    r2: float
    adj_r2: float
    cv_rmse_pct: float
    nmbe_pct: float
    passes: bool
    limits: tuple
    notes: list = field(default_factory=list)


def _design(T, shape, th=None, tc=None):
    cols = {"const": np.ones_like(T)}
    if shape == "2P":
        cols["temp"] = T
    if shape in ("3PH", "5P"):
        cols["hdd"] = np.clip(th - T, 0, None)
    if shape in ("3PC", "5P"):
        cols["cdd"] = np.clip(T - tc, 0, None)
    return pd.DataFrame(cols)


def _metrics(y, yhat, k):
    n = len(y)
    resid = y - yhat
    dof = max(n - k, 1)
    cv = 100 * np.sqrt((resid ** 2).sum() / dof) / y.mean()
    nmbe = 100 * resid.sum() / (dof * y.mean())
    return cv, nmbe


def fit_baseline(df, temp_col="temperature", use_col="use", interval="monthly", cv_max=None, nmbe_max=None, step=1.0):
    """df: one row per interval with outdoor temperature and energy use. Returns the best Fit."""
    d = df[[temp_col, use_col]].dropna()
    T, y = d[temp_col].to_numpy(float), d[use_col].to_numpy(float)
    lo, hi = np.percentile(T, 10), np.percentile(T, 90)
    grid = np.arange(np.floor(lo), np.ceil(hi) + step, step)
    cands = [("2P", None, None)]
    cands += [("3PH", th, None) for th in grid]
    cands += [("3PC", None, tc) for tc in grid]
    cands += [("5P", th, tc) for th in grid for tc in grid if tc >= th]
    best = None
    for shape, th, tc in cands:
        X = _design(T, shape, th, tc)
        if (X.drop(columns="const").sum() == 0).any():
            continue
        m = sm.OLS(y, X).fit()
        slopes_ok = all(m.params.get(c, 0) >= 0 for c in ("hdd", "cdd"))
        if not slopes_ok:
            continue
        if best is None or m.rsquared_adj > best[0].rsquared_adj:
            best = (m, shape, th, tc)
    if best is None:
        raise ValueError("no physically valid model fit (heating and cooling slopes must be non-negative)")
    m, shape, th, tc = best
    yhat = m.fittedvalues.to_numpy()
    cv, nmbe = _metrics(y, yhat, len(m.params))
    lim_cv, lim_nmbe = LIMITS[interval]
    lim = (cv_max if cv_max is not None else lim_cv, nmbe_max if nmbe_max is not None else lim_nmbe)
    notes = []
    if len(y) < {"monthly": 12, "daily": 300, "hourly": 7000}[interval]:
        notes.append(f"short baseline: {len(y)} {interval} points (typically a full year is expected)")
    for c in ("hdd", "cdd", "temp"):
        if c in m.pvalues and m.pvalues[c] > 0.1:
            notes.append(f"{c} slope not significant (p={m.pvalues[c]:.2f})")
    return Fit(shape, {k: float(v) for k, v in m.params.items()}, th, tc, len(y), float(m.rsquared), float(m.rsquared_adj),
               float(cv), float(nmbe), abs(nmbe) <= lim[1] and cv <= lim[0], lim, notes)


def predict(fit: Fit, T):
    X = _design(np.asarray(T, float), fit.shape, fit.balance_heat, fit.balance_cool)
    return sum(fit.params[c] * X[c] for c in X.columns).to_numpy()


def avoided_energy(fit: Fit, reporting, temp_col="temperature", use_col="use"):
    """Adjusted baseline (baseline model at reporting-period weather) minus metered reporting use."""
    r = reporting[[temp_col, use_col]].dropna()
    adj = predict(fit, r[temp_col])
    saved = adj - r[use_col].to_numpy(float)
    return {"adjusted_baseline": float(adj.sum()), "reporting_use": float(r[use_col].sum()),
            "avoided": float(saved.sum()), "avoided_pct": float(100 * saved.sum() / adj.sum()), "n": len(r)}
