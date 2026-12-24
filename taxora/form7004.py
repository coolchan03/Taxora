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
  partnerships and S corporations, 4 for C corporations); line 5a for a non-calendar
  year; line 6 the tentative total tax (-0- if none); line 7 payments and refundable credits; line 8
  the balance due; Form 7004 doesn't extend the time to pay; an association electing Form 1120-H
  requests the extension "using the original form type assigned to the entity".

Due dates come from taxora.return_due_dates.
Line 4 (final Form 7004 Rev. December 2025, f7004--2025.pdf, and i7004 line 4, read 2026-12-24): an entity
that qualifies under Regulations section 1.6081-5 (a partnership keeping its books and records outside the
United States and Puerto Rico; a domestic corporation doing business and keeping its books outside them; a
domestic corporation whose principal income is from the U.S. territories) must file and pay by the 15th day
of the 6th month after the year ends, and line 4 asks for an additional 3 months (partnerships and S
corporations) or 4 months (C corporations). Optional input `section_1_6081_5` names the category; a foreign
corporation with a U.S. office files Form 1120-F, which isn't covered here.
"""
import datetime

from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, guided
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
SECTION_1_6081_5 = {"partnership_books_outside_us": ("1065",),
                    "domestic_corporation_business_and_books_outside_us": ("1120", "1120-S"),
                    "domestic_corporation_income_from_territories": ("1120", "1120-S")}


def _day(v, label):
    try:
        d = datetime.date.fromisoformat(v) if type(v) is str else None
    except ValueError:
        d = None
    if d is None or d.isoformat() != v:
        raise guided("Form 7004", label,
            f"{label} must be a YYYY-MM-DD date.",
            "Enter " + label + " as YYYY-MM-DD.")
    return d


def application(q, expected_digest):
    """Return Form 7004 lines 1-8, the date it is due and the extended due date."""
    if type(expected_digest) is not str or digest(q) != expected_digest:
        raise guided("Form 7004", "Review digest",
            "Form 7004 input changed after review.",
            "Review the changed input again and recompute its digest.")
    q = dict(q)
    qualifies = q.pop("section_1_6081_5", None)
    shape(q, ROOT)
    reviewed(q["reviewed"])
    ident(q["source_id"])
    form = q["return_form"]
    if form not in CODES:
        raise guided("Form 7004", "Return form",
            "Form 7004 here covers Forms 1065, 1120, 1120-H, 1120-S, 8804 and 1041.",
            "Choose one of the listed return forms.")
    review = []
    code_form = form
    if form == "1120-H":
        assigned = q["irs_assigned_form_type"]
        if assigned not in ("1120", "1120-H"):
            raise guided("Form 7004", "Form type",
                "Give the form type the IRS assigned to the association (1120 or 1120-H).",
                "Enter the form type assigned to the association, 1120 or 1120-H, as shown on the IRS notice.")
        code_form = assigned
        review.append("The instructions say an association electing Form 1120-H uses the original form type "
                      "assigned to the entity; confirm that type on the IRS notice.")
    elif q["irs_assigned_form_type"] is not None:
        raise guided("Form 7004", "Form type",
            "The assigned form type is asked only for Form 1120-H.",
            "Remove the assigned form type for forms other than 1120-H.")
    begins = _day(q["tax_year_begins"], "Tax year beginning")
    ends = _day(q["tax_year_ends"], "Tax year ending")
    dates = due_dates("1041" if form.startswith("1041") else form, ends, begins)
    calendar_year = begins == datetime.date(begins.year, 1, 1) and ends == datetime.date(begins.year, 12, 31)
    full = (ends - begins).days >= 364
    reason = q["short_year_reason"]
    if full:
        if reason is not None:
            raise guided("Form 7004", "Line 5b",
                "Line 5b is only for a tax year of less than 12 months.",
                "Remove the line 5b reason for a 12-month tax year.")
    else:
        if reason not in REASONS:
            raise guided("Form 7004", "Line 5b",
                "Check the reason for the short tax year on line 5b.",
                "Check the reason for the short tax year.")
        if reason == "other" and not (type(q["short_year_explanation"]) is str and q["short_year_explanation"].strip()):
            raise guided("Form 7004", "Line 5b",
                "Line 5b Other needs an attached explanation.",
                "Attach the explanation for Other.")
        if reason == "change_in_accounting_period":
            review.append("A change in accounting period needs IRS approval unless an exception applies.")
        if (ends - begins).days >= 357:
            review.append("Check whether this is a 52-53 week year rather than a short year.")
    if reason != "other" and q["short_year_explanation"] is not None:
        raise guided("Form 7004", "Line 5b",
            "An explanation goes only with line 5b Other.",
            "Remove the explanation, or choose Other.")
    foreign = q["foreign_corporation_without_us_office"]
    if foreign is not False:
        raise guided("Form 7004", "Line 2",
            "Line 2 (a foreign corporation without a U.S. office) is not built.",
            "File this extension outside the package.")
    members = q["consolidated_parent_members"]
    if members is not None:
        if form != "1120" or type(members) is not list or not members:
            raise guided("Form 7004", "Line 3",
                "Line 3 is only for the common parent of a consolidated group, with its members.",
                "Check line 3 only for a consolidated group common parent and list its members.")
        for m in members:
            shape(m, MEMBER)
            if not all(type(m[k]) is str and m[k].strip() for k in MEMBER):
                raise guided("Form 7004", "Line 3 members",
                    "Each member needs a name, address and EIN.",
                    "Give each member a name, address and EIN.")
        review.append("Attach the statement of each member's name, address and EIN.")
    tax = cents(q["tentative_total_tax"])
    paid = cents(q["total_payments_and_credits"])
    if form == "1065" and tax:
        raise guided("Form 7004", "Line 6",
            "A partnership owes no income tax on Form 1065; line 6 is -0-.",
            "Enter zero tentative tax for Form 1065.")
    if qualifies is not None:
        if qualifies not in SECTION_1_6081_5 or form not in SECTION_1_6081_5[qualifies]:
            raise guided("Form 7004", "Line 4",
                "Line 4 is for a partnership keeping its books outside the United States and Puerto Rico, or a "
                "domestic corporation doing business and keeping its books outside them or earning its principal "
                "income in the U.S. territories (Regulations section 1.6081-5).",
                "Name the category that fits the return form, or leave section_1_6081_5 out.")
        from .return_due_dates import next_business_day
        y, mth = (ends.year + (ends.month + 6 - 1) // 12, (ends.month + 6 - 1) % 12 + 1)
        june15 = next_business_day(datetime.date(y, mth, 15))
        more = 4 if form == "1120" else 3
        ey, em = (y + (mth + more - 1) // 12, (mth + more - 1) % 12 + 1)
        dates = dict(dates, original_due_date=june15.isoformat(), form_7004_due=june15.isoformat(),
                     extended_due_date=next_business_day(datetime.date(ey, em, 15)).isoformat())
        review.append("Attach a statement to the return saying the entity qualifies under Regulations section "
                      "1.6081-5; the additional extension is to file, not to pay.")
    lines = {"1": CODES[code_form], "2": foreign, "3": members is not None, "4": qualifies is not None,
             "5a": None if calendar_year else {"begins": begins.isoformat(), "ends": ends.isoformat()},
             "5b": reason, "6": usd(tax), "7": usd(paid), "8": usd(max(0, tax - paid))}
    if paid > tax:
        review.append("Payments are more than the tentative tax; line 8 is zero.")
    lines["5a_calendar_year"] = begins.year if calendar_year else None
    return {"lines": lines,
            "form_7004_due": dates["form_7004_due"], "extended_due_date": dates["extended_due_date"],
            "pay_by": dates["original_due_date"],
            "review": review + dates["notes"], "source": SOURCE}
