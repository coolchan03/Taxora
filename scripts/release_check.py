"""Check release consistency before tagging or building the Windows exe.

Usage: python -B scripts/release_check.py [--root PATH]
Exit code 0 when every required file and version agree, 1 with a list of errors otherwise.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

VERSION_LINE = re.compile(r'^__version__\s*=\s*"([^"]+)"\s*$', re.MULTILINE)
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
ROOT = Path(__file__).resolve().parent.parent


def check_release(root=ROOT) -> list[str]:
    root = Path(root)
    errors: list[str] = []
    version_file = root / "taxora" / "__version__.py"
    if not version_file.is_file():
        return [f"Missing version file: {version_file}"]
    text = version_file.read_text(encoding="utf-8")
    match = VERSION_LINE.search(text)
    if match is None or SEMVER.fullmatch(match.group(1)) is None:
        return ["taxora/__version__.py has no MAJOR.MINOR.PATCH __version__ string."]
    version = match.group(1)

    spec = root / "packaging" / f"taxora-{version}.spec"
    if not spec.is_file():
        errors.append(f"Missing installer spec for version {version}: {spec.name}")
    else:
        spec_text = spec.read_text(encoding="utf-8", errors="replace")
        if "__version__.py" not in spec_text:
            errors.append(f"{spec.name} does not read taxora/__version__.py.")

    notes = root / "docs" / "release-notes.md"
    if not notes.is_file():
        errors.append("Missing docs/release-notes.md.")
    else:
        first = notes.read_text(encoding="utf-8", errors="replace").splitlines()[:1]
        if not first or first[0].strip() != f"# Taxora {version} release notes":
            errors.append(f"docs/release-notes.md header does not name version {version}.")

    top_notes = root / "RELEASE_NOTES.md"
    if not top_notes.is_file():
        errors.append("Missing RELEASE_NOTES.md.")
    elif version not in top_notes.read_text(encoding="utf-8", errors="replace"):
        errors.append(f"RELEASE_NOTES.md does not mention version {version}.")

    workflow = root / ".github" / "workflows" / "windows-exe.yml"
    if not workflow.is_file():
        errors.append("Missing .github/workflows/windows-exe.yml.")
    else:
        flow = workflow.read_text(encoding="utf-8", errors="replace")
        if "Taxora-*.exe" not in flow:
            errors.append("Windows workflow does not upload Taxora-*.exe.")
        if "build_windows.ps1" not in flow:
            errors.append("Windows workflow does not call packaging/build_windows.ps1.")

    build_script = root / "packaging" / "build_windows.ps1"
    if not build_script.is_file():
        errors.append("Missing packaging/build_windows.ps1.")
    else:
        build_text = build_script.read_text(encoding="utf-8", errors="replace")
        if "__version__.py" not in build_text and "taxora.__version__" not in build_text:
            errors.append("build_windows.ps1 does not read taxora/__version__.py.")

    pin_files = sorted((root / "data").glob("*-sha256.json")) if (root / "data").is_dir() else []
    if not pin_files:
        errors.append("No data/*-sha256.json source pin manifests found.")
    required_pin = root / "data" / "irs-2025-pdf-sha256.json"
    if not required_pin.is_file():
        errors.append("Missing data/irs-2025-pdf-sha256.json.")
    for pin in ([required_pin] if required_pin.is_file() else []):
        try:
            value = json.loads(pin.read_text(encoding="utf-8"))
        except ValueError:
            errors.append(f"Invalid JSON in {pin.name}.")
            continue
        if not value:
            errors.append(f"Source pin manifest is empty: {pin.name}.")
    return errors


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Check Taxora release consistency.")
    parser.add_argument("--root", default=str(ROOT))
    args = parser.parse_args(argv)
    errors = check_release(args.root)
    if errors:
        print("Release check failed:")
        for error in errors:
            print(" - " + error)
        return 1
    print("Release check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
