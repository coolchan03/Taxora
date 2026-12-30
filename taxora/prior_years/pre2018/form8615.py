"""Form 8615 for tax years 2010-2017: tax for certain children with unearned income.

Sources (official, pinned in data/irs-2010-2017-pdf-sha256.json under
references/federal/irs/YEAR):
- f8615--YEAR.pdf, lines 1-18; i8615--YEAR.pdf:
  line 2 threshold if the child did not itemize: $1,900 (2010-2012), $2,000
  (2013-2014), $2,100 (2015-2017). If the child itemized, line 2 is the larger
  of that threshold or $950 (2010-2012), $1,000 (2013-2014) or $1,050
  (2015-2017) plus the directly connected Schedule A investment expenses.
  line 3 = line 1 - line 2, stop if zero or less; line 4 = child's taxable
  income; line 5 = smaller of lines 3 and 4, stop if zero.
  line 8 = 5 + 6 + 7; line 9 = tax on line 8 at the parent's status; line 10 =
  parent's tax (without AMT, Form 4972/8814/8885 or education recapture); line 11 =
  line 9 - line 10; line 12a = 5 + 7, line 12b = 5 / 12a, line 13 = line 11 x line
  12b (or line 11 if line 7 is zero); line 14 = 4 - 5; line 15 = tax on line 14 at
  the child's status (zero if lines 4 and 5 are equal); line 16 = 13 + 15; line 17 =
  tax on line 4 at the child's status; line 18 = larger of 16 or 17.

The year tax functions in engine.py apply that year's own Tax Table / Tax
Computation Worksheet and QDCGT rate thresholds. The QDCGT, Schedule D Tax
Worksheet and Schedule J routes (the check boxes on lines 9, 10, 15 and 17) and
Form 2555 are refused because those routes are not built for 2010-2017.
"""
from __future__ import annotations

from decimal import Decimal

ZERO = Decimal("0.00")
RATIO = Decimal("0.000001")
YEARS = tuple(range(2010, 2018))

# f8615--YEAR.pdf line 2 and i8615--YEAR.pdf Line 2.
THRESHOLDS = {2010: Decimal("1900.00"), 2011: Decimal("1900.00"), 2012: Decimal("1900.00"),
              2013: Decimal("2000.00"), 2014: Decimal("2000.00"),
              2015: Decimal("2100.00"), 2016: Decimal("2100.00"), 2017: Decimal("2100.00")}
ITEMIZED_BASES = {2010: Decimal("950.00"), 2011: Decimal("950.00"), 2012: Decimal("950.00"),
                  2013: Decimal("1000.00"), 2014: Decimal("1000.00"),
                  2015: Decimal("1050.00"), 2016: Decimal("1050.00"), 2017: Decimal("1050.00")}

SOURCE_FILES = {
    2010: {"f8615--2010.pdf": "dcd1e122383fc5e0c8b265d12529e766ae298a82a806b3c611e5daadf4f29c3a",
           "i8615--2010.pdf": "ebef9a3d5f9a970bde7a9609887f6a5adf1e3fbea969fd5c1c6724121d2eb523"},
    2011: {"f8615--2011.pdf": "1e117a3fff80cabfdf9e59d2d2b299f877a67f78c577a7d98df617e60828072b",
           "i8615--2011.pdf": "b55b678167fe5dd9ee590a660449cdb5e7d4ce99f136e118f9093599e7b52aeb"},
    2012: {"f8615--2012.pdf": "0da025b05d549cc8fa52902ed646a61ecd98da3bf6788ee2ea63335cabe5569c",
           "i8615--2012.pdf": "39eebd72259a879019d0f9dbbfedde1b60ed2f8fa7657f5bcd8212a65f592669"},
    2013: {"f8615--2013.pdf": "ebc9d5fae1b546302f03acfa577f444337bf00388b7bd5b7bcf7453feab4c1f8",
           "i8615--2013.pdf": "a0885f78d352b6e14893af51ea98e71d6d7cd384a9a56c7c712644c121318bc1"},
    2014: {"f8615--2014.pdf": "05cac3400cc6ebeb87f413be64e91ba078d164d642d3d2f042d25a42223ccd92",
           "i8615--2014.pdf": "38415560a0b818b7bd5e2c332b291f67161950e556b550e81ed8cfc088430f76"},
    2015: {"f8615--2015.pdf": "9c154401403828b4f563f1f97e2aed087b2c221403fe08ca4d878c8e31211d74",
           "i8615--2015.pdf": "70242d63496f5db647abde8749f9a857031bbaa559217556b7fee319a363ef2f"},
    2016: {"f8615--2016.pdf": "290cc22a22c0f0bd25e359438ac4b1eb0d673c066283d3e42dfa8fe7cbcf40b7",
           "i8615--2016.pdf": "c2a938392e5f2600a27d9cabfe7624c0bdde6b5afd97a662b0a35d2ce33af5d1"},
    2017: {"f8615--2017.pdf": "c12431ab7d7086c385e4c80cdf96d3068adf5a274c38f4a28294729e9ad85827",
           "i8615--2017.pdf": "472347a35c5fc66141cb3ed1e3ba8c82bc0152342202b98bfb6fd599b8e3aa83"},
}


