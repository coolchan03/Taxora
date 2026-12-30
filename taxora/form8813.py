"""Form 8813 (Rev. December 2026), Partnership Withholding Tax Payment Voucher (Section 1446).

Sources (official, pinned in data/irs-2026-pdf-sha256.json):
  f8813--2026.pdf: Form 8813 (Rev. December 2026), 1 page, 8 text widgets,
    SHA-256 efaa1b4260998452bdebfe395be7dfceef2831b9ed0169599c197a7f6bd0f5ad.
  i8804--2026.pdf: Instructions for Forms 8804, 8805, and 8813 (Rev. December 2026),
    SHA-256 5401638f333031f7f4680969a57e0f939022ff608fa7a1d0352629447c6e4211.

The instructions say:
- "Use Form 8813 to pay the withholding tax under section 1446 to the United States
  Treasury. Form 8813 must accompany each payment of section 1446 tax made during the
  partnership's tax year" (page 2).
- "File Form 8813 on or before the 15th day of the 4th, 6th, 9th, and 12th months of
  the partnership's tax year" (page 2).
- "In general, the amount of a partnership's installment payment is equal to the sum
  of the installment payments for each of the partnership's foreign partners"
  (page 4, "Amount of each installment payment of withholding tax").
- Line 1: the partnership's U.S. EIN (page 10); line 2: the amount of the payment;
  line 3: partnership name and address. The top line gives the calendar year or the
  tax year beginning and ending dates.

This module does not figure section 1446 tax. It takes the reviewed result of
taxora.form1446_installments.calculate() (which applies 26 CFR 1.1446-3 and section
6655 principles) and a reviewed partnership identity, and prepares one voucher for
one installment or one explicit reviewed payment.  It never invents a payment amount.

Tax year 2026 only: Form 8813 Rev. December 2026 is the official 2026 revision.  Tax
year 2025 remains blocked because IRS serves only a 404 page at the 2025 prior-year URL
and the December 2026 revision is not used as a 2025 form.

Refused (DiagnosticError/ValueError): unreviewed input, missing/invalid EIN, name or
address, tax year other than 2026, start month outside 1-12, bad or missing engine
result, installment outside 1-4, missing/non-positive payment (zero only when the
calculated required amount is zero), and an explicit payment that differs from the
calculated installment without amount_reviewed=True.
"""
from __future__ import annotations

import calendar
import datetime
from decimal import Decimal
from hashlib import sha256
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader, PdfWriter

from taxora.diagnostics import refuse
from taxora.form1446_installments import due_dates
from taxora.money import CENT, money
from taxora.pdf_fill import fill_form
from taxora.print_set import text_page

FORM = "Form 8813"
REVISION = "Rev. December 2026"
YEAR = 2026
TEMPLATE_NAME = "f8813--2026.pdf"
SOURCES = {
    "f8813--2026.pdf": "efaa1b4260998452bdebfe395be7dfceef2831b9ed0169599c197a7f6bd0f5ad",
    "i8804--2026.pdf": "5401638f333031f7f4680969a57e0f939022ff608fa7a1d0352629447c6e4211",
}
_PIN_MANIFEST = Path(__file__).resolve().parent.parent / "data" / "irs-2026-pdf-sha256.json"
_IDENTITY_KEYS = {"ein", "name", "address"}
_STATUSES = ("annualized", "prior_year_safe_harbor")


def _pin(file):
    """Return the manifest entry for a pinned 2026 source, refusing a missing or changed pin."""
    import json

    data = json.loads(_PIN_MANIFEST.read_text(encoding="utf-8"))
    records = {row["file"]: row for row in data.get("files", [])}
    row = records.get(file)
    if row is None or row.get("sha256") != SOURCES.get(file):
        raise refuse(FORM, "Official PDF", f"{file} has no matching SHA-256 pin.",
                     "Update the official source pin before printing Form 8813.")
    return row


def _ein(value):
    if not isinstance(value, str) or not value.strip():
        raise refuse(FORM, "1", "Form 8813 line 1 needs the partnership's U.S. EIN.",
                     "Enter the nine-digit U.S. employer identification number.")
    digits = value.strip().replace("-", "").replace(" ", "")
    if len(digits) != 9 or not digits.isdigit():
        raise refuse(FORM, "1", "Form 8813 line 1 EIN must have nine digits.",
                     "Enter the nine-digit U.S. employer identification number, with or without hyphens.")
    return digits


