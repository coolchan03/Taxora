"""New Jersey 2025 individual and fiduciary-adjacent schedules: NJ-BUS-1, NJ-BUS-2, NJ-COJ, NJ-DOP, NJ-HCC and NJ-2210.

Official pinned sources (references/state-local/US-NJ/2025, SHA-256 in data/nj-2025-sources-sha256.json):
  resbus1-2025.pdf, resbus2-2025.pdf, schedulenjcoj-2025.pdf, schedulenjdop-wcc-2025.pdf, schedule-njhcc-2025.pdf,
  2210-2025.pdf, and 1040i.pdf (2025 NJ-1040 booklet pages 12-41: schedule instructions, Worksheet L and the tax table).

Schedule NJ-BUS-1 (booklet pages 16-18): Part I line 4 = list of business profits (losses netted);
  Part II lines 4/5 = partnership income and pass-through business alternative income tax; Part III lines 4/5 the same
  for S corporations; Part IV line 4 = rents, royalties, patents and copyrights. A loss makes no entry on NJ-1040.
Schedule NJ-BUS-2 (form, lines 1-12): 6a/6b = column totals (5b subtracts the 2024 loss carryforward); 7 = 6a;
  8 = 6b if positive else zero; 9 = 7 - 8 (not below zero); 10 = 50%; 11 = 9 x 50% (NJ-1040 line 35);
  12 = the 6b loss carried to 2026.
Schedule NJ-COJ (booklet pages 31-34): 1 = income taxed by both; 2 = income subject to NJ tax (line 29);
  3 = 1 / 2 as a percentage carried to seven decimal places; 4 = taxable income (line 39); 5a = Worksheet H line 1;
  line 5 column A = Worksheet H deduction, column B = 0; 6 = 4 - 5; 7 = tax on 6 (tax table under $100,000, rate
  schedule from $100,000); 8 = 7 x line 3; 9a = tax paid to the other jurisdiction; 9 = lesser of 8 and 9a.
  Column A is completed only when the filer is eligible for a property tax benefit.
Schedule NJ-DOP (booklet pages 12-14): line 1 = gain (loss) on each listed transaction (sales price minus basis and
  expense); line 2 capital gain distributions; line 3 other net gains; line 4 = total netted, zero if a loss
  (NJ-1040 line 19). Six transaction rows fit the form.
Schedule NJ-HCC and Worksheet L (booklet pages 38-41): Part I 4 = 1 + 2 + 3; 5 = $10,000 (single/MFS) or $20,000;
  6 = 4 - 5; 7 = 6 x 2.5%, prorated for part-year residents. Part II (no coverage): 1 = adults x $695, 2 = children
  x $347.50, 4 = lesser of 3 or $2,085, 6 = greater of 4 and 7, 7 = household cap, 8 = lesser of 6 and 7.
  Part III (partial coverage): missing months x $57.92 (adults) or $28.96 (children), flat cap $2,085, income
  percentage by uncovered household months, household cap; payment = lesser of line 11 and line 12. Part-year
  residents prorate Part I line 7 and Part II line 3; the booklet gives no part-year Part III adjustment, so a
  part-year household with partial coverage is refused. Household caps: 1 $4,908; 2 $9,816; 3 $14,724; 4 $19,632;
  5 or more $24,540. A full year of coverage, Get Covered NJ enrollment, or line 29 income at or below the threshold
  gives no payment. The payment is rounded to whole dollars for NJ-1040 line 53c; worksheet lines keep cents.
Form NJ-2210 (pinned form and instructions): Part I lines 1-13 in four columns (April 15, June 16, September 15, 2025
  and January 15, 2026); line 4a = 80% of line 1 (two-thirds for qualified farmers), 4b = 2024 tax, 5 = lesser of 4a
  and 4b divided by four; line 6 = withholding and estimated payments per period; lines 7-13 carry overpayments and
  underpayments. Part II: line 14 = cumulative payments; lines 15-18 = Exceptions 1-4 (25/50/75/100% of prior-year
  tax; tax on prior-year gross income less current exemptions at 2025 rates less the NJ-COJ credit; annualized 2025
  income at 4, 2.4 and 1.5 with 20/40/60%; actual 2025 taxable income over 3, 5 and 8 months at 90% for the first
  three columns). Interest (Option 1): each quarter's unpaid balance x 0.018, 0.027, 0.036 and 0.025; no interest for
  a period whose Exception amount is not more than line 14. Line 19 total interest goes on NJ-1040 line 52. A line 3
  under $400 ends the form. Option 2 (late payments) is refused.
Refused: unreviewed input, unknown status, negative amounts, more than three rows on NJ-BUS-1, more than six on NJ-DOP,
  NJ-COJ line 1 above line 2 or column A used without a property tax benefit, bad NJ-HCC months or coverage, and
  late NJ-2210 payments. Entered, not computed: HEZ, sheltered workshop, NJ-WWC and the NJ-2210 Exception 3-4 income
  detail beyond the periods on the worksheets (each period is entered as a number).
"""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from taxora._state_lines import ZERO, count, nonneg, status, whole
from taxora.entry_state_tables import Box, rows, values
from taxora.money import money
from taxora.release_scope import require_state_package
from taxora.state_nj_nj1040 import STATUSES, tax_on_taxable_income
from .diagnostics import refuse

