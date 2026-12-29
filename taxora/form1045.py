"""Form 1045 (2025), Application for Tentative Refund: computation of decrease in tax, lines 10-34.

Sources (pinned, data/irs-2025-pdf-sha256.json):
- f1045--2025.pdf, SHA-256 13c697f0107ff6132288333f2d6a9e8ee4110ddbaa654428ed9107629b5c851f.
- i1045--2025.pdf, SHA-256 ba5f04a1c504220d828a2095a213351b507110fa3fa045bdc227c1cded7a9c3b.

One pair of "Before carryback" and "After carryback" columns is completed for each
preceding tax year, earliest first, up to the three pairs printed on the form.
Within each column:
  line 13 = line 11 - line 12
  line 15 = line 13 - line 14
  line 19 = lines 16 + 17 + 18
  line 23 = lines 20 + 21 + 22
  line 24 = line 19 - line 23 (not below zero; see instructions)
  line 30 = lines 24 + 25 + 26 + 27 + 28 + 29 (line 28 is reserved and must be zero)
The amount on line 31 is the "After carryback" amount from line 30 for each year.
Line 32 is the decrease in tax for each year: line 30 "Before carryback" minus line 31.
Line 33 is a reviewed claim-of-right overpayment under section 1341(b)(1).
The refund total is the sum of line 32 for all years plus line 33.

If line 1a (NOL) and line 1c (net section 1256 contracts loss) are both blank, the
form says to skip lines 10 through 15 (for example, an unused general business credit
only).  ``claim`` holds the reviewed line 1 amounts: ``1a``, ``1b`` and ``1c``.
When lines 10-15 are active, lines 11, 12 and 14 are required in both columns; line 10 defaults to zero.
Line 11 (AGI) and the derived lines 13 and 15 may be negative.  Tax and credit input
lines are zero or more.  A credit total above the tax before credits (line 24 below
zero) is refused.

Entered, not computed: the before-carryback and after-carryback line amounts (they
come from the original return and the refigured return), the tax figures and credits,
line 33, and the direct deposit fields.  ``direct_deposit`` validates the line 34
routing number, account number and account type and returns the page 2 screen values;
``calculate(..., deposit=...)`` adds them to the result when there is a refund.
``eligibility`` checks the reviewed claimant, filing deadline, original-return filing
date, NOL type (farming or insurance only for a 2025 loss), section 965 year bar and
column count against the 2025 instructions.  Interest, penalties, payment application
and the Form 172 NOL computation are not part of this module.

``letter_detail(...)`` is the separate reviewed workpaper helper for the lettered line 1
claims and the attachments, statements and explanations printed in the 2025 instructions
(What To Attach, lines 1b, 1c, 16, 22, 29 and 33).  It returns the official line 1
descriptions with amounts, a checklist of the What To Attach and per-line requirement
texts, and the reviewer's attachment confirmations and detail text.  ``calculate(...)``
accepts the same mapping as ``detail=`` and adds it under ``letter_detail``; existing
calculate calls without ``detail`` are unchanged.  It is a review workpaper, not a
filing-readiness determination.
"""
import datetime
import re
from decimal import Decimal, localcontext

from taxora.diagnostics import refuse
from taxora.money import arithmetic_context, amount, money

FORM = "Form 1045"
ZERO = Decimal("0.00")
SOURCES = {
    "f1045--2025.pdf": "13c697f0107ff6132288333f2d6a9e8ee4110ddbaa654428ed9107629b5c851f",
    "i1045--2025.pdf": "ba5f04a1c504220d828a2095a213351b507110fa3fa045bdc227c1cded7a9c3b",
}
CLAIM_LINES = ("1a", "1b", "1c")
# Input lines completed by the preparer; lines 13, 15, 19, 23, 24, 30, 31 and 32 are derived.
INPUT_LINES = ("10", "11", "12", "14", "16", "17", "18", "20", "21", "22", "25", "26", "27", "28", "29")
NOL_LINES = ("10", "11", "12", "14")
REQUIRED_NOL_LINES = ("11", "12", "14")
NONNEGATIVE = ("10", "12", "14", "16", "17", "18", "20", "21", "22", "25", "26", "27", "28", "29")


