"""Rebuild outputs/Zone7_COR_Dashboard.html (checklist board) from data/. Do not hand-edit the output."""
import datetime
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "Zone7_COR_Dashboard.html"
# Owner counts as "mine" when the FIRST-named owner is Matt / Schreck / the COR.
MINE = re.compile(r"^\W*(matt(hew)?\b|schreck|cor\b|m\.\s*schreck|me\b)", re.I)


def iso(s):
    s = s or ""
    m = re.search(r"(20\d\d)-(\d\d)-(\d\d)", s)
    if m:
        try:
            return datetime.date(*map(int, m.groups())).isoformat()
        except ValueError:
            pass
    m = re.search(r"\b(\d{1,2})/(\d{1,2})/(20\d\d)", s)
    if m:
        try:
            return datetime.date(int(m.group(3)), int(m.group(1)), int(m.group(2))).isoformat()
        except ValueError:
            pass
    return ""


def main():
    items, p0, as_of = [], [], ""
    for f in sorted((ROOT / "data" / "contracts").glob("*.json")):
        rec = json.loads(f.read_text())
        as_of = max(as_of, rec.get("as_of", ""))
        c = rec["profile"].get("short_name") or rec["slug"].replace("-", " ").upper()
        for o in rec["open_items"]:
            owner = str(o.get("owner") or "").strip()
            items.append({"c": c, "t": str(o.get("item", "")).strip(), "o": owner, "d": iso(str(o.get("due") or "")),
                          "dt": str(o.get("due") or "").strip(), "s": str(o.get("source") or ""), "m": bool(MINE.search(owner))})
        for x in rec["findings"]:
            if x.get("priority") == "P0":
                p0.append({"c": c, "f": str(x.get("finding", ""))})
    if not items and not p0:
        sys.exit("No data: pull data/ from Drive first.")
    payload = json.dumps({"items": items, "p0": p0, "built": datetime.date.today().isoformat(), "asof": as_of},
                         ensure_ascii=False).replace("</", "<\\/")
    html = (ROOT / "scripts" / "dashboard_template.html").read_text().replace("/*__DATA__*/null", payload)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(html)
    print(f"saved {OUT.name}: {len(items)} items, {len(p0)} P0")


if __name__ == "__main__":
    main()