CENT = Decimal("0.01")
_PB1 = "New Jersey NJ-BUS-1"
_PB2 = "New Jersey NJ-BUS-2"
_PCO = "New Jersey Schedule NJ-COJ"
_PDP = "New Jersey Schedule NJ-DOP"
_PHC = "New Jersey Schedule NJ-HCC"
_P22 = "New Jersey NJ-2210"
_SOURCES = ("https://www.nj.gov/treasury/taxation/pdf/other_forms/tgi-ee/2025/resbus1.pdf",
            "https://www.nj.gov/treasury/taxation/pdf/other_forms/tgi-ee/2025/resbus2.pdf",
            "https://www.nj.gov/treasury/taxation/pdf/other_forms/tgi-ee/2025/schedulenjcoj.pdf",
            "https://www.nj.gov/treasury/taxation/pdf/other_forms/tgi-ee/2025/schedulenjdop-wcc.pdf",
            "https://www.nj.gov/treasury/taxation/pdf/other_forms/tgi-ee/2025/schedule-njhcc.pdf",
            "https://www.nj.gov/treasury/taxation/pdf/other_forms/tgi-ee/2025/2210.pdf")

BUS1_BOXES = {"businesses": ("name", "ein", "profit"), "partnerships": ("name", "ein", "income", "ptet"),
              "s_corps": ("name", "ein", "income", "ptet"), "rents": ("name", "ein", "kind", "income")}
