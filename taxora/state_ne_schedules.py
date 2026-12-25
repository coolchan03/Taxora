"""Nebraska 2025 Form 1040N Schedules I, II and III and Form 2441N.

Sources (pinned in data/ne-2025-sources-sha256.json): f_1040N_Schs.pdf (8-418-2025), f_2441N.pdf (8-618-2025) and the 2025 Individual
Income Tax Booklet pages 23-31.
  Schedule I: 3 = 1 - 2; 13 = 3 through 12; 17 = 15 + 16; 44 = 14 and 17 through 43. Lines 20, 21 and 22 at most $10,000 each ($5,000 separate).
  Schedule II: 3 = 2 / (1040N 5 + 12 - 13), five decimals; 4 = 1 x 3; 6 = least of 1, 4, 5; all states together cannot exceed the Nebraska tax.
  Schedule III: 4 = 3 / (1040N 5 + 12 - 13), five decimals, 0 to 1; 9 = (6 - 7) x 4; the unused exemption credit reduces 29.6% of the
  federal lump-sum and early distribution tax before the ratio (lines 10a-f); 12 = 10% of the federal EIC x 4.
  Form 2441N: 11 = 6 x federal decimal x state decimal, federal AGI of $29,000 or less only; 12 = 11 x Schedule III line 4. Part III when
  dependent care benefits were received.
Refused: negative entries other than Schedule II line 2 and Schedule III lines 1 and 2, contributions over the limits, line 32 before care for a qualifying person.
Entered, not computed: which income is from Nebraska, the Conversion Chart amounts, Forms 4797N and NOL, credit for prior year care expenses.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, count, form_lines, nonneg, ratio, signed, whole
from taxora.entry_state_tables import grid
from taxora.release_scope import require_state_package
from .diagnostics import refuse

INCREASES = form_lines(
    "1 State and local interest exempt from federal tax; 2 Nebraska part of line 1; 4 Financial institution tax credit; 5 College savings recapture; "
    "6 Enable plan recapture; 7 Federal net operating loss deduction; 8 S corporation or LLC non-Nebraska loss; 9 Nebraska PTET deducted; "
    "10 Relocation incentive recapture; 11 Loss on gold or silver bullion; 12 Food donation deducted")
DECREASES = form_lines(
    "14 State income tax refund; 15 U.S. government obligations; 16 Fund dividends from U.S. obligations; 18 Railroad Retirement Board benefits; "
    "19 Special capital gains, extraordinary dividends; 20 College savings contribution; 21 Employer college savings contribution; "
    "22 Enable plan contributions; 23 S corporation and LLC non-Nebraska income; 24 Nonresident servicemember pay; "
    "25 Income earned in Indian country; 26 Claim of right repayment; 27 Nebraska NOL carryforward; 28 Agricultural revenue bond interest; "
    "29 NIFA bond interest; 30 Build America Bond interest; 31 Social security in federal AGI; 32 Military retirement; "
    "33 Dividends from corporations not subject to the IRC; 34 AmeriCorps education award; 35 Firefighter cancer benefits; "
    "36 Retired officer or firefighter health premiums; 37 Highway Bond Act interest; 38 Civil Service Retirement annuity; "
    "39 Medical debt discharged; 40 Medical Debt Relief Fund contribution; 41 National Guard income; 42 Relocation wage exclusion; "
    "43 Gain on gold or silver bullion")
OTHER_STATES = grid((("2", "Line 2: Income taxed by the other state"), ("5", "Line 5: Tax due and paid to the other state")),
                    ("a", "First state"), ("b", "Second state"), ("c", "Third state"))
NEBRASKA_INCOME = form_lines("1 Income from Nebraska sources; 2 Adjustments applied to Nebraska income")
CARE = form_lines(
    "2 Qualified expenses paid in 2025; 4 Your earned income; 5 Spouse's earned income; 14 Dependent care benefits received; "
    "15 Carried over from 2024; 16 Forfeited or carried to 2026; 18 Expenses incurred in 2025, if benefits; 23 Plan limit, if under $5,000; "
    "24 Benefits from your business; 32 Expenses not covered by benefits")
_FEDERAL_DECIMAL = ((15000, 35), (17000, 34), (19000, 33), (21000, 32), (23000, 31), (25000, 30), (27000, 29), (29000, 28))
_STATE_DECIMAL = ((22000, 100), (23000, 90), (24000, 80), (25000, 70), (26000, 60), (27000, 50), (28000, 40), (29000, 30))


def _typed(prefix, table, value, s, losses=()):
    allowed = [b.name for b in table.boxes]
    for line, v in value.items():
        if line not in allowed:
            raise refuse('State NE Schedules', 'see message', f"{prefix} has no typed line {line}; use {', '.join(allowed)}.", f"{prefix} has no typed line {line}; use {', '.join(allowed)}.")
        s[line] = signed(v) if line in losses else nonneg(prefix, "line " + line, v)


def schedule_1(prefix, increases, decreases, *, separate=False):
    require_state_package("NE")
    prefix += " Schedule I"
    s = {}
    _typed(prefix, INCREASES, increases, s)
    _typed(prefix, DECREASES, decreases, s)
    if s.get("2", ZERO) > s.get("1", ZERO):
        raise refuse('State NE Schedules', '2', f"{prefix} line 2 is the Nebraska part of line 1 and cannot be more than line 1.", f"{prefix} line 2 is the Nebraska part of line 1 and cannot be more than line 1.")
    limit = 5000 if separate else 10000
    for line in ("20", "21", "22"):
        if s.get(line, ZERO) > limit:
            raise refuse('State NE Schedules', 'see message', f"{prefix} line {line} is limited to ${limit:,}.", f"{prefix} line {line} is limited to ${limit:,}.")
    s["3"] = s.get("1", ZERO) - s.get("2", ZERO)
    s["13"] = sum((s.get(str(i), ZERO) for i in range(3, 13)), ZERO)
    s["17"] = s.get("15", ZERO) + s.get("16", ZERO)
    s["44"] = s.get("14", ZERO) + sum((s.get(str(i), ZERO) for i in range(17, 44)), ZERO)
    return s


def schedule_2(prefix, row, *, tax, total_income):
    """One state: row lines 2 and 5; `total_income` is Form 1040N lines 5 + 12 - 13."""
    require_state_package("NE")
    s = {"1": tax, "2": signed(row.get("2") or "0"), "5": nonneg(prefix, "Schedule II line 5", row.get("5") or "0")}
    s["3"] = ratio(s["2"], total_income, 5, cap=True)
    s["4"] = whole(tax * s["3"])
    s["6"] = min(s["1"], s["4"], s["5"])
    return s


def schedule_3(prefix, amounts, *, total_income, taxable_income, tax, exemption_credit, elderly="0", child_care="0", lump_sum_tax="0",
               early_tax="0", federal_eic="0", children=0):
    require_state_package("NE")
    n = lambda line, v: nonneg(prefix, "Schedule III line " + line, v)
    s = {}
    _typed(prefix + " Schedule III", NEBRASKA_INCOME, amounts, s, losses=("1", "2"))
    s["3"] = s.get("1", ZERO) - s.get("2", ZERO)
    s["4"] = ratio(s["3"], total_income, 5, cap=True)
    s["5"], s["6a"], s["6b"], s["6c"] = taxable_income, tax, n("6b", elderly), n("6c", child_care)
    s["6d"] = s["6b"] + s["6c"]
    s["6"] = max(ZERO, tax - s["6d"])
    s["7"] = exemption_credit
    s["8"] = max(ZERO, s["6"] - s["7"])
    s["9"] = whole(s["8"] * s["4"])
    s["10a"], s["10b"] = n("10a", lump_sum_tax), n("10b", early_tax)
    s["10c"] = s["10a"] + s["10b"]
    s["10d"] = whole(s["10c"] * Decimal("0.296"))
    s["10e"] = min(s["10d"], max(ZERO, s["7"] - s["6"])) if s["10d"] else ZERO
    s["10f"] = s["10d"] - s["10e"]
    s["10"] = whole(s["10f"] * s["4"])
    s["11b"] = n("11b", federal_eic)
    if s["11b"]:
        s["11a"] = Decimal(count(prefix, "Schedule III line 11a children", children, 20))
    s["11"] = whole(s["11b"] * Decimal("0.10"))
    s["12"] = whole(s["11"] * s["4"])
    return s


def form_2441n(prefix, amounts, *, federal_agi, persons, joint, separate=False, share=None):
    """Form 2441N; `share` is the Schedule III line 4 ratio of a part-year resident."""
    require_state_package("NE")
    prefix += " Form 2441N"
    if federal_agi > 29000:
        raise refuse('State NE Schedules', 'n/a', f"{prefix} is only for federal AGI of $29,000 or less.", f"{prefix} is only for federal AGI of $29,000 or less.")
    if count(prefix, "qualifying persons", persons, 20) < 1:
        raise refuse('State NE Schedules', 'n/a', f"{prefix} needs at least one qualifying person.", f"{prefix} needs at least one qualifying person.")
    s = {}
    _typed(prefix, CARE, amounts, s)
    g = lambda line: s.get(line, ZERO)
    paid, limit = s.pop("2", ZERO), Decimal(3000 if persons == 1 else 6000)
    s["4"] = g("4")
    s["5"] = g("5") if joint else s["4"]
    if g("14") or g("15"):
        s["17"] = max(ZERO, g("14") + g("15") - g("16"))
        s["18"] = g("18")
        s["19"] = min(s["17"], s["18"])
        s["20"], s["21"] = s["4"], s["5"]
        s["22"] = min(s["19"], s["20"], s["21"])
        most = Decimal(2500 if separate else 5000)
        s["23"] = min(most, g("23")) if g("23") else most
        s["24"] = g("24")
        s["25"] = s["17"] - s["24"]
        s["26"] = min(s["22"], s["23"], s["24"])
        s["27"] = max(ZERO, min(s["22"], s["23"]) - s["26"])
        s["28"] = max(ZERO, s["25"] - s["27"])
        s["29"], s["30"] = limit, s["26"] + s["27"]
        s["31"] = max(ZERO, limit - s["30"])
        s["32"] = g("32") or paid
        s["33"] = s["3"] = min(s["31"], s["32"])
    else:
        s["3"] = min(paid, limit)
    s["6"] = min(s["3"], s["4"], s["5"])
    s["7"] = federal_agi
    s["8"], s["9"] = (next(Decimal(d) for top, d in chart if federal_agi <= top) / 100 for chart in (_FEDERAL_DECIMAL, _STATE_DECIMAL))
    s["10"] = whole(s["6"] * s["8"])
    s["11"] = whole(s["10"] * s["9"])
    if share is not None:
        s["12-digits"], s["12"] = share, whole(s["11"] * share)
    return s