def _s(line, value):
    try:
        return money(value if isinstance(value, str) else str(value))
    except ValueError:
        raise refuse(FORM, line, f"Form 1045 line {line} must be an amount with at most two decimals.",
                     f"Enter line {line} as a number such as 1200.50.") from None


def validate_years(columns):
    """Check that a carryback has 1 to 3 year columns, each with before/after mappings."""
    if type(columns) not in (list, tuple) or not 1 <= len(columns) <= 3:
        raise refuse(FORM, "10-32", "Form 1045 has room for one to three preceding tax years.",
                     "Give 1, 2 or 3 year entries, each with before and after amounts.")
    out = []
    for index, column in enumerate(columns, start=1):
        if type(column) is not dict:
            raise refuse(FORM, "10-32", f"Carryback year {index} must be a mapping.",
                         "Give each year as {'label': ..., 'before': {...}, 'after': {...}}.")
        unknown = sorted(set(column) - {"label", "before", "after"})
        if unknown:
            raise refuse(FORM, "10-32", f"Unknown carryback year field {unknown[0]!r}.",
                         "Use only label, before and after for each year.")
        if "label" in column and (type(column["label"]) is not str or len(column["label"]) > 60):
            raise refuse(FORM, "10-32", "The year label must be text of 60 characters or fewer.",
                         "Shorten the year label or leave it out.")
        for side in ("before", "after"):
            if type(column.get(side)) is not dict:
                raise refuse(FORM, side, f"Carryback year {index} needs a {side} carryback mapping.",
                             f"Enter the {side} carryback amounts for this year.")
        out.append(column)
    return out


def _side(values, side, *, active):
    if type(values) is not dict:
        raise refuse(FORM, side, f"The {side} carryback amounts must be a mapping.",
                     f"Enter the {side} carryback line amounts.")
    unknown = sorted(set(values) - set(INPUT_LINES) - set(NOL_LINES))
    if unknown:
        raise refuse(FORM, unknown[0], f"Line {unknown[0]} is not a Form 1045 input line or is computed by the form.",
                     "Enter only lines 10-12, 14, 16-18, 20-22 and 25-29; lines 13, 15, 19, 23, 24 and 30-32 are computed.")
    if active:
        missing = [line for line in REQUIRED_NOL_LINES if line not in values]
        if missing:
            raise refuse(FORM, missing[0], f"Form 1045 line {missing[0]} is required when an NOL or net section 1256 loss is carried back.",
                         f"Enter line {missing[0]} in both the before and after columns, using 0 where it does not apply.")
    v = {line: _s(line, values[line]) for line in INPUT_LINES if line in values}
    for line in INPUT_LINES:
        v.setdefault(line, ZERO)
    for line in NONNEGATIVE:
        if v[line] < ZERO:
            raise refuse(FORM, line, f"Form 1045 line {line} cannot be negative.",
                         f"Enter line {line} as zero or a positive amount.")
    if v["28"] != ZERO:
        raise refuse(FORM, "28", "Form 1045 line 28 is reserved for future use; a nonzero amount cannot be calculated.",
                     "Enter 0 on line 28 and report the tax on the line that applies.")
    l13 = v["11"] - v["12"]
    l15 = l13 - v["14"]
    l19 = v["16"] + v["17"] + v["18"]
    l23 = v["20"] + v["21"] + v["22"]
    l24 = l19 - l23
    if l24 < ZERO:
        raise refuse(FORM, "24", "Form 1045 line 23 credits are more than line 19 tax before credits.",
                     "Check lines 20-22; credits allowed for the year cannot exceed the tax on lines 16-18.")
    l30 = l24 + v["25"] + v["26"] + v["27"] + v["28"] + v["29"]
    out = dict(v)
    out.update({"13": l13, "15": l15, "19": l19, "23": l23, "24": l24, "30": l30})
    return out