ENTRY_TABLES = {
    "businesses": rows(Box("name", "Business name"), Box("ein", "SSN or federal EIN"), Box("profit", "Profit or (loss)"), limit=3),
    "partnerships": rows(Box("name", "Partnership name"), Box("ein", "Federal EIN"), Box("income", "Share of partnership income or (loss)"),
                         Box("ptet", "Share of pass-through business alternative income tax"), limit=3),
    "s_corps": rows(Box("name", "S corporation name"), Box("ein", "Federal EIN"), Box("income", "Pro rata share of S corporation income or (usable loss)"),
                    Box("ptet", "Share of pass-through business alternative income tax"), limit=3),
    "rents": rows(Box("name", "Source of income or loss"), Box("ein", "SSN or federal EIN"), Box("kind", "Type (1 rental real estate, 2 royalties, 3 patents, 4 copyrights)"),
                  Box("income", "Income or (loss)"), limit=3),
    "transactions": rows(Box("description", "Kind of property and description"), Box("date_acquired", "Date acquired (mm/dd/yyyy)"),
                         Box("date_sold", "Date sold (mm/dd/yyyy)"), Box("gross_sales_price", "Gross sales price"),
                         Box("basis_and_expense", "Cost or other basis and expense of sale"), limit=6),
    "members": rows(Box("adult", "Age 18 or older (1 = yes, 0 = under 18)", "bool"),
                    Box("months_covered", "Months with minimum essential coverage or an exemption", "count"), limit=0),
    "estimated_payments": values("Estimated tax paid by each payment due date (April, June, September, January)", limit=4),
    "withholding_by_period": values("Tax withheld by payment due date (blank = one-fourth of withholding each period)", limit=4),
    "annualized_income": values("Gross income for 1/1-3/31, 1/1-5/31 and 1/1-8/31", limit=3),
    "annualized_coj_credit": values("Part of the NJ-COJ credit for each of the three annualized periods", limit=3),
    "period_taxable_income": values("NJ taxable income for the 3, 5 and 8-month periods", limit=3),
    "period_coj_credit": values("Part of the NJ-COJ credit for the 3, 5 and 8-month periods", limit=3),
}
ENTRY_CAPTIONS = {"tax": "Line 1: 2025 tax (NJ-1040 line 50)", "withholding": "Line 2: NJ tax withheld (line 55)",
                  "property_tax_credit": "Line 2: property tax credit (line 56)", "other_credits": "Line 2: other credits (lines 58-65)",
                  "prior_year_tax": "Line 4b: 2024 tax (leave blank if no 2024 return)", "current_exemptions": "Line 30 exemptions",
                  "current_coj_credit": "Line 44 credit for taxes paid to other jurisdictions",
                  "prior_year_gross_income": "Exception 2 worksheet line 1: 2024 NJ gross income",
                  "property_tax_benefit": "Eligible for a property tax deduction or credit (complete column A)",
                  "worksheet_h_line_1": "Box 5a: Worksheet H line 1", "property_tax_deduction": "Line 5 column A: Worksheet H line 2",
                  "other_jurisdiction_tax_paid": "Box 9a: income or wage tax paid to the other jurisdiction",
                  "income_taxed_by_both": "Line 1: income taxed by both New Jersey and the other jurisdiction",
                  "nj_income": "Line 2: income subject to tax by New Jersey", "taxable_income": "Line 4: taxable income (NJ-1040 line 39)",
                  "capital_gain_distributions": "Line 2: capital gain distributions", "other_net_gains": "Line 3: other net gains",
                  "line_27_total_income": "Part I line 1: NJ-1040 line 27 total income",
                  "tax_exempt_interest": "Part I line 2: NJ-1040 line 16b tax-exempt interest",
                  "dependent_income": "Part I line 3: dependents' income and tax-exempt interest",
                  "line_29_income": "NJ-1040 line 29 income (at or below the threshold means no payment)",
                  "enrolled_get_covered": "Get Covered New Jersey enrollment waives the payment (line 53b)",
                  "months_nj_resident": "Months as a New Jersey resident",
                  "late_payments": "A payment was late (Option 2 is not built)"}


def _signed(p, label, v):
    return whole(money(v))


def _rows(p, value, allowed, limit, label):
    if value is None:
        return []
    if not isinstance(value, (list, tuple)):
        raise refuse("State NJ Schedules", "n/a", f"{p} {label} must be a list of rows.", "Use the row boxes.")
    out = []
    for i, row in enumerate(value, 1):
        if not isinstance(row, dict) or set(row) - set(allowed):
            raise refuse("State NJ Schedules", "n/a", f"{p} {label} row {i} must use only the named boxes.", "Use the row boxes.")
        if not any(str(v).strip() for v in row.values()):
            continue
        out.append(row)
    if len(out) > limit:
        raise refuse("State NJ Schedules", "n/a", f"{p} {label} has room for {limit} rows; attach a statement for the rest.", "Use the statement for extra rows.")
    return out


