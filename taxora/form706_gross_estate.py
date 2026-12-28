"""Form 706 (Rev. 8-2025) gross estate Schedules A-I totals feeding Part V items 1-9.

Source (pinned, verified against data/irs-2025-pdf-sha256.json): f706sa..f706si--2025.pdf and
f706--2025.pdf Part V.
  Schedules A, C, D, H: line 2 = items; 3 = Schedule W; 4 = 2 + 3 -> Part V items 1, 3, 4, 8.
  Schedule B: same shape -> item 2.  Schedule F: 5 = items, 6 = Schedule W, 7 = 5 + 6 -> item 6.
  Schedule E: Part I line 4 = qualified joint interests (spouse only) + Schedule W line 3, line 5 =
    50% of line 4; Part II line 9 = 7 + 8 (other joint interests); line 10 = 9 + Part I line 5 -> item 5.
  Schedule G: 2 = items, 3 = Schedule W, 4 = gift tax paid within 3 years (section 2035(b)),
    5 = 2 + 3 + 4 -> item 7.  Schedule I: 3 = items, 4 = Schedule W, 5 = 3 + 4 -> item 9.
Each schedule is totaled twice, once on date-of-death values and, when the estate has elected the
alternate valuation date, again on the alternate values: the election is all-or-nothing and the
caller must supply both lists in matching order. Schedule W and attached statements are caller
inputs.

Refused (ValueError): a missing amount or Schedule W total, a negative item, alternate values
given without the election (or the election without alternate values), lists of different length,
an unreviewed input set.
Not built: item-level validation of descriptions, the alternate-valuation eligibility test (the
decrease in gross estate and estate tax, section 2032(c)), the special-use value of Schedule A-1,
and Part V item 10 (the Reg. 20.2010-2(a)(7)(ii) estimate), which stays an entered amount.
"""
from decimal import Decimal

from taxora.money import CENT, money
from decimal import ROUND_HALF_UP
from .diagnostics import refuse

ZERO = Decimal("0.00")
HALF = Decimal("0.50")


def _amt(label, value):
    if value is None:
        raise refuse('Form 706', 'n/a', f"Missing Form 706 amount: {label}; enter 0 if none.", f"Missing Form 706 amount: {label}; enter 0 if none.")
    amount = money(value if isinstance(value, str) else str(value))
    if amount < 0:
        raise refuse('Form 706', 'n/a', f"Form 706 {label} can't be negative.", f"Form 706 {label} can't be negative.")
    return amount


def _total(label, values):
    return sum((_amt(label, v) for v in values), ZERO)


def _both(label, dod, alt, elected, w_dod, w_alt, extra_dod="0", extra_alt="0"):
    """Total a schedule on date-of-death values and, if elected, alternate values."""
    if elected is not True and elected is not False:
        raise refuse('Form 706', 'n/a', "Form 706 alternate valuation election must be explicitly True or False.", "Form 706 alternate valuation election must be explicitly True or False.")
    if elected and alt is None:
        raise refuse('Form 706', 'n/a', f"Form 706 {label}: alternate valuation elected; enter alternate values.", f"Form 706 {label}: alternate valuation elected; enter alternate values.")
    if not elected and alt is not None:
        raise refuse('Form 706', 'n/a', f"Form 706 {label}: alternate values given but the election isn't made.", f"Form 706 {label}: alternate values given but the election isn't made.")
    if alt is not None and len(alt) != len(dod):
        raise refuse('Form 706', 'n/a', f"Form 706 {label}: alternate and date-of-death lists must match.", f"Form 706 {label}: alternate and date-of-death lists must match.")
    out = {"date_of_death": _total(label, dod) + _amt(f"{label} Schedule W", w_dod)
           + _amt(f"{label} extra", extra_dod)}
    if elected:
        out["alternate"] = _total(label, alt) + _amt(f"{label} Schedule W (alternate)", w_alt) \
            + _amt(f"{label} extra", extra_alt)
    return out


def schedules(*, elected, reviewed, items, schedule_w=None, gift_tax_3yr="0", gift_tax_3yr_alt="0",
              joint_spouse=None, joint_spouse_alt=None, joint_spouse_w="0", joint_spouse_w_alt="0"):
    """items: {"A": {"dod": [...], "alt": [...]|None}, ... "I": ...} for the schedules A-D, F-I and
    the Schedule E Part II list under "E". joint_spouse: Schedule E Part I (spouse) date-of-death
    values, joint_spouse_alt their alternate values."""
    if reviewed is not True:
        raise refuse('Form 706', 'n/a', "Form 706 gross estate schedules require an explicitly reviewed input set.", "Form 706 gross estate schedules require an explicitly reviewed input set.")
    schedule_w = schedule_w or {}
    w = lambda s, alt=False: schedule_w.get(s, {}).get("alt" if alt else "dod", None)
    needed = ("A", "B", "C", "D", "E", "F", "G", "H", "I")
    missing = [s for s in needed if s not in items]
    if missing:
        raise refuse('Form 706', 'n/a', f"Form 706 gross estate is missing Schedule(s) {', '.join(missing)}; "
                         "enter empty lists for none.", f"Form 706 gross estate is missing Schedule(s) {', '.join(missing)}; "
                         "enter empty lists for none.")
    if joint_spouse is None:
        raise refuse('Form 706', 'n/a', "Form 706 Schedule E Part I (spouse joint interests) must be entered; "
                         "use an empty list for none.", "Form 706 Schedule E Part I (spouse joint interests) must be entered; "
                         "use an empty list for none.")
    out = {}
    for s in needed:
        if s == "E":
            continue
        extra = ("0", "0")
        if s == "G":
            extra = (gift_tax_3yr, gift_tax_3yr_alt)
        out[s] = _both(f"Schedule {s}", items[s]["dod"], items[s].get("alt"), elected,
                       w(s) if w(s) is not None else _need(s), w(s, True) if elected else "0",
                       *extra)
    p1 = _both("Schedule E Part I", joint_spouse, joint_spouse_alt, elected, joint_spouse_w,
               joint_spouse_w_alt)
    # line 5 = line 4 x 50%, rounded half-up to the cent (taxora.money's explicit cent rule)
    p1 = {k: (v * HALF).quantize(CENT, rounding=ROUND_HALF_UP) for k, v in p1.items()}
    p2 = _both("Schedule E Part II", items["E"]["dod"], items["E"].get("alt"), elected,
               w("E") if w("E") is not None else _need("E"), w("E", True) if elected else "0")
    out["E"] = {k: p1[k] + p2[k] for k in p2}
    item = {"A": 1, "B": 2, "C": 3, "D": 4, "E": 5, "F": 6, "G": 7, "H": 8, "I": 9}
    part5 = {item[s]: out[s] for s in needed}
    return {"part5_items_1_to_9": part5,
            "date_of_death_total": sum((v["date_of_death"] for v in part5.values()), ZERO),
            "alternate_total": (sum((v["alternate"] for v in part5.values()), ZERO)
                                if elected else None)}


def _need(s):
    raise refuse('Form 706', 'n/a', f"Form 706 Schedule {s}: Schedule W total must be entered; use 0 if none.", f"Form 706 Schedule {s}: Schedule W total must be entered; use 0 if none.")
