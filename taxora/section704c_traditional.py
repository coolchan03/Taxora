"""Section 704(c) traditional method for one contributed property (one contributor).

Source: Treas. Reg. 1.704-3, https://www.law.cornell.edu/cfr/text/26/1.704-3 (read 2026-12-14):
- (a)(3)(ii): built-in gain is the excess of book value over the contributing partner's
  adjusted tax basis at contribution (built-in loss is the reverse), and it shrinks as
  book value and tax basis come together.
- (b)(1): noncontributing partners' tax cost recovery deductions must, to the extent
  possible, equal their book allocations; on a sale the built-in gain or loss goes to
  the contributing partner; the ceiling rule caps the total allocated at the
  partnership's actual tax item from the property for the year.
- (b)(2) Example 1 is reproduced in the tests.

Scope: one property, one contributing partner, the traditional method only (no
curative or remedial allocations), whole-year amounts in cents. Book amounts are
shared by the reviewed book sharing units. A noncontributing partner is never given a
tax item of the opposite sign from the partnership's tax item; when the tax item is
too small, noncontributing partners share it in proportion to their book amounts and
the contributing partner gets nothing (the ceiling rule). Reverse section 704(c)
allocations after a revaluation are outside this module.

`method="remedial"` adds remedial allocations, Treas. Reg. 1.704-3(d) (Cornell LII,
read 2026-12-14): when the ceiling rule leaves a noncontributing partner's tax item
short of its book item, that partner gets a remedial item for the difference, of the
same type as the limited item, and the contributing partner gets an equal offsetting
item (income for limited depreciation, gain for a limited loss, loss for a limited
gain). Remedial items are notional: they don't change the partnership's taxable
income or its basis in the property ((d)(4)). Book depreciation under (d)(2) is a
reviewed input; this module does not compute it.

`method="curative"` adds curative allocations, Treas. Reg. 1.704-3(c) (same source):
for depreciation limited by the ceiling rule, the noncontributing partner is allocated
less of another tax item and the contributor more, by no more than the year's
shortfall ((c)(3)(i)). `curative_income` is the reviewed amount of the other tax
item for the year; it must have substantially the same effect as income from the
contributed property ((c)(3)(iii)), which is a reviewed attestation. A noncontributor
can give up at most its book share of that income. Curative allocations on a sale,
and catching up prior years ((c)(3)(ii)), are not built.
"""
from decimal import Decimal
from fractions import Fraction

from taxora.money import money
from taxora.scorp_allocation import _allocate

ZERO = Decimal("0.00")
SOURCE = "Treas. Reg. 1.704-3(a)(3)(ii), (b)(1)-(2), https://www.law.cornell.edu/cfr/text/26/1.704-3"


def _cents(label, value, *, nonnegative=False):
    if value is None or isinstance(value, bool):
        raise ValueError(f"Section 704(c) {label} is required.")
    d = money(str(value) if isinstance(value, Decimal) else value)
    if nonnegative and d < 0:
        raise ValueError(f"Section 704(c) {label} cannot be negative.")
    return int(d * 100)


def _usd(c):
    return (Decimal(c) / 100).quantize(Decimal("0.01"))


def _units(units, contributor):
    if type(units) is not dict or len(units) < 2 or contributor not in units:
        raise ValueError("Book sharing units must name the contributing partner and at least one other partner.")
    if not all(type(k) is str and k and type(v) is int and v >= 0 for k, v in units.items()) or not sum(units.values()):
        raise ValueError("Book sharing units must be whole nonnegative numbers.")
    total = sum(units.values())
    return {o: Fraction(n, total) for o, n in units.items()}


def _split(tax_total, book_shares, contributor):
    """Give noncontributors their book amounts as far as the tax total allows."""
    sign = 1 if tax_total >= 0 else -1
    targets = {o: (max(0, v) if sign > 0 else min(0, v)) for o, v in book_shares.items() if o != contributor}
    need = sum(targets.values())
    if abs(need) <= abs(tax_total):
        out = dict(targets)
        out[contributor] = tax_total - need
        return out, False
    weights = {o: Fraction(abs(v), abs(need)) for o, v in targets.items()}
    out = _allocate(tax_total, weights)
    out[contributor] = 0
    return out, True


