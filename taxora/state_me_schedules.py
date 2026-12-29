"""Maine 2025 Schedules 1A, 1S, NR and PTFC/STFC and the credit worksheets for Form 1040ME.

Official pinned sources (references/state-local/US-ME/2025/, SHA-256 in data/me-2025-sources-sha256.json; maine.gov/revenue):
  25_1040ME_fillable.pdf (lines 15a, 15b, 21, 25d, 25e), 25_1040me_gen_instr_w_cover_pg.pdf,
  25_1040me_sch_1a_fillable_0.pdf, 25_1040me_sch_1s_fillable.pdf, 25_1040me_sch_nr_fillable.pdf,
  25_1040me_sch_ptfc_fillable.pdf (PTFC/STFC lines 3-17), 25_adult_dep_care_cred_wksht_fillable.pdf,
  25_child_care_tx_cr_fillable.pdf, 25_dependent_exemption_tx_cr_fillable.pdf,
  25_cred_tax_pd_othr_juris_fillable.pdf, 25_earned_income_cred_fillable.pdf.
Rules read from the official text: pension deduction = military pension in full plus other pensions up to $48,216 per person less social security and
  railroad benefits (instructions p. 8). Adult dependent care = expenses up to $3,000 ($6,000 for two or more) x the printed 35% to 20% table x 25%,
  the first $500 refundable (lines 7 and 8; official worksheet). Child care = federal credit from 1040 Sch 3 line 2 x the expense ratio x 25%
  (column A) or 50% (Star 5, column B), up to $500 refundable. Earned income credit = 25% of the federal credit with a qualifying child, 50% without.
  Other jurisdiction = lesser of the other jurisdiction's tax and Maine tax x income taxed there / Maine AGI (worksheet lines 3-5).
  Dependent exemption credit = $305 per dependent, $610 under age 6, less $20 for each started $500 of Maine AGI over $100,000 single, $125,000 head of
  household, $150,000 joint or surviving spouse, $75,000 separate (official worksheet lines 1-11).
  Schedule NR: 2 = non-Maine / total income (0 if non-Maine is negative, 1 if Maine income is negative); 6 = non-Maine income less adjustments, with
  modifications; 7 = 6 / Maine AGI; 9 = line 20 tax x 7 (official Schedule NR lines 1-9).
  Property tax fairness credit (Schedule PTFC/STFC lines 4-16): benefit base from the printed table, 4% of total income, $1,000 ($2,000 at 65+),
  doubled for a 100% disabled veteran, limited to the home cost. Income limits: single $63,750; head of household $82,500 ($101,250 with more than
  one dependent); joint/surviving spouse $82,500 (one dependent $101,250); $102,500 at 65+; not allowed for married filing separately.
  Sales tax fairness credit: the three printed tables (lines 17 and 17a), checked against every row.
Refused: married filing separately for either fairness credit, the municipal benefit on 1S line 16 over $1,465, more than one other jurisdiction per entry row,
  negative amounts. Not built: Schedule 2 computations, Worksheets A to C, Schedule NRH computations, Schedule A lines 5-20 (amounts are typed).
"""
from decimal import Decimal, ROUND_CEILING, ROUND_HALF_UP

from taxora._state_lines import ZERO, count, form_lines, nonneg, ratio, signed, whole
from taxora.entry_state_tables import record, rows
from taxora.release_scope import require_state_package
from .diagnostics import refuse

