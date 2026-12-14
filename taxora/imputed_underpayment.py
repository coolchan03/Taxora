"""Imputed underpayment under the centralized partnership audit regime (section 6225).

Source: 26 CFR 301.6225-1 (read 2026-12-14 at law.cornell.edu). Adjustments are placed in
groupings (reallocation, credit, creditable expenditure, residual; (c)) and subgroupings
((d)); they net only within one subgroup, never across groupings, subgroupings or years
((e)). Net positive adjustments in the reallocation and residual groupings make the total
netted partnership adjustment, which is multiplied by the highest rate in effect for the
reviewed year under section 1 or 11 ((b)(1)(iii)); credit-grouping net positives are then
added and net negatives subtracted ((b)(1)(v)). A creditable foreign tax expenditure net
decrease counts as a positive credit adjustment and a net increase as a net negative
((e)(3)(iii)). Net negative subgroups in the other groupings, or every adjustment when the
calculation is zero or less, are adjustments that do not result in an imputed underpayment
and are taken into account by the partnership in the adjustment year ((f)(1)-(2)), except
that when the calculation is zero or less only because of a net negative adjustment to
chapter 1 tax or to a partnership-calculated imputed underpayment, it is redone without
that item: if the redone amount is positive, the excluded item may reduce it to zero and no
more; otherwise the redone adjustments are the ones that do not result in an imputed
underpayment and the excluded item is not taken into account ((f)(3)).

Sign convention: every amount is entered as a positive or negative adjustment under (d)(2):
positive for more income or gain, less loss or deduction, less credit, more chapter 1 tax
or penalty, and less creditable foreign tax expenditure; negative for the reverse. The
grouping and subgrouping of each adjustment, related adjustments treated as zero
((b)(4)), adjustments covered by chapter 3 or 4 withholding already collected ((b)(3)) and
any modification under section 6225(c) are reviewed attestations. The tests reproduce
301.6225-1(h) Examples 1, 3, 4, 8, 9, 12, 13, 14 and 15, which assume a 40 percent rate.
"""
from fractions import Fraction

from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows

SOURCE = "26 CFR 301.6225-1"
ROOT = ("reviewed_year", "highest_rate_percent", "adjustments", "scope", "source_id", "reviewed")
SCOPE = ("groupings_and_subgroupings_reviewed", "related_adjustments_treated_as_zero_reviewed",
         "withholding_already_collected_removed", "no_section_6225c_modifications")
ADJ = ("adjustment_id", "grouping", "subgroup", "credit_kind", "amount")
GROUPINGS = ("reallocation", "credit", "creditable_expenditure", "residual")
CREDIT_KINDS = ("credit", "chapter_1_tax_or_partnership_imputed_underpayment")


def _half_up(x):
    n, d = x.numerator, x.denominator
    q, r = divmod(abs(n), d)
    q += 2 * r >= d
    return q if n >= 0 else -q


