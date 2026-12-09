"""Merge research-agent JSON files into data/contracts and data/log.

Usage: python3 -I scripts/merge_agent_output.py <dir_with_agent_json> [--as-of YYYY-MM-DD]
Each input file is <slug>.json with keys profile, events, findings, lead_checks, coverage.
Existing data for a slug is replaced (the agent output is a full record).
"""
import argparse
import csv
import datetime
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Text that suggests attorney-client content (counsel + strategy/exposure). Matches are reduced to existence-only.
COUNSEL = re.compile(r"\b(OGC|regional counsel|attorney|general counsel)\b", re.I)
SENSITIVE = re.compile(r"settlement (range|strategy|memo|authority)|exposure|legal advice|privileged", re.I)
NEUTRAL_TITLE = "[Privileged communication with counsel - content withheld]"
NEUTRAL_SUMMARY = "Attorney-client privileged thread exists on this date. Content intentionally excluded."


def privileged(text):
    return bool(COUNSEL.search(text) and SENSITIVE.search(text))


def screen_event(e):
    blob = f"{e.get('title', '')} {e.get('summary', '')}"
    if privileged(blob):
        e.update(title=NEUTRAL_TITLE, summary=NEUTRAL_SUMMARY, amount_usd=None)
        return True
    return False


def screen_finding(f):
    blob = f"{f.get('finding', '')} {f.get('evidence', '')}"
    if privileged(blob):
        f["evidence"] = "Privileged strategy content excluded; see the CO for counsel's position."
        f["finding"] = re.sub(r"\$[\d,.]+\s*[MK]?", "[amount withheld]", f.get("finding", ""))
        return True
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("--as-of", default=datetime.date.today().isoformat())
    a = ap.parse_args()
    flagged = []
    for f in sorted(Path(a.src).glob("*.json")):
        slug = f.stem
        d = json.loads(f.read_text())
        p = dict(d.get("profile", {}))
        ev = d.get("events", [])
        for e in ev:
            e.setdefault("pass", a.as_of)
            if screen_event(e):
                flagged.append((slug, "event", e.get("date")))
        fi = d.get("findings", [])
        for x in fi:
            x.setdefault("pass", a.as_of)
            if screen_finding(x):
                flagged.append((slug, "finding", x.get("priority")))
        p["key_risks"] = [
            "Litigation or counsel matter (privileged details excluded)" if privileged(r) else r
            for r in p.get("key_risks", [])
        ]
        oi = []
        for o in p.pop("open_items", []):
            o = o if isinstance(o, dict) else {"item": str(o), "owner": "", "due": "", "source": ""}
            o.setdefault("pass", a.as_of)
            oi.append(o)
        cov = d.get("coverage", {})
        rec = {
            "slug": slug,
            "as_of": a.as_of,
            "profile": {k: v for k, v in p.items() if k != "document_gaps"},
            "coverage": {"rating": cov.get("rating", "Moderate"), "notes": cov.get("notes", ""), "detail": cov},
            "open_items": oi,
            "findings": fi,
            "lead_checks": d.get("lead_checks", []),
            "document_gaps": {"open": p.get("document_gaps", []), "closed": []},
        }
        (ROOT / "data" / "contracts" / f"{slug}.json").write_text(json.dumps(rec, indent=1, ensure_ascii=False))
        ev.sort(key=lambda e: str(e.get("date", "")))
        with open(ROOT / "data" / "log" / f"{slug}.jsonl", "w") as fh:
            for e in ev:
                fh.write(json.dumps(e, ensure_ascii=False) + "\n")
        sched = ROOT / "data" / "schedules" / f"{slug}.csv"
        if not sched.exists():
            with open(sched, "w", newline="") as fh:
                csv.writer(fh).writerow(
                    ["py", "period_start", "period_end", "principal", "interest", "mv", "total", "due_date", "source", "verified"]
                )
        print(f"{slug}: {len(ev)} events, {len(fi)} findings, {len(oi)} open items")
    if flagged:
        print("PRIVILEGE SCREEN neutralized these (review):")
        for x in flagged:
            print("  ", *x)


if __name__ == "__main__":
    main()
