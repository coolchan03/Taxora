"""Form 1139 (Rev. December 2025), Corporation Application for Tentative Refund: lines 1a-1c and the
Computation of Decrease in Tax, lines 11-28.

Sources (pinned): f1139--2025.pdf and i1139--2025.pdf (Rev. December 2025), "Definitions and Special
Rules", lines 1a-1c and 11-28.
  Carryback periods: a farming loss or a non-life insurance company's NOL 2 years; a net capital loss
  3 years (as a short-term capital loss, only to the extent it doesn't increase or produce an NOL); an
  unused general business credit 1 year. Losses go to the earliest year first, the rest to the next.
  "Before carryback" columns are the carryback year's amounts from the original or amended return
  (entered, and their arithmetic checked).
  After carryback: line 11 = before; line 12 adds the capital loss carried there, no more than the
  year's capital gain net income (figured without later carrybacks) less what line 12 already holds,
  nor more than line 11 less line 12 (no NOL produced); 13 = 11 - 12; line 14 adds the NOL carried
  there, limited for years beginning after 2020 to the pre-2018 NOLs plus the lesser of the post-2017
  NOLs or 80% of (taxable income without the NOL, section 199A and section 250 deductions less the
  pre-2018 NOLs) (insurance companies other than life: no 80% limit), and never more than line 13;
  15 = 13 - 14; 16 = 21% of line 15 (the corporate rate for the 2018-2024 years figured here);
  19 = 16 + 17 + 18; line 20 is the general business credit, up to the year's credit limit
  (Form 3800 Part II for a corporation: net income tax less 25% of net income tax over $25,000;
  the tentative minimum tax line is -0- for corporations) from the credits the year already had
  plus any carried back to it; 22 = 20 +
  21; 23 = 19 - 22; 26 = 23 + 24 + 25; 27 = each "after" line 26; 28 = before line 26 less line 27.
  A credit the carryback releases (line 20 after below line 20 before) is reported, since it can be
  carried back 1 year (i1139 line 20, "Released general business credits").
Entered: lines 17, 18, 21, 24 and 25 after carryback (their own forms refigure them), the year's
capital gain net income, its pre-2018 / post-2017 NOL split, section 250 deduction, other line 16 tax
and the general business credit available before the carryback.
Line 11 here is the year's taxable income before the NOL deduction (line 14 holds that deduction).
Refused: years beginning before 2018 (graduated or blended corporate rates), more years than the carryback period, a
"before" column whose arithmetic doesn't hold, a general business credit carryback to any year but
the 1st preceding.
"""
import re
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import CENT, money

ZERO = Decimal("0.00")
RATE = Decimal("0.21")
BEFORE = ("11", "12", "13", "14", "15", "16", "17", "18", "19", "20", "21", "22", "23", "24", "25", "26")
AFTER_ENTERED = ("17", "18", "21", "24", "25")
YEAR_KEYS = {"year_ended", "begins_after_2020", "before", "after", "capital_gain_net_income",
             "pre2018_nol_deduction", "section250_deduction", "line16_other", "gbc_available"}


def _amt(label, value, *, signed=False):
    if value is None:
        raise ValueError(f"Missing Form 1139 {label}; enter 0 if none.")
    amount = money(value if isinstance(value, (str, int)) else str(value))
    if amount < ZERO and not signed:
        raise ValueError(f"Form 1139 {label} can't be negative.")
    return amount


def _c(x):
    return x.quantize(CENT, rounding=ROUND_HALF_UP)


def _check_before(b, label):
    for line, expected in (("13", b["11"] - b["12"]), ("15", b["13"] - b["14"]),
                           ("19", b["16"] + b["17"] + b["18"]), ("22", b["20"] + b["21"]),
                           ("23", b["19"] - b["22"]), ("26", b["23"] + b["24"] + b["25"])):
        if b[line] != expected:
            raise ValueError(f"Form 1139 {label} before carryback: line {line} ({b[line]}) should be {expected}.")