def _line3(name, address):
    if not isinstance(name, str) or not name.strip():
        raise refuse(FORM, "3", "Form 8813 line 3 needs the partnership's name.",
                     "Enter the partnership's legal name.")
    if not isinstance(address, str) or not address.strip():
        raise refuse(FORM, "3", "Form 8813 line 3 needs the partnership's address.",
                     "Enter the street address, city, state, and ZIP code (or the foreign address).")
    lines = []
    for raw in (name, *address.replace("\r\n", "\n").replace("\r", "\n").split("\n")):
        part = " ".join(raw.split())
        if part:
            lines.append(part)
    if len(lines) > 6:
        raise refuse(FORM, "3", "Form 8813 line 3 fits at most six lines.",
                     "Shorten the partnership name and address to six lines or fewer.")
    text = "\n".join(lines)
    if len(text) > 400:
        raise refuse(FORM, "3", "Form 8813 line 3 is longer than 400 characters.",
                     "Shorten the partnership name and address.")
    return lines[0], text


def _tax_year(tax_year, year_start_month):
    if type(tax_year) is not int:
        raise refuse(FORM, "Calendar year", "Form 8813 needs the four-digit tax year.",
                     "Enter 2026. The 2025 form remains blocked; the Rev. December 2026 form is used only for 2026.")
    if tax_year == 2025:
        raise refuse(FORM, "Calendar year",
                     "Form 8813 for tax year 2025 is blocked: IRS serves only the Rev. December 2026 form.",
                     "Do not print a 2025 Form 8813 from the 2026 revision; obtain the 2025 official form.")
    if tax_year != YEAR:
        raise refuse(FORM, "Calendar year",
                     f"Form 8813 Rev. December 2026 is built for tax year {YEAR}, not {tax_year}.",
                     "Use tax year 2026 for this revision.")
    if type(year_start_month) is not int or not 1 <= year_start_month <= 12:
        raise refuse(FORM, "Tax year beginning",
                     "Tax year start month must be a whole number from 1 through 12.",
                     "Enter 1 for a calendar year, or the first month of the fiscal year.")
    if year_start_month == 1:
        return {"tax_year": "2026", "begin_date": "", "begin_yy": "", "end_date": "", "end_yy": "",
                "begin": datetime.date(2026, 1, 1).isoformat(), "end": datetime.date(2026, 12, 31).isoformat(),
                "calendar_year": True}
    end_month = year_start_month - 1
    end_year = 2027
    end_day = calendar.monthrange(end_year, end_month)[1]
    begin = datetime.date(2026, year_start_month, 1)
    end = datetime.date(end_year, end_month, end_day)
    return {"tax_year": "", "begin_date": f"{year_start_month:02d}/01", "begin_yy": "26",
            "end_date": f"{end_month:02d}/{end_day:02d}", "end_yy": "27",
            "begin": begin.isoformat(), "end": end.isoformat(), "calendar_year": False}


def _engine_result(result, tax_year, year_start_month):
    if not isinstance(result, dict):
        raise refuse(FORM, "Installment result", "Pass the result of form1446_installments.calculate().",
                     "Calculate section 1446 installments first, then prepare the voucher.")
    rows = result.get("installments")
    if not isinstance(rows, (list, tuple)) or len(rows) != 4:
        raise refuse(FORM, "Installment result", "Form 8813 needs the four section 1446 installments.",
                     "Pass the result of form1446_installments.calculate().")
    if result.get("method") not in _STATUSES:
        raise refuse(FORM, "Installment result", "The installment result has no supported section 1446 method.",
                     "Pass the result of form1446_installments.calculate().")
    clean = []
    for expected, row in enumerate(rows, 1):
        if not isinstance(row, dict) or row.get("number") != expected:
            raise refuse(FORM, "Installment result", f"Installment {expected} is missing from the result.",
                         "Pass the result of form1446_installments.calculate().")
        for key in ("required", "paid", "shortfall", "due"):
            if not isinstance(row.get(key), str):
                raise refuse(FORM, "Installment result", f"Installment {expected} has no {key} amount.",
                             "Pass the result of form1446_installments.calculate().")
        money(row["required"])
        money(row["paid"])
        money(row["shortfall"])
        clean.append(row)
    expected_due = due_dates(tax_year, year_start_month)
    if [row["due"] for row in clean] != expected_due:
        raise refuse(FORM, "Tax year beginning",
                     "The installment due dates do not match the Form 8813 tax year.",
                     "Use a section 1446 installment result calculated for tax year 2026 with this start month.")
    return clean


