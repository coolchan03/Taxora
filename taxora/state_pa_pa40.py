"""Pennsylvania 2025 Form PA-40 (resident, part-year resident and nonresident): lines 1a-36, with Schedule SP.

Sources (pinned in data/pa-2025-sources-sha256.json): 2025_pa-40.pdf (PA-40 MOD 04-25) and 2025_pa-40in.pdf (2025 booklet), "Losses on lines
4, 5 and 6 only", the spouse netting rules and lines 9-12.
  Each spouse nets their own income within a class (jointly owned items already split). A class line adds the positive spouse amounts and drops the
  other spouse's loss; only when neither is positive does it add the losses. Line 1c = 1a - 1b per spouse. Line 9 adds positive class amounts only
  (no loss offsets another class). Line 11 = 9 - 10; line 12 = 3.07% of line 11; 18 = 14 + 15 + 16 + 17; 24 = 13 + 18 + 21 + 22 + 23;
  26 = 12 + 25 - 24 when positive; 28 = 12 + 25 + 27 - 24 when positive; 29 = 24 - 12 - 25 - 27 when positive; lines 30-36 must total line 29.
  Whole dollars: under $0.50 drops, $0.50 or more rounds up.
  Part-year residents and nonresidents (booklet "Instructions for Nonresidents and Part-Year Residents") use the same
  lines; the entered class amounts must already be only PA-taxable amounts, and the caller confirms that.
  Schedule SP (booklet "Tax Forgiveness"): 100% up to $6,500 eligibility income ($13,000 married) plus $9,500 per
  dependent child, then 10 points less for each $250 above, nothing above $2,250 over; line 16 = (line 12 - line 22) x
  that decimal. Nonresidents and part-year residents enter eligibility income from everywhere for the whole year.
Refused (ValueError): an unknown residency, a part-year or nonresident return without the PA-source confirmation, line
17 except for a nonresident, a resident credit for a nonresident, Schedule SP for a claimed dependent or more than nine
dependent children, SP eligibility income below line 9, both an entered and a computed SP credit, losses in classes 1c, 2, 3, 7 or 8, line 1b above line 1a, line 10 above
line 9, line 25 not entered, lines 30-36 not equal to line 29, a second spouse on a non-joint return, unreviewed input.
Entered, not computed: every class amount (PA rules differ from federal), Schedule O deductions, Schedule SP eligibility lines and a credit not computed here, credits, use tax, penalties.
Not built here: Schedule DC and the SP dependent-child exception. Schedules A, B, C, C-1, D, E, G-L, J, NRH, O, OC, SP, T and UE are in state_pa_schedules.py.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

ZERO = Decimal(0)
RATE = Decimal("0.0307")
CLASSES = ("1a", "1b", "2", "3", "4", "5", "6", "7", "8")
SIGNED = ("4", "5", "6")


def _w(v):
    return v.quantize(Decimal(1), rounding=ROUND_HALF_UP)


def _m(v):
    return _w(money(v))


def _a(label, v):
    m = _m(v)
    if m < 0:
        raise refuse('State PA Pa40', 'n/a', f"Pennsylvania PA-40 {label} cannot be negative.", f"Pennsylvania PA-40 {label} cannot be negative.")
    return m


RESIDENCY = ("resident", "part_year", "nonresident")


def schedule_sp(*, eligibility_income, tax_line_12, resident_credit_line_22="0", married=False, dependent_children=0,
                claimed_as_dependent=False, reviewed=False):
    require_state_package("PA")
    if not reviewed:
        raise refuse('State PA Pa40', 'n/a', "Pennsylvania Schedule SP input must be reviewed.", "Pennsylvania Schedule SP input must be reviewed.")
    if claimed_as_dependent:
        raise refuse('State PA Pa40', 'n/a', "Pennsylvania Schedule SP is not allowed to a dependent on another person's federal return "
                         "(the dependent-child exception is not built).", "Pennsylvania Schedule SP is not allowed to a dependent on another person's federal return "
                         "(the dependent-child exception is not built).")
    if type(dependent_children) is not int or not 0 <= dependent_children <= 9:
        raise refuse('State PA Pa40', 'n/a', "Pennsylvania Schedule SP supports 0 to 9 dependent children.", "Pennsylvania Schedule SP supports 0 to 9 dependent children.")
    unknown = sorted(set(eligibility_income) - {str(n) for n in range(1, 11)})
    if unknown:
        raise refuse('State PA Pa40', 'see message', f"Pennsylvania Schedule SP has no eligibility income line {', '.join(unknown)}.", f"Pennsylvania Schedule SP has no eligibility income line {', '.join(unknown)}.")
    l = {k: _a(f"Schedule SP line {k}", v) for k, v in eligibility_income.items()}
    l["11"] = sum(l.values(), ZERO)
    l["12"] = _a("Schedule SP line 12", tax_line_12)
    l["13"] = _a("Schedule SP line 13", resident_credit_line_22)
    l["14"] = max(ZERO, l["12"] - l["13"])
    base = (13000 if married else 6500) + 9500 * dependent_children
    over = max(ZERO, l["11"] - base)
    steps = int((over + 249) // 250)
    l["15"] = Decimal(max(0, 10 - steps)) / 10
    l["16"] = _w(l["14"] * l["15"])
    return l


def compute_pa40(*, taxpayer, spouse=None, joint=False, deductions="0", withholding="0", prior_credit="0",
                 estimated_payments="0", extension_payment="0", sp_forgiveness_credit="0", resident_credit="0",
                 other_credits="0", use_tax=None, penalties="0", allocation=None, part_year_or_nonresident=False,
                 residency="resident", pa_source_amounts_confirmed=False, nonresident_withholding="0",
                 sp=None, reviewed=False):
    """`taxpayer`/`spouse` map class lines '1a'-'8' to each person's PA amounts. `allocation` maps lines '30'-'36'."""
    require_state_package("PA")
    if not reviewed:
        raise refuse('State PA Pa40', 'n/a', "Pennsylvania PA-40 input must be reviewed.", "Pennsylvania PA-40 input must be reviewed.")
    if part_year_or_nonresident:
        raise refuse('State PA Pa40', 'n/a', "Pennsylvania PA-40 part-year and nonresident returns need residency='part_year' or "
                         "'nonresident' and PA-taxable class amounts.", "Pennsylvania PA-40 part-year and nonresident returns need residency='part_year' or "
                         "'nonresident' and PA-taxable class amounts.")
    if residency not in RESIDENCY:
        raise refuse('State PA Pa40', 'n/a', "Pennsylvania PA-40 residency must be one of " + ", ".join(RESIDENCY) + ".", "Pennsylvania PA-40 residency must be one of " + ", ".join(RESIDENCY) + ".")
    if residency != "resident" and not pa_source_amounts_confirmed:
        raise refuse('State PA Pa40', 'n/a', "Pennsylvania PA-40 part-year and nonresident class amounts must be confirmed as only "
                         "PA-taxable amounts.", "Pennsylvania PA-40 part-year and nonresident class amounts must be confirmed as only "
                         "PA-taxable amounts.")
    if spouse is not None and not joint:
        raise refuse('State PA Pa40', 'n/a', "Pennsylvania PA-40 spouse income belongs on a joint return only.", "Pennsylvania PA-40 spouse income belongs on a joint return only.")
    if use_tax is None:
        raise refuse('State PA Pa40', '25', "Pennsylvania PA-40 line 25 use tax must be entered (enter 0 when none is owed).", "Pennsylvania PA-40 line 25 use tax must be entered (enter 0 when none is owed).")
    people = []
    for data in (taxpayer, spouse):
        if data is None:
            continue
        unknown = sorted(set(data) - set(CLASSES))
        if unknown:
            raise refuse('State PA Pa40', 'see message', f"Pennsylvania PA-40 has no enterable income line {', '.join(unknown)}.", f"Pennsylvania PA-40 has no enterable income line {', '.join(unknown)}.")
        p = {k: (_m(data.get(k, "0")) if k in SIGNED else _a(f"line {k}", data.get(k, "0"))) for k in CLASSES}
        if p["1b"] > p["1a"]:
            raise refuse('State PA Pa40', '1b', "Pennsylvania PA-40 line 1b expenses cannot exceed the same person's line 1a compensation.", "Pennsylvania PA-40 line 1b expenses cannot exceed the same person's line 1a compensation.")
        people.append(p)
    l = {}
    for k in CLASSES:
        values = [p[k] for p in people]
        gains = [v for v in values if v > 0]
        l[k] = sum(gains if gains else values, ZERO)
    l["1c"] = l["1a"] - l["1b"]
    l["9"] = sum((max(ZERO, l[k]) for k in ("1c", "2", "3", "4", "5", "6", "7", "8")), ZERO)
    l["10"] = _a("line 10", deductions)
    if l["10"] > l["9"]:
        raise refuse('State PA Pa40', '10', "Pennsylvania PA-40 line 10 deductions cannot exceed line 9.", "Pennsylvania PA-40 line 10 deductions cannot exceed line 9.")
    l["11"] = l["9"] - l["10"]
    l["12"] = _w(l["11"] * RATE)
    for line, value in (("13", withholding), ("14", prior_credit), ("15", estimated_payments), ("16", extension_payment),
                        ("21", sp_forgiveness_credit), ("22", resident_credit), ("23", other_credits),
                        ("25", use_tax), ("27", penalties)):
        l[line] = _a(f"line {line}", value)
    l["17"] = _a("line 17", nonresident_withholding)
    if l["17"] and residency != "nonresident":
        raise refuse('State PA Pa40', '17', "Pennsylvania PA-40 line 17 is for nonresidents only.", "Pennsylvania PA-40 line 17 is for nonresidents only.")
    if l["22"] and residency == "nonresident":
        raise refuse('State PA Pa40', '22', "Pennsylvania PA-40 a nonresident cannot take the line 22 resident credit.", "Pennsylvania PA-40 a nonresident cannot take the line 22 resident credit.")
    if sp is not None:
        if l["21"]:
            raise refuse('State PA Pa40', '21', "Pennsylvania PA-40 line 21 cannot be both entered and computed from Schedule SP.", "Pennsylvania PA-40 line 21 cannot be both entered and computed from Schedule SP.")
        result = schedule_sp(tax_line_12=str(l["12"]), resident_credit_line_22=str(l["22"]), reviewed=True, **sp)
        if result["11"] < l["9"]:
            raise refuse('State PA Pa40', '9', "Pennsylvania Schedule SP eligibility income cannot be less than PA-40 line 9.", "Pennsylvania Schedule SP eligibility income cannot be less than PA-40 line 9.")
        l["21"] = result["16"]
    l["18"] = l["14"] + l["15"] + l["16"] + l["17"]
    l["24"] = l["13"] + l["18"] + l["21"] + l["22"] + l["23"]
    due = l["12"] + l["25"] - l["24"]
    l["26"] = max(ZERO, due)
    l["28"] = max(ZERO, due + l["27"])
    l["29"] = max(ZERO, -(due + l["27"]))
    split = dict(allocation or {})
    if set(split) - {str(n) for n in range(30, 37)}:
        raise refuse('State PA Pa40', '29', "Pennsylvania PA-40 line 29 can be split only across lines 30-36.", "Pennsylvania PA-40 line 29 can be split only across lines 30-36.")
    split = {k: _a(f"line {k}", v) for k, v in split.items()} or ({"30": l["29"]} if l["29"] else {})
    if sum(split.values(), ZERO) != l["29"]:
        raise refuse('State PA Pa40', '30', "Pennsylvania PA-40 lines 30 through 36 must equal line 29.", "Pennsylvania PA-40 lines 30 through 36 must equal line 29.")
    for n in range(30, 37):
        l[str(n)] = split.get(str(n), ZERO)
    return l
