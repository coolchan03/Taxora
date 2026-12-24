"""Partnership minimum gain, nonrecourse deductions and the minimum gain chargeback (26 CFR 1.704-2).

Source: 26 CFR 1.704-2 (law.cornell.edu, read 2026-12-14).
- (d)(1): partnership minimum gain is figured for each nonrecourse liability as the gain the
  partnership would realize if it disposed of the property subject to the liability for no
  consideration other than full satisfaction of it, and the gains are added up; (d)(3): with a
  book revaluation, book value is used instead of adjusted tax basis.
- (c): nonrecourse deductions for the year equal the net increase in partnership minimum gain,
  reduced (not below zero) by distributions of nonrecourse liability proceeds allocable to an
  increase in partnership minimum gain.
- (f)(1): with a net decrease, each partner is allocated income and gain equal to their share of
  the net decrease (the minimum gain chargeback); (g)(2): that share is the net decrease times the
  partner's percentage share of partnership minimum gain at the end of the prior year.
- (g)(1): a partner's share of partnership minimum gain is the nonrecourse deductions allocated
  to the partner plus distributions of nonrecourse liability proceeds allocable to an increase,
  less the partner's share of net decreases.
- (m) Example 1(i): a $1,000,000 building bought with $800,000 of nonrecourse debt, $70,000 of
  minimum gain at the end of year 3 (adjusted basis $730,000), shared $63,000 / $7,000 under a
  90/10 loss ratio; (iv): partners' contributions repay the debt to $640,000, minimum gain falls to
  zero, and no chargeback applies under (f)(3).

Simplifications that are refused rather than guessed: each nonrecourse liability is secured by
its own property (a liability on several properties, or several liabilities of different priority
on one property, under (d)(2) is not handled); the chargeback exceptions of (f)(2)-(f)(5) and the
nonrecourse-deduction consistency test of (e) are reviewed entries; partner nonrecourse debt
(1.704-2(i)) is not covered.
"""
from fractions import Fraction

from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows, guided
from .scorp_allocation import _allocate

SOURCE = "26 CFR 1.704-2(c), (d), (f), (g)"
ROOT = ("tax_year", "partners", "prior_minimum_gain_shares", "liabilities", "nonrecourse_deduction_ratios",
        "proceeds_distributions", "chargeback_exceptions", "consistency_test_reviewed", "source_id", "reviewed")
LIABILITY = ("liability_id", "property_id", "amount_end", "basis_end", "basis_kind")


def _by_partner(v, partners, label):
    if type(v) is not dict or not set(v) <= partners:
        raise guided("Partnership minimum gain", label,
            f"{label} must be keyed by listed partners.",
            "Key " + label + " only by partners listed in this request.")
    return {p: cents(v.get(p, "0")) for p in partners}


