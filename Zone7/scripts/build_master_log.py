"""Rebuild outputs/Zone7_Master_Contract_Log.xlsx from data/. Do not hand-edit the output."""
import datetime
import json
import re
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "Zone7_Master_Contract_Log.xlsx"
TODAY = datetime.date.today().isoformat()
LEAK = re.compile(r"settlement range|per CO reading|draft settlement memo|stipulated-savings exposure", re.I)


def load():
    data = {}
    for f in sorted((ROOT / "data" / "contracts").glob("*.json")):
        rec = json.loads(f.read_text())
        log = ROOT / "data" / "log" / f"{rec['slug']}.jsonl"
        rec["events"] = [json.loads(l) for l in log.read_text().splitlines() if l.strip()] if log.exists() else []
        data[rec["slug"]] = rec
    if not data:
        sys.exit("data/contracts is empty: pull data/ from Drive first (scripts/save_to_drive.md).")
    svr = ROOT / "data" / "log" / "sheet_vs_records.json"
    stale = json.loads(svr.read_text()) if svr.exists() else []
    return data, stale


def s(v):
    if v is None:
        return ""
    if isinstance(v, list):
        return "\n".join(s(x) if not isinstance(x, dict) else "; ".join(f"{k}: {s(y)}" for k, y in x.items() if y not in (None, "", [])) for x in v)
    if isinstance(v, dict):
        return "; ".join(f"{k}: {s(y)}" for k, y in v.items())
    return str(v)


def num(v):
    try:
        return float(v) if v not in (None, "") else None
    except (TypeError, ValueError):
        return None


H = Font(bold=True, color="FFFFFF")
HF = PatternFill("solid", fgColor="1F3864")


def sheet(wb, name, headers, rows, widths):
    ws = wb.create_sheet(name)
    ws.append(headers)
    for c in ws[1]:
        c.font, c.fill, c.alignment = H, HF, Alignment(wrap_text=True, vertical="center")
    for r in rows:
        ws.append(r)
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    return ws


