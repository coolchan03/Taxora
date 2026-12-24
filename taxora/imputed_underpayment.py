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

Modifications (optional root key "modifications"; 26 CFR 301.6225-2, read 2026-12-14):
(d)(2) amended returns and (d)(3) tax-exempt partners take the approved amounts allocable
to those partners out of the total netted partnership adjustment, and the rest is taxed at
the highest rate; (d)(4) a C corporation partner's allocable share, or an individual (or S
corporation) partner's share of capital gain or qualified dividends, is taxed at the
highest rate for that type of income and taxpayer, which for 2018-2025 is 21 percent
(section 11) and 20 percent (section 1(h)). Approval by the IRS (or, for an AAR, the
partnership's own determination) and each partner's allocable share are reviewed inputs.
301.6225-2(f) Examples 2, 3, 4 and 6 are reproduced in the tests. Added 2026-12-24 from the eCFR text of
301.6225-2 (www.ecfr.gov, current as of 2025-12-01): (d)(5) specified passive activity losses, (d)(7)
qualified investment entity deficiency dividends, (d)(8) closing agreements and (d)(9) treaties, which
exclude the approved adjustment under (b)(2) or, for a closing agreement or treaty that sets a rate, apply
that rate under (b)(3). Whether each is approved, and the amounts, are reviewed inputs; (d)(6) regrouping
is entered as the grouping itself, and (d)(10) other modifications aren't built.
"""
from fractions import Fraction

from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows, guided

SOURCE = "26 CFR 301.6225-1"
ROOT = ("reviewed_year", "highest_rate_percent", "adjustments", "scope", "source_id", "reviewed")
SCOPE = ("groupings_and_subgroupings_reviewed", "related_adjustments_treated_as_zero_reviewed",
         "withholding_already_collected_removed", "no_section_6225c_modifications")
SCOPE_MOD = ("groupings_and_subgroupings_reviewed", "related_adjustments_treated_as_zero_reviewed",
             "withholding_already_collected_removed", "modifications_approved_and_shares_reviewed")
MODIFICATION = ("partner_id", "kind", "grouping", "subgroup", "amount")
MOD_KINDS = {"amended_return": None, "tax_exempt": None, "rate_c_corporation": Fraction(21),
             "rate_individual_capital_gain_or_qualified_dividend": Fraction(20),
             # 301.6225-2(b)(2): (d)(5) specified passive activity losses of a publicly traded partnership,
             # (d)(7) qualified investment entity deficiency dividends, (d)(8) closing agreements and (d)(9)
             # tax treaties take the approved adjustment out of the total netted partnership adjustment.
             "specified_passive_activity_loss": None, "qie_deficiency_dividend": None,
             "closing_agreement": None, "treaty_exemption": None,
             # 301.6225-2(b)(3)(i)(B)-(C): a closing agreement or treaty that sets a lower rate is a rate
             # modification at the approved rate (given as rate_percent).
             "closing_agreement_rate": "given", "treaty_rate": "given"}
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
        raise guided("Imputed underpayment", "Review digest",
            "Imputed underpayment input changed after review.",
            "Review the changed input again and recompute its digest.")
    mods = "modifications" in q
    shape(q, ROOT + (("modifications",) if mods else ()))
    reviewed(q["reviewed"])
    ident(q["source_id"])
    shape(q["scope"], SCOPE_MOD if mods else SCOPE)
    for v in q["scope"].values():
        reviewed(v)
    year = q["reviewed_year"]
    if type(year) is not int or not 2018 <= year <= 2025:
        raise guided("Imputed underpayment", "Reviewed year",
            "The centralized audit regime applies to years beginning after 2017; reviewed years "
                             "2018-2025 are supported.",
            "Use a reviewed year from 2018 through 2025.")
    try:
        pct = Fraction(q["highest_rate_percent"]) if type(q["highest_rate_percent"]) is str else None
    except (ValueError, ZeroDivisionError):
        pct = None
    if pct is None or not 0 < pct <= 100:
        raise guided("Imputed underpayment", "Highest rate",
            "Enter the highest section 1 or 11 rate for the reviewed year as a percent string.",
            "Enter the highest section 1 or 11 rate as a percent string.")
    review = []
    if pct != 37:
        review.append("The highest section 1 rate for 2018-2025 is 37 percent (section 11 is 21 percent); "
                      "check the rate entered.")

    subgroups, seen = {}, set()
    for a in rows(q["adjustments"], 1000):
        shape(a, ADJ)
        aid = ident(a["adjustment_id"])
        if aid in seen:
            raise guided("Imputed underpayment", "Adjustments",
                "Duplicate adjustment id.",
                "Give each adjustment a unique id.")
        seen.add(aid)
        if a["grouping"] not in GROUPINGS:
            raise guided("Imputed underpayment", "Grouping",
                "Grouping must be reallocation, credit, creditable_expenditure or residual.",
                "Set grouping to reallocation, credit, creditable_expenditure or residual.")
        if a["grouping"] == "credit":
            if a["credit_kind"] not in CREDIT_KINDS:
                raise guided("Imputed underpayment", "Credit grouping",
                    "A credit-grouping adjustment is a credit or a chapter 1 tax, penalty or "
                                     "partnership-calculated imputed underpayment adjustment.",
                    "Move this adjustment to another grouping, or correct its kind.")
        elif a["credit_kind"] is not None:
            raise guided("Imputed underpayment", "Credit kind",
                "Only credit-grouping adjustments take a credit_kind.",
                "Remove credit_kind, or use the credit grouping.")
        key = (a["grouping"], ident(a["subgroup"]))
        sub = subgroups.setdefault(key, {"kind": a["credit_kind"], "net": 0, "ids": []})
        if sub["kind"] != a["credit_kind"]:
            raise guided("Imputed underpayment", "Credit subgroup",
                "A credit subgroup cannot mix credits with chapter 1 tax adjustments.",
                "Put credits and chapter 1 tax adjustments in separate subgroups.")
        sub["net"] += cents(a["amount"], signed=True)
        sub["ids"].append(aid)
    if not subgroups:
        raise guided("Imputed underpayment", "Adjustments",
            "Enter at least one partnership adjustment.",
            "Add at least one partnership adjustment.")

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

    excluded, reduced, mod_rows = 0, Fraction(0), []
    if mods:
        taken = {}
        for m in rows(q["modifications"], 1000):
            given_rate = MOD_KINDS.get(m.get("kind")) == "given" if type(m) is dict else False
            shape(m, MODIFICATION + (("rate_percent",) if given_rate else ()))
            ident(m["partner_id"])
            if m["kind"] not in MOD_KINDS:
                raise guided("Imputed underpayment", "Modifications",
                    "Modification kind must be one of " + ", ".join(sorted(MOD_KINDS)) + " (other modifications "
                    "under 301.6225-2(d)(10) aren't built).",
                    "Choose a modification kind this message lists.")
            key = (m["grouping"], m["subgroup"])
            if key not in subgroups or key not in in_calc or m["grouping"] not in ("reallocation", "residual"):
                raise guided("Imputed underpayment", "Modifications",
                    "A modification applies to a net positive reallocation or residual subgroup.",
                    "Apply the modification to a net positive reallocation or residual subgroup.")
            amt = cents(m["amount"])
            if not amt:
                raise guided("Imputed underpayment", "Modifications",
                    "A modification amount must be more than zero.",
                    "Enter a modification amount above zero.")
            taken[key] = taken.get(key, 0) + amt
            if taken[key] > subgroups[key]["net"]:
                raise guided("Imputed underpayment", "Modifications",
                    "Modifications cannot exceed the subgroup's net positive adjustment.",
                    "Lower the modifications to no more than the subgroup's net positive adjustment.")
            low = MOD_KINDS[m["kind"]]
            if low == "given":
                try:
                    low = Fraction(str(m["rate_percent"]))
                except (ValueError, TypeError, ZeroDivisionError):
                    low = Fraction(-1)
                if low < 0:
                    raise guided("Imputed underpayment", "Rate modification",
                        "rate_percent must be the approved rate as a percent, such as 15.",
                        "Enter the rate from the closing agreement or treaty.")
            if low is None:
                excluded += amt
            else:
                if low >= pct:
                    raise guided("Imputed underpayment", "Rate modification",
                        "A rate modification needs a rate below the highest rate entered.",
                        "Enter a rate below the highest rate.")
                reduced += Fraction(amt) * low / 100
                excluded += amt
            mod_rows.append({"partner_id": m["partner_id"], "kind": m["kind"], "grouping": m["grouping"],
                             "subgroup": m["subgroup"], "amount": usd(amt),
                             "rate_percent": None if low is None else str(low)})
        if not mod_rows:
            raise guided("Imputed underpayment", "Modifications",
                "List the modifications, or leave the modifications key out.",
                "Add modifications, or remove the modifications key.")
        if any(m["kind"].startswith("rate_individual") for m in mod_rows):
            review.append("The 20 percent rate is for adjusted net capital gain and qualified dividends; collectibles "
                          "gain (28 percent) and unrecaptured section 1250 gain (25 percent) are not built, so keep "
                          "them out of an individual rate modification.")
    base = _half_up((Fraction(netted - excluded) * pct + reduced * 100) / 100)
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
            "total_netted_partnership_adjustment": usd(netted),
            "modifications": mod_rows if mods else None,
            "netted_adjustment_at_highest_rate": usd(netted - excluded), "tax_on_netted_adjustment": usd(base),
            "credit_net_positive": usd(credit_pos), "credit_net_negative": usd(credit_neg),
            "chapter_1_net_negative_applied": usd(chap1_used),
            "chapter_1_net_negative_not_taken_into_account": usd(chap1_unused),
            "imputed_underpayment": usd(iu),
            "adjustments_not_resulting_in_imputed_underpayment": [label(k) for k in non_iu],
            "review": review + ["Adjustments that do not result in an imputed underpayment are taken into account "
                                "by the partnership in the adjustment year under 301.6225-3, unless a section "
                                "6226 election pushes them out to the reviewed-year partners."],
            "source": SOURCE}
