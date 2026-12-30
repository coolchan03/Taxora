"""Schedule D (Form 1040) for tax years 2010-2017: capital gains and losses.

Sources (official, pinned in data/irs-2010-2017-pdf-sha256.json under
references/federal/irs/YEAR):
- f1040sd--YEAR.pdf: Schedule D Part I lines 1-7, Part II lines 8/8a-15, Part III
  lines 16-22. Line 16 combines lines 7 and 15. A gain goes to Form 1040 line 13.
  A loss goes to line 21, limited to $3,000 ($1,500 if married filing separately).
- i1040sd--YEAR.pdf: line 21 confirms the $3,000/$1,500 capital loss limit every year
  2010-2017; line 20 says to use the Qualified Dividends and Capital Gain Tax
  Worksheet when lines 18 and 19 are zero, and the Schedule D Tax Worksheet when
  either is nonzero.

Scope and limits:
- Reviewed transaction rows supply proceeds, basis and an optional adjustment;
  gain or loss is proceeds - basis + adjustment. Other reviewed line entries cover
  Schedule D-1 totals, Form 6252/4684/6781/8824, K-1 amounts, capital gain
  distributions and prior-year carryovers.
- 28% rate gain (line 18) and unrecaptured section 1250 gain (line 19) are accepted
  only as zero. The Schedule D Tax Worksheet for those amounts is not built here, so
  a nonzero value is refused instead of figuring tax with the wrong worksheet.
- The Qualified Dividends and Capital Gain Tax Worksheet uses the smaller of lines 15
  and 16 when both are gains, as printed on Schedule D line 20 and the Form 1040
  worksheet line 3. That amount is returned as ``qdcgt_capital_gain``.
"""
from __future__ import annotations

from decimal import Decimal

ZERO = Decimal("0.00")
YEARS = tuple(range(2010, 2018))
CAPITAL_LOSS_LIMIT = Decimal("3000.00")
MFS_CAPITAL_LOSS_LIMIT = Decimal("1500.00")

SOURCE_FILES = {
    2010: {"f1040sd--2010.pdf": "63609f0c94765b48a5823ebb4464aac51df4f5e5712fa0428d5642b594366df8",
           "i1040sd--2010.pdf": "7340f7d09f75efc8942b02c053de34acfc5506d6c4375ba838de97de7a658bb3"},
    2011: {"f1040sd--2011.pdf": "fcc74f76d269c9467cecd005572ab7a4e378ea117f0b3c4e26b6d163ae80144e",
           "i1040sd--2011.pdf": "ce61cd61589b5b4ade89e17e1ace1960e410b409f1030b861883b851b773d918"},
    2012: {"f1040sd--2012.pdf": "0a381019148e533278e5ba728aafee68634061c776d95f3ed1e5dd507d688675",
           "i1040sd--2012.pdf": "c2235d246148d3f900e4954019cd922a376abd4ee1820bbc3515f99909ef5ac6"},
    2013: {"f1040sd--2013.pdf": "1ac1c6343673ef0293e95853d8093cdc0e87a3b1e2a4c0d9fb2b42bc7fe835ec",
           "i1040sd--2013.pdf": "0f160a3c1e4cef8fdf64b95719479b61158d3b02cdd2d7075f69b632689d1a4a"},
    2014: {"f1040sd--2014.pdf": "39ee9bae389a274b44a6fa28f6389b5737b9eb2dcec6fc76378e8eb22df82d20",
           "i1040sd--2014.pdf": "a7a22ef8497c907799763ac7f419e5c7427d6097e479832ebd5fd9762d0da9d8"},
    2015: {"f1040sd--2015.pdf": "6c2dc925fe71bbaa26c5a9bd0f03dc0f8c7e965ba56b5099214a3b49e7ecafef",
           "i1040sd--2015.pdf": "708fd5a8ff04770f0b1af6dbfa2cd160a2527d87b9b0e237c2d0ee87d8d4328f"},
    2016: {"f1040sd--2016.pdf": "e67ef74c4aeb571dd1ed4c6381388f896f769ca30b7e6f517c33a7b496be65b0",
           "i1040sd--2016.pdf": "fd7356aaaf03bdb3abfea48fac95f4347ea2d9cc821039004e43d06bebc22153"},
    2017: {"f1040sd--2017.pdf": "2829aef13b236d38b1258fb6d180ce7c9f496f44878896b7e9caf23b134a3d36",
           "i1040sd--2017.pdf": "6f616fdfc217f8759bb234f5a3b9b716ce690ead16b3f377d197aedc81eb85bd"},
}
_ROW_KEYS = {"proceeds", "basis", "adjustment"}


def _engine():
    # Imported inside the call so engine.py can import this module without a cycle.
    from . import engine
    return engine