FILING_CLAIMANTS = ("individual", "estate", "trust")
NOL_KINDS = ("farming", "insurance", "none")
_ROUTING = re.compile(r"(?:0[1-9]|1[0-2]|2[1-9]|3[0-2])[0-9]{7}")
_ACCOUNT = re.compile(r"[A-Za-z0-9-]{1,17}")
_DIRECT_DEPOSIT_FIELDS = {"routing": "1045:p2:w86", "account": "1045:p2:w87",
                          "checking": "1045:p2:cb1", "savings": "1045:p2:cb2"}


def _iso_date(value, line, label):
    if type(value) is not str:
        raise refuse(FORM, line, f"{label} must be a date like 2025-12-31.",
                     f"Enter {label.lower()} as YYYY-MM-DD.")
    try:
        return datetime.date.fromisoformat(value)
    except ValueError:
        raise refuse(FORM, line, f"{label} must be a valid date like 2025-12-31.",
                     f"Enter {label.lower()} as YYYY-MM-DD.") from None


def _one_year_later(value):
    try:
        return value.replace(year=value.year + 1)
    except ValueError:                 # February 29 to February 28
        return value.replace(year=value.year + 1, day=28)


def direct_deposit(*, routing_number, account_number, account_type):
    """Line 34 direct deposit screen values: routing w86, account w87 and the checking/savings box."""
    if type(routing_number) is not str or not _ROUTING.fullmatch(routing_number):
        raise refuse(FORM, "34a", "Form 1045 line 34a routing number must be a 9-digit bank routing number.",
                     "Enter the 9-digit routing number from a check or bank statement.")
    if (type(account_number) is not str or not _ACCOUNT.fullmatch(account_number)
            or not account_number.strip("-")):
        raise refuse(FORM, "34c", "Form 1045 line 34c account number must be 1 to 17 letters, digits or dashes.",
                     "Enter the account number with no spaces, up to 17 characters.")
    if account_type not in ("checking", "savings"):
        raise refuse(FORM, "34b", "Form 1045 line 34b account type must be checking or savings.",
                     "Choose checking or savings for direct deposit.")
    out = {_DIRECT_DEPOSIT_FIELDS["routing"]: routing_number,
           _DIRECT_DEPOSIT_FIELDS["account"]: account_number}
    out[_DIRECT_DEPOSIT_FIELDS[account_type]] = "X"
    return out


