"""Form 706-GS(D-1) (2025), Notification of Distribution From a Generation-Skipping Trust: Part II
line 3 columns (d) inclusion ratio and (f) tentative transfer, one notification per skip person
distributee.

Sources (pinned, data/irs-2025-pdf-sha256.json):
  f706gsd1--2025.pdf (Rev. December 2025): Part II line 3 columns (a)-(f); "Tentative transfer
    (multiply col. (e) by col. (d))"; Part III lines 4-7.
  i706gsd1--2025.pdf: "Column (d). Inclusion Ratio": the inclusion ratio is the excess of 1 over the
    applicable fraction; the numerator is the GST exemption allocated to the trust, the denominator
    is the value of the property transferred minus (federal estate or state death tax actually
    recovered from the trust plus any section 2055 or 2522 charitable deduction); "Round the
    applicable fraction to at least the nearest one-thousandth". Items with different inclusion
    ratios are separate items; distributions with a zero ratio are still reported.

Built: per item, the ratio is either entered (exactly three decimals) or figured from the applicable
fraction for a single transfer to the trust; column (f) = column (e) x column (d), half-up to the
cent. Part III answers list the attachments the form requires.

The refigured fraction after additions or later allocations (line 5) is figured by ``redetermined_ratio``
(Regs. 26.2642-4(a)(1)) from the trust's event history; a charitable lead annuity trust's ratio by
``clat_ratio`` (Regs. 26.2642-3).
Consolidated trusts: ``consolidated_ratio`` (Regs. 26.2642-4(a)(2)); enter its result as the item's inclusion_ratio.
Refused (DiagnosticError), not built: estate tax inclusion periods, the
allocation fraction for additions to pre-September 25, 1985 trusts, and distributions outside 2025.
"""
import datetime
from decimal import Decimal, ROUND_HALF_UP, localcontext

from taxora.diagnostics import refuse
from taxora.money import arithmetic_context, money

FORM = "Form 706-GS(D-1)"
ZERO = Decimal("0.00")
ONE = Decimal("1")
MILLI = Decimal("0.001")
SOURCES = {
    "f706gsd1--2025.pdf": "945f4adad8877f8d4fefc84843259f3a3e3f5ff29db5b7dbec925c1ced4cc8fa",
    "i706gsd1--2025.pdf": "cd0c19392f3e5707809523310f33a2ffe4739c00977ff23f0f9d893e56cf9f3d",
}
ATTACHMENTS = {
    "4": "Statement describing the nonexplicit trust arrangement (line 4).",
    "5": "Schedule showing the refigured inclusion ratio (line 5).",
    "6": "Statement explaining why contributions were not included (line 6).",
}


def _amount(value, line, label, *, positive=False):
    try:
        v = money(str(value))
    except ValueError:
        raise refuse(FORM, line, f"{label} is not a dollar amount with at most two cents.",
                     f"Enter {label} from the trust records.")
    if v < ZERO or (positive and v == ZERO):
        raise refuse(FORM, line, f"{label} must be {'more than zero' if positive else 'zero or more'}.",
                     f"Correct {label}.")
    return v


def inclusion_ratio_from_fraction(*, exemption_allocated, value_transferred,
                                  death_taxes_recovered="0.00", charitable_deduction="0.00"):
    """1 minus the applicable fraction (rounded to 0.001) for a trust with a single transfer."""
    num = _amount(exemption_allocated, "3(d)", "GST exemption allocated")
    value = _amount(value_transferred, "3(d)", "value of property transferred", positive=True)
    taxes = _amount(death_taxes_recovered, "3(d)", "death taxes recovered")
    charity = _amount(charitable_deduction, "3(d)", "charitable deduction")
    with localcontext(arithmetic_context()):
        den = value - taxes - charity
        if den == ZERO:  # Regs. 26.2642-1(c)(2): a zero denominator gives an inclusion ratio of zero
            return Decimal("0.000")
        if den < ZERO:
            raise refuse(FORM, "3(d)", "The applicable fraction denominator is less than zero.",
                         "Check the transfer value, death taxes and charitable deduction.")
        if num > den:
            raise refuse(FORM, "3(d)", "GST exemption allocated is more than the denominator.",
                         "Enter only the exemption that applies to this trust.")
        return (ONE - (num / den).quantize(MILLI, rounding=ROUND_HALF_UP)).quantize(MILLI)


