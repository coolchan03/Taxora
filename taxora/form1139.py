"""Form 1139 (Rev. December 2025), Corporation Application for Tentative Refund: lines 11-29.

Sources (pinned, data/irs-2025-pdf-sha256.json):
- f1139--2025.pdf, SHA-256 7560f60f51fc34259f95b1083bdfba7748f2a4047752b8cdfc877837960173d5.
- i1139--2025.pdf, SHA-256 3c27b2a8931507cc5dd1c29303c1c7bb322502e6adb06ae856e06b08f4db1ffe.

One pair of columns (before carryback in (a), (c), (e); after carryback in (b), (d), (f))
is completed for each preceding tax year, earliest first, up to three pairs.  Within
each column:
  line 13 = line 11 - line 12
  line 15 = line 13 - line 14
  line 19 = lines 16 + 17 + 18
  line 22 = lines 20 + 21
  line 23 = line 19 - line 22 (not below zero; credits cannot exceed tax before credits)
  line 26 = lines 23 + 24 + 25
Line 27 is the "After carryback" amount from line 26 for each year.
Line 28 is the decrease in tax: line 26 before carryback minus line 27.
Line 29 is a reviewed claim-of-right overpayment under section 1341(b)(1).
The refund total is the sum of line 28 for all years plus line 29.

The form note says to skip lines 11 through 15 when the only claim is an unused
general business credit (line 1c).  ``claim`` carries the reviewed line 1 amounts:
``1a`` NOL, ``1b`` net capital loss, ``1c`` unused general business credit and
``1d`` other (for example, a section 1341(b)(1) claim).  Lines 11-15 are skipped when
neither line 1a nor line 1b is claimed (only 1c and/or 1d).  When lines 11-15 are
needed, lines 11, 12, 14 and 12 are required in both before and after columns.
Line 11, line 13 and line 15 may be negative; line 12 capital loss carryback is
entered as a positive number, and tax and credit input lines are zero or more.

Entered, not computed: the before and after line amounts, the tax and credit figures,
line 29, and direct deposit.  ``direct_deposit`` validates the line 30 routing number,
account number and account type and returns the page 2 screen values;
``calculate(..., deposit=...)`` adds them to the result when there is a refund.
``eligibility`` checks the reviewed entity type, the 12-month filing deadline, that the
income tax return was filed no later than the Form 1139, the NOL type (farming or
insurance only for a 2025 loss), the section 965 year rule and the carryback periods
printed in the 2025 instructions (NOL 2 years, net capital loss 3 years, unused general
business credit 1 year); waiver elections and ownership-change limits remain reviewed
facts outside the module.  Interest, penalties and payment application are not part of
this module.

``letter_detail(...)`` is the separate reviewed workpaper helper for the lettered line 1
claims and the attachments, computations and statements required by the 2025 instructions
(What To Attach, lines 1c, 16, 20, 21, 25 and 29, and the line 17 Form 4626 note).  It
returns the official line 1 descriptions with amounts, a checklist of the What To Attach
and per-line requirement texts, and the reviewer's attachment confirmations and detail
text.  ``calculate(...)`` accepts the same mapping as ``detail=`` and adds it under
``letter_detail``; existing calculate calls without ``detail`` are unchanged.  It is a
review workpaper, not a filing-readiness determination.
"""
import datetime
import re
from decimal import Decimal, localcontext

from taxora.diagnostics import refuse
from taxora.money import arithmetic_context, amount, money

FORM = "Form 1139"
ZERO = Decimal("0.00")
SOURCES = {
    "f1139--2025.pdf": "7560f60f51fc34259f95b1083bdfba7748f2a4047752b8cdfc877837960173d5",
    "i1139--2025.pdf": "3c27b2a8931507cc5dd1c29303c1c7bb322502e6adb06ae856e06b08f4db1ffe",
}
CLAIM_LINES = ("1a", "1b", "1c", "1d")
INPUT_LINES = ("11", "12", "14", "16", "17", "18", "20", "21", "24", "25")
TAXABLE_LINES = ("11", "12", "14")
NONNEGATIVE = ("12", "14", "16", "17", "18", "20", "21", "24", "25")


