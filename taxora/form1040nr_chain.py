"""Form 1040-NR (2025) income lines 1 through 8, line 9 effectively connected income, 10, 11a, 11b.

Pinned source: f1040nr--2025.pdf (sha256 aa1c0523595ad630e097e41d42a35cbc7fa04685633a842d9ff4a7aa7b478c7a),
pages 1-2 printed text.
Printed lines: 1z = 1a + 1b + 1c + 1d + 1e + 1f + 1g + 1h (1i, 1j reserved; 1k treaty-exempt);
9 = 1z + 2b + 3b + 4b + 5b + 7a + 8, effectively connected portion only;
11a = 9 - 10; 11b = 11a.

Effectively-connected split: each of lines 2b, 3b, 4b, 5b, 7a and 8 needs an explicit ECI portion
in eci_split. The non-effectively-connected remainder is reported as non_effectively_connected and
is NOT in line 9. Wages (line 1) are treated as effectively connected by the printed line 1 heading.

Refused (no silent defaults): any treaty-exempt amount on line 1k, any nonzero reserved line 6,
missing inputs, ECI portions outside the sign-bounded range of the item, and withholding inputs
(not accepted as arguments at all). Line 3a qualified dividends are accepted but not summed.
Exact Decimal money via taxora.money.
"""
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
WAGE_FIELDS = ("w2_wages", "household_wages", "unreported_tips", "medicaid_waiver",
               "dependent_care", "adoption_benefits", "form_8919_wages", "other_earned")
ECI_FIELDS = ("taxable_interest", "ordinary_dividends", "ira_taxable", "pensions_taxable",
              "capital_gain", "schedule1_line8")  # lines 2b, 3b, 4b, 5b, 7a, 8


def _req(name, value):
    if value is None:
        raise refuse('Form 1040NR', 'n/a', f"Missing Form 1040-NR input: {name}.", f"Missing Form 1040-NR input: {name}.")
    return money(value)


