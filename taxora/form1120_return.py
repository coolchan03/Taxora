"""Form 1120 (2025) return set: entered data to page 1, Schedule J, L, M-1 and M-2 (calculation).

One builder ties the existing pieces together and checks them against each other (calculation only;
printing belongs to the UI and printing work):
  - page 1 lines 1a-30, Schedule C and Schedule J lines 1a-23 from `taxora/form1120_chain.py`
    (f1120--2025.pdf pages 1-3);
  - line 32 (first installment of section 1062 net tax liability, Form 1062 line 15) comes
    from the chain; line 34 estimated tax penalty, then line 35 amount owed and line 36
    overpayment, measured against lines 31, 32 and 34 together (f1120--2025 line 35: "If line 33
    is smaller than the total of lines 31, 32, and 34, enter amount owed"; line 36: "If line 33
    is larger than the total of lines 31, 32, and 34, enter amount overpaid");
  - Schedule L lines 15 and 28 are added up from the entered lines at both dates and must agree;
    item D is Schedule L line 15, column (d) (i1120 2025, "Item D. Total Assets");
  - Schedule M-1 line 10 must equal page 1 line 28. A corporation with total assets of
    $10 million or more at the end of the year must file Schedule M-3 instead of Schedule M-1
    (i1120 2025, Schedules L, M-1, and M-2); Schedule M-3 isn't built here, so that return lists
    it as an open item and takes no Schedule M-1;
  - Schedule M-2 (analysis of Schedule L line 25) starts from Schedule L line 25 at the beginning
    of the year and must end at Schedule L line 25 at the end of the year.
Schedule K question 13 is answered from the figures: "Yes" when total receipts (page 1 line 1a
plus lines 4 through 10) and total assets at the end of the year are both less than $250,000
(f1120--2025 Schedule K question 13; i1120 2025 "Schedules L, M-1, and M-2" and Item D). On
"Yes" the return may leave Schedules L, M-1 and M-2 out (all three as null) and instead give
`small_corporation` with the end-of-year total assets (item D) and the question 13 amount
(cash distributions plus the book value of property distributions). When the schedules are
given, total assets come from Schedule L line 15(d) and the question 13 amount from the
Schedule M-2 cash and property distributions.
`whole_dollars: true` follows i1120 2025 "Rounding Off to Whole Dollars": every amount on the
return is in whole dollars or every amount uses cents. Schedule J lines 1a and 11c are rounded
to the dollar (50 cents and over up), and any entered or computed amount left with cents is
refused, naming its line.
The result is a review draft, never a filed return.
"""
from decimal import Decimal

from taxora.form1120_chain import compute as compute_page1
from taxora.form1120_print import SCHEDULE_L_LINES
from taxora.money import money
from taxora.schedule_m1 import reconcile as reconcile_m1
from taxora.schedule_m2 import roll_forward as roll_m2

ZERO = Decimal("0.00")
M3_THRESHOLD = Decimal("10000000")
ROOT = {"header", "page1", "schedule_l", "schedule_m1", "schedule_m2"}
OPTIONAL = {"estimated_tax_penalty", "small_corporation", "whole_dollars"}
SMALL_LIMIT = Decimal("250000")
RECEIPT_LINES = ("1a", "4", "5", "6", "7", "8", "9", "10")
L_ENTERED = tuple(k for k, _ in SCHEDULE_L_LINES if k not in ("15", "28"))
ASSET_ADD = ("1", "2a", "3", "4", "5", "6", "7", "8", "9", "10a", "11a", "12", "13a", "14")
ASSET_LESS = ("2b", "10b", "11b", "13b")
EQUITY_ADD = ("16", "17", "18", "19", "20", "21", "22a", "22b", "23", "24", "25", "26")
EQUITY_LESS = ("27",)
L_SIGNED = {"25", "26"}  # retained earnings and equity adjustments may be negative


class ReturnError(ValueError):
    """The entered Form 1120 data doesn't make a consistent return."""


def _amount(label, value, signed=False):
    try:
        out = money(value)
    except ValueError as exc:
        raise ReturnError(f"Form 1120 {label}: {exc}") from None
    if not signed and out < ZERO:
        raise ReturnError(f"Form 1120 {label} is entered as a positive amount.")
    return out


