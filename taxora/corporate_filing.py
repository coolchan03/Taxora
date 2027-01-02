"""Draft stamp, statement pages and approval gate for the 2025 Form 1120-S and 1120 print sets.

Return inputs may carry print-only parts that the calculation never sees:
``mailing`` (street, suite, city, state, zip, country, date_incorporated, business_code,
election_date) and ``statements`` ({"p1:26": [{"description": ..., "amount": ...}]}), and for
Form 1120-S ``filing`` (see form1120s_filing).
"""
import json
import re
from decimal import Decimal, InvalidOperation
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
from pathlib import Path

from pypdf import PageObject, PdfReader, PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from .diagnostics import refuse
from .filing_approval import _plain, signed
from . import business_attachments, form1120s_filing
from .form1120s_filing import section_199a  # noqa: F401 (also reached from here)

PRINT_ONLY = ("mailing", "statements", "filing")
CAPTIONS = Path(__file__).resolve().parent.parent / "data" / "pdf_captions"
STAMP = "DRAFT - NOT FOR FILING"
# mailing name -> page 1 map key
MAILING_KEYS = {
    "1120s": {"election_date": "w4", "street": "w7", "suite": "w8", "date_incorporated": "w9", "business_code": "w10",
              "city": "w11", "state": "w12", "country": "w13", "zip": "w14"},
    "1120": {"street": "w6", "suite": "w7", "date_incorporated": "w8", "city": "w9", "state": "w10",
             "country": "w11", "zip": "w12"},
}
TOTAL_ASSETS_KEY = {"1120s": "w15", "1120": "w13"}
REQUIRED_MAILING = {"1120s": ("street", "city", "state", "zip", "date_incorporated", "business_code", "election_date"),
                    "1120": ("street", "city", "state", "zip", "date_incorporated")}
ITEM_STATEMENTS = {"1120s": {"p1:5": "other_income_inputs", "p1:20": "other_deductions_inputs"}, "1120": {}}


def _refuse(form, message, fix):
    return refuse("Form 1120-S" if form == "1120s" else "Form 1120", "filing copy", message, fix)


def core(q):
    """The return input the calculation takes."""
    return {key: value for key, value in q.items() if key not in PRINT_ONLY}


def statements(form, q):
    """{map key: rows} from the entered item lists and any typed statements."""
    out = {}
    for line, name in ITEM_STATEMENTS[form].items():
        items = (q.get("page1", {}).get(name) or {}).get("items") or []
        if items:
            out[line] = [{"description": str(i.get("description", "")), "amount": str(i.get("amount", ""))}
                         for i in items]
    out.update(q.get("statements") or {})
    return out


def mailing_values(form, q, result):
    mailing = q.get("mailing") or {}
    unknown = sorted(set(mailing) - set(MAILING_KEYS[form]))
    if unknown:
        raise _refuse(form, "mailing has unknown entries: " + ", ".join(unknown) + ".",
                      "Use only " + ", ".join(MAILING_KEYS[form]) + ".")
    out = {(1, key): str(mailing[name]).strip() for name, key in MAILING_KEYS[form].items()
           if str(mailing.get(name, "")).strip()}
    if mailing:
        if form == "1120s":
            total = (result.get("header_items") or {}).get("F")
        else:
            total = result.get("item_d") or ((result.get("schedule_l") or {}).get("ending") or {}).get("15")
        if total is not None:
            out[(1, TOTAL_ASSETS_KEY[form])] = str(total)
    shareholders = (result.get("header_items") or {}).get("I")
    if form == "1120s" and shareholders is not None:
        out[(1, "w16")] = str(shareholders)  # item I
    return out


@lru_cache(maxsize=None)
def _captions(form):
    out = {}
    for kind in ("captions", "overrides"):
        path = CAPTIONS / f"{form}-2025.{kind}.json"
        if path.is_file():
            out.update(json.loads(path.read_text(encoding="utf-8")).get("captions", {}))
    return out