def _remedial(book_shares, tax_shares, contributor):
    """Noncontributors' shortfall from their book item, and the contributor's offset."""
    out = {o: 0 for o in book_shares}
    for o, b in book_shares.items():
        if o == contributor:
            continue
        gap = b - tax_shares[o]
        if gap and (gap > 0) == (b > 0):
            out[o] = gap
    out[contributor] = -sum(out.values())
    return out


def traditional_year(*, contributor, book_sharing_units, book_value_start, tax_basis_start,
                     book_depreciation, tax_depreciation, sale=None, method="traditional",
                     curative_income=None):
    """Allocate one year's depreciation, and a sale if any, under the traditional method
    (with remedial allocations when method="remedial").

    `sale` is None or {"amount_realized": ...}; a sale happens after the year's
    depreciation, and disposes of the whole property.
    """
    if method not in ("traditional", "remedial", "curative"):
        raise ValueError("Section 704(c) method must be traditional, remedial or curative.")
    if (method == "curative") != (curative_income is not None):
        raise ValueError("Curative allocations need the reviewed curative_income amount, and only they take it.")
    if method == "curative" and sale is not None:
        raise ValueError("Curative allocations on a sale of the property are not built.")
    weights = _units(book_sharing_units, contributor)
    book_v = _cents("book value at the start of the year", book_value_start, nonnegative=True)
    tax_b = _cents("adjusted tax basis at the start of the year", tax_basis_start, nonnegative=True)
    book_d = _cents("book depreciation", book_depreciation, nonnegative=True)
    tax_d = _cents("tax depreciation", tax_depreciation, nonnegative=True)
    if book_d > book_v or tax_d > tax_b:
        raise ValueError("Section 704(c) depreciation cannot exceed the property's book value or tax basis.")
    book_dep_shares = _allocate(book_d, weights)
    tax_dep_shares, dep_limited = _split(tax_d, book_dep_shares, contributor)
    book_v -= book_d
    tax_b -= tax_d
    result = {
        "contributor": contributor,
        "book_depreciation": {o: _usd(v) for o, v in book_dep_shares.items()},
        "tax_depreciation": {o: _usd(v) for o, v in tax_dep_shares.items()},
        "depreciation_ceiling_rule_applied": dep_limited,
        "book_value_end": _usd(book_v), "tax_basis_end": _usd(tax_b),
        "built_in_gain_end": _usd(book_v - tax_b),
        "source": SOURCE, "method": method,
    }
    if method == "remedial":
        rd = _remedial(book_dep_shares, tax_dep_shares, contributor)
        # Positive: remedial depreciation deduction; negative: offsetting income.
        result["remedial_depreciation"] = {o: _usd(v) for o, v in rd.items()}
    if method == "curative":
        income = _cents("curative income", curative_income, nonnegative=True)
        income_shares = _allocate(income, weights)
        gaps = _remedial(book_dep_shares, tax_dep_shares, contributor)
        shift = {o: (min(g, max(0, income_shares[o])) if o != contributor else 0) for o, g in gaps.items()}
        shift[contributor] = -sum(shift.values())
        # Positive: income the noncontributor gives up; negative: income the contributor takes.
        result["curative_income_shift"] = {o: _usd(v) for o, v in shift.items()}
        result["curative_shortfall_left"] = {o: _usd(gaps[o] - shift[o]) for o in gaps if o != contributor}
    if sale is not None:
        if type(sale) is not dict or set(sale) != {"amount_realized"}:
            raise ValueError("A section 704(c) sale needs exactly amount_realized.")
        realized = _cents("amount realized", sale["amount_realized"], nonnegative=True)
        book_gain, tax_gain = realized - book_v, realized - tax_b
        book_gain_shares = _allocate(book_gain, weights)
        tax_gain_shares, sale_limited = _split(tax_gain, book_gain_shares, contributor)
        result.update({
            "book_gain": {o: _usd(v) for o, v in book_gain_shares.items()},
            "tax_gain": {o: _usd(v) for o, v in tax_gain_shares.items()},
            "sale_ceiling_rule_applied": sale_limited,
            **({"remedial_gain": {o: _usd(v) for o, v in
                                  _remedial(book_gain_shares, tax_gain_shares, contributor).items()}}
               if method == "remedial" else {}),
            "book_value_end": ZERO, "tax_basis_end": ZERO, "built_in_gain_end": ZERO,
        })
    return result