def compute_nj_bus1(*, businesses=(), partnerships=(), s_corps=(), rents=(), reviewed=False):
    """2025 Schedule NJ-BUS-1 Parts I-IV."""
    require_state_package("NJ")
    if not reviewed:
        raise refuse("State NJ Schedules", "n/a", f"{_PB1} input must be reviewed.", "Review the schedule inputs first.")
    s = {}
    for part, key, value, amount_key, ptet_key in (("p1", "businesses", businesses, "profit", None),
                                                   ("p2", "partnerships", partnerships, "income", "ptet"),
                                                   ("p3", "s_corps", s_corps, "income", "ptet"),
                                                   ("p4", "rents", rents, "income", None)):
        rows_ = _rows(_PB1, value, BUS1_BOXES[key], 3, "Part " + part[1])
        total = ptet_total = ZERO
        for i, row in enumerate(rows_, 1):
            amount = _signed(_PB1, f"{part} row {i}", row.get(amount_key) or "0")
            s[f"{part}_{i}"] = amount
            total += amount
            if ptet_key:
                p = nonneg(_PB1, f"{part} row {i} PTET share", row.get(ptet_key) or "0")
                s[f"{part}_{i}_ptet"] = p
                ptet_total += p
            if key == "rents":
                kind = str(row.get("kind") or "").strip()
                if kind not in {"1", "2", "3", "4"}:
                    raise refuse("State NJ Schedules", "n/a", f"{_PB1} Part IV row {i} type must be 1, 2, 3 or 4.", "Enter the type number.")
        s[f"{part}_4"] = total
        if ptet_key:
            s[f"{part}_5"] = ptet_total
    s["nj1040_18"] = max(ZERO, s["p1_4"])
    s["nj1040_21"] = max(ZERO, s["p2_4"])
    s["nj1040_22"] = max(ZERO, s["p3_4"])
    s["nj1040_23"] = max(ZERO, s["p4_4"])
    s["nj1040_63"] = s["p2_5"] + s["p3_5"]
    s["sources"] = _SOURCES
    return s


def compute_nj_bus2(*, business_regular="0", business_alternative="0", partnership_regular="0", partnership_alternative="0",
                    s_corp_regular="0", s_corp_alternative="0", rents_regular="0", rents_alternative="0",
                    loss_carryforward="0", reviewed=False):
    """2025 Schedule NJ-BUS-2 lines 1-12."""
    require_state_package("NJ")
    if not reviewed:
        raise refuse("State NJ Schedules", "n/a", f"{_PB2} input must be reviewed.", "Review the schedule inputs first.")
    s = {}
    for prefix, regular, alternative in (("1", business_regular, business_alternative), ("2", partnership_regular, partnership_alternative),
                                         ("3", s_corp_regular, s_corp_alternative), ("4", rents_regular, rents_alternative)):
        s[prefix + "a"] = nonneg(_PB2, f"line {prefix}a", regular)
        s[prefix + "b"] = _signed(_PB2, f"line {prefix}b", alternative)
    s["5b"] = nonneg(_PB2, "line 5b loss carryforward", loss_carryforward)
    s["6a"] = s["1a"] + s["2a"] + s["3a"] + s["4a"]
    s["6b"] = s["1b"] + s["2b"] + s["3b"] + s["4b"] - s["5b"]
    s["7"] = s["6a"]
    s["8"] = max(ZERO, s["6b"])
    s["9"] = max(ZERO, s["7"] - s["8"])
    s["10"] = Decimal("0.50")
    s["11"] = whole(s["9"] * s["10"])
    s["12"] = max(ZERO, -s["6b"])
    s["sources"] = _SOURCES
    return s


