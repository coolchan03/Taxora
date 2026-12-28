"""Georgia 2025 Form 600 (corporation): Schedules 1, 2, 3, 4, 5, 6/7, 8 and 9.

Sources (pinned in data/ga-2025-sources-sha256.json): 2025-600.pdf (printed 2025 Form 600, Rev. 07/31/25) pages 1-4 and it611.pdf
(2025 IT-611 booklet, "Computation of Income Tax", "Net Operating Losses" and the Schedule 9 example).
  Schedule 4 line 9 = lines 1-4 and 6-8 (5 reserved). Schedule 5 line 5 = lines 1-4.
  Schedule 1: 3 = 1 + 2; 5 = 3 - 4; 7 = 5 - 6, or Schedule 7 line 9 when apportioned; 9 = 7 - 8; 10 = 5.19% of 9 (not below zero).
  Schedule 7: 1 = Sch. 1 line 5; 3 = 1 - 2; 5 = 3 x ratio; 7 = 5 + 6; 9 = 7 - 8. The ratio is Schedule 6 A/B to six decimals.
  Schedule 9: losses of years beginning before 2018 apply first, up to current income; later losses apply to the remainder but not above
    80% of current income; next-year carryover = available - applied + a current-year loss.
  Schedule 2: 4 = 1 + 2 + 3; 6 = 4 x line 5 (100% unless foreign); 7 from the net worth tax table (state_ga_net_worth_tax).
  Schedule 3: 1A = Sch. 1 line 10, 1B = Sch. 2 line 7; 6 = 1 - (2 + 3 + 4 + 5), 7 the overpayment; Schedule 10 credits (line 3) only
    against income tax. 11 = 6 + 8 + 9 + 10; 12 = 7 - 8 - 9 - 10.
Readings: whole dollars rounded half away from zero; column C is the sum of columns A and B.
Refused (ValueError): cents or non-numeric amounts, unreviewed input, Schedule 4 line 5 (reserved), farm or insurance company losses,
line 8 above a positive line 7, Schedule 3 line 3 above line 1A, a balance due in one Schedule 3 column with an overpayment in the other.
Entered, not computed: Schedule 4 and 5 items, Schedule 1 line 8, Schedule 7 lines 2 and 6, payments, credits, interest and penalties.
Not built: consolidated returns (Schedule 12), Schedules 10, 10B, 11, short-period net worth proration (see state_ga_net_worth_tax).
"""
import re
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import form_lines
from taxora.entry_state_tables import record
from taxora.release_scope import require_state_package
from taxora.state_ga_net_worth_tax import tax_per_scale
from .diagnostics import refuse

RATE = Decimal("0.0519")
ZERO = Decimal(0)
_WHOLE = re.compile(r"-?\d+")
SCHEDULE4 = ("1", "2", "3", "4", "6", "7", "8")
SCHEDULE5 = ("1", "2", "3", "4")
RATIO = record(("property_georgia", "Line 1: property in Georgia"), ("property_everywhere", "Line 1: property everywhere"),
               ("receipts_georgia", "Line 2: gross receipts in Georgia"), ("receipts_everywhere", "Line 2: gross receipts everywhere"))
ENTRY_TABLES = {
    "schedule4": form_lines("1 Municipal bond interest of other states; 2 Income taxes of other jurisdictions; 3 Expense of tax-exempt income; 4 Net"
                            " operating loss on the federal return; 6 Intangible expenses and related interest; 7 Captive REIT expenses; 8 Other"),
    "schedule5": form_lines("1 Interest on United States obligations; 2 Exception to intangible expenses; 3 Exception to captive REIT expenses; 4 Other"),
    "schedule8": RATIO}


def _whole(label, value):
    if isinstance(value, bool) or not isinstance(value, (int, str)) or not _WHOLE.fullmatch(str(value)):
        raise refuse('State GA Form600', 'n/a', f"Georgia Form 600 {label} must be a whole-dollar amount (an integer or digit string).", f"Georgia Form 600 {label} must be a whole-dollar amount (an integer or digit string).")
    return Decimal(str(value))


