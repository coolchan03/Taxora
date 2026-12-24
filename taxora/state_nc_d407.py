"""North Carolina 2025 Form D-407, estates and trusts income tax return, lines 1-17 with Schedules A and B.

Sources (pinned in data/nc-2025-sources-sha256.json): the 2025 D-407 (web fill-in, 9-25) and D-407A (2025 instructions,
1-26).
  3 = 1 + 2; 5 = 3 - 4; 7 = 5 - 6; 8 = 4.25% of line 7; 10 = 9a to 9e; 11 = 8 - 10 when line 8 is more, otherwise
  14 = 10 - 8; 12c = 12a + 12b; 13 = 11 + 12c; 17 = 14 - 15 - 16.
  Schedule A: the additions and deductions (from Form NC-PE) are apportioned between the estate or trust and the
  beneficiaries on the basis that each beneficiary's share of "total income" (federal Schedule K-1 lines 1-8) relates to
  adjusted total income (federal Form 1041 line 17), unless the instrument distributes classes of income to different
  beneficiaries; the balance goes in the Fiduciary column, whose lines 4 and 5 are page 1 lines 2 and 4.
  Schedule B: 5 = 1 to 4 (page 1 line 6).
Readings: whole dollars; line 8 rounded half up and zero when line 7 is zero or less; each beneficiary's share of the
  additions and deductions rounded to the dollar, the fiduciary taking the remainder.
Refused: unreviewed input; beneficiary shares of total income above adjusted total income, or a ratio with adjusted total
  income of zero or less; contributions above the overpayment; unknown lines.
Entered, not computed: Form NC-PE (the additions and deductions), a class-by-class apportionment (beneficiary amounts
  given directly), Schedule B lines 1-4, Form D-407TC credits, payments, penalties and interest. Not built: Form NC K-1,
  printing and a screen.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, nonneg, signed, whole
from taxora.release_scope import require_state_package

_P = "North Carolina D-407"
RATE = Decimal("0.0425")
PAYMENTS = ("9a", "9b", "9c", "9d", "9e", "12a", "12b", "15", "16")


def _amt(label, v, negative=False):
    v = "0" if v in (None, "") else str(v)
    return signed(v) if negative else nonneg(_P, label, v)


def compute_d407(*, federal_taxable_income="0", additions="0", deductions="0", adjusted_total_income=None,
                 beneficiaries=(), schedule_b=None, payments=None, reviewed=False):
    """additions, deductions: Form NC-PE totals before apportionment. beneficiaries: one dict each, either
    {"total_income": K-1 lines 1-8} (shares by the ratio to adjusted_total_income) or {"additions", "deductions"}
    (an instrument that distributes classes of income). schedule_b: lines 1-4. payments: 9a-9e, 12a, 12b, 15, 16.
    """
    require_state_package("NC")
    if reviewed is not True:
        raise ValueError(f"{_P} input must be reviewed.")
    out = {"1": _amt("line 1", federal_taxable_income, True)}
    add_total, ded_total = _amt("Form NC-PE additions", additions), _amt("Form NC-PE deductions", deductions)
    ati = None if adjusted_total_income in (None, "") else _amt("adjusted total income", adjusted_total_income, True)
    shares = ZERO
    give_add = give_ded = ZERO
    for i, b in enumerate(beneficiaries, 1):
        b = dict(b)
        if set(b) - {"total_income", "additions", "deductions"}:
            raise ValueError(f"{_P} Schedule A beneficiary {i}: unknown entries {sorted(set(b) - {'total_income', 'additions', 'deductions'})}.")
        if "total_income" in b:
            if ati is None or ati <= 0:
                raise ValueError(f"{_P} Schedule A: the ratio needs adjusted total income above zero.")
            ti = _amt(f"Schedule A beneficiary {i} total income", b["total_income"])
            shares += ti
            ba, bd = whole(add_total * ti / ati), whole(ded_total * ti / ati)
        else:
            ba = _amt(f"Schedule A beneficiary {i} additions", b.get("additions"))
            bd = _amt(f"Schedule A beneficiary {i} deductions", b.get("deductions"))
        out[f"A4_{i}"], out[f"A5_{i}"] = ba, bd
        give_add += ba
        give_ded += bd
    if ati is not None and shares > ati:
        raise ValueError(f"{_P} Schedule A: beneficiaries' total income is more than adjusted total income.")
    if give_add > add_total or give_ded > ded_total:
        raise ValueError(f"{_P} Schedule A: the beneficiaries' amounts are more than the totals.")
    out["A4_fiduciary"] = out["2"] = add_total - give_add
    out["A5_fiduciary"] = out["4"] = ded_total - give_ded
    out["3"] = out["1"] + out["2"]
    out["5"] = out["3"] - out["4"]
    sb = dict(schedule_b or {})
    if set(sb) - {"1", "2", "3", "4"}:
        raise ValueError(f"{_P} Schedule B: unknown lines {sorted(set(sb) - {'1', '2', '3', '4'})}.")
    for k in "1234":
        out[f"B{k}"] = _amt(f"Schedule B line {k}", sb.get(k), True)
    out["B5"] = out["6"] = out["B1"] + out["B2"] + out["B3"] + out["B4"]
    out["7"] = out["5"] - out["6"]
    out["8"] = whole(max(out["7"], ZERO) * RATE)
    pm = dict(payments or {})
    if set(pm) - set(PAYMENTS):
        raise ValueError(f"{_P}: unknown payment lines {sorted(set(pm) - set(PAYMENTS))}.")
    for k in PAYMENTS:
        out[k] = _amt(f"line {k}", pm.get(k))
    out["10"] = out["9a"] + out["9b"] + out["9c"] + out["9d"] + out["9e"]
    out["11"] = max(out["8"] - out["10"], ZERO)
    out["14"] = max(out["10"] - out["8"], ZERO)
    out["12c"] = out["12a"] + out["12b"]
    out["13"] = out["11"] + out["12c"]
    if out["15"] + out["16"] > out["14"]:
        raise ValueError(f"{_P}: contributions on lines 15 and 16 cannot be more than the overpayment.")
    out["17"] = out["14"] - out["15"] - out["16"]
    return out
