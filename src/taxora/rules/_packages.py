"""Loading JSON rule files from the hash-pinned year packages shipped with Taxora."""

from __future__ import annotations

import json
from importlib import resources
from pathlib import Path

from ..years import PackageRegistry, YearPackage

_REGISTRY = PackageRegistry()


def package_dir(year: int, jurisdiction: str = "US") -> Path:
    return Path(str(resources.files("taxora") / "packages" / jurisdiction / str(year)))


def years_with(filename: str, jurisdiction: str = "US") -> list[int]:
    root = Path(str(resources.files("taxora") / "packages" / jurisdiction))
    return sorted(int(p.name) for p in root.iterdir() if (p / filename).is_file())


def load_json(year: int, filename: str, jurisdiction: str = "US", directory: Path | None = None) -> tuple[dict, YearPackage]:
    """Read ``filename`` from the year's package, verifying the manifest and the file's pinned hash."""
    pkg = PackageRegistry().install_dir(directory or package_dir(year, jurisdiction))
    return json.loads(pkg.read(filename)), pkg
