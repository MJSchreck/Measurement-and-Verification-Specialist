"""Command line for the M&V review toolkit. Run from Zone7/: python3 -I scripts/mv_toolkit/mv_check.py <command> ...

Commands:
  baseline  BASELINE.csv REPORTING.csv  [--interval monthly|daily|hourly] [--cv-max N] [--nmbe-max N]
            CSVs need columns: temperature, use (one row per interval). Prints the fitted model,
            fit statistics vs ASHRAE G14 limits, and Government-computed avoided energy.
  tieout    TABLE.csv --total "Total" [--tol 1]
  escalate  --base N --rate PCT --years N [--first-year N] [--reported 1,2,3] [--simple]
  savings   ECMS.csv   (columns: ecm, guaranteed, reported, method)
  pv        --lat --lon --tz --kw --tilt --azimuth [--weather WEATHER.csv | --clear-sky]
Add --out FILE.xlsx to any command to save the result for the review file.
"""
import argparse
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import baseline as bl  # noqa: E402
import checks  # noqa: E402


def save(out, frames):
    if out:
        with pd.ExcelWriter(out) as xw:
            for name, df in frames.items():
                df.to_excel(xw, sheet_name=name[:31], index=False)
        print(f"saved {out}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("baseline"); b.add_argument("baseline"); b.add_argument("reporting")
    b.add_argument("--interval", default="monthly", choices=["monthly", "daily", "hourly"])
    b.add_argument("--cv-max", type=float); b.add_argument("--nmbe-max", type=float)
    t = sub.add_parser("tieout"); t.add_argument("table"); t.add_argument("--total", required=True); t.add_argument("--tol", type=float, default=1.0)
    e = sub.add_parser("escalate"); e.add_argument("--base", type=float, required=True); e.add_argument("--rate", type=float, required=True)
    e.add_argument("--years", type=int, required=True); e.add_argument("--first-year", type=int, default=1)
    e.add_argument("--reported"); e.add_argument("--simple", action="store_true")
    s = sub.add_parser("savings"); s.add_argument("ecms")
    p = sub.add_parser("pv")
    for a in ("lat", "lon", "kw", "tilt", "azimuth"):
        p.add_argument(f"--{a}", type=float, required=True)
    p.add_argument("--tz", required=True); p.add_argument("--weather"); p.add_argument("--clear-sky", action="store_true")
    p.add_argument("--year", type=int, default=2025)
    for x in (b, t, e, s, p):
        x.add_argument("--out")
    a = ap.parse_args()

    if a.cmd == "baseline":
        fit = bl.fit_baseline(pd.read_csv(a.baseline), interval=a.interval, cv_max=a.cv_max, nmbe_max=a.nmbe_max)
        av = bl.avoided_energy(fit, pd.read_csv(a.reporting))
        info = {k: v for k, v in fit.__dict__.items()}
        print(json.dumps({"model": info, "avoided_energy": av}, indent=1, default=str))
        save(a.out, {"Model": pd.DataFrame([{k: str(v) for k, v in info.items()}]), "Avoided energy": pd.DataFrame([av])})
    elif a.cmd == "tieout":
        r = checks.tieout(pd.read_csv(a.table), a.total, tol=a.tol)
        print(r.to_string(index=False)); save(a.out, {"Tie-out": r})
    elif a.cmd == "escalate":
        rep = [float(x) for x in a.reported.split(",")] if a.reported else None
        r = checks.escalation(a.base, a.rate, a.years, rep, a.first_year, compound=not a.simple)
        print(r.to_string(index=False)); save(a.out, {"Escalation": r})
    elif a.cmd == "savings":
        d, summ = checks.savings_vs_guarantee(pd.read_csv(a.ecms))
        print(d.to_string(index=False)); print(json.dumps(summ, indent=1))
        save(a.out, {"By ECM": d, "Summary": pd.DataFrame([summ])})
    elif a.cmd == "pv":
        import pv
        w = None
        if a.weather:
            w = pd.read_csv(a.weather, parse_dates=[0], index_col=0)
            if w.index.tz is None:
                w.index = w.index.tz_localize(a.tz)
        r = pv.expected_ac_kwh(a.lat, a.lon, a.tz, a.kw, a.tilt, a.azimuth, a.year, w, a.clear_sky or w is None)
        print(json.dumps(r, indent=1))
        save(a.out, {"PV": pd.DataFrame([{"month": k, "kwh": v} for k, v in r["monthly_kwh"].items()])})


if __name__ == "__main__":
    main()
