"""Arizona 2025 Form 140 (full-year resident): lines 12-63.

Sources (pinned in data/az-2025-sources-sha256.json): FORMS_INDIVIDUAL_2025_140_f.pdf (Form 140, ADOR 10413 (25)) and
FORMS_INDIVIDUAL_2025_140Booklet.pdf (2025 instructions).
  14 = 12 - 13; 19 = 14 through 18; 24 = 25% of line 23; 35 = 19 - (24 through 34c); 37 = 35 - 36; 38 = box 8 x $2,100;
  39 = box 9 x $1,500; 40 = box 40E x $2,300; 41 = box 11a x $10,000; 42 = 37 - 38..41, not below zero.
  43 standard deduction (instructions "Your Standard Deduction"): single/MFS $15,750, MFJ $31,500, HOH $23,625.
  44 (page 3 worksheet): 34% of charitable gifts less gifts claimed for an Arizona credit, standard deduction only.
  46 = 2.5% of line 45. 49: $100 per dependent under 17 and $25 per older dependent, reduced by Table V when federal AGI
  exceeds $200,000 ($400,000 joint): .95 for an excess of $1-1,000, stepping .05, zero above $19,000.
  50 (Family Income Tax Credit worksheets I and II) and 56 (Increased Excise Tax Credit worksheet).
  52 = 48 - (49 + 50 + 51), not below zero; 60/61 = tax due or overpayment; 63 = 61 - 62.
  Rounding (instructions): whole dollars, 50 cents and over rounds up.
Refused: unreviewed input, part-year/nonresident (Form 140PY/140NR), unknown filing status, negative amounts other than
lines 12, 14, 16, 18 capital gain lines and 27, a line 29a above $2,500 per taxpayer, line 62 above the overpayment.
Entered, not computed: lines 13, 15-18, 23, 25-34, 36, 47, 51, 53-55, 57, 58, the itemized deduction (line 43I),
and whether the taxpayer meets the non-income tests for the excise credit (SSN valid for employment and the other
booklet conditions). Not built: Schedule A, Forms 301/309/310-355, voluntary gifts, lines 64-80 (line 76, the Form 221 penalty, is computed
when Form 221 is given as form221 and kept as line 76; the balance due lines after line 63 are not built).
"""
from decimal import Decimal

from taxora._state_lines import ZERO, count, gate_inputs, nonneg, signed, status, whole
from taxora.release_scope import require_state_package

_P = "Arizona Form 140"
STATUSES = ("single", "mfj", "mfs", "hoh")
STANDARD = {"single": Decimal(15750), "mfj": Decimal(31500), "mfs": Decimal(15750), "hoh": Decimal(23625)}
_HOH_LIMIT = (20000, 20000, 20135, 23800, 25200, 26575)
_MFJ_LIMIT = (20000, 20000, 23600, 27300, 31000)