def _number(value):
    try:
        return Decimal(str(value).replace(",", ""))
    except InvalidOperation:
        return None


def unsupported(form, values, lines):
    """Every printed line whose caption calls for a form or statement that the set does not hold."""
    captions, out, used = _captions(form), [], set()
    for (page, line), value in values.get(form, {}).items():
        caption = captions.get(f"p{page}:{line}", "")
        if "attach" not in caption.lower() or value in ("", None) or _number(value) == 0:
            continue
        where = f"page {page} line {line}"
        if "attach statement" in caption.lower():
            rows = lines.get(f"p{page}:{line}")
            used.add(f"p{page}:{line}")
            if not rows:
                out.append(f"{where} needs a statement")
                continue
            amounts = [_number(row.get("amount")) for row in rows]
            if None in amounts or sum(amounts) != _number(value):
                out.append(f"{where}: the statement rows do not add up to {value}")
            continue
        named = re.search(r"attach(?:ed)?\s+(?:Form\s+)?(\d{3,4}(?:-[A-Z]+)?)\b", caption, re.I)
        if "attach Schedule D (Form 1120-S)" in caption:
            if "1120ssd" not in values:
                out.append(f"{where} needs Schedule D (Form 1120-S)")
        elif "attach Schedule D (Form 1120)" in caption:
            if "1120sd" not in values:
                out.append(f"{where} needs Schedule D (Form 1120)")
        elif named is None:
            out.append(f"{where} calls for an attachment this set does not print ({caption.strip()})")
        elif named.group(1).replace("-", "").lower() not in values:
            out.append(f"{where} needs Form {named.group(1)}")
    out += [f"statement {key} does not belong to a printed line" for key in sorted(set(lines) - used)]
    return out


def _printed(form, q, result):
    if form == "1120s":
        from .form1120s_pdf import form_values
    else:
        from .form1120_pdf import form_values
    values = form_values(result, core(q), year=2025)
    values[form].update(mailing_values(form, q, result))
    if form == "1120s":
        form1120s_filing.complete(values, q, result)
    return values


def _build(form, q):
    if form == "1120s":
        from .form1120s_return import build
    elif form == "1120":
        from .form1120_return import build
    else:
        raise _refuse(form, f"No filing copy is built for {form!r}.", "Use 1120s or 1120.")
    return build(core(q), tax_year=2025)


def digest(form, q, *, result=None):
    """SHA-256 of the entered return, the result and everything that gets printed from it."""
    result = _build(form, q) if result is None else result
    content = {"form": form, "input": q, "result": result,
               "printed": _plain(_printed(form, q, result)), "statements": statements(form, q)}
    raw = json.dumps(content, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)
    return sha256(raw.encode("utf-8")).hexdigest()


def mail_problems(name, address, extra=()):
    """Entries that would print wrong: not text, not one line, unprintable, too long or badly formed."""
    out = []
    limits = {"name": 75, "street": 45, "city": 28, "suite": 10, "country": 20}
    shapes = {"state": r"[A-Z]{2}", "zip": r"\d{5}(-?\d{4})?", "ein": r"\d{2}-\d{7}",
              "date_incorporated": r"\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4}", "business_code": r"\d{6}",
              "formed": r"\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4}"}
    for key, value in dict(address, name=name, **dict(extra)).items():
        if value in ("", None):
            continue
        if not isinstance(value, str) or any(ord(c) < 32 or ord(c) > 255 for c in value):
            out.append(f"{key} must be one line of plain Western text")
        elif len(value) > limits.get(key, 75):
            out.append(f"{key} is too long for its box")
        elif key in shapes and not re.fullmatch(shapes[key], value.strip()):
            out.append(f"{key} is not in the expected form")
    return out


