"""Recovery of a positive section 743(b) adjustment, and its effect on the transferee's
gain or loss when the partnership sells the property.

Sources (read 2026-12-14 at law.cornell.edu):
- 26 CFR 1.743-1(j)(1)-(2): the adjustment is to the transferee alone; the partnership
  first computes and allocates its items, then adjusts the transferee's distributive
  share, reported on Schedules K and K-1, without changing the transferee's capital
  account.
- 1.743-1(j)(3)(i): the transferee's gain or loss on a sale of partnership property is its
  share of the partnership's gain or loss, reduced by a positive adjustment allocated to
  that property and increased by a negative one.
- 1.743-1(j)(4)(i)(A)-(B)(1): the positive adjustment recovered in a year is added to the
  transferee's share of depreciation or amortization; the increased portion of basis is
  treated as newly purchased recovery property placed in service when the transfer
  occurs, and any applicable recovery period and method may be used.
- 1.743-1(j)(4)(ii)(A): a negative adjustment recovered in a year first reduces the
  transferee's distributive share of depreciation or amortization from that property; any
  excess reduces its share of depreciation or amortization from other partnership
  property; any remaining excess is taken into account as ordinary income.
- 1.743-1(j)(4)(ii)(B): for section 168, the decrease to recovery property is recovered
  over the property's remaining useful life; the amount recovered in a year is the
  decrease times the partnership's adjusted basis recovered that year over the
  partnership's adjusted basis in the property at the transfer, before any adjustments.
  Checked against Example 2 there (a $30,000 decrease on property with $60,000 of basis
  at the transfer, $20,000 recovered a year: $10,000 a year, T's $15,000 share nets to
  $5,000).

This module recovers a 2025 increase with the MACRS General Depreciation System tables in
taxora.macrs (half-year or mid-quarter convention, 3 to 20 years); the recovery period and
the convention are reviewed inputs. A decrease is recovered by the (j)(4)(ii)(B) ratio,
whose inputs (the partnership's basis at the transfer and the basis it recovered in the
year) are reviewed; the regulation names no order among other properties, so the
excess over the property's own share is applied to the transferee's whole share from
other property and only the total ordinary income is reported.

Bonus depreciation on an increase, 26 CFR 1.168(k)-2(b)(3)(iv)(D) (read 2026-12-14 at
law.cornell.edu): each partner is treated as having a depreciable interest in its share of
partnership property, and a 743(b) increase in depreciable property meets the used-property
rules if neither the transferee nor a predecessor had a depreciable interest in the portion
of the property that gets the adjustment (the lookback is the five calendar years before
the placed-in-service year and the part of that year before it) and the transfer meets the
section 179(d)(2) related-party and carryover-basis rules and the 179(d)(3) cost rule,
relatedness tested between transferor and transferee of the interest ((b)(3)(vii)
Examples 14-17: a $105 adjustment qualifies; a related buyer, a section 1014 basis and a
prior depreciable interest do not). The rate comes from taxora.bonus_depreciation with the
transfer as the acquisition (100% after January 19, 2025 unless the 40%/60% transitional
election is made); each condition is a reviewed attestation and MACRS applies to the rest.

Remedial-method property, 1.743-1(j)(4)(i)(B)(2) (read 2026-12-14): when the partnership uses
the 1.704-3(d) remedial method for the property, the part of an increase attributable to
section 704(c) built-in gain is recovered over the remaining recovery period for the
partnership's excess book basis, and the rest as newly purchased property; this does not
apply when a partnership that is not publicly traded recovers the increase with bonus
depreciation ((j)(4)(i)(C) Example 2: a $320,000 adjustment, all from built-in gain, is
recovered over the remaining period for that gain). Here that part is recovered in the
same proportion as the partnership's excess book basis (its excess book basis recovered in
the year over the amount left at the transfer, both reviewed); the attributable part is a
reviewed entry. Section 179 and other methods are not built and are refused.
"""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows, guided
from .bonus_depreciation import rate as bonus_rate
from .macrs import MacrsError, schedule

SOURCE = "26 CFR 1.743-1(j)(1)-(4)"
ROOT = ("tax_year", "transferee", "transfer_date", "properties", "other_property_depreciation_share",
        "source_id", "reviewed")
PROPERTY = ("asset_id", "adjustment", "recovery", "sale")
RECOVERY = ("method", "recovery_years", "convention")
REMEDIAL = ("method", "portion_from_704c_built_in_gain", "excess_book_basis_at_transfer",
            "excess_book_basis_recovered_in_year", "rest")
BONUS = ("no_prior_depreciable_interest_in_lookback", "transferor_not_related_under_179d2",
         "basis_not_carryover_or_1014_and_cost_under_179d3", "no_binding_contract_before_transfer",
         "long_production_or_aircraft", "elect_transitional_40_60", "elect_out_for_class")
DECREASE = ("method", "partnership_basis_at_transfer", "partnership_basis_recovered_in_year",
            "transferee_share_of_depreciation")
SALE = ("transferee_share_of_partnership_gain_loss",)