def _pos(label, value):
    v = _whole(label, value)
    if v < 0:
        raise refuse('State GA Form600', 'n/a', f"Georgia Form 600 {label} cannot be negative.", f"Georgia Form 600 {label} cannot be negative.")
    return v


def _r(v):
    return v.quantize(Decimal(1), rounding=ROUND_HALF_UP)


def _lines(label, entered, allowed):
    unknown = sorted(set(entered or {}) - set(allowed))
    if unknown:
        raise refuse('State GA Form600', 'see message', f"Georgia Form 600 {label} has no enterable line {', '.join(unknown)}.", f"Georgia Form 600 {label} has no enterable line {', '.join(unknown)}.")
    return {k: _whole(f"{label} line {k}", (entered or {}).get(k, 0)) for k in allowed}


def _ratio(label, within, everywhere):
    a, b = _pos(f"{label} within Georgia", within), _pos(f"{label} everywhere", everywhere)
    if b == 0 or a > b:
        raise refuse('State GA Form600', 'n/a', f"Georgia Form 600 {label} needs a nonzero everywhere total not below the Georgia amount.", f"Georgia Form 600 {label} needs a nonzero everywhere total not below the Georgia amount.")
    return (a / b).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)


def _net_worth(capital_stock, paid_in_surplus, retained_earnings, foreign, property_receipts):
    """The net worth tax lines and, for a foreign corporation, its ratio schedule."""
    s = {"1": _pos("net worth line 1", capital_stock), "2": _pos("net worth line 2", paid_in_surplus), "3": _whole("net worth line 3", retained_earnings)}
    s["4"], r = s["1"] + s["2"] + s["3"], {}
    if foreign:
        keys = {"property_georgia", "property_everywhere", "receipts_georgia", "receipts_everywhere"}
        if set(property_receipts or {}) != keys:
            raise refuse('State GA Form600', 'n/a', "Georgia Form 600 Schedule 8 needs property and gross receipts, Georgia and everywhere.", "Georgia Form 600 Schedule 8 needs property and gross receipts, Georgia and everywhere.")
        e = {k: _pos(f"Schedule 8 {k}", v) for k, v in property_receipts.items()}
        r = {"1a": e["property_georgia"], "1b": e["property_everywhere"], "2a": e["receipts_georgia"], "2b": e["receipts_everywhere"]}
        r["3a"], r["3b"] = r["1a"] + r["2a"], r["1b"] + r["2b"]
        s["5"] = r["4"] = _ratio("Schedule 8", int(r["3a"]), int(r["3b"]))
    else:
        if property_receipts:
            raise refuse('State GA Form600', 'n/a', "Georgia Form 600 Schedule 8 is for foreign corporations only.", "Georgia Form 600 Schedule 8 is for foreign corporations only.")
        s["5"] = Decimal(1)
    s["6"] = _r(s["4"] * s["5"])
    s["7"] = tax_per_scale(int(s["6"]))
    return s, r