def redetermined_ratio(*, initial, events):
    """Regs. 26.2642-4(a) and (a)(1) (eCFR): after each addition or allocation the applicable fraction is
    (GST exemption allocated now + the nontax portion: the trust value just before x the fraction then in
    effect) / (the trust value just after; for an addition only, reduced as in 26.2642-1(c) for death taxes
    recovered and the charitable deduction on the property added), each rounded to the nearest one-thousandth (26.2642-1(a)). initial: the
    inclusion_ratio_from_fraction arguments of the first transfer; events: [{"value_before",
    "exemption_allocated", "value_after", "death_taxes_recovered", "charitable_deduction"}] in order."""
    if type(initial) is not dict or not set(initial) <= {"exemption_allocated", "value_transferred",
                                                          "death_taxes_recovered", "charitable_deduction"}:
        raise refuse(FORM, "5", "initial needs the first transfer's exemption_allocated and value_transferred.",
                     "Give the first transfer's figures.")
    fraction = ONE - inclusion_ratio_from_fraction(**initial)
    if type(events) is not list or not events:
        raise refuse(FORM, "5", "A refigured fraction needs at least one later addition or allocation.",
                     "List each addition or allocation after the first transfer.")
    steps = []
    for n, ev in enumerate(events, 1):
        keys = {"value_before", "exemption_allocated", "value_after", "death_taxes_recovered", "charitable_deduction"}
        if type(ev) is not dict or set(ev) != keys:
            raise refuse(FORM, "5", f"Event {n} needs " + ", ".join(sorted(keys)) + ".",
                         "Give each event's values from the trust records.")
        before = _amount(ev["value_before"], "5", f"event {n} value just before")
        allocated = _amount(ev["exemption_allocated"], "5", f"event {n} exemption allocated")
        after = _amount(ev["value_after"], "5", f"event {n} value just after", positive=True)
        reductions = _amount(ev["death_taxes_recovered"], "5", f"event {n} death taxes recovered") \
            + _amount(ev["charitable_deduction"], "5", f"event {n} charitable deduction")
        # 26.2642-4(a)(1) applies the 26.2642-1(c) reductions to an addition only, and they belong to the
        # property added, so they can't be more than the addition.
        if reductions > max(after - before, ZERO):
            raise refuse(FORM, "5", f"Event {n}: death taxes and the charitable deduction are more than the property added.",
                         "Enter them only for an addition, and only for the property added.")
        den = after - reductions
        with localcontext(arithmetic_context()):
            nontax = before * fraction
            fraction = ONE if den == ZERO else \
                min(ONE, ((allocated + nontax) / den).quantize(MILLI, rounding=ROUND_HALF_UP))
        steps.append({"nontax_portion": nontax.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
                      "applicable_fraction": fraction, "inclusion_ratio": (ONE - fraction).quantize(MILLI)})
    return (ONE - fraction).quantize(MILLI), steps


def consolidated_ratio(*, trusts, value_after):
    """Regs. 26.2642-4(a)(2): consolidated trusts of one transferor get one applicable fraction, the sum of
    each trust's nontax portion just before (value x its applicable fraction) over the value just after."""
    if type(trusts) is not list or len(trusts) < 2:
        raise refuse(FORM, "5", "A consolidation needs at least two trusts.", "List each trust consolidated.")
    total = ZERO
    for n, t in enumerate(trusts, 1):
        if type(t) is not dict or set(t) != {"value", "inclusion_ratio"}:
            raise refuse(FORM, "5", f"Trust {n} needs value and inclusion_ratio.", "Give each trust's value and ratio.")
        with localcontext(arithmetic_context()):
            total += _amount(t["value"], "5", f"trust {n} value") * (ONE - entered_ratio(t["inclusion_ratio"]))
    after = _amount(value_after, "5", "value after the consolidation", positive=True)
    with localcontext(arithmetic_context()):
        fraction = min(ONE, (total / after).quantize(MILLI, rounding=ROUND_HALF_UP))
    return (ONE - fraction).quantize(MILLI)


def clat_ratio(*, exemption_allocated, rate, years, value_after_lead):
    """Charitable lead annuity trust (Regs. 26.2642-3, eCFR): the numerator is the adjusted GST exemption,
    the exemption allocated grown at the rate used for the charitable deduction, compounded annually, for
    the actual lead period (whole years here); the denominator is the trust value right after the lead
    annuity ends. A numerator above the denominator gives an inclusion ratio of zero (the regulation's
    example)."""
    allocated = _amount(exemption_allocated, "3(d)", "GST exemption allocated to the CLAT")
    value = _amount(value_after_lead, "3(d)", "trust value after the lead annuity", positive=True)
    try:
        r = Decimal(str(rate))
    except Exception:
        r = Decimal("NaN")
    if not r.is_finite() or not ZERO <= r < ONE:
        raise refuse(FORM, "3(d)", "The charitable deduction rate must be a decimal such as 0.052.",
                     "Enter the section 7520 rate used for the charitable deduction.")
    if type(years) is not int or not 1 <= years <= 99:
        raise refuse(FORM, "3(d)", "The lead period must be a whole number of years here.",
                     "Enter the actual lead period in whole years; a part year isn't built.")
    with localcontext(arithmetic_context()):
        adjusted = (allocated * (ONE + r) ** years).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        fraction = min(ONE, (adjusted / value).quantize(MILLI, rounding=ROUND_HALF_UP))
    return (ONE - fraction).quantize(MILLI), adjusted


