"""Illinois 2025 Form IL-1040 (resident, part-year and nonresident): lines 1-41, with Schedules NR, ICR and IL-E/EITC.

Sources (pinned in data/il-2025-sources-sha256.json): il-1040.pdf (IL-1040, R-12/25) and il-1040-instr.pdf (2025 instructions).
  4 = 1 + 2 + 3; 8 = 5 + 6 + 7; 9 = 4 - 8; 10 = 10a + 10b + 10c + 10d; 11 = 9 - 10, not below zero; 12 = 4.95% of line 11.
  Line 10a (instructions Line 10 chart): $2,850 per taxpayer ($5,700 joint). A taxpayer claimed as a dependent loses the $2,850 when base
  income exceeds $2,850 (on a joint return: one claimed, base above $2,850 leaves $2,850; both claimed, base above $5,700 leaves zero).
  10b, 10c: $1,000 per 65-or-older or legally blind box. Line 10 is zero when federal AGI exceeds $500,000 (joint) or $250,000 (others).
  14 = 12 + 13; 18 = 15 + 16 + 17, not above 14; 19 = 14 - 18; 23 = 19 + 20 + 21 + 22; 24 = 23; 31 = lines 25-30; 32/33 = the difference;
  36 = 34 + 35; 37 = 32 - 36 when positive; 40 = 37 - 38; 41 = amount owed.
  Rounding (instructions "Should I round?"): under 50 cents drops, 50 and over rounds up.
  Schedule NR Step 5: 46 = Illinois base income (38 + 39 + 40 - 45, not below zero); 48 = 46 / line 9, three places,
  1.000 when 46 is larger; 50 = line 10 x 48; 51 = 46 - 50 becomes line 11; 52 = 4.95% becomes line 12.
  Schedule ICR: property tax 5% of (4a - 4e), K-12 25% of expenses over $250 up to $750, volunteer $500/$1,000, total
  limited to line 14 - line 15; property and K-12 not allowed above AGI $500,000 joint / $250,000; no property credit
  for nonresidents. Schedule IL-E/EITC: line 29 = 20% of the federal EITC (or Expanded EITC Worksheet line 23, entered)
  x line 48 (1 for residents); line 30 = 40% of line 29 with a dependent child under 12.
Refused (ValueError): a part-year or nonresident flag without Schedule NR inputs, a line 16 credit above the federal AGI limit, credits above line 14 are limited by
the form (line 18), negative amounts other than federal AGI and Schedule NR income totals, a computed and an entered amount for the same line, unknown filing status, line 38 above line 37, unreviewed input.
Schedule M, Schedule CR, Schedule NR by line and the UT worksheet are computed in state_il_schedules when filled in.
Entered, not computed: IL-E/EITC line 10d, Schedules 1299-C and 4255, payments, penalty (line 34, unless Form IL-2210 is given as il2210), donations.
Not built: those schedules and the Expanded EITC Worksheet.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora import state_il_schedules as sched
from taxora.entry_state_tables import call, record, tuples
from taxora.release_scope import require_state_package

ZERO = Decimal(0)
RATE = Decimal("0.0495")
EXEMPTION = Decimal(2850)
BOX = Decimal(1000)
STATUSES = ("single", "mfj", "mfs", "widowed", "hoh")


def _w(v):
    return v.quantize(Decimal(1), rounding=ROUND_HALF_UP)


def _a(label, v):
    m = _w(money(v))
    if m < 0:
        raise ValueError(f"Illinois IL-1040 {label} cannot be negative.")
    return m


def exemption_allowance(*, filing_status, federal_agi, base_income, claimed_as_dependent=0, age_65_boxes=0,
                        blind_boxes=0, dependents_amount="0"):
    require_state_package("IL")
    if filing_status not in STATUSES:
        raise ValueError("Illinois IL-1040 filing status must be one of " + ", ".join(STATUSES) + ".")
    people = 2 if filing_status == "mfj" else 1
    for n, label in ((claimed_as_dependent, "line C boxes"), (age_65_boxes, "line 10b boxes"), (blind_boxes, "line 10c boxes")):
        if type(n) is not int or not 0 <= n <= people:
            raise ValueError(f"Illinois IL-1040 {label} must be 0 to {people}.")
    agi, base = _w(money(federal_agi)), _w(money(base_income))
    dep = _a("line 10d", dependents_amount)
    a = EXEMPTION * people
    if claimed_as_dependent and base > EXEMPTION * claimed_as_dependent:
        a -= EXEMPTION * claimed_as_dependent
    out = {"10a": a, "10b": BOX * age_65_boxes, "10c": BOX * blind_boxes, "10d": dep}
    if agi > (500000 if filing_status == "mfj" else 250000):
        out = dict.fromkeys(out, ZERO)
    out["10"] = sum(out.values(), ZERO)
    return out


def schedule_nr(*, illinois_total_income, base_income_line_9, exemption_line_10, illinois_adjustments="0",
                illinois_additions="0", illinois_subtractions="0", reviewed=False):
    require_state_package("IL")
    if not reviewed:
        raise ValueError("Illinois Schedule NR input must be reviewed.")
    l = {"20": _w(money(illinois_total_income)), "36": _a("Schedule NR line 36", illinois_adjustments)}
    l["38"] = l["20"] - l["36"]
    l["39-40"] = _a("Schedule NR lines 39-40", illinois_additions)
    l["45"] = _a("Schedule NR line 45", illinois_subtractions)
    l["46"] = max(ZERO, l["38"] + l["39-40"] - l["45"])
    line9, line10 = _w(money(base_income_line_9)), _a("Schedule NR line 49", exemption_line_10)
    if not l["46"]:
        l["48"] = ZERO
    elif l["46"] > line9:
        l["48"] = Decimal("1.000")
    else:
        l["48"] = (l["46"] / line9).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
    l["50"] = _w(line10 * l["48"])
    l["51"] = max(ZERO, l["46"] - l["50"]) if l["46"] else ZERO
    l["52"] = _w(l["51"] * RATE)
    return l


def schedule_icr(*, filing_status, federal_agi, tax_line_14, other_state_line_15="0", property_tax="0",
                 property_business_portion="0", k12_expenses="0", volunteer_credit="0", nonresident=False,
                 reviewed=False):
    require_state_package("IL")
    if not reviewed:
        raise ValueError("Illinois Schedule ICR input must be reviewed.")
    if filing_status not in STATUSES:
        raise ValueError("Illinois IL-1040 filing status must be one of " + ", ".join(STATUSES) + ".")
    over = _w(money(federal_agi)) > (500000 if filing_status == "mfj" else 250000)
    paid = _a("Schedule ICR line 4a", property_tax)
    business = _a("Schedule ICR line 4e", property_business_portion)
    k12 = _a("Schedule ICR line 7a", k12_expenses)
    volunteer = _a("Schedule ICR line 10c", volunteer_credit)
    if business > paid:
        raise ValueError("Illinois Schedule ICR line 4e cannot exceed line 4a.")
    if volunteer not in ([0, 500, 1000] if filing_status == "mfj" else [0, 500]):
        raise ValueError("Illinois Schedule ICR line 10c is $500 per certificate holder.")
    if paid and nonresident:
        raise ValueError("Illinois Schedule ICR property tax credit is not allowed to nonresidents.")
    if over and (paid or k12):
        raise ValueError("Illinois Schedule ICR property tax and K-12 credits are not allowed above the federal AGI limit.")
    l = {"3": max(ZERO, _a("Schedule ICR line 1", tax_line_14) - _a("Schedule ICR line 2", other_state_line_15))}
    l.update({"1": _a("line 14", tax_line_14), "2": _a("line 15", other_state_line_15), "4a": paid, "4e": business,
              "4f": paid - business, "7a": k12, "7c": max(ZERO, k12 - 250), "10c": volunteer})
    l["4g"] = _w((paid - business) * Decimal("0.05"))
    l["5"] = min(l["3"], l["4g"])
    l["6"] = l["3"] - l["5"]
    l["7d"] = min(Decimal(750), _w(max(ZERO, k12 - 250) * Decimal("0.25")))
    l["8"] = min(l["6"], l["7d"])
    l["9"] = l["6"] - l["8"]
    l["11"] = min(l["9"], volunteer)
    l["12"] = l["9"] - l["11"]
    l["13"] = l["5"] + l["8"] + l["11"]
    return l


def il_eitc(*, federal_eitc, child_under_12=False, nr_decimal="1", reviewed=False):
    require_state_package("IL")
    if not reviewed:
        raise ValueError("Illinois Schedule IL-E/EITC input must be reviewed.")
    l = {"6": _a("Schedule IL-E/EITC line 6", federal_eitc)}
    l["7"] = _w(l["6"] * Decimal("0.20"))
    l["8"] = Decimal(str(nr_decimal))
    if not 0 <= l["8"] <= 1:
        raise ValueError("Illinois Schedule IL-E/EITC line 8 must be from 0 to 1.")
    l["9"] = _w(l["7"] * l["8"])
    l["11"] = l["9"] if child_under_12 else ZERO
    l["12"] = _w(l["11"] * Decimal("0.40"))
    return l


def compute_il1040(*, filing_status, federal_agi, tax_exempt_interest="0", additions="0", retirement_social_security="0",
                   il_refund="0", other_subtractions="0", claimed_as_dependent=0, age_65_boxes=0, blind_boxes=0,
                   dependents_amount="0", recapture="0", other_state_credit="0", icr_credit="0", credit_1299c="0",
                   household_employment_tax="0", use_tax=None, surcharges="0", withholding="0", estimated_payments="0",
                   pass_through_withholding="0", pte_credit="0", eitc="0", child_tax_credit="0", penalty="0",
                   donations="0", refund_requested=None, part_year_or_nonresident=False, nr=None, nr_is_nonresident=False,
                   icr=None, eitc_inputs=None, schedule_m=None, nr_lines=None, schedule_cr=None,
                   other_state_tax_paid="0", use_tax_inputs=None, il2210=None, reviewed=False):
    require_state_package("IL")
    if not reviewed:
        raise ValueError("Illinois IL-1040 input must be reviewed.")
    if nr is not None and nr_lines is not None:
        raise ValueError("Illinois IL-1040 enter Schedule NR by line or its totals, not both.")
    nested = {}
    if part_year_or_nonresident and nr is None and nr_lines is None:
        raise ValueError("Illinois IL-1040 part-year and nonresident returns need the Schedule NR inputs (nr=).")
    if nr_is_nonresident and nr is None and nr_lines is None:
        raise ValueError("Illinois IL-1040 a nonresident needs the Schedule NR inputs (nr=).")
    if use_tax_inputs is not None:
        if use_tax is not None:
            raise ValueError("Illinois IL-1040 line 21 cannot be both entered and computed.")
        nested["use_tax_worksheet"] = sched.use_tax_worksheet(filing_status=filing_status, federal_agi=federal_agi, **use_tax_inputs)
        use_tax = str(nested["use_tax_worksheet"]["total"])
    if use_tax is None:
        raise ValueError("Illinois IL-1040 line 21 use tax must be entered (enter 0 when none is owed).")
    if filing_status not in STATUSES:
        raise ValueError("Illinois IL-1040 filing status must be one of " + ", ".join(STATUSES) + ".")
    if schedule_m is not None:
        if _a("line 3", additions) or _a("line 7", other_subtractions):
            raise ValueError("Illinois IL-1040 lines 3 and 7 cannot be both entered and computed from Schedule M.")
        block = nested["schedule_m"] = sched.schedule_m(filing_status=filing_status, amounts=schedule_m)
        additions, other_subtractions = str(block["12"]), str(block["42"])
    l = {"1": _w(money(federal_agi)), "2": _a("line 2", tax_exempt_interest), "3": _a("line 3", additions)}
    l["4"] = l["1"] + l["2"] + l["3"]
    l["5"], l["6"] = _a("line 5", retirement_social_security), _a("line 6", il_refund)
    l["7"] = _a("line 7", other_subtractions)
    l["8"] = l["5"] + l["6"] + l["7"]
    l["9"] = l["4"] - l["8"]
    ex = exemption_allowance(filing_status=filing_status, federal_agi=federal_agi, base_income=str(l["9"]),
                             claimed_as_dependent=claimed_as_dependent, age_65_boxes=age_65_boxes,
                             blind_boxes=blind_boxes, dependents_amount=dependents_amount)
    l.update(ex)
    l["11"] = max(ZERO, l["9"] - l["10"])
    l["12"] = _w(l["11"] * RATE)
    decimal = Decimal(1)
    if nr is not None:
        step = schedule_nr(base_income_line_9=str(l["9"]), exemption_line_10=str(l["10"]), reviewed=True, **nr)
        l["11"], l["12"], decimal = step["51"], step["52"], step["48"]
        l["NR-48"] = decimal
    if nr_lines is not None:
        step = nested["schedule_nr"] = sched.schedule_nr_lines(
            columns=nr_lines, federal_agi=federal_agi, base_income_line_9=l["9"], exemption_line_10=l["10"])
        for line, own in (("39", "2"), ("40", "3"), ("42", "5"), ("43", "6"), ("44", "7")):
            if step[line + "_A"] and step[line + "_A"] != l[own]:
                raise ValueError(f"Illinois Schedule NR line {line} column A must equal IL-1040 line {own}.")
            step[line + "_A"] = l[own]
        l["11"], l["12"], decimal = step["51"], step["52"], step["48"]
        l["NR-48"] = decimal
    l["13"] = _a("line 13", recapture)
    l["14"] = l["12"] + l["13"]
    if schedule_cr is not None:
        if _a("line 15", other_state_credit):
            raise ValueError("Illinois IL-1040 line 15 cannot be both entered and computed from Schedule CR.")
        if nr_is_nonresident:
            raise ValueError("Illinois Schedule CR is not for a full-year nonresident.")
        nested["schedule_cr"] = sched.schedule_cr(
            columns=schedule_cr, tax_paid=other_state_tax_paid, il_tax_line_12=l["12"],
            part_year=nr is not None or nr_lines is not None, base_income_line_9=l["9"], exemption_line_10=l["10"])
        other_state_credit = str(nested["schedule_cr"]["55"])
    l["15"], l["16"] = _a("line 15", other_state_credit), _a("line 16", icr_credit)
    l["17"] = _a("line 17", credit_1299c)
    if icr is not None:
        if l["16"]:
            raise ValueError("Illinois IL-1040 line 16 cannot be both entered and computed from Schedule ICR.")
        nested["schedule_icr"] = schedule_icr(filing_status=filing_status, federal_agi=federal_agi, tax_line_14=str(l["14"]),
                                              other_state_line_15=str(l["15"]), nonresident=nr_is_nonresident,
                                              reviewed=True, **icr)
        l["16"] = nested["schedule_icr"]["13"]
    if l["16"] and l["1"] > (500000 if filing_status == "mfj" else 250000):
        raise ValueError("Illinois IL-1040 line 16 Schedule ICR credit is not allowed above the federal AGI limit.")
    l["18"] = min(l["14"], l["15"] + l["16"] + l["17"])
    l["19"] = l["14"] - l["18"]
    l["20"], l["21"], l["22"] = _a("line 20", household_employment_tax), _a("line 21", use_tax), _a("line 22", surcharges)
    l["23"] = l["19"] + l["20"] + l["21"] + l["22"]
    l["24"] = l["23"]
    for line, value in (("25", withholding), ("26", estimated_payments), ("27", pass_through_withholding),
                        ("28", pte_credit), ("29", eitc), ("30", child_tax_credit)):
        l[line] = _a(f"line {line}", value)
    if eitc_inputs is not None:
        if l["29"] or l["30"]:
            raise ValueError("Illinois IL-1040 lines 29 and 30 cannot be both entered and computed.")
        credit = nested["schedule_eitc"] = il_eitc(nr_decimal=decimal, reviewed=True, **eitc_inputs)
        l["29"], l["30"] = credit["9"], credit["12"]
    l["31"] = sum((l[str(n)] for n in range(25, 31)), ZERO)
    l["32"], l["33"] = max(ZERO, l["31"] - l["24"]), max(ZERO, l["24"] - l["31"])
    l["34"], l["35"] = _a("line 34", penalty), _a("line 35", donations)
    if il2210 is not None:
        from taxora.state_il_2210 import compute_il2210
        given = {**il2210}
        own = {"line1", "line2", "withholding", "pass_through", "household_employment_tax", "use_tax", "late_filing_lines", "line36"}
        if set(given) & own:
            raise ValueError("Illinois IL-2210 takes its tax, credits, withholding and Step 5 lines from this IL-1040.")
        if l["34"]:
            raise ValueError("Illinois IL-1040 line 34 cannot be both entered and computed from Form IL-2210.")
        form = nested["il2210"] = compute_il2210(
            line1=l["14"] + l["22"], line2=sum((l[k] for k in ("15", "16", "17", "28", "29", "30")), ZERO),
            withholding=l["25"], pass_through=l["27"], household_employment_tax=l["20"], use_tax=l["21"],
            late_filing_lines={"25": l["14"], "26": l["20"], "27": l["21"], "28": l["22"]}, **given)
        l["34"] = form["22"]
    l["36"] = l["34"] + l["35"]
    l["37"] = max(ZERO, l["32"] - l["36"])
    l["38"] = l["37"] if refund_requested is None else _a("line 38", refund_requested)
    if l["38"] > l["37"]:
        raise ValueError("Illinois IL-1040 line 38 refund cannot exceed the line 37 overpayment.")
    l["40"] = l["37"] - l["38"]
    l["41"] = l["33"] + l["36"] if l["33"] else max(ZERO, l["36"] - l["32"])
    if il2210 is not None:
        form = nested["il2210"]
        form["36"] = -l["37"] if l["37"] else l["41"]
        form["37"] = form["34"] + form["35"] + form["36"]
    l.update(nested)
    return l


_QUARTERS = record(("1", "Quarter 1"), ("2", "Quarter 2"), ("3", "Quarter 3"), ("4", "Quarter 4"))
ENTRY_TABLES = {
    "schedule_m": sched.M_TABLE, "nr_lines": sched.NR_TABLE, "schedule_cr": sched.CR_TABLE,
    "use_tax_inputs": call("taxora.state_il_schedules", "use_tax_worksheet", ("filing_status", "federal_agi")),
    "nr": call(__name__, "schedule_nr", ("base_income_line_9", "exemption_line_10")),
    "icr": call(__name__, "schedule_icr", ("filing_status", "federal_agi", "tax_line_14", "other_state_line_15", "nonresident")),
    "eitc_inputs": call(__name__, "il_eitc", ("nr_decimal",)),
    "il2210": record(
        ("prior_line1", "IL-2210 line 1B: 2024 tax and surcharges"), ("prior_line2", "Line 2B: 2024 credits"),
        ("prior_line3", "Line 3B, instead of 1B and 2B (prior joint return split)"),
        ("not_required", "Line 34a, 34b or 34d box (farmer, nursing home, not required to file last year)", "bool"),
        ("payments", "Line 20: each payment and its date", tuples(("date", "Date (YYYY-MM-DD)"), ("amount", "Amount"))),
        ("withheld", "Line 10a: tax actually withheld each quarter", _QUARTERS),
        ("pass_through_by_quarter", "Line 10b: pass-through withholding by quarter", _QUARTERS),
        ("annualized", "Step 6: annualized income", record(("line38", "Line 38: base income", _QUARTERS),
                                                          ("line41", "Line 41: exemptions", _QUARTERS),
                                                          ("line44", "Line 44: surcharges", _QUARTERS))),
        ("filed_after_extended_due_date", "Filed after the extended due date (Step 5)", "bool")),
}
ENTRY_CAPTIONS = {
    "schedule_m": "Schedule M: other additions and subtractions (lines 3 and 7)", "nr_lines": "Schedule NR: income by column",
    "schedule_cr": "Schedule CR: credit for tax paid to other states", "other_state_tax_paid": "Schedule CR line 51: tax paid to other states",
    "use_tax_inputs": "Use tax worksheet (line 21)", "use_tax": "Line 21: use tax (enter 0 when none)",
    "icr": "Schedule ICR: property tax, K-12 and volunteer credits", "eitc_inputs": "Schedule IL-E/EITC: earned income credit",
    "nr": "Schedule NR totals (when the schedule by column is not filled in)", "nr_is_nonresident": "Full-year nonresident",
}