def calculate(q, expected_digest):
    """Return the 2025 recovery of each adjustment and the (j)(3)(i) sale effect."""
    if type(expected_digest) is not str or digest(q) != expected_digest:
        raise guided("Section 743(b) recovery", "Review digest",
            "Section 743(b) recovery input changed after review.",
            "Review the changed input again and recompute its digest.")
    shape(q, ROOT)
    reviewed(q["reviewed"])
    ident(q["source_id"])
    if type(q["tax_year"]) is not int or q["tax_year"] not in (2024, 2025):
        raise guided("Section 743(b) recovery", "Tax year",
            "Section 743(b) recovery supports tax years 2024 and 2025 only.",
            "Use tax_year 2024 or 2025.")
    transferee = ident(q["transferee"])
    try:
        when = date.fromisoformat(q["transfer_date"]) if type(q["transfer_date"]) is str else None
    except ValueError:
        when = None
    if when is None or when.isoformat() != q["transfer_date"] or when.year != q["tax_year"]:
        raise guided("Section 743(b) recovery", "Transfer date",
            f"The adjustment is placed in service at a {q['tax_year']} transfer (YYYY-MM-DD).",
            f"Enter a {q['tax_year']} transfer date as YYYY-MM-DD.")
    out, seen, total, decreases = [], set(), 0, []
    for p in rows(q["properties"], 500):
        shape(p, PROPERTY)
        aid = ident(p["asset_id"])
        if aid in seen:
            raise guided("Section 743(b) recovery", "Assets",
                "Duplicate section 743(b) asset id.",
                "List each asset id once.")
        seen.add(aid)
        adj = cents(p["adjustment"], signed=True)
        row = {"asset_id": aid, "adjustment": usd(adj)}
        deduction = 0
        if adj < 0:
            deduction = _decrease(p["recovery"], adj, row, decreases)
        elif p["recovery"] is not None:
            r = p["recovery"]
            if type(r) is dict and r.get("method") == "remedial_704c":
                deduction = _remedial(r, adj, when, row)
            else:
                deduction = _increase(r, adj, when, row)
            row["first_year_recovery"] = usd(deduction)
            total += deduction
        remaining = adj - deduction
        row["adjustment_remaining"] = usd(remaining)
        if p["sale"] is not None:
            shape(p["sale"], SALE)
            share = cents(p["sale"]["transferee_share_of_partnership_gain_loss"], signed=True)
            row["transferee_gain_loss_on_sale"] = usd(share - remaining)
            row["adjustment_remaining"] = usd(0)
        out.append(row)
    result = {"tax_year": q["tax_year"], "transferee": transferee, "properties": out,
              "additional_depreciation_to_transferee": usd(total),
              "review": ["Report the recovery as an adjustment to the transferee's distributive share on Schedules K "
                         "and K-1; it does not change the transferee's capital account (1.743-1(j)(2))."],
              "source": SOURCE}
    other = q["other_property_depreciation_share"]
    if not decreases:
        if other is not None:
            raise guided("Section 743(b) recovery", "Other-property depreciation",
                "Other-property depreciation is used only to absorb a recovered decrease.",
                "Remove the other-property depreciation; there is no recovered decrease to absorb.")
        return result
    excess = sum(ex for ex, _ in decreases)
    if excess and other is None:
        raise guided("Section 743(b) recovery", "Recovered decrease",
            "A recovered decrease exceeds the property's depreciation share; enter the transferee's "
                             "share of depreciation and amortization from other partnership property.",
            "Enter the transferee's share of other partnership depreciation and amortization.")
    pool = sum(left for _, left in decreases) + (cents(other) if other is not None else 0)
    absorbed = min(excess, pool)
    result.update({"decrease_excess_over_own_share": usd(excess),
                   "decrease_applied_to_other_property": usd(absorbed),
                   "ordinary_income_from_decrease": usd(excess - absorbed)})
    result["review"].append("The excess of a recovered decrease reduces the transferee's depreciation and "
                            "amortization from other partnership property, then is ordinary income "
                            "(1.743-1(j)(4)(ii)(A)); the regulation names no order among other properties.")
    return result


def _increase(r, adj, when, row):
    """Recover an increase as newly purchased property (1.743-1(j)(4)(i)(B)(1)); cents."""
    bonus = 0
    if type(r) is dict and r.get("method") == "macrs_gds_with_bonus":
        shape(r, RECOVERY + ("bonus",))
        bonus = _bonus(r["bonus"], adj, when, row)
    else:
        shape(r, RECOVERY)
        if r["method"] != "macrs_gds":
            raise guided("Section 743(b) recovery", "Increase recovery",
                "Only MACRS GDS recovery of a section 743(b) increase is built.",
                "Use MACRS GDS for the increase, or figure it outside the package.")
    try:
        sched = schedule(Decimal(adj - bonus) / 100, r["recovery_years"], r["convention"])
    except MacrsError as e:
        raise guided("Section 743(b) recovery", "Increase recovery",
            str(e),
            "Correct the recovery input this message names.") from None
    row.update({"recovery_years": r["recovery_years"], "convention": r["convention"],
                "schedule": [usd(int(s["amount"] * 100)) for s in sched]})
    return bonus + int(sched[0]["amount"] * 100)


