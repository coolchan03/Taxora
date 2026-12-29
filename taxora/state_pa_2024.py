"""Pennsylvania 2024 Form PA-40 (resident, part-year resident and nonresident): lines 1a-36, with Schedule SP.

Sources (pinned in data/pa-2024-sources-sha256.json, official pa.gov PDFs):
- 2024_pa-40.pdf, PA-40 (EX) MOD 03-24 (FI): printed line 12 "Multiply Line 11 by 3.07
  percent (0.0307)"; lines 1a-36 and the Schedule SP lines 19a, 19b and 21.
- 2024_pa-40in.pdf, PA-40 IN 07-24 instruction booklet: "The state income tax rate for
  2024 is 3.07 percent (0.0307)"; spouse loss netting rules for lines 4, 5 and 6; lines
  9-12 and 13-36 rules; Tax Forgiveness instructions and the Eligibility Income Tables
  (base $6,500 unmarried / $13,000 married, plus $9,500 per dependent child, then
  10 points less for each $250 above; 100% down to 10%).
- 2024_pa-40sp.pdf, PA-40 SP (EX) MOD 03-24 (FI): Sections I-IV and line 16 = line 14
  multiplied by the decimal on line 15.

The 2024 and 2025 printed line layouts are the same, but every value here is taken from
the 2024 official sources above and is not read from the 2025 module or 2025 pins.
Whole dollars: under $0.50 drops, $0.50 or more rounds up.

Refused (ValueError): tax_year other than 2024, an unknown residency, a part-year or
nonresident return without the PA-source confirmation, line 17 except for a nonresident,
a resident credit for a nonresident, Schedule SP for a claimed dependent or more than nine
dependent children, SP eligibility income below line 9, both an entered and a computed SP
credit, losses in classes 1c, 2, 3, 7 or 8, line 1b above line 1a, line 10 above line 9,
line 25 not entered, lines 30-36 not equal to line 29, a second spouse on a non-joint
return, unreviewed input.

Entered, not computed: every class amount (PA rules differ from federal), Schedule O
deductions, Schedule SP eligibility lines and a credit not computed here, credits, use
tax, penalties. Not built: 2024 entry screen, printing, other 2024 schedules and credits.
This is a review workpaper only; no return is filing-ready.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

ZERO = Decimal(0)
TAX_YEAR = 2024
SOURCES = ("data/pa-2024-sources-sha256.json",)
RULES = {
    "rate": Decimal("0.0307"),
    "sp_base_unmarried": Decimal(6500),
    "sp_base_married": Decimal(13000),
    "sp_per_dependent_child": Decimal(9500),
    "sp_step": Decimal(250),
    "sp_points": 10,
    "sp_max_dependent_children": 9,
}
CLASSES = ("1a", "1b", "2", "3", "4", "5", "6", "7", "8")
SIGNED = ("4", "5", "6")
RESIDENCY = ("resident", "part_year", "nonresident")


def _w(v):
    return v.quantize(Decimal(1), rounding=ROUND_HALF_UP)


def _m(v):
    return _w(money(v))


def _a(label, v):
    m = _m(v)
    if m < 0:
        raise refuse('State PA Pa40', 'n/a', f"Pennsylvania PA-40 {label} cannot be negative.",
                     f"Pennsylvania PA-40 {label} cannot be negative.")
    return m


def _year(tax_year):
    if tax_year != TAX_YEAR:
        raise refuse('State PA Pa40', 'n/a',
                     "The Pennsylvania 2024 workpaper accepts tax year 2024 only.",
                     "Use tax year 2024 here, or the 2025 module for a 2025 return.")


def schedule_sp(*, eligibility_income, tax_line_12, resident_credit_line_22="0", married=False,
                dependent_children=0, claimed_as_dependent=False, reviewed=False, tax_year=TAX_YEAR):
    """Pennsylvania Schedule SP for 2024; returns lines 11-16 (line 16 goes on PA-40 line 21)."""
    require_state_package("PA")
    _year(tax_year)
    if not reviewed:
        raise refuse('State PA Pa40', 'n/a', "Pennsylvania Schedule SP input must be reviewed.",
                     "Pennsylvania Schedule SP input must be reviewed.")
    if claimed_as_dependent:
        raise refuse('State PA Pa40', 'n/a', "Pennsylvania Schedule SP is not allowed to a dependent on another person's federal return "
                         "(the dependent-child exception is not built).", "Pennsylvania Schedule SP is not allowed to a dependent on another person's federal return "
                         "(the dependent-child exception is not built).")
    if type(dependent_children) is not int or not 0 <= dependent_children <= RULES["sp_max_dependent_children"]:
        raise refuse('State PA Pa40', 'n/a', "Pennsylvania Schedule SP supports 0 to 9 dependent children.",
                     "Pennsylvania Schedule SP supports 0 to 9 dependent children.")
    unknown = sorted(set(eligibility_income) - {str(n) for n in range(1, 11)})
    if unknown:
        raise refuse('State PA Pa40', 'see message', f"Pennsylvania Schedule SP has no eligibility income line {', '.join(unknown)}.",
                     f"Pennsylvania Schedule SP has no eligibility income line {', '.join(unknown)}.")
    l = {k: _a(f"Schedule SP line {k}", v) for k, v in eligibility_income.items()}
    l["11"] = sum(l.values(), ZERO)
    l["12"] = _a("Schedule SP line 12", tax_line_12)
    l["13"] = _a("Schedule SP line 13", resident_credit_line_22)
    l["14"] = max(ZERO, l["12"] - l["13"])
    base = (RULES["sp_base_married"] if married else RULES["sp_base_unmarried"]) \
        + RULES["sp_per_dependent_child"] * dependent_children
    over = max(ZERO, l["11"] - base)
    steps = int((over + RULES["sp_step"] - 1) // RULES["sp_step"])
    l["15"] = Decimal(max(0, RULES["sp_points"] - steps)) / Decimal(RULES["sp_points"])
    l["16"] = _w(l["14"] * l["15"])
    return l


def compute_pa40(*, taxpayer, spouse=None, joint=False, deductions="0", withholding="0", prior_credit="0",
                 estimated_payments="0", extension_payment="0", sp_forgiveness_credit="0", resident_credit="0",
                 other_credits="0", use_tax=None, penalties="0", allocation=None, part_year_or_nonresident=False,
                 residency="resident", pa_source_amounts_confirmed=False, nonresident_withholding="0",
                 sp=None, reviewed=False, tax_year=TAX_YEAR):
    """`taxpayer`/`spouse` map class lines '1a'-'8' to each person's PA amounts. `allocation` maps lines '30'-'36'."""
    require_state_package("PA")
    _year(tax_year)
    if not reviewed:
        raise refuse('State PA Pa40', 'n/a', "Pennsylvania PA-40 input must be reviewed.",
                     "Pennsylvania PA-40 input must be reviewed.")
    if part_year_or_nonresident:
        raise refuse('State PA Pa40', 'n/a', "Pennsylvania PA-40 part-year and nonresident returns need residency='part_year' or "
                         "'nonresident' and PA-taxable class amounts.", "Pennsylvania PA-40 part-year and nonresident returns need residency='part_year' or "
                         "'nonresident' and PA-taxable class amounts.")
    if residency not in RESIDENCY:
        raise refuse('State PA Pa40', 'n/a', "Pennsylvania PA-40 residency must be resident, part_year or nonresident.",
                     "Set residency to resident, part_year or nonresident.")
    if residency == "part_year" and not pa_source_amounts_confirmed:
        raise refuse('State PA Pa40', 'n/a', "Pennsylvania PA-40 part-year residents must confirm the entered class amounts are PA-taxable amounts only.",
                     "Confirm PA-source amounts after completing PA Schedule NRH.")
    if residency == "nonresident" and not pa_source_amounts_confirmed:
        raise refuse('State PA Pa40', 'n/a', "Pennsylvania PA-40 nonresidents must confirm the entered class amounts are PA-taxable amounts only.",
                     "Confirm PA-source amounts after completing PA Schedule NRH.")
    if spouse is not None and not joint:
        raise refuse('State PA Pa40', 'n/a', "Pennsylvania PA-40 a spouse may be entered only on a joint return.",
                     "Set joint=True or leave spouse empty.")
    if type(taxpayer) is not dict or (spouse is not None and type(spouse) is not dict):
        raise refuse('State PA Pa40', 'n/a', "Pennsylvania PA-40 taxpayer and spouse must be mappings of class lines.",
                     "Enter class lines 1a-8 as name/value pairs.")
    people_input = [taxpayer] + ([spouse] if spouse is not None else [])
    if joint and spouse is None:
        raise refuse('State PA Pa40', 'n/a', "Pennsylvania PA-40 joint return needs both spouses' amounts.",
                     "Enter both taxpayer and spouse or set joint=False.")
    people = []
    for data in people_input:
        unknown = sorted(set(data) - set(CLASSES))
        if unknown:
            raise refuse('State PA Pa40', 'see message', f"Pennsylvania PA-40 has no enterable income line {', '.join(unknown)}.",
                         f"Pennsylvania PA-40 has no enterable income line {', '.join(unknown)}.")
        p = {k: (_m(data.get(k, "0")) if k in SIGNED else _a(f"line {k}", data.get(k, "0"))) for k in CLASSES}
        if p["1b"] > p["1a"]:
            raise refuse('State PA Pa40', '1b', "Pennsylvania PA-40 line 1b expenses cannot exceed the same person's line 1a compensation.",
                         "Pennsylvania PA-40 line 1b expenses cannot exceed the same person's line 1a compensation.")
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
        raise refuse('State PA Pa40', '10', "Pennsylvania PA-40 line 10 deductions cannot exceed line 9.",
                     "Pennsylvania PA-40 line 10 deductions cannot exceed line 9.")
    l["11"] = l["9"] - l["10"]
    l["12"] = _w(l["11"] * RULES["rate"])
    for line, value in (("13", withholding), ("14", prior_credit), ("15", estimated_payments), ("16", extension_payment),
                        ("21", sp_forgiveness_credit), ("22", resident_credit), ("23", other_credits),
                        ("25", use_tax), ("27", penalties)):
        l[line] = _a(f"line {line}", value)
    l["17"] = _a("line 17", nonresident_withholding)
    if l["17"] and residency != "nonresident":
        raise refuse('State PA Pa40', '17', "Pennsylvania PA-40 line 17 is for nonresidents only.",
                     "Pennsylvania PA-40 line 17 is for nonresidents only.")
    if l["22"] and residency == "nonresident":
        raise refuse('State PA Pa40', '22', "Pennsylvania PA-40 a nonresident cannot take the line 22 resident credit.",
                     "Pennsylvania PA-40 a nonresident cannot take the line 22 resident credit.")
    if sp is not None:
        if l["21"]:
            raise refuse('State PA Pa40', '21', "Pennsylvania PA-40 line 21 cannot be both entered and computed from Schedule SP.",
                         "Pennsylvania PA-40 line 21 cannot be both entered and computed from Schedule SP.")
        result = schedule_sp(tax_line_12=str(l["12"]), resident_credit_line_22=str(l["22"]), reviewed=True, **sp)
        if result["11"] < l["9"]:
            raise refuse('State PA Pa40', '9', "Pennsylvania Schedule SP eligibility income cannot be less than PA-40 line 9.",
                         "Pennsylvania Schedule SP eligibility income cannot be less than PA-40 line 9.")
        l["21"] = result["16"]
    l["18"] = l["14"] + l["15"] + l["16"] + l["17"]
    l["24"] = l["13"] + l["18"] + l["21"] + l["22"] + l["23"]
    due = l["12"] + l["25"] - l["24"]
    l["26"] = max(ZERO, due)
    l["28"] = max(ZERO, due + l["27"])
    l["29"] = max(ZERO, -(due + l["27"]))
    split = dict(allocation or {})
    if set(split) - {str(n) for n in range(30, 37)}:
        raise refuse('State PA Pa40', '29', "Pennsylvania PA-40 line 29 can be split only across lines 30-36.",
                     "Pennsylvania PA-40 line 29 can be split only across lines 30-36.")
    split = {k: _a(f"line {k}", v) for k, v in split.items()} or ({"30": l["29"]} if l["29"] else {})
    if sum(split.values(), ZERO) != l["29"]:
        raise refuse('State PA Pa40', '30', "Pennsylvania PA-40 lines 30 through 36 must equal line 29.",
                     "Pennsylvania PA-40 lines 30 through 36 must equal line 29.")
    for n in range(30, 37):
        l[str(n)] = split.get(str(n), ZERO)
    return l
