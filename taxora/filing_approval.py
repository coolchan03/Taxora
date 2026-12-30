"""Reviewer approval of one exact Form 1065 return, which removes the draft stamp.

The approval is bound to a digest of the entered return and the calculated result, so any
change to either (including a change in how Taxora calculates) lapses it. Nothing here
signs the return or sends it: it is signed by hand and mailed.

Usage:
    python -m taxora.filing_approval INPUT.json OUTPUT.pdf
        shows the digest to approve and writes nothing
    python -m taxora.filing_approval INPUT.json OUTPUT.pdf --reviewer NAME --digest DIGEST
        writes the filing copy
"""
import argparse
import json
from datetime import date as _date
from hashlib import sha256
from pathlib import Path

from .diagnostics import refuse

FORM = "Form 1065"
STAMPS = ("DRAFT - NOT FOR FILING - ", "DRAFT - NOT FOR FILING\n", "DRAFT - NOT FOR FILING    ",
          "DRAFT - NOT FOR FILING")


def _refuse(message, fix):
    return refuse(FORM, "approval", message, fix)


def _built(q, tax_year):
    from .form1065_return import build

    return build(q, tax_year=tax_year)


def digest_1065(q, *, tax_year=2025, header_print=None, result=None):
    """SHA-256 of everything that decides what the printed return says."""
    result = _built(q, tax_year) if result is None else result
    content = {"form": "1065", "tax_year": tax_year, "input": q, "header_print": header_print, "result": result}
    raw = json.dumps(content, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)
    return sha256(raw.encode("utf-8")).hexdigest()


def approve_1065(q, *, reviewer, date, digest, tax_year=2025, header_print=None):
    """Return the approval record for the return whose digest the reviewer checked."""
    if type(reviewer) is not str or not reviewer.strip():
        raise _refuse("The approval has no reviewer name.", "Give the name of the person who reviewed the return.")
    try:
        _date.fromisoformat(date)
    except (TypeError, ValueError):
        raise _refuse("The approval date is not a date.", "Give the review date as YYYY-MM-DD.") from None
    result = _built(q, tax_year)
    if not result.get("complete") or result.get("open_items"):
        raise _refuse("The return still has open items, so it cannot be approved.",
                      "Clear every open item, review the new draft, then approve it.")
    if digest != digest_1065(q, tax_year=tax_year, header_print=header_print, result=result):
        raise _refuse("The return has changed since it was reviewed.",
                      "Review the current draft and approve its digest.")
    return {"form": "1065", "tax_year": tax_year, "reviewer": reviewer.strip(), "date": date, "digest": digest}


def check_1065(approval, q, result, *, tax_year, header_print=None):
    """Refuse unless the approval is for exactly this return."""
    if (type(approval) is not dict or approval.get("form") != "1065" or approval.get("tax_year") != tax_year
            or not str(approval.get("reviewer", "")).strip() or not approval.get("date")):
        raise _refuse(f"This is not an approval of a {tax_year} Form 1065.",
                      "Approve this return and pass that approval.")
    if not result.get("complete") or result.get("open_items"):
        raise _refuse("The return still has open items.", "Clear them and approve the return again.")
    if approval.get("digest") != digest_1065(q, tax_year=tax_year, header_print=header_print, result=result):
        raise _refuse("The return has changed since it was approved.", "Review it again and record a new approval.")


def unstamped(value):
    """The same print values or statement lines without the draft wording; emptied boxes are left out."""
    if isinstance(value, str):
        for stamp in STAMPS:
            value = value.replace(stamp, "")
        return value
    if isinstance(value, dict):
        out = {key: unstamped(item) for key, item in value.items()}
        return {key: item for key, item in out.items() if item != ""}
    if isinstance(value, (list, tuple)):
        return type(value)(unstamped(item) for item in value)
    return value


def main(argv=None):
    from .form1065_pdf import build_1065_pdf, default_template_dir

    parser = argparse.ArgumentParser(prog="python -m taxora.filing_approval", description=__doc__.splitlines()[0])
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--reviewer")
    parser.add_argument("--digest")
    args = parser.parse_args(argv)
    q = json.loads(args.input.read_text(encoding="utf-8"))
    if not args.reviewer:
        print(f"Digest: {digest_1065(q)}")
        print("Review the draft, then run again with --reviewer NAME --digest DIGEST.")
        return 0
    approval = approve_1065(q, reviewer=args.reviewer, date=_date.today().isoformat(), digest=args.digest)
    templates = default_template_dir()
    if templates is None:
        raise _refuse("The official 2025 Form 1065 PDFs are not downloaded.",
                      "Run scripts/fetch_pinned_references.py for data/irs-2025-pdf-sha256.json.")
    _, pdf, _ = build_1065_pdf(q, templates, copy="government", approval=approval)
    args.output.write_bytes(pdf)
    print(f"Filing copy written to {args.output}. Sign it by hand before mailing.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
