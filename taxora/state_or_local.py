"""Portland area 2025 personal income taxes: Metro Supportive Housing Services (MET-40, MET-40-NP) and Multnomah County Preschool for All (MC-40, MC-40-NP).

Sources: the 2025 forms (rev. 01/21/2026) pinned in data/or-2025-sources-sha256.json (met40, met40np, mc40, mc40np) and the 2025 instruction pages on
portland.gov/revenue (2025met40-instructions, 2025met40np-instructions, 2025mc40-instructions, 2025mc40np-instructions, policy-credit-taxes-paid-another-state).
Rates: Metro 1% above $125,000 single or separate, $200,000 joint, head of household or surviving spouse. Multnomah 1.5% above the same amounts and
  another 1.5% above $250,000 / $400,000. Whole dollars. Lines the form shows as negative come out negative; every entry box is positive except where signed.
Credit for tax paid to another state: the smallest of the local tax, the tax paid, and local tax x mutually taxed income / modified adjusted gross income.
Refused: unreviewed input, the credit without the Oregon credit, a nonresident credit, a refund split above the overpayment.
Entered, not computed: the Schedule PTI total, penalty and interest, the resident part of Schedule INC column M.
"""
from decimal import ROUND_HALF_UP, Decimal

from taxora._state_lines import ZERO, whole
from taxora._state_sheet import sheet, total
from taxora.release_scope import require_state_package
from .diagnostics import refuse

_STATUSES = ("Single", "Married filing jointly", "Married filing separately", "Head of household", "Qualifying surviving spouse")
ENTRY_CHOICES = {"filing_status": _STATUSES}
_PAY = "{0} employer withholding; {1} estimated payments; {2} penalty; {3} interest; {4} credit to 2026; "
_CREDIT = "a income taxed by both places; b modified adjusted gross income; t tax paid to the other state"


def _threshold(filing_status):
    if filing_status not in _STATUSES:
        raise refuse('State OR Local', 'n/a', f"Portland area return: choose a filing status: {', '.join(_STATUSES)}.", f"Portland area return: choose a filing status: {', '.join(_STATUSES)}.")
    return Decimal(125000 if filing_status in ("Single", "Married filing separately") else 200000)


def _credit(l, p, tax, oregon_credit_claimed):
    if not l["t"]:
        return ZERO
    if not oregon_credit_claimed:
        raise refuse('State OR Local', 'n/a', f"{p}: the credit for tax paid to another state needs the same credit on the Oregon return (or a composite return).", f"{p}: the credit for tax paid to another state needs the same credit on the Oregon return (or a composite return).")
    if not l["b"] or l["a"] > l["b"]:
        raise refuse('State OR Local', 'n/a', f"{p}: enter modified adjusted gross income, which cannot be less than the income taxed by both places.", f"{p}: enter modified adjusted gross income, which cannot be less than the income taxed by both places.")
    return min(tax, l["t"], whole(tax * l["a"] / l["b"]))


def _finish(l, p, tax, credit, first):
    """Lines from the credit to the end: `first` is the number of the credit line."""
    n = [str(first + i) for i in range(8)]
    l[n[0]] = -credit
    l[n[1]], l[n[2]] = -l[n[1]], -l[n[2]]
    l[n[5]] = tax + total(l, *n[:5])
    l[n[6]] = max(ZERO, -l[n[5]])
    if l[n[6] + "b"] > l[n[6]]:
        raise refuse('State OR Local', 'see message', f"{p} line {n[6]}b cannot be more than the overpayment on line {n[6]}.", f"{p} line {n[6]}b cannot be more than the overpayment on line {n[6]}.")
    l[n[6] + "a"] = l[n[6]] - l[n[6] + "b"]
    l[n[7]] = max(ZERO, l[n[5]])


def _metro(l, p, filing_status, credit_ok):
    l["4"] = -_threshold(filing_status)
    l["5"] = max(ZERO, total(l, "1", "2", "3", "4"))
    l["6"] = whole(l["5"] * Decimal("0.01"))
    _finish(l, p, l["6"], _credit(l, p, l["6"], credit_ok), 7)


def _multnomah(l, p, filing_status, credit_ok):
    limit = _threshold(filing_status)
    l["4"] = -limit
    l["5"] = l["5a"] = max(ZERO, total(l, "1", "2", "3", "4"))
    l["5b"] = max(ZERO, l["5"] - limit)
    l["6"], l["7"] = whole(l["5a"] * Decimal("0.015")), whole(l["5b"] * Decimal("0.015"))
    l["8"] = l["6"] + l["7"]
    _finish(l, p, l["8"], _credit(l, p, l["8"], credit_ok), 9)


def _np_credit(l, p, part_year_resident, oregon_credit_claimed):
    if l["t"] and not part_year_resident:
        raise refuse('State OR Local', 'n/a', f"{p}: a nonresident cannot claim the credit for tax paid to another state.", f"{p}: a nonresident cannot claim the credit for tax paid to another state.")
    l["3"] = -l["3"]
    return oregon_credit_claimed