def _identity(identity):
    if not isinstance(identity, dict):
        raise refuse(FORM, "Identity", "Form 8813 identity must be a mapping with ein, name and address.",
                     "Give the reviewed partnership EIN, name and address.")
    unknown = sorted(set(identity) - _IDENTITY_KEYS)
    if unknown:
        raise refuse(FORM, "Identity", f"Unknown Form 8813 identity field {unknown[0]!r}.",
                     "Use only ein, name and address.")
    ein = _ein(identity.get("ein"))
    name, name_address = _line3(identity.get("name"), identity.get("address"))
    return ein, name, name_address


def voucher(*, result, identity, installment=None, payment_amount=None, payment_amount_reviewed=False,
            tax_year=YEAR, year_start_month=1, reviewed):
    """Build one reviewed Form 8813 payment voucher.

    ``result`` must be the result of taxora.form1446_installments.calculate() for
    tax year 2026.  ``identity`` has the reviewed EIN, name and address.  Give
    ``installment`` (1-4) to use that installment's calculated required amount, or
    ``payment_amount`` for an explicit reviewed payment.  A different explicit amount
    with an installment needs ``payment_amount_reviewed=True``.  A zero payment is
    allowed only when the selected installment's required amount is zero (the
    Form 8804-C/state-local reduction rule can require a Form 8813 even when no tax
    is due; instructions page 10).
    """
    if reviewed is not True:
        raise refuse(FORM, "n/a", "Form 8813 requires an explicitly reviewed payment set.",
                     "Review the identity, tax year, installment and payment, then set reviewed=True.")
    dates = _tax_year(tax_year, year_start_month)
    rows = _engine_result(result, tax_year, year_start_month)
    ein, name, name_address = _identity(identity)
    if installment is not None:
        if type(installment) is not int or not 1 <= installment <= 4:
            raise refuse(FORM, "Installment", "Installment must be 1, 2, 3 or 4.",
                         "Choose the installment number 1 through 4, or omit it for an explicit payment.")
        row = rows[installment - 1]
        calculated = money(row["required"])
    else:
        row = None
        calculated = None
    if payment_amount is None:
        if row is None:
            raise refuse(FORM, "2", "Form 8813 line 2 needs the payment amount.",
                         "Give installment 1-4 or an explicit payment_amount.")
        amount = calculated
    else:
        if not isinstance(payment_amount, (str, int, Decimal)) or isinstance(payment_amount, bool):
            raise refuse(FORM, "2", "Form 8813 line 2 payment amount must be an exact amount.",
                         "Enter the payment as a dollar amount such as 1234.56.")
        text = payment_amount.strip() if isinstance(payment_amount, str) else str(payment_amount)
        try:
            amount = money(text)
        except ValueError:
            raise refuse(FORM, "2", "Form 8813 line 2 payment amount must be an exact amount with at most two decimals.",
                         "Enter the payment as a dollar amount such as 1234.56.") from None
        if amount < 0:
            raise refuse(FORM, "2", "Form 8813 line 2 payment amount can't be negative.",
                         "Enter zero or a positive payment amount.")
    if amount == 0 and (row is None or calculated != 0):
        raise refuse(FORM, "2", "Form 8813 line 2 payment must be more than zero unless the calculated installment is zero.",
                     "Enter the payment amount, or use an installment whose calculated required amount is zero.")
    if row is not None and amount != calculated and payment_amount_reviewed is not True:
        raise refuse(FORM, "2",
                     "The explicit payment differs from the calculated installment amount.",
                     "Confirm the payment difference and set payment_amount_reviewed=True, or use the calculated amount.")
    if amount == 0:
        zero_note = ("A zero-payment Form 8813 is filed only when an installment reduction under Regulations "
                     "section 1.1446-6(c)(1)(iii) or a Form 8804-C requires the form even though no tax is due "
                     "(Instructions for Forms 8804, 8805, and 8813, page 10).")
    else:
        zero_note = None
    review = list(result.get("review") or ())
    if row is not None:
        review.append(f"Installment {installment} is due {row['due']}; the result shows required "
                      f"{row['required']}, paid {row['paid']}, shortfall {row['shortfall']}.")
        if amount != calculated:
            review.append(f"This voucher pays {amount:.2f}, not the calculated required {calculated:.2f}; "
                          "the reviewer confirmed the difference.")
    else:
        review.append("Explicit reviewed payment not tied to one installment; confirm it is the amount for this voucher.")
    if zero_note:
        review.append(zero_note)
    return {
        "form": FORM, "revision": REVISION, "tax_year": YEAR,
        "tax_year_begin": dates["begin"], "tax_year_end": dates["end"],
        "calendar_year": dates["calendar_year"],
        "installment": installment, "due_date": row["due"] if row else None,
        "ein": ein, "name": name, "name_address": name_address,
        "amount": amount, "amount_text": f"{amount:.2f}",
        "lines": {
            "tax_year": dates["tax_year"], "begin_date": dates["begin_date"], "begin_yy": dates["begin_yy"],
            "end_date": dates["end_date"], "end_yy": dates["end_yy"],
            "1": ein, "2": f"{amount:.2f}", "3": name_address,
        },
        "review": review, "source": "Form 8813 (Rev. December 2026); Instructions for Forms 8804, 8805, and 8813 (Rev. December 2026)",
    }