def _schedule_l(raw):
    if type(raw) is not dict or set(raw) != {"beginning", "ending"}:
        raise ReturnError("schedule_l needs beginning and ending balances.")
    out = {}
    for period in ("beginning", "ending"):
        lines = raw[period]
        if type(lines) is not dict:
            raise ReturnError(f"Schedule L {period} must be an object of line -> amount.")
        unknown = sorted(set(lines) - set(L_ENTERED))
        if unknown:
            raise ReturnError(f"Schedule L {period}: lines 15 and 28 are added up, not entered, and "
                              f"{', '.join(unknown)} isn't an entered line.")
        values = {line: _amount(f"Schedule L line {line} ({period})", lines.get(line, "0"),
                                line in L_SIGNED) for line in L_ENTERED}
        values["15"] = sum((values[l] for l in ASSET_ADD), ZERO) - sum((values[l] for l in ASSET_LESS), ZERO)
        values["28"] = sum((values[l] for l in EQUITY_ADD), ZERO) - sum((values[l] for l in EQUITY_LESS), ZERO)
        if values["15"] != values["28"]:
            raise ReturnError(f"Schedule L {period} of year: total assets {values['15']} do not equal total "
                              f"liabilities and shareholders' equity {values['28']}.")
        out[period] = values
    return out


def build(q):
    out = _build(q)
    if q.get("whole_dollars") is True:
        _check_whole(out)
    return out


