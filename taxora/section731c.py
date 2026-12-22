"""Marketable securities distributed by a partnership and treated as money (section 731(c)).

Source: Treas. Reg. 1.731-2 as adopted by T.D. 8707 (irs.gov/pub/irs-regs/td8707.txt, read
2026-12-14), paraphrased:
- (a), (b)(1): a marketable security is treated as money in the amount of its fair market value on the
  day of the distribution, less the reduction in (b)(2).
- (b)(2), (b)(3): all marketable securities the partnership holds are treated as one class; the
  reduction (never below zero) is the partner's share of the net gain if the partnership sold all of
  them at fair market value immediately before the distribution, less its share of the net gain on the
  securities still held immediately after, at the same values. Gains and losses net. The share counts
  section 743(b) adjustments and leaves out securities that meet a (d)(1) exception.
- (d)(1): no money treatment for a security the partner contributed, or one the partnership got in
  certain nonrecognition or pre-marketable acquisitions (reviewed exception codes here).
- (f): the partner's basis in a security on which 731(c) gain is recognized is its section 732 basis
  plus that gain, spread among securities by their unrealized appreciation in the partner's hands; the
  basis of the partnership interest under section 733 is figured as if no 731(c) gain were recognized,
  and no section 734 adjustment follows from that gain.
- (j) Examples 1-3 are reproduced in tests/test_section731c.py.

Scope: one distribution to one partner. The section 732 basis of each distributed security comes from
the reviewed section 732 computation (taxora/partnership_distribution.py treats the securities as
property). The investment partnership exception of (e) and the anti-stuffing and successor rules of
(d)(2)-(3) are attested away. The section 731(c) gain is the extra 731(a) gain the securities cause
over the gain on the actual money alone.
"""
from fractions import Fraction

from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows, guided

SOURCE = "Treas. Reg. 1.731-2 (T.D. 8707)"
ROOT = ("partner_id", "outside_basis_before", "money_distributed", "other_property_basis_under_732", "liquidating", "net_gain_share", "portfolio",
        "scope", "source_id", "reviewed")
SECURITY = ("security_id", "fair_market_value", "partnership_basis", "distributed", "basis_under_732", "exception")
SHARE = ("numerator", "denominator")
SCOPE = ("securities_are_marketable_under_731c2", "not_an_investment_partnership_under_1_731_2e",
         "no_anti_stuffing_or_successor_security_issue_d2_d3", "share_follows_one_ratio_with_743b_reviewed")
EXCEPTIONS = ("contributed_by_this_partner_d1i", "nonrecognition_acquisition_d1ii", "not_marketable_when_acquired_d1iii")


