import json

from scripts.verify_irs_manifest import MANIFEST, verify
from taxora.reference_files import reference_path


def test_committed_irs_manifest_matches_reference_archive():
    assert verify() == []
    manifest = json.loads(MANIFEST.read_text(encoding="utf8"))
    names = {entry["file"] for entry in manifest["files"]}
    assert {"f1120h--2025.pdf", "i1120h--2025.pdf", "f1120--2025.pdf"} <= names
    assert len(names) == len(manifest["files"])


def test_manifest_is_packaged_in_git():
    assert MANIFEST.is_file()
    assert MANIFEST.parent.name == "data"


def test_manifest_rejects_changed_pdf(tmp_path):
    manifest = json.loads(MANIFEST.read_text(encoding="utf8"))
    for entry in manifest["files"]:
        source = reference_path(*manifest["archive"].split("/"), entry["file"])
        destination = tmp_path / entry["file"]
        destination.write_bytes(source.read_bytes())
    target = tmp_path / "f1120h--2025.pdf"
    target.write_bytes(target.read_bytes() + b"tampered")
    assert "hash mismatch: f1120h--2025.pdf" in verify(tmp_path)


def test_manifest_rejects_new_unreviewed_pdf(tmp_path):
    manifest = json.loads(MANIFEST.read_text(encoding="utf8"))
    for entry in manifest["files"]:
        source = reference_path(*manifest["archive"].split("/"), entry["file"])
        (tmp_path / entry["file"]).write_bytes(source.read_bytes())
    (tmp_path / "newform--2025.pdf").write_bytes(b"pdf")
    assert "unmanifested: newform--2025.pdf" in verify(tmp_path)
