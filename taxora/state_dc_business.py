"""District of Columbia 2025 Form D-20 (corporation franchise tax), Form D-30 (unincorporated business franchise tax), Schedule UB (credits),
Form D-65 (partnership return) and Form D-40B (nonresident request for refund).

Sources (pinned in data/dc-2025-sources-sha256.json): the 2025 D-20 and D-30 booklets, the D-65 form and the D-40B form from otr.cfo.dc.gov.
  Franchise tax is 8.25% of DC taxable income; the minimum tax is $250, or $1,000 when DC gross receipts are over $1,000,000.
  Contributions are limited to 15% of net income before them. Losses from 2018 and later offset at most 80% of income before losses.
  D-30: owner salaries at most 30% of line 31, and a $5,000 exemption prorated by days. The factor has six decimals, truncated.
Readings: earlier losses are used before later ones. The exemption is not more than the income left after owner salaries. Without receipts the
  factor is 1 (all business in DC). A financial institution averages the receipts and payroll factors.
Refused: unreviewed input, DC receipts above total receipts, related-party amounts above the payment, more than 366 days, credits not listed for
  the return, a credit to 2026 above the overpayment.
Entered, not computed: the DC gross receipts worksheet, the loss schedules, D-2220 interest, credit computations and Form D-20CR.
Not built: combined reports, high technology company rules, balance sheets and book reconciliations, D-30 Schedule J.
"""
from decimal import Decimal, ROUND_DOWN

from taxora._state_lines import Sheet, ZERO, count, form_lines, nonneg, signed, whole
from taxora.entry_state_tables import grid
from taxora.release_scope import require_state_package
from .diagnostics import refuse

RATE, CONTRIBUTION_LIMIT, LATER_LOSS_LIMIT, SALARY_LIMIT = Decimal("0.0825"), Decimal("0.15"), Decimal("0.8"), Decimal("0.3")
MINIMUM_TAX, LARGE_MINIMUM_TAX, LARGE_RECEIPTS, EXEMPTION = Decimal(250), Decimal(1000), Decimal(1000000), Decimal(5000)
_INCOME = ("1 Gross receipts less returns; 4 Dividends; 5 Interest; 6 Gross rental income; 7 Gross royalties; 8a Net capital gain or loss;"
           " 8b Ordinary gain or loss (Form 4797); 9 Gain deferred for a federal opportunity fund; 10 Other income or loss")
_PAYMENTS = ("41a Paid with extension; 41b Paid with original return (amended); 41c Estimated payments; 42 Refund requested on original return")
_COLUMNS = (("t", "Total"), ("d", "In DC"))
ENTRY_TABLES = {
    "corporation_income": form_lines(_INCOME.replace(" 4 Dividends;", "")), "business_income": form_lines(_INCOME),
    "cost_of_goods": form_lines("1 Beginning inventory; 2 Merchandise bought; 3 Salaries and wages; 4 Other costs; 6 Ending inventory"),
    "business_cost_of_goods": form_lines("1 Beginning inventory; 2a Purchases; 2b Items withdrawn for personal use; 3 Cost of labor;"
                                         " 4 Material and supplies; 5 Other costs; 7 Ending inventory"),
    "dividends": form_lines("t Total dividends; f Subpart F income; w From wholly owned subsidiaries"),
    "corporation_deductions": form_lines("12 Compensation of officers; 13 Salaries and wages; 14 Repairs; 15 Bad debts; 16 Rent; 17 Taxes; 18a Interest;"
                                         " 18b Interest not deductible (related parties); 19 Contributions; 20 Amortization; 21 Depreciation; 22 Depletion;"
                                         " 23a Royalties; 23b Royalties not deductible (related parties); 24 Pension and profit-sharing plans;"
                                         " 25 Gain deferred for a DC opportunity fund; 26 Other deductions"),
    "business_deductions": form_lines("12 Salaries and wages; 13 Repairs; 14 Bad debts; 15a Royalties; 15b Royalties not deductible (related parties);"
                                      " 16 Rent; 17 Taxes; 18a Interest; 18b Interest not deductible (related parties); 19 Contributions; 20 Amortization;"
                                      " 21 Depreciation; 22 Gain deferred for a DC opportunity fund; 23 Other deductions"),
    "receipts": grid((("1", "Gross receipts of the business"), ("2", "Financial institution: gross income"), ("3", "Financial institution: compensation")),
                     *_COLUMNS),
    "corporation_credits": form_lines("1 Economic development zone; 2 High technology company (D-20CR); 3 Organ and bone marrow donor; 4 Job growth;"
                                      " 5a Alternative fuel infrastructure; 5b Alternative fuel vehicle conversion; 6 Housing provider;"
                                      " 7 Employer-assisted home purchase; 8 Low-income housing; 11 Small retailer property tax (refundable)"),
    "business_credits": form_lines("13 Economic development zone; 14 Organ and bone marrow donor; 15 Job growth; 16a Alternative fuel infrastructure;"
                                   " 16b Alternative fuel vehicle conversion; 17 Housing provider; 18 Employer-assisted home purchase;"
                                   " 19 Low-income housing; 21 Small retailer property tax (refundable)"),
    "payments": form_lines(_PAYMENTS),
    "partnership_income": form_lines("1 Gross receipts less returns; 2 Cost of goods sold; 4 Income from other partnerships, estates and trusts;"
                                     " 5 Net farm profit or loss; 6 Net gain or loss; 7 Gain deferred for a federal opportunity fund; 8 Other income or loss"),
    "partnership_deductions": form_lines("10 Salaries and wages; 11 Payments to partners; 12 Repairs and maintenance; 13 Bad debts; 14 Rent;"
                                         " 15 Taxes and licenses; 16 Interest; 17 Depreciation; 18 Depletion; 19 Retirement plans;"
                                         " 20 Employee benefit programs; 21 Gain deferred for a DC opportunity fund; 22 Other deductions")}