F = "Maine 1040ME"
SOURCES = (
    "https://www.maine.gov/revenue/sites/maine.gov.revenue/files/inline-files/25_1040ME_fillable.pdf",
    "https://www.maine.gov/revenue/sites/maine.gov.revenue/files/inline-files/25_1040me_gen_instr_w_cover_pg.pdf",
    "https://www.maine.gov/revenue/sites/maine.gov.revenue/files/inline-files/25_1040me_sch_1a_fillable_0.pdf",
    "https://www.maine.gov/revenue/sites/maine.gov.revenue/files/inline-files/25_1040me_sch_1s_fillable.pdf",
    "https://www.maine.gov/revenue/sites/maine.gov.revenue/files/inline-files/25_1040me_sch_nr_fillable.pdf",
    "https://www.maine.gov/revenue/sites/maine.gov.revenue/files/inline-files/25_1040me_sch_ptfc_fillable.pdf",
    "https://www.maine.gov/revenue/sites/maine.gov.revenue/files/inline-files/25_adult_dep_care_cred_wksht_fillable.pdf",
    "https://www.maine.gov/revenue/sites/maine.gov.revenue/files/inline-files/25_child_care_tx_cr_fillable.pdf",
    "https://www.maine.gov/revenue/sites/maine.gov.revenue/files/inline-files/25_dependent_exemption_tx_cr_fillable.pdf",
    "https://www.maine.gov/revenue/sites/maine.gov.revenue/files/inline-files/25_cred_tax_pd_othr_juris_fillable.pdf",
    "https://www.maine.gov/revenue/sites/maine.gov.revenue/files/inline-files/25_earned_income_cred_fillable.pdf",
)
VERIFICATION = "Official pinned 2025 Maine forms, instructions and worksheets (maine.gov/revenue)."
ADDITIONS = form_lines(
    "1 Other states' bond interest; 2 Net operating loss recovery; 3 MainePERS contributions; 4 Bonus depreciation; 5 Fiduciary adjustment; "
    "6 Installment gains, nonresident individuals; 7 Financial institution loss share; 8 Wellness programs credit deduction add-back; "
    "9 Enrolled tribal members (Schedule ETM); 10 Other: OBBBA research expense add-back")
SUBTRACTIONS = form_lines(
    "1 U.S. government interest; 2 State and local refunds; 3 Social security and railroad; 5 Military pay; 6 Military survivor annuities; "
    "7 MainePERS pick-up contributions; 8 529 contributions; 9 Fiduciary adjustment; 10 Depreciation recapture; 11 Medical cannabis expenses; "
    "12 Adult use cannabis expenses; 13 NOL recapture; 14 FAME loan repayment; 15 Health care loan payments; 16 Municipal senior benefits; "
    "17 Family development account; 18 Maine municipal bond interest; 19 Work opportunity credit wages; 20 Fishing capital construction fund; "
    "21 Financial institution income; 22 Affordable housing recapture; 23 Timberland gain; 24 Business interest recapture; 25 Tribal member income; 26 Other subtractions")
PENSIONS = rows(("person", "Person", "text"), ("military", "Military retirement pay"), ("other", "Other eligible pensions"),
                ("social_security", "Social security and railroad, total"), limit=2)
NR = record(("maine", "Line 1b: Maine-source income"), ("non_maine", "Line 1c: non-Maine-source income"), ("adjustments", "Federal adjustments, total"),
            ("non_maine_adjustments", "Line 3: or non-Maine adjustments, if known"), ("additions", "Line 5a: non-Maine additions"),
            ("subtractions", "Line 5b: non-Maine subtractions"))
OTHER = rows(("place", "Jurisdiction", "text"), ("income", "Income taxed there"), ("tax", "Tax there, after credits"))
FAIRNESS = record(("total_income", "Line 2a: federal total income"), ("benefits", "Line 2b: untaxed social security"), ("exempt_interest", "Line 2c: tax-exempt interest"),
                  ("losses", "Line 2d: loss add-backs"), ("dependents", "1040ME line 13a", "count"))
PTFC = record(("total_income", "Line 2a: federal total income"), ("benefits", "Line 2b: untaxed social security"), ("exempt_interest", "Line 2c: tax-exempt interest"),
              ("losses", "Line 2d: loss add-backs"), ("dependents", "Line 13a: qualifying children and dependents", "count"),
              ("property_tax", "Line 4: property tax paid on the home"), ("rent", "Line 5a: rent paid on the home"),
              ("rent_includes_utilities", "Line 5b: rent includes heat or utilities", "bool"),
              ("utilities_part", "Line 5c: heat and utility part (blank: 15% of rent)"),
              ("age_65", "Line 7: 65 or older", "bool"), ("disabled_veteran", "Line 14: 100% disabled veteran", "bool"))
CHILD_CARE = record(("total_expenses", "Line 1: child care expenses"), ("regular_expenses", "Line 1a column A: regular child care"),
                    ("star5_expenses", "Line 1a column B: Star 5 child care"), ("federal_credit", "Line 2: federal child care credit"))


