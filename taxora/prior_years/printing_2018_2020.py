"""Official-form review-copy printing for the 2018-2020 Form 1040 core.

The core return engine (taxora.prior_years.engine.form1040) returns Form 1040
lines and Schedules 1, 2 and 3 (2018 also has Schedules 4 and 5).  Optional
Schedule B, Schedule C and Schedule SE results can be passed too.  Every form
is filled only through a pinned, visually checked field map in
data/pdf_field_maps/<form>-<year>.json and only from the pinned official IRS
PDF.  Nothing is invented or copied from another year.

Output is a review copy, NOT a filing copy: no e-filing, no filing-ready claim.
The manifest carries the copy label and the NOT FOR FILING warning; official
pages are never altered.

Usage::

    result = engine.form1040(2020, "single", lines={"1": "50000"})
    pdf, manifest = build_pdf(result, template_dir, copy="client")
"""
from __future__ import annotations

from decimal import Decimal
from hashlib import sha256
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader, PdfWriter

from taxora import field_map_generated as maps
from taxora.diagnostics import refuse
from taxora.field_map import FieldMapError
from taxora.pdf_fill import fill_form
from taxora.prior_years import engine

YEARS = (2018, 2019, 2020)
COMMON = ("1040", "1040s1", "1040s2", "1040s3", "1040sb", "1040sc", "1040sse")
FORMS_BY_YEAR = {
    2018: COMMON + ("1040s4", "1040s5"),
    2019: COMMON,
    2020: COMMON,
}
FORM_FILES = {
    "1040": "f1040", "1040s1": "f1040s1", "1040s2": "f1040s2", "1040s3": "f1040s3",
    "1040s4": "f1040s4", "1040s5": "f1040s5",
    "1040sb": "f1040sb", "1040sc": "f1040sc", "1040sse": "f1040sse",
}
COPIES = ("government", "client", "preparer")
WARNING = "REVIEW COPY - NOT FOR FILING. Tax year 2018-2020 Form 1040 core; no e-filing."
# Engine-only component keys that are part of a printed total, not a separate Form 1040 box.
INTERNAL_SKIP = {
    2018: {"11a", "s1_22", "s1_36", "s2_47", "s3_55"},
    2019: {"s2_3", "s3_7"},
    2020: set(),
}
# A schedule amount that the 2018 Form 1040 prints in its own subfield.
ALIASES = {2018: {"s5_75": "17d"}, 2019: {}, 2020: {}}


def printable_forms(year: int) -> tuple[str, ...]:
    """Form keys whose 2018-2020 core maps are installed and visually checked."""
    if type(year) is not int or year not in YEARS:
        raise refuse("Prior-year print", "Tax year", f"Official-form printing is built for 2018-2020, not {year!r}.",
                     "Use tax year 2018, 2019 or 2020.")
    forms = FORMS_BY_YEAR[year]
    missing = []
    for form in forms:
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
    return forms


def _text(value) -> str:
    if isinstance(value, bool) or not isinstance(value, (Decimal, int)):
        raise refuse("Prior-year print", "Line value", f"{value!r} is not an amount.",
                     "Pass engine results (Decimal amounts) to the printer.")
    if isinstance(value, int):
        value = Decimal(value)
    if not value.is_finite():
        raise refuse("Prior-year print", "Line value", "The amount is not finite.",
                     "Correct the engine input, then print again.")
    return f"{value:.2f}"


def _page_line(form: str, year: int, line: str) -> tuple[int, str]:
    for key in maps.mapped_lines(form, year):
        page_text, _, mapped_line = key.partition(":")
        if mapped_line == line:
            return int(page_text[1:]), line
    raise refuse(f"Prior-year Form {form}", str(line),
                 f"Form {form} line {line} has no visually checked {year} print field.",
                 f"Do not print this line from {year}; keep it off the review copy and check the form.")


def _values(form: str, year: int, source: dict, *, skip=()) -> dict[tuple[int, str], str]:
    if form == "1040sse" and "7" in source:
        # Line 7 is the preprinted social security wage base, not a fillable amount box.
        expected = engine.data_for(year)["se"]["wage_base"]
        if Decimal(source["7"]) != Decimal(expected):
            raise refuse("Prior-year Schedule SE", "7",
                         f"Schedule SE line 7 is {source['7']}, not the {year} wage base {expected}.",
                         "Use the engine's Schedule SE result for this tax year.")
        skip = set(skip) | {"7"}
    out = {}
    for line, value in source.items():
        if line in skip or line in ("tax_year", "form", "scope", "return_complete"):
            continue
        if form == "1040":
            if line in INTERNAL_SKIP.get(year, set()):
                continue
            line = ALIASES.get(year, {}).get(line, line)
        if isinstance(value, (list, tuple, dict, bool)) or value is None:
            raise refuse(f"Prior-year Form {form}", str(line),
                         f"Form {form} line {line} is not a printed amount.",
                         "Print only the numeric line amounts from the engine result.")
        page, line_id = _page_line(form, year, line)
        out[(page, line_id)] = _text(value)
    return out