def compute_nj_coj(*, filing_status, income_taxed_by_both="0", nj_income="0", taxable_income="0",
                   property_tax_benefit=False, worksheet_h_line_1="0", property_tax_deduction="0",
                   other_jurisdiction_tax_paid="0", reviewed=False):
    """2025 Schedule NJ-COJ lines 1-9, columns A and B."""
    require_state_package("NJ")
    if not reviewed:
        raise refuse("State NJ Schedules", "n/a", f"{_PCO} input must be reviewed.", "Review the schedule inputs first.")
    status(_PCO, filing_status, STATUSES)
    both = nonneg(_PCO, "line 1", income_taxed_by_both)
    nj = nonneg(_PCO, "line 2", nj_income)
    taxable = nonneg(_PCO, "line 4", taxable_income)
    paid = nonneg(_PCO, "box 9a", other_jurisdiction_tax_paid)
    if both > nj:
        raise refuse("State NJ Schedules", "line 1", f"{_PCO} line 1 cannot exceed line 2.", "Reduce line 1 or increase line 2.")
    if nj <= 0 and both > 0:
        raise refuse("State NJ Schedules", "line 2", f"{_PCO} line 2 must be more than zero when line 1 is more than zero.", "Enter line 29 from Form NJ-1040.")
    if not property_tax_benefit and (nonneg(_PCO, "box 5a", worksheet_h_line_1) or nonneg(_PCO, "line 5 column A", property_tax_deduction)):
        raise refuse("State NJ Schedules", "Column A", f"{_PCO}: complete column A only when eligible for a property tax benefit.", "Clear box 5a and column A, or check eligibility.")
    share = (both / nj).quantize(Decimal("0.0000001"), rounding=ROUND_HALF_UP) if nj > 0 else ZERO
    s = {"1": both, "2": nj, "3": share * 100, "4a": taxable, "4b": taxable}
    tax_b = tax_on_taxable_income(filing_status=filing_status, taxable_income=str(taxable))
    s["6b"] = taxable
    s["7b"] = tax_b
    s["8b"] = whole(tax_b * share)
    s["box9a"] = paid
    s["9b"] = min(s["8b"], paid)
    if property_tax_benefit:
        h1 = nonneg(_PCO, "box 5a", worksheet_h_line_1)
        deduction = nonneg(_PCO, "line 5 column A", property_tax_deduction)
        if deduction > taxable:
            raise refuse("State NJ Schedules", "line 5 column A", f"{_PCO} line 5 column A cannot exceed line 4.", "Reduce the deduction.")
        s["box5a"] = h1
        s["5a_col"] = deduction
        s["6a"] = taxable - deduction
        tax_a = tax_on_taxable_income(filing_status=filing_status, taxable_income=str(taxable - deduction))
        s["7a"] = tax_a
        s["8a"] = whole(tax_a * share)
        s["9a"] = min(s["8a"], paid)
    s["credit_b"] = s["9b"]
    if property_tax_benefit:
        s["credit_a"] = s["9a"]
    s["sources"] = _SOURCES
    return s


def compute_nj_dop(*, transactions=(), capital_gain_distributions="0", other_net_gains="0", reviewed=False):
    """2025 Schedule NJ-DOP lines 1-4."""
    require_state_package("NJ")
    if not reviewed:
        raise refuse("State NJ Schedules", "n/a", f"{_PDP} input must be reviewed.", "Review the schedule inputs first.")
    tx = _rows(_PDP, transactions, ("description", "date_acquired", "date_sold", "gross_sales_price", "basis_and_expense"), 6, "line 1")
    s, total = {}, ZERO
    for i, row in enumerate(tx, 1):
        gross = nonneg(_PDP, f"row {i} gross sales price", row.get("gross_sales_price") or "0")
        basis = nonneg(_PDP, f"row {i} basis and expense", row.get("basis_and_expense") or "0")
        s[f"1_{i}"] = gross - basis
        total += s[f"1_{i}"]
    s["1"] = total
    s["2"] = nonneg(_PDP, "line 2", capital_gain_distributions)
    s["3"] = _signed(_PDP, "line 3", other_net_gains)
    net = total + s["2"] + s["3"]
    s["4"] = max(ZERO, net)
    s["sources"] = _SOURCES
    return s


def _cents(p, label, v):
    m = money(v) if not isinstance(v, Decimal) else v.quantize(CENT, rounding=ROUND_HALF_UP)
    if m < 0:
        raise refuse("State NJ Schedules", label, f"{p} {label} cannot be negative.", "Enter zero or a positive amount.")
    return m.quantize(CENT, rounding=ROUND_HALF_UP)


def _flag(v):
    if isinstance(v, bool):
        return v
    text = str(v).strip().lower()
    if text in ("1", "true", "yes", "y"):
        return True
    if text in ("0", "false", "no", "n", ""):
        return False
    raise refuse("State NJ Schedules", "members", "Adult box must be yes or no.", "Use 1 for 18 or older, 0 for under 18.")


