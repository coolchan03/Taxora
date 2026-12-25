"""Hawaii 2025 Form N-15 (nonresidents and part-year residents), lines 7-67.

Sources (pinned in data/hi-2025-sources-sha256.json): N-15 (Rev. 2025) and its instructions pages 21-42; the tax tables of N-11. Whole dollars.
  20 = 7..19, 34 = 21..33, 35 = 20 - 34 by column (A total, B Hawaii); 37 = 35B / 35A: cut to 3 decimals, rounded to 2, 0 to 1.00;
  39 = 38a..38f after the itemized limit on 35B; 40b = standard deduction x 37; 42b = exemptions x 37; 43 = 41 - 42b, not below zero;
  44 = table, schedule or capital gains worksheet tax. Credits, Schedules X and CR and N-311: state_hi_schedules.py.
Entered: each column of lines 7-33 and 38a-38f (their worksheets are in the instructions). Refused: unreviewed input, renters, child care or
other-state credit for a nonresident, credits above the liability, line 32 above $8,636 a person.
"""
from decimal import Decimal, ROUND_DOWN, ROUND_HALF_UP

from taxora import state_hi_schedules as _s
from taxora.entry_state_tables import grid
from taxora.release_scope import require_state_package
from taxora.state_hi_n11 import STATUSES, tax as _tax
from taxora.whole_dollars import ZERO, amount, check_common, signed, whole
from .diagnostics import refuse

_P = "Hawaii N-15"
RESIDENCY = ("nonresident", "part_year")
INCOME = {"7": "wages", "8": "interest", "9": "ordinary dividends", "10": "state tax refund", "11": "alimony received", "12": "business or farm income", "13": "capital gain or loss",
          "14": "supplemental gains (Schedule D-1)", "15": "IRA distributions", "16": "pensions and annuities (Schedule J)", "17": "rents, partnerships, estates, trusts",
          "18": "unemployment", "19": "other income", "21": "certain business expenses", "22": "IRA deduction", "23": "student loan interest", "24": "health savings account",
          "25": "moving expenses (N-139)", "26": "self-employment tax", "27": "self-employed health insurance", "28": "SEP, SIMPLE and qualified plans", "29": "early withdrawal penalty",
          "30": "alimony paid", "31": "individual housing account", "32": "military reserve or guard pay (up to $8,636)", "33": "exceptional trees"}
ITEMIZED = {"38a": "medical (NR-1, PY-1)", "38b": "taxes (NR-2, PY-2)", "38c": "interest (NR-3, PY-3)", "38d": "contributions (NR-4, PY-4)", "38e": "casualty (NR-5, PY-5)",
            "38f": "miscellaneous (NR-6, PY-6)", "investment": "Part of 38c: investment interest", "gambling": "Part of 38f: gambling, casualty and theft"}
_line = lambda k, v: (k, f"Line {k}: {v}" if k[0].isdigit() else v)
ENTRY_TABLES = {**_s.ENTRY_TABLES, "income": grid(tuple(_line(*x) for x in INCOME.items()), ("a", "A: total income"), ("b", "B: Hawaii income")),
                "itemized": grid(tuple(_line(*x) for x in ITEMIZED.items()), ("amount", "Amount"))}
ENTRY_CHOICES = {"filing_status": STATUSES, "residency": RESIDENCY}
ENTRY_CAPTIONS = {**_s.ENTRY_CAPTIONS, "income": "Lines 7-33: income and adjustments", "itemized": "Lines 38a-38f: itemized deductions"}
_LOSS = ("12", "13", "14", "17", "19")


def ratio(hawaii, total):
    """Line 37."""
    require_state_package("HI")
    if hawaii <= 0:
        return ZERO
    if total < hawaii:
        return Decimal(1)
    return (hawaii / total).quantize(Decimal("0.001"), ROUND_DOWN).quantize(Decimal("0.01"), ROUND_HALF_UP)