def _pension_phase_ratio(filing_status, federal_agi):
    """Worksheet for Phaseout of Non-Military Pension Income Deduction, lines 1-5."""
    if filing_status not in ("single", "mfs", "hoh", "mfj", "qw"):
        raise refuse('State ME Schedules', 'n/a', f"{F} pension phaseout worksheet: filing status must be single, mfs, hoh, mfj or qw.",
                     f"{F} pension phaseout worksheet: filing status must be single, mfs, hoh, mfj or qw.")
    threshold, span = {"single": (125000, 100000), "mfs": (125000, 50000), "hoh": (187500, 100000),
                       "mfj": (250000, 100000), "qw": (250000, 100000)}[filing_status]
    agi = nonneg(F, "federal adjusted gross income", federal_agi)
    if agi <= threshold:
        return ZERO
    return min(Decimal(1), ((agi - threshold) / span).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP))


def schedules_1(additions, subtractions, pensions=(), filing_status=None, federal_agi=None):
    """Schedules 1A and 1S; returns lines named A1..A11 and S1..S27.

    The pension worksheet (Schedule 1S line 4) follows the printed Pension Income Deduction Worksheet: P2 is $48,216;
    P4 = P2 - P3 (social security and railroad, floor 0); P5 = smaller of P1 (other eligible pensions) or P4;
    with filing_status and federal_agi, P6 is the phaseout worksheet line 5 ratio, P7 = P5 x P6 and P8 = P5 - P7.
    P10 = P8 + P9 (military retirement in full). Without filing_status/federal_agi no phaseout is applied (for callers
    that give a federal AGI under the thresholds).
    """
    require_state_package("ME")
    s = {}
    for letter, table, values in (("A", ADDITIONS, additions), ("S", SUBTRACTIONS, subtractions)):
        allowed = [b.name for b in table.boxes]
        for line, v in values.items():
            if line not in allowed:
                raise refuse('State ME Schedules', 'see message', f"{F} Schedule 1{letter} has no typed line {line}.", f"{F} Schedule 1{letter} has no typed line {line}.")
            s[letter + line] = nonneg(F, f"Schedule 1{letter} line {line}", v)
    if s.get("S16", ZERO) > 1465:
        raise refuse('State ME Schedules', '16', f"{F} Schedule 1S line 16 is limited to $1,465.", f"{F} Schedule 1S line 16 is limited to $1,465.")
    if len(pensions) > 2:
        raise refuse('State ME Schedules', 'n/a', f"{F} pension deduction worksheet has two columns, you and your spouse.", f"{F} pension deduction worksheet has two columns, you and your spouse.")
    ratio = _pension_phase_ratio(filing_status, federal_agi) if filing_status is not None and federal_agi is not None else ZERO
    total = ZERO
    for row in pensions:
        n = lambda k: nonneg(F, "pension " + k.replace("_", " "), row.get(k) or "0")
        p4 = max(ZERO, Decimal(48216) - n("social_security"))
        p5 = min(n("other"), p4)
        p8 = p5 - whole(p5 * ratio)               # P7 = P5 x P6; P8 = P5 - P7
        total += n("military") + p8
    if pensions:
        s["S4"] = total
    s["A11"] = sum((s.get(f"A{i}", ZERO) for i in range(1, 11)), ZERO)
    s["S27"] = sum((s.get(f"S{i}", ZERO) for i in range(1, 27)), ZERO)
    return s


def schedule_nr(values, *, maine_agi, tax):
    """Schedule NR line 9 nonresident credit from the 1040ME line 16 and line 20 amounts."""
    require_state_package("ME")
    v = {k.name: signed(values.get(k.name) or "0") for k in NR.boxes}
    if min(v["additions"], v["subtractions"]) < 0:
        raise refuse('State ME Schedules', '5', f"{F} Schedule NR line 5 amounts cannot be negative.", f"{F} Schedule NR line 5 amounts cannot be negative.")
    s = {"1b": v["maine"], "1c": v["non_maine"]}
    s["1a"] = s["1b"] + s["1c"]
    s["2"] = ratio(s["1c"], s["1a"], cap=True)
    s["3"] = v["non_maine_adjustments"] if values.get("non_maine_adjustments") else whole(v["adjustments"] * s["2"])
    s["4"] = s["1c"] - s["3"]
    s["5c"] = v["additions"] - v["subtractions"]
    s["6"] = s["4"] + s["5c"]
    s["7"] = ratio(s["6"], maine_agi, cap=True)
    s["8"] = tax
    s["9"] = whole(tax * s["7"])
    return s


