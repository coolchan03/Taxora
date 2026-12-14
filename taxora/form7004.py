"""Form 7004 (Rev. December 2025) application lines 1-8 for the business returns Taxora prepares.

Sources (read 2026-12-14):
- IRS draft of Form 7004 (Rev. December 2025), https://www.irs.gov/pub/irs-dft/f7004--dft.pdf: the form
  code table (Form 1065 09, Form 1120 12, Form 1120-H 17, Form 1120-S 25, Form 8804 31, Form 1041
  03/04/05 for a bankruptcy estate, another estate or a trust) and the printed lines 1-8 (line 5b's
  short-year reasons: initial return, final return, change in accounting period, consolidated return
  to be filed, other with an explanation). Check the codes against the final form.
- Instructions for Form 7004 (12/2025), https://www.irs.gov/node/40711: line 3 only for the common
  parent of a consolidated group, with a statement of each member's name, address and EIN; line 4 only
  to request an additional extension after the automatic one under 26 CFR 1.6081-5 (3 months for
  partnerships and S corporations, 4 for C corporations), not built here; line 5a for a non-calendar
  year; line 6 the tentative total tax (-0- if none); line 7 payments and refundable credits; line 8
  the balance due; Form 7004 doesn't extend the time to pay; an association electing Form 1120-H
  requests the extension "using the original form type assigned to the entity".

Due dates come from taxora.return_due_dates.
"""
import datetime

from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest
from .return_due_dates import due_dates

SOURCE = "Form 7004 (Rev. December 2025) draft and its instructions (12/2025)"
CODES = {"1065": "09", "1120": "12", "1120-H": "17", "1120-S": "25", "8804": "31",
         "1041_bankruptcy_estate": "03", "1041_estate": "04", "1041_trust": "05"}
REASONS = ("initial_return", "final_return", "change_in_accounting_period", "consolidated_return_to_be_filed",
           "other")
ROOT = ("return_form", "irs_assigned_form_type", "tax_year_begins", "tax_year_ends", "short_year_reason",
        "short_year_explanation", "foreign_corporation_without_us_office", "consolidated_parent_members",
        "tentative_total_tax", "total_payments_and_credits", "source_id", "reviewed")
MEMBER = ("name", "address", "ein")


def _day(v, label):
    try:
        d = datetime.date.fromisoformat(v) if type(v) is str else None
    except ValueError:
        d = None
    if d is None or d.isoformat() != v:
        raise WorkpaperError(f"{label} must be a YYYY-MM-DD date.")
    return d


def application(q, expected_digest):
    """Return Form 7004 lines 1-8, the date it is due and the extended due date."""
    if type(expected_digest) is not str or digest(q) != expected_digest:
        raise WorkpaperError("Form 7004 input changed after review.")
    shape(q, ROOT)
    reviewed(q["reviewed"])
    ident(q["source_id"])
    form = q["return_form"]
    if form not in CODES:
        raise WorkpaperError("Form 7004 here covers Forms 1065, 1120, 1120-H, 1120-S, 8804 and 1041.")
    review = []
    code_form = form
    if form == "1120-H":
        assigned = q["irs_assigned_form_type"]
        if assigned not in ("1120", "1120-H"):
            raise WorkpaperError("Give the form type the IRS assigned to the association (1120 or 1120-H).")
        code_form = assigned
        review.append("The instructions say an association electing Form 1120-H uses the original form type "
                      "assigned to the entity; confirm that type on the IRS notice.")
    elif q["irs_assigned_form_type"] is not None:
        raise WorkpaperError("The assigned form type is asked only for Form 1120-H.")
    begins = _day(q["tax_year_begins"], "Tax year beginning")
    ends = _day(q["tax_year_ends"], "Tax year ending")
    dates = due_dates("1041" if form.startswith("1041") else form, ends, begins)
    calendar_year = begins == datetime.date(begins.year, 1, 1) and ends == datetime.date(begins.year, 12, 31)
    full = (ends - begins).days >= 364
    reason = q["short_year_reason"]
    if full:
        if reason is not None:
            raise WorkpaperError("Line 5b is only for a tax year of less than 12 months.")
    else:
        if reason not in REASONS:
            raise WorkpaperError("Check the reason for the short tax year on line 5b.")
        if reason == "other" and not (type(q["short_year_explanation"]) is str and q["short_year_explanation"].strip()):
            raise WorkpaperError("Line 5b Other needs an attached explanation.")
        if reason == "change_in_accounting_period":
            review.append("A change in accounting period needs IRS approval unless an exception applies.")
        if (ends - begins).days >= 357:
            review.append("Check whether this is a 52-53 week year rather than a short year.")
    if reason != "other" and q["short_year_explanation"] is not None:
        raise WorkpaperError("An explanation goes only with line 5b Other.")
    foreign = q["foreign_corporation_without_us_office"]
    if foreign is not False:
        raise WorkpaperError("Line 2 (a foreign corporation without a U.S. office) is not built.")
    members = q["consolidated_parent_members"]
    if members is not None:
        if form != "1120" or type(members) is not list or not members:
            raise WorkpaperError("Line 3 is only for the common parent of a consolidated group, with its members.")
        for m in members:
            shape(m, MEMBER)
            if not all(type(m[k]) is str and m[k].strip() for k in MEMBER):
                raise WorkpaperError("Each member needs a name, address and EIN.")
        review.append("Attach the statement of each member's name, address and EIN.")
    tax = cents(q["tentative_total_tax"])
    paid = cents(q["total_payments_and_credits"])
    if form == "1065" and tax:
        raise WorkpaperError("A partnership owes no income tax on Form 1065; line 6 is -0-.")
    lines = {"1": CODES[code_form], "2": foreign, "3": members is not None, "4": False,
             "5a": None if calendar_year else {"begins": begins.isoformat(), "ends": ends.isoformat()},
             "5b": reason, "6": usd(tax), "7": usd(paid), "8": usd(max(0, tax - paid))}
    if paid > tax:
        review.append("Payments are more than the tentative tax; line 8 is zero.")
    lines["5a_calendar_year"] = begins.year if calendar_year else None
    return {"lines": lines,
            "form_7004_due": dates["form_7004_due"], "extended_due_date": dates["extended_due_date"],
            "pay_by": dates["original_due_date"],
            "review": review + dates["notes"], "source": SOURCE}
