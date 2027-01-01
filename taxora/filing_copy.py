"""Make a filing copy from inside an app (desktop or web): taxora.filing_approval, called for you."""
import contextlib
import io
import shutil
import sys
import tempfile
from hashlib import sha256
from pathlib import Path

from taxora import filing_approval
from taxora.diagnostics import refuse
from taxora.reference_files import reference_path

RETURNS = (("1040", "Federal 1040 (single, married filing jointly or head of household)"), ("1065", "Federal 1065"),
           ("1120", "Federal 1120"), ("1120h", "Federal 1120-H"), ("1120s", "Federal 1120-S"),
           ("ms-80-105", "Mississippi 80-105"), ("la-it540", "Louisiana IT-540"), ("state", "Other state form"))


def _no(message):
    return refuse("Filing copy", "Filing copy", message, "Correct the choice named in the message, then try again.")


def place(blanks, folder):
    """Copy chosen state blanks to their pinned names, matched by SHA-256, and return the folder."""
    from taxora import print_states

    pins = {d["sha256"]: (d["form"].split()[0], d["file"]) for found in print_states._maps().values() for d in found}
    folder = Path(folder)
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    for path in blanks:
        data = Path(path).read_bytes()
        digest = sha256(data).hexdigest()
        if digest not in pins:
            raise _no(f"{Path(path).name} is not one of the official 2025 PDFs Taxora prints on.")
        code, name = pins[digest]
        (folder / name).write_bytes(data)
        home = reference_path("state-local", f"US-{code}", "2025") / name     # where MS and LA look
        if sys.platform == "emscripten" or not home.is_file():
            with contextlib.suppress(OSError):
                home.parent.mkdir(parents=True, exist_ok=True)
                home.write_bytes(data)
    return folder


def make(form, source, target, reviewer="", digest="", blanks=()):
    """A stamped draft, or with `reviewer` and the draft's `digest` the copy to mail."""
    if reviewer and not digest:
        raise _no("Make and check a draft first, then approve it.")
    source, target = Path(source), Path(target)
    if source.resolve() == target.resolve():
        raise _no("The output file is the input file.")
    with tempfile.TemporaryDirectory() as scratch:
        argv = ["--form", form, str(source), str(target)]
        if blanks:
            folder = place(blanks, Path(scratch) / "blanks")
            if form == "state":
                argv += ["--blanks", str(folder)]
        if reviewer:
            argv += ["--reviewer", reviewer, "--digest", digest]
        target.unlink(missing_ok=True)
        out, err = io.StringIO(), io.StringIO()
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = filing_approval.main(argv)
        except SystemExit as exc:
            code = exc.code
    if code or not target.is_file():
        raise _no(err.getvalue().strip() or "No copy was made.")
    said = out.getvalue()
    notes = [line for line in said.splitlines()
             if not line.startswith(("Draft written", "Digest:", "Filing copy written", "Review the draft"))]
    if said.startswith("Filing copy written") and ". " in said.splitlines()[0]:
        notes.insert(0, said.splitlines()[0].split(". ", 1)[1])
    found = said.split("Digest: ")
    return {"path": str(target), "digest": found[1].split()[0] if len(found) > 1 else "",
            "message": " ".join(notes).strip()}