def _s(line, value):
    try:
        return money(value if isinstance(value, str) else str(value))
    except ValueError:
        raise refuse(FORM, line, f"Form 1139 line {line} must be an amount with at most two decimals.",
                     f"Enter line {line} as a number such as 1200.50.") from None


def validate_years(columns):
    """Check that a carryback has 1 to 3 year columns, each with before/after mappings."""
    if type(columns) not in (list, tuple) or not 1 <= len(columns) <= 3:
        raise refuse(FORM, "11-28", "Form 1139 has room for one to three preceding tax years.",
                     "Give 1, 2 or 3 year entries, each with before and after amounts.")
    out = []
    for index, column in enumerate(columns, start=1):
        if type(column) is not dict:
            raise refuse(FORM, "11-28", f"Carryback year {index} must be a mapping.",
                         "Give each year as {'label': ..., 'before': {...}, 'after': {...}}.")
        unknown = sorted(set(column) - {"label", "before", "after"})
        if unknown:
            raise refuse(FORM, "11-28", f"Unknown carryback year field {unknown[0]!r}.",
                         "Use only label, before and after for each year.")
        if "label" in column and (type(column["label"]) is not str or len(column["label"]) > 60):
            raise refuse(FORM, "11-28", "The year label must be text of 60 characters or fewer.",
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
    unknown = sorted(set(values) - set(INPUT_LINES) - set(TAXABLE_LINES))
    if unknown:
        raise refuse(FORM, unknown[0], f"Line {unknown[0]} is not a Form 1139 input line or is computed by the form.",
                     "Enter only lines 11, 12, 14, 16-18, 20, 21, 24 and 25; lines 13, 15, 19, 22, 23 and 26-28 are computed.")
    if active:
        missing = [line for line in TAXABLE_LINES if line not in values]
        if missing:
            raise refuse(FORM, missing[0], f"Form 1139 line {missing[0]} is required when an NOL or net capital loss is carried back.",
                         f"Enter line {missing[0]} in both the before and after columns, using 0 where it does not apply.")
    v = {line: _s(line, values[line]) for line in INPUT_LINES if line in values}
    for line in INPUT_LINES:
        v.setdefault(line, ZERO)
    for line in NONNEGATIVE:
        if v[line] < ZERO:
            raise refuse(FORM, line, f"Form 1139 line {line} cannot be negative.",
                         f"Enter line {line} as zero or a positive amount.")
    l13 = v["11"] - v["12"]
    l15 = l13 - v["14"]
    l19 = v["16"] + v["17"] + v["18"]
    l22 = v["20"] + v["21"]
    l23 = l19 - l22
    if l23 < ZERO:
        raise refuse(FORM, "23", "Form 1139 line 22 credits are more than line 19 tax before credits.",
                     "Check lines 20 and 21; credits allowed for the year cannot exceed the tax on lines 16-18.")
    l26 = l23 + v["24"] + v["25"]
    out = dict(v)
    out.update({"13": l13, "15": l15, "19": l19, "22": l22, "23": l23, "26": l26})
    return out


NOL_KINDS = ("farming", "insurance", "none")
_ROUTING = re.compile(r"(?:0[1-9]|1[0-2]|2[1-9]|3[0-2])[0-9]{7}")
_ACCOUNT = re.compile(r"[A-Za-z0-9-]{1,17}")
_DIRECT_DEPOSIT_FIELDS = {"routing": "1139:p2:w116", "account": "1139:p2:w117",
                          "checking": "1139:p2:cb1", "savings": "1139:p2:cb2"}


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
    """Line 30 direct deposit screen values: routing w116, account w117 and the checking/savings box."""
    if type(routing_number) is not str or not _ROUTING.fullmatch(routing_number):
        raise refuse(FORM, "30a", "Form 1139 line 30a routing number must be a 9-digit bank routing number.",
                     "Enter the 9-digit routing number from a check or bank statement.")
    if (type(account_number) is not str or not _ACCOUNT.fullmatch(account_number)
            or not account_number.strip("-")):
        raise refuse(FORM, "30c", "Form 1139 line 30c account number must be 1 to 17 letters, digits or dashes.",
                     "Enter the account number with no spaces, up to 17 characters.")
    if account_type not in ("checking", "savings"):
        raise refuse(FORM, "30b", "Form 1139 line 30b account type must be checking or savings.",
                     "Choose checking or savings for direct deposit.")
    out = {_DIRECT_DEPOSIT_FIELDS["routing"]: routing_number,
           _DIRECT_DEPOSIT_FIELDS["account"]: account_number}
    out[_DIRECT_DEPOSIT_FIELDS[account_type]] = "X"
    return out


def eligibility(*, entity_type, loss_year_end, filing_date, original_return_filing_date, claim,
                claim_of_right_overpayment="0", nol_kind=None, section_965_year=False,
                column_count, reviewed):
    """Reviewed Form 1139 eligibility facts from the 2025 instructions.

    Checks the corporation (not S corporation) claimant, the 12-month filing deadline,
    that the income tax return was filed no later than the Form 1139, the 2-year limit
    for a farming or insurance NOL, the section 965 year rule for non-NOL items and the
    printed carryback periods for a net capital loss (3 years) and unused general
    business credit (1 year).  It does not figure tax.
    """
    if reviewed is not True:
        raise refuse(FORM, "n/a", "Form 1139 eligibility facts require an explicitly reviewed input set.",
                     "Review the entity, dates and claim facts, then mark them reviewed.")
    if entity_type != "corporation":
        raise refuse(FORM, "Who can file", "Form 1139 is filed by a corporation other than an S corporation.",
                     "Use the S corporation amended return rules for an S corporation, or check the entity type.")
    if type(claim) is not dict:
        raise refuse(FORM, "1", "Form 1139 line 1 must be a mapping with 1a, 1b, 1c and/or 1d.",
                     "Enter the NOL, net capital loss, unused general business credit or other claim amounts on line 1.")
    unknown = sorted(set(claim) - set(CLAIM_LINES))
    if unknown:
        raise refuse(FORM, "1", f"Unknown Form 1139 claim line {unknown[0]!r}.",
                     "Use line 1a (NOL), 1b (net capital loss), 1c (unused general business credit) or 1d (other).")
    c = {line: _s(line, claim.get(line, "0")) for line in CLAIM_LINES}
    for line in CLAIM_LINES:
        if c[line] < ZERO:
            raise refuse(FORM, line, f"Form 1139 line {line} cannot be negative.",
                         f"Enter line {line} as zero or a positive amount.")
    l29 = _s("29", claim_of_right_overpayment)
    if l29 < ZERO:
        raise refuse(FORM, "29", "Form 1139 line 29 cannot be negative.",
                     "Enter line 29 as zero or a positive amount.")
    if not any(c.values()) and l29 == ZERO:
        raise refuse(FORM, "1", "Form 1139 needs a claim on line 1 or a claim-of-right amount on line 29.",
                     "Enter line 1a, 1b, 1c or 1d, or line 29.")
    if type(column_count) is not int or not 1 <= column_count <= 3:
        raise refuse(FORM, "11-28", "Form 1139 has room for one to three preceding tax years.",
                     "Give 1, 2 or 3 carryback year columns.")
    if type(section_965_year) is not bool:
        raise refuse(FORM, "1", "Answer yes or no for a section 965 year in the carryback period.",
                     "Set section_965_year to true or false.")
    loss_end = _iso_date(loss_year_end, "When To File", "End of the loss year")
    filed = _iso_date(filing_date, "When To File", "Form 1139 filing date")
    original = _iso_date(original_return_filing_date, "When To File", "Income tax return filing date")
    if filed <= loss_end or original <= loss_end:
        raise refuse(FORM, "When To File", "Form 1139 and the income tax return are filed after the loss year ends.",
                     "Enter dates after the end of the loss year.")
    if filed < original:
        raise refuse(FORM, "When To File", "The income tax return must be filed no later than the date Form 1139 is filed.",
                     "File the income tax return first, then file Form 1139.")
    deadline = _one_year_later(loss_end)
    if filed > deadline:
        raise refuse(FORM, "When To File",
                     f"Form 1139 must be filed within 12 months of the end of the tax year ({deadline.isoformat()}).",
                     "Use an amended return for a claim filed after the 12-month deadline.")
    if nol_kind not in (None, "") and nol_kind not in NOL_KINDS:
        raise refuse(FORM, "1a", "NOL type must be farming, insurance or none.",
                     "Set nol_kind to farming, insurance or none.")
    if c["1a"] > ZERO:
        if nol_kind not in ("farming", "insurance"):
            raise refuse(FORM, "1a",
                         "For a 2025 loss, only a farming loss or an insurance company loss can be carried back on Form 1139.",
                         "Carry a non-farming NOL forward, or set nol_kind to farming or insurance when it applies.")
        if column_count > 2:
            raise refuse(FORM, "11-28", "A farming or insurance NOL can be carried back 2 years.",
                         "Use no more than two year columns for the NOL carryback.")
    if section_965_year and (c["1b"] > ZERO or c["1c"] > ZERO):
        raise refuse(FORM, "1", "Form 1120X must be used to carry back any item other than an NOL to a section 965 year.",
                     "Use an amended return for the net capital loss or unused credit carryback to that year.")
    if c["1c"] > ZERO and c["1a"] == ZERO and c["1b"] == ZERO and column_count > 1:
        raise refuse(FORM, "11-28", "An unused general business credit can be carried back 1 year.",
                     "Use one year column for the unused general business credit carryback.")
    return {"form": FORM, "tax_year": 2025, "entity_type": entity_type,
            "loss_year_end": loss_end.isoformat(), "filing_date": filed.isoformat(),
            "filing_deadline": deadline.isoformat(),
            "original_return_filing_date": original.isoformat(),
            "nol_kind": nol_kind if c["1a"] > ZERO else None,
            "nol_carryback_years": 2 if c["1a"] > ZERO else 0,
            "capital_loss_carryback_years": 3 if c["1b"] > ZERO else 0,
            "unused_credit_carryback_years": 1 if c["1c"] > ZERO else 0,
            "section_965_year": section_965_year, "column_count": column_count,
            "sources": dict(SOURCES)}


# Official lettered line 1 captions from f1139--2025.pdf and matching instruction text
# from i1139--2025.pdf.  Keep these strings in step with the pinned PDFs.
_CLAIM_DESCRIPTIONS = {
    "1a": ("Net operating loss (NOL)",
           "If the corporation is claiming a tentative refund based on the carryback of any of "
           "the NOLs discussed under Definitions and Special Rules, include the amount of the "
           "carryback on line 1a. Attach any statements required. See What To Attach, earlier."),
    "1b": ("Net capital loss",
           "Generally, a net capital loss can be carried back 3 years and treated as a short-term "
           "capital loss in the carryback year. The net capital loss can be carried back only to "
           "the extent it does not increase or produce an NOL in the tax year to which it is "
           "carried, provided it is not attributable to a foreign expropriation capital loss. "
           "For special rules for capital loss carrybacks involving regulated investment "
           "companies or real estate investment trusts, see sections 1212(a)(3) and (4)."),
    "1c": ("Unused general business credit",
           "If the corporation is claiming a tentative refund based on a carryback of an unused "
           "general business credit, attach a copy of the appropriate credit form for the tax "
           "year in which the credit arose. Except as provided in section 39(d), an unused "
           "general business credit can be carried back 1 year. Refigure the credit for the "
           "carryback year on Form 3800, or the applicable credit form. See the Instructions for "
           "Form 3800."),
    "1d": ("Other",
           "Complete line 1d if Form 1139 is filed to claim a tentative refund based on an "
           "overpayment of tax due to a claim of right adjustment under section 1341(b)(1). "
           "See the instructions for line 29, later."),
}

# The 2025 What To Attach list (i1139--2025.pdf, page 1), in printed order.
_WHAT_TO_ATTACH = (
    ("tax_return_first_two_pages", "The first two pages of the corporation’s income tax return."),
    ("carryback_forms", "All other forms and schedules from which a carryback results (for example, "
                        "Schedule D (Form 1120), Capital Gains and Losses; Form 3800, General "
                        "Business Credit, etc.)."),
    ("form_8886", "All Forms 8886, Reportable Transaction Disclosure Statement, attached to the "
                  "corporation’s tax return."),
    ("election_statement", "Any applicable election statement. See Definitions and Special Rules, below."),
    ("carryback_year_forms", "All carryback year forms and schedules for which items were refigured."),
)

# Per-line attachment/statement requirements in the 2025 instructions, with trigger functions.
_LINE_ATTACHMENTS = (
    ("line1c_credit_form", "1c",
     "If the corporation is claiming a tentative refund based on a carryback of an unused general "
     "business credit, attach a copy of the appropriate credit form for the tax year in which the "
     "credit arose.",
     lambda result: Decimal(result["claim"]["1c"]) > ZERO),
    ("line16_tax_computation", "16",
     "Attach a computation of the refigured tax. Take into account section 1561 when refiguring "
     "the income tax.",
     lambda result: _any_after_line(result, "16")),
    ("form_4626_amt", "17",
     "Complete and attach Form 4626 for the appropriate tax years before 2018 or after 2022.",
     lambda result: _needs_form_4626(result)),
    ("line20_credit_forms", "20",
     "Attach all applicable forms used to redetermine the general business credit.",
     lambda result: _any_after_line(result, "20")),
    ("line21_credit_statement", "21",
     "If any entry is made on line 21, attach a statement identifying the credit(s) claimed.",
     lambda result: _any_column_line(result, "21")),
    ("line25_tax_statement", "25",
     "If an entry is made on line 25, identify the taxes on an attached statement.",
     lambda result: _any_column_line(result, "25")),
    ("line29_computation", "29",
     "For a tentative refund based on an overpayment of tax under section 1341(b)(1), enter the "
     "overpayment on line 29 and attach a computation showing the information required by "
     "Regulations section 5.6411-1(d).",
     lambda result: Decimal(result["line29"]) > ZERO or Decimal(result["claim"]["1d"]) > ZERO),
)

# Optional review text for the line 21 and line 25 attached statements; not required
# separately because the attachment confirmations above are the operative requirement.
_DETAIL_FIELDS = (
    ("line21_credits", "21", "If any entry is made on line 21, attach a statement identifying the credit(s) claimed."),
    ("line25_taxes", "25", "If an entry is made on line 25, identify the taxes on an attached statement."),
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


def _needs_form_4626(result):
    for column in result["columns"]:
        if Decimal(column["after"].get("17", "0.00")) <= ZERO:
            continue
        match = re.search(r"\b(19|20)\d{2}\b", str(column.get("label") or ""))
        if match:
            year = int(match.group(0))
            if year < 2018 or year > 2022:
                return True
    return False


def _attachment_confirmations(attachments):
    if type(attachments) is not dict:
        raise refuse(FORM, "Attachments", "Form 1139 attachments need a reviewed confirmation mapping.",
                     "Give each official attachment key as attached or not_applicable.")
    unknown = sorted(set(attachments) - set(ATTACHMENT_KEYS))
    if unknown:
        raise refuse(FORM, "Attachments", f"Unknown Form 1139 attachment item {unknown[0]!r}.",
                     "Use only the official What To Attach and line requirement keys.")
    missing = [key for key in ATTACHMENT_KEYS if key not in attachments]
    if missing:
        raise refuse(FORM, "Attachments", f"Form 1139 attachment review is missing {missing[0]!r}.",
                     "Mark every official attachment item attached or not_applicable.")
    for key in ATTACHMENT_KEYS:
        if attachments[key] not in ("attached", "not_applicable"):
            raise refuse(FORM, "Attachments", f"Form 1139 attachment item {key!r} must be attached or not_applicable.",
                         "Review the official attachment item and choose attached or not_applicable.")
    return {key: attachments[key] for key in ATTACHMENT_KEYS}


def _build_letter_detail(result, *, attachments, details=None, reviewed):
    if reviewed is not True:
        raise refuse(FORM, "Letter detail", "Form 1139 letter detail needs an explicitly reviewed input set.",
                     "Review the line 1 letters, attachments and statements, then mark them reviewed.")
    confirmed = _attachment_confirmations(attachments)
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
            raise refuse(FORM, line, f"Form 1139 line {line}: {requirement}",
                         f"Attach the required document and mark {key} attached before relying on this workpaper.")
        line_requirements.append({"key": key, "line": line, "requirement": requirement,
                                  "triggered": triggered, "status": status})
    if details is None:
        details = {}
    if type(details) is not dict:
        raise refuse(FORM, "Letter detail", "Form 1139 detail text must be a mapping.",
                     "Give any line 21 or line 25 detail text by key.")
    detail_keys = tuple(item[0] for item in _DETAIL_FIELDS)
    unknown = sorted(set(details) - set(detail_keys))
    if unknown:
        raise refuse(FORM, "Letter detail", f"Unknown Form 1139 detail item {unknown[0]!r}.",
                     "Use line21_credits and line25_taxes.")
    detail_values = {}
    for key, line, _requirement in _DETAIL_FIELDS:
        text = details.get(key, "")
        if text is None:
            text = ""
        if not isinstance(text, str):
            raise refuse(FORM, line, f"Form 1139 line {line} detail must be text.",
                         f"Enter any {key} detail as text.")
        detail_values[key] = text.strip()
    return {"form": FORM, "tax_year": 2025, "claims": claims, "what_to_attach": what,
            "line_requirements": line_requirements, "details": detail_values,
            "attachment_confirmations": confirmed, "reviewed": True, "sources": dict(SOURCES)}


def calculate(*, columns, claim, claim_of_right_overpayment="0", reviewed, deposit=None, detail=None):
    """Figure Form 1139 lines 11-29 from reviewed before/after columns and claim lines.

    ``columns``: 1-3 mappings, each ``{"label": str (optional), "before": {line: amount},
    "after": {line: amount}}``.  ``claim``: mapping with line 1a, 1b, 1c and/or 1d amounts.
    ``claim_of_right_overpayment``: line 29 amount (section 1341(b)(1)).
    ``deposit``: optional mapping with routing_number, account_number and account_type;
    it fills the line 30 direct deposit screen fields when the refund total is positive.
    ``detail``: optional reviewed workpaper mapping with ``attachments`` and optional
    ``details``; when given, the validated letter detail is added under ``letter_detail``.
    Existing calls without it are unchanged.
    Returns formatted line strings per column plus ``total_decrease`` and ``refund_total``.
    """
    if reviewed is not True:
        raise refuse(FORM, "n/a", "Form 1139 requires an explicitly reviewed input set.",
                     "Review every carryback year and the claim lines, then mark the input set reviewed.")
    years = validate_years(columns)
    if type(claim) is not dict:
        raise refuse(FORM, "1", "Form 1139 line 1 must be a mapping with 1a, 1b, 1c and/or 1d.",
                     "Enter the NOL, net capital loss, unused general business credit or other claim amounts on line 1.")
    unknown = sorted(set(claim) - set(CLAIM_LINES))
    if unknown:
        raise refuse(FORM, "1", f"Unknown Form 1139 claim line {unknown[0]!r}.",
                     "Use line 1a (NOL), 1b (net capital loss), 1c (unused general business credit) or 1d (other).")
    c = {line: _s(line, claim.get(line, "0")) for line in CLAIM_LINES}
    for line in CLAIM_LINES:
        if c[line] < ZERO:
            raise refuse(FORM, line, f"Form 1139 line {line} cannot be negative.",
                         f"Enter line {line} as zero or a positive amount.")
    l29 = _s("29", claim_of_right_overpayment)
    if l29 < ZERO:
        raise refuse(FORM, "29", "Form 1139 line 29 cannot be negative.",
                     "Enter line 29 as zero or a positive amount.")
    if not any(c.values()) and l29 == ZERO:
        raise refuse(FORM, "1", "Form 1139 needs a claim on line 1 or a claim-of-right amount on line 29.",
                     "Enter line 1a, 1b, 1c or 1d, or line 29, before calculating.")
    active = bool(c["1a"] or c["1b"])
    skipped = not active

    result_columns = []
    total_decrease = ZERO
    for index, year in enumerate(years, start=1):
        with localcontext(arithmetic_context()):
            before = _side(year["before"], "before", active=active)
            after = _side(year["after"], "after", active=active)
            if skipped:
                for line in TAXABLE_LINES:
                    if before[line] != ZERO or after[line] != ZERO:
                        raise refuse(FORM, line,
                                     "Lines 11 through 15 are skipped for an unused general business credit only claim.",
                                     "Leave lines 11-15 blank when line 1a and line 1b are blank.")
                before.update({"11": ZERO, "12": ZERO, "13": ZERO, "14": ZERO, "15": ZERO})
                after.update({"11": ZERO, "12": ZERO, "13": ZERO, "14": ZERO, "15": ZERO})
            # Line 27 is the "After carryback" amount from line 26 for each year.
            after["27"] = after["26"]
            # Line 28 is the decrease in tax: line 26 before carryback minus line 27.
            before["28"] = before["26"] - after["27"]
            decrease = before["28"]
            total_decrease += decrease
            label = year.get("label") or f"Year {index}"
            result_columns.append({
                "label": label,
                "before": {str(k): amount(v) for k, v in sorted(before.items(), key=lambda item: int(item[0]) if item[0].isdigit() else 0)},
                "after": {str(k): amount(v) for k, v in sorted(after.items(), key=lambda item: int(item[0]) if item[0].isdigit() else 0)},
                "decrease": amount(decrease),
            })
    refund_total = total_decrease + l29
    result = {
        "form": FORM,
        "tax_year": 2025,
        "claim": {line: amount(value) for line, value in c.items()},
        "skip_lines_11_15": skipped,
        "columns": result_columns,
        "line27": [col["after"]["27"] for col in result_columns],
        "line28": [col["before"]["28"] for col in result_columns],
        "line29": amount(l29),
        "total_decrease": amount(total_decrease),
        "refund_total": amount(refund_total),
        "sources": dict(SOURCES),
    }
    if detail is not None:
        if type(detail) is not dict:
            raise refuse(FORM, "Letter detail", "Form 1139 detail must be a mapping.",
                         "Give attachments and optional details.")
        unknown = sorted(set(detail) - {"attachments", "details"})
        if unknown:
            raise refuse(FORM, "Letter detail", f"Unknown Form 1139 detail field {unknown[0]!r}.",
                         "Use only attachments and details.")
        result["letter_detail"] = _build_letter_detail(
            result, attachments=detail.get("attachments"), details=detail.get("details"), reviewed=True)
    if deposit is not None:
        if type(deposit) is not dict or set(deposit) != {"routing_number", "account_number", "account_type"}:
            raise refuse(FORM, "30", "Form 1139 direct deposit needs routing_number, account_number and account_type.",
                         "Give direct deposit with exactly routing_number, account_number and account_type.")
        if refund_total <= ZERO:
            raise refuse(FORM, "30", "Form 1139 line 30 direct deposit needs a refund on line 28 or line 29.",
                         "Remove the direct deposit details or enter the refund amount.")
        result["direct_deposit"] = direct_deposit(**deposit)
    return result


def letter_detail(*, claim, columns, claim_of_right_overpayment="0", attachments, details=None, reviewed):
    """Reviewed Form 1139 lettered line 1 and attachment/computation workpaper.

    Returns each line 1 letter with the official caption, amount and selected flag, the
    What To Attach checklist, the per-line attachment requirements and the reviewer's
    confirmations and optional statement text.  Refuses unknown or incomplete claim keys,
    an unconfirmed required attachment and an unconfirmed line 1c/16/17/20/21/25/29 item.
    This is a review workpaper only; it does not change or add printed Form 1139 lines.
    """
    if reviewed is not True:
        raise refuse(FORM, "Letter detail", "Form 1139 letter detail needs an explicitly reviewed input set.",
                     "Review the line 1 letters, attachments and statements, then mark them reviewed.")
    result = calculate(columns=columns, claim=claim, claim_of_right_overpayment=claim_of_right_overpayment,
                       reviewed=True)
    return _build_letter_detail(result, attachments=attachments, details=details, reviewed=True)