_RESIDENT = "1 oregon taxable income; 2 pers and federal retirement benefits; 3 previously taxed income (a gain is negative); "
_OTHER = "1 taxable income from schedule inc line 29m; 2 previously taxed income (a gain is negative); 3 deductions from schedule inc line 38; "


@sheet("OR", "Metro MET-40", _RESIDENT + _PAY.format(8, 9, 10, 11, "13b") + _CREDIT, signed="1 3", filing_status="Single", oregon_credit_claimed=False)
def compute_met40(l, filing_status, oregon_credit_claimed):
    """Full-year Metro resident."""
    require_state_package("OR")
    l["2"] = -l["2"]
    _metro(l, "Metro MET-40", filing_status, oregon_credit_claimed)


@sheet("OR", "Metro MET-40-NP", _OTHER + _PAY.format(8, 9, 10, 11, "13b") + _CREDIT, signed="1 2", filing_status="Single", part_year_resident=False,
       oregon_credit_claimed=False)
def compute_met40np(l, filing_status, part_year_resident, oregon_credit_claimed):
    """Nonresident with Metro income, or part-year resident. Income, tax and the credit boxes are those of the resident period."""
    require_state_package("OR")
    p = "Metro MET-40-NP"
    _metro(l, p, filing_status, _np_credit(l, p, part_year_resident, oregon_credit_claimed))


@sheet("OR", "Multnomah MC-40", _RESIDENT + _PAY.format(10, 11, 12, 13, "15b") + _CREDIT, signed="1 3", filing_status="Single", oregon_credit_claimed=False)
def compute_mc40(l, filing_status, oregon_credit_claimed):
    """Full-year Multnomah County resident."""
    require_state_package("OR")
    l["2"] = -l["2"]
    _multnomah(l, "Multnomah MC-40", filing_status, oregon_credit_claimed)


@sheet("OR", "Multnomah MC-40-NP", _OTHER + _PAY.format(10, 11, 12, 13, "15b") + _CREDIT, signed="1 2", filing_status="Single", part_year_resident=False,
       oregon_credit_claimed=False)
def compute_mc40np(l, filing_status, part_year_resident, oregon_credit_claimed):
    """Nonresident with Multnomah County income, or part-year resident."""
    require_state_package("OR")
    p = "Multnomah MC-40-NP"
    _multnomah(l, p, filing_status, _np_credit(l, p, part_year_resident, oregon_credit_claimed))


_INCOME = {1: "wages", 2: "interest", 3: "dividends", 4: "state tax refunds", 5: "alimony received", 6: "business income", 7: "capital gain", 8: "other gains",
           9: "ira distributions", 10: "pensions and annuities", 11: "schedule e income", 12: "farm income", 13: "social security unemployment and other income"}
_LESS = {15: "ira and self employed plans", 16: "educator and student loan deductions", 17: "moving expenses", 18: "half of self employment tax",
         19: "self employed health insurance", 20: "alimony paid"}
_TWO = {**_INCOME, **_LESS, 21: "other adjustments schedule asc", 24: "additions schedule asc", 28: "subtractions schedule asc"}


@sheet("OR", "Portland area Schedule INC", "; ".join(f"f{n} federal {w}; m{n} local {w}" for n, w in _TWO.items())
       + "; f26 social security in federal income; f27 pers and federal pensions in federal income; "
       "31 oregon itemized or standard deduction; 32 federal tax liability subtraction; 33 other oregon modifications schedule asc; 37 charitable art donation",
       signed=" ".join(f"{c}{n}" for c in "fm" for n in (4, 6, 7, 8, 11, 12, 13, 21, 24)) + " 33")
def compute_schedule_inc(l):
    """One copy for Metro and one for Multnomah County. Enter deductions, subtractions and lines 31, 32 and 37 as positive amounts."""
    require_state_package("OR")
    for c in "fm":
        l[c + "14"] = total(l, *(f"{c}{n}" for n in _INCOME))
        l[c + "22"] = l[c + "21"] - total(l, *(f"{c}{n}" for n in _LESS))
        l[c + "23"] = l[c + "14"] + l[c + "22"]
        l[c + "25"] = l[c + "23"] + l[c + "24"]
    l["f29"] = l["f25"] - l["f26"] - l["f27"] - l["f28"]
    l["m29"] = l["m25"] - l["m28"]
    federal, local = l["f29"], l["m29"]
    if federal < 0 and local < 0:
        percent = min(Decimal(1), federal / local)
    elif local > 0:
        percent = Decimal(1) if federal <= 0 or local > federal else local / federal
    else:
        percent = ZERO
    l["30"] = l["35"] = percent.quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
    l["34"] = l["33"] - l["31"] - l["32"]
    l["36"] = whole(l["34"] * l["30"])
    l["38"] = max(ZERO, l["37"] - l["36"])