def statement_problems(lines):
    out = []
    for key, rows in lines.items():
        if not re.fullmatch(r"p\d+:[0-9A-Za-z.]+", str(key)) or type(rows) is not list:
            out.append(f"statement {key!r} must be a list for a printed line such as p1:26")
            continue
        for row in rows:
            text = row.get("description") if type(row) is dict else None
            money = str(row.get("amount", "")) if type(row) is dict else ""
            if (not isinstance(text, str) or not text.strip() or len(text) > 60
                    or any(ord(c) < 32 or ord(c) > 255 for c in text)
                    or not re.fullmatch(r"-?(\d+|\d{1,3}(,\d{3})+)(\.\d{1,2})?", money)):
                out.append(f"statement {key} has a row without a plain description and amount")
                break
    return out


# What the Form 1120 printer fills. Any other nonzero entry is refused for a filing copy.
_1120_PARTS = {"header", "page1", "schedule_l", "schedule_m1", "schedule_m2", "schedule_k", "whole_dollars",
               "mailing", "statements", "sources", "form4562_amortization"}
_1120_SOURCES = {"form_1125a", "form_1125e", "form_4562", "form_4797", "schedule_d"}
_1120_PAGE1 = {"gross_receipts", "returns_allowances", "cost_of_goods_sold", "interest", "gross_rents",
               "gross_royalties", "other_income", "officer_compensation", "salaries", "repairs", "bad_debts",
               "rents", "taxes_licenses", "interest_expense", "advertising", "pension_plans", "employee_benefits",
               "depreciation", "other_deductions"}
_ITEMIZED = {"schedule_m1": "4578", "schedule_m2": "36"}
_M3_ASSETS = Decimal("10000000")


def _nonzero(value):
    if value in (None, "", False, [], {}):
        return False
    return _number(value) != 0


def _problems_1120(q, result):
    out = [f"{key} is not printed yet" for key in sorted(set(q) - _1120_PARTS) if _nonzero(q[key])]
    out += [f"sources {key} is not printed yet" for key in sorted(set(q.get("sources") or {}) - _1120_SOURCES)
            if _nonzero(q["sources"][key])]
    out += [f"page1 {key} is not printed yet" for key, value in q["page1"].items()
            if key not in _1120_PAGE1 and _nonzero(value)]
    for part, lines in _ITEMIZED.items():
        printed = result.get(part) or {}
        for key, value in (q.get(part) or {}).items():
            if key in ("income_not_recorded_on_books", "expenses_not_deducted", "income_on_books_not_on_return",
                       "deductions_not_charged_to_books", "other_increases", "other_decreases") and _nonzero(value):
                out.append(f"{part.replace('_', ' ')} {key} needs an itemized statement")
    totals = (result.get("schedule_l") or {}).get("ending") or {}
    if (_number(totals.get("15", 0)) or 0) >= _M3_ASSETS:
        out.append("total assets of $10 million or more need Schedule M-3")
    return out


def _problems_1120s(q, result):
    lines = statements("1120s", q)
    values = _printed("1120s", q, result)
    if "p3:16d" not in lines:
        # "Attach statement if required": Schedule M-2's scope already confirms cash distributions only.
        values["1120s"].pop((3, "16d"), None)
    return (form1120s_filing.problems(q, result, lines)
            + unsupported("1120s", values, {k: v for k, v in lines.items() if not k.startswith("p5:M1.")}))


def _check_mailable(form, q, result):
    mailing = q.get("mailing") or {}
    missing = [name for name in REQUIRED_MAILING[form] if not str(mailing.get(name, "")).strip()]
    if form == "1120s":
        missing += form1120s_filing.missing(q, result)
    if missing:
        raise _refuse(form, "The return is missing: " + ", ".join(missing) + ".", "Enter them under mailing" + (" and filing." if form == "1120s" else "."))
    header = q.get("header") or {}
    problems = mail_problems(header.get("name"), mailing, {"ein": header.get("ein")}.items())
    lines = statements(form, q)
    problems += statement_problems(lines)
    if not problems:
        if form == "1120" and not q.get("schedule_k"):
            raise _refuse(form, "The Schedule K questions are not answered.", "Enter schedule_k on the return.")
        if result.get("open_items"):
            raise _refuse(form, "The return still has open items.", "Clear every open item and review the new draft.")
        if form == "1120s":
            problems = _problems_1120s(q, result)
        else:
            problems = _problems_1120(q, result)
            problems += unsupported(form, _printed(form, q, result), lines)
            problems += [str(entry) for entry in (result.get("schedule_k") or {}).get("attachments") or []]
    if problems:
        raise _refuse(form, "A filing copy is not available: " + "; ".join(problems) + ".",
                      "Correct the entries, or prepare those pages by hand.")


