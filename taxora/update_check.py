"""Offline-safe update manifest checks for Taxora.

The manifest names a later version, an HTTPS download URL and the expected SHA-256
of the installer. Checking never installs or starts anything: it compares versions
and verifies downloaded bytes so the caller can show a reviewed update prompt.
"""
from __future__ import annotations
from taxora.diagnostics import DiagnosticError

import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

SCHEMA = "taxora/update-manifest/1"
SEMVER = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")
DIGEST = re.compile(r"^[0-9a-f]{64}$")
ALLOWED_KEYS = {"schema", "version", "url", "sha256", "size", "notes", "released_at"}


class UpdateError(DiagnosticError):
    default_form = 'Update check'
    default_fix = 'Use a MAJOR.MINOR.PATCH version and update manifest fields named in the message.'
    pass


def parse_version(value: str) -> tuple[int, int, int]:
    if not isinstance(value, str):
        raise UpdateError("Version must be a string in MAJOR.MINOR.PATCH form.")
    match = SEMVER.fullmatch(value)
    if match is None:
        raise UpdateError(f"Unsupported version {value!r}; use MAJOR.MINOR.PATCH.")
    return tuple(int(part) for part in match.groups())


def _https_url(value):
    if not isinstance(value, str) or not value.strip():
        raise UpdateError("Update URL must be a non-empty HTTPS URL.")
    parts = urlsplit(value)
    if parts.scheme.lower() != "https" or not parts.hostname:
        raise UpdateError("Update URL must use HTTPS with a host.")
    if parts.username is not None or parts.password is not None:
        raise UpdateError("Update URL must not contain credentials.")
    return value


def validate_manifest(manifest: dict) -> dict:
    """Validate and return a normalized copy of a release manifest."""
    if not isinstance(manifest, dict):
        raise UpdateError("Update manifest must be an object.")
    unknown = sorted(set(manifest) - ALLOWED_KEYS)
    if unknown:
        raise UpdateError("Unknown manifest fields: " + ", ".join(unknown) + ".")
    version = manifest.get("version")
    parse_version(version)
    url = _https_url(manifest.get("url"))
    digest = manifest.get("sha256")
    if not isinstance(digest, str) or DIGEST.fullmatch(digest) is None:
        raise UpdateError("Update sha256 must be 64 lowercase hex characters.")
    size = manifest.get("size")
    if size is not None and (type(size) is not int or size < 0):
        raise UpdateError("Update size must be a non-negative whole number of bytes.")
    schema = manifest.get("schema", SCHEMA)
    if schema != SCHEMA:
        raise UpdateError("Unsupported update manifest schema.")
    notes = manifest.get("notes")
    if notes is not None and not isinstance(notes, str):
        raise UpdateError("Update notes must be text.")
    released_at = manifest.get("released_at")
    if released_at is not None and not isinstance(released_at, str):
        raise UpdateError("Update released_at must be text.")
    out = {"schema": schema, "version": version, "url": url, "sha256": digest}
    if size is not None:
        out["size"] = size
    if notes is not None:
        out["notes"] = notes
    if released_at is not None:
        out["released_at"] = released_at
    return out


def check_update(current_version: str, manifest: dict) -> dict:
    """Compare the installed version with a validated manifest; no download occurs."""
    current = parse_version(current_version)
    release = validate_manifest(manifest)
    available = parse_version(release["version"]) > current
    return {"current": current_version, "latest": release["version"],
            "update_available": available, "manifest": release}


def verify_asset(manifest: dict, data: bytes) -> dict:
    """Verify downloaded installer bytes against the manifest hash and optional size."""
    release = validate_manifest(manifest)
    if not isinstance(data, (bytes, bytearray)):
        raise UpdateError("Downloaded update data must be bytes.")
    if "size" in release and len(data) != release["size"]:
        raise UpdateError("Downloaded update size does not match the manifest.")
    actual = hashlib.sha256(data).hexdigest()
    if actual != release["sha256"]:
        raise UpdateError("Downloaded update SHA-256 does not match the manifest.")
    return {"verified": True, "sha256": actual, "size": len(data),
            "version": release["version"]}


def prepare_update(current_version: str, manifest: dict, *, data=None) -> dict:
    """Return a review-only update plan. Never installs, writes or executes the asset."""
    plan = check_update(current_version, manifest)
    plan["asset_verified"] = False
    if data is not None:
        plan["asset"] = verify_asset(plan["manifest"], data)
        plan["asset_verified"] = True
    plan["action"] = "prompt_user" if plan["update_available"] else "none"
    return plan


def load_manifest(path) -> dict:
    """Read a JSON manifest file and validate it."""
    try:
        raw = Path(path).read_text(encoding="utf-8")
        manifest = json.loads(raw)
    except (OSError, ValueError) as exc:
        raise UpdateError("Could not read update manifest: " + str(exc)) from None
    return validate_manifest(manifest)