def other_jurisdiction_credit(places, *, maine_agi, tax):
    """Schedule A line 14."""
    require_state_package("ME")
    n = lambda row, k: nonneg(F, "other jurisdiction " + k, row.get(k) or "0")
    return min(tax, sum((min(n(row, "tax"), whole(tax * ratio(n(row, "income"), maine_agi, cap=True))) for row in places), ZERO))


def adult_dependent_care(expenses, people, *, federal_agi):
    """(refundable, nonrefundable) credit, Schedule A lines 3 and 12."""
    require_state_package("ME")
    number = count(F, "adults cared for", people)
    if not number:
        raise refuse('State ME Schedules', 'n/a', f"{F} adult dependent care credit needs at least one qualifying adult.", f"{F} adult dependent care credit needs at least one qualifying adult.")
    spent = min(nonneg(F, "adult dependent care expenses", expenses), Decimal(3000 if number == 1 else 6000))
    percent = max(Decimal(20), 35 - max(ZERO, ((federal_agi - 15000) / 2000).to_integral_value(ROUND_CEILING)))
    credit = whole(whole(spent * percent / 100) * Decimal("0.25"))
    return min(credit, Decimal(500)), max(ZERO, credit - 500)


def sales_tax_fairness_credit(filing_status, amounts):
    """Schedule PTFC/STFC lines 3 and 17 for a full-year resident (the three printed tables reproduced exactly)."""
    require_state_package("ME")
    if filing_status == "mfs":
        raise refuse('State ME Schedules', 'n/a', f"{F} sales tax fairness credit is not allowed to married persons filing separately.", f"{F} sales tax fairness credit is not allowed to married persons filing separately.")
    n = lambda k: nonneg(F, "sales tax fairness " + k.replace("_", " "), amounts.get(k) or "0")
    income, dependents = n("total_income") + n("benefits") + n("exempt_interest") + n("losses"), count(F, "line 13a", amounts.get("dependents") or 0)
    if filing_status == "single":
        base, start, step, cut = 155, 25450, 500, 10
    elif filing_status == "hoh":
        base, start, step, cut = (215, 215, 250, 280)[min(dependents, 3)], 38200, 750, 15
    else:
        base, start, step, cut = (215, 250, 280)[min(dependents, 2)], 50950, 1000, 20
    return max(ZERO, base - cut * max(ZERO, ((income - start) / step).to_integral_value(ROUND_CEILING)))


def dependent_exemption_credit(filing_status, dependents, under_six=0, *, maine_agi):
    """Schedule A line 1 for a full-year resident."""
    require_state_package("ME")
    all_, young = count(F, "line 13a dependents", dependents), count(F, "dependents under age 6", under_six)
    if young > all_:
        raise refuse('State ME Schedules', '13a', f"{F}: dependents under age 6 cannot be more than line 13a.", f"{F}: dependents under age 6 cannot be more than line 13a.")
    start = {"single": 100000, "hoh": 125000, "mfs": 75000}.get(filing_status, 150000)
    return max(ZERO, Decimal(305 * (all_ + young)) - 20 * max(ZERO, ((maine_agi - start) / 500).to_integral_value(ROUND_CEILING)))


def _flag(value):
    if value in (True, 1, "1", "yes", "true"):
        return True
    if value in (False, 0, "", "0", "no", "false", None):
        return False
    raise refuse('State ME Schedules', 'n/a', f"{F}: expected yes or no, got {value!r}.", "Enter yes or no.")