def _credit_limit(line16, line17, line21):
    # Form 3800 Part II: line 11 net income tax; line 13 is 25% of line 11 (for corporations) over
    # $25,000; line 14 (tentative minimum tax) is -0- for corporations.
    net_income_tax = max(line16 + line17 - line21, ZERO)
    floor = _c(max(net_income_tax - Decimal("25000"), ZERO) * Decimal("0.25"))
    return max(net_income_tax - floor, ZERO)


def form1139(*, nol_carryback="0", nol_kind=None, capital_loss_carryback="0", gbc_carryback="0", years,
             reviewed):
    """nol_kind: "farming" or "insurance" when nol_carryback is given (other NOLs arising after 2020 aren't
    carried back). years: the carryback years, earliest first (columns (a)-(b), (c)-(d), (e)-(f)), each
    {"year_ended", "begins_after_2020": bool, "before": {lines 11-26}, "after": {17, 18, 21, 24, 25},
    "capital_gain_net_income", "pre2018_nol_deduction" (the part of line 14 before carryback from
    pre-2018 NOLs), "section250_deduction", "line16_other" (tax on line 16 besides the 21%, such as
    section 1291 deferred tax), "gbc_available" (general business
    credit available for the year before this carryback, its Form 3800)}."""
    if reviewed is not True:
        raise ValueError("Form 1139 requires an explicitly reviewed input set.")
    nol = _amt("line 1a", nol_carryback)
    cap = _amt("line 1b", capital_loss_carryback)
    gbc = _amt("line 1c", gbc_carryback)
    if nol and nol_kind not in ("farming", "insurance"):
        raise ValueError("Form 1139 line 1a: only a farming loss or a non-life insurance company's NOL is carried "
                         "back for 2025 (2 years); give nol_kind.")
    period = max([2 if nol else 0, 3 if cap else 0, 1 if gbc else 0])
    if not isinstance(years, list) or not years or len(years) > period:
        raise ValueError(f"Form 1139 needs 1 to {period} carryback years, earliest first.")
    if nol and not cap and len(years) > 2 or gbc and not cap and not nol and len(years) != 1:
        raise ValueError("Form 1139: an NOL goes back 2 years and a general business credit 1 year.")
    if sum(1 for x in (nol, cap, gbc) if x) > 1 and len(years) != period:
        raise ValueError("Form 1139: with more than one kind of carryback, give every year of the longest carryback "
                         "period, earliest first, so each kind lands in its own years.")
    nol_start = len(years) - 2 if cap and nol else 0
    left_nol, left_cap = nol, cap
    cols = []
    for i, y in enumerate(years):
        if type(y) is not dict or set(y) != YEAR_KEYS:
            raise ValueError("Form 1139 each carryback year needs " + ", ".join(sorted(YEAR_KEYS)) + ".")
        if type(y["begins_after_2020"]) is not bool:
            raise ValueError("Form 1139 begins_after_2020 must be true or false.")
        label = f"year ended {y['year_ended']}"
        ended = re.search(r"(\d{4})\s*$", str(y["year_ended"]))
        if not ended:
            raise ValueError("Form 1139 year_ended must end with the 4-digit year (for example 12/31/2024).")
        if int(ended.group(1)) < 2018 or (int(ended.group(1)) == 2018 and not str(y["year_ended"]).strip().startswith("12/31")):
            raise ValueError("Form 1139 carryback years before 2018 (graduated corporate rates) aren't built.")
        b = {k: _amt(f"{label} line {k}", y["before"].get(k), signed=k in ("11", "13", "15"))
             for k in BEFORE}
        _check_before(b, label)
        a_in = y["after"]
        if type(a_in) is not dict or set(a_in) != set(AFTER_ENTERED):
            raise ValueError(f"Form 1139 {label} after carryback needs lines {', '.join(AFTER_ENTERED)}.")
        a = {"11": b["11"]}
        # Line 12: the capital loss, within capital gain net income and without producing an NOL.
        cgni = _amt(f"{label} capital gain net income", y["capital_gain_net_income"])
        room = max(min(cgni - b["12"], b["11"] - b["12"]), ZERO)
        used_cap = min(left_cap, room)
        left_cap -= used_cap
        a["12"] = b["12"] + used_cap
        a["13"] = a["11"] - a["12"]
        # Line 14: the NOL, within the 80% limit for years beginning after 2020.
        pre = _amt(f"{label} pre-2018 NOL deduction", y["pre2018_nol_deduction"])
        if pre > b["14"]:
            raise ValueError(f"Form 1139 {label}: the pre-2018 NOL part can't be more than line 14.")
        post_before = b["14"] - pre
        sec250 = _amt(f"{label} section 250 deduction", y["section250_deduction"])
        # Earlier years' carryforwards come first ("after applying NOL carryforwards from earlier loss
        # years"); a capital loss carried back can lower what they may take.
        pre_after = min(pre, max(a["13"], ZERO))
        if y["begins_after_2020"] and nol_kind != "insurance":
            post_cap = _c((a["13"] + sec250 - pre_after) * Decimal("0.80"))
        else:
            post_cap = a["13"] - pre_after
        post_cap = max(min(post_cap, a["13"] - pre_after), ZERO)
        post_existing = min(post_before, post_cap)
        used_nol = min(left_nol, post_cap - post_existing) if i >= nol_start else ZERO
        left_nol -= used_nol
        a["14"] = pre_after + post_existing + used_nol
        a["15"] = a["13"] - a["14"]
        # Line 16 other: tax the instructions put on line 16 besides the 21% (e.g. section 1291 deferred
        # tax), unchanged by the carryback.
        other16 = _amt(f"{label} line 16 other tax", y["line16_other"])
        if b["16"] != _c(max(b["15"], ZERO) * RATE) + other16:
            raise ValueError(f"Form 1139 {label}: line 16 before carryback should be 21% of line 15 plus "
                             f"line16_other ({_c(max(b['15'], ZERO) * RATE) + other16}).")
        a["16"] = _c(max(a["15"], ZERO) * RATE) + other16
        for k in AFTER_ENTERED:
            a[k] = _amt(f"{label} after carryback line {k}", a_in[k])
        a["19"] = a["16"] + a["17"] + a["18"]
        limit = _credit_limit(a["16"], a["17"], a["21"])
        available = _amt(f"{label} general business credit available", y["gbc_available"])
        if b["20"] != min(available, _credit_limit(b["16"], b["17"], b["21"])):
            raise ValueError(f"Form 1139 {label}: line 20 before carryback should be the credit available within "
                             f"the year's Form 3800 limit ({min(available, _credit_limit(b['16'], b['17'], b['21']))}).")
        to_year = ZERO
        if gbc and i == len(years) - 1:
            to_year = gbc
        a["20"] = min(available + to_year, limit)
        gbc_used = max(a["20"] - min(available, limit), ZERO) if to_year else ZERO
        released = max(b["20"] - min(available, limit), ZERO)
        a["22"] = a["20"] + a["21"]
        if a["22"] > a["19"]:
            raise ValueError(f"Form 1139 {label} after carryback: credits can't be more than line 19.")
        a["23"] = a["19"] - a["22"]
        a["26"] = a["23"] + a["24"] + a["25"]
        cols.append({"year_ended": y["year_ended"], "before": b, "after": a, "27": a["26"],
                     "28": b["26"] - a["26"], "nol_used": used_nol, "capital_loss_used": used_cap,
                     "gbc_used": gbc_used, "released_gbc": released})
    return {"1a": nol, "1b": cap, "1c": gbc, "columns": cols,
            "decrease_in_tax": sum((c["28"] for c in cols), ZERO),
            "nol_left": left_nol, "capital_loss_left": left_cap,
            "gbc_left": gbc - sum((c["gbc_used"] for c in cols), ZERO)}
