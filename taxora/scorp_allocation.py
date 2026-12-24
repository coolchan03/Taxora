"""Reviewed 2024/2025 S-corporation Schedule K-to-K-1 allocation workpaper.

Exact per-share, per-day fractions under IRC 1377(a)(1). Allocation-effective
ownership intervals must already reflect disposition-day rules. No special
elections, S-election changes, fractional shares, AE&P/PTEP, noncash payments,
or shareholder-level loss/stock/debt basis determinations are inferred.

The reviewed printed 2024 and 2025 Form 1120-S Schedule K and Schedule K-1
boxes are identical (f1120s--2024.pdf / i1120s--2024.pdf, f1120ssk--2024.pdf;
the only printed difference is the tax year). 2024 is a leap year, so the
per-day denominator is 366 days.
"""
from datetime import date, timedelta
from fractions import Fraction
from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows, guided

VERSION = "2025.US.1120-S.shareholder-allocation.1"
SCHEMA = "taxora/reviewed-scorp-allocation/1"
RESULT_SCHEMA = "taxora/scorp-allocation-workpaper/1"
SOURCES = {
    "IRC 1377(a)(1)": "https://uscode.house.gov/view.xhtml?req=granuleid:USC-prelim-title26-section1377",
    "Treas. Reg. 1.1377-1": "https://www.govinfo.gov/content/pkg/CFR-2024-title26-vol13/xhtml/CFR-2024-title26-vol13-sec1-1377-1.html",
    "2025 Form 1120-S instructions": "https://www.irs.gov/pub/irs-prior/i1120s--2025.pdf",
}
YEARS = {2024: (date(2024, 1, 1), date(2024, 12, 31), 366),
         2025: (date(2025, 1, 1), date(2025, 12, 31), 365)}
START, END = date(2025, 1, 1), date(2025, 12, 31)
DAY = timedelta(days=1)
DAYS = 365


def _year_range(tax_year):
    if type(tax_year) is not int or tax_year not in YEARS:
        raise guided("Form 1120-S Schedules K-1", "Tax year",
            "Only reviewed calendar-year 2024 and 2025 S-corporation allocations are supported.",
            "Use calendar tax year 2024 or 2025.")
    return YEARS[tax_year]
PRO_RATA = ("1", "2", "3", "4", "5a", "5b", "6", "7", "8a", "8b", "8c", "9", "10", "11",
            "12a", "12b", "12c", "12d", "12e", "13a", "13b", "13c", "13d", "13e", "13f", "13g",
            "15a", "15b", "15c", "15d", "15e", "15f", "16a", "16b", "16c", "16f", "17a", "17b")
ACTUAL = ("16d", "16e")
SIGNED = frozenset(("1", "2", "3", "7", "8a", "8b", "8c", "9", "10",
                    "15a", "15b", "15c", "15d", "15e", "15f"))
ALL_LINES = PRO_RATA + ACTUAL
SCOPE = ("s_status_all_year_reviewed", "eligible_roster_reviewed",
         "single_class_reviewed", "ordinary_allocation_no_elections",
         "allocation_effective_days_reviewed", "complete_schedule_k_inventory_reviewed",
         "cash_only_no_aep_or_ptep_reviewed", "actual_payments_classification_reviewed")
ROOT = ("schema", "tax_year", "client_id", "return_id", "revision_id", "scope",
        "owner_ids", "ownership_periods", "schedule_k", "page1_line22",
        "actual_payments", "unhandled_items")
AMOUNT = ("amount", "source_id", "reviewed")
PERIOD = ("start", "end", "source_id", "reviewed", "outstanding_shares", "holdings")
PAYMENT = ("allocation_id", "source_id", "date", "owner_id", "line", "amount", "reviewed")