def property_tax_fairness_credit(filing_status, amounts):
    """Schedule PTFC/STFC lines 4-16 for a full-year resident.

    Lines 1a-1e (no federal return) are not built; enter the line 3 total components on lines 2a-2d.
    Returns the printed line values plus 'eligible' (false when total income is at or over the printed limit).
    """
    require_state_package("ME")
    if filing_status == "mfs":
        raise refuse('State ME Schedules', 'n/a', f"{F} property tax fairness credit is not allowed to married persons filing separately.",
                     f"{F} property tax fairness credit is not allowed to married persons filing separately.")
    if filing_status not in ("single", "hoh", "mfj", "qw"):
        raise refuse('State ME Schedules', 'n/a', f"{F} filing status must be single, head of household, married filing jointly or qualifying surviving spouse.",
                     f"{F} filing status must be single, head of household, married filing jointly or qualifying surviving spouse.")
    n = lambda k: nonneg(F, "property tax fairness " + k.replace("_", " "), amounts.get(k) or "0")
    dependents = count(F, "line 13a", amounts.get("dependents") or 0)
    old, veteran = _flag(amounts.get("age_65")), _flag(amounts.get("disabled_veteran"))
    income = whole(n("total_income") + n("benefits") + n("exempt_interest") + n("losses"))
    if old:
        limit = 102500
    elif filing_status == "single":
        limit = 63750
    elif filing_status == "hoh":
        limit = (82500, 82500, 101250)[min(dependents, 2)]
    else:
        limit = (82500, 101250, 101250)[min(dependents, 2)]
    property_tax, rent = n("property_tax"), n("rent")
    includes = _flag(amounts.get("rent_includes_utilities"))
    part = n("utilities_part") if amounts.get("utilities_part") else (whole(rent * Decimal("0.15")) if includes else ZERO)
    if part > rent:
        raise refuse('State ME Schedules', '5c', f"{F} Schedule PTFC/STFC line 5c cannot be more than line 5a rent.",
                     f"{F} Schedule PTFC/STFC line 5c cannot be more than line 5a rent.")
    rent_net = rent - part
    line8 = Decimal(4100) if old else {
        "single": 2550,
        "hoh": (3300, 3300, 4050)[min(dependents, 2)],
        "mfj": (3300, 4050, 4050)[min(dependents, 2)],
        "qw": (3300, 4050, 4050)[min(dependents, 2)],
    }[filing_status]
    line5e = whole(rent_net * Decimal("0.15"))
    line6 = property_tax + line5e
    line9 = min(line6, line8)
    line10 = whole(income * Decimal("0.04"))
    eligible = income < limit
    if eligible and line9 > line10:
        line11 = line9 - line10
        line12 = Decimal(2000) if old else Decimal(1000)
        line13 = min(line11, line12)
        line14a = line13 if veteran else ZERO
        line15 = line13 + line14a
        line16 = min(line15, line6)
    else:
        line11 = ZERO
        line12 = Decimal(2000) if old else Decimal(1000)
        line13 = line14a = line15 = line16 = ZERO
    return {"3": income, "4": property_tax, "5a": rent, "5b": includes, "5c": part, "5d": rent_net, "5e": line5e, "6": line6,
            "7": old, "8": line8, "9": line9, "10": line10, "10a": line9 > line10, "11": line11, "12": line12, "13": line13,
            "14": veteran, "14a": line14a, "15": line15, "16": line16, "eligible": eligible,
            "verification": VERIFICATION, "sources": SOURCES}


def child_care_credit(total_expenses, regular_expenses, star5_expenses, federal_credit):
    """2025 Maine Child Care Credit Worksheet lines 1-6 (refundable part, nonrefundable part)."""
    require_state_package("ME")
    total = nonneg(F, "child care line 1 expenses", total_expenses)
    regular, star5, federal = (nonneg(F, "child care " + k, v) for k, v in
                               (("column A", regular_expenses), ("column B", star5_expenses), ("line 2 federal credit", federal_credit)))
    if regular + star5 > total:
        raise refuse('State ME Schedules', '1a', f"{F} Child Care Credit Worksheet: columns A and B cannot be more than line 1.",
                     f"{F} Child Care Credit Worksheet: columns A and B cannot be more than line 1.")
    ratio_a, ratio_b = ratio(regular, total), ratio(star5, total)
    line2a_a, line2a_b = whole(federal * ratio_a), whole(federal * ratio_b)
    line3_a, line3_b = whole(line2a_a * Decimal("0.25")), whole(line2a_b * Decimal("0.50"))
    line4 = line3_a + line3_b
    line5 = min(line4, Decimal(500))
    return {"1": total, "1a_a": regular, "1a_b": star5, "1b_a": ratio_a, "1b_b": ratio_b, "2": federal,
            "2a_a": line2a_a, "2a_b": line2a_b, "3_a": line3_a, "3_b": line3_b, "4": line4, "5": line5, "6": line4 - line5}


def earned_income_credit(federal_eitc, has_qualifying_child=True):
    """2025 Maine Earned Income Tax Credit Worksheet lines 1-3 (25% with a qualifying child, 50% without)."""
    require_state_package("ME")
    credit = nonneg(F, "federal earned income credit", federal_eitc)
    return whole(credit * (Decimal("0.25") if has_qualifying_child else Decimal("0.50")))
