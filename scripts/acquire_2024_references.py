#!/usr/bin/env python3
"""Download and pin official tax year 2024 federal IRS PDF sources.

Reads the 2025 pinned manifest (data/irs-2025-pdf-sha256.json) for the file
list, maps each name to its 2024 URL under https://www.irs.gov/pub/irs-prior/,
downloads the PDFs into references/federal/irs/2024/ (gitignored), and writes
data/irs-2024-pdf-sha256.json with the SHA-256 of the downloaded bytes.

Failed downloads are listed separately and never recorded as pinned files.
No taxpayer data is used.
"""
from __future__ import annotations

import argparse
import concurrent.futures as futures
import datetime as dt
import hashlib
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://www.irs.gov"
UA = "Taxora-reference-acquisition/1.0 (public tax forms; no taxpayer data)"
PRIOR = BASE + "/pub/irs-prior/"
DROP = BASE + "/pub/irs-drop/"
PUB = BASE + "/pub/irs-pdf/"

# Extra 2024 sources that are not in the 2025 file list.
EXTRA = {
    "rp-23-34.pdf": DROP + "rp-23-34.pdf",
    "f7206--2024.pdf": PRIOR + "f7206--2024.pdf",
    "i7206--2024.pdf": PRIOR + "i7206--2024.pdf",
    "i8889--2024.pdf": PRIOR + "i8889--2024.pdf",
    "i8824--2024.pdf": PRIOR + "i8824--2024.pdf",
    "f1120h--2024.pdf": PRIOR + "f1120h--2024.pdf",
    "i1120h--2024.pdf": PRIOR + "i1120h--2024.pdf",
    "p946--2024.pdf": PRIOR + "p946--2024.pdf",
    "p596--2024.pdf": PRIOR + "p596--2024.pdf",
    "p915--2024.pdf": PRIOR + "p915--2024.pdf",
    "p17--2024.pdf": PRIOR + "p17--2024.pdf",
    "f1040--2024.pdf": PRIOR + "f1040--2024.pdf",
    "i1040gi--2024.pdf": PRIOR + "i1040gi--2024.pdf",
    "f1120--2024.pdf": PRIOR + "f1120--2024.pdf",
    "f1065--2024.pdf": PRIOR + "f1065--2024.pdf",
    "f1120s--2024.pdf": PRIOR + "f1120s--2024.pdf",
}


def name_2024(name_2025: str) -> str:
    return name_2025.replace("--2025.pdf", "--2024.pdf")


def url_for(name: str) -> str | None:
    if name in EXTRA:
        return EXTRA[name]
    if name.endswith("--2024.pdf"):
        return PRIOR + name
    return None


def fetch(url: str, timeout: int = 60):
    last = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as response:
                return response.status, response.read(), response.headers.get("Content-Type", "")
        except urllib.error.HTTPError as exc:
            if exc.code in (400, 401, 403, 404, 410):
                return exc.code, b"", ""
            last = exc
        except (OSError, urllib.error.URLError) as exc:
            last = exc
        time.sleep(1 + attempt)
    if last is not None:
        return 0, b"", str(last)
    return 0, b"", "unknown error"


def one(name: str, out_dir: Path, force: bool):
    url = url_for(name)
    if url is None:
        return {"file": name, "status": "no_url"}
    target = out_dir / name
    if target.is_file() and not force:
        data = target.read_bytes()
        status = 200
        ctype = "application/pdf"
    else:
        status, data, ctype = fetch(url)
    if status != 200 or not data.startswith(b"%PDF"):
        return {"file": name, "url": url, "status": status, "error": str(ctype)[:120]}
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    return {"file": name, "url": url, "status": 200, "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    out_dir = ROOT / "references" / "federal" / "irs" / "2024"
    out_dir.mkdir(parents=True, exist_ok=True)
    prior = json.loads((ROOT / "data" / "irs-2025-pdf-sha256.json").read_text())
    names = sorted({name_2024(entry["file"]) for entry in prior["files"]} | set(EXTRA))
    results = []
    with futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        jobs = {pool.submit(one, name, out_dir, args.force): name for name in names}
        for job in futures.as_completed(jobs):
            results.append(job.result())
    results.sort(key=lambda r: r["file"])
    files = [{"file": r["file"], "bytes": r["bytes"], "sha256": r["sha256"], "url": r["url"]}
             for r in results if r.get("status") == 200]
    failed = [r for r in results if r.get("status") != 200]
    manifest = {
        "archive": "federal/irs/2024",
        "note": "SHA-256 hashes computed from official 2024 IRS PDFs downloaded on "
                + dt.datetime.now(dt.timezone.utc).date().isoformat()
                + ". Source list derived from data/irs-2025-pdf-sha256.json; failed downloads "
                  "are listed in 'failed' and are not pinned.",
        "source_list": "data/irs-2025-pdf-sha256.json",
        "files": files,
        "failed": failed,
    }
    (ROOT / "data" / "irs-2024-pdf-sha256.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"pinned={len(files)} failed={len(failed)} total={len(names)}")
    for r in failed[:40]:
        print("FAILED", r)
    # Verify the 1120-H hashes against taxora/rules.py.
    rules_text = (ROOT / "taxora" / "rules.py").read_text()
    for r in files:
        if r["file"] in ("f1120h--2024.pdf", "i1120h--2024.pdf"):
            if r["sha256"] not in rules_text:
                print("WARNING: 1120-H hash differs from taxora/rules.py:", r["file"], r["sha256"])
            else:
                print("1120-H pin OK:", r["file"])


if __name__ == "__main__":
    main()
