"""Section 736 payments to a retiring partner or a deceased partner's successor: 736(a) and 736(b) split.

Source: 26 CFR 1.736-1 (law.cornell.edu, read 2026-12-14):
- (a): payments in liquidation of a partner's entire interest; 736(a) payments are a distributive share when
  they depend on partnership income and a guaranteed payment when they don't.
- (b)(1)-(4): 736(b) payments are for the partner's interest in partnership property (valued with the
  partner's share of liabilities); payments for unrealized receivables and, unless the agreement provides
  for a reasonable goodwill payment, goodwill in excess of basis are 736(a) payments; the 736(b) value is a
  reviewed entry here.
- (b)(5)(i) fixed payments: each year's 736(b) part is that year's payment times total 736(b) over total
  payments; (ii) payments not fixed go first to 736(b) until it is used up; (iii) the partners may agree
  to another allocation if total 736(b) does not exceed the value of the property interest.
- (b)(6): gain or loss on 736(b) payments under section 731 year by year, or, for a fixed 736(b) total, an
  election to report each year's 736(b) amount less a proportionate part of basis.
- (b)(7) Examples 1-3 are reproduced in the tests.
Scope: money payments only (the loss rule assumes only money, unrealized receivables and inventory are
distributed); payments made as scheduled (a shortfall carried to a later year under (b)(5)(i) is refused);
section 751(b) for substantially appreciated inventory is not covered.
"""
from fractions import Fraction

from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows

SOURCE = "26 CFR 1.736-1(a), (b)(1)-(7)"
ROOT = ("partner_id", "payments", "fixed_payments", "section_736b_value", "outside_basis", "agreed_736b",
        "elect_proportionate_basis", "source_id", "reviewed")


def _round(f):
    return int(f + Fraction(1, 2))


def calculate(q, expected_digest):
    """Return each year's 736(a) and 736(b) amounts with the partner's gain or loss."""
    if type(expected_digest) is not str or digest(q) != expected_digest:
        raise WorkpaperError("Section 736 input changed after review.")
    shape(q, ROOT)
    reviewed(q["reviewed"])
    ident(q["source_id"])
    pid = ident(q["partner_id"])
    if type(q["fixed_payments"]) is not bool or type(q["elect_proportionate_basis"]) is not bool:
        raise WorkpaperError("Say whether the payments are fixed and whether the basis election is made.")
    years, amounts = [], []
    for p in rows(q["payments"], 100):
        shape(p, ("year", "amount"))
        if type(p["year"]) is not int or (years and p["year"] != years[-1] + 1):
            raise WorkpaperError("List the payment years in order, one row a year.")
        years.append(p["year"])
        amounts.append(cents(p["amount"]))
    if not years:
        raise WorkpaperError("Enter the payments, including liabilities taken over in the year they are relieved.")
    total = sum(amounts)
    value = cents(q["section_736b_value"])
    basis = cents(q["outside_basis"])
    agreed = q["agreed_736b"]
    if agreed is not None:
        agreed = [cents(v) for v in rows(agreed, 100)]
        if len(agreed) != len(amounts) or any(b > a for a, b in zip(amounts, agreed)):
            raise WorkpaperError("The agreed 736(b) amounts need one entry a year, each no more than that year's payment.")
        if sum(agreed) > value:
            raise WorkpaperError("Agreed 736(b) amounts cannot exceed the value of the partner's property interest.")
        part_b = agreed
        rule = "(b)(5)(iii) agreed allocation"
    elif q["fixed_payments"]:
        if value > total:
            raise WorkpaperError("Fixed payments must cover the 736(b) value.")
        ratio = Fraction(value, total) if total else Fraction(0)
        part_b, running = [], 0
        for i, a in enumerate(amounts):
            b = value - running if i == len(amounts) - 1 else _round(a * ratio)
            part_b.append(b)
            running += b
        rule = "(b)(5)(i) fixed payments"
    else:
        part_b, left = [], value
        for a in amounts:
            b = min(a, left)
            part_b.append(b)
            left -= b
        rule = "(b)(5)(ii) payments not fixed"
    if q["elect_proportionate_basis"] and not (q["fixed_payments"] and agreed is None):
        raise WorkpaperError("The proportionate basis election needs a fixed 736(b) total (1.736-1(b)(6)).")
    out, recovered, received_b = [], 0, 0
    total_b = sum(part_b)
    for i, (y, a, b) in enumerate(zip(years, amounts, part_b)):
        if q["elect_proportionate_basis"]:
            share = basis - recovered if i == len(years) - 1 else _round(Fraction(basis * b, total_b))
            gain = b - share
            recovered += share
        else:
            before = max(0, received_b - basis)
            received_b += b
            gain = max(0, received_b - basis) - before  # section 731: gain once money exceeds basis
            if i == len(years) - 1 and received_b < basis:
                gain = received_b - basis  # loss in the final year, money-only distributions
        out.append({"year": y, "payment": usd(a), "section_736b": usd(b), "section_736a": usd(a - b),
                    "gain_or_loss_cents": gain})
    kind = "guaranteed payment" if q["fixed_payments"] else "distributive share"
    for r in out:
        r["gain_or_loss"] = usd(r.pop("gain_or_loss_cents"))
    return {"partner_id": pid, "rule": rule, "section_736a_character": kind, "years": out,
            "total_section_736b": usd(total_b), "total_section_736a": usd(total - total_b), "source": SOURCE}