def calculate(q, expected_digest):
    """Return the year's partnership minimum gain, nonrecourse deductions, chargeback and partner shares."""
    if type(expected_digest) is not str or digest(q) != expected_digest:
        raise guided("Partnership minimum gain", "Review digest",
            "Minimum gain input changed after review.",
            "Review the changed input again and recompute its digest.")
    shape(q, ROOT)
    reviewed(q["reviewed"])
    ident(q["source_id"])
    if type(q["tax_year"]) is not int or not 2000 <= q["tax_year"] <= 2025:
        raise guided("Partnership minimum gain", "Tax year",
            "Minimum gain needs the tax year.",
            "Enter tax_year as a year from 2000 to 2025.")
    partners = [ident(p) for p in rows(q["partners"], 5000)]
    pset = set(partners)
    if len(pset) != len(partners) or len(partners) < 2:
        raise guided("Partnership minimum gain", "Partners",
            "Minimum gain needs at least two distinct partners.",
            "List at least two partners, each once.")
    prior = _by_partner(q["prior_minimum_gain_shares"], pset, "Prior minimum gain shares")
    prior_total = sum(prior.values())
    gains, props, ids = [], set(), set()
    for li in rows(q["liabilities"], 1000):
        shape(li, LIABILITY)
        lid, prop = ident(li["liability_id"]), ident(li["property_id"])
        if lid in ids:
            raise guided("Partnership minimum gain", "Nonrecourse liabilities",
                "Enter each nonrecourse liability once.",
                "List each liability_id once.")
        if prop in props:
            raise guided("Partnership minimum gain", "Nonrecourse liabilities",
                "Several nonrecourse liabilities on one property need the (d)(2) priority rules, "
                                 "which are not handled here.",
                "Figure several liabilities on one property under 26 CFR 1.704-2(d)(2) outside the package.")
        ids.add(lid)
        props.add(prop)
        if li["basis_kind"] not in ("adjusted_tax_basis", "book_value"):
            raise guided("Partnership minimum gain", "Property basis",
                "Say whether the basis is adjusted tax basis or book value after a revaluation.",
                "Set basis_kind to adjusted_tax_basis or book_value.")
        amount, basis = cents(li["amount_end"]), cents(li["basis_end"])
        gains.append({"liability_id": lid, "property_id": prop, "basis_kind": li["basis_kind"],
                      "minimum_gain": max(0, amount - basis)})
    total = sum(g["minimum_gain"] for g in gains)
    change = total - prior_total
    proceeds = _by_partner(q["proceeds_distributions"], pset, "Distributions of nonrecourse liability proceeds")
    exceptions = _by_partner(q["chargeback_exceptions"], pset, "Chargeback exceptions")
    nd = 0
    nd_shares = dict.fromkeys(partners, 0)
    decrease_shares = dict.fromkeys(partners, 0)
    if change > 0:
        if sum(proceeds.values()) > change:
            raise guided("Partnership minimum gain", "Distributed proceeds",
                "Distributions of proceeds allocable to the increase cannot exceed the net increase.",
                "Lower the allocable distributions to no more than the net increase.")
        nd = change - sum(proceeds.values())
        if nd:
            if q["consistency_test_reviewed"] is not True:
                raise guided("Partnership minimum gain", "Nonrecourse deductions",
                    "Confirm the nonrecourse deduction allocation meets the 1.704-2(e) test.",
                    "Review the 1.704-2(e) test and set consistency_test_reviewed to true.")
            ratios = q["nonrecourse_deduction_ratios"]
            if type(ratios) is not dict or not ratios or not set(ratios) <= pset:
                raise guided("Partnership minimum gain", "Nonrecourse deductions",
                    "Nonrecourse deductions need the agreement's ratios by partner.",
                    "Enter nonrecourse_deduction_ratios for listed partners.")
            try:
                w = {p: Fraction(v) for p, v in ratios.items()}
            except (TypeError, ValueError, ZeroDivisionError):
                raise guided("Partnership minimum gain", "Nonrecourse deductions",
                    "Nonrecourse deduction ratios must be fraction or decimal strings.",
                    "Enter each ratio as a fraction or decimal string such as \"1/3\".") from None
            if any(v < 0 for v in w.values()) or sum(w.values()) <= 0:
                raise guided("Partnership minimum gain", "Nonrecourse deductions",
                    "Nonrecourse deduction ratios must be nonnegative and not all zero.",
                    "Enter ratios of zero or more with at least one above zero.")
            nd_shares.update(_allocate(nd, {p: v / sum(w.values()) for p, v in w.items()}))
        if any(exceptions.values()):
            raise guided("Partnership minimum gain", "Chargeback exceptions",
                "Chargeback exceptions apply only in a year of net decrease.",
                "Set the chargeback exceptions to zero for a year without a net decrease.")
    else:
        if any(proceeds.values()):
            raise guided("Partnership minimum gain", "Distributed proceeds",
                "Proceeds distributions allocable to an increase need a net increase.",
                "Remove the allocable distributions, or correct the liabilities so there is a net increase.")
        if change < 0:
            if prior_total <= 0:
                raise guided("Partnership minimum gain", "Net decrease",
                    "A net decrease needs the prior year's partner shares of minimum gain.",
                    "Enter each partner's prior-year share of minimum gain.")
            decrease_shares.update(_allocate(-change, {p: Fraction(v, prior_total) for p, v in prior.items() if v}))
        for p in partners:
            if exceptions[p] > decrease_shares[p]:
                raise guided("Partnership minimum gain", "Chargeback exceptions",
                    f"Chargeback exception for {p} exceeds the partner's share of the net decrease.",
                    "Lower the exception to no more than the partner's share of the net decrease.")
    shares = {p: prior[p] + nd_shares[p] + proceeds[p] - decrease_shares[p] for p in partners}
    if any(v < 0 for v in shares.values()) or sum(shares.values()) != total:
        raise guided("Partnership minimum gain", "Partner shares",
            "Partner shares of minimum gain do not add up to partnership minimum gain.",
            "Check the prior-year shares so current shares add up to partnership minimum gain.")
    chargeback = {p: decrease_shares[p] - exceptions[p] for p in partners}
    review = []
    if any(exceptions.values()):
        review.append("Chargeback exceptions taken: keep the 1.704-2(f)(2)-(5) support (for example capital "
                      "contributions that repaid the debt).")
    return {"partnership_minimum_gain": usd(total), "prior_minimum_gain": usd(prior_total),
            "net_change": usd(change), "nonrecourse_deductions": usd(nd),
            "by_liability": [dict(g, minimum_gain=usd(g["minimum_gain"])) for g in gains],
            "partners": {p: {"nonrecourse_deductions": usd(nd_shares[p]), "proceeds_distributions": usd(proceeds[p]),
                             "share_of_net_decrease": usd(decrease_shares[p]),
                             "minimum_gain_chargeback": usd(chargeback[p]), "minimum_gain_share": usd(shares[p])}
                         for p in partners},
            "review": review, "source": SOURCE}


