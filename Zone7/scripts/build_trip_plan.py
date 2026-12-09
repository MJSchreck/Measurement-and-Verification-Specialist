"""Rebuild outputs/Zone7_FY27_Trip_Plan.xlsx from data/planning/trip_scores.json.

The scores (value, risk, curable witnessing gap, timing urgency; 1-5 each) are judgment calls.
Edit them in data/planning/trip_scores.json, never in the xlsx. Score, rank and tier are Excel formulas.
"""
import json
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "planning" / "trip_scores.json"
OUT = ROOT / "outputs" / "Zone7_FY27_Trip_Plan.xlsx"
H, HF = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="1F3864")

CHECKLIST = [
    ("Before: scope", "Read the site-specific M&V plan, financial schedules, mods that touch ECM performance, the post-installation report and the latest annual report", "3.2"),
    ("Before: notice", "Contractor gives 2-week and/or 4-week notice; ask for the list of equipment and areas needing access this year (rotating samples change yearly)", "3.2, 4.3"),
    ("Before: forms", "Have witnessing forms ready for each ECM (Appendix A) or building (Appendix B), plus agency requirements", "3.2, App A/B"),
    ("Before: kickoff", "Meet COR, witness(es) and contractor on schedule, access, data and what counts as meeting the contract", "3.2"),
    ("Before: records", "Give the contractor utility bills, O&M records, EMCS trends and occupancy changes in advance where permitted; clear cyber requirements", "3.2, 6.4"),
    ("On site: observe", "Escort the contractor, observe tests, note instrument model and calibration (certificates go in the report), record anomalies", "3.3"),
    ("On site: verify", "Check billing data, independent variables and regression for bill analysis; model inputs and results for simulation", "3.3"),
    ("On site: sign", "Name, title and signature for Government and contractor on each form; record equipment found inoperable or unavailable", "3.3"),
    ("Virtual (if needed)", "Document equipment, location (with floor plan), tools, calibration certificate, time-stamped photos or video, witness name and title; COR formally approves", "3.4"),
    ("After", "Follow up on contractor requests; review the report against witnessed data; written comments within 20 days of receipt or the TO schedule; file forms with the report", "3.5"),
    ("Level 3 qualification", "CEM, CMVP, CBCP, PMVA or PE; 5+ years in analysis, design, commissioning or M&V; experience with the technology", "5.2"),
    ("Level 2 qualification", "3-5 years operating or maintaining the systems; working knowledge of the instrumentation; knows the site and project", "5.2"),
    ("Level 1 qualification", "2+ years in operation, maintenance or engineering of the equipment; completed required safety training", "5.2"),
]


def fmt(ws, widths):
    for c in ws[1]:
        c.font, c.fill, c.alignment = H, HF, Alignment(wrap_text=True, vertical="center")
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    for r in ws.iter_rows(min_row=2):
        for c in r:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "A2"


def main():
    if not SRC.exists():
        sys.exit(f"missing {SRC}: pull data/ from Drive first.")
    d = json.loads(SRC.read_text())
    wb = Workbook()
    ws = wb.active
    ws.title = "FY27 Trip Plan"
    ws.append(["Contract", "PIID", "Annual $ at stake", "Value (1-5)", "Risk (1-5)", "Curable witnessing gap (1-5)",
               "Timing urgency (1-5)", "Score", "Rank", "Tier", "FY27 mode", "Trip", "Provisional window",
               "Hard dates / drivers", "Witnessing focus (guide level)", "Why it scores this way"])
    rows = d["contracts"]
    n = len(rows) + 1
    for i, r in enumerate(rows, 2):
        ws.append([r["contract"], r["piid"], r["at_stake"], r["value"], r["risk"], r["gap"], r["urgency"],
                   f"=SUM(D{i}:G{i})", f"=RANK(H{i},H$2:H${n})",
                   f'=IF(H{i}>=15,"A - go",IF(H{i}>=11,"B - go if budget allows","C - no trip"))',
                   r["mode"], r["trip"], r["window"], r["drivers"], r["focus"], r["why"]])
    ws.append([])
    ws.append([f"Scoring inputs as of {d.get('as_of', '?')}. Edit data/planning/trip_scores.json and rebuild."])
    fmt(ws, [28, 20, 26, 8, 8, 10, 9, 8, 6, 16, 30, 14, 22, 50, 50, 70])
    t = wb.create_sheet("Trips")
    t.append(["Trip", "Sites", "Provisional window", "Why this window", "Who should witness (guide)",
              "Pre-trip steps (guide sec 3.2)", "Open risk"])
    for r in d["trips"]:
        t.append([r["trip"], r["sites"], r["window"], r["why"], r["who"], r["prep"], r["risk"]])
    if d.get("crunch_note"):
        t.append([])
        t.append([d["crunch_note"]])
    fmt(t, [16, 40, 26, 38, 40, 60, 38])
    c = wb.create_sheet("Witnessing Checklist")
    c.append(["Step", "What to do", "FEMP guide (Oct 2026) section"])
    for r in CHECKLIST:
        c.append(list(r))
    fmt(c, [22, 110, 14])
    a = wb.create_sheet("Assumptions & Gaps")
    a.append(["Item"])
    for line in d.get("assumptions", []):
        a.append([line])
    fmt(a, [160])
    OUT.parent.mkdir(exist_ok=True)
    wb.save(OUT)
    print(f"saved {OUT.name}: {len(rows)} contracts, {len(d['trips'])} trips")


if __name__ == "__main__":
    main()
