"""Reviewer approval of one exact 2025 business return, which removes the draft stamp.

The approval is bound to a digest of the entered return, the calculated result and every
value and statement line that gets printed, so a change to any of them lapses it. A filing
copy is refused for a return that calls for anything this set does not print. Nothing here
signs the return or sends it: it is signed by hand and mailed.

Usage:
    python -m taxora.filing_approval [--form 1065|1120s|1120|1120h|1040|ms-80-105|la-it540|state] INPUT.json OUTPUT.pdf
        writes the stamped draft to review and shows the digest to approve
    python -m taxora.filing_approval INPUT.json OUTPUT.pdf --reviewer NAME --digest DIGEST
        writes the filing copy
"""
import argparse
import json
import sys
import re
from datetime import date as _date
from hashlib import sha256
from pathlib import Path

from .diagnostics import refuse

FORM = "Form 1065"
STAMPS = ("DRAFT - NOT FOR FILING - ", "DRAFT - NOT FOR FILING\n", "DRAFT - NOT FOR FILING    ",
          "DRAFT - NOT FOR FILING")


def _refuse(message, fix):
    return refuse(FORM, "approval", message, fix)


def signed(reviewer, date):
    """An approval names who reviewed and when."""
    if type(reviewer) is not str or not reviewer.strip():
        raise _refuse("The approval has no reviewer name.", "Give the name of the person who reviewed the return.")
    try:
        day = _date.fromisoformat(date)
    except (TypeError, ValueError):
        raise _refuse("The approval date is not a date.", "Give the review date as YYYY-MM-DD.") from None
    if day > _date.today():
        raise _refuse("The approval date is in the future.", "Give the day the return was reviewed.")


def _built(q, tax_year):
    from .form1065_return import build

    return build(q, tax_year=tax_year)


# Page 1 lines that need a form or statement this set does not print.
UNPRINTED_PAGE1 = (("cost_of_goods_sold", "line 2 needs Form 1125-A"),
                   ("ordinary_income_other_partnerships", "line 4 needs an attached statement"),
                   ("net_farm_profit", "line 5 needs Schedule F"),
                   ("other_income", "line 7 needs an attached statement"))
_ENTITY_SUFFIX = re.compile(r"(?i)^(l\.?l\.?c|l\.?l\.?p|l\.?p|inc|ltd|p\.?c|pllc|co|corp)\.?$")
_STATE_ZIP = re.compile(r"^[A-Z]{2} \d{5}(-\d{4})?$")


def not_printed(q, result):
    """What the return calls for that the Form 1065 set does not print, in plain words."""
    from .form1065_pdf import attached_values, required_from_inputs

    out = [str(entry) for entry in result.get("attachments") or []]
    filled = {"1065sk1", *attached_values(result, q)}
    out += sorted(f"Form {key.upper()}" for key in required_from_inputs(q, result) - filled)
    out += _attached_gaps(q, result["forms"])
    if q.get("header", {}).get("J"):
        out.append("item J says Schedules C and M-3 are attached")
    page1 = q.get("page1", {})
    out += [why for key, why in UNPRINTED_PAGE1 if float(page1.get(key) or 0)]
    for line, answer in (q.get("schedule_b", {}).get("answers") or {}).items():
        if answer is True or (line == "13a" and str(answer or "0") != "0"):
            out.append(f"Schedule B question {line} can call for a form or statement")
    return out


