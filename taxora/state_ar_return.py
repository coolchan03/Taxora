"""Arkansas 2025 Forms AR1000F (full-year resident) and AR1000NR (nonresident and part-year resident), lines 7A-52C.

Sources (pinned in data/ar-2025-sources-sha256.json): 2025 AR1000F, AR1000NR, instruction booklet and tax tables (regular table R 10/17/2025; low
income tables on pages 24-25 in data/ar-2025-low-income-tax-table.json). Whole dollars. Schedules are in state_ar_schedules.py.
  18A/18B = taxable pension or qualified IRA less $6,000 (less any military retirement exemption); 25 = 23 - 24; 27 standard deduction $2,470 per
  taxpayer (not above line 25), AR3, or 0 with a low income table; 29 from the table by column; 34 = $29 per box and dependent;
  38 = 33 - 37. AR1000NR: 38C = line 25C / (25A + 25B), six places, 0 to 1; 38D = 38 x 38C. 51 = 38 (38D) - 46; 52C = 51 + penalty.
  Low income table: statuses 1, 2, 3, 6, no itemizing, no military or retirement exemption (give up the $6,000 to use it), income within the table.
Refused: unreviewed input, a dependent filer's standard deduction, columns the return does not use, separate returns (status 5) without the
spouse's deduction type agreeing, lines 42 and 45 unless amended.
"""
import inspect
import json
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

from taxora.entry_state_tables import grid, record
from taxora._state_lines import ZERO, count, nonneg, signed, whole
from taxora.release_scope import require_state_package
from taxora.state_ar_ar1000f import regular_table_tax
from taxora.state_ar_schedules import (ENTRY_TABLES as _SCHEDULES, COLUMNS, form_2441, form_3, form_adj, form_d, form_oi, form_tc, read_columns)
from .diagnostics import refuse

_LOW = Path(__file__).resolve().parent.parent / "data" / "ar-2025-low-income-tax-table.json"
STATUSES = (1, 2, 3, 4, 5, 6)
INCOME = {"8": "wages", "10": "interest (AR4 over $1,500)", "11": "dividends (AR4 over $1,500)", "12": "alimony received", "13": "business income",
          "14": "capital gains (blank with AR1000D)", "15": "other gains or losses", "16": "nonqualified IRA distributions and annuities",
          "18a": "your pension, Arkansas part (column C only)", "18b": "spouse's pension, Arkansas part (column C only)",
          "19": "rents, partnerships, estates, trusts", "20": "farm income", "21": "unemployment", "22": "other income (blank with AR-OI)",
          "24": "adjustments (blank with AR1000ADJ)"}
_person = (("age_65", "65 or over", "bool"), ("blind", "Blind", "bool"), ("deaf", "Deaf", "bool"), ("military_pay", "Line 9: active-duty military pay (exempt)"),
           ("military_retirement", "Line 17: military retirement (exempt)"), ("pension_gross", "Line 18: pension or qualified IRA, gross"),
           ("pension_taxable", "Line 18: taxable amount before the $6,000"))
_PAYMENTS = {"39a": "tax withheld on W-2s", "39b": "tax withheld on 1099s and AR-K1s", "40": "estimated tax and 2024 credit", "41": "extension payment",
             "42": "previous payments (amended only)", "45": "previous refund (amended only)", "48": "applied to 2026", "49": "check-off contributions (AR1000-CO)",
             "52b": "underestimate penalty (AR2210)"}
ENTRY_TABLES = {**_SCHEDULES, "income": grid(tuple((k, f"Line {k.upper()}: {v}") for k, v in INCOME.items()), *COLUMNS),
                "taxpayer": record(*_person), "spouse": record(*_person),
                "payments": grid(tuple((k, f"Line {k.upper()}: {v}") for k, v in _PAYMENTS.items()), ("amount", "Amount"))}
ENTRY_CHOICES = {"filing_status": STATUSES}
ENTRY_CAPTIONS = {"filing_status": "Filing status (1 single, 2 joint, 3 head of household, 4 separate on the same return, 5 separate returns, 6 surviving spouse)",
                  "itemize": "Itemize deductions (AR3)", "use_low_income_table": "Use the low income tax table", "dependent_filer": "You can be claimed as a dependent",
                  "spouse_agi": "Status 5: your spouse's Arkansas AGI", "lump_sum_tax": "Line 31: lump sum averaging tax (AR1000TD)",
                  "federal_5329_tax": "Line 32: additional tax on federal Form 5329", "penalty_exception": "Line 52A: AR2210 exception number",
                  "give_up_exemption": "Give up the $6,000 retirement exemption", "ar3": "AR3 itemized deductions", "ar_oi": "AR-OI other income",
                  "ar1000d": "AR1000D capital gains", "ar1000adj": "AR1000ADJ adjustments", "ar2441": "AR2441 child care", "ar1000tc": "AR1000TC tax credits"}


