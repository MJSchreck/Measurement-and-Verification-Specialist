# Saving to and restoring from Google Drive

The Drive folder "Zone7 COR Knowledge Base" (its id is in `data/README.md`) is the durable copy of `data/` and `outputs/`. The container's disk is not durable.

## Save (after every merge or rebuild)
1. Load the google-workspace skill before the first Drive write.
2. In the Drive folder, keep the subfolders `data/contracts`, `data/log`, `data/schedules`, `data/planning` and `outputs`, mirroring this layout.
3. For each local file, update the Drive file with the same name if it exists; otherwise create it. Upload JSON, JSONL and CSV as plain files, not converted to Google formats. Upload the xlsx and html as-is.
4. Write `manifest.json` at the folder root: build date, `as_of`, and each file's name, size and line count.
5. List the folder afterwards and check every file is present with a non-zero size.

## Restore (start of a new session, when data/ is empty)
1. List the Drive folder and download every file under `data/` back to the same local path.
2. Check the counts against `manifest.json`.
3. Run `python3 -I scripts/build_all.py`.
