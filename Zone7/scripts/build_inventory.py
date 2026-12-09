"""Mark every inventoried Drive file and Gmail thread as cited, unreadable or unread.

Input: data/inventory/<slug>.json (drive_files, gmail_threads) from the inventory agents.
"Cited" means the file or thread id appears anywhere in that contract's data/contracts or
data/log records. "Unreadable" means a Drive file over the connector's ~10 MB read cap.
Output: outputs/Zone7_Document_Inventory.xlsx and data/inventory/_unread_threads.json
(the work list for the deep-read pass).
"""
import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

ROOT = Path(__file__).resolve().parents[1]
CAP = 10 * 1024 * 1024
H, HF = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="1F3864")


def sheet(wb, name, headers, rows, widths):
    ws = wb.create_sheet(name)
    ws.append(headers)
    for c in ws[1]:
        c.font, c.fill = H, HF
    for r in rows:
        ws.append(r)
    for i, w in enumerate(widths):
        ws.column_dimensions[chr(65 + i)].width = w
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions


def main():
    inv_dir = ROOT / "data" / "inventory"
    summary, files, threads, unread = [], [], [], {}
    for f in sorted(inv_dir.glob("*.json")):
        if f.name.startswith("_"):
            continue
        inv = json.loads(f.read_text())
        slug = inv["slug"]
        known = ""
        for p in [ROOT / "data" / "contracts" / f"{slug}.json", ROOT / "data" / "log" / f"{slug}.jsonl"]:
            if p.exists():
                known += p.read_text()
        n = {"cited": 0, "unreadable": 0, "unread": 0, "unread_search": 0}
        for d in inv.get("drive_files", []):
            if "folder" in str(d.get("mimeType", "")):
                continue
            size = int(d.get("fileSize") or 0)
            st = "cited" if d.get("id") and d["id"] in known else ("unreadable (>10 MB)" if size > CAP else "unread")
            src = "folder" if str(d.get("found_by", "folder")).startswith("folder") else "search"
            key = "cited" if st == "cited" else ("unreadable" if st.startswith("unreadable") else ("unread" if src == "folder" else "unread_search"))
            n[key] += 1
            files.append([slug, st, src, d.get("title", ""), d.get("folder_path", d.get("path", "")), round(size / 1048576, 1) if size else "",
                          str(d.get("modifiedTime", ""))[:10], d.get("mimeType", ""), d.get("id", "")])
        tn = {"cited": 0, "unread": 0}
        for t in inv.get("gmail_threads", []):
            st = "cited" if t.get("id") and t["id"] in known else "unread"
            tn[st] += 1
            if st == "unread":
                unread.setdefault(slug, []).append(t)
            threads.append([slug, st, t.get("subject", ""), str(t.get("first_date", t.get("date", "")))[:10],
                            t.get("messageCount", ""), ", ".join(t.get("sender_domains", []) or []), t.get("id", "")])
        summary.append([slug, n["cited"], n["unreadable"], n["unread"], n["unread_search"], tn["cited"], tn["unread"]])
    if not summary:
        raise SystemExit("no inventory files in data/inventory")
    wb = Workbook()
    wb.remove(wb.active)
    sheet(wb, "Summary", ["Contract", "Drive files cited", "Drive files over 10 MB", "Unread, in contract folder",
                          "Unread, found by search only", "Gmail threads cited", "Gmail threads unread"], summary, [22, 12, 12, 14, 14, 12, 12])
    sheet(wb, "Drive Files", ["Contract", "Status", "Found in", "Title", "Folder", "MB", "Modified", "Type", "Drive id"],
          sorted(files, key=lambda r: (r[0], r[2], r[1], r[4], r[3])), [20, 18, 9, 60, 40, 7, 11, 28, 36])
    sheet(wb, "Gmail Threads", ["Contract", "Status", "Subject", "First date", "Messages", "Sender domains", "Thread id"],
          sorted(threads, key=lambda r: (r[0], r[1], r[3])), [20, 9, 70, 11, 9, 30, 20])
    out = ROOT / "outputs" / "Zone7_Document_Inventory.xlsx"
    wb.save(out)
    (inv_dir / "_unread_threads.json").write_text(json.dumps(unread, indent=1))
    for r in summary:
        print(f"{r[0]:20} drive cited {r[1]:4} >10MB {r[2]:4} unread-folder {r[3]:4} unread-search {r[4]:4} | gmail cited {r[5]:4} unread {r[6]:4}")
    print(f"saved {out.name}")


if __name__ == "__main__":
    main()