def _remedial(r, adj, when, row):
    """Recover the built-in gain part with the excess book basis (1.743-1(j)(4)(i)(B)(2))."""
    shape(r, REMEDIAL)
    part = cents(r["portion_from_704c_built_in_gain"])
    left = cents(r["excess_book_basis_at_transfer"])
    used = cents(r["excess_book_basis_recovered_in_year"])
    if part > adj:
        raise guided("Section 743(b) recovery", "Remedial method",
            "The built-in gain part cannot exceed the adjustment.",
            "Lower the built-in gain part to no more than the adjustment.")
    if left <= 0 or used > left:
        raise guided("Section 743(b) recovery", "Remedial method",
            "The excess book basis recovered in the year must be within the amount at the transfer.",
            "Check the excess book basis recovered against the amount at the transfer.")
    first = (part * used * 2 + left) // (2 * left)
    rest = adj - part
    row.update({"built_in_gain_part": usd(part), "built_in_gain_part_recovered": usd(first)})
    if rest == 0:
        if r["rest"] is not None:
            raise guided("Section 743(b) recovery", "Remedial method",
                "No rest of the adjustment is left to recover.",
                "Remove the rest-of-adjustment entry; nothing is left to recover.")
        return first
    if type(r["rest"]) is not dict or r["rest"].get("method") == "remedial_704c":
        raise guided("Section 743(b) recovery", "Remedial method",
            "Give the newly purchased property recovery for the rest of the adjustment.",
            "Enter the newly purchased property recovery for the rest of the adjustment.")
    if r["rest"].get("method") == "macrs_gds_with_bonus":
        raise guided("Section 743(b) recovery", "Remedial method",
            "With bonus depreciation the remedial split does not apply to a partnership that is "
                             "not publicly traded; recover the whole increase with macrs_gds_with_bonus.",
            "Recover the whole increase with macrs_gds_with_bonus.")
    sub = {}
    first += _increase(r["rest"], rest, when, sub)
    row["rest_recovery"] = dict(sub, amount=usd(rest))
    return first


def _bonus(b, adj, when, row):
    """Special depreciation allowance on an increase (1.168(k)-2(b)(3)(iv)(D)); cents."""
    shape(b, BONUS)
    if any(type(b[k]) is not bool for k in BONUS):
        raise guided("Section 743(b) recovery", "Bonus depreciation",
            "Answer each bonus depreciation item true or false.",
            "Answer every bonus depreciation item true or false.")
    if b["elect_out_for_class"]:
        row["special_depreciation_allowance"] = usd(0)
        row["bonus_note"] = "Election out for the class; attach the Form 4562 election statement."
        return 0
    if not all(b[k] for k in BONUS[:4]):
        raise guided("Section 743(b) recovery", "Bonus depreciation",
            "The adjustment qualifies for bonus depreciation only when every used-property "
                             "condition of 1.168(k)-2(b)(3)(iv)(D) is met; otherwise use macrs_gds.",
            "Use macrs_gds unless every used-property condition is met.")
    try:
        pct = bonus_rate(when.year, acquired_after_jan19_2025=when > date(2025, 1, 19),
                         long_production_or_aircraft=b["long_production_or_aircraft"],
                         elect_transitional=b["elect_transitional_40_60"])
    except ValueError as e:
        raise guided("Section 743(b) recovery", "Bonus depreciation",
            str(e),
            "Correct the depreciation input this message names.") from None
    amount = int((Decimal(adj) * pct).to_integral_value(rounding=ROUND_HALF_UP))
    row["special_depreciation_rate"] = str(pct)
    row["special_depreciation_allowance"] = usd(amount)
    return amount


def _decrease(r, adj, row, decreases):
    """Recover a decrease under 1.743-1(j)(4)(ii)(B); return the amount recovered this year."""
    if r is None:
        return 0
    shape(r, DECREASE)
    if r["method"] != "section168_remaining_life":
        raise guided("Section 743(b) recovery", "Decrease recovery",
            "A section 743(b) decrease is recovered only by the 1.743-1(j)(4)(ii)(B) ratio here.",
            "Use the 1.743-1(j)(4)(ii)(B) ratio method for the decrease.")
    basis = cents(r["partnership_basis_at_transfer"])
    recovered = cents(r["partnership_basis_recovered_in_year"])
    own = cents(r["transferee_share_of_depreciation"])
    if basis <= 0 or recovered > basis:
        raise guided("Section 743(b) recovery", "Decrease recovery",
            "The partnership's recovery in the year must be within its basis at the transfer.",
            "Check the year's recovery against the partnership's basis at the transfer.")
    # Decrease times recovered over basis, rounded half up to the cent.
    amount = (-adj * recovered * 2 + basis) // (2 * basis)
    reduce = min(amount, own)
    decreases.append((amount - reduce, own - reduce))
    row.update({"decrease_recovered": usd(amount), "transferee_share_of_depreciation": usd(own),
                "net_depreciation_from_property": usd(own - reduce)})
    return -amount