ENTRY_CAPTIONS = {"cost_of_goods": "Schedule A cost of goods sold", "business_cost_of_goods": "Schedule A cost of goods sold",
                  "dividends": "Schedule B dividends", "receipts": "Schedule F apportionment", "corporation_credits": "Schedule UB credits",
                  "business_credits": "Schedule UB credits", "dc_gross_receipts": "Total DC gross receipts (MTLGR worksheet)"}


def _factor(p, table):
    """Schedule F, keys f1t f1d f1 ... f5; six decimals truncated."""
    f = Sheet(p + " Schedule F", "f").columns(table, dict.fromkeys("123", "td"))
    if f("1t") and (f("2t") or f("3t")):
        raise refuse('State DC Business', '1', f"{p} Schedule F: use line 1, or lines 2 and 3 for a financial institution, not both.", f"{p} Schedule F: use line 1, or lines 2 and 3 for a financial institution, not both.")
    for n in "123":
        if f(n + "d") > f(n + "t"):
            raise refuse('State DC Business', 'n/a', f"{p} Schedule F: the DC amount cannot be more than the total.", f"{p} Schedule F: the DC amount cannot be more than the total.")
        if f(n + "t"):
            f["f" + n] = (f(n + "d") / f(n + "t")).quantize(Decimal("0.000001"), rounding=ROUND_DOWN)
    if "f2" in f or "f3" in f:
        f["f4"] = f("2") + f("3")
        f["f5"] = (f["f4"] / 2).quantize(Decimal("0.000001"), rounding=ROUND_DOWN)
    else:
        f["f5"] = f("1") if "f1" in f else Decimal(1)
    return f


def _net(p, s, first, second, third):
    """Line `third` = amount less the part not deductible."""
    if s(second) > s(first):
        raise refuse('State DC Business', 'see message', f"{p} line {second} cannot be more than line {first}.", f"{p} line {second} cannot be more than line {first}.")
    if first in s:
        s[third] = s(first) - s(second)


def _contributions(s, others):
    if "19" in s:
        s["19"] = min(s["19"], whole(max(s["11"] - others, ZERO) * CONTRIBUTION_LIMIT))


def _finish(p, s, early, later, u, payments, dc_receipts, interest, credit_to_2026):
    """Lines 35 to 48, alike on both returns; line 34 is set."""
    early, later, room = nonneg(p, "earlier losses", early), nonneg(p, "later losses", later), max(s["34"], ZERO)
    used = min(early, room)
    s["35"] = used + min(later, whole(room * LATER_LOSS_LIMIT), room - used)
    s.total("36", "34 -35")
    s["37"], s["38"], s["39"] = whole(max(s["36"], ZERO) * RATE), u[0], nonneg(p, "line 39", dc_receipts)
    s["40"] = max(s["37"] - s["38"], LARGE_MINIMUM_TAX if s["39"] > LARGE_RECEIPTS else MINIMUM_TAX)
    s.typed(payments, "41a 41b 41c 42", label="payment line")
    s["41d"] = u[1]
    s.total("43", "41a 41b 41c 41d")
    s["44"], s["47"] = nonneg(p, "line 44", interest), nonneg(p, "line 47", credit_to_2026)
    owed = s["40"] + s["44"]
    s["45"], s["46"] = max(owed - s["43"], ZERO), max(s["43"] - owed, ZERO)
    if s["47"] > s["46"]:
        raise refuse('State DC Business', '47', f"{p} line 47 cannot be more than the overpayment.", f"{p} line 47 cannot be more than the overpayment.")
    s.total("48", "46 -47")


