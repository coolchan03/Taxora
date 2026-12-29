"""Pennsylvania Form PA-41 (estates and trusts), 2025, with Schedule N, RK-1 and NRK-1.

Official pinned sources (references/state-local/US-PA/2025/, SHA-256 in data/pa-2025-sources-sha256.json):
  pa-41.pdf (PA-41 form and instructions), 2025_pa-41n.pdf (PA-41 Schedule N, PA-Source Income and Nonresident Tax
  Withheld, with instructions), 2025_pa-41rk-1.pdf (PA-41 Schedule RK-1), 2025_pa-41nrk-1.pdf (PA-41 Schedule NRK-1).

PA-41: tax is 3.07 percent. Losses never offset other classes of income. Entered: the class totals from the schedules,
Schedule DD distributions, Schedule N withholding, credits, penalties. Schedule N may be entered directly or calculated
from its own schedules (taxora.state_pa_fiduciary.compute_schedule_n); its Section III line 4 then supplies PA-41 line 11.
Refused: grantor trusts that report on the grantor's own return.

PA-41 Schedule N (PA-41 N 06-25): Section I lines 1-8 build total distributed/distributable PA-source income
(2c = 2a x 2b; 2e, 3c and 4c floor at zero; 7 = lesser of 3b and Schedule DD line 14b, floored at zero because losses
cannot be distributed; 8 = lesser of 6 and 7). Section II rows 1-8 are the nonresident beneficiaries' percentages (up to
100 in total with other sheets on line 9A; line 10A is the total). Column C is each beneficiary's share of line 8
(Col A x Col B). Section III withholds 3.07% of line 8 times the total percentage (zero when $1 or less and PA-41
line 10 is zero). Section IV allocates the withholding in proportion to each beneficiary's percentage (Col A / Col B
x Col C), with the largest remainders taking the rounding dollars so the rows add to Section III line 4. Whole dollars;
percentages are kept to four decimals. Section IV line 9 is filled only when other-sheet percentages are given.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, whole
from taxora._state_sheet import at_most, sheet, total
from taxora.entry_state_tables import record, rows
from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

SCHEDULE_N = "PA-41 Schedule N"
RK1 = "PA-41 Schedule RK-1"
NRK1 = "PA-41 Schedule NRK-1"
_PCT = Decimal("0.0001")
_RATE = Decimal("0.0307")

ENTRY_TABLES = {
    "schedule_n": record(
        ("line_1", "Line 1: net gambling and lottery winnings from PA sources"),
        ("line_2a", "Line 2a: net income or (loss) from a business or farm with PA activity"),
        ("line_2b_percent", "Line 2b: apportionment percentage from PA Schedule NRH (0 to 100)"),
        ("line_2d", "Line 2d: PA-source business income or (loss) from partnerships, PA S corporations or LLCs"),
        ("line_3a", "Line 3a: net gain or (loss) from sale or disposition of property located in PA"),
        ("line_3b", "Line 3b: PA-source gain or (loss) from partnerships, PA S corporations or LLCs"),
        ("line_4a", "Line 4a: net income or (loss) from rents, royalties, patents and copyrights in PA"),
        ("line_4b", "Line 4b: PA-source rents, royalties, patents and copyrights from entities"),
        ("line_5", "Line 5: estate or trust income from PA sources"),
        ("dd_line_14b", "Line 7 input: PA-41 Schedule DD line 14b"),
        ("other_sheets_percent", "Line 9A: total percentages from other sheets (more than eight beneficiaries)"),
    ),
    "beneficiaries": rows(("name", "Beneficiary name"), ("percent", "Distributed/distributable income % (0 to 100)"),
                          limit=8),
}
ENTRY_CAPTIONS = {
    "schedule_n": "Schedule N Section I lines and Schedule DD line 14b",
    "beneficiaries": "Schedule N Section II: up to eight nonresident beneficiaries",
    "pa41_line_10": "PA-41 line 10 (tax before withholding), for the $1-or-less rule",
}


@sheet("PA", "PA-41", "1 interest and gambling; 2 dividends and capital gain distributions; 3 business income; 4 sale of property; 5 rents and royalties; "
       "6 estate or trust income; 8 distributions schedule dd; 11 withheld for nonresident beneficiaries; 13 estimated payments and credits; "
       "14 withheld by entities schedule nrk1; 15 other state credit; 16 other credits schedule oc; 17 pa tax withheld; 19 use tax; "
       "21 penalties and interest; 25 credit to 2026", signed="3 4 5", income_reported_by_grantor=False,
       schedule_n=None, beneficiaries=None)
def compute(l, income_reported_by_grantor, schedule_n=None, beneficiaries=None):
    require_state_package("PA")
    if income_reported_by_grantor:
        raise refuse('State PA Fiduciary', 'n/a', "PA-41: this grantor trust's income belongs on the grantor's PA-40, not on this return.", "PA-41: this grantor trust's income belongs on the grantor's PA-40, not on this return.")
    l["7"] = sum((max(ZERO, l[str(n)]) for n in range(1, 7)), ZERO)
    at_most("PA-41", l, "8", l["7"], "the income on line 7")
    l["9"] = l["7"] - l["8"]
    l["10"] = whole(l["9"] * Decimal("0.0307"))
    nested = None
    if schedule_n is not None or beneficiaries:
        if l["11"]:
            raise refuse("PA-41", "11", "PA-41 line 11 cannot be entered by hand together with Schedule N.", "Keep one: Schedule N or the entered withholding.")
        entered = schedule_n if schedule_n is not None else {}
        if not isinstance(entered, dict):
            raise refuse(SCHEDULE_N, "Section I", "Schedule N entries must be a named set of line boxes.", "Use the Schedule N boxes.")
        allowed = {"line_1", "line_2a", "line_2b_percent", "line_2d", "line_3a", "line_3b", "line_4a", "line_4b",
                   "line_5", "dd_line_14b", "other_sheets_percent"}
        unknown = sorted(set(entered) - allowed)
        if unknown:
            raise refuse(SCHEDULE_N, "Section I", f"Schedule N has no box {unknown[0]!r}.", "Use the Schedule N boxes.")
        nested = compute_schedule_n(reviewed=True, pa41_line_10=l["10"], beneficiaries=beneficiaries, **entered)
        l["11"] = nested["s4"]
    l["12"] = l["10"] + l["11"]
    l["18"] = total(l, "13", "14", "15", "16", "17")
    owed = l["12"] + l["19"]
    l["20"] = max(ZERO, owed - l["18"])
    l["22"] = max(ZERO, owed + l["21"] - l["18"])
    l["23"] = max(ZERO, l["18"] - owed - l["21"])
    at_most("PA-41", l, "25", l["23"], "the overpayment on line 23")
    l["24"] = l["23"] - l["25"]
    if nested is not None:
        return {**l, "schedule_n": nested}


def _amount(label, value, *, negative=False):
    try:
        out = whole(money(str(value).strip() if value not in (None, "") else "0"))
    except (ArithmeticError, ValueError):
        raise refuse(SCHEDULE_N, label, f"{SCHEDULE_N} {label} must be a dollar amount.", f"Enter {label} as a dollar amount.") from None
    if not negative and out < 0:
        raise refuse(SCHEDULE_N, label, f"{SCHEDULE_N} {label} cannot be negative.", f"Enter {label} as zero or a positive amount.")
    return out


def _percent(label, value):
    text = str(value).strip().rstrip("%") if value not in (None, "") else "0"
    try:
        out = Decimal(text)
    except ArithmeticError:
        raise refuse(SCHEDULE_N, label, f"{SCHEDULE_N} {label} must be a percentage from 0 to 100.", f"Enter {label} as a number from 0 to 100.") from None
    if not out.is_finite() or out < 0 or out > 100:
        raise refuse(SCHEDULE_N, label, f"{SCHEDULE_N} {label} must be a percentage from 0 to 100.", f"Enter {label} as a number from 0 to 100.")
    return out.quantize(_PCT, rounding=ROUND_HALF_UP)


def _allocate(amount, weights):
    """Split `amount` in proportion to `weights` in whole dollars; the largest remainders take the rounding dollars."""
    weights = list(weights)
    total_weight = sum(weights, ZERO)
    if not weights or total_weight <= 0:
        return [ZERO for _ in weights]
    sign = -1 if amount < 0 else 1
    pool = abs(amount)
    raw = [pool * weight / total_weight for weight in weights]
    base = [int(value) for value in raw]
    left = int(pool - sum(base))
    order = sorted(range(len(raw)), key=lambda i: (raw[i] - base[i], -i), reverse=True)
    for i in order[:left]:
        base[i] += 1
    return [Decimal(sign * n) for n in base]


def compute_schedule_n(*, line_1="0", line_2a="0", line_2b_percent="0", line_2d="0", line_3a="0", line_3b="0",
                       line_4a="0", line_4b="0", line_5="0", dd_line_14b="0", beneficiaries=None,
                       other_sheets_percent="0", pa41_line_10="0", reviewed=False):
    """PA-41 Schedule N, PA-Source Income and Nonresident Tax Withheld (2025).

    Section I: lines 1-8. `beneficiaries` is the list of nonresident beneficiaries (rows with a `percent`).
    Returns lower-case line keys: Section I 1-8, Section II rows (s2_1a, s2_1b, s2_1c ... s2_8a, s2_9a, s2_10a), Section III s1-s4 and
    Section IV r1a-r1d ... r9a-r9d.
    """
    require_state_package("PA")
    if not reviewed:
        raise refuse(SCHEDULE_N, "n/a", f"{SCHEDULE_N} input must be reviewed.", f"{SCHEDULE_N} input must be reviewed.")
    one = _amount("line 1", line_1)
    two_a = _amount("line 2a", line_2a, negative=True)
    two_b = _percent("line 2b", line_2b_percent)
    two_d = _amount("line 2d", line_2d, negative=True)
    three_a = _amount("line 3a", line_3a, negative=True)
    three_b = _amount("line 3b", line_3b, negative=True)
    four_a = _amount("line 4a", line_4a, negative=True)
    four_b = _amount("line 4b", line_4b, negative=True)
    five = _amount("line 5", line_5)
    dd = _amount("Schedule DD line 14b", dd_line_14b)
    other = _percent("other sheets percentage", other_sheets_percent)
    p10 = _amount("PA-41 line 10", pa41_line_10)

    out = {"1": one, "2a": two_a, "2b": two_b, "2c": whole(two_a * two_b / 100), "2d": two_d}
    out["2e"] = max(ZERO, out["2c"] + two_d)
    out["3a"], out["3b"] = three_a, three_b
    out["3c"] = max(ZERO, three_a + three_b)
    out["4a"], out["4b"] = four_a, four_b
    out["4c"] = max(ZERO, four_a + four_b)
    out["5"] = five
    out["6"] = one + out["2e"] + out["3c"] + out["4c"] + five
    out["7"] = max(ZERO, min(three_b, dd))
    out["8"] = max(ZERO, min(out["6"], out["7"]))

    given = [] if beneficiaries in (None, "", []) else beneficiaries
    if isinstance(given, dict):
        given = [given[key] for key in sorted(given, key=lambda k: (len(str(k)), str(k)))]
    if not isinstance(given, list) or len(given) > 8:
        raise refuse(SCHEDULE_N, "Section II", "Give at most eight nonresident beneficiary rows.", "Enter eight beneficiary rows or fewer; use line 9A for other sheets.")
    percents, names = [], []
    for index, row in enumerate(given, 1):
        if isinstance(row, dict):
            if "percent" not in row:
                raise refuse(SCHEDULE_N, f"line {index}A", f"Beneficiary row {index} has no percent.", "Enter the beneficiary's distributed/distributable income percent.")
            raw = row["percent"]
            names.append(str(row.get("name", "")).strip())
        else:
            raw = row
            names.append("")
        if str(raw).strip() in ("", "None"):
            raw = "0"
        percents.append(_percent(f"line {index}A", raw))
    total_pct = (sum(percents, ZERO) + other).quantize(_PCT, rounding=ROUND_HALF_UP)
    if total_pct > 100:
        raise refuse(SCHEDULE_N, "line 10A", f"{SCHEDULE_N} line 10A cannot be more than 100 percent.", "Total the nonresident beneficiary percentages to 100 or less.")
    out["s2_10a"] = total_pct
    if other:
        out["s2_9a"] = other

    # Section II column C: Col A x Col B for each beneficiary (not a share of a 100% pool; the rest can be resident).
    weights = [*percents, other] if other else list(percents)
    for index, (name, percent) in enumerate(zip(names, percents), 1):
        if percent == 0 and not name:
            continue
        out[f"s2_{index}a"] = percent
        out[f"s2_{index}b"] = out["8"]
        out[f"s2_{index}c"] = whole(out["8"] * percent / 100)

    # Section III: total distributed/distributable PA-source income x total percentage x 3.07%.
    s1 = out["8"]
    s2 = total_pct
    s3 = whole(s1 * s2 / 100)
    s4 = whole(s3 * _RATE)
    if s4 <= 1 and p10 == 0:
        s4 = ZERO
    out.update({"s1": s1, "s2": s2, "s3": s3, "s4": s4})

    # Section IV: allocate the withholding by each beneficiary's percentage (rows 1-8 and other sheets as 9D).
    if s4:
        allocation = _allocate(s4, weights) if weights else []
        for index, percent in enumerate(percents, 1):
            if f"s2_{index}a" not in out:
                continue
            out[f"r{index}a"] = percent
            out[f"r{index}b"] = total_pct
            out[f"r{index}c"] = s4
            out[f"r{index}d"] = allocation[index - 1]
        if other:
            out["r9a"] = other
            out["r9b"] = total_pct
            out["r9c"] = s4
            out["r9d"] = allocation[-1] if allocation else ZERO
    return out


def compute_rk1(*, line_1_income="0", line_2_credits="0", reviewed=False):
    """PA-41 Schedule RK-1 (Resident Schedule of Beneficiary Pass Through Income and Credits), whole dollars."""
    require_state_package("PA")
    if not reviewed:
        raise refuse(RK1, "n/a", f"{RK1} input must be reviewed.", f"{RK1} input must be reviewed.")
    return {"1": _amount("line 1", line_1_income, negative=True), "2": _amount("line 2", line_2_credits)}


def compute_nrk1(*, line_1_income="0", line_2_withheld="0", line_3_credits="0", reviewed=False):
    """PA-41 Schedule NRK-1 (Nonresident Schedule of Beneficiary Pass Through Income and Credits), whole dollars."""
    require_state_package("PA")
    if not reviewed:
        raise refuse(NRK1, "n/a", f"{NRK1} input must be reviewed.", f"{NRK1} input must be reviewed.")
    return {"1": _amount("line 1", line_1_income, negative=True), "2": _amount("line 2", line_2_withheld),
            "3": _amount("line 3", line_3_credits)}
