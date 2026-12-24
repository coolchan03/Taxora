"""Verify archived 2025 IRS PDFs against the committed byte/hash manifest."""
import argparse
import hashlib
import json
from pathlib import Path

from taxora.reference_files import reference_path

MANIFEST = Path(__file__).resolve().parents[1] / "data" / "irs-2025-pdf-sha256.json"
NICHE_MANIFEST = MANIFEST.with_name("irs-niche-2025-pdf-sha256.json")  # same archive folder
GENERATED_BY = "federal/irs/2025 PDFs, SHA-256 verified 2026-12-15"

def verify(root=None):
    manifest = json.loads(MANIFEST.read_text(encoding="utf8"))
    base = Path(root) if root else reference_path(*manifest["archive"].split("/"))
    problems = []
    items = manifest["files"] + json.loads(NICHE_MANIFEST.read_text(encoding="utf8"))["files"]
    expected = {item["file"] for item in items}
    for item in items:
        path = base / item["file"]
        if not path.is_file():
            problems.append(f"missing: {item['file']}")
            continue
        digest = hashlib.sha256()
        size = 0
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
                size += len(block)
        if size != item["bytes"] or digest.hexdigest() != item["sha256"]:
            problems.append(f"hash mismatch: {item['file']}")
    unexpected = sorted(p.name for p in base.glob("*.pdf") if "2025" in p.name
                        and p.name not in expected
                        and not any(x in p.name.lower() for x in ("fresh", "current", "reference", "draft", "rev")))
    problems.extend(f"unmanifested: {name}" for name in unexpected)
    return problems


def manifest_hash(filename):
    manifest = json.loads(MANIFEST.read_text(encoding="utf8"))
    for item in manifest["files"]:
        if item["file"] == filename:
            return item["sha256"]
    raise KeyError(f"{filename} is not pinned in the IRS PDF manifest")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, help="Directory containing the IRS PDFs")
    args = parser.parse_args()
    errors = verify(args.root)
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"Verified {len(json.loads(MANIFEST.read_text(encoding='utf8'))['files'])} IRS PDFs.")