def _date(v, tax_year=2025):
    start, end, _ = _year_range(tax_year)
    if type(v) is not str or len(v) != 10:
        raise guided("Form 1120-S Schedules K-1", "Allocation dates",
            "Use a calendar date in YYYY-MM-DD format.",
            "Enter the date as YYYY-MM-DD.")
    try:
        d = date.fromisoformat(v)
    except ValueError:
        raise guided("Form 1120-S Schedules K-1", "Allocation dates",
            "Invalid allocation date.",
            "Enter a real calendar date.") from None
    if d.isoformat() != v or not start <= d <= end:
        raise guided("Form 1120-S Schedules K-1", "Allocation dates",
            "Allocation date is outside the reviewed calendar year.",
            "Use a date inside the tax year.")
    return d

def _shares(v):
    if type(v) is not int or not 1 <= v <= 1_000_000_000:
        raise guided("Form 1120-S Schedules K-1", "Shares",
            "Positive whole shares or units required.",
            "Enter a positive whole number of shares.")
    return v

def _amount(value, signed=False):
    shape(value, AMOUNT)
    reviewed(value["reviewed"])
    ident(value["source_id"])
    return cents(value["amount"], signed=signed)

def _fraction(v):
    return {"numerator": v.numerator, "denominator": v.denominator}

def _weights(q, tax_year=2025):
    start, end, days_in_year = _year_range(tax_year)
    owners = sorted(ident(v) for v in rows(q["owner_ids"], 100))
    if not owners or len(set(owners)) != len(owners):
        raise guided("Form 1120-S Schedules K-1", "Shareholders",
            "Explicit, unique shareholder roster required.",
            "List each shareholder id once in owner_ids.")
    periods = rows(q["ownership_periods"], days_in_year)
    expected = start
    weights = {o: Fraction(0) for o in owners}
    first, last = {}, {}
    evidence = []
    for p in periods:
        shape(p, PERIOD)
        reviewed(p["reviewed"])
        source = ident(p["source_id"])
        a, b = _date(p["start"], tax_year), _date(p["end"], tax_year)
        if a != expected or b < a:
            raise guided("Form 1120-S Schedules K-1", "Ownership periods",
                "Ownership periods must cover the year in order without gaps or overlaps.",
                "Make each period start the day after the prior one, from January 1.")
        outstanding = _shares(p["outstanding_shares"])
        h = p["holdings"]
        if type(h) is not dict or not h or not set(h) <= set(owners):
            raise guided("Form 1120-S Schedules K-1", "Ownership periods",
                "Unknown or missing owner in reviewed period.",
                "Give holdings only for shareholders listed in owner_ids.")
        h = {o: _shares(n) for o, n in h.items()}
        if sum(h.values()) != outstanding:
            raise guided("Form 1120-S Schedules K-1", "Ownership periods",
                "Daily outstanding-share control does not reconcile.",
                "Make the holdings total the outstanding shares for each period.")
        days = (b - a).days + 1
        for o, n in h.items():
            weights[o] += Fraction(n * days, outstanding * days_in_year)
        if a == start:
            first = h
        if b == end:
            last = h
        evidence.append({"start": a.isoformat(), "end": b.isoformat(), "days": days,
                         "source_id": source, "outstanding_shares": outstanding})
        expected = b + DAY
    if expected != end + DAY or sum(weights.values()) != 1 or not all(weights.values()):
        raise guided("Form 1120-S Schedules K-1", "Ownership periods",
            "Full-year ownership coverage and complete allocated roster required.",
            "Cover the whole year and give every listed shareholder an interval with shares.")
    return owners, weights, first, last, evidence

