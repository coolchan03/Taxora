"""Partners' shares of partnership liabilities (section 752) for Schedule K-1 item K1.

Sources: 26 CFR 1.752-3 (law.cornell.edu, read 2026-12-14) for nonrecourse liabilities:
(a)(1) the partner's share of partnership minimum gain under section 704(b); (a)(2) the taxable
gain section 704(c) would allocate to the partner if the partnership disposed of the property in
full satisfaction of the liability for no other consideration; (a)(3) the excess nonrecourse
liability by the partner's share of partnership profits, of another significant item of income or
gain, by the expected allocation of the deductions attributable to the liability, or first up to
the partner's remaining built-in (section 704(c)) gain and then by one of those; the method may
change from year to year. Example 1 there: a $1,000 note with $100 of minimum gain for each of two
partners and $800 of excess split $400 each, for $500 each.

Recourse liabilities (26 CFR 1.752-2) are shared by economic risk of loss, which comes from the
constructive liquidation; Taxora takes each partner's reviewed economic risk of loss for each
liability and checks it adds up. A liability that is partly recourse is entered as two parts.
Qualified nonrecourse financing (section 465(b)(6)) is shown on its own row of item K1, so
nonrecourse liabilities are flagged as QNF or not. Tier 1 and tier 2 amounts are reviewed inputs
from the minimum gain and section 704(c) workpapers; tier 3 is computed here, in cents, by
largest remainder. Run once for the start and once for the end of the year.
"""
from fractions import Fraction

from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows, guided
from .scorp_allocation import _allocate

SOURCE = "26 CFR 1.752-2 and 1.752-3; Schedule K-1 (Form 1065) item K1"
ROOT = ("as_of", "partners", "recourse", "nonrecourse", "source_id", "reviewed")
RECOURSE = ("liability_id", "amount", "economic_risk_of_loss")
NONRECOURSE = ("liability_id", "amount", "qualified_nonrecourse_financing", "minimum_gain_shares",
               "section_704c_gain", "excess_method", "excess_704c_gain_first", "excess_ratios")
METHODS = ("profits", "significant_item", "expected_deductions")


def _ratios(v, partners, label):
    if type(v) is not dict or not v or not set(v) <= partners:
        raise guided("Schedule K-1 (Form 1065) item K1", label,
            f"{label} needs ratios for listed partners.",
            "Give ratios for listed partners in " + label + ".")
    out = {}
    for k, x in v.items():
        try:
            f = Fraction(x) if type(x) is str else None
        except (ValueError, ZeroDivisionError):
            f = None
        if f is None or f < 0:
            raise guided("Schedule K-1 (Form 1065) item K1", f"{label} ratio for {k}",
                f"{label} ratio for {k} must be a nonnegative fraction or decimal string.",
                "Enter a nonnegative fraction or decimal string.")
        out[k] = f
    total = sum(out.values())
    if total <= 0:
        raise guided("Schedule K-1 (Form 1065) item K1", label,
            f"{label} ratios add up to zero.",
            "Enter " + label + " ratios that total more than zero.")
    return {k: f / total for k, f in out.items()}


def _shares(v, partners, label):
    if type(v) is not dict or not set(v) <= partners:
        raise guided("Schedule K-1 (Form 1065) item K1", label,
            f"{label} must be keyed by listed partners.",
            "Key " + label + " only by listed partners.")
    return {k: cents(x) for k, x in v.items()}


