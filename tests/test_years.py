import json

import pytest

from taxora.years import (
    PackageError,
    PackageRegistry,
    YearError,
    build_manifest,
    validate_tax_year,
)


def make_pkg(tmp_path, name="pkg", year=2023, jurisdiction="US", version="1.0.0", content=b"synthetic"):
    root = tmp_path / name
    (root / "rules").mkdir(parents=True)
    (root / "rules" / "example.json").write_bytes(content)
    manifest = build_manifest(root, year=year, jurisdiction=jurisdiction, version=version)
    (root / "manifest.json").write_text(json.dumps(manifest))
    return root


def test_year_bounds():
    assert validate_tax_year(2010) == 2010
    with pytest.raises(YearError):
        validate_tax_year(2009)
    with pytest.raises(YearError):
        validate_tax_year(2030, latest=2025)
    with pytest.raises(YearError):
        validate_tax_year("2020")
    with pytest.raises(YearError):
        validate_tax_year(True)


def test_install_and_read(tmp_path):
    reg = PackageRegistry()
    pkg = reg.install_dir(make_pkg(tmp_path))
    assert pkg.read("rules/example.json") == b"synthetic"
    assert reg.get(2023, "US") is pkg
    assert reg.latest_year("US") == 2023


def test_tamper_detected_on_read(tmp_path):
    root = make_pkg(tmp_path)
    pkg = PackageRegistry().install_dir(root)
    (root / "rules" / "example.json").write_bytes(b"changed")
    with pytest.raises(PackageError):
        pkg.read("rules/example.json")


def test_tamper_detected_on_install(tmp_path):
    root = make_pkg(tmp_path)
    (root / "rules" / "example.json").write_bytes(b"changed")
    with pytest.raises(PackageError):
        PackageRegistry().install_dir(root)


def test_manifest_hash_checked(tmp_path):
    root = make_pkg(tmp_path)
    m = json.loads((root / "manifest.json").read_text())
    m["version"] = "1.0.1"
    (root / "manifest.json").write_text(json.dumps(m))
    with pytest.raises(PackageError):
        PackageRegistry().install_dir(root)


def test_immutable_identity(tmp_path):
    reg = PackageRegistry()
    reg.install_dir(make_pkg(tmp_path, "a"))
    reg.install_dir(make_pkg(tmp_path, "a2"))  # identical content is idempotent
    assert len(reg) == 1
    with pytest.raises(PackageError):
        reg.install_dir(make_pkg(tmp_path, "b", content=b"different"))


def test_newest_version_wins(tmp_path):
    reg = PackageRegistry()
    reg.install_dir(make_pkg(tmp_path, "a", version="1.2.0"))
    reg.install_dir(make_pkg(tmp_path, "b", version="1.10.0", content=b"x"))
    assert reg.get(2023, "US").version == "1.10.0"
    assert reg.get(2023, "US", "1.2.0").version == "1.2.0"


def test_rejects_pre_2010_and_bad_jurisdiction(tmp_path):
    with pytest.raises(YearError):
        make_pkg(tmp_path, year=2009)
    with pytest.raises(PackageError):
        make_pkg(tmp_path, "j", jurisdiction="Texas")
    assert make_pkg(tmp_path, "local", jurisdiction="US-LA-ORLEANS")