def tier1_by_liability(result):
    """Each partner's minimum gain share spread over the liabilities in proportion to each liability's
    minimum gain, for section 752 tier 1 (a reasonable spread to review, not a rule from 1.752-3)."""
    total = cents(result["partnership_minimum_gain"])
    shares = {p: cents(v["minimum_gain_share"]) for p, v in result["partners"].items()}
    out = {}
    if not total:
        return {g["liability_id"]: {} for g in result["by_liability"]}
    left = dict(shares)
    gains = [(g["liability_id"], cents(g["minimum_gain"])) for g in result["by_liability"]]
    for i, (lid, gain) in enumerate(gains):
        if i == len(gains) - 1:
            part = {p: v for p, v in left.items() if v}
        else:
            part = {p: v for p, v in _allocate(gain, {p: Fraction(s, total) for p, s in shares.items() if s}).items()
                    if v}
        for p, v in part.items():
            left[p] -= v
        out[lid] = {p: usd(v) for p, v in part.items()}
    return out


# Partner nonrecourse debt (26 CFR 1.704-2(b)(4), (i)).
# (b)(4): a partnership liability that is nonrecourse under 1.1001-2 but for which a partner or related
# person bears the economic risk of loss under 1.752-2 (as lender or guarantor, for example).
# (i)(1): deductions attributable to it go to the partner who bears the economic risk of loss, in the
# ratio the partners bear it; (i)(2): partner nonrecourse deductions are the net increase in partner
# nonrecourse debt minimum gain, less (not below zero) distributions of the liability's proceeds;
# (i)(3): that minimum gain is figured consistently with (d) and (g)(3), so it is kept per liability here;
# (i)(4): a net decrease is charged back to the partners with a share at the start of the year, except to
# the extent the liability became (in whole or part) a plain nonrecourse liability, a reviewed entry here.
# Checked against 1.704-2(f)(7) Example 2: A's $50 share of partner nonrecourse debt minimum gain is
# charged back to A when the guaranteed loan is repaid.
PN_ROOT = ("tax_year", "partners", "liabilities", "source_id", "reviewed")
PN_LIABILITY = ("liability_id", "property_id", "amount_end", "basis_end", "basis_kind", "economic_risk_of_loss",
                "prior_shares", "proceeds_distributions", "chargeback_exceptions")
PN_SOURCE = "26 CFR 1.704-2(b)(4), (i)"