def dependent_credit(*, filing_status, federal_agi, under_17=0, age_17_up=0):
    require_state_package("AZ")
    status(_P, filing_status, STATUSES)
    base = 100 * count(_P, "box 10a", under_17) + 25 * count(_P, "box 10b", age_17_up)
    excess = signed(federal_agi) - (400000 if filing_status == "mfj" else 200000)
    if excess <= 0:
        return Decimal(base)
    if excess > 19000:
        return ZERO
    steps = -(-int(excess) // 1000)
    return whole(base * (1 - Decimal("0.05") * steps))


def family_credit(*, filing_status, income, dependents=0):
    """Worksheets I and II; income is Worksheet I line 8."""
    require_state_package("AZ")
    status(_P, filing_status, STATUSES)
    n = count(_P, "dependents", dependents)
    if filing_status == "mfj":
        limit, cap, filers = _MFJ_LIMIT[min(n, 4)], 240, 2
    elif filing_status == "hoh":
        limit, cap, filers = _HOH_LIMIT[min(n, 5)], 240, 1
    else:
        limit, cap, filers = 10000, 120, 1
    if signed(income) > limit:
        return ZERO
    return Decimal(min(40 * (n + filers), cap))


def excise_credit(*, filing_status, federal_agi, dependents=0, eligible=False):
    require_state_package("AZ")
    status(_P, filing_status, STATUSES)
    n = count(_P, "dependents", dependents)
    limit = 25000 if filing_status in ("mfj", "hoh") else 12500
    if not eligible or signed(federal_agi) > limit:
        return ZERO
    return Decimal(min(25 * (n + (2 if filing_status == "mfj" else 1)), 100))


def compute_az140(*, filing_status, federal_agi, small_business_income="0", non_az_muni_interest="0",
                  partnership_addition="0", federal_depreciation="0", other_additions="0",
                  net_capital_gain_after_2011="0", qsb_gain="0", az_depreciation="0", partnership_subtraction="0",
                  us_interest="0", government_pension="0", military_retirement="0", social_security="0",
                  american_indian_wages="0", military_pay="0", nol_adjustment="0", savings_529="0",
                  other_subtractions="0", age_65_boxes=0, blind_boxes=0, other_exemptions=0, parents_grandparents=0,
                  dependents_under_17=0, dependents_17_up=0, parents_who_are_dependents=0, itemized_deduction=None,
                  charitable_gifts="0", charitable_credit_gifts="0", recapture="0", form_301_credits="0",
                  withholding="0", estimated_payments="0", extension_payment="0", excise_credit_eligible=False,
                  excise_dependents=0, property_tax_credit="0", other_refundable="0", apply_to_estimates="0",
                  part_year_or_nonresident=False, form221=None, reviewed=False):
    require_state_package("AZ")
    gate_inputs(_P, reviewed, part_year_or_nonresident)
    status(_P, filing_status, STATUSES)
    people = 2 if filing_status == "mfj" else 1
    n = lambda label, v: nonneg(_P, "line " + label, v)
    l = {"12": signed(federal_agi), "13": n("13", small_business_income)}
    l["14"] = l["12"] - l["13"]
    l["15"], l["16"] = n("15", non_az_muni_interest), signed(partnership_addition)
    l["17"], l["18"] = n("17", federal_depreciation), signed(other_additions)
    l["19"] = l["14"] + l["15"] + l["16"] + l["17"] + l["18"]
    l["23"] = n("23", net_capital_gain_after_2011)
    l["24"] = whole(l["23"] * Decimal("0.25"))
    for line, value in (("25", qsb_gain), ("26", az_depreciation), ("28", us_interest), ("29a", government_pension),
                        ("29b", military_retirement), ("30", social_security), ("31", american_indian_wages),
                        ("32", military_pay), ("33", nol_adjustment), ("34c", savings_529),
                        ("36", other_subtractions)):
        l[line] = n(line, value)
    l["27"] = signed(partnership_subtraction)
    if l["29a"] > 2500 * people:
        raise ValueError(f"{_P} line 29a exclusion is limited to $2,500 per taxpayer.")
    l["35"] = l["19"] - sum(l[k] for k in ("24", "25", "26", "27", "28", "29a", "29b", "30", "31", "32", "33", "34c"))
    l["37"] = l["35"] - l["36"]
    l["38"] = 2100 * Decimal(count(_P, "box 8", age_65_boxes, people))
    l["39"] = 1500 * Decimal(count(_P, "box 9", blind_boxes, people))
    l["40"] = 2300 * Decimal(count(_P, "box 40E", other_exemptions))
    l["41"] = 10000 * Decimal(count(_P, "box 11a", parents_grandparents))
    exemptions = l["38"] + l["39"] + l["40"] + l["41"]
    l["42"] = max(ZERO, l["37"] - exemptions)
    gifts, credit_gifts = n("44 gifts", charitable_gifts), n("44 credit gifts", charitable_credit_gifts)
    if itemized_deduction is None:
        l["43"] = STANDARD[filing_status]
        l["44"] = whole(max(ZERO, gifts - credit_gifts) * Decimal("0.34"))
    else:
        if gifts or credit_gifts:
            raise ValueError(f"{_P} line 44 is only for the standard deduction.")
        l["43"], l["44"] = n("43", itemized_deduction), ZERO
    l["45"] = max(ZERO, l["42"] - l["43"] - l["44"])
    l["46"] = whole(l["45"] * Decimal("0.025"))
    l["47"] = n("47", recapture)
    l["48"] = l["46"] + l["47"]
    l["49"] = dependent_credit(filing_status=filing_status, federal_agi=federal_agi, under_17=dependents_under_17,
                               age_17_up=dependents_17_up)
    fam_deps = count(_P, "dependents", dependents_under_17) + count(_P, "dependents", dependents_17_up) \
        + count(_P, "parents who are dependents", parents_who_are_dependents, parents_grandparents)
    l["50"] = family_credit(filing_status=filing_status, dependents=fam_deps,
                            income=str(l["42"] + exemptions + l["13"]))
    l["51"] = n("51", form_301_credits)
    l["52"] = max(ZERO, l["48"] - l["49"] - l["50"] - l["51"])
    l["53"], l["54c"], l["55"] = n("53", withholding), n("54c", estimated_payments), n("55", extension_payment)
    l["56"] = excise_credit(filing_status=filing_status, federal_agi=federal_agi,
                            dependents=count(_P, "excise dependents", excise_dependents, fam_deps),
                            eligible=excise_credit_eligible)
    l["57"], l["58"] = n("57", property_tax_credit), n("58", other_refundable)
    l["59"] = sum((l[k] for k in ("53", "54c", "55", "56", "57", "58")), ZERO)
    l["60"], l["61"] = max(ZERO, l["52"] - l["59"]), max(ZERO, l["59"] - l["52"])
    l["62"] = n("62", apply_to_estimates)
    if l["62"] > l["61"]:
        raise ValueError(f"{_P} line 62 cannot exceed the line 61 overpayment.")
    l["63"] = l["61"] - l["62"]
    if form221 is not None:
        from taxora.state_az_221 import compute_az221
        given = {**form221}
        if set(given) & {"line2", "line3", "line5"}:
            raise ValueError(f"{_P}: Form 221 takes its tax, credits and withholding from this Form 140.")
        l["form221"] = compute_az221(line2=l["46"], line3=sum((l[k] for k in ("49", "50", "51", "56", "57", "58")), ZERO),
                                     line5=l["53"], **given)
        l["76"] = l["form221"]["penalty"]
    return l


from taxora.entry_state_tables import record as _record, tuples as _tuples  # noqa: E402

_COLS4 = _record(("a", "April 15"), ("b", "June 16"), ("c", "September 15"), ("d", "January 15"))
_PERIODS = _record(("a", "Through March 31"), ("b", "Through May 31"), ("c", "Through August 31"), ("d", "Through December 31"))
ENTRY_TABLES = {**globals().get("ENTRY_TABLES", {}), "form221": _record(
    ("prior_year_tax", "Form 221 line 8: 2024 tax after credits (blank with no 2024 Arizona return)"),
    ("federal_relief", "Line 1: federal relief under IRC section 6654", "bool"),
    ("farmer_filed_by_march_1", "Farmer or fisherman who filed by March 1 and paid in full", "bool"),
    ("filed_and_paid_by_january_31", "Return filed and paid by January 31, 2026", "bool"),
    ("required_installments", "Line 11: required installments when not four equal ones", _COLS4),
    ("annualized", "Annualized income installment worksheet", _record(
        ("line1", "Line 1: Arizona AGI for the period", _PERIODS), ("line4", "Line 4: itemized deductions", _PERIODS),
        ("line7", "Line 7: standard deduction"), ("line10", "Line 10: exemptions", _PERIODS),
        ("line13", "Line 13: tax credits", _PERIODS))),
    ("estimated_payments", "Line 12: estimated tax paid for each period", _COLS4),
    ("withheld", "Line 12: tax actually withheld for each period", _COLS4),
    ("later_payments", "Payments after a due date", _tuples(("date", "Date (YYYY-MM-DD)"), ("amount", "Amount"))),
    ("rate_period_4", "Rate for January 1 - April 15, 2026 (default 0.07)"),
    ("waiver", "Line 30b: waiver requested"))}