def eligibility(*, claimant, loss_year_end, filing_date, original_return_filing_date, claim,
                claim_of_right_overpayment="0", nol_kind=None, section_965_year=False,
                column_count, reviewed):
    """Reviewed Form 1045 eligibility facts from the 2025 instructions.

    Checks who can file, the 1-year filing deadline, that the 2025 return was filed no
    later than the Form 1045, the 2-year limit for a farming or insurance NOL, the section
    965 year bar for NOLs and the 1-3 printed year columns.  It does not figure tax.
    """
    if reviewed is not True:
        raise refuse(FORM, "n/a", "Form 1045 eligibility facts require an explicitly reviewed input set.",
                     "Review the claimant, dates and claim facts, then mark them reviewed.")
    if claimant not in FILING_CLAIMANTS:
        raise refuse(FORM, "Who can file", "Form 1045 is filed by an individual, an estate or a trust.",
                     "Use Form 1139 for a corporation, or check the claimant type.")
    if type(claim) is not dict:
        raise refuse(FORM, "1", "Form 1045 line 1 must be a mapping with 1a, 1b and/or 1c.",
                     "Enter the NOL, unused general business credit and net section 1256 loss claim amounts on line 1.")
    unknown = sorted(set(claim) - set(CLAIM_LINES))
    if unknown:
        raise refuse(FORM, "1", f"Unknown Form 1045 claim line {unknown[0]!r}.",
                     "Use line 1a (NOL), 1b (unused general business credit) or 1c (net section 1256 contracts loss).")
    c = {line: _s(line, claim.get(line, "0")) for line in CLAIM_LINES}
    for line in CLAIM_LINES:
        if c[line] < ZERO:
            raise refuse(FORM, line, f"Form 1045 line {line} cannot be negative.",
                         f"Enter line {line} as zero or a positive amount.")
    l33 = _s("33", claim_of_right_overpayment)
    if l33 < ZERO:
        raise refuse(FORM, "33", "Form 1045 line 33 cannot be negative.",
                     "Enter line 33 as zero or a positive amount.")
    if not any(c.values()) and l33 == ZERO:
        raise refuse(FORM, "1", "Form 1045 needs a carryback on line 1 or a claim-of-right amount on line 33.",
                     "Enter line 1a, 1b or 1c, or line 33.")
    if type(column_count) is not int or not 1 <= column_count <= 3:
        raise refuse(FORM, "10-32", "Form 1045 has room for one to three preceding tax years.",
                     "Give 1, 2 or 3 carryback year columns.")
    if type(section_965_year) is not bool:
        raise refuse(FORM, "1a", "Answer yes or no for a section 965 year in the carryback period.",
                     "Set section_965_year to true or false.")
    loss_end = _iso_date(loss_year_end, "When To File", "End of the loss year")
    filed = _iso_date(filing_date, "When To File", "Form 1045 filing date")
    original = _iso_date(original_return_filing_date, "When To File", "2025 income tax return filing date")
    if filed <= loss_end or original <= loss_end:
        raise refuse(FORM, "When To File", "Form 1045 and the income tax return are filed after the loss year ends.",
                     "Enter dates after the end of the loss year.")
    if filed < original:
        raise refuse(FORM, "When To File", "Do not file Form 1045 before you file your 2025 income tax return.",
                     "File the 2025 income tax return first, then file Form 1045.")
    deadline = _one_year_later(loss_end)
    if filed > deadline:
        raise refuse(FORM, "When To File",
                     f"Form 1045 must be filed within 1 year after the end of the loss year ({deadline.isoformat()}).",
                     "Use an amended return for a claim filed after the 1-year deadline.")
    if nol_kind not in (None, "") and nol_kind not in NOL_KINDS:
        raise refuse(FORM, "1a", "NOL type must be farming, insurance or none.",
                     "Set nol_kind to farming, insurance or none.")
    if c["1a"] > ZERO:
        if nol_kind not in ("farming", "insurance"):
            raise refuse(FORM, "1a",
                         "For a 2025 loss, only a farming loss or an insurance company loss can be carried back on Form 1045.",
                         "Carry a non-farming NOL forward, or set nol_kind to farming or insurance when it applies.")
        if section_965_year:
            raise refuse(FORM, "1a",
                         "An NOL cannot be carried back to a section 965 year on Form 1045.",
                         "Use an amended return to carry the NOL back to a section 965 year.")
        if column_count > 2:
            raise refuse(FORM, "10-32", "A farming or insurance NOL can be carried back 2 years.",
                         "Use no more than two year columns for the NOL carryback.")
    return {"form": FORM, "tax_year": 2025, "claimant": claimant,
            "loss_year_end": loss_end.isoformat(), "filing_date": filed.isoformat(),
            "filing_deadline": deadline.isoformat(),
            "original_return_filing_date": original.isoformat(),
            "nol_kind": nol_kind if c["1a"] > ZERO else None,
            "nol_carryback_years": 2 if c["1a"] > ZERO else 0,
            "section_965_year": section_965_year, "column_count": column_count,
            "sources": dict(SOURCES)}


# Official lettered line 1 captions from f1045--2025.pdf and the matching instruction text
# from i1045--2025.pdf.  Keep these strings in step with the pinned PDFs.
_CLAIM_DESCRIPTIONS = {
    "1a": ("Net operating loss (NOL) (Form 172)",
           "See the Instructions for Form 172 for more details on NOLs."),
    "1b": ("Unused general business credit",
           "If you claim a tentative refund based on the carryback of an unused general business "
           "credit, attach a detailed computation showing how you figured the credit carryback "
           "and a recomputation of the credit after you apply the carryback. See Code section 39."),
    "1c": ("Net section 1256 contracts loss",
           "Reflect the carryback as a reduction to your adjusted gross income in the “After "
           "carryback” column on line 11. Attach to Form 1045 a copy of Form 6781 and Schedule D "
           "(Form 1040) for the year of the net section 1256 contracts loss, as well as an amended "
           "Form 6781 and an amended Schedule D (Form 1040) for each carryback year. See Code "
           "section 1212(c) for more detail."),
}