def _build(q):
    """Build a Form 1120 review set from entered data. See the module docstring for the gates."""
    if type(q) is not dict or not ROOT <= set(q) or set(q) - ROOT - OPTIONAL:
        raise ReturnError(f"The Form 1120 return input needs exactly: {', '.join(sorted(ROOT))} "
                          f"(and may give {', '.join(sorted(OPTIONAL))}).")
    head = q["header"]
    if type(head) is not dict or set(head) != {"name", "ein"} or \
            any(type(head[k]) is not str or not head[k].strip() for k in head):
        raise ReturnError("header needs the corporation's name and EIN.")
    if type(q["page1"]) is not dict:
        raise ReturnError("page1 must be an object of Form 1120 chain inputs.")
    whole = q.get("whole_dollars", False)
    if type(whole) is not bool:
        raise ReturnError("whole_dollars must be true or false.")
    page1_in = dict(q["page1"])
    if whole:
        sj = page1_in.get("schedule_j_inputs") or {}
        if type(sj) is not dict:
            raise ReturnError("Form 1120 page 1: Reviewed Schedule J inputs must be an object.")
        page1_in["schedule_j_inputs"] = dict(sj, whole_dollars=True)
    try:
        result = compute_page1(**page1_in)
    except (TypeError, ValueError) as exc:
        raise ReturnError(f"Form 1120 page 1: {exc}") from None

    penalty = _amount("line 34 estimated tax penalty", q.get("estimated_tax_penalty", "0"))
    owed_against = result["31"] + result["32"] + penalty
    paid = result["payments"]
    result = dict(result, **{"34": penalty, "35": max(owed_against - paid, ZERO),
                             "36": max(paid - owed_against, ZERO)})

    total_receipts = sum((result[line] for line in RECEIPT_LINES), ZERO)
    schedules = (q["schedule_l"], q["schedule_m1"], q["schedule_m2"])
    if all(x is None for x in schedules):
        small = q.get("small_corporation")
        if type(small) is not dict or set(small) != {"total_assets_end", "distributions"}:
            raise ReturnError("Without Schedules L, M-1 and M-2, small_corporation needs total_assets_end "
                              "and distributions (Schedule K question 13).")
        item_d = _amount("item D total assets", small["total_assets_end"])
        if not (total_receipts < SMALL_LIMIT and item_d < SMALL_LIMIT):
            raise ReturnError(f"Schedules L, M-1 and M-2 are required: total receipts ({total_receipts}) and "
                              f"total assets ({item_d}) must both be less than $250,000 to answer "
                              f"Schedule K question 13 \"Yes\".")
        return {"page1": _page1(result), "schedule_j": result["schedule_j"],
                "schedule_c": result["schedule_c"], "schedule_l": None, "schedule_m1": None,
                "schedule_m2": None, "item_d": item_d, "schedule_m3_required": False,
                "schedule_k_13": {"total_receipts": total_receipts, "total_assets_end": item_d,
                                  "answer": "Yes",
                                  "distributions": _amount("Schedule K question 13 distributions",
                                                           small["distributions"])},
                "open_items": [], "can_file": False}
    if "small_corporation" in q:
        raise ReturnError("small_corporation is only for a return that leaves Schedules L, M-1 and M-2 out.")
    if q["schedule_l"] is None or q["schedule_m2"] is None:
        raise ReturnError("Schedules L and M-2 are either both given or (with Schedule M-1, under the "
                          "Schedule K question 13 exception) all left out.")
    sched_l = _schedule_l(q["schedule_l"])
    item_d = sched_l["ending"]["15"]
    open_items = []
    m3_required = item_d >= M3_THRESHOLD
    m1_raw = q["schedule_m1"]
    if m3_required:
        if m1_raw is not None:
            raise ReturnError("Total assets are $10 million or more, so Schedule M-3 is filed instead of "
                              "Schedule M-1; leave schedule_m1 empty (null).")
        m1 = None
        open_items.append("Schedule M-3 (Form 1120) is required (total assets of $10 million or more) and "
                          "isn't built in this return path.")
    else:
        if type(m1_raw) is not dict:
            raise ReturnError("schedule_m1 must be an object of Schedule M-1 inputs.")
        try:
            m1 = reconcile_m1(**m1_raw)
        except (TypeError, ValueError) as exc:
            raise ReturnError(f"Schedule M-1: {exc}") from None
        if m1["10"] != result["28"]:
            raise ReturnError(f"Schedule M-1 line 10 ({m1['10']}) does not equal page 1 line 28 ({result['28']}).")

    if type(q["schedule_m2"]) is not dict:
        raise ReturnError("schedule_m2 must be an object of Schedule M-2 inputs.")
    try:
        m2 = roll_m2(**q["schedule_m2"])
    except (TypeError, ValueError) as exc:
        raise ReturnError(f"Schedule M-2: {exc}") from None
    if m2["1"] != sched_l["beginning"]["25"]:
        raise ReturnError(f"Schedule M-2 line 1 ({m2['1']}) does not equal Schedule L line 25 at the "
                          f"beginning of the year ({sched_l['beginning']['25']}).")
    if m2["8"] != sched_l["ending"]["25"]:
        raise ReturnError(f"Schedule M-2 line 8 ({m2['8']}) does not equal Schedule L line 25 at the "
                          f"end of the year ({sched_l['ending']['25']}).")

    small_yes = total_receipts < SMALL_LIMIT and item_d < SMALL_LIMIT
    m2_in = q["schedule_m2"]
    k13 = {"total_receipts": total_receipts, "total_assets_end": item_d,
           "answer": "Yes" if small_yes else "No",
           "distributions": (money(m2_in["cash_distributions"]) + money(m2_in["property_distributions"]))
           if small_yes else None}
    return {"page1": _page1(result),
            "schedule_j": result["schedule_j"], "schedule_c": result["schedule_c"],
            "schedule_l": sched_l, "schedule_m1": m1, "schedule_m2": m2, "item_d": item_d,
            "schedule_m3_required": m3_required, "schedule_k_13": k13, "open_items": open_items,
            "can_file": False}


def _page1(result):
    return {k: v for k, v in result.items()
            if k not in ("schedule_j", "schedule_c", "form_8993", "form_8611", "payments")}


def _check_whole(out):
    """Refuse any amount with cents on a whole-dollar return (i1120 2025 Rounding Off)."""
    parts = [("page 1", out["page1"]), ("Schedule J", out["schedule_j"]),
             ("Schedule K question 13", out["schedule_k_13"])]
    if out["schedule_l"] is not None:
        parts += [(f"Schedule L ({p})", out["schedule_l"][p]) for p in ("beginning", "ending")]
    for name in ("schedule_m1", "schedule_m2"):
        if out[name] is not None:
            parts.append((name.replace("schedule_", "Schedule ").replace("m", "M-"), out[name]))
    for label, lines in parts:
        for line, value in lines.items():
            if isinstance(value, Decimal) and value != value.to_integral_value():
                raise ReturnError(f"whole_dollars: {label} line {line} is {value}; the return must use "
                                  "whole dollars for every amount or cents for every amount.")

