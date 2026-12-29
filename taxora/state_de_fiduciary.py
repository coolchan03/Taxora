"""Delaware 2025 Form FID-TAX (Fiduciary Income Tax Return): resident return lines 1-19c.

Official pinned sources (references/state-local/US-DE/2025/, SHA-256 in data/de-2025-sources-sha256.json):
  FID-TAX_2025.pdf (Revision 20250903, DFFIDTAX2025019999V1) and FID-TAX_2025_Instructions.pdf
  (Revised 11/14/25).

Rules from the 2025 FID-TAX and instructions:
  Line 1 = federal taxable income of the fiduciary (Form 1041 line 23). Line 2 = income of certain electing
  small business trusts (IRC 1361(e)(1), Delaware-source S corporation income). Line 3 = net modifications
  of electing small business trusts (Proforma Schedule A). Line 4 = lines 1 + 2 + 3. Line 5 = fiduciary's
  share of Delaware modifications and adjustments (Schedule B, column B, line 1). Line 6 = income accumulated
  for non-resident beneficiaries (Schedule C, line 9). Line 7 = line 4 plus or minus line 5 minus line 6.
  Line 8 = Delaware tax from the rate schedule on page 2: $0 to $2,000; 2.20% over $2,000 to $5,000;
  $66 + 3.90% over $5,000 to $10,000; $261 + 4.80% over $10,000 to $20,000; $741 + 5.20% over $20,000 to
  $25,000; $1,001 + 5.55% over $25,000 to $60,000; $2,943.50 + 6.60% over $60,000. Line 9 = tax on lump-sum
  distributions (Form PIT-STC line 16). Line 10 = 8 + 9. Line 11 = non-refundable credits, limited to line 10.
  Line 12 = line 10 - line 11 (zero if negative). Line 13 = estimated tax paid and payments with extensions.
  Line 14 = other payments. Line 15 = 13 + 14. Line 16 = previous refunds. Line 17 = 15 - 16.
  Line 18 = balance due (line 12 - line 17 when positive). Line 19a = overpayment (line 17 - line 12 when
  positive); 19b = amount refunded; 19c = amount credited to 2026 tentative tax (19b + 19c = 19a).
  Whole dollars, half-up, like the Delaware PIT-RES return. The form prints .00 after every amount box; the
  page 2 rate schedule base amounts ($66, $261, $741, $1,001, $2,943.50) are applied before the final rounding.
Refused: unreviewed input, nonresident estates and trusts (the nonresident sourcing schedules are not built),
  bad or negative amounts, credits above total tax, previous refunds above total credits, income for
  non-resident beneficiaries that makes line 7 negative, and a 2026 credit above the overpayment.
Schedule C (added 2026-12-29; same pinned FID-TAX and instructions): compute_de_schedule_c fills the
  income accumulated for non-resident beneficiaries deduction (page 2, Schedule C, lines 1-9). Each of up to
  three beneficiary columns has line 2 (amount from Schedule B, column A), line 3 (Delaware-source income,
  information only), line 4 (share of modifications, Schedule B column B), line 5 = line 2 plus or minus
  line 4, line 6 days resided outside Delaware, line 7 = days outside / 365 as a percent to four decimals,
  line 8 = line 5 x line 7 / 100, and line 9 = total of line 8, entered on page 1 line 6. compute_fid_tax
  accepts that result as schedule_c. Form FID-BEN (beneficiary's information, lines 1-16) is built in
  taxora/state_de_fid_ben.py from the official 2025 FID-BEN PDF.
FID-TAX nonresident estate or trust sourcing is not built: the pinned 2025 instructions define resident
  and non-resident filing status but give no worksheet that turns a nonresident's federal taxable income
  into a Delaware-source amount on FID-TAX itself (the FID-BEN lines are entered per beneficiary).
Entered, not computed: Schedule A/B/C modification details (lines 2, 3, 5), lump-sum tax (line 9), lines
  11, 13, 14 and 16. Not built: Schedules A-B detail lines, nonresident FID-TAX sourcing, PIT-STC and
  amended-return adjustments beyond line 16.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, whole
from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

FORM = "Form FID-TAX"
FORM_FILE = "FID-TAX_2025.pdf"
FORM_SHA256 = "4a94325bd29b62de1125fc62ee31b1e13b38caacfa21077046f417edbac25323"
INSTRUCTIONS_FILE = "FID-TAX_2025_Instructions.pdf"
INSTRUCTIONS_SHA256 = "b3bb45f6f901566ca584d816c55d211286984521ebd0f794564d78f777b715a0"
SOURCES = ("https://revenuefiles.delaware.gov/2025/PITForms_Instructions/FID-TAX_2025-01_PaperInteractiveIPM.pdf",
           "https://revenuefiles.delaware.gov/2025/PITForms_Instructions/Instructions/FID-TAX_2025-01_Instructions.pdf")

ENTRY_CHOICES = {"residency": ("resident", "nonresident")}

ENTRY_CAPTIONS = {
    "federal_taxable_income": "Line 1: Federal taxable income of fiduciary (Form 1041 line 23)",
    "residency": "Filing status (resident estate or trust, or nonresident)",
    "esbt_income": "Line 2: Income of electing small business trusts (Delaware-source S corporation income)",
    "esbt_net_modification": "Line 3: Net modifications of electing small business trusts (Schedule A; signed)",
    "fiduciary_modifications": "Line 5: Fiduciary's share of Delaware modifications (Schedule B, column B, line 1; signed)",
    "income_nonresident_beneficiaries": "Line 6: Income accumulated for non-resident beneficiaries (Schedule C, line 9)",
    "lump_sum_tax": "Line 9: Tax on lump-sum distributions (Form PIT-STC line 16)",
    "nonrefundable_credits": "Line 11: Non-refundable credits (tax paid to other states and BUS-CRS)",
    "estimated_payments": "Line 13: Estimated tax paid and payments with extensions",
    "other_payments": "Line 14: Other payments (including real estate estimated taxes)",
    "previous_refunds": "Line 16: Previous refunds",
    "credit_to_2026": "Line 19c: Amount of overpayment to be credited to 2026 tentative tax",
    "schedule_c": "Line 6: Schedule C result (income accumulated for non-resident beneficiaries)",
    "reviewed": "I reviewed these entries",
}


def _line(name, value, *, signed=False):
    try:
        raw = "0" if value in (None, "") else value if isinstance(value, (str, int)) and not isinstance(value, bool) else str(value)
        amount = whole(money(raw))
    except (ValueError, TypeError, ArithmeticError):
        raise refuse(FORM, name, f"{FORM} line {name}: enter a dollar amount.",
                     f"Type the amount for line {name} as a number.") from None
    if not amount.is_finite():
        raise refuse(FORM, name, f"{FORM} line {name}: enter a limited amount.",
                     f"Type the amount for line {name} as a number.")
    if amount < 0 and not signed:
        raise refuse(FORM, name, f"{FORM} line {name} cannot be negative.",
                     f"Enter zero or a positive amount on line {name}.")
    return amount


def tax_on_income(taxable_income):
    """Line 8 tax from the FID-TAX page 2 rate schedule, rounded to whole dollars (half-up)."""
    require_state_package("DE")
    if isinstance(taxable_income, float):
        raise refuse(FORM, "8", f"{FORM} line 8: enter the Delaware taxable income as an exact amount.",
                     "Type the taxable income on line 7 as a number.")
    try:
        x = whole(taxable_income) if isinstance(taxable_income, Decimal) else whole(money(str(taxable_income)))
    except (ValueError, TypeError, ArithmeticError):
        raise refuse(FORM, "8", f"{FORM} line 8: enter the Delaware taxable income as a number.",
                     "Type the taxable income on line 7 as a number.") from None
    if x <= 2000:
        return ZERO
    if x < 5000:
        return whole((x - 2000) * Decimal("0.022"))
    if x < 10000:
        return whole(Decimal("66") + (x - 5000) * Decimal("0.039"))
    if x < 20000:
        return whole(Decimal("261") + (x - 10000) * Decimal("0.048"))
    if x < 25000:
        return whole(Decimal("741") + (x - 20000) * Decimal("0.052"))
    if x < 60000:
        return whole(Decimal("1001") + (x - 25000) * Decimal("0.0555"))
    return whole(Decimal("2943.50") + (x - 60000) * Decimal("0.066"))


def compute_fid_tax(*, federal_taxable_income, residency="resident", esbt_income="0", esbt_net_modification="0",
                    fiduciary_modifications="0", income_nonresident_beneficiaries="0", lump_sum_tax="0",
                    nonrefundable_credits="0", estimated_payments="0", other_payments="0", previous_refunds="0",
                    credit_to_2026="0", schedule_c=None, reviewed=False):
    """Delaware Form FID-TAX resident lines 1-19c from reviewed whole-dollar entries."""
    require_state_package("DE")
    if not reviewed:
        raise refuse(FORM, "n/a", f"{FORM}: mark the input reviewed before calculating.",
                     "Review the federal Form 1041 figures and tick Reviewed.")
    if residency not in ENTRY_CHOICES["residency"]:
        raise refuse(FORM, "Filing status", f"{FORM}: filing status must be resident or nonresident.",
                     "Choose resident or nonresident.")
    if residency == "nonresident":
        raise refuse(FORM, "Filing status", f"{FORM}: nonresident estates and trusts are not supported (the nonresident sourcing schedules are not built).",
                     "Complete the Delaware nonresident FID-TAX by hand.")
    if schedule_c is not None:
        if income_nonresident_beneficiaries not in ("0", 0, None, ""):
            raise refuse(FORM, "6", f"{FORM} line 6: give either Schedule C or a direct income amount, not both.",
                         "Keep one entry and clear the other.")
        if not isinstance(schedule_c, dict) or schedule_c.get("kind") != "de_schedule_c":
            raise refuse(FORM, "Schedule C", f"{FORM} Schedule C: give the result of compute_de_schedule_c.",
                         "Calculate Schedule C first.")
        line6 = _line("6", schedule_c["9"])
    else:
        line6 = _line("6", income_nonresident_beneficiaries)
    l = {
        "1": _line("1", federal_taxable_income, signed=True),
        "2": _line("2", esbt_income),
        "3": _line("3", esbt_net_modification, signed=True),
        "5": _line("5", fiduciary_modifications, signed=True),
        "6": line6,
        "9": _line("9", lump_sum_tax),
        "11": _line("11", nonrefundable_credits),
        "13": _line("13", estimated_payments),
        "14": _line("14", other_payments),
        "16": _line("16", previous_refunds),
    }
    l["4"] = l["1"] + l["2"] + l["3"]
    l["7"] = l["4"] + l["5"] - l["6"]
    if l["7"] < 0:
        raise refuse(FORM, "6", f"{FORM} line 7: Delaware taxable income cannot be negative; line 6 is larger than line 4 plus or minus line 5.",
                     "Reduce the line 6 income accumulated for non-resident beneficiaries.")
    l["8"] = tax_on_income(l["7"])
    l["10"] = l["8"] + l["9"]
    if l["11"] > l["10"]:
        raise refuse(FORM, "11", f"{FORM} line 11: non-refundable credits cannot be more than the total tax on line 10.",
                     "Reduce the credits and carry any unused credit forward.")
    l["12"] = l["10"] - l["11"]
    l["15"] = l["13"] + l["14"]
    if l["16"] > l["15"]:
        raise refuse(FORM, "16", f"{FORM} line 16: previous refunds cannot be more than the total credits on line 15.",
                     "Check the estimated payments and any previous refunds.")
    l["17"] = l["15"] - l["16"]
    l["18"] = l["12"] - l["17"] if l["12"] > l["17"] else ZERO
    l["19a"] = l["17"] - l["12"] if l["17"] > l["12"] else ZERO
    carry = _line("19c", credit_to_2026)
    if carry > l["19a"]:
        raise refuse(FORM, "19c", f"{FORM} line 19c: the amount credited to 2026 cannot be more than the overpayment on line 19a.",
                     "Enter no more than line 19a, or zero.")
    l["19c"] = carry
    l["19b"] = l["19a"] - carry
    return {key: l[key] for key in ("1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13", "14",
                                    "15", "16", "17", "18", "19a", "19b", "19c")}


def _days(label, value):
    if isinstance(value, bool):
        raise refuse(FORM, label, f"{FORM} {label}: enter whole days from 0 to 365.",
                     f"Type the days for {label} as a whole number from 0 to 365.")
    if isinstance(value, str) and value.strip().isdigit():
        value = int(value.strip())
    if type(value) is not int or not 0 <= value <= 365:
        raise refuse(FORM, label, f"{FORM} {label}: enter whole days from 0 to 365.",
                     f"Type the days for {label} as a whole number from 0 to 365.")
    return value


def compute_de_schedule_c(beneficiaries=None, *, reviewed=False):
    """FID-TAX Schedule C (page 2): deductions for income accumulated for non-resident beneficiaries.

    beneficiaries: up to three dicts, one per column:
      dni_share (line 2, amount from Schedule B column A), delaware_source (line 3, information only),
      modification (line 4, share of modifications from Schedule B column B; signed),
      days_outside (line 6, days resided outside Delaware).
    Line 5 = line 2 plus or minus line 4. Line 7 = days outside / 365 as a percentage to four decimals
    (183 / 365 -> 50.1370). Line 8 = line 5 x line 7 / 100. Line 9 = total of line 8 (FID-TAX line 6).
    """
    require_state_package("DE")
    if not reviewed:
        raise refuse(FORM, "n/a", f"{FORM}: mark the input reviewed before calculating.",
                     "Review the federal Form 1041 figures and tick Reviewed.")
    beneficiaries = [] if beneficiaries is None else beneficiaries
    if not isinstance(beneficiaries, list):
        raise refuse(FORM, "Schedule C", f"{FORM} Schedule C: give a list of beneficiaries.",
                     "Enter one row per beneficiary with dni_share, delaware_source, modification and days_outside.")
    if len(beneficiaries) > 3:
        raise refuse(FORM, "Schedule C", f"{FORM} Schedule C has three beneficiary columns.",
                     "Use at most three columns; attach a worksheet for more beneficiaries.")
    keys = {"dni_share", "delaware_source", "modification", "days_outside"}
    rows, total = [], ZERO
    for index, item in enumerate(beneficiaries, start=1):
        if not isinstance(item, dict) or set(item) != keys:
            raise refuse(FORM, "Schedule C", f"{FORM} Schedule C column {index}: give dni_share, delaware_source, modification and days_outside.",
                         "Complete all four entries for that beneficiary column.")
        share2 = _line("2", item["dni_share"])
        share3 = _line("3", item["delaware_source"])
        mod = _line("4", item["modification"], signed=True)
        line5 = share2 + mod
        if line5 < 0:
            raise refuse(FORM, "5", f"{FORM} Schedule C column {index} line 5 cannot be negative; line 4 is larger than line 2.",
                         "Check the beneficiary's DNI share and modification share.")
        days = _days(f"Schedule C column {index} line 6 days outside Delaware", item["days_outside"])
        pct = (Decimal(days) / Decimal(365) * 100).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
        deduction = whole(line5 * pct / 100)
        rows.append({"dni_share": share2, "delaware_source": share3, "modification": mod, "line_5": line5,
                     "days_outside": days, "percent": pct, "deduction": deduction})
        total += deduction
    return {"kind": "de_schedule_c", "rows": rows, "9": total}