def _engine():
    from . import engine
    return engine


def _bool(value, label):
    if type(value) is not bool:
        raise _engine().PriorYearError(f"Form 8615 {label} must be true or false.")
    return value


def form8615(*, tax_year, parent_status, child_status, unearned_income, child_taxable_income,
             parent_taxable_income, parent_tax, other_children_line5="0",
             child_itemized=False, itemized_investment_expenses="0",
             checked_qdcgt=False, checked_schedule_d=False, checked_schedule_j=False,
             form_2555=False):
    """Figure Form 8615 lines 1-18 for a child for tax years 2010-2017.

    Returns ``lines`` with Decimal values, ``tax`` = line 18 (or ``None`` when a
    stop line applies), ``stopped`` with the stop reason (or ``None``), and the
    official threshold/itemized base used. The caller supplies reviewed line 1,
    line 4 (normally the child's taxable income), line 6 and line 10 amounts.
    """
    e = _engine()
    if type(tax_year) is not int or tax_year not in YEARS:
        raise e.PriorYearError(f"Form 8615 is built for 2010-2017, not {tax_year!r}.")
    for label, status in (("parent_status", parent_status), ("child_status", child_status)):
        if status not in e.STATUSES:
            raise e.PriorYearError(f"Form 8615 {label} must be single, mfj, mfs, hoh or qss.")
    for label, value in (("child_itemized", child_itemized), ("checked_qdcgt", checked_qdcgt),
                         ("checked_schedule_d", checked_schedule_d), ("checked_schedule_j", checked_schedule_j),
                         ("form_2555", form_2555)):
        _bool(value, label)

    l1 = e.money(unearned_income, what="Form 8615 line 1 unearned/investment income")
    threshold = THRESHOLDS[tax_year]
    base = ITEMIZED_BASES[tax_year]
    expenses = e.money(itemized_investment_expenses, what="Form 8615 line 2 itemized investment expenses")
    if child_itemized:
        l2 = max(threshold, base + expenses)
    else:
        if expenses != ZERO:
            raise e.PriorYearError("Form 8615 itemized_investment_expenses applies only when child_itemized is true.")
        l2 = threshold
    lines = {"1": l1, "2": l2}
    l3 = e.cents(l1 - l2)
    lines["3"] = max(ZERO, l3)
    if l3 <= ZERO:
        return {"tax_year": tax_year, "filing_status": child_status, "parent_status": parent_status,
                "lines": lines, "tax": None, "stopped": "line 3 is zero or less",
                "threshold": threshold, "itemized_base": base,
                "sources": dict(SOURCE_FILES[tax_year])}

    l4 = e.money(child_taxable_income, what="Form 8615 line 4 child's taxable income")
    l5 = min(max(ZERO, l3), l4)
    lines.update({"4": l4, "5": l5})
    if l5 == ZERO:
        return {"tax_year": tax_year, "filing_status": child_status, "parent_status": parent_status,
                "lines": lines, "tax": None, "stopped": "line 5 is zero",
                "threshold": threshold, "itemized_base": base,
                "sources": dict(SOURCE_FILES[tax_year])}

    if form_2555:
        raise e.PriorYearError("Form 8615 Form 2555 / 2555-EZ rules are not built for 2010-2017.")
    if checked_qdcgt or checked_schedule_d or checked_schedule_j:
        route = ("Qualified Dividends and Capital Gain Tax Worksheet" if checked_qdcgt else
                 "Schedule D Tax Worksheet" if checked_schedule_d else "Schedule J (Form 1040)")
        raise e.PriorYearError(
            f"Form 8615 {route} route is not built for 2010-2017; do not check that box and do not "
            "use this engine when that route applies.")

    l6 = e.money(parent_taxable_income, what="Form 8615 line 6 parent's taxable income")
    l7 = e.money(other_children_line5, what="Form 8615 line 7 other children's line 5 amounts")
    l8 = e.cents(l5 + l6 + l7)
    l9 = e.tax(tax_year, parent_status, l8)
    l10 = e.money(parent_tax, what="Form 8615 line 10 parent's tax")
    l11 = e.cents(l9 - l10)
    lines.update({"6": l6, "7": l7, "8": l8, "9": l9, "10": l10, "11": l11})
    if l7 == ZERO:
        l13 = l11
    else:
        l12a = e.cents(l5 + l7)
        l12b = (l5 / l12a).quantize(RATIO)
        l13 = e.cents(l11 * l12b)
        lines.update({"12a": l12a, "12b": l12b})
    l14 = e.cents(l4 - l5)
    l15 = ZERO if l14 == ZERO else e.tax(tax_year, child_status, l14)
    l16 = e.cents(l13 + l15)
    l17 = e.tax(tax_year, child_status, l4)
    l18 = max(l16, l17)
    lines.update({"13": l13, "14": l14, "15": l15, "16": l16, "17": l17, "18": l18})
    return {"tax_year": tax_year, "filing_status": child_status, "parent_status": parent_status,
            "lines": lines, "tax": l18, "stopped": None,
            "threshold": threshold, "itemized_base": base,
            "sources": dict(SOURCE_FILES[tax_year])}