def calculate_partner_nonrecourse(q, expected_digest):
    """Return partner nonrecourse deductions, chargebacks and shares for each partner nonrecourse debt."""
    if type(expected_digest) is not str or digest(q) != expected_digest:
        raise guided("Partner nonrecourse debt", "Review digest",
            "Partner nonrecourse debt input changed after review.",
            "Review the changed input again and recompute its digest.")
    shape(q, PN_ROOT)
    reviewed(q["reviewed"])
    ident(q["source_id"])
    if type(q["tax_year"]) is not int or not 2000 <= q["tax_year"] <= 2025:
        raise guided("Partner nonrecourse debt", "Tax year",
            "Partner nonrecourse debt needs the tax year.",
            "Enter tax_year as a year from 2000 to 2025.")
    partners = [ident(p) for p in rows(q["partners"], 5000)]
    pset = set(partners)
    if len(pset) != len(partners) or len(partners) < 2:
        raise guided("Partner nonrecourse debt", "Partners",
            "Partner nonrecourse debt needs at least two distinct partners.",
            "List at least two partners, each once.")
    out, ids, props = [], set(), set()
    totals = {p: dict.fromkeys(("deductions", "chargeback", "share"), 0) for p in partners}
    for li in rows(q["liabilities"], 1000):
        shape(li, PN_LIABILITY)
        lid, prop = ident(li["liability_id"]), ident(li["property_id"])
        if lid in ids or prop in props:
            raise guided("Partner nonrecourse debt", "Liabilities",
                "Enter each partner nonrecourse liability once, each on its own property.",
                "List each liability once, each on its own property_id.")
        ids.add(lid)
        props.add(prop)
        if li["basis_kind"] not in ("adjusted_tax_basis", "book_value"):
            raise guided("Partner nonrecourse debt", "Property basis",
                "Say whether the basis is adjusted tax basis or book value after a revaluation.",
                "Set basis_kind to adjusted_tax_basis or book_value.")
        amount, basis = cents(li["amount_end"]), cents(li["basis_end"])
        gain = max(0, amount - basis)
        erl = _by_partner(li["economic_risk_of_loss"], pset, f"Economic risk of loss for {lid}")
        prior = _by_partner(li["prior_shares"], pset, f"Prior shares for {lid}")
        proceeds = _by_partner(li["proceeds_distributions"], pset, f"Proceeds distributions for {lid}")
        exceptions = _by_partner(li["chargeback_exceptions"], pset, f"Chargeback exceptions for {lid}")
        if amount and not any(erl.values()):
            raise guided("Partner nonrecourse debt", "Economic risk of loss",
                f"{lid} is partner nonrecourse debt only if a partner bears its economic risk of loss.",
                "Enter the partner's economic risk of loss, or treat the liability as nonrecourse.")
        if sum(erl.values()) > amount:
            raise guided("Partner nonrecourse debt", "Economic risk of loss",
                f"Economic risk of loss for {lid} cannot exceed the liability.",
                "Lower the economic risk of loss amounts to no more than the liability.")
        change = gain - sum(prior.values())
        ded = dict.fromkeys(partners, 0)
        dec = dict.fromkeys(partners, 0)
        if change > 0:
            if any(exceptions.values()):
                raise guided("Partner nonrecourse debt", "Chargeback exceptions",
                    "Chargeback exceptions apply only in a year of net decrease.",
                    "Set the chargeback exceptions to zero for a year without a net decrease.")
            if sum(proceeds.values()) > change:
                raise guided("Partner nonrecourse debt", "Proceeds",
                    "Proceeds distributions cannot exceed the net increase.",
                    "Lower the proceeds distributions to no more than the net increase.")
            ded.update(_allocate(change - sum(proceeds.values()),
                                 {p: Fraction(v, sum(erl.values())) for p, v in erl.items() if v}))
        else:
            if any(proceeds.values()):
                raise guided("Partner nonrecourse debt", "Proceeds",
                    "Proceeds distributions allocable to an increase need a net increase.",
                    "Remove the proceeds distributions, or correct the debt so there is a net increase.")
            if change < 0:
                dec.update(_allocate(-change, {p: Fraction(v, sum(prior.values())) for p, v in prior.items() if v}))
            for p in partners:
                if exceptions[p] > dec[p]:
                    raise guided("Partner nonrecourse debt", "Chargeback exceptions",
                        f"Chargeback exception for {p} exceeds the share of the net decrease.",
                        "Lower the exception to no more than the partner's share of the net decrease.")
        shares = {p: prior[p] + ded[p] + proceeds[p] - dec[p] for p in partners}
        if sum(shares.values()) != gain or any(v < 0 for v in shares.values()):
            raise guided("Partner nonrecourse debt", "Shares",
                f"Partner shares for {lid} do not add up to its minimum gain.",
                "Check the prior-year shares so current shares add up to the debt's minimum gain.")
        for p in partners:
            totals[p]["deductions"] += ded[p]
            totals[p]["chargeback"] += dec[p] - exceptions[p]
            totals[p]["share"] += shares[p]
        out.append({"liability_id": lid, "property_id": prop, "minimum_gain": usd(gain), "net_change": usd(change),
                    "partner_nonrecourse_deductions": usd(sum(ded.values())),
                    "partners": {p: {"deductions": usd(ded[p]), "share_of_net_decrease": usd(dec[p]),
                                     "chargeback": usd(dec[p] - exceptions[p]), "share": usd(shares[p])}
                                 for p in partners if ded[p] or dec[p] or shares[p] or prior[p]}})
    return {"liabilities": out,
            "partners": {p: {"partner_nonrecourse_deductions": usd(t["deductions"]),
                             "partner_minimum_gain_chargeback": usd(t["chargeback"]),
                             "partner_nonrecourse_debt_minimum_gain": usd(t["share"])} for p, t in totals.items()},
            "review": ["Each partner's share of partner nonrecourse debt minimum gain adds to the limited amount "
                       "of deficit that partner must restore (1.704-2(i)(5))."] if any(
                           t["share"] for t in totals.values()) else [],
            "source": PN_SOURCE}