def entered_ratio(text, form=FORM, line="3(d)"):
    try:
        value = Decimal(str(text))
    except Exception:
        value = None
    if value is None or not value.is_finite() or value < 0 or value > ONE \
            or value.as_tuple().exponent != -3:
        raise refuse(form, line, "Inclusion ratio must be 0 through 1 with exactly three decimals.",
                     "Enter the ratio as on the trustee records, for example 0.250.")
    return value


def _distribution_date(text):
    try:
        d = datetime.date.fromisoformat(str(text))
    except ValueError:
        raise refuse(FORM, "3(c)", "Date of distribution must be YYYY-MM-DD.", "Enter the date.")
    if d.year != 2025:
        raise refuse(FORM, "3(c)", "Only 2025 calendar year distributions are built.",
                     "Use the Taxora version for that year.")
    return d


def notification(*, items, reviewed, nonexplicit_trust=False, contributed_since_last=False,
                 contributions_not_included=False, deemed_allocation=False):
    """items: list of {"description", "date", "value", and "inclusion_ratio" or "fraction"}.

    "fraction" is a dict of inclusion_ratio_from_fraction keyword arguments.
    """
    if reviewed is not True:
        raise refuse(FORM, "3", "Inputs are not reviewed.", "Review the trust records and set reviewed.")
    if not items:
        raise refuse(FORM, "3", "No distribution was entered.", "Enter at least one distribution.")
    rows = []
    with localcontext(arithmetic_context()):
        for number, item in enumerate(items, start=1):
            if not str(item.get("description") or "").strip():
                raise refuse(FORM, "3(b)", "Description of property is blank.", "Describe the property.")
            if sum(k in item for k in ("inclusion_ratio", "fraction", "redetermined", "clat")) != 1:
                raise refuse(FORM, "3(d)", "Give exactly one of inclusion_ratio, fraction, redetermined or clat.",
                             "Enter the ratio or the applicable fraction figures.")
            wanted = {"fraction": {"exemption_allocated", "value_transferred", "death_taxes_recovered",
                                   "charitable_deduction"},
                      "redetermined": {"initial", "events"},
                      "clat": {"exemption_allocated", "rate", "years", "value_after_lead"}}
            for key, names in wanted.items():
                if key in item and (type(item[key]) is not dict or not set(item[key]) <= names
                                    or (key != "fraction" and set(item[key]) != names)):
                    raise refuse(FORM, "3(d)", f"{key} needs " + ", ".join(sorted(names)) + ".",
                                 "Give the figures from the trust records.")
            if "clat" in item:
                if contributed_since_last:
                    raise refuse(FORM, "5", "A lead annuity trust with later contributions is not built.",
                                 "Enter the refigured inclusion_ratio and attach the schedule.")
                ratio, _ = clat_ratio(**item["clat"])
            elif "redetermined" in item:
                ratio, steps = redetermined_ratio(**item["redetermined"])
                added = any(_amount(ev["value_after"], "5", "value just after")
                            > _amount(ev["value_before"], "5", "value just before")
                            for ev in item["redetermined"]["events"])
                if added and not contributed_since_last:
                    raise refuse(FORM, "5", "Property was added, so line 5 must be answered Yes.",
                                 "Answer line 5 Yes and attach the refigured schedule.")
            elif "fraction" in item:
                if contributed_since_last:
                    raise refuse(FORM, "5", "The refigured fraction after a contribution is not built.",
                                 "Enter the refigured inclusion_ratio and attach the schedule.")
                ratio = inclusion_ratio_from_fraction(**item["fraction"])
            else:
                ratio = entered_ratio(item["inclusion_ratio"])
            value = _amount(item.get("value"), "3(e)", "value of the distribution")
            rows.append({"a": number, "b": item["description"],
                         "c": _distribution_date(item.get("date")), "d": ratio, "e": value,
                         "f": (value * ratio).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)})
    answers = {"4": bool(nonexplicit_trust), "5": bool(contributed_since_last),
               "6": bool(contributions_not_included), "7": bool(deemed_allocation)}
    return {"items": rows,
            "total_value": sum((r["e"] for r in rows), ZERO),
            "total_tentative_transfer": sum((r["f"] for r in rows), ZERO),
            "answers": answers,
            "attachments": [ATTACHMENTS[k] for k in ATTACHMENTS if answers[k]],
            "sources": dict(SOURCES)}
