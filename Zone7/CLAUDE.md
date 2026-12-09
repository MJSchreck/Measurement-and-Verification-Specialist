# Zone 7 COR project: standing rules

Owner: Matthew Schreck, CEM, COR / M&V lead, GSA PBS Energy Division, Zone 7 (ESPC, UESC and support-services contracts).
These rules apply every session. If a request conflicts with them, say so before acting.

## Where things live
- **Repo (this folder, committed):** `CLAUDE.md`, `scripts/`, READMEs, `.gitignore`. No contract data.
- **Google Drive (canonical copy of data and outputs):** folder "Zone7 COR Knowledge Base". Its ID is recorded in `data/README.md` and in Matt's notes, not here.
- **Local working copy (gitignored, lost when the container changes):** `data/`, `outputs/`, `inbox/`.

**Start of every session:** if `data/contracts/` is empty, pull `data/` back from the Drive folder before anything else (see `scripts/save_to_drive.md`). Never rebuild outputs from an empty `data/`.

## Layout
- `data/contracts/<slug>.json`: one file per contract. Holds the profile (PIID, prior PIIDs, ESCO, CO, current PY, status, guarantee and payment basis), findings (P0-P3), open items, lead checks, document gaps and coverage rating.
- `data/log/<slug>.jsonl`: one dated fact per line, with its source. `data/log/sheet_vs_records.json` lists where the old master sheet was wrong.
- `data/schedules/<slug>.csv`: TO-3 payment rows by PY. Fill these ONLY from a TO-3 or mod placed in `inbox/`.
- `data/planning/trip_scores.json`: FY27 witnessing-trip scoring inputs (judgment calls, editable).
- `inbox/`: drop TO-3s, M&V reports and mods here. `inbox/processed/` holds them after extraction, with `_ledger.csv`.
- `outputs/`: generated files. **Never hand-edit.** Change `data/`, then run `python3 -I scripts/build_all.py`.
- `data/` is the source of truth. The Zone7_Contract_Intelligence_Master sheet is often stale: treat it as a lead, not a fact.

## Evidence rules
1. Every fact needs a source: Drive title + file id, Gmail thread id + date, or sheet!cell. No source, no entry.
2. Never fill a gap from typical values, a remembered figure, or another contract. Record it under `document_gaps` instead.
3. Use `verified:false` for anything resting on a secondary source: draft verification workbooks, COR file indexes, derived or recomputed numbers, and upload dates standing in for execution dates.
4. The contract governs over FEMP, IPMVP and G14. Flag conflicts; do not resolve them silently.
5. Watch the "Term N" / "Year Ending" one-year-ahead trap and PY-versus-payment-year numbering offsets. State which basis a figure uses.
6. Every figure is "COR review required". Recommendations go to the CO only. No legal conclusions.
7. When two sources conflict, log both with their sources and add a finding. Do not pick one.

## Privilege and sensitivity
- **Privileged threads:** for attorney-client threads (CO or COR with OGC or Regional Counsel), log only that the thread exists and its date. Never its content, settlement strategy or exposure figures. `scripts/merge_agent_output.py` screens for this, but review anything it flags.
- **Sensitive data stays out of git:** `data/` and `outputs/` hold contract financials, withholding positions and named personnel. They are gitignored and go to Drive. Do not commit them, push them, or publish them to a hosted page without asking Matt first.
- **Read-only by default:** Drive and Gmail are READ-ONLY unless Matt asks otherwise. Never send, label, delete or share without confirmation. Uploading to the Zone7 Drive folder is the one standing write.

## Known source limits
- **Drive:** read cap about 10 MB, and scanned PDFs return no text.
- **Gmail attachments:** they cannot be read through the connector. Record their names and ask Matt for the files.
- **Gmail history:** it mostly starts around January 2025, so earlier events rest on Drive and COR file indexes.

## Research and rebuild workflow
1. Run one read-only research agent per contract.
   - **Output:** it writes JSON with `profile`, `events`, `findings`, `lead_checks` and `coverage`.
   - **Leads:** give it the existing facts as leads to confirm or correct, never as truth.
   - **Crash safety:** it saves partial output early.
2. Merge with `python3 -I scripts/merge_agent_output.py <agent_json_dir>`.
3. Build with `python3 -I scripts/build_all.py`.
4. Upload `data/` and `outputs/` to Drive (see `scripts/save_to_drive.md`). Then tell Matt what changed.

## Inbox workflow
1. List `inbox/`. For each file, identify the contract by PIID and record what the document is.
2. **TO-3 or payment schedule:** write one row per PY into `data/schedules/<slug>.csv`, citing the page or cell. Cross-check totals against the TO price and log any difference as a finding.
3. **Mod:** add a log event (effective date vs signed date, amount, what changed). Update the profile fields it changes, and note which earlier log rows it supersedes.
4. **M&V report:** add events (report date, period, reported vs guarantee, whether witnessing forms are present) and findings. Recompute only when the source data is present; otherwise mark `verified:false`.
5. Move the file to `inbox/processed/`, add a line to `_ledger.csv`, rebuild, upload to Drive, and report.

## Conventions
- **Event categories:** Award, Modification, Schedule/Guarantee, M&V Report, Comment Log, ESCO Response, Acceptance, Receiving Report, Payment, Withholding/Deduction, Deficiency, Witnessing, Decision, Correspondence, Meeting, Closeout/Termination, Other.
- **Priorities:** P0 means money or compliance at risk now, P1 a material gap or dispute, P2 a record or process defect, P3 housekeeping. Ratings are provisional until Matt confirms.
- **Coverage rating** (Good / Moderate / Thin): it reflects what could not be read. Keep it honest.
- **Formats:** dates are ISO (`YYYY-MM-DD`, or `YYYY-MM` when the day is unknown). Amounts are plain USD numbers. Every merged record carries `as_of`.
- **Filing:** names for anything filed to the ECF/EDMS follow the ecf-master-filing skill (PIB 18-02).