# The 2025 What To Attach list (i1045--2025.pdf, page 1-2), in printed order.
_WHAT_TO_ATTACH = (
    ("individual_return",
     "If you are an individual, your 2025 Form 1040, or pages 1 through 3 of your 2025 Form "
     "1040-SR, and Schedules 1 through 3, and A, D, F, and J (Form 1040), if applicable."),
    ("form_4952", "Any Form 4952, Investment Interest Expense Deduction, attached to your 2025 income tax return."),
    ("form_461", "Form 461, Limitation on Business Losses."),
    ("k1_k2_k3", "All Schedules K-1, K-2, and K-3 you received from partnerships, S corporations, "
                 "estates, or trusts that contribute to the carryback."),
    ("extension_application", "Any application for extension of time to file your 2025 income tax return."),
    ("form_8886", "All Forms 8886, Reportable Transaction Disclosure Statement, attached to your 2025 "
                  "income tax return."),
    ("form_8302", "Forms 8302, Electronic Deposit of Tax Refund of $1 Million or More."),
    ("amtnol_atnold_calculation", "Alternative Minimum Tax Net Operating Loss (AMTNOL) or Alternative Tax "
                                  "Net Operating Loss Deduction (ATNOLD) calculation."),
    ("form_6251", "Form 6251, Alternative Minimum Tax—Individuals, for each loss year."),
    ("allocation_schedules", "Any detailed allocation schedules for a filing status change or for "
                             "different spouses between the gain and loss years; see the "
                             "Instructions for Form 172."),
    ("election_statement", "Any applicable election statement."),
    ("carryback_forms", "All other forms and schedules from which a carryback results, such as "
                        "Schedule C (Form 1040); Form 3800, General Business Credit; Form 6478, "
                        "Biofuel Producer Credit; Form 6781, Gains and Losses From Section 1256 "
                        "Contracts and Straddles; or Form 3468, Investment Credit."),
    ("refigured_forms", "Also attach to Form 1045 copies of all forms or schedules for items refigured "
                        "in the carryback years, such as Form 3800; Form 6251 (original and revised for "
                        "each gain year); Schedule 8812 (Form 1040), and/or worksheets; Form 6781; "
                        "Form 8960; Form 8962; and Form 8995 and/or Form 8995-A."),
    ("estate_trust_return", "Estates and trusts, attach copies of Form 1041 with accompanying "
                            "schedules, and any forms, computation sheets, and elections outlined "
                            "above, if applicable."),
)

# Per-line attachment requirements in the 2025 instructions, with the line and trigger.
_LINE_ATTACHMENTS = (
    ("line1b_computation", "1b",
     "Attach a detailed computation showing how you figured the credit carryback and a "
     "recomputation of the credit after you apply the carryback. See Code section 39.",
     lambda result: Decimal(result["claim"]["1b"]) > ZERO),
    ("line1c_forms_6781_schedule_d", "1c",
     "Attach to Form 1045 a copy of Form 6781 and Schedule D (Form 1040) for the year of the net "
     "section 1256 contracts loss, as well as an amended Form 6781 and an amended Schedule D "
     "(Form 1040) for each carryback year.",
     lambda result: Decimal(result["claim"]["1c"]) > ZERO),
    ("line33_computation", "33",
     "Also, attach a computation showing the information required by Regulations section "
     "5.6411-1(d).",
     lambda result: Decimal(result["line33"]) > ZERO),
)

# Line 16/22/29 explanation or identification details required by i1045--2025.pdf.
_DETAIL_FIELDS = (
    ("line16_tax_method", "16",
     "Attach any schedule used to figure your tax or an explanation of the method used to "
     "figure the tax and, if necessary, a detailed computation.",
     lambda result: _needs_tax_method(result)),
    ("line22_credits", "22", "If you make an entry on this line, identify the credit(s) claimed.",
     lambda result: _any_column_line(result, "22")),
    ("line29_taxes", "29", "If you make an entry on this line, identify the taxes that apply.",
     lambda result: _any_column_line(result, "29")),
)

ATTACHMENT_KEYS = tuple(key for key, _ in _WHAT_TO_ATTACH) + tuple(item[0] for item in _LINE_ATTACHMENTS)


