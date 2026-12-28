"""Form 8880 (2025), Credit for Qualified Retirement Savings Contributions (the saver's credit): lines 1-12 with the
Credit Limit Worksheet.

Source (pinned, data/irs-v1-sources-sha256.json): f8880--2025.pdf (Form 8880 with its instructions on pages 2-3).
  Line 3 = 1 + 2; line 5 = 3 - 4 (not below zero); line 6 = smaller of line 5 or $2,000, in each column; line 7 = 6(a) + 6(b)
  (stop if zero); line 8 = Form 1040 line 11a; line 9 = the table below by filing status; line 10 = 7 x 9;
  line 11 = Credit Limit Worksheet line 3 = Form 1040 line 18 - Schedule 3 lines 1 through 3, 6d and 6l (stop if zero or
  less); line 12 = smaller of line 10 or line 11.
  Table (line 8 over / not over; MFJ, head of household, single-MFS-QSS): to 23,750: .5 .5 .5; 23,750-25,500: .5 .5 .2;
  25,500-35,625: .5 .5 .1; 35,625-38,250: .5 .2 .1; 38,250-39,500: .5 .1 .1; 39,500-47,500: .5 .1 0; 47,500-51,000:
  .2 .1 0; 51,000-59,250: .1 .1 0; 59,250-79,000: .1 0 0; over 79,000: 0 0 0.
  A person can't take the credit if born after January 1, 2008, claimed as someone else's dependent, or a student (any
  part of 5 calendar months of 2025). Line 4 distributions: for a joint return both spouses' amounts go in both columns
  (that is entered by the caller, with the instructions' exception for years not filed jointly).
Entered, not computed: line 4 amounts, line 8 (Form 1040 line 11a, or the Pub. 590-A figure when foreign income
exclusions apply), Form 1040 line 18 and the Schedule 3 credit total.
Refused (ValueError): a column 'b' on a non-joint return; a person who is not eligible but has contributions entered
(enter 0 contributions for that person); negative amounts; an unknown filing status; an unreviewed input set.
Not built: Pub. 590-A foreign-income adjustment to line 8 (entered), the elective deferral classification.

tax_year=2026: f8880--2026.pdf (sha256 a85be44f..., data/irs-2026-pdf-sha256.json). New AGI table (TABLE_2026), birth date test January 1, 2009, student and dependent tests for 2026; line 1 also includes ABLE contributions by the designated beneficiary.
"""
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
CAP = Decimal("2000.00")
STATUSES = {"mfj": 0, "hoh": 1, "single": 2, "mfs": 2, "qss": 2}
# (upper bound inclusive of line 8, (mfj, hoh, other))
TABLE = (
    (Decimal("23750"), ("0.5", "0.5", "0.5")), (Decimal("25500"), ("0.5", "0.5", "0.2")),
    (Decimal("35625"), ("0.5", "0.5", "0.1")), (Decimal("38250"), ("0.5", "0.2", "0.1")),
    (Decimal("39500"), ("0.5", "0.1", "0.1")), (Decimal("47500"), ("0.5", "0.1", "0.0")),
    (Decimal("51000"), ("0.2", "0.1", "0.0")), (Decimal("59250"), ("0.1", "0.1", "0.0")),
    (Decimal("79000"), ("0.1", "0.0", "0.0")),
)


def _a(label, v):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0:
        raise refuse('Form 8880', 'n/a', f"Form 8880 {label} cannot be negative.", f"Form 8880 {label} cannot be negative.")
    return m


TABLE_2026 = tuple(
    (Decimal(u), v) for u, (_, v) in zip(
        ("24250", "26250", "36375", "39375", "40250", "48500", "52500", "60375", "80500"), TABLE))


def applicable_decimal(line8, status, tax_year=2025):
    if status not in STATUSES:
        raise refuse('Form 8880', 'n/a', "Form 8880 filing status must be mfj, hoh, single, mfs or qss.", "Form 8880 filing status must be mfj, hoh, single, mfs or qss.")
    col = STATUSES[status]
    if tax_year not in (2025, 2026):
        raise refuse('Form 8880', 'n/a', "Form 8880 is built for 2025 and 2026.", "Form 8880 is built for 2025 and 2026.")
    for upper, vals in (TABLE_2026 if tax_year == 2026 else TABLE):
        if line8 <= upper:
            return Decimal(vals[col])
    return Decimal("0.0")


def savers_credit(*, filing_status, persons, line4, line8_agi, form1040_line18, schedule3_credits, reviewed, tax_year=2025):
    """persons: {"a": {...}, "b": {...}} with iras, deferrals (line 1, line 2) and eligible (bool); line4 likewise."""
    if reviewed is not True:
        raise refuse('Form 8880', 'n/a', "Form 8880 requires an explicitly reviewed input set.", "Form 8880 requires an explicitly reviewed input set.")
    if filing_status not in STATUSES:
        raise refuse('Form 8880', 'n/a', "Form 8880 filing status must be mfj, hoh, single, mfs or qss.", "Form 8880 filing status must be mfj, hoh, single, mfs or qss.")
    if "b" in persons and filing_status != "mfj":
        raise refuse('Form 8880', 'n/a', "Form 8880 column (b) is for a joint return only.", "Form 8880 column (b) is for a joint return only.")
    if tax_year not in (2025, 2026):
        raise refuse('Form 8880', 'n/a', "Form 8880 is built for 2025 and 2026.", "Form 8880 is built for 2025 and 2026.")
    line6 = {}
    for col, p in persons.items():
        contributions = _a("line 1", p["iras"]) + _a("line 2", p["deferrals"])
        if not isinstance(p.get("eligible"), bool):
            raise refuse('Form 8880', 'n/a', "Form 8880 needs eligible Yes/No for each person.", "Form 8880 needs eligible Yes/No for each person.")
        if not p["eligible"] and contributions != 0:
            raise refuse('Form 8880', 'n/a', "Form 8880: a person born after the cutoff date (1/1/2008 for 2025, 1/1/2009 for 2026), claimed as a dependent or a student can't take "
                             "the credit; enter 0 contributions for that person.", "Form 8880: a person born after the cutoff date (1/1/2008 for 2025, 1/1/2009 for 2026), claimed as a dependent or a student can't take "
                             "the credit; enter 0 contributions for that person.")
        l5 = max(ZERO, contributions - _a("line 4", line4[col]))
        line6[col] = min(l5, CAP)
    line7 = sum(line6.values(), ZERO)
    if line7 == 0:
        return {"line7": ZERO, "credit": ZERO, "reason": "line 7 is zero"}
    line8 = _a("line 8", line8_agi)
    line9 = applicable_decimal(line8, filing_status, tax_year)
    if line9 == 0:
        return {"line7": line7, "line9": line9, "credit": ZERO, "reason": "line 9 is zero"}
    line10 = line7 * line9
    line11 = _a("Form 1040 line 18", form1040_line18) - _a("Schedule 3 credits", schedule3_credits)
    if line11 <= 0:
        return {"line7": line7, "line9": line9, "line10": line10, "credit": ZERO,
                "reason": "credit limit worksheet line 3 is zero or less"}
    return {"line6": line6, "line7": line7, "line9": line9, "line10": line10, "line11": line11,
            "credit": min(line10, line11), "reason": None}