def _schedule_ub(p, table, first, last, fuel, total, refundable):
    u = Sheet(p + " Schedule UB", "u").typed(table, " ".join(str(n) for n in range(first, last + 1) if n != fuel) + f" {fuel}a {fuel}b {refundable}",
                                             label="credit line")
    if f"u{fuel}a" in u or f"u{fuel}b" in u:
        u[f"u{fuel}"] = u(f"{fuel}a") + u(f"{fuel}b")
    if u:
        u.total(str(total), " ".join(str(n) for n in range(first, last + 1)))
        u[f"u{refundable + 1}"] = u(str(refundable))
    return u, (u(str(total)), u(str(refundable)))


def _ovals(s, lines):
    """The 'fill in if minus' ovals."""
    return {"minus" + n: "X" for n in lines.split() if s(n) < 0}


def compute_dc20(*, corporation_income=None, cost_of_goods=None, other_cost_of_operations=0, dividends=None, corporation_deductions=None,
                 nonbusiness_income="0", nonbusiness_expense=0, receipts=None, other_dc_income="0", losses_before_2018=0, losses_2018_and_later=0,
                 corporation_credits=None, dc_gross_receipts=0, payments=None, estimated_tax_interest=0, credit_to_2026=0, reviewed=False):
    require_state_package("DC")
    p = "DC Form D-20"
    if not reviewed:
        raise refuse('State DC Business', 'n/a', f"{p} input must be reviewed.", f"{p} input must be reviewed.")
    a = Sheet(p + " Schedule A", "a").typed(cost_of_goods, "1 2 3 4 6", label="line")
    if a:
        a.total("5", "1 2 3 4")
        a["a7"] = max(a["a5"] - a("6"), ZERO)
    b = Sheet(p + " Schedule B", "b").typed(dividends, "t f w", label="line")
    if b("f") + b("w") > b("t"):
        raise refuse('State DC Business', 'n/a', f"{p} Schedule B: the deductions cannot be more than the dividends.", f"{p} Schedule B: the deductions cannot be more than the dividends.")
    if b:
        b["bn"] = b("t") - b("f") - b("w")
    s = Sheet(p).typed(corporation_income, "1 5 6 7 9", "8a 8b 10", label="income line")
    s["2"], s["4"] = a("7") + nonneg(p, "cost of operations", other_cost_of_operations), b("n")
    s.total("3", "1 -2")
    s.total("11", "3 4 5 6 7 8a 8b 9 10")
    s.typed(corporation_deductions, "12 13 14 15 16 17 18a 18b 19 20 21 22 23a 23b 24 25 26", label="deduction line")
    _net(p, s, "18a", "18b", "18c")
    _net(p, s, "23a", "23b", "23c")
    lines = "12 13 14 15 16 17 18c 20 21 22 23c 24 25 26"
    _contributions(s, sum((s(n) for n in lines.split()), ZERO))
    s.total("27", lines + " 19")
    s.total("28", "11 -27")
    s["29a"], s["29b"] = signed(nonbusiness_income), nonneg(p, "line 29b", nonbusiness_expense)
    s.total("29c", "29a -29b")
    s.total("30", "28 -29c")
    f = _factor(p, receipts)
    s["31"], s["32"], s["33"] = f["f5"], whole(s["30"] * f["f5"]), signed(other_dc_income)
    s.total("34", "32 33")
    u, credits = _schedule_ub(p, corporation_credits, 1, 8, 5, 9, 11)
    _finish(p, s, losses_before_2018, losses_2018_and_later, credits, payments, dc_gross_receipts, estimated_tax_interest, credit_to_2026)
    out = {**s, **a, **b, **f, **_ovals(s, "3 8a 8b 10 11 28 29a 29c 30 32 33 34 36")}
    return {**out, "schedule_ub": dict(u)} if u else out