def _any_after_line(result, line):
    for column in result["columns"]:
        if Decimal(column["after"].get(line, "0.00")) > ZERO:
            return True
    return False


def _any_column_line(result, line):
    for column in result["columns"]:
        for side in ("before", "after"):
            if Decimal(column[side].get(line, "0.00")) > ZERO:
                return True
    return False


def _needs_tax_method(result):
    # The line 16 instruction refigures tax from the after-carryback line 15; a credit-only
    # claim skips lines 10-15 and does not refigure the tax.
    return not result["skip_lines_10_15"] and _any_after_line(result, "16")


def _attachment_confirmations(attachments):
    if type(attachments) is not dict:
        raise refuse(FORM, "Attachments", "Form 1045 attachments need a reviewed confirmation mapping.",
                     "Give each official attachment key as attached or not_applicable.")
    unknown = sorted(set(attachments) - set(ATTACHMENT_KEYS))
    if unknown:
        raise refuse(FORM, "Attachments", f"Unknown Form 1045 attachment item {unknown[0]!r}.",
                     "Use only the official What To Attach and line requirement keys.")
    missing = [key for key in ATTACHMENT_KEYS if key not in attachments]
    if missing:
        raise refuse(FORM, "Attachments", f"Form 1045 attachment review is missing {missing[0]!r}.",
                     "Mark every official attachment item attached or not_applicable.")
    for key in ATTACHMENT_KEYS:
        if attachments[key] not in ("attached", "not_applicable"):
            raise refuse(FORM, "Attachments", f"Form 1045 attachment item {key!r} must be attached or not_applicable.",
                         "Review the official attachment item and choose attached or not_applicable.")
    return {key: attachments[key] for key in ATTACHMENT_KEYS}


def _build_letter_detail(result, *, attachments, details=None, claimant=None, reviewed):
    if reviewed is not True:
        raise refuse(FORM, "Letter detail", "Form 1045 letter detail needs an explicitly reviewed input set.",
                     "Review the line 1 letters, attachments and explanations, then mark them reviewed.")
    if claimant not in (None, *FILING_CLAIMANTS):
        raise refuse(FORM, "Who can file", "Form 1045 is filed by an individual, an estate or a trust.",
                     "Check the claimant type.")
    confirmed = _attachment_confirmations(attachments)
    if claimant == "individual" and confirmed["individual_return"] != "attached":
        raise refuse(FORM, "What To Attach", "For an individual, attach the 2025 Form 1040 or 1040-SR and applicable schedules.",
                     "Mark individual_return attached after attaching the return and schedules.")
    if claimant in ("estate", "trust") and confirmed["estate_trust_return"] != "attached":
        raise refuse(FORM, "What To Attach", "For an estate or trust, attach Form 1041 with its schedules.",
                     "Mark estate_trust_return attached after attaching Form 1041 and its schedules.")
    if Decimal(result["refund_total"]) >= Decimal("1000000.00") and confirmed["form_8302"] != "attached":
        raise refuse(FORM, "Line 34", "A refund of $1 million or more needs Form 8302.",
                     "Attach Form 8302 and mark form_8302 attached.")
    claims = []
    for line in CLAIM_LINES:
        description, instruction = _CLAIM_DESCRIPTIONS[line]
        amount = result["claim"][line]
        claims.append({"line": line, "description": description, "amount": amount,
                       "selected": Decimal(amount) > ZERO, "instruction": instruction})
    what = []
    for key, requirement in _WHAT_TO_ATTACH:
        what.append({"key": key, "requirement": requirement, "status": confirmed[key]})
    line_requirements = []
    for key, line, requirement, trigger in _LINE_ATTACHMENTS:
        triggered = bool(trigger(result))
        status = confirmed[key]
        if triggered and status != "attached":
            raise refuse(FORM, line, f"Form 1045 line {line}: {requirement}",
                         f"Attach the required document and mark {key} attached before relying on this workpaper.")
        line_requirements.append({"key": key, "line": line, "requirement": requirement,
                                  "triggered": triggered, "status": status})
    if details is None:
        details = {}
    if type(details) is not dict:
        raise refuse(FORM, "Letter detail", "Form 1045 detail text must be a mapping.",
                     "Give the line 16, 22 and 29 detail text by key.")
    detail_keys = tuple(item[0] for item in _DETAIL_FIELDS)
    unknown = sorted(set(details) - set(detail_keys))
    if unknown:
        raise refuse(FORM, "Letter detail", f"Unknown Form 1045 detail item {unknown[0]!r}.",
                     "Use line16_tax_method, line22_credits and line29_taxes.")
    detail_values = {}
    for key, line, requirement, trigger in _DETAIL_FIELDS:
        triggered = bool(trigger(result))
        text = details.get(key, "")
        if text is None:
            text = ""
        if not isinstance(text, str):
            raise refuse(FORM, line, f"Form 1045 line {line} detail must be text.",
                         f"Enter the required {key} detail as text.")
        text = text.strip()
        if triggered and not text:
            raise refuse(FORM, line, f"Form 1045 line {line}: {requirement}",
                         f"Enter the required detail for {key} in the reviewed detail mapping.")
        detail_values[key] = text
    return {"form": FORM, "tax_year": 2025, "claimant": claimant, "claims": claims,
            "what_to_attach": what, "line_requirements": line_requirements,
            "details": detail_values, "attachment_confirmations": confirmed,
            "reviewed": True, "sources": dict(SOURCES)}


