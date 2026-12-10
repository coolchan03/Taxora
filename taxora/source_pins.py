"""Read-only SHA-256 verification for locally retained authority artifacts.

An unavailable or mismatched local file remains UNVERIFIED; catalog claims alone never
upgrade a source. Path resolution is confined to the caller-provided verification root.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path


_SHA256 = re.compile(r"^[0-9a-f]{64}$")


def load_source_pins(path: str | Path) -> dict:
    """Load a source-pin catalog while validating its top-level contract."""
    with Path(path).open("r", encoding="utf-8") as stream:
        catalog = json.load(stream)
    if (type(catalog) is not dict
            or catalog.get("schema") != "taxora.source-pins.v1"
            or type(catalog.get("sources")) is not list):
        raise ValueError("Source-pin catalog must use taxora.source-pins.v1 and contain a sources list.")
    ids = []
    for source in catalog["sources"]:
        if type(source) is not dict:
            raise ValueError("Source-pin catalog entries must be objects.")
        source_id = source.get("id")
        if type(source_id) is not str or not source_id.strip():
            raise ValueError("Every source-pin entry requires an identifier.")
        ids.append(source_id)
    if len(set(ids)) != len(ids):
        raise ValueError("Source-pin catalog contains duplicate identifiers.")
    return catalog


def verify_source_pin(source: dict, *, base_dir: str | Path = ".") -> dict:
    """Hash one available local artifact and return verified or unverified evidence."""
    if type(source) is not dict:
        return {"verified": False, "status": "UNVERIFIED", "reason": "invalid pin metadata"}
    expected = source.get("sha256")
    reference = source.get("local_reference")
    size = source.get("bytes")
    if (type(expected) is not str or not _SHA256.fullmatch(expected)
            or type(reference) is not str or not reference.strip()
            or (size is not None and (type(size) is not int or size < 0))):
        return {"verified": False, "status": "UNVERIFIED", "reason": "invalid pin metadata"}
    root = Path(base_dir).resolve()
    path = (root / reference).resolve()
    try:
        path.relative_to(root)
    except ValueError:
        return {"verified": False, "status": "UNVERIFIED",
                "reason": "source path escapes verification root"}
    if not path.is_file():
        return {"verified": False, "status": "UNVERIFIED",
                "reason": "source is not readable", "path": str(path)}
    if size is not None and path.stat().st_size != size:
        return {"verified": False, "status": "UNVERIFIED",
                "reason": "byte count mismatch", "path": str(path)}
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    verified = digest.hexdigest() == expected
    return {"verified": verified, "status": "VERIFIED" if verified else "UNVERIFIED",
            "reason": "sha256 matches" if verified else "sha256 mismatch",
            "path": str(path)}


def verify_catalog(catalog: dict, *, base_dir: str | Path = ".") -> list[dict]:
    """Return independent local hash-verification evidence for each catalog source."""
    if type(catalog) is not dict or type(catalog.get("sources")) is not list:
        raise ValueError("Source-pin catalog must contain a sources list.")
    return [verify_source_pin(source, base_dir=base_dir) for source in catalog["sources"]]
