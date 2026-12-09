"""Package data/ (zip) plus outputs/ into outputs/_snapshot/ for upload to Drive.

Prints, for each file, the title, mime type and the sha256 file reference that the
Drive create_file tool accepts as base64Content. See scripts/save_to_drive.md.
"""
import datetime
import hashlib
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SNAP = ROOT / "outputs" / "_snapshot"
MIME = {".zip": "application/zip", ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        ".html": "text/html", ".json": "application/json"}


def main():
    stamp = datetime.datetime.now().strftime("%Y-%m-%d_%H%M")
    SNAP.mkdir(parents=True, exist_ok=True)
    for old in SNAP.iterdir():
        old.unlink()
    z = SNAP / f"zone7_data_{stamp}.zip"
    files = sorted(p for p in (ROOT / "data").rglob("*") if p.is_file())
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in files:
            zf.write(p, p.relative_to(ROOT).as_posix())
    outs = sorted(p for p in (ROOT / "outputs").glob("*") if p.is_file() and p.suffix in (".xlsx", ".html"))
    manifest = {"snapshot": stamp, "as_of": max((json.loads(p.read_text()).get("as_of", "") for p in (ROOT / "data" / "contracts").glob("*.json")), default=""),
                "data_files": {p.relative_to(ROOT).as_posix(): p.stat().st_size for p in files},
                "outputs": {p.name: p.stat().st_size for p in outs}}
    m = SNAP / "manifest.json"
    m.write_text(json.dumps(manifest, indent=1))
    print(f"snapshot folder title: snapshot {stamp}")
    for p in [z, m] + outs:
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        print(json.dumps({"title": p.name, "mime": MIME[p.suffix], "ref": f"sha256:{h}:{p}", "bytes": p.stat().st_size}))


if __name__ == "__main__":
    main()
