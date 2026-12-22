"""Form 8621 (Rev. December 2025): QEF (Part III), mark-to-market (Part IV) and section 1291 (Part V).

Sources (pinned, data/irs-niche-2025-pdf-sha256.json): f8621--2025.pdf and i8621--2025.pdf (lines 15a-16f,
the daily allocation of an excess distribution over the holding period, and the table of highest section 1
rates for 1987-2025).

Built for a calendar-year individual (the printed section 1 rates) with amounts in U.S. dollars and one
block of shares. Line 16f interest under section 6621 is not computed: it is entered. Not built: elections
D-H, corporate rates, currency translation, Part VI and printing.
"""
import datetime
from decimal import Decimal, ROUND_HALF_UP

from taxora.diagnostics import refuse
from taxora.niche_inputs import ZERO, amount, require_reviewed

FORM = "Form 8621"
SOURCES = {
    "f8621--2025.pdf": "9c063d71a970eff604d9c3f05449422f86fbe29d99407282a87d94fc6c10a2d0",
    "i8621--2025.pdf": "f16061fd6ddd952a39f986bab7e7c561d25de61d2ed40938e5e560b9baba477b",
}
# (first year, last year, highest section 1 rate) as printed in the instructions for line 16c.
RATES = ((1987, 1987, "0.385"), (1988, 1990, "0.28"), (1991, 1992, "0.31"), (1993, 2000, "0.396"),
         (2001, 2001, "0.391"), (2002, 2002, "0.386"), (2003, 2012, "0.35"), (2013, 2017, "0.396"),
         (2018, 2025, "0.37"))


def _cents(value):
    return value.quantize(ZERO, ROUND_HALF_UP)


def _rate(year):
    for first, last, rate in RATES:
        if first <= year <= last:
            return Decimal(rate)
    raise refuse(FORM, "16c", f"No printed highest rate for {year}.", "Use years 1987 to 2025.")


def qef(*, ordinary, capital_gain, reviewed, ordinary_951="0", capital_951="0", distributions="0",
        transferred="0"):
    require_reviewed(FORM, "6a", reviewed)
    v = {line: amount(FORM, line, f"line {line}", value) for line, value in
         (("6a", ordinary), ("6b", ordinary_951), ("7a", capital_gain), ("7b", capital_951),
          ("8b", distributions), ("8c", transferred))}
    if v["6b"] > v["6a"] or v["7b"] > v["7a"]:
        raise refuse(FORM, "6b", "A section 951 portion exceeds the whole share.", "Correct lines 6b and 7b.")
    v["6c"], v["7c"] = v["6a"] - v["6b"], v["7a"] - v["7b"]
    v["8a"] = v["6c"] + v["7c"]
    v["8d"] = v["8b"] + v["8c"]
    v["8e"] = v["8a"] - v["8d"]
    return {"lines": v, "sources": dict(SOURCES)}


def mark_to_market(*, value, basis, unreversed_inclusions, reviewed, disposed=False):
    """Lines 10-12 for stock held at year end, or lines 13-14 when disposed=True."""
    require_reviewed(FORM, "10a", reviewed)
    fmv = amount(FORM, "10a", "fair market value", value)
    adjusted = amount(FORM, "10b", "adjusted basis", basis)
    open_inclusions = amount(FORM, "11", "unreversed inclusions", unreversed_inclusions)
    gain = fmv - adjusted
    loss = max(-gain, ZERO)
    allowed = min(loss, open_inclusions)
    if disposed:
        out = {"13a": fmv, "13b": adjusted, "13c": gain, "14a": open_inclusions, "14b": allowed,
               "14c": loss - allowed}
    else:
        out = {"10a": fmv, "10b": adjusted, "10c": gain, "11": open_inclusions, "12": allowed}
    return {"lines": out, "sources": dict(SOURCES)}


def _date(value, line):
    try:
        return datetime.date.fromisoformat(str(value))
    except ValueError:
        raise refuse(FORM, line, "A date must be YYYY-MM-DD.", "Enter the date.")


def section_1291(*, holding_start, event_date, first_pfic_year, reviewed, distributions="0",
                 prior_distributions=(), gain="0", foreign_taxes=None, interest=None):
    """One distribution year or one disposition. prior_distributions: up to the three preceding years."""
    require_reviewed(FORM, "15a", reviewed)
    start, end = _date(holding_start, "16a"), _date(event_date, "16a")
    if end.year != 2025 or start > end:
        raise refuse(FORM, "16a", "The event must be in 2025 and not before the holding period.", "Fix the dates.")
    a = amount(FORM, "15a", "current year distributions", distributions)
    f = amount(FORM, "15f", "gain or loss", gain, signed=True)
    prior = [amount(FORM, "15b", "prior distributions", p) for p in prior_distributions]
    years_before = min(end.year - start.year, 3)
    out = {"15a": a, "15e2": ZERO, "15f": f}
    if years_before:
        if len(prior) != years_before and a:
            raise refuse(FORM, "15b", f"Enter {years_before} preceding year totals.", "Use 0 for no distribution.")
        out["15b"] = sum(prior, ZERO)
        out["15c"] = _cents(out["15b"] / years_before)
        out["15d"] = _cents(out["15c"] * Decimal("1.25"))
        out["15e1"] = out["15e2"] = max(a - out["15d"], ZERO)
    total = out["15e2"] + max(f, ZERO)
    out.update({"16b": ZERO, "16c": ZERO, "16d": ZERO, "16e": ZERO, "16f": ZERO})
    allocation = {}
    if total:
        days = (end - start).days + 1
        for year in range(start.year, end.year):
            held = (datetime.date(year, 12, 31) - max(start, datetime.date(year, 1, 1))).days + 1
            allocation[year] = _cents(total * held / days)
        allocation[end.year] = total - sum(allocation.values(), ZERO)
        credits, charges = dict(foreign_taxes or {}), dict(interest or {})
        for year, part in allocation.items():
            if year == end.year or year < first_pfic_year:
                out["16b"] += part
                continue
            tax = _cents(part * _rate(year))
            credit = min(amount(FORM, "16d", "foreign tax", credits.get(year, "0")), tax)
            out["16c"] += tax
            out["16d"] += credit
            if tax > credit:
                if year not in charges:
                    raise refuse(FORM, "16f", f"Enter the section 6621 interest for {year}.", "Figure it and enter it.")
                out["16f"] += amount(FORM, "16f", "interest", charges[year])
        out["16e"] = out["16c"] - out["16d"]
    return {"lines": out, "allocation": allocation, "sources": dict(SOURCES)}