def _attached_gaps(q, forms):
    """What Form 8825 and Schedule D (Form 1065) call for that is not printed with them."""
    out = []
    rentals, gains = forms.get("form8825"), forms.get("schedule_d")
    if rentals:
        if any(float(p["lines"]["14"]) for p in rentals["properties"]) \
                and q.get("depreciation") != {"form4562_required": False}:
            out.append("a rental Form 4562: rental depreciation is allowed only when depreciation says that "
                       "Form 4562 is not required")
        if float(rentals["summary"]["21"]):
            out.append("the Form 4797 behind Form 8825 line 21")
        if rentals["activity_statement"]:
            out.append("the statement of each rental activity that goes with every Schedule K-1")
        if any("section 280A" in note for note in rentals["review"]):
            out.append("the section 280A limit for a rental property with personal use")
    if gains:
        if gains["form_8949_attached"] and "form_8949" not in q:
            out.append("Form 8949 behind Schedule D (Form 1065)")
        if gains["qof_disposed"]:
            out.append("the added reporting for a qualified opportunity fund disposal")
        out += [f"the form behind Schedule D (Form 1065) line {line}" for line in ("4", "5", "6", "11", "12", "13")
                if float(gains["lines"][line])]
        if not {"8", "9a"} >= set(gains["schedule_k"]):
            out.append("the statement for a Schedule D net on Schedule K line 11")
    return out


def _check_mailable(q, result):
    """Refuse a return that is open, incomplete on its face, or calls for unprinted pages."""
    if not result.get("complete") or result.get("open_items"):
        raise _refuse("The return still has open items.", "Clear every open item and review the new draft.")
    firm = (q.get("k1_parts") or {}).get("partnership") or {}
    parts = [part.strip() for part in str(firm.get("name_address", "")).split(",")]
    if len(parts) < 4 or _ENTITY_SUFFIX.match(parts[1]) or not _STATE_ZIP.match(parts[-1]):
        raise _refuse("The partnership name and address is not complete enough to mail.",
                      "Enter it as: Name, street, city, ST 12345. Leave commas out of the name.")
    center = str(firm.get("irs_center", "")).strip()
    if not center or center.lower() == "e-file":
        raise _refuse(f"Schedule K-1 item C says {center or 'nothing'}, which is not a service center (e-file is for "
                      "electronic returns).", "Enter the IRS service center the return is mailed to.")
    missing = not_printed(q, result)
    if missing:
        raise _refuse("A filing copy is not available; these are not printed: " + "; ".join(missing) + ".",
                      "Attach and check those pages by hand, or wait until Taxora prints them.")


def _plain(value):
    """Print values (which have tuple keys) as something JSON can hash in a stable order."""
    if isinstance(value, dict):
        return sorted((str(key), _plain(item)) for key, item in value.items())
    if isinstance(value, (list, tuple)):
        return [_plain(item) for item in value]
    return value


def _printed(q, result, header_print):
    from .form1065_pdf import attached_statements, attached_values, form_values, partner_statements, statements

    forms = result["forms"]
    items = list(statements(forms))
    for partner in sorted(forms["k1s"]):
        items.extend(partner_statements(forms, partner))
    out = {"values": form_values(result, q, header_print=header_print), "statements": items}
    attached = attached_values(result, q)
    if attached:
        out["attached"] = {"values": attached, "statements": attached_statements(q)}
    return out


def digest_1065(q, *, tax_year=2025, header_print=None, result=None):
    """SHA-256 of the entered return, the result and everything that gets printed from it."""
    if tax_year != 2025:
        raise _refuse(f"Filing copies are built for tax year 2025 only, not {tax_year}.", "Use a 2025 return.")
    result = _built(q, tax_year) if result is None else result
    content = {"form": "1065", "tax_year": tax_year, "input": q, "header_print": header_print, "result": result,
               "printed": _plain(_printed(q, result, header_print))}
    raw = json.dumps(content, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)
    return sha256(raw.encode("utf-8")).hexdigest()


def approve_1065(q, *, reviewer, date, digest, tax_year=2025, header_print=None):
    """Return the approval record for the return whose digest the reviewer checked."""
    signed(reviewer, date)
    result = _built(q, tax_year)
    _check_mailable(q, result)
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
    _check_mailable(q, result)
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


