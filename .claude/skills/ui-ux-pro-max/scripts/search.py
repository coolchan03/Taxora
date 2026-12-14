"""Run pinned UI UX Pro Max directly from its acquired archive.
Original scripts/data are unchanged. Read-only ZIP access avoids thousands of
small-file writes on the shared external drive. All writes remain normal files.
"""
import argparse
import hashlib
import builtins
import io
import os
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace
import zipfile

PIN = "8dcc92c1970fa40d204dcdcce42bda9862371501"
parser = argparse.ArgumentParser(add_help=False)
parser.add_argument("--archive")
options, remaining = parser.parse_known_args()
archives = Path(r"P:\AI Projects\Taxora\.artifacts\upstream\archives")
candidates = [Path(options.archive)] if options.archive else list(archives.glob("*ui-ux-pro-max*.zip"))
if len(candidates) != 1:
    raise SystemExit("Provide --archive with the pinned UI UX Pro Max ZIP.")
archive = candidates[0].resolve()
EXPECTED_ARCHIVE_SHA256 = "3290332295ff6734311751f1432c63df83f0c4c21bb438987776dd1eed1f7740"
if len(EXPECTED_ARCHIVE_SHA256) != 64:
    raise SystemExit("Install the pinned skill before running its archive wrapper.")
digest = hashlib.sha256()
with archive.open("rb") as stream:
    for block in iter(lambda: stream.read(1024 * 1024), b""):
        digest.update(block)
if digest.hexdigest() != EXPECTED_ARCHIVE_SHA256:
    raise SystemExit("UI UX Pro Max archive hash differs from the reviewed installation.")
z = zipfile.ZipFile(archive)
roots = {name.split("/", 1)[0] for name in z.namelist()}
if len(roots) != 1 or not next(iter(roots)).endswith(PIN):
    raise SystemExit("UI UX Pro Max archive revision does not match the pin.")
prefix = archive.as_posix() + "/"
original_open, original_io_open = builtins.open, io.open
original_stat = Path.stat
original_link = os.link

def member(path):
    try:
        name = os.fspath(path).replace("\\", "/")
    except TypeError:
        return None
    if name.lower().startswith(prefix.lower()):
        result = name[len(prefix):]
        if ".." in result.split("/"):
            raise ValueError("Unsafe archive path.")
        return result
    return None

def read_open(path, mode="r", *args, **kwargs):
    item = member(path)
    if item is None:
        return original_open(path, mode, *args, **kwargs)
    if any(flag in mode for flag in "wax+"):
        raise PermissionError("Pinned skill archive is read-only.")
    info = z.getinfo(item)
    if info.file_size > 8_000_000:
        raise ValueError("Unexpected oversized skill resource.")
    data = z.read(item)
    if "b" in mode:
        return io.BytesIO(data)
    encoding = kwargs.get("encoding") or (args[1] if len(args) > 1 else None) or "utf-8"
    return io.StringIO(data.decode(encoding))

def archive_stat(path, *args, **kwargs):
    item = member(path)
    if item is None:
        return original_stat(path, *args, **kwargs)
    try:
        info = z.getinfo(item)
    except KeyError:
        raise FileNotFoundError(str(path)) from None
    return SimpleNamespace(st_mtime_ns=info.CRC, st_size=info.file_size, st_mode=0o100444)


def publish_link(source, destination, *args, **kwargs):
    """Keep no-overwrite publication on Windows filesystems without hard links."""
    try:
        return original_link(source, destination, *args, **kwargs)
    except OSError as exc:
        source_path, destination_path = Path(source), Path(destination)
        if (os.name != "nt" or getattr(exc, "winerror", None) not in (1, 50)
                or args or kwargs
                or source_path.suffix != ".tmp"
                or source_path.parent != destination_path.parent
                or destination_path.drive.upper() != "P:"
                or "design-system" not in destination_path.parts):
            raise
        # On Windows rename fails if destination already exists. The original
        # generator already flushed/fsynced this temporary file in the same directory.
        return os.rename(source, destination)

builtins.open = read_open
io.open = read_open
Path.stat = archive_stat
os.link = publish_link
sys.path.insert(0, str(archive) + "/" + next(iter(roots)) + "/src/ui-ux-pro-max/scripts")
sys.argv = ["search.py", *remaining]
try:
    runpy.run_module("search", run_name="__main__")
finally:
    builtins.open, io.open, Path.stat = original_open, original_io_open, original_stat
    os.link = original_link
    z.close()
