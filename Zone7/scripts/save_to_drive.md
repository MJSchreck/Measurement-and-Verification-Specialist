# Saving to and restoring from Google Drive

The Drive folder "Zone7 COR Knowledge Base" (id in `data/README.md`) holds the durable copy. The container's disk is not durable.
The Drive connector can create files but cannot overwrite them, so every save is a new dated snapshot subfolder.

## Save (after every merge or rebuild)
1. Load the google-workspace skill before the first Drive write.
2. Run `python3 -I scripts/package_snapshot.py`. It writes `outputs/_snapshot/`: a zip of all of `data/`, `manifest.json`, and copies of the output files' names with sha256 file references.
3. In the knowledge-base folder, create a subfolder named `snapshot <stamp>` (create_file, folder mime type).
4. Upload each printed file into that subfolder with create_file:
   - set `base64Content` to the printed `sha256:...` reference;
   - set `contentMimeType` to the printed mime;
   - set `disableConversionToGoogleType: true`.
5. List the subfolder and check every file is present with the right size.

## Restore (start of a new session, when data/ is empty)
1. List the knowledge-base folder and pick the newest `snapshot ...` subfolder.
2. Download its `zone7_data_*.zip` (download_file_content) and unzip it at the Zone7 root, which recreates `data/`.
3. Compare the file list against `manifest.json`, then run `python3 -I scripts/build_all.py`.
