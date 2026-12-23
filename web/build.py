#!/usr/bin/env python3
"""Build the static web app into web/dist/ (and optionally web/taxora-web-<version>.zip).

Pinned third-party files (web/pins.json: Pyodide core, wheels) and the official blank IRS PDFs are downloaded at build
time, checked against SHA-256, cached in web/.cache/ and copied into dist/. Nothing is loaded from a CDN at run time.

  python web/build.py                 app with the official 2025 and 2026 forms for printing
  python web/build.py --no-forms      without forms (printing refused in the built app)
  python web/build.py --forms-from D  take matching PDFs from folder D before downloading
  python web/build.py --zip
"""
import argparse
import hashlib
import json
import re
import shutil
import sys
import tarfile
import urllib.request
import zipfile
from pathlib import Path

WEB = Path(__file__).resolve().parent
ROOT = WEB.parent
sys.path.insert(0, str(ROOT))
from taxora import form_library, print_2026  # noqa: E402

VERSION = re.search(r'__version__\s*=\s*"([^"]+)"', (ROOT / "taxora" / "__version__.py").read_text()).group(1)
CACHE = WEB / ".cache"
DIST = WEB / "dist"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fetch(url, name, digest):
    target = CACHE / name
    if not target.is_file() or sha(target) != digest:
        CACHE.mkdir(parents=True, exist_ok=True)
        print("download", url)
        with urllib.request.urlopen(url, timeout=180) as response:
            target.write_bytes(response.read())
    if sha(target) != digest:
        target.unlink()
        raise SystemExit(f"{name}: SHA-256 does not match web/pins.json; refusing to build.")
    return target


def pdfjs(pin):
    """The page renderer for the live preview: the listed members of the pinned npm package, as plain files."""
    with tarfile.open(fetch(pin["url"], pin["file"], pin["sha256"])) as archive:
        for member in archive.getmembers():
            name = member.name.removeprefix("package/")
            wanted = next((m for m in pin["members"] if name == m or m.endswith("/") and name.startswith(m)), None)
            if wanted is None or not member.isfile():
                continue
            target = DIST / "pdfjs" / (name if wanted.endswith("/") else Path(name).name)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(archive.extractfile(member).read())


def app_zip(target):
    """The Python package and its run-time data, the same files the Windows exe bundles (minus PDFs)."""
    files = [p for p in sorted((ROOT / "taxora").rglob("*")) if p.is_file() and "__pycache__" not in p.parts]
    for folder in ("pdf_field_maps", "pdf_captions", "pdf_print", "state_print_maps"):
        files += sorted(p for p in (ROOT / "data" / folder).rglob("*") if p.is_file())
    files += sorted((ROOT / "data").glob("*.json"))
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            add(archive, path, path.relative_to(ROOT).as_posix())
        add(archive, WEB / "api" / "taxora_web.py", "taxora_web.py")
        for path in sorted((WEB / "api").glob("web_*.py")):
            add(archive, path, path.name)


def add(archive, path, name):
    info = zipfile.ZipInfo(name, date_time=(2020, 1, 1, 0, 0, 0))   # reproducible
    info.compress_type = zipfile.ZIP_DEFLATED
    archive.writestr(info, path.read_bytes())


def forms(sources):
    """{build path: sha256} of blank official PDFs placed in dist/forms/<year>/; a missing or changed form stops the build."""
    index = {}
    req = form_library.required(2025)
    library = CACHE / "forms2025"
    for source in sources:
        form_library.import_files([source], library, 2025, req)
    failed = form_library.download_missing(library, 2025, req)["failed"]
    left = form_library.missing(library, 2025, req)
    if left:
        raise SystemExit(f"2025 forms missing: {left} {failed}")
    (DIST / "forms" / "2025").mkdir(parents=True)
    for form, r in req.items():
        shutil.copyfile(library / r["file"], DIST / "forms" / "2025" / r["file"])
        index[form] = r["file"]
    pins = print_2026._pins()
    (DIST / "forms" / "2026").mkdir(parents=True)
    files2026 = {}
    for form, name in print_2026.PRINT_FORMS_2026.items():
        pin = pins.get(name)
        if pin is None:
            continue
        shutil.copyfile(fetch(pin["url"], "2026-" + name, pin["sha256"]), DIST / "forms" / "2026" / name)
        files2026[form] = name
    return {"2025": index, "2026": files2026}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-forms", action="store_true")
    parser.add_argument("--forms-from", action="append", default=[])
    parser.add_argument("--zip", action="store_true")
    args = parser.parse_args()
    pins = json.loads((WEB / "pins.json").read_text())
    shutil.rmtree(DIST, ignore_errors=True)
    shutil.copytree(WEB / "app", DIST)
    (DIST / "pyodide").mkdir()
    for name, digest in pins["pyodide"]["files"].items():
        shutil.copyfile(fetch(pins["pyodide"]["base"] + name, name, digest), DIST / "pyodide" / name)
    for name, wheel in pins["wheels"].items():
        shutil.copyfile(fetch(wheel["url"], name, wheel["sha256"]), DIST / "pyodide" / name)
    pdfjs(pins["pdfjs"])
    app_zip(DIST / "app.zip")
    index = {} if args.no_forms else forms(args.forms_from)
    (DIST / "build.json").write_text(json.dumps(
        {"version": VERSION, "pyodide": pins["pyodide"]["version"], "wheels": list(pins["wheels"]), "forms": index},
        sort_keys=True))
    core = sorted(p.relative_to(DIST).as_posix() for p in DIST.rglob("*") if p.is_file() and p.parts[-3:-2] != ("forms",)
                  and p.name not in ("sw.js", "_headers"))
    digest = hashlib.sha256("".join(sha(DIST / p) for p in core).encode()).hexdigest()[:16]
    worker = DIST / "sw.js"
    worker.write_text(worker.read_text().replace("__CACHE__", f"taxora-{VERSION}-{digest}")
                      .replace('["__CORE__"]', json.dumps(["./"] + core)))
    if args.zip:
        target = WEB / f"taxora-web-{VERSION}.zip"   # beside dist/, so the APK does not carry it
        files = [p for p in sorted(DIST.rglob("*")) if p.is_file()]
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
            for path in files:
                add(archive, path, path.relative_to(DIST).as_posix())
        print(target)
    size = sum(p.stat().st_size for p in DIST.rglob("*") if p.is_file())
    print(f"built {DIST} ({size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
