"""Maine 2025 Schedules 1A, 1S and NR, the pension deduction, the adult dependent care credit, the credit for tax paid to another jurisdiction and
the sales tax fairness credit, for Form 1040ME. UNVERIFIED.

UNVERIFIED SECONDARY SOURCE: www.maine.gov/revenue answered HTTP 403, so every rule below comes from third-party copies. Not pinned, not counted as
verified, not final. Official sources control.
  https://www.zillionforms.com/2025/I2542800998.PDF (2025 booklet: pages 6-10, 17-18, the adult care worksheet and the February 2026 credit guidance)
  https://ftp.zillionforms.com/2025/I8584000619.PDF (2025 Schedule NR guidance)
Rules read: pension deduction = military pension in full plus other pensions up to $48,216 per person less social security and railroad benefits.
  Adult dependent care = expenses up to $3,000 ($6,000 for two) x 35% to 20% x 25%, the first $500 refundable.
  Other jurisdiction = the lesser of its tax and Maine tax x income taxed there / Maine AGI. The booklet example gives $352.
  Schedule NR: 2 = non-Maine / total income; 6 = non-Maine income less adjustments, with modifications; 7 = 6 / Maine AGI; 9 = line 20 tax x 7.
  Dependent exemption credit = $305 per dependent, $610 under age 6, less $20 for each started $500 of Maine AGI over $100,000 single, $125,000 head of
  household, $150,000 joint or surviving spouse, $75,000 separate (taken from the total credit; the worksheet itself was not found).
  Sales tax fairness credit: the three printed tables, each checked against the steps used here.
Refused: married filing separately for the sales tax credit, the municipal benefit on 1S line 16 over $1,465, more than one other jurisdiction per entry row.
Not built because no copy was found: Schedule PTFC/STFC lines 6-16, the child care and earned income credit worksheets, Schedule 2,
  Worksheets A to C, Schedule NRH computations, Schedule A lines 5-20 (amounts are typed).
"""
from decimal import Decimal, ROUND_CEILING

from taxora._state_lines import ZERO, count, form_lines, nonneg, ratio, signed, whole
from taxora.entry_state_tables import record, rows
from taxora.release_scope import require_state_package
from .diagnostics import refuse

F = "Maine 1040ME"
ADDITIONS = form_lines(
    "1 Other states' bond interest; 2 Net operating loss recovery; 3 MainePERS contributions; 4 Bonus depreciation; 5 Fiduciary adjustment; "
    "6 Installment gain election (nonresident); 7 Financial institution losses; 8 Wellness credit adjustment; 9 Tribal member loss; 10 Research expense add-back")
SUBTRACTIONS = form_lines(
    "1 U.S. government interest; 2 State and local refunds; 3 Social security and railroad; 5 Military pay; 6 Military survivor annuities; "
    "7 MainePERS pick-up contributions; 8 529 contributions; 9 Fiduciary adjustment; 10 Depreciation recapture; 11 Medical cannabis expenses; "
    "12 Adult use cannabis expenses; 13 NOL recapture; 14 FAME loan repayment; 15 Health care loan payments; 16 Municipal senior benefits; "
    "17 Family development account; 18 Maine municipal bond interest; 19 Work opportunity wages; 20 Vessel construction fund; 21 Financial institution income; "
    "22 Affordable housing recapture; 23 Timberland gain; 24 Business interest recapture; 25 Tribal member income; 26 Other subtractions")
PENSIONS = rows(("person", "Person", "text"), ("military", "Military retirement pay"), ("other", "Other eligible pensions"),
                ("social_security", "Social security and railroad, total"), limit=2)
NR = record(("maine", "Line 1b: Maine-source income"), ("non_maine", "Line 1c: non-Maine-source income"), ("adjustments", "Federal adjustments, total"),
            ("non_maine_adjustments", "Line 3: or non-Maine adjustments, if known"), ("additions", "Line 5a: non-Maine additions"),
            ("subtractions", "Line 5b: non-Maine subtractions"))
OTHER = rows(("place", "Jurisdiction", "text"), ("income", "Income taxed there"), ("tax", "Tax there, after credits"))
FAIRNESS = record(("total_income", "Line 2a: federal total income"), ("benefits", "Line 2b: untaxed social security"), ("exempt_interest", "Line 2c: tax-exempt interest"),
                  ("losses", "Line 2d: loss add-backs"), ("dependents", "1040ME line 13a", "count"))


def schedules_1(additions, subtractions, pensions=()):
    """Schedules 1A and 1S; returns lines named A1..A11 and S1..S27."""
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
    total = ZERO
    for row in pensions:
        n = lambda k: nonneg(F, "pension " + k.replace("_", " "), row.get(k) or "0")
        total += n("military") + min(n("other"), max(ZERO, Decimal(48216) - n("social_security")))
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
    """Schedule PTFC/STFC lines 2a-3 and 17 for a full-year resident."""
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