def _allocate(total, weights):
    """Exact fractions; internal largest-remainder cents, stable ID tie break."""
    magnitude = abs(total)
    ideal = {o: magnitude * f for o, f in weights.items()}
    base = {o: v.numerator // v.denominator for o, v in ideal.items()}
    remaining = magnitude - sum(base.values())
    order = sorted(weights, key=lambda o: (-(ideal[o] - base[o]), o))
    for o in order[:remaining]:
        base[o] += 1
    if total < 0:
        return {o: -n for o, n in base.items()}
    return base

def _allocate_dividends(ordinary, qualified, weights):
    """Constrained largest-remainder apportionment of nested positive amounts."""
    oi = {o: ordinary * w for o, w in weights.items()}
    qi = {o: qualified * w for o, w in weights.items()}
    ob = {o: v.numerator // v.denominator for o, v in oi.items()}
    qb = {o: v.numerator // v.denominator for o, v in qi.items()}
    o_left, q_left = ordinary - sum(ob.values()), qualified - sum(qb.values())
    reserved = set()
    # If the floors are equal, rounding qualified up requires ordinary up.
    # Cap that group at the available ordinary rounding slots; the other
    # qualified recipients have sufficient headroom in their ordinary floors.
    for o in sorted(weights, key=lambda x: (-(qi[x] - qb[x]), x)):
        if not q_left:
            break
        if qi[o] == qb[o]:
            continue
        if qb[o] == ob[o]:
            if len(reserved) == o_left:
                continue
            reserved.add(o)
        qb[o] += 1
        q_left -= 1
    for o in reserved:
        ob[o] += 1
    o_left -= len(reserved)
    for o in sorted(weights, key=lambda x: (-(oi[x] - ob[x]), x)):
        if not o_left:
            break
        if o in reserved or oi[o] == ob[o]:
            continue
        ob[o] += 1
        o_left -= 1
    if q_left or o_left or any(qb[o] > ob[o] for o in weights):
        raise guided("Form 1120-S Schedules K-1", "Lines 5a and 5b",
            "Dividend allocation rounding failed to reconcile.",
            "Check the dividend amounts; qualified must allocate within ordinary.")
    return ob, qb

def calculate(q, expected_digest):
    shape(q, ROOT)
    tax_year = q["tax_year"]
    if q["schema"] != SCHEMA or type(tax_year) is not int or tax_year not in YEARS:
        raise guided("Form 1120-S Schedules K-1", "Schema and tax year",
            "Only reviewed calendar-year 2024 and 2025 S-corporation allocations are supported.",
            "Use the S corporation allocation schema with tax_year 2024 or 2025.")
    if type(expected_digest) is not str or digest(q) != expected_digest:
        raise guided("Form 1120-S Schedules K-1", "Source digest",
            "Reviewed S-corporation allocation digest mismatch.",
            "Recompute the digest from the reviewed request, or restore the request that matches it.")
    for key in ("client_id", "return_id", "revision_id"):
        ident(q[key])
    shape(q["scope"], SCOPE)
    for key in SCOPE:
        reviewed(q["scope"][key])
    owners, weights, first, last, periods = _weights(q, tax_year)
    shape(q["schedule_k"], ALL_LINES)
    k = {line: _amount(q["schedule_k"][line], line in SIGNED) for line in ALL_LINES}
    if k["5b"] > k["5a"]:
        raise guided("Form 1120-S Schedules K-1", "Lines 5a and 5b",
            "Qualified dividends cannot exceed ordinary dividends.",
            "Lower line 5b to no more than line 5a.")
    p1 = _amount(q["page1_line22"], signed=True)
    amounts = {line: _allocate(k[line], weights) for line in PRO_RATA if line != "5a"}
    # Joint apportionment preserves both totals and the subset relationship
    # while limiting both allocations to the floor or ceiling of exact cents.
    amounts["5a"], amounts["5b"] = _allocate_dividends(k["5a"], k["5b"], weights)
    actual = {line: {o: 0 for o in owners} for line in ACTUAL}
    payment_refs = {o: [] for o in owners}
    seen_alloc, seen_src = set(), set()
    for p in rows(q["actual_payments"], 10000):
        shape(p, PAYMENT)
        reviewed(p["reviewed"])
        allocation, source = ident(p["allocation_id"]), ident(p["source_id"])
        o = ident(p["owner_id"])
        line = p["line"]
        if o not in actual["16d"] or type(line) is not str or line not in ACTUAL:
            raise guided("Form 1120-S Schedules K-1", "Line 16d and payments",
                "Actual payment must name a reviewed shareholder and a supported payment line.",
                "Name a listed shareholder and a supported payment line.")
        if allocation in seen_alloc or source in seen_src:
            raise guided("Form 1120-S Schedules K-1", "Actual payments",
                "Duplicate actual payment allocation or source.",
                "Use each allocation and source_id once.")
        seen_alloc.add(allocation)
        seen_src.add(source)
        d = _date(p["date"], tax_year)
        n = cents(p["amount"])
        if n == 0:
            raise guided("Form 1120-S Schedules K-1", "Actual payments",
                "Use an empty reviewed payment inventory for no transactions.",
                "Remove the zero payment and supply an empty list if there were none.")
        actual[line][o] += n
        payment_refs[o].append({"allocation_id": allocation, "source_id": source,
                                "date": d.isoformat(), "line": line, "amount": usd(n)})
    amounts.update(actual)
    unhandled, seen_items = [], set()
    for u in rows(q["unhandled_items"], 1000):
        shape(u, ("item_id", "source_id", "reviewed"))
        reviewed(u["reviewed"])
        key, source = ident(u["item_id"]), ident(u["source_id"])
        if key in seen_items or key in ALL_LINES:
            raise guided("Form 1120-S Schedules K-1", "Unhandled items",
                "Unhandled item identifiers must be unique and not duplicate supported lines.",
                "Give each item_id a unique value that is not a supported line.")
        seen_items.add(key)
        unhandled.append({"item_id": key, "source_id": source})
    diagnostics = []
    controls = {}
    def control(name, calculated, independent, source, code):
        diff = calculated - independent
        controls[name] = {"calculated": usd(calculated), "reviewed": usd(independent),
                          "difference": usd(diff), "source_id": source}
        if diff:
            diagnostics.append({"code": code, "severity": "critical", "field": name,
                                "difference": usd(diff), "message": "Reviewed source totals disagree; resolve before posting."})
    control("1120-S.22/K.1", k["1"], p1, q["page1_line22"]["source_id"], "SCORP.ORDINARY_INCOME_MISMATCH")
    for line in ALL_LINES:
        control("K." + line, sum(amounts[line].values()), k[line],
                q["schedule_k"][line]["source_id"], "SCORP.ALLOCATION_MISMATCH")
    matched = not diagnostics
    result = {}
    for o in owners:
        result[o] = {"allocation_fraction": _fraction(weights[o]),
                     "allocation_percent_exact": _fraction(100 * weights[o]),
                     "first_allocation_day_shares": first.get(o, 0),
                     "last_allocation_day_shares": last.get(o, 0),
                     "box_candidates": {line: usd(amounts[line][o]) for line in ALL_LINES},
                     "rounding_difference_cents": {line: _fraction(amounts[line][o] - k[line] * weights[o])
                                                    for line in PRO_RATA},
                     "actual_payment_evidence": payment_refs[o]}
    if unhandled:
        diagnostics.append({"code": "SCORP.UNHANDLED_ITEMS", "severity": "critical",
                            "message": "Additional reviewed Schedule K items require separate treatment."})
    diagnostics.append({"code": "1120-S.RETURN_INCOMPLETE", "severity": "critical",
                        "message": "Partial K-1 allocation workpaper. Basis, activity statements, elections, other forms and filing remain unverified."})
    sources = dict(SOURCES)
    version = VERSION
    if tax_year == 2024:
        version = "2024.US.1120-S.shareholder-allocation.1"
        sources["2024 Form 1120-S instructions"] = "https://www.irs.gov/pub/irs-prior/i1120s--2024.pdf"
        sources.pop("2025 Form 1120-S instructions", None)
    return {"schema": RESULT_SCHEMA, "version": version, "tax_year": tax_year,
            "client_id": q["client_id"], "return_id": q["return_id"], "revision_id": q["revision_id"],
            "input_digest": expected_digest, "schedule_k_candidates": {line: usd(k[line]) for line in ALL_LINES},
            "owners": result, "ownership_period_evidence": periods, "controls": controls,
            "unhandled_items": unhandled, "component_reconciled": matched, "diagnostics": diagnostics,
            "sources": sources, "rounding_policy": "Review-only conserved cents; nested dividend amounts jointly rounded; government rounding not implemented.",
            "can_finalize": False, "can_file": False, "can_efile": False}
