"""Official-form review-copy printing for the 2010-2017 Form 1040 core.

Tax years 2010-2017 have pinned official PDFs and visually checked maps for
Form 1040 and Schedules B, C and SE.  This printer fills the pinned forms only
from reviewed line values supplied by the caller (for example from
`taxora.prior_years.pre2018.engine`); it computes nothing and adds no rules of
its own.  Schedule D and Form 8615 have engines but no 2010-2017 print maps yet.  The 2010-2017 Form 1040 print layouts differ from 2018+: lines 1-6 are
filing status and exemptions (the income lines start at 7), the deduction and
tax lines are on the printed Form 1040 itself, and Schedule SE has a short
Section A (page 1, lines 1a-6) and a long Section B (page 2, lines 1a-17).

Every form is filled only through a pinned, visually checked field map in
data/pdf_field_maps/<form>-<year>.json and only from the pinned official IRS
PDF.  Nothing is invented or copied from another year.

Output is a review copy, NOT a filing copy: no e-filing, no filing-ready claim.
The manifest carries the copy label and the NOT FOR FILING warning; official
pages are never altered.

Usage::

    result = {"tax_year": 2014, "form": "1040", "lines": {"7": "50000"}}
    pdf, manifest = build_pdf(result, template_dir, copy="client")
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation
from hashlib import sha256
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader, PdfWriter

from taxora import field_map_generated as maps
from taxora.diagnostics import refuse
from taxora.field_map import FieldMapError
from taxora.pdf_fill import fill_form

YEARS = tuple(range(2010, 2018))
FORMS = ("1040", "1040sb", "1040sc", "1040sse")
FORM_FILES = {"1040": "f1040", "1040sb": "f1040sb", "1040sc": "f1040sc", "1040sse": "f1040sse"}
COPIES = ("government", "client", "preparer")
WARNING = ("REVIEW COPY - NOT FOR FILING. Tax year 2010-2017 Form 1040 core; reviewed "
           "line-entry print only, caller-supplied figures and no e-filing.")
# Printed Form 1040 lines that each schedule total flows to on the pinned forms.
# Verified against the printed 2010-2017 Form 1040 text: business income is line 12
# every year; the Schedule SE tax is line 56 for 2010-2013 and line 57 from 2014;
# the half-SE deduction is line 27.  Schedule B lines 4 and 6 go to 8a and 9a.
SE_TAX_LINE = {2010: "56", 2011: "56", 2012: "56", 2013: "56",
               2014: "57", 2015: "57", 2016: "57", 2017: "57"}
SE_HALF_LINE = "27"
BUSINESS_LINE = "12"
INTEREST_LINE = "8a"
DIVIDEND_LINE = "9a"
_NON_AMOUNT = {"tax_year", "form", "scope", "return_complete", "section", "lines"}
_SE_LONG_ONLY = {"7", "8a", "8b", "8c", "8d", "9", "10", "11", "12", "13", "14", "15", "16", "17"}


def printable_forms(year: int) -> tuple[str, ...]:
    """Form keys whose 2010-2017 core maps are installed and visually checked."""
    if type(year) is not int or year not in YEARS:
        raise refuse("Prior-year print", "Tax year", f"Official-form printing is built for 2010-2017, not {year!r}.",
                     "Use tax year 2010 through 2017.")
    missing = []
    for form in FORMS:
        path = Path(__file__).resolve().parents[2] / "data" / "pdf_field_maps" / f"{form}-{year}.json"
        if not path.is_file():
            missing.append(form)
            continue
        import json
        review = (json.loads(path.read_text(encoding="utf-8")).get("review") or {})
        if review.get("status") != "visually_checked":
            missing.append(form)
    if missing:
        raise refuse("Prior-year print", "Field map",
                     f"{year} official-form maps are not all visually checked: {', '.join(missing)}.",
                     "Install and visually check the maps, then print again.")
    return FORMS


def _text(value, form: str, line: str) -> str:
    if isinstance(value, bool) or not isinstance(value, (Decimal, int, str)):
        raise refuse(form, line, f"{value!r} is not an amount.", "Enter the amount as a decimal number.")
    if isinstance(value, str):
        try:
            value = Decimal(value.strip())
        except InvalidOperation:
            raise refuse(form, line, f"{value!r} is not an amount.", "Enter the amount as a decimal number.") from None
    elif isinstance(value, int):
        value = Decimal(value)
    if not value.is_finite():
        raise refuse(form, line, "The amount is not finite.", "Correct the amount, then print again.")
    return f"{value:.2f}"


def _page_line(form: str, year: int, line: str, *, pages=None) -> tuple[int, str]:
    for key in maps.mapped_lines(form, year):
        page_text, _, mapped_line = key.partition(":")
        if mapped_line != line:
            continue
        page = int(page_text[1:])
        if pages is not None and page not in pages:
            continue
        return page, line
    where = "" if pages is None else f" on page(s) {sorted(pages)}"
    raise refuse(f"Prior-year Form {form}", str(line),
                 f"Form {form} line {line} has no visually checked {year} print field{where}.",
                 f"Do not print this line from {year}; keep it off the review copy and check the form.")


def _line_map(source, *, label: str) -> dict:
    if not isinstance(source, dict):
        raise refuse(label, "Result", "The print input must be a mapping.", "Pass the reviewed line mapping.")
    nested = source.get("lines")
    if isinstance(nested, dict):
        return {k: v for k, v in nested.items() if k not in _NON_AMOUNT or k == "lines"}
    return {k: v for k, v in source.items() if k not in _NON_AMOUNT}


def _values(form: str, year: int, source: dict, *, skip=(), pages=None) -> dict[tuple[int, str], str]:
    out = {}
    for line, value in source.items():
        if line in skip or line in _NON_AMOUNT or line == "lines":
            continue
        if isinstance(value, (list, tuple, dict, bool)) or value is None:
            raise refuse(f"Prior-year Form {form}", str(line),
                         f"Form {form} line {line} is not a printed amount.",
                         "Print only the numeric line amounts from the reviewed result.")
        page, line_id = _page_line(form, year, line, pages=pages)
        out[(page, line_id)] = _text(value, f"Prior-year Form {form}", line)
    return out


def _tie(form: str, line: str, left, right, message: str) -> None:
    if Decimal(str(left)) != Decimal(str(right)):
        raise refuse(form, line, message, "Use matching schedule and return amounts, then print again.")


def _se_section(year: int, source: dict) -> str:
    """'A' for the short Schedule SE (page 1) or 'B' for the long one (page 2)."""
    section = source.get("section")
    if isinstance(section, str) and section.strip().lower() in ("a", "short", "section a", "section_a"):
        return "A"
    if isinstance(section, str) and section.strip().lower() in ("b", "long", "section b", "section_b"):
        return "B"
    if section is not None:
        raise refuse("Prior-year Schedule SE", "Section",
                     "Schedule SE section must be A (short) or B (long).",
                     "Set section to A or B, or leave it out.")
    if any(line in _SE_LONG_ONLY for line in _line_map(source, label="Prior-year Schedule SE")):
        return "B"
    return "A"


def _filled(form: str, year: int, template_dir: Path, values: dict) -> tuple[bytes, str]:
    path = template_dir / f"{FORM_FILES[form]}--{year}.pdf"
    if not path.is_file():
        raise refuse(f"Prior-year Form {form}", "Official PDF",
                     f"{path.name} is not in the template folder.",
                     "Put the pinned official IRS PDF in the template folder, then print again.")
    try:
        filled = fill_form(form, year, path, values)
    except FieldMapError as exc:
        raise refuse(f"Prior-year Form {form}", "Field map", str(exc),
                     "Install a visually checked map for this form and year.") from None
    except Exception as exc:
        raise refuse(f"Prior-year Form {form}", "Print", str(exc),
                     "Check the template hash and the mapped lines, then print again.") from None
    return filled, sha256(path.read_bytes()).hexdigest()


def build_pdf(result, template_dir, *, schedule_b=None, schedule_c=(), schedule_se=(), copy="client"):
    """Build a review-copy PDF for reviewed 2010-2017 Form 1040 line values.

    ``result`` must be a mapping with ``tax_year`` in 2010-2017 and a non-empty
    ``lines`` mapping (or top-level line keys).  It is filled as entered; this
    printer does not calculate or validate tax rules.  Schedule B, Schedule C
    and Schedule SE line mappings for the same year may be passed as extra
    arguments; their totals are tied to the printed Form 1040 lines before any
    PDF is touched.  Returns (pdf_bytes, manifest).  Not a filing copy.
    """
    if not isinstance(result, dict) or result.get("tax_year") not in YEARS:
        raise refuse("Prior-year print", "Result", "The print input is not a 2010-2017 reviewed Form 1040 line result.",
                     "Pass a mapping with tax_year 2010-2017 and the reviewed Form 1040 lines.")
    year = result["tax_year"]
    if result.get("form") not in (None, "1040"):
        raise refuse("Prior-year print", "Form", "The main print input must be Form 1040.",
                     "Pass the Form 1040 line mapping as the main result.")
    if copy not in COPIES:
        raise refuse("Prior-year print", "Copy", f"Copy must be one of {COPIES}; not {copy!r}.",
                     "Choose government, client or preparer.")
    template_dir = Path(template_dir)
    all_sheets: list[tuple[str, dict]] = []

    lines = _line_map(result, label="Prior-year Form 1040")
    if not lines:
        raise refuse("Prior-year Form 1040", "Lines", "The result has no Form 1040 line amounts.",
                     "Enter the reviewed Form 1040 line amounts first.")
    all_sheets.append(("1040", _values("1040", year, lines)))

    if schedule_b is not None:
        if not isinstance(schedule_b, dict) or schedule_b.get("tax_year") != year:
            raise refuse("Prior-year Schedule B", "Result", "Schedule B is not for this tax year.",
                         "Pass the Schedule B line mapping for the same year.")
        b_lines = _line_map(schedule_b, label="Prior-year Schedule B")
        if "4" in b_lines and "8a" in lines:
            _tie("Prior-year Schedule B", "4", b_lines["4"], lines["8a"],
                 "Schedule B line 4 does not tie to Form 1040 taxable interest (line 8a).")
        if "6" in b_lines and "9a" in lines:
            _tie("Prior-year Schedule B", "6", b_lines["6"], lines["9a"],
                 "Schedule B line 6 does not tie to Form 1040 ordinary dividends (line 9a).")
        all_sheets.append(("1040sb", _values("1040sb", year, b_lines, skip={"1", "5"})))

    c_results = list(schedule_c or ())
    if c_results:
        if any(not isinstance(c, dict) or c.get("tax_year") != year for c in c_results):
            raise refuse("Prior-year Schedule C", "Result", "Schedule C is not for this tax year.",
                         "Pass Schedule C line mappings for the same year.")
        total = Decimal("0")
        c_sheets = []
        for c in c_results:
            c_lines = _line_map(c, label="Prior-year Schedule C")
            if "31" not in c_lines:
                raise refuse("Prior-year Schedule C", "31", "Schedule C line 31 net profit is missing.",
                             "Enter Schedule C line 31 before printing.")
            total += Decimal(str(c_lines["31"]))
            c_sheets.append(_values("1040sc", year, c_lines))
        if BUSINESS_LINE in lines:
            _tie("Prior-year Form 1040", BUSINESS_LINE, total, lines[BUSINESS_LINE],
                 "Schedule C line 31 total does not tie to Form 1040 business income (line 12).")
        all_sheets.extend(("1040sc", values) for values in c_sheets)

    se_results = list(schedule_se or ())
    if se_results:
        if any(not isinstance(s, dict) or s.get("tax_year") != year for s in se_results):
            raise refuse("Prior-year Schedule SE", "Result", "Schedule SE is not for this tax year.",
                         "Pass Schedule SE line mappings for the same year.")
        tax_total = Decimal("0")
        half_total = Decimal("0")
        se_sheets = []
        for s in se_results:
            section = _se_section(year, s)
            s_lines = _line_map(s, label="Prior-year Schedule SE")
            tax_line, half_line = ("5", "6") if section == "A" else ("12", "13")
            if tax_line not in s_lines or half_line not in s_lines:
                raise refuse("Prior-year Schedule SE", tax_line,
                             f"Schedule SE section {section} needs line {tax_line} and line {half_line}.",
                             "Enter the self-employment tax and deduction lines for that section.")
            tax_total += Decimal(str(s_lines[tax_line]))
            half_total += Decimal(str(s_lines[half_line]))
            # Schedule SE line 7 was preprinted on the 2010 print, so it has no field.
            skip = {"7"} if year == 2010 else set()
            se_sheets.append(_values("1040sse", year, s_lines, skip=skip,
                                     pages=(1,) if section == "A" else (2,)))
        if SE_TAX_LINE[year] in lines:
            _tie("Prior-year Form 1040", SE_TAX_LINE[year], tax_total, lines[SE_TAX_LINE[year]],
                 "Schedule SE tax does not tie to the Form 1040 self-employment tax line.")
        if SE_HALF_LINE in lines:
            _tie("Prior-year Form 1040", SE_HALF_LINE, half_total, lines[SE_HALF_LINE],
                 "Schedule SE deduction does not tie to the Form 1040 half self-employment tax line.")
        all_sheets.extend(("1040sse", values) for values in se_sheets)

    # Validate and fill only after all ties pass.  Pages are appended in IRS order.
    parts = []
    for form, values in all_sheets:
        filled, digest = _filled(form, year, template_dir, values)
        parts.append((form, PdfReader(BytesIO(filled)), digest))
    writer = PdfWriter()
    manifest = {
        "copy": copy, "year": year, "review_copy": True, "filing_ready": False, "efile": False,
        "calculation_engine": False, "warning": WARNING, "forms": [],
    }
    for form, reader, digest in parts:
        first = len(writer.pages) + 1
        writer.append(reader)
        manifest["forms"].append({"form": form, "instance": 1, "first_page": first,
                                  "last_page": len(writer.pages), "template_sha256": digest})
    manifest["pages"] = len(writer.pages)
    out = BytesIO()
    writer.write(out)
    return out.getvalue(), manifest
