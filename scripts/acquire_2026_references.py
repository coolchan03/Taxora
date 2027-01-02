#!/usr/bin/env python3
"""Download and pin official tax year 2026 federal IRS sources.

As of December 2026 the current-year PDFs live at https://www.irs.gov/pub/irs-pdf/.
Candidate names come from the 2025 pinned manifest (data/irs-2025-pdf-sha256.json),
mapped from ``<name>--2025.pdf`` to ``<name>.pdf``, plus a few extra 2026 sources.
Each downloaded PDF is inspected (PyMuPDF text) to find its printed revision year.
Only PDFs whose printed revision year is 2026 are saved to
references/federal/irs/2026/ and pinned in data/irs-2026-pdf-sha256.json.
Files that are still a 2025 revision, or fail to download, are listed separately
and are never recorded as pinned 2026 files.

No taxpayer data is used.
"""
from __future__ import annotations

import argparse
import concurrent.futures as futures
import datetime as dt
import hashlib
import json
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://www.irs.gov"
UA = "Taxora-reference-acquisition/1.0 (public tax forms; no taxpayer data)"
PDF = BASE + "/pub/irs-pdf/"
DROP = BASE + "/pub/irs-drop/"

# 2026 sources not named in the 2025 manifest. A forced year is only for a document whose printed year the text check
# can't read; instructions are always checked, because irs.gov keeps serving the prior year under the same name.
EXTRA = {
    "rp-25-32.pdf": (DROP + "rp-25-32.pdf", 2026),
    "p1040--2026.pdf": (PDF + "p1040.pdf", 2026),
    "f1040s--2026.pdf": (PDF + "f1040s.pdf", 2026),
    "i1040s8--2026.pdf": (PDF + "i1040s8.pdf", None),
    "i8863--2026.pdf": (PDF + "i8863.pdf", None),
    "i8995--2026.pdf": (PDF + "i8995.pdf", None),
    "i4562--2026.pdf": (PDF + "i4562.pdf", None),
}


def candidates(prior_manifest: Path):
    prior = json.loads(prior_manifest.read_text())
    out = {}
    for entry in prior["files"]:
        name = entry["file"]
        if name.endswith("--2025.pdf"):
            base = name[: -len("--2025.pdf")]
            out[f"{base}--2026.pdf"] = (PDF + f"{base}.pdf", None)
    out.update(EXTRA)
    return out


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


def revision_year(data: bytes) -> int | None:
    """Printed revision year of a PDF, or None when it cannot be read."""
    try:
        import pymupdf
        doc = pymupdf.open(stream=data, filetype="pdf")
    except Exception:
        return None
    first = " ".join((doc[0].get_text() or "").split())
    last = " ".join((doc[-1].get_text() or "").split())
    m = re.search(r"\((20\d\d)\)\s*$", last)
    if m:
        return int(m.group(1))
    m = re.search(r"Created\s+\d+/\d+/(\d{2})\b", first + " " + last)
    if m:
        return 2000 + int(m.group(1))
    m = re.search(r"\b(20\d\d)\s+Instructions\s+for\b", first)
    if m:
        return int(m.group(1))
    m = re.search(r"Instructions\s+for[^.]{0,140}\((20\d\d)\)", first)
    if m:
        return int(m.group(1))
    m = re.search(r"^.*?\(Form[^)]*\)\s+(20\d\d)\b", first)
    if m:
        return int(m.group(1))
    m = re.search(r"\b(20\d\d)\s+Publication\b", first)
    if m:
        return int(m.group(1))
    return None


def one(name: str, url: str, forced_year, out_dir: Path, force: bool):
    target = out_dir / name
    if target.is_file() and not force:
        data = target.read_bytes()
        status, ctype = 200, "application/pdf"
    else:
        status, data, ctype = fetch(url)
    if status != 200 or not data.startswith(b"%PDF"):
        return {"file": name, "url": url, "status": status, "error": str(ctype)[:120]}
    year = forced_year if forced_year is not None else revision_year(data)
    sha = hashlib.sha256(data).hexdigest()
    if year != 2026:
        return {"file": name, "url": url, "status": 200, "sha256": sha,
                "bytes": len(data), "revision_year": year, "reason": "not a 2026 revision"}
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.is_file() or target.read_bytes() != data:
        target.write_bytes(data)
    return {"file": name, "url": url, "status": 200, "bytes": len(data), "sha256": sha,
            "revision_year": year}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=10)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    out_dir = ROOT / "references" / "federal" / "irs" / "2026"
    out_dir.mkdir(parents=True, exist_ok=True)
    cand = candidates(ROOT / "data" / "irs-2025-pdf-sha256.json")
    results = []
    with futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        jobs = {pool.submit(one, name, url, y, out_dir, args.force): name
                for name, (url, y) in cand.items()}
        for job in futures.as_completed(jobs):
            try:
                results.append(job.result())
            except Exception as exc:  # keep one bad PDF from losing the manifest
                results.append({"file": jobs[job], "status": 0, "error": repr(exc)})
    results.sort(key=lambda r: r["file"])
    files = [{"file": r["file"], "bytes": r["bytes"], "sha256": r["sha256"], "url": r["url"],
              "revision_year": r["revision_year"]} for r in results if r.get("revision_year") == 2026]
    not_2026 = [r for r in results if r.get("revision_year") not in (2026, None)]
    failed = [r for r in results if r.get("revision_year") is None]
    target = ROOT / "data" / "irs-2026-pdf-sha256.json"
    # Reviewed by hand, with the evidence that each older revision is still the current one. Kept while the file is the same.
    found = {r["file"]: r for r in results}
    current = [r for r in json.loads(target.read_text(encoding="utf-8")).get("current_revisions", ())
               if found.get(r["file"], r).get("sha256") == r["sha256"]]
    kept = {r["file"] for r in current}
    not_2026, failed = ([r for r in rows if r["file"] not in kept] for rows in (not_2026, failed))
    manifest = {
        "archive": "federal/irs/2026",
        "note": "SHA-256 hashes computed from official IRS PDFs downloaded on "
                + dt.datetime.now(dt.timezone.utc).date().isoformat()
                + ". Candidate list derived from data/irs-2025-pdf-sha256.json plus extra "
                  "2026 sources; only PDFs whose printed revision year is 2026 are pinned. "
                  "Older revisions and failed downloads are listed separately and not pinned.",
        "source_list": "data/irs-2025-pdf-sha256.json",
        "files": files,
        "not_2026": not_2026,
        "failed": failed,
        "current_revisions": current,
    }
    target.write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"pinned_2026={len(files)} not_2026={len(not_2026)} failed={len(failed)} total={len(results)}")
    print("not_2026:", ", ".join(f"{r['file']}({r.get('revision_year')})" for r in not_2026[:80]))


if __name__ == "__main__":
    main()
