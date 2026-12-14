#!/usr/bin/env python3
"""Acquire, pin and license-screen the upstream candidates in UPSTREAM_MANIFEST.json.

Run this on a machine with git and network access, from the repository root:

    python tools/pin_upstreams.py            # clone/fetch into upstream/ and pin
    python tools/pin_upstreams.py --dry-run  # show what would happen

What it does, per candidate:
  * shallow-clones into ``upstream/<owner>__<name>`` (ignored by Git) or fetches
    if already present — upstream code stays isolated and is never executed;
  * records the exact commit SHA of the default branch as ``revision``;
  * finds LICENSE/COPYING files and makes a *preliminary* SPDX guess from the
    text, recorded as ``license_detected``.

``license_review`` stays "pending" until a person confirms the license and its
compatibility (see docs/UPSTREAM_AUDIT.md). The detection here is a screening
aid, not a legal review.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "UPSTREAM_MANIFEST.json"
UPSTREAM = ROOT / "upstream"

_SIGNATURES = [
    ("AGPL-3.0", r"GNU AFFERO GENERAL PUBLIC LICENSE"),
    ("LGPL-3.0", r"GNU LESSER GENERAL PUBLIC LICENSE\s+Version 3"),
    ("LGPL-2.1", r"GNU LESSER GENERAL PUBLIC LICENSE\s+Version 2\.1"),
    ("GPL-3.0", r"GNU GENERAL PUBLIC LICENSE\s+Version 3"),
    ("GPL-2.0", r"GNU GENERAL PUBLIC LICENSE\s+Version 2"),
    ("MPL-2.0", r"Mozilla Public License,?\s+Version 2\.0"),
    ("Apache-2.0", r"Apache License,?\s+Version 2\.0"),
    ("BSD-3-Clause", r"Neither the name of"),
    ("BSD-2-Clause", r"Redistribution and use in source and binary forms"),
    ("MIT", r"Permission is hereby granted, free of charge"),
    ("ISC", r"Permission to use, copy, modify, and/or distribute this software"),
    ("CC0-1.0", r"CC0 1\.0 Universal"),
    ("Unlicense", r"This is free and unencumbered software released into the public domain"),
]


def detect_license(text: str) -> str:
    for spdx, pattern in _SIGNATURES:
        if re.search(pattern, text, re.I):
            return spdx
    return "unknown"


def slug(url: str) -> str:
    m = re.match(r"https://github\.com/([^/]+)/([^/]+?)(?:\.git)?/?$", url)
    if not m:
        raise ValueError(f"unsupported repository URL: {url}")
    return f"{m.group(1)}__{m.group(2)}"


def git(*args: str, cwd: Path | None = None) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def acquire(url: str, dest: Path) -> str:
    if (dest / ".git").exists():
        git("fetch", "--depth", "1", "origin", "HEAD", cwd=dest)
        git("checkout", "--detach", "FETCH_HEAD", cwd=dest)
    else:
        git("clone", "--depth", "1", "--no-tags", url, str(dest))
    return git("rev-parse", "HEAD", cwd=dest)


def license_files(dest: Path) -> list[Path]:
    return sorted(p for p in dest.iterdir() if p.is_file() and re.match(r"(LICEN[CS]E|COPYING)", p.name, re.I))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    manifest = json.loads(MANIFEST.read_text("utf-8"))
    UPSTREAM.mkdir(exist_ok=True)
    failures = 0
    for repo in manifest["repositories"]:
        dest = UPSTREAM / slug(repo["url"])
        if args.dry_run:
            print(f"would pin {repo['url']} -> {dest.relative_to(ROOT)}")
            continue
        try:
            repo["revision"] = acquire(repo["url"], dest)
        except subprocess.CalledProcessError as exc:
            failures += 1
            print(f"FAILED {repo['url']}: {exc.stderr.strip()}", file=sys.stderr)
            continue
        files = license_files(dest)
        detected = sorted({detect_license(p.read_text("utf-8", errors="replace")) for p in files}) or ["none-found"]
        repo["license_files"] = [p.name for p in files]
        repo["license_detected"] = detected
        repo.setdefault("license_review", "pending")
        print(f"{repo['url']}  {repo['revision'][:12]}  {', '.join(detected)}")
    if not args.dry_run:
        manifest["status"] = "pinned; license review pending" if not failures else "partially pinned"
        MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", "utf-8")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
