"""Append deep-read additions (new events, findings, open items, corrections) to data/.

Unlike merge_agent_output.py, this does not replace a contract's record: it adds to it.
Usage: python3 -I scripts/merge_additions.py <dir> [--as-of YYYY-MM-DD]
<dir> holds <slug>.json files with events, findings, open_items, corrections, read_log.
Events are skipped as duplicates when an existing event has the same date and cites the same
Gmail thread id. Every addition passes the same privilege screen as merge_agent_output.py.
"""
import argparse
import datetime
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from merge_agent_output import screen_event, screen_finding  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
THREAD = re.compile(r"\b(1[0-9a-f]{15})\b")


def key(e):
    return (str(e.get("date", ""))[:10], tuple(sorted(set(THREAD.findall(str(e.get("source", "")))))))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("--as-of", default=datetime.date.today().isoformat())
    a = ap.parse_args()
    tag = f"deepread-{a.as_of}"
    for f in sorted(Path(a.src).glob("*.json")):
        slug = f.stem
        cpath = ROOT / "data" / "contracts" / f"{slug}.json"
        lpath = ROOT / "data" / "log" / f"{slug}.jsonl"
        if not cpath.exists():
            continue
        add = json.loads(f.read_text())
        rec = json.loads(cpath.read_text())
        log = [json.loads(l) for l in lpath.read_text().splitlines() if l.strip()] if lpath.exists() else []
        seen = {key(e) for e in log if key(e)[1]}
        n_ev = n_dup = n_priv = 0
        for e in add.get("events", []):
            if key(e)[1] and key(e) in seen:
                n_dup += 1
                continue
            e["pass"] = tag
            n_priv += screen_event(e)
            log.append(e)
            seen.add(key(e))
            n_ev += 1
        for x in add.get("findings", []):
            x["pass"] = tag
            n_priv += screen_finding(x)
            rec["findings"].append(x)
        for o in add.get("open_items", []):
            o["pass"] = tag
            rec["open_items"].append(o)
        for c in add.get("corrections", []):
            rec.setdefault("lead_checks", []).append({"lead": c.get("existing_claim", ""), "status": "corrected",
                                                      "detail": c.get("corrected", ""), "source": c.get("source", "")})
        rl = add.get("read_log", [])
        cov = rec["coverage"].setdefault("detail", {})
        cov["deepread_threads_read"] = cov.get("deepread_threads_read", 0) + sum(1 for r in rl if r.get("status") == "read")
        cov["deepread_threads_skipped"] = cov.get("deepread_threads_skipped", 0) + sum(1 for r in rl if r.get("status") == "skipped")
        rec["as_of"] = a.as_of
        log.sort(key=lambda e: str(e.get("date", "")))
        lpath.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in log))
        cpath.write_text(json.dumps(rec, indent=1, ensure_ascii=False))
        print(f"{slug}: +{n_ev} events ({n_dup} duplicates skipped, {n_priv} privilege-screened), "
              f"+{len(add.get('findings', []))} findings, +{len(add.get('open_items', []))} open items, "
              f"+{len(add.get('corrections', []))} corrections")


if __name__ == "__main__":
    main()