def calculate(q, expected_digest):
    """Return the imputed underpayment and the adjustments that do not result in one."""
    if type(expected_digest) is not str or digest(q) != expected_digest:
        raise WorkpaperError("Imputed underpayment input changed after review.")
    shape(q, ROOT)
    reviewed(q["reviewed"])
    ident(q["source_id"])
    shape(q["scope"], SCOPE)
    for v in q["scope"].values():
        reviewed(v)
    year = q["reviewed_year"]
    if type(year) is not int or not 2018 <= year <= 2025:
        raise WorkpaperError("The centralized audit regime applies to years beginning after 2017; reviewed years "
                             "2018-2025 are supported.")
    try:
        pct = Fraction(q["highest_rate_percent"]) if type(q["highest_rate_percent"]) is str else None
    except (ValueError, ZeroDivisionError):
        pct = None
    if pct is None or not 0 < pct <= 100:
        raise WorkpaperError("Enter the highest section 1 or 11 rate for the reviewed year as a percent string.")
    review = []
    if pct != 37:
        review.append("The highest section 1 rate for 2018-2025 is 37 percent (section 11 is 21 percent); "
                      "check the rate entered.")

    subgroups, seen = {}, set()
    for a in rows(q["adjustments"], 1000):
        shape(a, ADJ)
        aid = ident(a["adjustment_id"])
        if aid in seen:
            raise WorkpaperError("Duplicate adjustment id.")
        seen.add(aid)
        if a["grouping"] not in GROUPINGS:
            raise WorkpaperError("Grouping must be reallocation, credit, creditable_expenditure or residual.")
        if a["grouping"] == "credit":
            if a["credit_kind"] not in CREDIT_KINDS:
                raise WorkpaperError("A credit-grouping adjustment is a credit or a chapter 1 tax, penalty or "
                                     "partnership-calculated imputed underpayment adjustment.")
        elif a["credit_kind"] is not None:
            raise WorkpaperError("Only credit-grouping adjustments take a credit_kind.")
        key = (a["grouping"], ident(a["subgroup"]))
        sub = subgroups.setdefault(key, {"kind": a["credit_kind"], "net": 0, "ids": []})
        if sub["kind"] != a["credit_kind"]:
            raise WorkpaperError("A credit subgroup cannot mix credits with chapter 1 tax adjustments.")
        sub["net"] += cents(a["amount"], signed=True)
        sub["ids"].append(aid)
    if not subgroups:
        raise WorkpaperError("Enter at least one partnership adjustment.")

    netted = credit_pos = credit_neg = chap1_neg = 0
    negatives, chap1_ids, in_calc = [], [], []
    for (grouping, name), sub in subgroups.items():
        net = sub["net"]
        if grouping in ("reallocation", "residual"):
            if net > 0:
                netted += net
                in_calc.append((grouping, name))
            else:
                negatives.append((grouping, name))
        elif grouping == "creditable_expenditure":
            if net > 0:
                credit_pos += net
                in_calc.append((grouping, name))
            else:
                negatives.append((grouping, name))
        elif net >= 0:
            credit_pos += net
            in_calc.append((grouping, name))
        elif sub["kind"] == "credit":
            credit_neg -= net
            in_calc.append((grouping, name))
        else:
            chap1_neg -= net
            chap1_ids.append((grouping, name))

    base = _half_up(Fraction(netted) * pct / 100)
    redone = base + credit_pos - credit_neg
    full = redone - chap1_neg
    chap1_used, chap1_unused = chap1_neg, 0
    non_iu = list(negatives)
    if full > 0:
        iu = full
    elif chap1_neg and redone > 0:
        iu, chap1_used, chap1_unused = 0, redone, chap1_neg - redone
        review.append("The calculation is zero or less only because of a net negative chapter 1 adjustment; it "
                      "reduces the redone amount to zero, and the rest is not taken into account by the "
                      "partnership (301.6225-1(f)(3)(i)).")
    else:
        iu = 0
        non_iu += in_calc
        if chap1_neg:
            chap1_used, chap1_unused = 0, chap1_neg
            review.append("The redone calculation is zero or less, so its adjustments are taken into account in "
                          "the adjustment year and the chapter 1 net negative is not (301.6225-1(f)(3)(ii)).")

    def label(key):
        return {"grouping": key[0], "subgroup": key[1], "net": usd(subgroups[key]["net"]),
                "adjustment_ids": subgroups[key]["ids"]}

    return {"reviewed_year": year, "highest_rate_percent": q["highest_rate_percent"],
            "subgroups": [label(k) for k in subgroups],
            "total_netted_partnership_adjustment": usd(netted), "tax_on_netted_adjustment": usd(base),
            "credit_net_positive": usd(credit_pos), "credit_net_negative": usd(credit_neg),
            "chapter_1_net_negative_applied": usd(chap1_used),
            "chapter_1_net_negative_not_taken_into_account": usd(chap1_unused),
            "imputed_underpayment": usd(iu),
            "adjustments_not_resulting_in_imputed_underpayment": [label(k) for k in non_iu],
            "review": review + ["Adjustments that do not result in an imputed underpayment are taken into account "
                                "by the partnership in the adjustment year under 301.6225-3, unless a section "
                                "6226 election pushes them out to the reviewed-year partners."],
            "source": SOURCE}