def compute_nj_hcc(*, filing_status, line_27_total_income="0", tax_exempt_interest="0", dependent_income="0", members=(),
                   months_nj_resident=12, line_29_income=None, enrolled_get_covered=False, reviewed=False):
    """2025 Worksheet L / Schedule NJ-HCC shared responsibility payment."""
    require_state_package("NJ")
    if not reviewed:
        raise refuse("State NJ Schedules", "n/a", f"{_PHC} input must be reviewed.", "Review the worksheet inputs first.")
    status(_PHC, filing_status, STATUSES)
    months = count(_PHC, "months as a New Jersey resident", months_nj_resident, 12)
    if not months:
        raise refuse("State NJ Schedules", "months", f"{_PHC} needs at least one month as a New Jersey resident.", "Enter 1 to 12 months.")
    if not isinstance(members, (list, tuple)):
        raise refuse("State NJ Schedules", "members", f"{_PHC} members must be a list of rows.", "Use the member boxes.")
    people = []
    for i, row in enumerate(members, 1):
        if not isinstance(row, dict) or set(row) - {"adult", "months_covered"}:
            raise refuse("State NJ Schedules", "members", f"{_PHC} member row {i} must use the adult and months_covered boxes.", "Use the member boxes.")
        if not any(str(v).strip() for v in row.values()):
            continue
        adult = _flag(row.get("adult", ""))
        covered = row.get("months_covered", "0")
        if isinstance(covered, str) and covered.strip() == "":
            covered = "0"
        c = count(_PHC, f"member {i} months covered", covered, 12)
        if c > months:
            raise refuse("State NJ Schedules", "members", f"{_PHC} member {i} cannot have more coverage months than New Jersey resident months ({months}).", "Check the months.")
        people.append((adult, c))
    if not people:
        raise refuse("State NJ Schedules", "members", f"{_PHC} needs at least one member of the tax household.", "List the taxpayer and each household member.")
    threshold = Decimal(10000) if filing_status in ("single", "mfs") else Decimal(20000)
    caps = {1: Decimal(4908), 2: Decimal(9816), 3: Decimal(14724), 4: Decimal(19632)}
    cap = caps.get(len(people), Decimal(24540))
    p1_1 = _cents(_PHC, "line 1", line_27_total_income)
    p1_2 = _cents(_PHC, "line 2", tax_exempt_interest)
    p1_3 = _cents(_PHC, "line 3", dependent_income)
    p1_4 = p1_1 + p1_2 + p1_3
    p1_5 = threshold
    p1_6 = max(ZERO, p1_4 - p1_5)
    raw7 = (p1_6 * Decimal("0.025")).quantize(CENT, rounding=ROUND_HALF_UP)
    p1_7 = (raw7 * months / 12).quantize(CENT, rounding=ROUND_HALF_UP) if months < 12 else raw7
    out = {"p1_1": p1_1, "p1_2": p1_2, "p1_3": p1_3, "p1_4": p1_4, "p1_5": p1_5, "p1_6": p1_6, "p1_7": p1_7,
           "household_size": len(people), "household_cap": cap, "months_nj_resident": months, "sources": _SOURCES}
    if enrolled_get_covered:
        out.update({"part": "none", "waived": True, "payment": ZERO})
        return out
    if line_29_income is not None and nonneg(_PHC, "line 29 income", line_29_income) <= threshold:
        out.update({"part": "none", "waived": False, "payment": ZERO})
        return out
    if all(c == months for _a, c in people):
        out.update({"part": "none", "waived": False, "payment": ZERO})
        return out
    adults = sum(1 for a, _c in people if a)
    children = len(people) - adults
    if all(c == 0 for _a, c in people):
        raw3 = Decimal("695.00") * adults + Decimal("347.50") * children
        p3 = (raw3 * months / 12).quantize(CENT, rounding=ROUND_HALF_UP) if months < 12 else raw3
        p2 = {"2_1": Decimal("695.00") * adults, "2_2": Decimal("347.50") * children, "2_3": p3,
              "2_4": min(p3, Decimal(2085)), "2_5": p1_7}
        p2["2_6"] = max(p2["2_4"], p2["2_5"])
        p2["2_7"] = cap
        p2["2_8"] = min(p2["2_6"], p2["2_7"])
        out.update({"part": "II", "waived": False, **p2, "payment": whole(p2["2_8"])})
        return out
    if months < 12:
        raise refuse("State NJ Schedules", "Part III", f"{_PHC}: the 2025 booklet gives no part-year adjustment for Part III; use the online calculator.",
                     "Do not compute partial-coverage Part III for a part-year resident.")
    a_months = a_covered = c_months = c_covered = 0
    for adult, c in people:
        if adult:
            a_months += 12
            a_covered += c
        else:
            c_months += 12
            c_covered += c
    p = {"3_1a": Decimal(a_months), "3_1b": Decimal(a_covered), "3_1c": Decimal(a_months - a_covered),
         "3_1d": (Decimal(a_months - a_covered) * Decimal("57.92")).quantize(CENT, rounding=ROUND_HALF_UP),
         "3_2a": Decimal(c_months), "3_2b": Decimal(c_covered), "3_2c": Decimal(c_months - c_covered),
         "3_2d": (Decimal(c_months - c_covered) * Decimal("28.96")).quantize(CENT, rounding=ROUND_HALF_UP)}
    p["3_3"] = p["3_1d"] + p["3_2d"]
    p["3_4"] = min(p["3_3"], Decimal(2085))
    p["3_5"] = p1_7
    p["3_6"] = Decimal(len(people) * 12)
    p["3_7"] = Decimal(a_covered + c_covered)
    p["3_8"] = p["3_6"] - p["3_7"]
    p["3_9"] = ((p["3_8"] / p["3_6"]) * 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    p["3_10"] = (p1_7 * p["3_8"] / p["3_6"]).quantize(CENT, rounding=ROUND_HALF_UP)
    p["3_11"] = max(p["3_4"], p["3_10"])
    p["3_12"] = cap
    p["3_13"] = min(p["3_11"], p["3_12"])
    out.update({"part": "III", "waived": False, **p, "payment": whole(p["3_13"])})
    return out


def _series(p, label, value, n):
    if value is None:
        return None
    if isinstance(value, dict):
        keys = [str(i) for i in range(1, n + 1)]
        if set(map(str, value)) - set(keys):
            raise refuse("State NJ Schedules", label, f"{p} {label} has an unknown box.", f"Use boxes 1 to {n}.")
        raw = [value.get(k, "0") for k in keys]
    elif isinstance(value, (list, tuple)):
        if len(value) != n:
            raise refuse("State NJ Schedules", label, f"{p} {label} needs {n} amounts.", f"Enter all {n} amounts.")
        raw = list(value)
    else:
        raise refuse("State NJ Schedules", label, f"{p} {label} must be a list of {n} amounts.", f"Enter all {n} amounts.")
    return [nonneg(p, label, v or "0") for v in raw]


def compute_nj_2210(*, filing_status, tax="0", withholding="0", property_tax_credit="0", other_credits="0", prior_year_tax=None,
                    farmer=False, withholding_by_period=None, estimated_payments=None, current_exemptions="0", current_coj_credit="0",
                    prior_year_gross_income=None, prior_year_full_12_months=True, annualized_income=None, annualized_coj_credit=None,
                    period_taxable_income=None, period_coj_credit=None, late_payments=False, reviewed=False):
    """2025 Form NJ-2210 lines 1-19, Option 1 interest."""
    require_state_package("NJ")
    if not reviewed:
        raise refuse("State NJ Schedules", "n/a", f"{_P22} input must be reviewed.", "Review the form inputs first.")
    status(_P22, filing_status, STATUSES)
    if late_payments:
        raise refuse("State NJ Schedules", "Option 2", f"{_P22}: a late payment needs the Option 2 interest rate schedule, which is not built.", "Use Option 2 by hand.")
    line1 = nonneg(_P22, "line 1", tax)
    line2 = nonneg(_P22, "lines 55-56", withholding) + nonneg(_P22, "line 56", property_tax_credit) + nonneg(_P22, "lines 58-65", other_credits)
    line3 = line1 - line2
    if line3 < 400:
        return {"1": line1, "2": line2, "3": line3, "19": ZERO, "complete": False, "sources": _SOURCES}
    s = {"1": line1, "2": line2, "3": line3}
    s["4a"] = whole(line1 * (Decimal(2) / 3 if farmer else Decimal("0.8")))
    if prior_year_tax is not None:
        s["4b"] = nonneg(_P22, "line 4b", prior_year_tax)
        required = min(s["4a"], s["4b"])
    else:
        required = s["4a"]
    s["5"] = line5 = whole(required / 4)
    for col in "abcd":
        s["5" + col] = line5
    est = _series(_P22, "estimated payments", estimated_payments, 4) or [ZERO] * 4
    if withholding_by_period is not None:
        w = _series(_P22, "withholding by period", withholding_by_period, 4)
        line6 = [whole(w[i]) + est[i] for i in range(4)]
    else:
        w = nonneg(_P22, "withholding", withholding)
        line6 = [whole(w / 4 + est[i]) for i in range(4)]
    for i, col in enumerate("abcd"):
        s["6" + col] = line6[i]
    prev_under = prev_over = ZERO
    for i, col in enumerate("abcd"):
        s["7" + col] = prev_over
        s["8" + col] = line8 = line6[i] + prev_over
        s["9" + col] = prev_under
        s["10" + col] = line10 = max(ZERO, line8 - prev_under)
        s["11" + col] = line11 = max(ZERO, prev_under - line8) if line10 == 0 else ZERO
        s["12" + col] = line12 = max(ZERO, line5 - line10)
        s["13" + col] = line13 = max(ZERO, line10 - line5)
        prev_under, prev_over = line11 + line12, line13
    line14 = []
    running = ZERO
    for i, col in enumerate("abcd"):
        running += line6[i]
        line14.append(running)
        s["14" + col] = running
    exceptions = []      # (row key, [amount per column])
    if prior_year_tax is not None and prior_year_full_12_months:
        exceptions.append(("15", [whole(s["4b"] * p) for p in (Decimal("0.25"), Decimal("0.5"), Decimal("0.75"), Decimal(1))]))
    if prior_year_gross_income is not None:
        ex2 = nonneg(_P22, "current exemptions", current_exemptions)
        coj = nonneg(_P22, "current NJ-COJ credit", current_coj_credit)
        base = max(ZERO, nonneg(_P22, "2024 NJ gross income", prior_year_gross_income) - ex2)
        net = max(ZERO, tax_on_taxable_income(filing_status=filing_status, taxable_income=str(base)) - coj)
        exceptions.append(("16", [whole(net * p) for p in (Decimal("0.25"), Decimal("0.5"), Decimal("0.75"), Decimal(1))]))
    if annualized_income is not None:
        ai = _series(_P22, "annualized income", annualized_income, 3)
        ac = _series(_P22, "annualized NJ-COJ credit", annualized_coj_credit, 3) or [ZERO] * 3
        ex = nonneg(_P22, "current exemptions", current_exemptions)
        row = []
        for j, (period, factor, pct) in enumerate(zip(ai, (Decimal(4), Decimal("2.4"), Decimal("1.5")), (Decimal("0.2"), Decimal("0.4"), Decimal("0.6")))):
            base = max(ZERO, whole(period * factor - ex))
            net = max(ZERO, tax_on_taxable_income(filing_status=filing_status, taxable_income=str(base)) - ac[j])
            row.append(whole(net * pct))
        exceptions.append(("17", row + [None]))
    if period_taxable_income is not None:
        ti = _series(_P22, "period taxable income", period_taxable_income, 3)
        tc = _series(_P22, "period NJ-COJ credit", period_coj_credit, 3) or [ZERO] * 3
        row = []
        for j in range(3):
            net = max(ZERO, tax_on_taxable_income(filing_status=filing_status, taxable_income=str(ti[j])) - tc[j])
            row.append(whole(net * Decimal("0.9")))
        exceptions.append(("18", row + [None]))
    for key, row in exceptions:
        for col, value in zip("abcd", row):
            if value is not None:
                s[key + col] = value
    waived = []
    for i, col in enumerate("abcd"):
        thresholds = [row[i] for _key, row in exceptions if row[i] is not None]
        waived.append(any(line14[i] >= t for t in thresholds))
    total = ZERO
    balance = ZERO
    multipliers = (Decimal("0.018"), Decimal("0.027"), Decimal("0.036"), Decimal("0.025"))
    for i, col in enumerate("abcd"):
        due = line5 + balance
        balance = due - line6[i]
        interest = whole(balance * multipliers[i]) if balance > 0 and not waived[i] else ZERO
        total += interest
        s["interest_" + col] = interest
    s["19"] = total
    s["complete"] = True
    s["exceptions_met"] = waived
    s["sources"] = _SOURCES
    return s