def voucher_values(result):
    """Return {(page, key): text} for the pinned Form 8813 map from a voucher() result."""
    if not isinstance(result, dict) or result.get("form") != FORM or result.get("revision") != REVISION:
        raise refuse(FORM, "Voucher", "Pass the result of form8813.voucher().",
                     "Build the voucher first, then print it.")
    lines = result.get("lines") or {}
    values = {}
    for key in ("tax_year", "begin_date", "begin_yy", "end_date", "end_yy", "1", "2", "3"):
        text = lines.get(key, "")
        if text != "":
            values[(1, key)] = str(text)
    return values


def _template(folder):
    from taxora.reference_files import reference_path

    base = Path(folder) if folder is not None else reference_path("federal", "irs", "2026")
    path = base / TEMPLATE_NAME
    if not path.is_file():
        raise refuse(FORM, "Official PDF", f"{TEMPLATE_NAME} is not in the reference folder.",
                     "Put the pinned official Form 8813 (Rev. December 2026) PDF in references/federal/irs/2026/.")
    _pin(TEMPLATE_NAME)
    if sha256(path.read_bytes()).hexdigest() != SOURCES[TEMPLATE_NAME]:
        raise refuse(FORM, "Official PDF", f"{TEMPLATE_NAME} does not match its pinned SHA-256.",
                     "Replace the file with the official Form 8813 (Rev. December 2026) PDF.")
    return path


def voucher_pdf(result, template=None, *, folder=None, cover=False):
    """Fill the pinned official Form 8813 and return PDF bytes.

    ``cover=True`` prepends a one-page 2026 review-copy notice; the official page is
    never stamped.  Without a cover the returned PDF is the filled official voucher.
    """
    path = Path(template) if template is not None else _template(folder)
    if template is not None:
        _pin(TEMPLATE_NAME)
        if sha256(path.read_bytes()).hexdigest() != SOURCES[TEMPLATE_NAME]:
            raise refuse(FORM, "Official PDF", f"{path.name} does not match the pinned SHA-256.",
                         "Use the pinned official Form 8813 (Rev. December 2026) PDF.")
    values = voucher_values(result)
    filled = fill_form("8813", YEAR, path, values)
    if not cover:
        return filled
    writer = PdfWriter()
    writer.add_page(text_page(["2026 REVIEW COPY - NOT FOR FILING",
                               "Form 8813 Partnership Withholding Tax Payment Voucher (Section 1446), Rev. December 2026."]))
    writer.append(PdfReader(BytesIO(filled)))
    out = BytesIO()
    writer.write(out)
    return out.getvalue()


__all__ = ["FORM", "REVISION", "YEAR", "TEMPLATE_NAME", "SOURCES", "voucher", "voucher_values",
           "voucher_pdf"]
