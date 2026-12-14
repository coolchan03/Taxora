"""Form 1120-H, U.S. Income Tax Return for Homeowners Associations.

Built from the year's Form 1120-H and its instructions (see the package's
``sources``). Exempt function income stays out of gross income; only
income outside it (lines 1-7) is taxed, less directly connected deductions
(lines 9-15) and the $100 specific deduction, at the flat rate (30%, or 32%
for timeshare associations). No net operating loss deduction is allowed.

The association must also meet the 60% gross income test and the 90%
expenditure test and elect each year by filing; failing either test is a
critical diagnostic, because the association then can't use this form.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path

from ..coverage import CoverageEntry, CoverageLevel
from ..diagnostics import Diagnostic, Severity
from ..graph import MISSING, ComputedNode, Evaluation, Graph, InputNode
from ..money import Money
from ._packages import load_json, years_with

__all__ = ["HOA_TYPES", "load", "build_graph", "diagnostics", "due_date", "coverage_entries"]

HOA_TYPES = ("condominium", "residential", "timeshare")
FILE = "hoa_1120h.json"
V = "1"

INCOME_LINES = ["line1_dividends", "line2_interest", "line3_rents", "line4_royalties", "line5_capital_gain",
                "line6_form4797", "line7_other_income"]
DEDUCTION_LINES = ["line9_salaries", "line10_repairs", "line11_rents", "line12_taxes", "line13_interest",
                   "line14_depreciation", "line15_other_deductions"]
PAYMENT_LINES = ["line23a_prior_overpayment", "line23b_estimates", "line23c_form7004", "line23d_form2439",
                 "line23e_form4136", "line23f_elective_payment"]
INPUTS = ["association_type", "itemB_exempt_function_income", "itemC_qualifying_expenditures",
          "itemD_total_expenditures", "itemE_tax_exempt_interest", "line21_credits"] + INCOME_LINES + \
    DEDUCTION_LINES + PAYMENT_LINES


def load(year: int, directory: Path | None = None) -> tuple[dict, str]:
    data, pkg = load_json(year, FILE, directory=directory)
    if data["tax_year"] != year or data["form"] != "1120-H":
        raise ValueError("package does not hold Form 1120-H for this year")
    return data, pkg.package_hash


def build_graph(year: int) -> Graph:
    d, h = load(year)
    form = d["sources"][f"f1120h-{year}"]
    rate = {"timeshare": Decimal(d["rate"]["timeshare"])}
    default_rate = Decimal(d["rate"]["default"])
    specific = Money(d["specific_deduction"]["amount"])

    def total(*xs):
        return Money.sum(xs)

    def tax(kind, ti):
        if kind not in HOA_TYPES:
            return MISSING
        return (ti * rate.get(kind, default_rate)).round_cents()

    def ratio(part, whole):
        return MISSING if whole <= Money(0) else part.ratio(whole)

    c = lambda nid, deps, f, cite, desc="": ComputedNode(nid, tuple(deps), f, cite, V, desc)
    nodes = [InputNode(i) for i in INPUTS] + [
        c("line8_gross_income", INCOME_LINES, total, f"{form}, line 8"),
        c("line16_total_deductions", DEDUCTION_LINES, total, f"{form}, line 16; IRC §528(d)(1)"),
        c("line17_before_specific", ("line8_gross_income", "line16_total_deductions"), lambda a, b: a - b,
          f"{form}, line 17"),
        c("line18_specific_deduction", (), lambda: specific, d["specific_deduction"]["citation"]),
        c("line19_taxable_income", ("line17_before_specific", "line18_specific_deduction"),
          lambda a, b: (a - b).clamp_floor_zero(), f"{form}, line 19; IRC §528(d)",
          "Never below zero: no net operating loss deduction is allowed (IRC §528(d)(2)(B))"),
        c("line20_tax", ("association_type", "line19_taxable_income"), tax, d["rate"]["citation"]),
        c("line22_total_tax", ("line20_tax", "line21_credits"), lambda t, cr: (t - cr).clamp_floor_zero(),
          f"{form}, line 22"),
        c("line23g_total_payments", PAYMENT_LINES, total, f"{form}, line 23g"),
        c("line24_amount_owed", ("line22_total_tax", "line23g_total_payments"),
          lambda t, p: (t - p).clamp_floor_zero(), f"{form}, line 24"),
        c("line25_overpayment", ("line22_total_tax", "line23g_total_payments"),
          lambda t, p: (p - t).clamp_floor_zero(), f"{form}, line 25"),
        c("gross_income_test_ratio", ("itemB_exempt_function_income", "line8_gross_income"),
          lambda b, g: ratio(b, b + g), d["gross_income_test"]["citation"]),
        c("expenditure_test_ratio", ("itemC_qualifying_expenditures", "itemD_total_expenditures"), ratio,
          d["expenditure_test"]["citation"]),
    ]
    return Graph(nodes, version=f"us-1120h-{year}-{h[:12]}")


def diagnostics(year: int, ev: Evaluation) -> list[Diagnostic]:
    d, _ = load(year)
    out = []
    for node, key, code, label in (("gross_income_test_ratio", "gross_income_test", "HOA_60_PERCENT_TEST",
                                    "exempt function income"),
                                   ("expenditure_test_ratio", "expenditure_test", "HOA_90_PERCENT_TEST",
                                    "qualifying expenditures")):
        value, minimum = ev[node], Decimal(d[key]["minimum"])
        if value is MISSING:
            out.append(Diagnostic(code, Severity.CRITICAL, f"The {label} test can't be worked out yet.", node,
                                  citation=d[key]["citation"]))
        elif value < minimum:
            out.append(Diagnostic(code, Severity.CRITICAL,
                                  f"Only {value:.2%} {label}; at least {minimum:.0%} is required to file Form 1120-H.",
                                  node, citation=d[key]["citation"]))
    if ev["association_type"] not in HOA_TYPES:
        out.append(Diagnostic("HOA_TYPE", Severity.CRITICAL, "Choose the type of association (item A).",
                              "association_type"))
    if ev["line17_before_specific"] is not MISSING and ev["line17_before_specific"] < Money(0):
        out.append(Diagnostic("HOA_LOSS_NOT_CARRIED", Severity.INFO,
                              "Deductions exceed taxable income; the excess can't be carried to another year.",
                              "line17_before_specific", citation="IRC §528(d)(2)(B)"))
    return out


def due_date(year: int, year_end: date) -> date:
    d, _ = load(year)
    months = d["due"]["june_fiscal_month_after"] if year_end.month == 6 else d["due"]["month_after_year_end"]
    m = year_end.month + months
    return date(year_end.year + (m - 1) // 12, (m - 1) % 12 + 1, d["due"]["day"])


def coverage_entries() -> list[CoverageEntry]:
    out = []
    for y in years_with(FILE):
        d, h = load(y)
        out.append(CoverageEntry(y, "US", "1120-H", CoverageLevel.CALCULATES,
                                 tuple(d["sources"].values()) + ("tests/test_us_1120h.py", f"package {h}"),
                                 "Page 1 lines 1-25 and the 60%/90% tests; credits and Schedule D figures are inputs"))
    return out