def calculate(*, columns, claim, claim_of_right_overpayment="0", reviewed, deposit=None, detail=None):
    """Figure Form 1045 lines 10-34 from reviewed before/after columns and claim lines.

    ``columns``: 1-3 mappings, each ``{"label": str (optional), "before": {line: amount},
    "after": {line: amount}}``.  ``claim``: mapping with line 1a, 1b and/or 1c amounts.
    ``claim_of_right_overpayment``: line 33 amount (section 1341(b)(1)).
    ``deposit``: optional mapping with routing_number, account_number and account_type;
    it fills the line 34 direct deposit screen fields when the refund total is positive.
    ``detail``: optional reviewed workpaper mapping with ``attachments``, optional ``details``
    and optional ``claimant``; when given, the validated letter detail is added under
    ``letter_detail``.  Existing calls without it are unchanged.
    Returns formatted line strings per column plus ``total_decrease`` and ``refund_total``.
    """
    if reviewed is not True:
        raise refuse(FORM, "n/a", "Form 1045 requires an explicitly reviewed input set.",
                     "Review every carryback year and the claim lines, then mark the input set reviewed.")
    years = validate_years(columns)
    if type(claim) is not dict:
        raise refuse(FORM, "1", "Form 1045 line 1 must be a mapping with 1a, 1b and/or 1c.",
                     "Enter the NOL, unused general business credit and net section 1256 loss claim amounts on line 1.")
    unknown = sorted(set(claim) - set(CLAIM_LINES))
    if unknown:
        raise refuse(FORM, "1", f"Unknown Form 1045 claim line {unknown[0]!r}.",
                     "Use line 1a (NOL), 1b (unused general business credit) or 1c (net section 1256 contracts loss).")
    c = {line: _s(line, claim.get(line, "0")) for line in CLAIM_LINES}
    for line in CLAIM_LINES:
        if c[line] < ZERO:
            raise refuse(FORM, line, f"Form 1045 line {line} cannot be negative.",
                         f"Enter line {line} as zero or a positive amount.")
    l33 = _s("33", claim_of_right_overpayment)
    if l33 < ZERO:
        raise refuse(FORM, "33", "Form 1045 line 33 cannot be negative.",
                     "Enter line 33 as zero or a positive amount.")
    if not any(c.values()) and l33 == ZERO:
        raise refuse(FORM, "1", "Form 1045 needs a carryback on line 1 or a claim-of-right amount on line 33.",
                     "Enter line 1a, 1b or 1c, or line 33, before calculating.")
    active = bool(c["1a"] or c["1c"])
    skipped = not active

    result_columns = []
    total_decrease = ZERO
    for index, year in enumerate(years, start=1):
        with localcontext(arithmetic_context()):
            before = _side(year["before"], "before", active=active)
            after = _side(year["after"], "after", active=active)
            if skipped:
                for line in NOL_LINES:
                    if before[line] != ZERO or after[line] != ZERO:
                        raise refuse(FORM, line,
                                     "Lines 10 through 15 are skipped when line 1a and line 1c are blank.",
                                     "Leave lines 10-15 blank for an unused general business credit or claim-of-right refund.")
                before.update({"10": ZERO, "11": ZERO, "12": ZERO, "13": ZERO, "14": ZERO, "15": ZERO})
                after.update({"10": ZERO, "11": ZERO, "12": ZERO, "13": ZERO, "14": ZERO, "15": ZERO})
            # Line 31 is the "After carryback" amount from line 30 for each year.
            after["31"] = after["30"]
            # Line 32 is the decrease in tax: line 30 before carryback minus line 31.
            before["32"] = before["30"] - after["31"]
            decrease = before["32"]
            total_decrease += decrease
            label = year.get("label") or f"Year {index}"
            result_columns.append({
                "label": label,
                "before": {str(k): amount(v) for k, v in sorted(before.items(), key=lambda item: int(item[0]) if item[0].isdigit() else 0)},
                "after": {str(k): amount(v) for k, v in sorted(after.items(), key=lambda item: int(item[0]) if item[0].isdigit() else 0)},
                "decrease": amount(decrease),
            })
    refund_total = total_decrease + l33
    result = {
        "form": FORM,
        "tax_year": 2025,
        "claim": {line: amount(value) for line, value in c.items()},
        "skip_lines_10_15": skipped,
        "columns": result_columns,
        "line31": [col["after"]["31"] for col in result_columns],
        "line32": [col["before"]["32"] for col in result_columns],
        "line33": amount(l33),
        "total_decrease": amount(total_decrease),
        "refund_total": amount(refund_total),
        "sources": dict(SOURCES),
    }
    if detail is not None:
        if type(detail) is not dict:
            raise refuse(FORM, "Letter detail", "Form 1045 detail must be a mapping.",
                         "Give attachments, optional details and optional claimant.")
        unknown = sorted(set(detail) - {"attachments", "details", "claimant"})
        if unknown:
            raise refuse(FORM, "Letter detail", f"Unknown Form 1045 detail field {unknown[0]!r}.",
                         "Use only attachments, details and claimant.")
        result["letter_detail"] = _build_letter_detail(
            result, attachments=detail.get("attachments"), details=detail.get("details"),
            claimant=detail.get("claimant"), reviewed=True)
    if deposit is not None:
        if type(deposit) is not dict or set(deposit) != {"routing_number", "account_number", "account_type"}:
            raise refuse(FORM, "34", "Form 1045 direct deposit needs routing_number, account_number and account_type.",
                         "Give direct deposit with exactly routing_number, account_number and account_type.")
        if refund_total <= ZERO:
            raise refuse(FORM, "34", "Form 1045 line 34 direct deposit needs a refund on line 32 or line 33.",
                         "Remove the direct deposit details or enter the refund amount.")
        result["direct_deposit"] = direct_deposit(**deposit)
    return result


def letter_detail(*, claim, columns, claim_of_right_overpayment="0", attachments, details=None,
                  claimant=None, reviewed):
    """Reviewed Form 1045 lettered line 1 and attachment/explanation workpaper.

    Returns each line 1 letter with the official caption, amount and selected flag, the
    What To Attach checklist, the per-line attachment requirements and the reviewer's
    confirmations and text details.  Refuses unknown or incomplete claim keys, an
    unconfirmed required attachment and missing required line 16/22/29 text.  This is a
    review workpaper only; it does not change or add printed Form 1045 lines.
    """
    if reviewed is not True:
        raise refuse(FORM, "Letter detail", "Form 1045 letter detail needs an explicitly reviewed input set.",
                     "Review the line 1 letters, attachments and explanations, then mark them reviewed.")
    result = calculate(columns=columns, claim=claim, claim_of_right_overpayment=claim_of_right_overpayment,
                       reviewed=True)
    return _build_letter_detail(result, attachments=attachments, details=details, claimant=claimant, reviewed=True)