def _half_up(f):
    """Round a nonnegative Fraction of cents to whole cents, halves up."""
    return int((f * 2 + 1) // 2)


def _net_gain(rows_):
    return sum(f - b for f, b in rows_)


def calculate(q, expected_digest):
    """Return the amount treated as money, the 731(a) gain and the securities' bases."""
    if type(expected_digest) is not str or digest(q) != expected_digest:
        raise guided("Section 731(c)", "Review digest",
            "Section 731(c) input changed after review.",
            "Review the changed input again and recompute its digest.")
    shape(q, ROOT)
    reviewed(q["reviewed"])
    pid = ident(q["partner_id"])
    ident(q["source_id"])
    shape(q["scope"], SCOPE)
    if not all(q["scope"][k] is True for k in SCOPE):
        raise guided("Section 731(c)", "Scope",
            "Confirm each section 731(c) scope statement.",
            "Review and confirm each scope statement.")
    if type(q["liquidating"]) is not bool:
        raise guided("Section 731(c)", "Liquidating",
            "Say whether the distribution liquidates the partner's interest.",
            "Answer whether the distribution liquidates the partner's interest.")
    share = q["net_gain_share"]
    shape(share, SHARE)
    if not (type(share["numerator"]) is int and type(share["denominator"]) is int and 0 <= share["numerator"]
            <= share["denominator"] and share["denominator"] > 0):
        raise guided("Section 731(c)", "Partner share of net gain",
            "The partner's share of net gain is a fraction from 0 to 1.",
            "Enter a fraction from 0 to 1.")
    ratio = Fraction(share["numerator"], share["denominator"])
    basis = cents(q["outside_basis_before"])
    cash = cents(q["money_distributed"])
    other = cents(q["other_property_basis_under_732"])
    before, after, dist, seen = [], [], [], set()
    for s in rows(q["portfolio"], 10000):
        shape(s, SECURITY)
        sid = ident(s["security_id"])
        if sid in seen:
            raise guided("Section 731(c)", "Securities",
                "List each security once.",
                "List each security once.")
        seen.add(sid)
        if type(s["distributed"]) is not bool:
            raise guided("Section 731(c)", "Securities",
                "Say whether each security is distributed.",
                "Answer whether each security is distributed.")
        fmv, pb = cents(s["fair_market_value"]), cents(s["partnership_basis"])
        exc = s["exception"]
        if exc is not None and exc not in EXCEPTIONS:
            raise guided("Section 731(c)", "Exceptions",
                "A (d)(1) exception must be one of the listed codes.",
                "Use a listed (d)(1) exception code.")
        if s["distributed"]:
            dist.append((sid, fmv, cents(s["basis_under_732"]), exc))
        elif s["basis_under_732"] is not None:
            raise guided("Section 731(c)", "Section 732 basis",
                "Only a distributed security has a section 732 basis.",
                "Enter a section 732 basis only for distributed securities.")
        if exc is None:
            before.append((fmv, pb))
            if not s["distributed"]:
                after.append((fmv, pb))
    if not dist:
        raise guided("Section 731(c)", "Securities",
            "List at least one distributed security.",
            "List at least one distributed security.")
    share_before = max(Fraction(0), _net_gain(before) * ratio)
    share_after = max(Fraction(0), _net_gain(after) * ratio)
    reduction = max(Fraction(0), share_before - share_after)
    gross = sum(f for _, f, _, e in dist if e is None)
    money_part = _half_up(max(Fraction(0), gross - reduction))
    reduction_used = gross - money_part
    gain_total = max(0, cash + money_part - basis)
    gain_cash = max(0, cash - basis)
    gain_731c = gain_total - gain_cash
    # (f): spread the 731(c) gain over the securities that gave rise to it by unrealized appreciation.
    counted = [(sid, f, b) for sid, f, b, e in dist if e is None]
    apprec = {sid: max(0, f - b) for sid, f, b in counted}
    total_apprec = sum(apprec.values())
    if gain_731c and total_apprec < gain_731c:
        raise guided("Section 731(c)", "Section 732 basis",
            "The section 731(c) gain is more than the securities' appreciation in the partner's hands; "
                             "review the section 732 bases.",
            "Review the section 732 bases.")
    added, left = {}, gain_731c
    for i, (sid, _, _) in enumerate(counted):
        part = left if i == len(counted) - 1 else int(Fraction(gain_731c * apprec[sid], total_apprec or 1))
        added[sid], left = part, left - part
    securities = [{"security_id": sid, "fair_market_value": usd(f), "basis_under_732": usd(b),
                   "basis_increase_731c": usd(added.get(sid, 0)), "basis": usd(b + added.get(sid, 0)),
                   "exception": e} for sid, f, b, e in dist]
    left_after = basis - cash - other - sum(b for _, _, b, _ in dist)
    if left_after < 0 and not gain_cash:
        raise guided("Section 731(c)", "Outside basis",
            "The section 732 bases are more than the outside basis left after money.",
            "Check the section 732 bases against the outside basis left after money.")
    outside_after = 0 if q["liquidating"] else max(0, left_after)
    review = ["No section 734(b) adjustment follows from the section 731(c) gain (1.731-2(f)(2))."]
    if q["liquidating"] and left_after != 0 and not gain_cash:
        review.append("In a liquidation the section 732(b) bases should use up the outside basis; check them.")
    return {"partner_id": pid, "share_of_net_gain_before": usd(_half_up(share_before)),
            "share_of_net_gain_after": usd(_half_up(share_after)),
            "reduction": usd(reduction_used), "amount_treated_as_money": usd(money_part),
            "gain_731a": usd(gain_total), "gain_from_731c": usd(gain_731c), "securities": securities,
            "outside_basis_after_733": usd(outside_after), "review": review, "source": SOURCE}
