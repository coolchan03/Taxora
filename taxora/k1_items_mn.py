"""Schedule K-1 (Form 1065) items M and N for 2025.

Source: 2025 Partner's Instructions for Schedule K-1 (Form 1065),
irs.gov/pub/irs-prior/i1065sk1--2025.pdf (read 2026-12-14):
- Item M: if the partner contributed property with a built-in gain or loss during the tax
  year, the partnership checks "Yes" and attaches "a statement showing the property
  contributed, the date of the contribution, and the amount of any built-in gain or
  loss." The built-in gain or loss "is the difference between the FMV of the property and
  your adjusted basis in the property at the time it was contributed." "If you
  contributed more than 10 properties on a single date during the tax year, the statement
  may instead show the number of properties contributed on that date, the total amount
  of built-in gain, and the total amount of built-in loss."
- Item N: the partner's "net unrecognized section 704(c) gain or loss both at the
  beginning and at the end of the partnership's tax year"; "The partnership can use any
  reasonable method"; the balances are reported "on an aggregate net basis" while
  records are kept "on a property-by-property basis."

This module builds item M and its statement from the reviewed contributions, and item N
as the aggregate net of reviewed per-property balances; which reasonable method the
balances follow is a reviewed attestation. `item_n_from_traditional` gives one
contributed property's balances for its contributor from a section704c_traditional
result (book value less tax basis), the property-by-property record the note calls for.
"""
from datetime import date

from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows

SOURCE = "2025 Partner's Instructions for Schedule K-1 (Form 1065), items M and N"
ROOT = ("tax_year", "tax_year_begin", "tax_year_end", "partner_id", "contributions", "summarize_dates",
        "section_704c_balances", "reasonable_method", "source_id", "reviewed")
CONTRIBUTION = ("property_id", "description", "contribution_date", "fair_market_value", "adjusted_basis")
BALANCE = ("property_id", "beginning", "end")
METHOD = ("description", "reviewed")


def _day(v, label):
    try:
        d = date.fromisoformat(v) if type(v) is str else None
    except ValueError:
        d = None
    if d is None or d.isoformat() != v:
        raise WorkpaperError(f"{label} must be a YYYY-MM-DD date.")
    return d


def calculate(q, expected_digest):
    """Return items M and N for one partner."""
    if type(expected_digest) is not str or digest(q) != expected_digest:
        raise WorkpaperError("K-1 items M and N input changed after review.")
    shape(q, ROOT)
    reviewed(q["reviewed"])
    ident(q["source_id"])
    if q["tax_year"] != 2025:
        raise WorkpaperError("K-1 items M and N support tax year 2025 only.")
    start, end = _day(q["tax_year_begin"], "Tax year start"), _day(q["tax_year_end"], "Tax year end")
    if not start <= end:
        raise WorkpaperError("The tax year must end on or after it begins.")
    pid = ident(q["partner_id"])

    by_date, seen = {}, set()
    for c in rows(q["contributions"], 5000):
        shape(c, CONTRIBUTION)
        prop = ident(c["property_id"])
        if prop in seen:
            raise WorkpaperError("Duplicate contributed property.")
        seen.add(prop)
        if type(c["description"]) is not str or not c["description"].strip() or len(c["description"]) > 200:
            raise WorkpaperError("Describe each contributed property.")
        when = _day(c["contribution_date"], "Contribution date")
        if not start <= when <= end:
            raise WorkpaperError("Item M covers property contributed during the tax year.")
        big = cents(c["fair_market_value"]) - cents(c["adjusted_basis"])
        by_date.setdefault(when.isoformat(), []).append((prop, c["description"].strip(), big))
    summarize = q["summarize_dates"]
    if type(summarize) is not list or any(type(d) is not str for d in summarize) or len(set(summarize)) != len(summarize):
        raise WorkpaperError("summarize_dates must be a list of distinct dates.")
    statement = []
    for when in sorted(by_date):
        props = [p for p in by_date[when] if p[2] != 0]
        if when in summarize:
            if len(by_date[when]) <= 10:
                raise WorkpaperError("Only more than 10 properties contributed on one date may be summarized.")
            statement.append({"contribution_date": when, "number_of_properties": len(by_date[when]),
                              "total_built_in_gain": usd(sum(g for *_, g in props if g > 0)),
                              "total_built_in_loss": usd(-sum(g for *_, g in props if g < 0))})
        else:
            statement += [{"property_id": p, "description": d, "contribution_date": when,
                           "built_in_gain_or_loss": usd(g)} for p, d, g in props]
    if set(summarize) - set(by_date):
        raise WorkpaperError("A summarized date has no contributions.")
    item_m = any(g != 0 for props in by_date.values() for *_, g in props)

    begin = finish = 0
    ids = set()
    for b in rows(q["section_704c_balances"], 5000):
        shape(b, BALANCE)
        prop = ident(b["property_id"])
        if prop in ids:
            raise WorkpaperError("Enter each property's section 704(c) balance once.")
        ids.add(prop)
        begin += cents(b["beginning"], signed=True)
        finish += cents(b["end"], signed=True)
    if ids:
        m = q["reasonable_method"]
        shape(m, METHOD)
        reviewed(m["reviewed"])
        if type(m["description"]) is not str or not m["description"].strip():
            raise WorkpaperError("Name the reasonable method used for item N.")
    elif q["reasonable_method"] is not None:
        raise WorkpaperError("A reasonable method is given only with section 704(c) balances.")
    return {"tax_year": 2025, "partner_id": pid,
            "item_m_yes": item_m, "item_m_statement": statement if item_m else [],
            "item_n": ({"beginning": usd(begin), "end": usd(finish)} if ids else None),
            "item_n_method": (q["reasonable_method"]["description"].strip() if ids else None),
            "review": ["Item N is reported on an aggregate net basis; keep the property-by-property records."],
            "source": SOURCE}


def item_n_from_traditional(property_id, book_value_start, tax_basis_start, result):
    """One property's beginning and ending item N balance for its contributor.

    Uses book value less tax basis, all of which the contributor carries under the
    traditional, curative or remedial result of section704c_traditional.traditional_year.
    """
    if type(result) is not dict or "built_in_gain_end" not in result:
        raise WorkpaperError("A section 704(c) year result is required.")
    begin = cents(book_value_start) - cents(tax_basis_start)
    end = int(result["built_in_gain_end"] * 100)
    return {"property_id": ident(property_id), "beginning": usd(begin), "end": usd(end)}
