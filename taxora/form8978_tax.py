"""Form 8978 lines 6 and 7 figured from the corrected taxable income, where Taxora has the year's rules.

Sources: Instructions for Form 8978 (Rev. December 2024), lines 6 and 7: line 6 is the corrected income tax
with a statement showing how it was figured, under the instructions for the partner's return for that year;
line 7 is the corrected alternative minimum tax, including the Schedule A adjustments, with a statement.

Individual partner, affected year 2016 through 2025 (the earliest years the centralized
audit regime reaches) (a calendar year ending December 31): line 6 is the
tax on line 5 from that year's Tax Table, Tax Computation Worksheet or Qualified Dividends and Capital Gain
Tax Worksheet (`individual_regular_tax.preferential_tax` for 2024 and 2025, from those years' Instructions
for Form 1040; `prior_years.engine.qualified_dividends_tax` for 2016-2023, each from its own year's
i1040gi and Tax Table; Form 1040 line 16, line 11a for 2018). The corrected qualified dividends and the worksheet's line 3 net capital gain are
reviewed inputs. Taxora refuses a year that needs the Schedule D Tax Worksheet (28% rate gain or
unrecaptured section 1250 gain), Form 8615, Form 8814 or Form 4972, because those parts of line 16 are not
figured here. Line 7 is Form 6251 line 11 from `amt_6251.amt_2024` or `amt_2025` with the corrected inputs
the caller gives (line 10 regular tax included).

Corporate partner, tax year ending on or after December 31, 2018: line 6 is 21% of line 5 (section 11(b)
as amended by Public Law 115-97, Form 1120 Schedule J line 1a). Corporate AMT was repealed for those years,
so line 7 stays a reviewed input (the corporate alternative minimum tax of Form 4626 for years after 2022
is not figured here).
"""
import datetime
from decimal import Decimal

from .individual_payroll import guided, shape, cents, usd, rate
from . import individual_regular_tax as irt
from . import amt_6251
from .prior_years import engine as prior

INDIVIDUAL = ("kind", "filing_status", "qualified_dividends", "net_capital_gain",
              "schedule_d_tax_worksheet_needed", "other_line16_taxes")
CORPORATION = ("kind",)
YEARS = (2024, 2025)
# The centralized audit regime reaches only partnership years beginning after November 2, 2015 (by election
# under 26 CFR 301.9100-22 for those beginning before 2018), so a calendar-year partner's affected year is 2016
# or later even though the prior-year engine goes back further.
PRIOR_YEARS = tuple(y for y in prior.YEARS if y >= 2016)


def _refuse(what, msg, fix):
    raise guided("Form 8978", what, msg, fix)


def income_tax(spec, line5, year_end, column):
    """Return (line 6 in cents, statement) for a computed line 6 spec."""
    what = f"Column {column} line 6"
    if type(spec) is not dict or spec.get("kind") not in ("individual", "corporation"):
        _refuse(what, "A computed line 6 is a record with kind individual or corporation.",
                "Enter line 6 as an amount, or as a record with kind individual or corporation.")
    taxable = max(0, line5)
    if spec["kind"] == "corporation":
        shape(spec, CORPORATION)
        if year_end < datetime.date(2018, 12, 31):
            _refuse(what, "The 21% corporate rate applies to tax years beginning after December 31, 2017; "
                    "a year ending before December 31, 2018 may straddle that date.",
                    "Enter line 6 as a reviewed amount for this year.")
        tax = rate(taxable, 21, 100)
        return tax, {"method": "corporate_rate_21_percent", "line5": usd(line5), "tax": usd(tax),
                     "source": "26 U.S.C. 11(b); Form 1120 Schedule J line 1a"}
    shape(spec, INDIVIDUAL)
    if year_end.year not in YEARS + PRIOR_YEARS or (year_end.month, year_end.day) != (12, 31):
        _refuse(what, "Taxora figures an individual's line 6 only for calendar years 2016 through 2025.",
                "Enter line 6 as a reviewed amount with its statement for this year.")
    if spec["schedule_d_tax_worksheet_needed"] is not False or spec["other_line16_taxes"] is not False:
        _refuse(what, "This year's tax needs the Schedule D Tax Worksheet or another Form 1040 line 16 tax "
                "(Form 8814, Form 4972 or Form 8615), which Taxora does not figure here.",
                "Enter line 6 as a reviewed amount with its statement, or set both flags to false when "
                "neither applies.")
    qd = cents(spec["qualified_dividends"])
    ncg = cents(spec["net_capital_gain"])
    try:
        if year_end.year in YEARS:
            tax, trace = irt.preferential_tax(taxable, qd, ncg, spec["filing_status"], year_end.year)
        else:
            figured = prior.qualified_dividends_tax(year_end.year, spec["filing_status"], usd(taxable),
                                                    usd(qd), usd(ncg))
            tax = int((figured * 100).to_integral_value())
            trace = {"method": "qualified_dividends_capital_gain_tax_worksheet" if qd or ncg
                     else "tax_table_or_tax_computation_worksheet", "engine": "prior_years"}
    except ValueError as e:
        _refuse(what, f"Line 6 couldn't be figured: {e}",
                "Check the filing status and the corrected qualified dividends and net capital gain.")
    return tax, {"method": trace["method"], "tax_year": year_end.year, "filing_status": spec["filing_status"],
                 "line5": usd(line5), "qualified_dividends": usd(qd), "net_capital_gain": usd(ncg),
                 "tax": usd(tax), "trace": trace,
                 "source": f"Instructions for Form 1040 ({year_end.year}), line 16"}


def alternative_minimum_tax(spec, year_end, column):
    """Return (line 7 in cents, statement) for a computed line 7 spec: Form 6251 line 11."""
    what = f"Column {column} line 7"
    if type(spec) is not dict or spec.get("kind") != "individual_form_6251":
        _refuse(what, "A computed line 7 is a record with kind individual_form_6251.",
                "Enter line 7 as an amount, or as a record with kind individual_form_6251.")
    if year_end.year not in YEARS or (year_end.month, year_end.day) != (12, 31):
        _refuse(what, "Taxora figures an individual's Form 6251 only for calendar years 2024 and 2025 here.",
                "Enter line 7 as a reviewed amount with its statement for this year.")
    args = {k: v for k, v in spec.items() if k != "kind"}
    fn = amt_6251.amt_2025 if year_end.year == 2025 else amt_6251.amt_2024
    try:
        out = fn(**args)
    except TypeError:
        _refuse(what, f"The Form 6251 ({year_end.year}) record has missing or unknown fields.",
                f"Give the corrected Form 6251 ({year_end.year}) inputs that Taxora's Form 6251 takes.")
    except ValueError as e:
        _refuse(what, f"Form 6251 couldn't be figured: {e}", "Correct the Form 6251 inputs.")
    amt = int((Decimal(out["line11"]) * 100).to_integral_value())
    line10 = f"{Decimal(str(args['regular_tax'])):.2f}"
    return amt, {"method": "form_6251_line_11", "tax_year": year_end.year, "form_6251": out, "line10": line10,
                 "tax": usd(amt), "source": f"Form 6251 ({year_end.year}) and its instructions"}