def compute_income(*, w2_wages, household_wages, unreported_tips, medicaid_waiver,
                   dependent_care, adoption_benefits, form_8919_wages, other_earned,
                   treaty_exempt_1k=None, reserved_line_6, taxable_interest, ordinary_dividends,
                   ira_taxable, pensions_taxable, capital_gain, schedule1_line8,
                   adjustments_line10, eci_split, qualified_dividends_3a=None,
                   schedule_oi=None, schedule_p=None,
                   schedule_p_inputs=None) -> dict:
    # schedule_p: a form1040nr_schedule_p.schedule_p result. With schedule_p_inputs (see return_lines) its
    # lines 8, 9 and 17 reach lines 7a and 8, and capital_gain, schedule1_line8 and eci_split must tie to them.
    p_lines = None
    if schedule_p is not None:
        from taxora.form1040nr_schedule_p import return_lines
        p_lines = return_lines(schedule_p, schedule_p_inputs)
    elif schedule_p_inputs is not None:
        raise refuse('Form 1040NR', 'n/a', "schedule_p_inputs given without a Schedule P result.", "schedule_p_inputs given without a Schedule P result.")
    wages = {
        "1a": _req("line 1a W-2 wages", w2_wages),
        "1b": _req("line 1b household employee wages", household_wages),
        "1c": _req("line 1c unreported tip income", unreported_tips),
        "1d": _req("line 1d Medicaid waiver payments", medicaid_waiver),
        "1e": _req("line 1e dependent care benefits", dependent_care),
        "1f": _req("line 1f adoption benefits", adoption_benefits),
        "1g": _req("line 1g Form 8919 wages", form_8919_wages),
        "1h": _req("line 1h other earned income", other_earned),
    }
    if schedule_oi is not None:
        # The printed Form 1040-NR line 1k is the total from Schedule OI, item L, line 1(e).
        # Treaty articles are still the reviewer's job; this only keeps the two forms tied.
        if not isinstance(schedule_oi, dict) or "line_1k" not in schedule_oi:
            raise refuse('Form 1040NR', 'n/a', "schedule_oi must be a Schedule OI result with line_1k.", "schedule_oi must be a Schedule OI result with line_1k.")
        oi_total = money(str(schedule_oi["line_1k"]))
        if "L1_total" in schedule_oi and money(str(schedule_oi["L1_total"])) != oi_total:
            raise refuse('Form 1040NR', '1(e)', "Schedule OI item L total does not match its line 1(e) amount.", "Schedule OI item L total does not match its line 1(e) amount.")
        if oi_total != ZERO:
            if schedule_oi.get("L3") is True:
                raise refuse('Form 1040NR', 'n/a', "Schedule OI item L3 Yes needs the Competent Authority letter; not supported.", "Schedule OI item L3 Yes needs the Competent Authority letter; not supported.")
        if treaty_exempt_1k is not None and _req("line 1k treaty-exempt income", treaty_exempt_1k) != oi_total:
            raise refuse('Form 1040NR', '1k', "Form 1040-NR line 1k must equal Schedule OI item L, line 1(e).", "Form 1040-NR line 1k must equal Schedule OI item L, line 1(e).")
        treaty = oi_total
    else:
        treaty = _req("line 1k treaty-exempt income", treaty_exempt_1k)
        if treaty != ZERO:
            raise refuse('Form 1040NR', 'n/a', "Line 1k treaty-exempt income is refused without Schedule OI: treaty claims are not supported.", "Line 1k treaty-exempt income is refused without Schedule OI: treaty claims are not supported.")
    reserved = _req("line 6 (reserved)", reserved_line_6)
    if reserved != ZERO:
        raise refuse('Form 1040NR', 'n/a', "Line 6 is reserved on Form 1040-NR (2025); a nonzero amount is refused.", "Line 6 is reserved on Form 1040-NR (2025); a nonzero amount is refused.")
    if qualified_dividends_3a is not None:
        _req("line 3a qualified dividends", qualified_dividends_3a)  # accepted, not summed

    l1z = sum(wages.values(), ZERO)

    totals = {
        "2b": _req("line 2b taxable interest", taxable_interest),
        "3b": _req("line 3b ordinary dividends", ordinary_dividends),
        "4b": _req("line 4b IRA taxable amount", ira_taxable),
        "5b": _req("line 5b pensions taxable amount", pensions_taxable),
        "7a": _req("line 7a capital gain or loss", capital_gain),
        "8": _req("line 8 Schedule 1 additional income", schedule1_line8),
    }
    eci_by_field = {"2b": "taxable_interest", "3b": "ordinary_dividends", "4b": "ira_taxable",
                    "5b": "pensions_taxable", "7a": "capital_gain", "8": "schedule1_line8"}
    if not isinstance(eci_split, dict):
        raise refuse('Form 1040NR', 'n/a', "eci_split must be a mapping of effectively connected portions.", "eci_split must be a mapping of effectively connected portions.")
    eci = {}
    for line, field in eci_by_field.items():
        if eci_split.get(field) is None:
            raise refuse('Form 1040NR', 'n/a', f"Missing effectively connected portion for {field}.", f"Missing effectively connected portion for {field}.")
        portion = _req(f"effectively connected portion of {field}", eci_split[field])
        total = totals[line]
        low, high = min(ZERO, total), max(ZERO, total)
        if not (low <= portion <= high):
            raise refuse('Form 1040NR', 'n/a', f"Effectively connected portion of {field} is outside the item amount.", f"Effectively connected portion of {field} is outside the item amount.")
        eci[line] = portion

    if schedule_p_inputs is not None:
        if totals["7a"] != p_lines["7a"] or eci["7a"] != p_lines["7a"]:
            raise refuse('Form 1040NR', '7a', f"Form 1040-NR line 7a and its effectively connected portion must equal "
                             f"{p_lines['7a']} from Schedule P and Schedule D.", f"Form 1040-NR line 7a and its effectively connected portion must equal "
                             f"{p_lines['7a']} from Schedule P and Schedule D.")
        if totals["8"] != p_lines["8"]:
            raise refuse('Form 1040NR', '8', f"Form 1040-NR line 8 must equal {p_lines['8']} (other Schedule 1 line 10 amount "
                             "plus Schedule 1 line 4 from Schedule P).", f"Form 1040-NR line 8 must equal {p_lines['8']} (other Schedule 1 line 10 amount "
                             "plus Schedule 1 line 4 from Schedule P).")
        rest = eci["8"] - p_lines["schedule1_line4"]
        other = p_lines["other_schedule1_line10"]
        if not (min(ZERO, other) <= rest <= max(ZERO, other)):
            raise refuse('Form 1040NR', 'n/a', "Line 8 effectively connected portion must include the Schedule P ordinary amount.", "Line 8 effectively connected portion must include the Schedule P ordinary amount.")

    non_eci = sum((totals[k] - eci[k] for k in totals), ZERO)
    l9 = l1z + sum(eci.values(), ZERO)
    l10 = _req("line 10 adjustments to income", adjustments_line10)
    l11a = l9 - l10

    result = {**wages, "1k": treaty, "1z": l1z}
    result.update({f"{k}_total": v for k, v in totals.items()})
    result.update({f"{k}_eci": v for k, v in eci.items()})
    result.update({"9": l9, "10": l10, "11a": l11a, "11b": l11a,
                   "non_effectively_connected": non_eci})
    if p_lines is not None:
        result["schedule_p_lines"] = p_lines
    return result