def low_income_tax(*, filing_status, dependents, income):
    """The low income table tax, or None when income is above the table."""
    require_state_package("AR")
    if filing_status not in (1, 2, 3, 6):
        raise refuse('State AR Return', 'n/a', "Arkansas low income tables are for filing statuses 1, 2, 3 and 6.", "Arkansas low income tables are for filing statuses 1, 2, 3 and 6.")
    many = 2 if dependents > 1 else 1
    key = "single" if filing_status == 1 else f"{'mfj' if filing_status == 2 else 'hoh'}_{many}"
    for _low, high, tax in json.loads(_LOW.read_text())[key]:
        if income <= high:
            return Decimal(tax)
    return None


def _compute(form, nr, *, filing_status, dependents=0, taxpayer=None, spouse=None, income=None, itemize=False, use_low_income_table=False,
             dependent_filer=False, give_up_exemption=False, spouse_agi="0", ar3=None, ar1000d=None, ar1000adj=None, ar_oi=None, ar2441=None, ar1000tc=None,
             lump_sum_tax="0", federal_5329_tax="0", payments=None, penalty_exception=0, amended=False, reviewed=False):
    require_state_package("AR")
    if not reviewed:
        raise refuse('State AR Return', 'n/a', f"{form} input must be reviewed.", f"{form} input must be reviewed.")
    if filing_status not in STATUSES:
        raise refuse('State AR Return', 'n/a', f"{form} filing status must be 1 through 6.", f"{form} filing status must be 1 through 6.")
    n = lambda label, v: nonneg(form, label, v or "0")
    cols = ("a",) + (("b",) if filing_status == 4 else ()) + (("c",) if nr else ())
    main = cols[:2] if filing_status == 4 else ("a",)
    people = [("a", taxpayer or {})] + ([("b", spouse or {})] if filing_status in (2, 4) else [])
    if filing_status not in (2, 4) and any(v not in ("", None, False, "0") for v in (spouse or {}).values()):
        raise refuse('State AR Return', 'n/a', f"{form}: spouse entries are for filing statuses 2 and 4.", f"{form}: spouse entries are for filing statuses 2 and 4.")
    v = read_columns(form.replace("Arkansas ", ""), income, INCOME, cols)
    if any(v[k, c] for k in ("18a", "18b") for c in cols if c != "c"):
        raise refuse('State AR Return', '18', f"{form} line 18: enter pensions with the person; only the Arkansas column is typed here.", f"{form} line 18: enter pensions with the person; only the Arkansas column is typed here.")
    out = {"ar1000d": form_d(ar1000d, cols, filing_status) if ar1000d else None, "ar_oi": form_oi(ar_oi, cols) if ar_oi else None,
           "ar1000adj": form_adj(ar1000adj, cols) if ar1000adj else None}
    for line, name, last in (("14", "ar1000d", "12"), ("22", "ar_oi", "20"), ("24", "ar1000adj", "19")):
        for c in cols if out[name] else ():
            if v[line, c]:
                raise refuse('State AR Return', 'see message', f"{form} line {line} comes from its schedule; leave the box blank.", f"{form} line {line} comes from its schedule; leave the box blank.")
            v[line, c] = out[name][last + c]
    l, boxes, exempt = {}, ZERO, ZERO
    for (who, p), side in zip(people, ("a", "b")):
        tag = "primary" if who == "a" else "spouse"
        l["9_" + tag], l["17_" + tag] = n("line 9", p.get("military_pay")), n("line 17", p.get("military_retirement"))
        gross, taxable = n("line 18 gross", p.get("pension_gross")), n("line 18 taxable", p.get("pension_taxable"))
        if taxable > gross:
            raise refuse('State AR Return', '18', f"{form} line 18: the taxable amount cannot exceed the gross amount.", f"{form} line 18: the taxable amount cannot exceed the gross amount.")
        off = ZERO if give_up_exemption else min(taxable, max(ZERO, Decimal(6000) - l["17_" + tag]))
        exempt += off + l["9_" + tag] + l["17_" + tag]
        l[f"18{side}_gross"], l[f"18{side}_taxable"] = gross, taxable
        v["18" + side, "b" if who == "b" and filing_status == 4 else "a"] = taxable - off
        old = bool(p.get("age_65"))
        boxes += 1 + old + bool(p.get("blind")) + bool(p.get("deaf")) + (old and not off)
    boxes += filing_status in (3, 6)
    kids = count(form, "dependents", dependents, 30)
    l["7acount"], l["7a"], l["7bcount"], l["7b"] = Decimal(boxes), 29 * Decimal(boxes), Decimal(kids), Decimal(29 * kids)
    l["7c"] = l["34"] = l["7a"] + l["7b"]
    for (k, c), x in v.items():
        l[k + c] = x
    for c in cols:
        l["23" + c] = sum((v[k, c] for k in INCOME if k != "24"), ZERO)
        l["25" + c] = l["23" + c] - l["24" + c]
    if use_low_income_table:
        if itemize or exempt:
            raise refuse('State AR Return', 'n/a', f"{form}: the low income table is not allowed with itemizing or a military or retirement exemption.", f"{form}: the low income table is not allowed with itemizing or a military or retirement exemption.")
        low = low_income_tax(filing_status=filing_status, dependents=kids, income=max(ZERO, l["25a"], l["23a"]))
        if low is None:
            raise refuse('State AR Return', 'n/a', f"{form}: income is above the low income table; use the standard or itemized deduction.", f"{form}: income is above the low income table; use the standard or itemized deduction.")
        l["27a"], l["28a"] = ZERO, max(ZERO, l["25a"])
        l["29a"] = low_income_tax(filing_status=filing_status, dependents=kids, income=l["28a"])
    else:
        if itemize or ar3:
            if not (itemize and ar3):
                raise refuse('State AR Return', 'n/a', f"{form}: mark itemize and fill in AR3 together.", f"{form}: mark itemize and fill in AR3 together.")
            a3 = out["ar3"] = form_3(ar3, status=filing_status, agi_a=l["25a"], agi_b=l["25b"] if filing_status == 4 else signed(spouse_agi) if filing_status == 5 else ZERO)
            l["27a"] = a3["34"] if filing_status in (4, 5) else a3["30"]
            if filing_status == 4:
                l["27b"] = a3["35"]
        else:
            if dependent_filer:
                raise refuse('State AR Return', 'n/a', f"{form}: the standard deduction does not apply to a taxpayer's dependent.", f"{form}: the standard deduction does not apply to a taxpayer's dependent.")
            for c in main:
                l["27" + c] = min(Decimal(4940 if filing_status == 2 else 2470), max(ZERO, l["25" + c]))
        for c in main:
            l["28" + c] = max(ZERO, l["25" + c] - l["27" + c])
            l["29" + c] = regular_table_tax(l["28" + c])
    l["30"] = sum((l["29" + c] for c in main), ZERO)
    l["31"], l["32"] = n("line 31", lump_sum_tax), whole(n("line 32", federal_5329_tax) / 10)
    l["33"] = l["30"] + l["31"] + l["32"]
    l["35"] = l["43"] = ZERO
    if ar2441:
        care = out["ar2441"] = form_2441(ar2441, filing_status)
        l["43"] = n("line 43", ar2441.get("early_childhood"))
        if l["43"] > care["10"]:
            raise refuse('State AR Return', '35', f"{form} lines 35 and 43 together cannot exceed AR2441 line 10.", f"{form} lines 35 and 43 together cannot exceed AR2441 line 10.")
        l["35"] = care["10"] - l["43"]
    tc = out["ar1000tc"] = form_tc(ar1000tc, status=filing_status, total_tax=l["33"], incomes=[l["28" + c] for c in main], nonresident=nr)
    l["36"] = tc["9"]
    l["37"] = l["34"] + l["35"] + l["36"]
    l["38"] = net = max(ZERO, l["33"] - l["37"])
    if nr:
        l["38a"], l["38b"] = l["25c"], sum((l["25" + c] for c in main), ZERO)
        l["38c"] = ZERO if l["38a"] <= 0 else Decimal(1) if l["38a"] >= l["38b"] else (l["38a"] / l["38b"]).quantize(Decimal("0.000001"), ROUND_HALF_UP)
        l["38d"] = net = whole(l["38"] * l["38c"])
    unknown = sorted(set(payments or {}) - set(_PAYMENTS))
    if unknown:
        raise refuse('State AR Return', 'see message', f"{form} has no payment line {unknown[0]}.", f"{form} has no payment line {unknown[0]}.")
    for k in _PAYMENTS:
        l[k] = n("line " + k, (payments or {}).get(k, {}).get("amount"))
    if (l["42"] or l["45"]) and not amended:
        raise refuse('State AR Return', '42', f"{form} lines 42 and 45 are for amended returns only.", f"{form} lines 42 and 45 are for amended returns only.")
    l["44"] = l["39a"] + l["39b"] + l["40"] + l["41"] + l["42"] + l["43"]
    l["46"] = l["44"] - l["45"]
    l["47"], l["51"] = max(ZERO, l["46"] - net), max(ZERO, net - l["46"])
    if l["48"] + l["49"] > l["47"]:
        raise refuse('State AR Return', '48', f"{form} lines 48 and 49 cannot exceed the line 47 overpayment.", f"{form} lines 48 and 49 cannot exceed the line 47 overpayment.")
    l["50"] = l["47"] - l["48"] - l["49"]
    exception = count(form, "line 52A exception", penalty_exception, 6)
    if exception:
        l["52a"] = "code:" + str(exception)
    l["52c"] = l["51"] + l["52b"]
    return {**l, **{k: x for k, x in out.items() if x}}


def compute_ar1000f(**entries):
    require_state_package("AR")
    return _compute("Arkansas AR1000F", False, **entries)


def compute_ar1000nr(**entries):
    require_state_package("AR")
    return _compute("Arkansas AR1000NR", True, **entries)


for _function in (compute_ar1000f, compute_ar1000nr):          # the screen builds its boxes from the keyword parameters
    _function.__signature__ = inspect.Signature(
        [p for p in inspect.signature(_compute).parameters.values() if p.kind is inspect.Parameter.KEYWORD_ONLY])