def _state(args, q):
    from . import la_filing, ms_filing

    module = ms_filing if args.form == "ms-80-105" else la_filing
    if not args.reviewer:
        args.output.write_bytes(module.build_pdf(q))
        print(f"Draft written to {args.output}.")
        print(f"Digest: {module.digest(q)}")
        print("Review the draft, then run again with --reviewer NAME --digest DIGEST.")
        return 0
    approval = module.approve(q, reviewer=args.reviewer, date=_date.today().isoformat(), digest=args.digest)
    args.output.write_bytes(module.build_pdf(q, approval=approval))
    print(f"Filing copy written to {args.output}. "
          + ("Print it on one side only. Attach copies of the federal return and the W-2s."
             if module is ms_filing else "Paperclip the W-2s to it."))
    return 0


def _any_state(args, q):
    from pathlib import Path

    from . import reviewed_print

    if set(q) != {"form", "values"} or type(q["form"]) is not str:
        raise _refuse("The state input needs exactly form and values.", "See docs/FILING_COPIES.md for the shape.")
    key, values = q["form"], q["values"]
    reviewed_print.digest(key, values)                       # refuses an unknown form before looking for files
    files = sorted(Path(args.blanks).glob("*.pdf")) if args.blanks else reviewed_print.blanks(key)
    approval = None
    if args.reviewer:
        approval = reviewed_print.approve(key, values, reviewer=args.reviewer, date=_date.today().isoformat(),
                                          digest=args.digest)
    pdf, info = reviewed_print.build_pdf(key, values, files, approval=approval)
    args.output.write_bytes(pdf)
    if approval is None:
        print(f"Draft written to {args.output}.")
        print(f"Digest: {reviewed_print.digest(key, values)}")
    else:
        print(f"Filing copy written to {args.output}.")
    print("Type or write by hand every box Taxora leaves empty: names, SSN or EIN, address, check boxes, signature.")
    if info["not_printed"]:
        print("Figured but NOT printed, write these by hand or confirm the form has no box for them: "
              + ", ".join(f"line {k} = {v}" for k, v in sorted(info["not_printed"].items())))
    if approval is None:
        print("Review the draft, then run again with --reviewer NAME --digest DIGEST.")
    return 0


def _individual(args, q):
    from . import individual_filing, individual_simple
    from .individual_extra_payments import underpaid

    individual = individual_simple if individual_simple.wants(q) else individual_filing
    year = 2026 if type(q) is dict and q.get("tax_year") == 2026 else 2025
    templates = individual_simple.template_dir(year)
    if not (templates / f"f1040--{year}.pdf").is_file():
        raise _refuse(f"The official {year} PDFs are not downloaded.",
                      f"Run scripts/fetch_pinned_references.py for data/irs-{year}-pdf-sha256.json.")
    if not args.reviewer:
        args.output.write_bytes(individual.build_pdf(q, templates))
        print(f"Draft written to {args.output}.")
        print(f"Digest: {individual.digest(q)}")
        print(underpaid(q, individual.compute(q)))
        print("Review the draft, then run again with --reviewer NAME --digest DIGEST.")
        return 0
    approval = individual.approve(q, reviewer=args.reviewer, date=_date.today().isoformat(), digest=args.digest)
    args.output.write_bytes(individual.build_pdf(q, templates, approval=approval))
    print(f"Filing copy written to {args.output}.")
    print(individual_filing.before_mailing(q))
    print(underpaid(q, individual.compute(q)))
    return 0


def _hoa_2026(args, q):
    from . import hoa_2026

    if not hoa_2026.template().is_file():
        raise _refuse("The official 2026 PDFs are not downloaded.",
                      "Run scripts/fetch_pinned_references.py for data/irs-2026-pdf-sha256.json.")
    approval = hoa_2026.approve(q, reviewer=args.reviewer, date=_date.today().isoformat(), digest=args.digest) if args.reviewer else None
    args.output.write_bytes(hoa_2026.build_pdf(q, approval=approval))
    if approval is None:
        print(f"Draft written to {args.output}.")
        print(f"Digest: {hoa_2026.digest(q)}")
        print("Review the draft, then run again with --reviewer NAME --digest DIGEST.")
    else:
        print(f"Filing copy written to {args.output}.")
    print(hoa_2026.NOTE)
    return 0