def _tax_due(income_tax, net_worth_tax, paid_a, paid_b, credits, withheld_a, withheld_b, refundable_a, refundable_b, interest, estimated, other, credited):
    """The tax due schedule: columns a (income tax), b (net worth tax) and c (total); 12credit is the amount kept for 2026, 12 the refund."""
    a = {"1": income_tax, "2": _pos("line 2, income tax", paid_a), "3": _pos("credits", credits), "4": _pos("line 4, income tax", withheld_a),
         "5": _pos("line 5, income tax", refundable_a)}
    b = {"1": net_worth_tax, "2": _pos("line 2, net worth tax", paid_b), "3": ZERO, "4": _pos("line 4, net worth tax", withheld_b),
         "5": _pos("line 5, net worth tax", refundable_b)}
    if a["3"] > a["1"]:
        raise refuse('State GA Form600', '3', "Georgia Form 600 Schedule 3 line 3 credits cannot exceed the line 1A income tax.", "Georgia Form 600 Schedule 3 line 3 credits cannot exceed the line 1A income tax.")
    for col in (a, b):
        net = col["1"] - col["2"] - col["3"] - col["4"] - col["5"]
        col["6"], col["7"] = max(ZERO, net), max(ZERO, -net)
    c = {k: a[k] + b[k] for k in a}
    if c["6"] and c["7"]:
        raise refuse('State GA Form600', 'n/a', "Georgia Form 600 Schedule 3 has a balance due in one column and an overpayment in the other; "
                         "move the payment to the other column.", "Georgia Form 600 Schedule 3 has a balance due in one column and an overpayment in the other; "
                         "move the payment to the other column.")
    out = {f"{k}{name}": v for name, col in (("a", a), ("b", b), ("c", c)) for k, v in col.items()}
    out.update({"8c": _pos("line 8", interest), "9c": _pos("line 9", estimated), "10c": _pos("line 10", other)})
    net = c["6"] - c["7"] + out["8c"] + out["9c"] + out["10c"]
    out["11"], out["12credit"] = max(ZERO, net), _pos("line 12 credit", credited)
    out["12"] = max(ZERO, -net) - out["12credit"]
    if out["12"] < 0:
        raise refuse('State GA Form600', '12', "Georgia Form 600 line 12: the amount credited to 2026 cannot be more than the overpayment.", "Georgia Form 600 line 12: the amount credited to 2026 cannot be more than the overpayment.")
    return out


def nol_schedule9(*, current_income, pre_2018_available=0, post_2017_available=0, farm_or_insurance_loss=False, reviewed=False):
    require_state_package("GA")
    if not reviewed:
        raise refuse('State GA Form600', 'n/a', "Georgia Form 600 Schedule 9 input must be reviewed.", "Georgia Form 600 Schedule 9 input must be reviewed.")
    if farm_or_insurance_loss:
        raise refuse('State GA Form600', 'n/a', "Georgia Form 600 Schedule 9 farm and insurance company losses are not supported.", "Georgia Form 600 Schedule 9 farm and insurance company losses are not supported.")
    income = _whole("Schedule 9 line 2", current_income)
    pre = _pos("Schedule 9 pre-2018 loss", pre_2018_available)
    post = _pos("Schedule 9 post-2017 loss", post_2017_available)
    base = max(ZERO, income)
    l3 = min(pre, base)
    l4 = min(post, _r(base * Decimal("0.8")), base - l3)
    return {"1": pre + post, "2": income, "3": l3, "4": l4, "5": l3 + l4,
            "6": pre + post - l3 - l4 + max(ZERO, -income)}


