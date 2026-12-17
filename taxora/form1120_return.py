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
The small-corporation exception (total receipts and assets under $250,000 with Schedule K
question 13 answered "Yes") isn't used: Schedules L, M-1 and M-2 are always required here.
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
OPTIONAL = {"estimated_tax_penalty"}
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
    try:
        result = compute_page1(**q["page1"])
    except (TypeError, ValueError) as exc:
        raise ReturnError(f"Form 1120 page 1: {exc}") from None

    penalty = _amount("line 34 estimated tax penalty", q.get("estimated_tax_penalty", "0"))
    owed_against = result["31"] + result["32"] + penalty
    paid = result["payments"]
    result = dict(result, **{"34": penalty, "35": max(owed_against - paid, ZERO),
                             "36": max(paid - owed_against, ZERO)})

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

    return {"page1": {k: v for k, v in result.items() if k not in ("schedule_j", "schedule_c", "form_8993",
                                                                    "form_8611", "payments")},
            "schedule_j": result["schedule_j"], "schedule_c": result["schedule_c"],
            "schedule_l": sched_l, "schedule_m1": m1, "schedule_m2": m2, "item_d": item_d,
            "schedule_m3_required": m3_required, "open_items": open_items,
            "can_file": False}
