"""Drafts and approved filing copies in the app: the terminal command of taxora.filing_approval, called for you."""
import contextlib
import io
import shutil
import sys
from pathlib import Path

from taxora_web import method

from taxora import filing_approval
from taxora.reference_files import reference_path

OUT = Path("/tmp/out")


def _provide_blanks():
    """In the browser the official PDFs arrive as downloads; put them where the engine looks."""
    if sys.platform != "emscripten":
        return
    source = Path("/tmp/forms2025")
    target = reference_path("federal", "irs", "2025")
    target.mkdir(parents=True, exist_ok=True)
    for pdf in source.glob("*.pdf"):
        shutil.copyfile(pdf, target / pdf.name)


def _place(blanks):
    """Copy uploaded state blanks to the pinned names, matched by SHA-256, and return their folder."""
    from hashlib import sha256

    from taxora import print_states

    pins = {d["sha256"]: (code, d["file"]) for found in print_states._maps().values() for d in found
            for code in [d["form"].split()[0]]}
    folder = OUT / "blanks"
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    for path in blanks:
        data = Path(path).read_bytes()
        digest = sha256(data).hexdigest()
        if digest not in pins:
            raise ValueError(f"{Path(path).name} is not one of the official 2025 PDFs Taxora prints on.")
        code, name = pins[digest]
        (folder / name).write_bytes(data)
        if sys.platform == "emscripten":
            home = reference_path("state-local", f"US-{code}", "2025")
            home.mkdir(parents=True, exist_ok=True)
            (home / name).write_bytes(data)
    return folder


@method
def filing_copy(form, text, reviewer="", digest="", blanks=()):
    """A stamped draft, or with `reviewer` and the draft's `digest` the copy to mail."""
    if reviewer and not digest:
        raise ValueError("Make and check a draft first, then approve it.")
    OUT.mkdir(parents=True, exist_ok=True)
    _provide_blanks()
    source, target = OUT / "filing.json", OUT / "filing.pdf"
    source.write_text(text, encoding="utf-8")
    argv = ["--form", form, str(source), str(target)]
    if blanks:
        folder = _place(blanks)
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
        raise ValueError(err.getvalue().strip() or "No copy was made.")
    said = out.getvalue()
    message = " ".join(line for line in said.splitlines()
                       if not line.startswith(("Draft written", "Digest:", "Filing copy written", "Review the draft"))
                       ).strip()
    if said.startswith("Filing copy written"):
        message = said.split(". ", 1)[1].strip() if ". " in said.split("\n")[0] else message
    found = said.split("Digest: ")
    return {"path": str(target), "digest": found[1].split()[0] if len(found) > 1 else "", "message": message}