def _tie(form: str, line: str, left, right, message: str) -> None:
    if Decimal(left) != Decimal(right):
        raise refuse(form, line, message, "Use the matching schedule and return results, then print again.")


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
    """Build a review-copy PDF for a 2018-2020 core Form 1040 engine result.

    ``result`` must be the dict from engine.form1040(year, ...).  Schedule B,
    Schedule C and Schedule SE results from the same year may be passed as
    extra arguments; they are tied to Form 1040 / Schedules 1, 2 or 4 before
    any PDF is touched.  Returns (pdf_bytes, manifest).  Not a filing copy.
    """
    if not isinstance(result, dict) or result.get("tax_year") not in YEARS:
        raise refuse("Prior-year print", "Result", "The print input is not a 2018-2020 Form 1040 engine result.",
                     "Pass the result of taxora.prior_years.engine.form1040 for 2018, 2019 or 2020.")
    year = result["tax_year"]
    if copy not in COPIES:
        raise refuse("Prior-year print", "Copy", f"Copy must be one of {COPIES}; not {copy!r}.",
                     "Choose government, client or preparer.")
    template_dir = Path(template_dir)
    all_sheets: list[tuple[str, dict]] = []

    lines = result.get("lines")
    if not isinstance(lines, dict) or not lines:
        raise refuse("Prior-year Form 1040", "Lines", "The engine result has no Form 1040 lines.",
                     "Run engine.form1040 with reviewed line inputs first.")
    all_sheets.append(("1040", _values("1040", year, lines)))

    schedules = result.get("schedules") or {}
    for number in sorted(schedules):
        source = schedules.get(number)
        if source:
            all_sheets.append((f"1040s{number}", _values(f"1040s{number}", year, source)))

    roles = engine.data_for(year)["roles"]
    if schedule_b is not None:
        if not isinstance(schedule_b, dict) or schedule_b.get("tax_year") != year:
            raise refuse("Prior-year Schedule B", "Result", "Schedule B is not for this tax year.",
                         "Pass the Schedule B result computed for the same year.")
        if "4" in schedule_b and lines.get(roles["interest"]) is not None:
            _tie("Prior-year Schedule B", "4", schedule_b["4"], lines[roles["interest"]],
                 "Schedule B line 4 does not tie to Form 1040 taxable interest.")
        if "6" in schedule_b and lines.get(roles["dividends"]) is not None:
            _tie("Prior-year Schedule B", "6", schedule_b["6"], lines[roles["dividends"]],
                 "Schedule B line 6 does not tie to Form 1040 ordinary dividends.")
        all_sheets.append(("1040sb", _values("1040sb", year, schedule_b, skip={"1", "5", "7a", "8", "part3_required", "required"})))

    c_results = list(schedule_c or ())
    if c_results:
        if any(not isinstance(c, dict) or c.get("tax_year") != year for c in c_results):
            raise refuse("Prior-year Schedule C", "Result", "Schedule C is not for this tax year.",
                         "Pass Schedule C results computed for the same year.")
        total = sum(Decimal(c["31"]) for c in c_results)
        number, key = roles["business_income"]
        sched = schedules.get(number) or {}
        if key not in sched:
            raise refuse(f"Prior-year Schedule {number}", key, "Schedule C profit is missing from the Form 1040 income schedule.",
                         "Build Form 1040 with the same Schedule C results, then print again.")
        _tie(f"Prior-year Schedule {number}", key, sched[key], total,
             "Schedule C line 31 does not tie to the Form 1040 business income schedule.")
        for c in c_results:
            all_sheets.append(("1040sc", _values("1040sc", year, c)))

    se_results = list(schedule_se or ())
    if se_results:
        if any(not isinstance(s, dict) or s.get("tax_year") != year for s in se_results):
            raise refuse("Prior-year Schedule SE", "Result", "Schedule SE is not for this tax year.",
                         "Pass Schedule SE results computed for the same year.")
        tax = sum(Decimal(s["12"]) for s in se_results)
        half = sum(Decimal(s["13"]) for s in se_results)
        tax_number, tax_line = roles["se_tax"]
        half_number, half_line = roles["se_half"]
        tax_sched = schedules.get(tax_number) or {}
        half_sched = schedules.get(half_number) or {}
        if tax_line not in tax_sched or half_line not in half_sched:
            raise refuse("Prior-year Schedule SE", "12", "Schedule SE tax is missing from the income or tax schedule.",
                         "Build Form 1040 with the same Schedule SE results, then print again.")
        _tie(f"Prior-year Schedule {tax_number}", tax_line, tax_sched[tax_line], tax,
             "Schedule SE line 12 does not tie to the tax schedule.")
        _tie(f"Prior-year Schedule {half_number}", half_line, half_sched[half_line], half,
             "Schedule SE line 13 does not tie to the adjustments schedule.")
        for s in se_results:
            all_sheets.append(("1040sse", _values("1040sse", year, s)))

    # Validate and fill only after all ties pass.  Pages are appended in IRS order.
    parts = []
    for form, values in all_sheets:
        filled, digest = _filled(form, year, template_dir, values)
        parts.append((form, PdfReader(BytesIO(filled)), digest))
    writer = PdfWriter()
    manifest = {
        "copy": copy, "year": year, "review_copy": True, "filing_ready": False, "efile": False,
        "warning": WARNING, "forms": [],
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