def compute_600(*, federal_taxable_income, schedule4=None, schedule5=None, pre_2018_nol=0, post_2017_nol=0,
                farm_or_insurance_loss=False, gross_receipts_georgia=None, gross_receipts_everywhere=None,
                allocated_everywhere=0, allocated_to_georgia=0, passive_capital_loss_deduction=0,
                capital_stock=0, paid_in_surplus=0, retained_earnings=0, foreign_corporation=False,
                schedule8=None, payments_income=0, payments_net_worth=0, schedule10_credits=0, withholding_income=0,
                withholding_net_worth=0, refundable_credits_income=0, refundable_credits_net_worth=0,
                interest_due=0, estimated_penalty=0, other_penalty=0, credit_to_2026=0, consolidated=False, reviewed=False):
    require_state_package("GA")
    if not reviewed:
        raise refuse('State GA Form600', 'n/a', "Georgia Form 600 input must be reviewed.", "Georgia Form 600 input must be reviewed.")
    if consolidated:
        raise refuse('State GA Form600', 'n/a', "Georgia Form 600 consolidated returns (Schedule 12) are not supported.", "Georgia Form 600 consolidated returns (Schedule 12) are not supported.")
    s4 = _lines("Schedule 4", schedule4, SCHEDULE4)
    s4["9"] = sum(s4.values(), ZERO)
    s5 = _lines("Schedule 5", schedule5, SCHEDULE5)
    s5["5"] = sum(s5.values(), ZERO)
    s1 = {"1": _whole("Schedule 1 line 1", federal_taxable_income), "2": s4["9"], "4": s5["5"]}
    s1["3"] = s1["1"] + s1["2"]
    s1["5"] = s1["3"] - s1["4"]
    apportioned = gross_receipts_georgia is not None or gross_receipts_everywhere is not None
    s7 = None
    if apportioned:
        if gross_receipts_georgia is None or gross_receipts_everywhere is None:
            raise refuse('State GA Form600', 'n/a', "Georgia Form 600 Schedule 6 needs both the Georgia and everywhere gross receipts.", "Georgia Form 600 Schedule 6 needs both the Georgia and everywhere gross receipts.")
        ratio = _ratio("Schedule 6", gross_receipts_georgia, gross_receipts_everywhere)
        s7 = {"1": s1["5"], "2": _whole("Schedule 7 line 2", allocated_everywhere), "4": ratio,
              "6": _whole("Schedule 7 line 6", allocated_to_georgia)}
        s7["3"] = s7["1"] - s7["2"]
        s7["5"] = _r(s7["3"] * ratio)
        s7["7"] = s7["5"] + s7["6"]
        nol_base = s7["7"]
    else:
        if _whole("Schedule 7 line 2", allocated_everywhere) or _whole("Schedule 7 line 6", allocated_to_georgia):
            raise refuse('State GA Form600', 'n/a', "Georgia Form 600 Schedule 7 allocations need the Schedule 6 gross receipts.", "Georgia Form 600 Schedule 7 allocations need the Schedule 6 gross receipts.")
        nol_base = s1["5"]
    s9 = nol_schedule9(current_income=int(nol_base), pre_2018_available=pre_2018_nol, post_2017_available=post_2017_nol,
                       farm_or_insurance_loss=farm_or_insurance_loss, reviewed=True)
    if s7 is None:
        s1["6"] = s9["5"]
        s1["7"] = s1["5"] - s1["6"]
    else:
        s7["8"] = s9["5"]
        s7["9"] = s7["7"] - s7["8"]
        s1["6"] = ZERO
        s1["7"] = s7["9"]
    s1["8"] = _pos("Schedule 1 line 8", passive_capital_loss_deduction)
    if s1["8"] > max(ZERO, s1["7"]):
        raise refuse('State GA Form600', '8', "Georgia Form 600 Schedule 1 line 8 cannot exceed a positive line 7.", "Georgia Form 600 Schedule 1 line 8 cannot exceed a positive line 7.")
    s1["9"] = s1["7"] - s1["8"]
    s1["10"] = _r(max(ZERO, s1["9"]) * RATE)

    s2, s8 = _net_worth(capital_stock, paid_in_surplus, retained_earnings, foreign_corporation, schedule8)
    s3 = _tax_due(s1["10"], s2["7"], payments_income, payments_net_worth, schedule10_credits, withholding_income, withholding_net_worth,
                  refundable_credits_income, refundable_credits_net_worth, interest_due, estimated_penalty, other_penalty, credit_to_2026)
    s6 = {"1a": _pos("Schedule 6 within Georgia", gross_receipts_georgia), "1b": _pos("Schedule 6 everywhere", gross_receipts_everywhere),
          "2": s7["4"]} if s7 else {}
    parts = {"s1": s1, "s2": s2, "s3": s3, "s4": s4, "s5": s5, "s6": s6, "s7": s7 or {}, "s8": s8, "s9": s9}
    return {f"{schedule}_{line}": v for schedule, lines in parts.items() for line, v in lines.items()}