def _rows(rows, label, money):
    if not isinstance(rows, (list, tuple)):
        raise _engine().PriorYearError(f"Schedule D {label} must be a list of transaction rows.")
    out = []
    for index, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            raise _engine().PriorYearError(f"Schedule D {label} row {index} must be a mapping.")
        unknown = sorted(set(row) - _ROW_KEYS)
        if unknown:
            raise _engine().PriorYearError(
                f"Schedule D {label} row {index}: unknown field {unknown[0]!r}. Use proceeds, basis and optional adjustment.")
        for key in ("proceeds", "basis"):
            if key not in row:
                raise _engine().PriorYearError(f"Schedule D {label} row {index} needs {key}.")
        proceeds = money(row["proceeds"], what=f"Schedule D {label} row {index} proceeds")
        basis = money(row["basis"], what=f"Schedule D {label} row {index} basis")
        adjustment = money(row.get("adjustment", "0"), signed=True,
                           what=f"Schedule D {label} row {index} adjustment")
        out.append({"proceeds": proceeds, "basis": basis, "adjustment": adjustment,
                    "gain": _engine().cents(proceeds - basis + adjustment)})
    return out


def schedule_d(*, tax_year, filing_status, short_term_rows=(), long_term_rows=(),
               short_term_line4="0", short_term_line5="0", short_term_carryover="0",
               long_term_line11="0", long_term_line12="0", long_term_capital_gain_distributions="0",
               long_term_carryover="0", line18_28_rate_gain="0", line19_unrecaptured_1250="0"):
    """Figure Schedule D lines 7, 15, 16, 17, 18, 19, 20 and 21 for 2010-2017.

    Line 22 depends on whether Form 1040 line 9b has qualified dividends and is
    not computed here; the caller/Form 1040 QDCGT path handles that question.

    ``short_term_rows`` and ``long_term_rows`` are reviewed transaction mappings with
    ``proceeds``, ``basis`` and an optional signed ``adjustment``. The other arguments
    are the reviewed printed line amounts: line 4/5/6 (short-term other gain and
    carryover), line 11/12/13/14 (long-term other gain, capital gain distributions
    and carryover), and lines 18/19 (28% rate gain and unrecaptured section 1250
    gain, which must be zero here).
    """
    e = _engine()
    if type(tax_year) is not int or tax_year not in YEARS:
        raise e.PriorYearError(f"Schedule D is built for 2010-2017, not {tax_year!r}.")
    status = e._status(filing_status)
    st_rows = _rows(short_term_rows, "short-term", e.money)
    lt_rows = _rows(long_term_rows, "long-term", e.money)
    st4 = e.money(short_term_line4, signed=True, what="Schedule D line 4")
    st5 = e.money(short_term_line5, signed=True, what="Schedule D line 5")
    st6 = e.money(short_term_carryover, what="Schedule D line 6 short-term capital loss carryover")
    lt11 = e.money(long_term_line11, signed=True, what="Schedule D line 11")
    lt12 = e.money(long_term_line12, signed=True, what="Schedule D line 12")
    lt13 = e.money(long_term_capital_gain_distributions, what="Schedule D line 13 capital gain distributions")
    lt14 = e.money(long_term_carryover, what="Schedule D line 14 long-term capital loss carryover")
    l18 = e.money(line18_28_rate_gain, what="Schedule D line 18 28% rate gain")
    l19 = e.money(line19_unrecaptured_1250, what="Schedule D line 19 unrecaptured section 1250 gain")
    if l18 != ZERO or l19 != ZERO:
        raise e.PriorYearError(
            "The 2010-2017 Schedule D Tax Worksheet for 28% rate gain (line 18) or unrecaptured "
            "section 1250 gain (line 19) is not built; pass zero on lines 18 and 19 or figure "
            "Form 1040 line 44 with the official Schedule D Tax Worksheet.")
    if lt13 < ZERO:
        raise e.PriorYearError("Schedule D line 13 capital gain distributions cannot be negative.")

    short_gain = sum((r["gain"] for r in st_rows), ZERO)
    long_gain = sum((r["gain"] for r in lt_rows), ZERO)
    l7 = e.cents(short_gain + st4 + st5 - st6)
    l15 = e.cents(long_gain + lt11 + lt12 + lt13 - lt14)
    l16 = e.cents(l7 + l15)
    both_gains = l15 > ZERO and l16 > ZERO
    l20 = True  # lines 18 and 19 are both zero by the refusal above
    if l16 > ZERO:
        l21 = ZERO
        form1040_line13 = l16
    elif l16 < ZERO:
        limit = MFS_CAPITAL_LOSS_LIMIT if status == "mfs" else CAPITAL_LOSS_LIMIT
        l21 = -min(-l16, limit)
        form1040_line13 = l21
    else:
        l21 = ZERO
        form1040_line13 = ZERO
    qdcgt_capital_gain = min(l15, l16) if both_gains else ZERO
    lines = {
        "7": l7, "15": l15, "16": l16, "17": both_gains, "18": l18, "19": l19,
        "20": l20, "21": l21,
    }
    return {
        "tax_year": tax_year, "filing_status": status, "lines": lines,
        "short_term_rows": st_rows, "long_term_rows": lt_rows,
        "short_term_gain": short_gain, "long_term_gain": long_gain,
        "form1040_line13": form1040_line13,
        "qdcgt_capital_gain": qdcgt_capital_gain,
        "both_lines_15_and_16_gains": both_gains,
        "capital_loss_limit": MFS_CAPITAL_LOSS_LIMIT if status == "mfs" else CAPITAL_LOSS_LIMIT,
        "source": "2010-2017 Schedule D (Form 1040) and instructions (f1040sd/i1040sd, pinned)",
        "sources": dict(SOURCE_FILES[tax_year]),
    }