def compute_dc30(*, business_income=None, business_cost_of_goods=None, other_cost_of_operations=0, business_deductions=None, nonbusiness_income="0",
                 nonbusiness_expense=0, receipts=None, other_dc_income="0", owner_salaries=0, days_in_dc=365, days_in_year=365, losses_before_2018=0,
                 losses_2018_and_later=0, business_credits=None, dc_gross_receipts=0, payments=None, estimated_tax_interest=0, credit_to_2026=0,
                 reviewed=False):
    require_state_package("DC")
    p = "DC Form D-30"
    if not reviewed:
        raise refuse('State DC Business', 'n/a', f"{p} input must be reviewed.", f"{p} input must be reviewed.")
    a = Sheet(p + " Schedule A", "a").typed(business_cost_of_goods, "1 2a 2b 3 4 5 7", label="line")
    if a("2b") > a("2a"):
        raise refuse('State DC Business', 'n/a', f"{p} Schedule A: items withdrawn cannot be more than purchases.", f"{p} Schedule A: items withdrawn cannot be more than purchases.")
    if a:
        a["a2"] = a("2a") - a("2b")
        a.total("6", "1:5")
        a["a8"] = max(a["a6"] - a("7"), ZERO)
    s = Sheet(p).typed(business_income, "1 4 5 6 7 9", "8a 8b 10", label="income line")
    s["2"] = a("8") + nonneg(p, "cost of operations", other_cost_of_operations)
    s.total("3", "1 -2")
    s.total("11", "3 4 5 6 7 8a 8b 9 10")
    s.typed(business_deductions, "12 13 14 15a 15b 16 17 18a 18b 19 20 21 22 23", label="deduction line")
    _net(p, s, "15a", "15b", "15c")
    _net(p, s, "18a", "18b", "18c")
    lines = "12 13 14 15c 16 17 18c 20 21 22 23"
    _contributions(s, sum((s(n) for n in lines.split()), ZERO))
    s.total("24", lines + " 19")
    s.total("25", "11 -24")
    s["26a"], s["26b"] = signed(nonbusiness_income), nonneg(p, "line 26b", nonbusiness_expense)
    s.total("26c", "26a -26b")
    s.total("27", "25 -26c")
    f = _factor(p, receipts)
    if f("2t") or f("3t"):
        raise refuse('State DC Business', '1', f"{p} Schedule F has only line 1.", f"{p} Schedule F has only line 1.")
    s["28"], s["29"], s["30"] = f["f5"], whole(s["27"] * f["f5"]), signed(other_dc_income)
    s.total("31", "29 30")
    s["32"] = nonneg(p, "line 32", owner_salaries)
    if s["32"] > whole(max(s["31"], ZERO) * SALARY_LIMIT):
        raise refuse('State DC Business', '32', f"{p} line 32 cannot be more than 30% of line 31.", f"{p} line 32 cannot be more than 30% of line 31.")
    year = count(p, "days in year", days_in_year, 366)
    days = count(p, "days in DC", days_in_dc, 366)
    if year not in (365, 366) or days > year:
        raise refuse('State DC Business', 'n/a', f"{p}: enter 365 or 366 days in the year, and not more days in DC.", f"{p}: enter 365 or 366 days in the year, and not more days in DC.")
    s["33a"], s["33"] = days, ZERO
    if s["29"] >= 0:
        s["33"] = min(whole(EXEMPTION * days / year), max(s["31"] - s["32"], ZERO))
    s.total("34", "31 -32 -33")
    u, credits = _schedule_ub(p, business_credits, 13, 19, 16, 20, 21)
    _finish(p, s, losses_before_2018, losses_2018_and_later, credits, payments, dc_gross_receipts, estimated_tax_interest, credit_to_2026)
    out = {**s, **a, **f, **_ovals(s, "3 8a 8b 10 11 25 26a 26c 27 29 30 31 34 36")}
    return {**out, "schedule_ub": dict(u)} if u else out


def compute_dc65(*, partnership_income=None, partnership_deductions=None, receipts_total=0, receipts_dc=0, reviewed=False):
    require_state_package("DC")
    p = "DC Form D-65"
    if not reviewed:
        raise refuse('State DC Business', 'n/a', f"{p} input must be reviewed.", f"{p} input must be reviewed.")
    s = Sheet(p).typed(partnership_income, "1 2 7", "4 5 6 8", label="income line")
    s.total("3", "1 -2")
    s.total("9", "3:8")
    s.typed(partnership_deductions, " ".join(str(n) for n in range(10, 23)), label="deduction line")
    s.total("23", "10:22")
    s.total("24", "9 -23")
    f = _factor(p, {"1": {"t": receipts_total, "d": receipts_dc}} if receipts_total or receipts_dc else None)
    f.pop("f1", None)                                   # the form shows only the resulting factor
    return {**s, **f, **_ovals(s, "3 4 5 6 8 9 24")}


def compute_dc40b(*, tax_withheld=0, estimated_payments=0, reviewed=False):
    require_state_package("DC")
    p = "DC Form D-40B"
    if not reviewed:
        raise refuse('State DC Business', 'n/a', f"{p} input must be reviewed.", f"{p} input must be reviewed.")
    s = Sheet(p)
    s["1"], s["2"] = nonneg(p, "line 1", tax_withheld), nonneg(p, "line 2", estimated_payments)
    s.total("3", "1 2")
    return dict(s)