def approve(form, q, *, reviewer, date, digest):
    result = _build(form, q)
    signed(reviewer, date)
    _check_mailable(form, q, result)
    if digest != globals()["digest"](form, q, result=result):
        raise _refuse(form, "The return has changed since it was reviewed.",
                      "Review the current draft and approve its digest.")
    return {"form": form, "tax_year": 2025, "reviewer": reviewer.strip(), "date": date, "digest": digest}


def check(form, approval, q, result):
    if (type(approval) is not dict or approval.get("form") != form or approval.get("tax_year") != 2025):
        raise _refuse(form, "This is not an approval of this return.", "Approve this return and pass that approval.")
    signed(approval.get("reviewer"), approval.get("date"))
    _check_mailable(form, q, result)
    if approval.get("digest") != digest(form, q, result=result):
        raise _refuse(form, "The return has changed since it was approved.",
                      "Review it again and record a new approval.")


def _stamped_page(width, height):
    page = PageObject.create_blank_page(width=width, height=height)
    font = DictionaryObject({NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"),
                             NameObject("/BaseFont"): NameObject("/Helvetica-Bold")})
    page[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"): DictionaryObject({NameObject("/FD"): font})})
    stream = DecodedStreamObject()
    stream.set_data(f"q 0.6 g BT /FD 11 Tf 36 {float(height) - 14:.0f} Td ({STAMP}) Tj ET Q".encode("ascii"))
    page.replace_contents(stream)
    return page


def _title(name, key):
    page, line = key.split(":", 1)
    cell = re.fullmatch(r"L(\d+[a-z]?)\.([a-d])", line)
    if cell:
        return f"Schedule L, line {cell.group(1)}, column ({cell.group(2)})"
    if line.startswith("M1."):
        return f"Schedule M-1, line {line[3:]}"
    return f"Form {name}, page {page[1:]}, line {line}"


def finish(form, pdf, manifest, q, *, approval=None, result=None):
    """Add statement pages, then stamp every page unless the set is an approved filing copy."""
    from .form1065_pdf import _append_statements, _statement_lines

    writer = PdfWriter()
    writer.append(PdfReader(BytesIO(pdf)))
    name = "1120-S" if form == "1120s" else "1120"
    items = []
    for key, rows in sorted(statements(form, q).items()):
        items.append((_title(name, key),
                      _statement_lines([(row.get("description", ""), row.get("amount", "")) for row in rows])))
    items += [(title, _statement_lines(rows)) for title, rows in
              business_attachments.statement_rows(q.get("sources"))]
    if form == "1120s" and result is not None:
        items += form1120s_filing.statement_items(q, result)
    if items:
        header = q.get("header") or {}
        _append_statements(writer, f"{header.get('name', '')}   EIN {header.get('ein', '')}", items,
                           filing=True, heading=f"2025 Form {name} statement")
        manifest["statement_titles"] = [title for title, _ in items]
    if approval is None:
        for page in writer.pages:
            page.merge_page(_stamped_page(page.mediabox.width, page.mediabox.height))
    else:
        manifest["filing_copy"] = {"reviewer": approval["reviewer"], "date": approval["date"]}
    out = BytesIO()
    writer.write(out)
    manifest["pages"] = len(writer.pages)
    return out.getvalue(), manifest
