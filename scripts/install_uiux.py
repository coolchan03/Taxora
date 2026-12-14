"""Install the reviewed UI UX Pro Max skill from its pinned local archive."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

PIN = "8dcc92c1970fa40d204dcdcce42bda9862371501"
WRAPPER = '"""Run pinned UI UX Pro Max directly from its acquired archive.\nOriginal scripts/data are unchanged. Read-only ZIP access avoids thousands of\nsmall-file writes on the shared external drive. All writes remain normal files.\n"""\nimport argparse\nimport hashlib\nimport builtins\nimport io\nimport os\nfrom pathlib import Path\nimport runpy\nimport sys\nfrom types import SimpleNamespace\nimport zipfile\n\nPIN = "8dcc92c1970fa40d204dcdcce42bda9862371501"\nparser = argparse.ArgumentParser(add_help=False)\nparser.add_argument("--archive")\noptions, remaining = parser.parse_known_args()\narchives = Path(r"P:\\AI Projects\\Taxora\\.artifacts\\upstream\\archives")\ncandidates = [Path(options.archive)] if options.archive else list(archives.glob("*ui-ux-pro-max*.zip"))\nif len(candidates) != 1:\n    raise SystemExit("Provide --archive with the pinned UI UX Pro Max ZIP.")\narchive = candidates[0].resolve()\nEXPECTED_ARCHIVE_SHA256 = "__ARCHIVE_SHA256__"\nif len(EXPECTED_ARCHIVE_SHA256) != 64:\n    raise SystemExit("Install the pinned skill before running its archive wrapper.")\ndigest = hashlib.sha256()\nwith archive.open("rb") as stream:\n    for block in iter(lambda: stream.read(1024 * 1024), b""):\n        digest.update(block)\nif digest.hexdigest() != EXPECTED_ARCHIVE_SHA256:\n    raise SystemExit("UI UX Pro Max archive hash differs from the reviewed installation.")\nz = zipfile.ZipFile(archive)\nroots = {name.split("/", 1)[0] for name in z.namelist()}\nif len(roots) != 1 or not next(iter(roots)).endswith(PIN):\n    raise SystemExit("UI UX Pro Max archive revision does not match the pin.")\nprefix = archive.as_posix() + "/"\noriginal_open, original_io_open = builtins.open, io.open\noriginal_stat = Path.stat\noriginal_link = os.link\n\ndef member(path):\n    try:\n        name = os.fspath(path).replace("\\\\", "/")\n    except TypeError:\n        return None\n    if name.lower().startswith(prefix.lower()):\n        result = name[len(prefix):]\n        if ".." in result.split("/"):\n            raise ValueError("Unsafe archive path.")\n        return result\n    return None\n\ndef read_open(path, mode="r", *args, **kwargs):\n    item = member(path)\n    if item is None:\n        return original_open(path, mode, *args, **kwargs)\n    if any(flag in mode for flag in "wax+"):\n        raise PermissionError("Pinned skill archive is read-only.")\n    info = z.getinfo(item)\n    if info.file_size > 8_000_000:\n        raise ValueError("Unexpected oversized skill resource.")\n    data = z.read(item)\n    if "b" in mode:\n        return io.BytesIO(data)\n    encoding = kwargs.get("encoding") or (args[1] if len(args) > 1 else None) or "utf-8"\n    return io.StringIO(data.decode(encoding))\n\ndef archive_stat(path, *args, **kwargs):\n    item = member(path)\n    if item is None:\n        return original_stat(path, *args, **kwargs)\n    try:\n        info = z.getinfo(item)\n    except KeyError:\n        raise FileNotFoundError(str(path)) from None\n    return SimpleNamespace(st_mtime_ns=info.CRC, st_size=info.file_size, st_mode=0o100444)\n\n\ndef publish_link(source, destination, *args, **kwargs):\n    """Keep no-overwrite publication on Windows filesystems without hard links."""\n    try:\n        return original_link(source, destination, *args, **kwargs)\n    except OSError as exc:\n        source_path, destination_path = Path(source), Path(destination)\n        if (os.name != "nt" or getattr(exc, "winerror", None) not in (1, 50)\n                or args or kwargs\n                or source_path.suffix != ".tmp"\n                or source_path.parent != destination_path.parent\n                or destination_path.drive.upper() != "D:"\n                or "design-system" not in destination_path.parts):\n            raise\n        # On Windows rename fails if destination already exists. The original\n        # generator already flushed/fsynced this temporary file in the same directory.\n        return os.rename(source, destination)\n\nbuiltins.open = read_open\nio.open = read_open\nPath.stat = archive_stat\nos.link = publish_link\nsys.path.insert(0, str(archive) + "/" + next(iter(roots)) + "/src/ui-ux-pro-max/scripts")\nsys.argv = ["search.py", *remaining]\ntry:\n    runpy.run_module("search", run_name="__main__")\nfinally:\n    builtins.open, io.open, Path.stat = original_open, original_io_open, original_stat\n    os.link = original_link\n    z.close()\n'
def install(project, acquired):
    project, acquired = Path(project).resolve(), Path(acquired).resolve()
    if project.drive.upper() != "D:" or acquired.drive.upper() != "D:":
        raise ValueError("Taxora project and acquired dependencies must remain on D:.")
    metadata_file = acquired / "metadata" / "nextlevelbuilder--ui-ux-pro-max-skill-acquisition.json"
    metadata = json.loads(metadata_file.read_text(encoding="utf-8"))
    if metadata.get("revision") != PIN:
        raise ValueError("Acquisition metadata does not match the reviewed UI skill revision.")
    archive = Path(metadata["archive_path"])
    actual = hashlib.sha256(archive.read_bytes()).hexdigest()
    if actual != metadata["archive_sha256"]:
        raise ValueError("UI skill archive failed SHA-256 validation.")
    target = project / ".claude" / "skills" / "ui-ux-pro-max"
    (target / "scripts").mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as z:
        roots = {name.split("/", 1)[0] for name in z.namelist()}
        if len(roots) != 1 or not next(iter(roots)).endswith(PIN):
            raise ValueError("Archive root does not match the pinned revision.")
        root = next(iter(roots))
        for suffix, destination in (
            (".claude/skills/ui-ux-pro-max/SKILL.md", target / "SKILL.md"),
            ("LICENSE", target / "LICENSE"),
            (".claude/skills/ui-ux-pro-max/references/quick-reference.md", target / "references" / "quick-reference.md"),
            (".claude/skills/ui-ux-pro-max/references/pro-rules.md", target / "references" / "pro-rules.md"),
        ):
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(z.read(root + "/" + suffix))
    (target / "scripts" / "search.py").write_text(
        WRAPPER.replace("__ARCHIVE_SHA256__", actual), encoding="utf-8")
    (target / "INSTALLATION.json").write_text(json.dumps({
        "repository": "https://github.com/nextlevelbuilder/ui-ux-pro-max-skill",
        "revision": PIN, "archive_sha256": actual, "archive_path": str(archive),
        "method": "unchanged original scripts and data executed from read-only pinned ZIP",
        "license": "MIT", "network_required_at_run_time": False,
    }, indent=2) + "\n", encoding="utf-8")
    print("UIUX_INSTALLED", target, actual, flush=True)
    return target
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--acquired", type=Path, default=Path(r"D:\AI Projects\Taxora\.artifacts\upstream"))
    args = parser.parse_args()
    install(args.project, args.acquired)
