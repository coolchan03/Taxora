"""Utah 2025 Form TC-40 (full-year resident): lines 4-43, bounded. UNVERIFIED.

UNVERIFIED SECONDARY SOURCE: tax.utah.gov answered HTTP 403, so every rule below comes from third-party copies.
It is not pinned, not counted as verified, and must not be presented as final. Official sources control.
  https://www.incometaxpro.com/forms/2025/ut/tc-40-form.pdf (prints 2025 TC-40; page 2 is image only)
  https://www.incometaxpro.com/forms/2025/ut/tc-40-instructions.pdf (prints "2025 Forms and Instructions")

Rules read: 9 = 4 + 5 - 7 - 8; 10 = 4.5% of 9; 11 = $2,111 x line 2d dependents; 15 = 11 + 12 - 14; 16 = 6% of 15;
17 = $18,213 single/MFS, $27,320 HOH, $36,426 MFJ/qualifying surviving spouse; 19 = 1.3% of (9 - 17);
20 = 16 - 19; 22 = 10 - 20, or zero for a qualified exempt taxpayer (federal AGI not above the federal standard
deduction of $15,750 / $23,625 / $31,500, plus the Schedule 1-A line 37 senior deduction). Lines do not go below zero.
Whole dollars, 50 cents and over rounds up.
Refused: unreviewed input, part-year and nonresident (TC-40B), amended returns, missing use tax, line 14 above line 13.
Entered, not computed: lines 5, 7, 8, 12, 14, 24, 26, 28, 30, 31, 33, 34, 36, 37, 40, 43.
Not built: TC-40A, TC-40B, TC-40W.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.release_scope import require_state_package

ZERO = Decimal(0)
# status: (line 17 base phase-out amount, federal standard deduction used by the line 21 worksheet)
STATUSES = {"single": (18213, 15750), "mfj": (36426, 31500), "mfs": (18213, 15750), "hoh": (27320, 23625),
            "qw": (36426, 31500)}
UNVERIFIED = ("UNVERIFIED: built from third-party copies of the 2025 Utah TC-40 form and instructions "
              "(official site refused access). Not final; check against the official 2025 forms before any use.")
SOURCES = ("https://www.incometaxpro.com/forms/2025/ut/tc-40-form.pdf",
           "https://www.incometaxpro.com/forms/2025/ut/tc-40-instructions.pdf")


def _w(v):
    return v.quantize(Decimal(1), rounding=ROUND_HALF_UP)


def _a(label, v):
    m = _w(money(v))
    if m < 0:
        raise ValueError(f"Utah TC-40 {label} cannot be negative.")
    return m


def compute_tc40(*, filing_status, federal_agi, federal_deduction, dependents=0, additions="0", state_refund="0",
                 subtractions="0", state_income_tax_deducted="0", senior_deduction="0",
                 allowed_standard_deduction=None, apportionable_credits="0", nonapportionable_credits="0",
                 contributions="0", recapture="0", use_tax=None, withholding="0", prepayments="0",
                 nonapportionable_refundable="0", apportionable_refundable="0", penalty_and_interest="0",
                 refund_subtractions="0", part_year_or_nonresident=False, amended=False, reviewed=False):
    require_state_package("UT")
    if not reviewed:
        raise ValueError("Utah TC-40 input must be reviewed.")
    if part_year_or_nonresident:
        raise ValueError("Utah TC-40 part-year and nonresident returns (TC-40B) are not supported.")
    if amended:
        raise ValueError("Utah TC-40 amended returns are not supported.")
    if filing_status not in STATUSES:
        raise ValueError("Utah TC-40 filing status must be one of " + ", ".join(STATUSES) + ".")
    if use_tax is None:
        raise ValueError("Utah TC-40 line 31 use tax must be entered (enter 0 when none is owed).")
    if type(dependents) is not int or dependents < 0:
        raise ValueError("Utah TC-40 line 2d dependents must be a whole number, zero or more.")
    base, standard = STATUSES[filing_status]
    if allowed_standard_deduction is not None:
        standard = _a("allowed standard deduction", allowed_standard_deduction)
    l = {"4": _w(money(federal_agi)), "5": _a("line 5", additions)}
    l["6"] = l["4"] + l["5"]
    l["7"], l["8"] = _a("line 7", state_refund), _a("line 8", subtractions)
    l["9"] = l["6"] - l["7"] - l["8"]
    l["10"] = max(ZERO, _w(l["9"] * Decimal("0.045")))
    l["11"] = Decimal(2111 * dependents)
    l["12"] = _a("line 12", federal_deduction)
    l["13"] = l["11"] + l["12"]
    l["14"] = _a("line 14", state_income_tax_deducted)
    if l["14"] > l["13"]:
        raise ValueError("Utah TC-40 line 14 cannot exceed line 13.")
    l["15"] = l["13"] - l["14"]
    l["16"] = _w(l["15"] * Decimal("0.06"))
    l["17"] = Decimal(base)
    l["18"] = max(ZERO, l["9"] - l["17"])
    l["19"] = _w(l["18"] * Decimal("0.013"))
    l["20"] = max(ZERO, l["16"] - l["19"])
    l["21"] = l["4"] <= standard + _a("senior deduction", senior_deduction)
    l["22"] = ZERO if l["21"] else max(ZERO, l["10"] - l["20"])
    l["23"] = l["22"]
    l["24"] = _a("line 24", apportionable_credits)
    l["25"] = max(ZERO, l["23"] - l["24"])
    l["26"] = _a("line 26", nonapportionable_credits)
    l["27"] = max(ZERO, l["25"] - l["26"])
    l["28"], l["30"] = _a("line 28", contributions), _a("line 30", recapture)
    l["31"] = _a("line 31", use_tax)
    l["32"] = l["27"] + l["28"] + l["30"] + l["31"]
    l["33"], l["34"] = _a("line 33", withholding), _a("line 34", prepayments)
    l["36"] = _a("line 36", nonapportionable_refundable)
    l["37"] = _a("line 37", apportionable_refundable)
    l["38"] = l["33"] + l["34"] + l["36"] + l["37"]
    l["39"] = max(ZERO, l["32"] - l["38"])
    l["40"] = _a("line 40", penalty_and_interest)
    l["41"] = l["39"] + l["40"]
    l["42"] = max(ZERO, l["38"] - l["32"])
    if l["40"] and l["42"]:
        raise ValueError("Utah TC-40 line 40 with a refund is not supported.")
    l["43"] = _a("line 43", refund_subtractions)
    if l["43"] > l["42"]:
        raise ValueError("Utah TC-40 line 43 cannot exceed the line 42 refund.")
    l["verification"], l["sources"] = UNVERIFIED, SOURCES
    return l