def calculate(q, expected_digest):
    """Return each partner's nonrecourse, qualified nonrecourse financing and recourse shares."""
    if type(expected_digest) is not str or digest(q) != expected_digest:
        raise guided("Schedule K-1 (Form 1065) item K1", "Review digest",
            "Section 752 input changed after review.",
            "Review the changed input again and recompute its digest.")
    shape(q, ROOT)
    reviewed(q["reviewed"])
    ident(q["source_id"])
    if type(q["as_of"]) is not str or q["as_of"] not in ("beginning", "ending"):
        raise guided("Schedule K-1 (Form 1065) item K1", "Measurement date",
            "Section 752 shares are figured as of the beginning or the end of the year.",
            "Choose the beginning or the end of the year.")
    partners = [ident(p) for p in rows(q["partners"], 5000)]
    if len(set(partners)) != len(partners) or len(partners) < 2:
        raise guided("Schedule K-1 (Form 1065) item K1", "Partners",
            "Section 752 needs at least two distinct partners.",
            "List at least two partners, each once.")
    pset = set(partners)
    totals = {p: {"nonrecourse": 0, "qualified_nonrecourse_financing": 0, "recourse": 0} for p in partners}
    detail, ids = [], set()
    for r in rows(q["recourse"], 1000):
        shape(r, RECOURSE)
        lid = ident(r["liability_id"])
        if lid in ids:
            raise guided("Schedule K-1 (Form 1065) item K1", "Liabilities",
                "Enter each liability (or liability part) once.",
                "List each liability or liability part once.")
        ids.add(lid)
        amount = cents(r["amount"])
        erl = _shares(r["economic_risk_of_loss"], pset, f"Liability {lid} economic risk of loss")
        if sum(erl.values()) != amount:
            raise guided("Schedule K-1 (Form 1065) item K1", "Recourse liabilities",
                f"Recourse liability {lid}: the partners' economic risk of loss must add up to "
                                 "the liability; enter any part no partner bears as a nonrecourse liability.",
                "Make the economic risk of loss add up to the liability.")
        for p, v in erl.items():
            totals[p]["recourse"] += v
        detail.append({"liability_id": lid, "kind": "recourse", "amount": usd(amount),
                       "shares": {p: usd(v) for p, v in sorted(erl.items())}})
    for n in rows(q["nonrecourse"], 1000):
        shape(n, NONRECOURSE)
        lid = ident(n["liability_id"])
        if lid in ids:
            raise guided("Schedule K-1 (Form 1065) item K1", "Liabilities",
                "Enter each liability (or liability part) once.",
                "List each liability or liability part once.")
        ids.add(lid)
        amount = cents(n["amount"])
        if type(n["qualified_nonrecourse_financing"]) is not bool:
            raise guided("Schedule K-1 (Form 1065) item K1", "Qualified nonrecourse financing",
                f"Liability {lid}: say whether it is qualified nonrecourse financing.",
                "Answer whether this liability is qualified nonrecourse financing.")
        t1 = _shares(n["minimum_gain_shares"], pset, f"Liability {lid} minimum gain")
        t2 = _shares(n["section_704c_gain"], pset, f"Liability {lid} section 704(c) gain")
        used = sum(t1.values()) + sum(t2.values())
        if used > amount:
            raise guided("Schedule K-1 (Form 1065) item K1", "Nonrecourse liabilities",
                f"Nonrecourse liability {lid}: tiers 1 and 2 exceed the liability.",
                "Lower the tier 1 and 2 amounts to no more than the liability.")
        excess = amount - used
        if n["excess_method"] not in METHODS:
            raise guided("Schedule K-1 (Form 1065) item K1", "Tier 3",
                f"Liability {lid}: excess method is profits, significant_item or "
                                 "expected_deductions.",
                "Set the excess method to profits, significant_item or expected_deductions.")
        first = _shares(n["excess_704c_gain_first"], pset, f"Liability {lid} remaining built-in gain")
        t3 = dict.fromkeys(partners, 0)
        want = sum(first.values())
        if want and want <= excess:
            for p, v in first.items():
                t3[p] += v
        elif want:  # not enough excess for every partner's built-in gain: share it in proportion
            for p, v in _allocate(excess, {p: Fraction(v, want) for p, v in first.items() if v}).items():
                t3[p] += v
        rest = excess - sum(t3.values())
        if rest:
            for p, v in _allocate(rest, _ratios(n["excess_ratios"], pset, f"Liability {lid} excess")).items():
                t3[p] += v
        elif n["excess_ratios"] is not None:
            _ratios(n["excess_ratios"], pset, f"Liability {lid} excess")
        kind = "qualified_nonrecourse_financing" if n["qualified_nonrecourse_financing"] else "nonrecourse"
        shares = {p: t1.get(p, 0) + t2.get(p, 0) + t3[p] for p in partners}
        assert sum(shares.values()) == amount
        for p, v in shares.items():
            totals[p][kind] += v
        detail.append({"liability_id": lid, "kind": kind, "amount": usd(amount),
                       "tier_1": {p: usd(v) for p, v in sorted(t1.items())},
                       "tier_2": {p: usd(v) for p, v in sorted(t2.items())},
                       "tier_3": {p: usd(v) for p, v in sorted(t3.items()) if v},
                       "excess_method": n["excess_method"],
                       "shares": {p: usd(v) for p, v in sorted(shares.items()) if v}})
    return {"as_of": q["as_of"], "partners": {p: {k: usd(v) for k, v in t.items()} for p, t in totals.items()},
            "liabilities": detail,
            "total": usd(sum(sum(t.values()) for t in totals.values())), "source": SOURCE}


def k1_liabilities(beginning, ending):
    """Item K1 rows for each partner, in the shape taxora.k1_parts_1_2 takes."""
    if beginning.get("as_of") != "beginning" or ending.get("as_of") != "ending":
        raise guided("Schedule K-1 (Form 1065) item K1", "Item K1",
            "Give the beginning-of-year and end-of-year section 752 results.",
            "Pass both section 752 results.")
    if set(beginning["partners"]) != set(ending["partners"]):
        raise guided("Schedule K-1 (Form 1065) item K1", "Item K1",
            "List the same partners at the start and the end (with zero shares where none).",
            "Use the same partners in both results, with zero shares where none.")
    return {p: {"beginning": beginning["partners"][p], "ending": ending["partners"][p]} for p in beginning["partners"]}
