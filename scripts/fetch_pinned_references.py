"""Download pinned IRS PDFs into references/ and verify each against its SHA-256 pin.

Nothing is written unless the downloaded bytes match the pin. Reference files are
gitignored and never committed. Usage:
    python scripts/fetch_pinned_references.py data/irs-2025-pdf-sha256.json references/federal/irs/2025
"""
import hashlib, json, pathlib, sys, urllib.request

UA = "Taxora-reference-fetch/1.0 (public IRS forms; no taxpayer data)"


def name_variants(name):
    """IRS file names differ by revision suffix (--2025, -2025, or none)."""
    out = [name]
    for suffix in ("--2025", "-2025"):
        if name.endswith(suffix + ".pdf"):
            base = name[: -len(suffix + ".pdf")]
            out += [base + ".pdf", base + ("-2025" if suffix == "--2025" else "--2025") + ".pdf"]
    return list(dict.fromkeys(out))


def candidates(f):
    name = f["file"]
    urls = [f["url"]] if f.get("url") else []
    for variant in name_variants(name):
        for folder in ("irs-prior", "irs-pdf"):
            urls.append(f"https://www.irs.gov/pub/{folder}/{variant}")
    if ".cur." in name:
        base = name.replace(".cur", "")
        urls += [f"https://www.irs.gov/pub/irs-pdf/{base}"]
    return list(dict.fromkeys(urls))


def existing_by_hash(dest, sha256):
    if not dest.exists():
        return None
    for path in sorted(dest.glob("*.pdf")):
        if hashlib.sha256(path.read_bytes()).hexdigest() == sha256:
            return path
    return None


def main(pin_file, dest_dir):
    dest = pathlib.Path(dest_dir)
    files = json.loads(pathlib.Path(pin_file).read_text(encoding="utf-8"))["files"]
    ok, missing = [], []
    for f in files:
        if not (f.get("file") and f.get("sha256")):
            continue
        target = dest / f["file"]
        if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() == f["sha256"]:
            ok.append(f["file"])
            continue
        same = existing_by_hash(dest, f["sha256"])
        if same is not None:
            dest.mkdir(parents=True, exist_ok=True)
            target.write_bytes(same.read_bytes())
            ok.append(f["file"])
            continue
        for url in candidates(f):
            try:
                data = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60).read()
            except Exception:
                continue
            if hashlib.sha256(data).hexdigest() == f["sha256"]:
                dest.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
                ok.append(f["file"])
                break
        else:
            missing.append(f["file"])
    print(f"verified {len(ok)}, not found at a pinned hash {len(missing)}")
    for name in missing:
        print("  missing:", name)
    return 0 if not missing else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