def _hoa(args, q):
    from . import hoa_pdf

    if "tax_year" in q and q["tax_year"] != 2025:
        return _hoa_2026(args, q)
    q = {key: value for key, value in q.items() if key != "tax_year"}

    if not args.reviewer:
        args.output.write_bytes(hoa_pdf.review_pdf(**q))
        print(f"Draft written to {args.output}.")
        print(f"Digest: {hoa_pdf.digest_1120h(**q)}")
        print("Review the draft, then run again with --reviewer NAME --digest DIGEST.")
        return 0
    approval = hoa_pdf.approve_1120h(reviewer=args.reviewer, date=_date.today().isoformat(), digest=args.digest, **q)
    args.output.write_bytes(hoa_pdf.review_pdf(approval=approval, **q))
    print(f"Filing copy written to {args.output}.")
    return 0


def main(argv=None):
    from . import corporate_filing, form1065_pdf, form1120_pdf, form1120s_pdf

    builders = {"1065": (form1065_pdf, form1065_pdf.build_1065_pdf), "1120s": (form1120s_pdf, form1120s_pdf.build_1120s_pdf),
                "1120": (form1120_pdf, form1120_pdf.build_1120_pdf)}
    parser = argparse.ArgumentParser(prog="python -m taxora.filing_approval", description=__doc__.splitlines()[0])
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--form", choices=sorted([*builders, "1120h", "1040", "ms-80-105", "la-it540", "state"]), default="1065")
    parser.add_argument("--blanks", help="folder of official blank PDFs for --form state")
    parser.add_argument("--reviewer")
    parser.add_argument("--digest")
    args = parser.parse_args(argv)
    try:
        return _run(args, builders)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, ArithmeticError) as exc:
        # DiagnosticError and the return errors are ValueError: all of these are bad input, not a reason to crash.
        print(f"Cannot continue: {exc}", file=sys.stderr)
        return 2


def _run(args, builders):
    from . import corporate_filing, form1120s_filing

    if args.output.resolve() == args.input.resolve():
        raise _refuse("The output file is the input file.", "Give a different PDF file name.")
    q = json.loads(args.input.read_text(encoding="utf-8"))
    if type(q) is not dict:
        raise _refuse("The input file does not hold one return.", "Write the return as one JSON object.")
    if args.form == "state":
        return _any_state(args, q)
    if args.form in ("ms-80-105", "la-it540"):
        return _state(args, q)
    if args.form == "1040":
        return _individual(args, q)
    if args.form == "1120h":
        return _hoa(args, q)
    if args.form == "1120s":
        q = form1120s_filing.from_released(q)
    module, build_pdf = builders[args.form]
    templates = module.default_template_dir()
    if templates is None:
        raise _refuse("The official 2025 PDFs are not downloaded.",
                      "Run scripts/fetch_pinned_references.py for data/irs-2025-pdf-sha256.json.")
    kwargs = {"copy": "government"} if args.form == "1065" else {}
    if args.form == "1065":
        digest_of, approve = digest_1065, approve_1065
    else:
        digest_of = lambda value: corporate_filing.digest(args.form, value)
        approve = lambda value, **kw: corporate_filing.approve(args.form, value, **kw)
    if not args.reviewer:
        _, pdf, _ = build_pdf(q, templates, **kwargs)
        args.output.write_bytes(pdf)
        print(f"Draft written to {args.output}.")
        print(f"Digest: {digest_of(q)}")
        print("Review the draft, then run again with --reviewer NAME --digest DIGEST.")
        return 0
    approval = approve(q, reviewer=args.reviewer, date=_date.today().isoformat(), digest=args.digest)
    _, pdf, _ = build_pdf(q, templates, approval=approval, **kwargs)
    args.output.write_bytes(pdf)
    print(f"Filing copy written to {args.output}. Sign it by hand before mailing.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