def main():
    data, stale = load()
    name = {k: (d["profile"].get("project") or k) for k, d in data.items()}
    as_of = max(d.get("as_of", "") for d in data.values())
    wb = Workbook()
    ws = wb.active
    ws.title = "README"
    for line in [
        f"ZONE 7 MASTER CONTRACT LOG - built {TODAY} for Matthew Schreck (COR); data as of {as_of}",
        "",
        "Generated from data/ by scripts/build_master_log.py. Do not hand-edit; change data/ and rebuild.",
        "",
        "HOW TO STUDY IT: 1) Dashboard: one row per contract, status and coverage. 2) Findings Register: P0 first. "
        "3) Open Items: what is owed, by whom, by when. 4) Master Timeline: every dated event, filterable. "
        "5) Lead Checks: earlier claims confirmed or corrected. 6) Sheet vs Records: where the old master sheet was wrong. "
        "7) Contract Profiles, Key People, Document Gaps: reference.",
        "",
        "READ THIS BEFORE RELYING ON IT:",
        "- Every figure is the research pass's reading of a cited source. Verified=NO rows rest on secondary sources. All figures: COR review required.",
        "- Coverage is uneven; the Dashboard rates each contract Good / Moderate / Thin from what could not be read.",
        "- Gmail history mostly starts ~2025; earlier events rely on Drive documents and file indexes.",
        "- Gmail attachments, files over 10 MB and scanned PDFs could not be read; see Document Gaps.",
        "- Dates after the build date are scheduled items (Status = Scheduled).",
        "- Privileged attorney-client content is excluded; only the existence of such threads is logged.",
        "- Contract language governs over FEMP/IPMVP guidance. This log makes no legal conclusions.",
        "- Sensitive: contract financials and named personnel. Do not share outside GSA or commit to git.",
    ]:
        ws.append([line])
    ws.column_dimensions["A"].width = 150
    for r in ws.iter_rows():
        for c in r:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    ws["A1"].font = Font(bold=True, size=14)

    rows = []
    for slug, d in data.items():
        for e in d["events"]:
            dt = str(e.get("date") or "")
            rows.append([dt, "Scheduled" if dt[:10] > TODAY else "Past", name[slug], d["profile"].get("piid", ""),
                         e.get("category", ""), e.get("py", ""), e.get("title", ""), e.get("summary", ""),
                         num(e.get("amount_usd")), e.get("significance", ""),
                         "Yes" if e.get("verified", True) else "NO", e.get("source", ""), str(e.get("pass", ""))])
    rows.sort(key=lambda r: (r[0], r[2]))
    t = sheet(wb, "Master Timeline", ["Date", "Status", "Contract", "PIID", "Category", "PY", "Event", "Summary",
                                      "Amount (USD)", "Significance", "Verified", "Source", "Pass"],
              rows, [12, 10, 24, 20, 18, 8, 44, 70, 15, 11, 9, 60, 12])
    for row in t.iter_rows(min_row=2, min_col=9, max_col=9):
        for c in row:
            c.number_format = "$#,##0.00"

    pr = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}
    rows = [[f.get("priority", ""), name[slug], d["profile"].get("piid", ""), f.get("finding", ""), f.get("evidence", ""),
             f.get("source", ""), str(f.get("pass", ""))] for slug, d in data.items() for f in d["findings"]]
    rows.sort(key=lambda r: (pr.get(r[0], 9), r[1]))
    sheet(wb, "Findings Register", ["Priority", "Contract", "PIID", "Finding", "Evidence", "Source", "Pass"],
          rows, [9, 24, 20, 60, 80, 55, 12])

    rows = [[str(o.get("due") or ""), name[slug], o.get("item", ""), o.get("owner", ""), o.get("source", ""),
             str(o.get("pass", ""))] for slug, d in data.items() for o in d["open_items"]]
    rows.sort(key=lambda r: (r[0] == "", r[0]))
    sheet(wb, "Open Items", ["Due", "Contract", "Item", "Owner", "Source", "Pass"], rows, [14, 24, 80, 22, 55, 12])

    rows = []
    for slug, d in data.items():
        p, ev = d["profile"], d["events"]
        past = [str(e["date"]) for e in ev if e.get("date") and str(e["date"])[:10] <= TODAY]
        rows.append([name[slug], p.get("piid", ""), p.get("esco", ""), p.get("type", ""), s(p.get("prior_piids")),
                     p.get("award_date", ""), p.get("current_py", ""), p.get("current_status", ""),
                     p.get("financial_position", ""), len(ev), min(past) if past else "", max(past) if past else "",
                     sum(1 for f in d["findings"] if f.get("priority") == "P0"), len(d["findings"]), len(d["open_items"]),
                     sum(1 for e in ev if not e.get("verified", True)), d["coverage"].get("rating", ""),
                     d["coverage"].get("notes", ""), d.get("as_of", "")])
    sheet(wb, "Dashboard", ["Contract", "PIID", "ESCO", "Type", "Prior PIIDs", "Award date", "Current PY", "Current status",
                            "Financial position", "Events", "First record", "Last record", "P0", "Findings", "Open items",
                            "Unverified events", "Coverage", "Coverage notes", "Data as of"],
          rows, [26, 20, 18, 8, 24, 12, 12, 60, 60, 8, 12, 12, 5, 9, 9, 10, 10, 60, 11])

    rows = [[name[slug], c.get("status", ""), c.get("lead", ""), c.get("detail", ""), c.get("source", "")]
            for slug, d in data.items() for c in d.get("lead_checks", [])]
    rows.sort(key=lambda r: ({"corrected": 0, "not_found": 1, "confirmed": 2}.get(r[1], 3), r[0]))
    sheet(wb, "Lead Checks", ["Contract", "Status", "Earlier claim", "What the sources show", "Source"],
          rows, [24, 12, 60, 70, 55])

    rows = [[name[slug], d["profile"].get("piid", ""), d["profile"].get("esco", ""), d["profile"].get("site_region", ""),
             d["profile"].get("co", ""), d["profile"].get("term_years", ""), d["profile"].get("phases", ""),
             d["profile"].get("performance_period_start", ""), d["profile"].get("drive_folder_id", ""),
             d["profile"].get("guarantee_basis_summary", ""), d["profile"].get("payment_schedule_summary", ""),
             s(d["profile"].get("key_risks"))] for slug, d in data.items()]
    sheet(wb, "Contract Profiles", ["Contract", "PIID", "ESCO", "Site/Region", "CO", "Term (yrs)", "Phases",
                                    "Perf. period start", "Drive folder id", "Guarantee basis", "Payment schedule", "Key risks"],
          rows, [26, 20, 18, 16, 18, 8, 20, 14, 36, 70, 70, 80])

    rows = sorted([[name[slug], k.get("name", ""), k.get("role", ""), k.get("org", "")]
                   for slug, d in data.items() for k in d["profile"].get("key_people", []) if isinstance(k, dict)],
                  key=lambda r: (r[1], r[0]))
    sheet(wb, "Key People", ["Contract", "Name", "Role", "Org"], rows, [26, 28, 40, 28])

    rows = [[name[slug], s(g), "Open"] for slug, d in data.items() for g in d["document_gaps"].get("open", [])]
    rows += [[name[slug], s(g), "Closed"] for slug, d in data.items() for g in d["document_gaps"].get("closed", [])]
    sheet(wb, "Document Gaps", ["Contract", "Gap", "Status"], rows, [26, 130, 12])

    rows = [[name.get(x["contract_slug"], x["contract_slug"]), x["master_sheet_or_breakout_says"], x["records_show"],
             x.get("as_of", "")] for x in stale]
    sheet(wb, "Sheet vs Records", ["Contract", "Master sheet / July breakout says", "Records show", "As of"],
          rows, [26, 70, 80, 11])

    text = " ".join(str(c) for w in wb for r in w.iter_rows(values_only=True) for c in r if c)
    if LEAK.search(text):
        sys.exit("PRIVILEGE LEAK CHECK FAILED: privileged wording found in output; fix data/ before saving.")
    OUT.parent.mkdir(exist_ok=True)
    wb.save(OUT)
    print(f"saved {OUT.name}: {sum(len(d['events']) for d in data.values())} events, {len(data)} contracts")


if __name__ == "__main__":
    main()
