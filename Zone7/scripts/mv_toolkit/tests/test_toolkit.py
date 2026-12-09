"""Synthetic checks that the toolkit recovers known answers. Run: python3 -I scripts/mv_toolkit/tests/test_toolkit.py"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import baseline as bl  # noqa: E402
import checks  # noqa: E402


def months(seed, factor=1.0):
    rng = np.random.default_rng(seed)
    T = 60 + 25 * np.sin((np.arange(24) % 12 - 3) / 12 * 2 * np.pi)
    use = factor * (50000 + 900 * np.clip(T - 65, 0, None) + 700 * np.clip(55 - T, 0, None)) + rng.normal(0, 600, 24)
    return pd.DataFrame({"temperature": T, "use": use})


def test_baseline_recovers_5p_and_savings():
    base, rep = months(1), months(2, factor=0.85)
    fit = bl.fit_baseline(base)
    assert fit.shape == "5P", fit.shape
    assert abs(fit.balance_heat - 55) <= 2 and abs(fit.balance_cool - 65) <= 2, (fit.balance_heat, fit.balance_cool)
    assert fit.passes and fit.cv_rmse_pct < 5, fit
    av = bl.avoided_energy(fit, rep)
    assert 13 < av["avoided_pct"] < 17, av


def test_tieout_flags_bad_total():
    df = pd.DataFrame({"row": ["a", "b", "Total"], "usd": [100.0, 250.0, 360.0]})
    r = checks.tieout(df, "Total")
    assert not r.loc[0, "ties"] and r.loc[0, "difference"] == -10.0


def test_escalation_compound():
    r = checks.escalation(1000, 3.0, 3, reported=[1000, 1030, 1061])
    assert list(r["recomputed"]) == [1000.0, 1030.0, 1060.9]
    assert r["matches"].all()


def test_savings_summary():
    df = pd.DataFrame({"ecm": ["1.1", "2.0"], "guaranteed": [100.0, 50.0], "reported": [80.0, 60.0],
                       "method": ["stipulated", "measured"]})
    d, s = checks.savings_vs_guarantee(df)
    assert s["total_variance"] == -10.0 and round(s["stipulated_share_pct"], 1) == 57.1 and s["ecms_below_guarantee"] == ["1.1"]


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f(); print("PASS", name)
