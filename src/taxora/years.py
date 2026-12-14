"""Tax-year scope and immutable year packages.

Taxora supports tax years 2010 onward only (MASTER_PLAN.md). Rules for each
year ship as a *year package*: a manifest plus content files whose SHA-256
hashes are pinned in the manifest. A package is immutable once published —
the registry refuses a second package with the same identity but different
content, and loading fails if any file no longer matches its pinned hash.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping

__all__ = [
    "FIRST_SUPPORTED_YEAR",
    "YearError",
    "PackageError",
    "validate_tax_year",
    "YearPackage",
    "PackageRegistry",
    "build_manifest",
]

FIRST_SUPPORTED_YEAR = 2010

_JURISDICTION = re.compile(r"^(US|US-[A-Z]{2}|US-[A-Z]{2}-[A-Z0-9_]+)$")
_VERSION = re.compile(r"^\d+\.\d+\.\d+$")
_HEX64 = re.compile(r"^[0-9a-f]{64}$")


class YearError(ValueError):
    """Raised for tax years outside Taxora's supported range."""


class PackageError(ValueError):
    """Raised when a year package is malformed, tampered with or conflicting."""


def validate_tax_year(year: int, *, latest: int | None = None) -> int:
    """Return ``year`` if supported, else raise :class:`YearError`.

    ``latest`` is the newest year for which a package is available; callers
    pass it from the registry so that no return is opened for a year with no
    rules.
    """
    if isinstance(year, bool) or not isinstance(year, int):
        raise YearError(f"tax year must be an int, got {year!r}")
    if year < FIRST_SUPPORTED_YEAR:
        raise YearError(f"tax year {year} is before {FIRST_SUPPORTED_YEAR}; Taxora supports {FIRST_SUPPORTED_YEAR} onward only")
    if latest is not None and year > latest:
        raise YearError(f"tax year {year} has no installed year package (latest is {latest})")
    return year


def validate_jurisdiction(code: str) -> str:
    """Jurisdiction codes: ``US`` (federal), ``US-TX`` (state/DC/territory),
    ``US-LA-ORLEANS`` (local)."""
    if not isinstance(code, str) or not _JURISDICTION.match(code):
        raise PackageError(f"invalid jurisdiction code: {code!r}")
    return code


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _canonical(obj: object) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


@dataclass(frozen=True)
class YearPackage:
    year: int
    jurisdiction: str
    version: str
    files: Mapping[str, str]  # relative path -> sha256
    package_hash: str
    root: Path | None = field(default=None, compare=False)

    @property
    def identity(self) -> tuple[int, str, str]:
        return (self.year, self.jurisdiction, self.version)

    def read(self, relpath: str) -> bytes:
        """Read a content file, verifying its pinned hash every time."""
        if self.root is None:
            raise PackageError("package has no root directory")
        if relpath not in self.files:
            raise PackageError(f"{relpath!r} is not part of package {self.identity}")
        data = (self.root / relpath).read_bytes()
        if _sha256(data) != self.files[relpath]:
            raise PackageError(f"{relpath!r} does not match its pinned hash; package is tampered")
        return data


def build_manifest(root: Path, *, year: int, jurisdiction: str, version: str) -> dict:
    """Create a manifest dict for every file under ``root`` (except the manifest)."""
    validate_tax_year(year)
    validate_jurisdiction(jurisdiction)
    if not _VERSION.match(version):
        raise PackageError(f"version must be MAJOR.MINOR.PATCH, got {version!r}")
    files = {}
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        rel = path.relative_to(root).as_posix()
        if rel == "manifest.json":
            continue
        files[rel] = _sha256(path.read_bytes())
    body = {"year": year, "jurisdiction": jurisdiction, "version": version, "files": files}
    return {**body, "package_hash": _sha256(_canonical(body))}


def _parse_manifest(data: dict, root: Path | None) -> YearPackage:
    try:
        year, jurisdiction, version = data["year"], data["jurisdiction"], data["version"]
        files, package_hash = data["files"], data["package_hash"]
    except (KeyError, TypeError) as exc:
        raise PackageError(f"manifest missing field: {exc}") from exc
    try:
        validate_tax_year(year)
    except YearError as exc:
        raise PackageError(str(exc)) from exc
    validate_jurisdiction(jurisdiction)
    if not _VERSION.match(str(version)):
        raise PackageError(f"bad version {version!r}")
    if not isinstance(files, dict) or not all(isinstance(k, str) and isinstance(v, str) and _HEX64.match(v) for k, v in files.items()):
        raise PackageError("files must map paths to sha256 hex digests")
    for rel in files:
        if rel.startswith("/") or ".." in Path(rel).parts:
            raise PackageError(f"unsafe path in manifest: {rel!r}")
    body = {"year": year, "jurisdiction": jurisdiction, "version": version, "files": files}
    if _sha256(_canonical(body)) != package_hash:
        raise PackageError("package_hash does not match manifest contents")
    return YearPackage(year, jurisdiction, version, dict(files), package_hash, root)


class PackageRegistry:
    """Installed year packages, keyed by (year, jurisdiction, version)."""

    def __init__(self) -> None:
        self._packages: dict[tuple[int, str, str], YearPackage] = {}

    def install_dir(self, root: Path) -> YearPackage:
        root = Path(root)
        manifest = json.loads((root / "manifest.json").read_text("utf-8"))
        pkg = _parse_manifest(manifest, root)
        for rel in pkg.files:
            pkg.read(rel)  # verifies every hash at install time
        return self.register(pkg)

    def register(self, pkg: YearPackage) -> YearPackage:
        existing = self._packages.get(pkg.identity)
        if existing is not None:
            if existing.package_hash != pkg.package_hash:
                raise PackageError(f"package {pkg.identity} is already installed with different content; publish a new version instead")
            return existing
        self._packages[pkg.identity] = pkg
        return pkg

    def get(self, year: int, jurisdiction: str, version: str | None = None) -> YearPackage:
        matches = [p for (y, j, _), p in self._packages.items() if y == year and j == jurisdiction]
        if version is not None:
            matches = [p for p in matches if p.version == version]
        if not matches:
            raise PackageError(f"no package installed for {jurisdiction} {year}" + (f" version {version}" if version else ""))
        return max(matches, key=lambda p: tuple(int(x) for x in p.version.split(".")))

    def latest_year(self, jurisdiction: str = "US") -> int | None:
        years = [y for (y, j, _) in self._packages if j == jurisdiction]
        return max(years) if years else None

    def __len__(self) -> int:
        return len(self._packages)