def compute_n15(*, filing_status, residency, federal_agi, exemptions, income=None, itemized=None, claimed_as_dependent=False, earned_income="0", disabled_people=0,
                spouse_65=False, capital_gains=None, other_forms_tax="0", n311=None, renters=None, child_care=None, child_restraint=False, schedule_cr=None,
                other_state=None, withholding="0", estimated_payments="0", prior_year_applied="0", extension_payment="0", contributions="0",
                carry_to_estimated="0", estimated_tax_penalty="0", reviewed=False):
    require_state_package("HI")
    check_common(_P, reviewed=reviewed, part_year_or_nonresident=False, filing_status=filing_status, statuses=STATUSES)
    if residency not in RESIDENCY:
        raise refuse('State HI N15', 'n/a', f"{_P} residency must be nonresident or part_year.", f"{_P} residency must be nonresident or part_year.")
    a = lambda label, v: amount(_P, label, v or "0")
    for name, table, allowed in (("income", income, INCOME), ("itemized", itemized, ITEMIZED)):
        unknown = sorted(set(table or {}) - set(allowed))
        if unknown:
            raise refuse('State HI N15', 'see message', f"{_P} {name} has no entry line {unknown[0]}.", f"{_P} {name} has no entry line {unknown[0]}.")
    l = {}
    for c in "ab":
        for k in INCOME:
            text = (income or {}).get(k, {}).get(c) or "0"
            l[k + c] = signed(text) if k in _LOSS else a("line " + k, text)
        if l["32" + c] > 8636 * (2 if filing_status == "2" else 1):
            raise refuse('State HI N15', '32', f"{_P} line 32 is limited to $8,636 a person.", f"{_P} line 32 is limited to $8,636 a person.")
        l["20" + c], l["34" + c] = sum((l[f"{k}{c}"] for k in range(7, 20)), ZERO), sum((l[f"{k}{c}"] for k in range(21, 34)), ZERO)
        l["35" + c] = l["20" + c] - l["34" + c]
    l["36"], l["37"] = signed(federal_agi), ratio(l["35b"], l["35a"])
    if itemized:
        v = {k: a("line " + k, itemized.get(k, {}).get("amount")) for k in ITEMIZED}
        if v["investment"] > v["38c"] or v["gambling"] > v["38f"]:
            raise refuse('State HI N15', '38c', f"{_P}: investment interest and gambling losses are parts of lines 38c and 38f.", f"{_P}: investment interest and gambling losses are parts of lines 38c and 38f.")
        l.update({k: x for k, x in v.items() if k[0] == "3"})
        l["39"] = deduction = _s.limited_itemized(sum((x for k, x in v.items() if k[0] == "3"), ZERO), v["38a"] + v["investment"] + v["38e"] + v["gambling"], l["35b"], filing_status == "3")
    else:
        l["40a"] = _s.standard_deduction(filing_status, claimed_as_dependent, earned_income)
        l["40b"] = deduction = whole(l["40a"] * l["37"])
    l["41"] = l["35b"] - deduction
    l["42a"] = _s.exemption(filing_status, exemptions, disabled_people, spouse_65)
    l["42b"] = whole(l["42a"] * l["37"])
    l["43"] = max(ZERO, l["41"] - l["42b"])
    regular = lambda t: _tax(filing_status, str(t))
    main, gain = _s.capital_gains_tax(capital_gains, filing_status=filing_status, taxable=l["43"], regular=regular)
    if gain:
        l["44a"] = gain
    l["44"] = main + a("tax from other forms", other_forms_tax)
    if residency == "nonresident" and (renters or child_care or other_state):
        raise refuse('State HI N15', 'n/a', f"{_P}: a nonresident cannot take the renters, child care or other-state credit.", f"{_P}: a nonresident cannot take the renters, child care or other-state credit.")
    if claimed_as_dependent and (n311 or renters or child_care):
        raise refuse('State HI N15', 'n/a', f"{_P}: a person claimed as a dependent cannot take these credits.", f"{_P}: a person claimed as a dependent cannot take these credits.")
    lines, l["50"], l["51"], l["52"], l["53"], out = _s.credits(
        form=_P, n311=n311, renters=renters, child_care=child_care, cr=schedule_cr, other_state=other_state, child_restraint=child_restraint, typed=(ZERO, ZERO),
        filing_status=filing_status, federal_agi=l["36"], agi=l["35a"], taxable=l["43"], special_gain=gain, tax=l["44"], regular=regular)
    l.update(zip(("45", "46", "47", "48", "49"), lines))
    if n311:
        l["45_children"] = out["n311"]["3"]
    for line, value in (("54", withholding), ("55", estimated_payments), ("56", prior_year_applied), ("57", extension_payment), ("61", contributions), ("63", carry_to_estimated),
                        ("67", estimated_tax_penalty)):
        l[line] = a("line " + line, value)
    l["58"] = l["54"] + l["55"] + l["56"] + l["57"]
    l["59"], l["65"] = max(ZERO, l["58"] - l["53"]), max(ZERO, l["53"] - l["58"])
    l["62"] = l["59"] - l["61"]
    l["64a"] = l["62"] - l["63"]
    if l["62"] < 0 or l["64a"] < 0:
        raise refuse('State HI N15', '61', f"{_P} lines 61 and 63 cannot exceed the line 59 overpayment.", f"{_P} lines 61 and 63 cannot exceed the line 59 overpayment.")
    return {**l, **out}
