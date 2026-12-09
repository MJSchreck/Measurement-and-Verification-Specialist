# M&V review toolkit

These are independent Government checks on ESCO M&V reports. Each one shows its math, so it can be defended in a COR review. The site-specific M&V plan and the contract govern. These tools test the ESCO's numbers; they do not decide compliance.

Run from `Zone7/`: `python3 -I scripts/mv_toolkit/mv_check.py <command> ... [--out review.xlsx]`

| Command | What it checks | Input |
|---|---|---|
| `baseline` | Fits a change-point regression of use on outdoor temperature (2P, 3P heating, 3P cooling, 5P). Reports the fit statistics (R2, CV(RMSE), NMBE) against ASHRAE Guideline 14 limits, then computes Government avoided energy for the reporting period. | Two CSVs with `temperature` and `use` columns, one for baseline and one for reporting |
| `tieout` | Checks that table rows sum to the stated total, column by column. | The report table typed to CSV |
| `escalate` | Recomputes an escalated series (compound or simple) and compares it with the reported values. | Base, rate and years, plus `--reported` values |
| `savings` | Compares reported to guaranteed savings by ECM, lists ECMs below their guarantee, and gives the stipulated share. | CSV with `ecm`, `guaranteed`, `reported`, `method` |
| `pv` | Gives expected PV production (pvlib, PVWatts). With no weather file it uses clear-sky conditions, which is an upper bound only. | Site, kW, tilt and azimuth, plus a weather CSV if you have one |

## Notes
- **Fit limits:** the default limits are the commonly cited ASHRAE Guideline 14 calibration criteria:
  - monthly: NMBE within 5%, CV(RMSE) at most 15%;
  - daily or hourly: NMBE within 10%, CV(RMSE) at most 30%.

  If the M&V plan sets its own limits, pass them with `--cv-max` and `--nmbe-max`.
- **Term N vs Year Ending:** for escalation, state which year the base value applies to. The Term N versus Year Ending offset is a common trap.
- **Weather data:** NOAA and PVGIS are not reachable from this session's network, so weather has to come from a file you provide (an NSRDB TMY, NOAA daily summaries, or site data). If those hosts are allowed later, the toolkit can fetch weather automatically.
- **Why not OpenEEmeter:** eemeter 4.1.1 is not compatible with pandas 3 or numpy 2. The `baseline` command implements the same change-point approach with statsmodels.
- **Tests:** `python3 -I scripts/mv_toolkit/tests/test_toolkit.py` runs the tests on synthetic data with known answers.
- **Setup:** install with `pip install -r scripts/mv_toolkit/requirements.txt`. A fresh container needs this again.
