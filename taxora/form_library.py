"""The form library: the blank official PDFs that printing fills, found, verified and (if missing) fetched one consistent way.

Every printable form has a field map in data/pdf_field_maps/<form>-<year>.json that pins the template's SHA-256 and the IRS URL
it came from. A template is accepted only if its hash matches that pin, so a changed or wrong revision is never filled.

Three ways to get the library filled, all ending in the same verified folder (<form-library>/f<form>--<year>.pdf):
  * bundled: the installer ships the PDFs; ensure_from_bundle() copies the verified ones into the user's library on first run;
  * import: the user points at any folder or files (downloaded by hand, or from a colleague) and import_files() keeps only
    files whose hash matches a pin, naming them correctly whatever they were called;
  * download: download_missing() fetches what is missing from the pinned IRS URL and keeps it only if the hash matches.
The IRS posts new revisions at the same URL, so a hash mismatch on download means the pin must be reviewed, never bypassed.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import urllib.request
from pathlib import Path
from .diagnostics import refuse

MAPS = Path(__file__).resolve().parent.parent / "data" / "pdf_field_maps"
BUNDLED = Path(__file__).resolve().parent.parent / "data" / "form_library"   # shipped inside the installer


def _sha(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def required(year=2025, maps=MAPS) -> dict:
    """{form: {"file", "sha256", "url"}} for every form that has a field map for the year."""
    out = {}
    for p in sorted(Path(maps).glob(f"*-{year}.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        form = p.name[: -len(f"-{year}.json")]
        out[form] = {"file": d.get("file") or f"f{form}--{year}.pdf", "sha256": d["sha256"], "url": d.get("source", "")}
    return out


def status(library, year=2025, req=None) -> dict:
    """{form: "ok" | "missing" | "wrong_hash"} for the files in the library folder."""
    req = req if req is not None else required(year)
    lib = Path(library)
    out = {}
    for form, r in req.items():
        f = lib / r["file"]
        out[form] = "missing" if not f.is_file() else ("ok" if _sha(f) == r["sha256"] else "wrong_hash")
    return out


def missing(library, year=2025, req=None) -> list:
    return sorted(f for f, s in status(library, year, req).items() if s != "ok")


def import_files(paths, library, year=2025, req=None) -> dict:
    """Copy PDFs whose hash matches a pin into the library under the right name. Files given as a folder are searched.

    Returns {"imported": [forms], "rejected": [(path, reason)]}; nothing that fails the hash check is kept.
    """
    req = req if req is not None else required(year)
    by_hash = {r["sha256"]: (form, r["file"]) for form, r in req.items()}
    lib = Path(library)
    lib.mkdir(parents=True, exist_ok=True)
    files = []
    for p in map(Path, paths):
        files += sorted(p.rglob("*.pdf")) if p.is_dir() else [p]
    imported, rejected = [], []
    for f in files:
        try:
            h = _sha(f)
        except OSError as exc:
            rejected.append((str(f), f"cannot be read: {exc}"))
            continue
        if h not in by_hash:
            rejected.append((str(f), "does not match any pinned form revision"))
            continue
        form, name = by_hash[h]
        shutil.copyfile(f, lib / name)
        imported.append(form)
    return {"imported": sorted(set(imported)), "rejected": rejected}


def ensure_from_bundle(library, bundled, year=2025, req=None) -> dict:
    """First-run copy of the installer's bundled PDFs into the user's library (only verified files are kept)."""
    if not Path(bundled).is_dir():
        return {"imported": [], "rejected": []}
    return import_files([bundled], library, year, req)


def download_missing(library, year=2025, req=None, fetch=None) -> dict:
    """Fetch every missing or wrong file from its pinned URL; keep it only if the SHA-256 matches the pin.

    fetch(url) -> bytes is injectable for tests. Returns {"downloaded": [forms], "failed": [(form, reason)]}.
    """
    req = req if req is not None else required(year)
    fetch = fetch or _fetch
    lib = Path(library)
    lib.mkdir(parents=True, exist_ok=True)
    got, failed = [], []
    for form in missing(lib, year, req):
        r = req[form]
        if not r["url"]:
            failed.append((form, "no source URL is pinned"))
            continue
        try:
            data = fetch(r["url"])
        except Exception as exc:  # network, DNS, HTTP status
            failed.append((form, f"download failed: {exc}"))
            continue
        if hashlib.sha256(data).hexdigest() != r["sha256"]:
            failed.append((form, "the file at the IRS address is a different revision than the pinned one; review the pin"))
            continue
        (lib / r["file"]).write_bytes(data)
        got.append(form)
    return {"downloaded": got, "failed": failed}


def _fetch(url: str) -> bytes:
    if not url.startswith("https://www.irs.gov/"):
        raise refuse('Form Library', 'n/a', "only https://www.irs.gov/ addresses are fetched", "only https://www.irs.gov/ addresses are fetched")
    with urllib.request.urlopen(url, timeout=60) as resp:   # noqa: S310 - scheme and host checked above
        return resp.read()
