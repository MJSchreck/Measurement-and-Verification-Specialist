"""Arithmetic checks for ESCO M&V reports: table tie-outs, escalation, and savings vs guarantee.

Inputs are small CSVs typed or exported from the report's tables. Every check returns rows a
COR can paste into a review: what the report says, what the recomputation gives, the difference.
"""
import pandas as pd


def tieout(df, total_label, label_col=None, value_cols=None, tol=1.0):
    """Check that the rows above a total row sum to it, for each numeric column.

    df: the table as typed from the report. total_label: text in label_col identifying the total row.
    tol: allowed rounding difference in the table's units (default $1).
    """
    label_col = label_col or df.columns[0]
    value_cols = value_cols or [c for c in df.columns if c != label_col and pd.api.types.is_numeric_dtype(df[c])]
    is_total = df[label_col].astype(str).str.strip().str.lower() == str(total_label).strip().lower()
    if not is_total.any():
        raise ValueError(f"total row '{total_label}' not found in column '{label_col}'")
    body, total = df[~is_total], df[is_total].iloc[0]
    out = []
    for c in value_cols:
        s = float(body[c].sum())
        stated = float(total[c])
        out.append({"column": c, "sum_of_rows": s, "stated_total": stated, "difference": s - stated,
                    "ties": abs(s - stated) <= tol})
    return pd.DataFrame(out)


def escalation(base, rate_pct, years, reported=None, first_year=1, compound=True, tol=1.0):
    """Recompute an escalated series. base applies to first_year; rate_pct per year.

    reported: optional list of the report's values for the same years, for comparison.
    State in the review which year the base applies to: Term N vs Year Ending offsets are a common trap.
    """
    rows = []
    for i, yr in enumerate(range(first_year, first_year + years)):
        v = base * (1 + rate_pct / 100) ** i if compound else base * (1 + rate_pct / 100 * i)
        row = {"year": yr, "recomputed": round(v, 2)}
        if reported is not None and i < len(reported):
            row["reported"] = float(reported[i])
            row["difference"] = round(float(reported[i]) - v, 2)
            row["matches"] = abs(row["difference"]) <= tol
        rows.append(row)
    return pd.DataFrame(rows)


def savings_vs_guarantee(df, ecm_col="ecm", guaranteed_col="guaranteed", reported_col="reported", method_col="method"):
    """Per-ECM reported vs guaranteed savings, with the stipulated share.

    method_col values: 'measured' or 'stipulated' (or Option A/B/C/D; Option A counts as stipulated for the
    estimated parameters, so label it 'stipulated' when the claimed value rests on an estimate).
    """
    d = df.copy()
    d["variance"] = d[reported_col] - d[guaranteed_col]
    d["variance_pct"] = 100 * d["variance"] / d[guaranteed_col]
    tot_rep, tot_g = d[reported_col].sum(), d[guaranteed_col].sum()
    stip = d.loc[d[method_col].astype(str).str.lower().str.contains("stip"), reported_col].sum() if method_col in d else float("nan")
    summary = {"total_guaranteed": float(tot_g), "total_reported": float(tot_rep), "total_variance": float(tot_rep - tot_g),
               "stipulated_share_pct": float(100 * stip / tot_rep) if tot_rep else float("nan"),
               "ecms_below_guarantee": d.loc[d["variance"] < 0, ecm_col].tolist()}
    return d, summary
