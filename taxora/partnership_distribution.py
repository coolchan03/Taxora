"""Partner-side effects of a partnership distribution: section 731 gain or loss, section
732 basis of the distributed property and section 733 basis left in the interest.

Sources (read 2026-12-14 at law.cornell.edu):
- 26 USC 731(a)(1): gain only to the extent money distributed exceeds the partner's
  adjusted basis in the interest immediately before the distribution. 731(a)(2): loss only
  on a liquidating distribution of nothing but money, unrealized receivables (751(c)) and
  inventory (751(d)), to the extent the basis in the interest exceeds the money plus the
  partner's section 732 basis in those receivables and inventory. 731(c)(1) treats
  marketable securities as money for the gain test, at fair market value; they are also
  listed as distributed property, and their section 731(c)(4) basis increase for that
  gain is not computed here (Form 7217 column (e) leaves it out too).
- 732(a): outside a liquidation, distributed property keeps the partnership's adjusted
  basis, but not more than the basis in the interest less money distributed in the same
  transaction. 732(b): in a liquidation, the property's basis equals the basis in the
  interest less money distributed.
- 732(c): that basis goes first to unrealized receivables and inventory, up to the
  partnership's basis in each, then to other property. An increase goes first to property
  with unrealized appreciation, in proportion to it and only up to it, then by fair market
  value; a decrease goes first to property with unrealized depreciation, in proportion to
  it and only up to it, then by adjusted basis as already adjusted.
- Section 733: outside a liquidation, the basis in the interest is reduced (not below zero)
  by money and by the basis of the distributed property.

The result also gives the section 734(b) inputs (gain, loss, and partnership and
distributee bases of each distributed asset) for taxora.section734b, and Form 7217
(Rev. December 2024) Part I lines 3-10 and Part II columns (b), (d) and (e), following its
instructions (https://www.irs.gov/instructions/i7217, read 2026-12-14): line 9 is line 4
less cash (line 5a) only, not below zero; line 10 is the smaller of lines 3 and 9 for a
non-liquidating distribution and line 9 for a liquidating one. Section 751(b), 737,
704(c)(1)(B), 732(f) and the section 731(c)(3) reductions are not modeled; their absence is
a reviewed attestation.

Section 732(d) (optional root key "section_732d"): a transferee who bought or inherited the
interest while no section 754 election was in effect, and who gets property within 2 years
of the transfer, may elect to treat as the partnership's basis the basis the property
would have with a section 743(b) adjustment; the IRS may require it after 2 years when, at
the transfer, partnership property other than money was worth more than 110 percent of its
basis (26 USC 732(d), read 2026-12-14 at law.cornell.edu). Treas. Reg. 1.732-1(d) (2004
CFR, read 2026-12-14): (d)(1)(iii) the election; (d)(1)(iv) the special adjustment is not
reduced by depreciation or depletion; (d)(1)(v) the adjustment applies to like property
received when the transferee relinquished its interest in the adjusted property (reviewed;
the like property's adjustments are entered directly); (d)(1)(vi) the example (inventory 3,500 plus 500, then Assets X 5,111 and
Y 6,389), which the tests reproduce; (d)(2)-(3) the election goes on the return for the
distribution year (or the first year the basis matters) with a schedule showing the
computation and its section 755 allocation; (d)(4) the three conditions that make it
mandatory. The adjustment amounts come from a reviewed section 743(b) computation for the
distributed property. Form 7217 column (b) and line 3 include the adjustment and column
(c)(i) is checked (instructions for Form 7217, read 2026-12-14). In the section 734(b)
inputs the partnership's basis of each distributed asset includes its section 732(d)
adjustment: Treas. Reg. 1.734-1(b)(1)(ii) and (b)(2)(ii) compare the distributee's basis
with "the adjusted basis to the partnership immediately before the distribution ...
(including adjustments under section 743(b) or section 732(d) when applied)", and 1.734-2(a)
says those adjustments "shall be taken into account in applying the rules under section
734(b)" (eCFR, current as of 2025-12-01, read 2026-12-24). The 1.734-2(b) rule for an unused
special adjustment on property kept by the partnership is left to review, since the
adjustments here name only distributed assets.
"""
from datetime import date
from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows, guided
from .section734b import _increase, _decrease

SOURCE = "26 USC 731(a), 732(a)-(c), 733"
ROOT = ("tax_year", "partner", "liquidating", "basis_in_interest_before", "money_distributed",
        "marketable_securities_fmv", "property", "scope", "source_id", "reviewed")
SCOPE = ("no_section_751b_737_or_704c1b", "no_section_732d_732f_or_731c3_reduction",
         "marketable_securities_listed_as_property")
SCOPE_732D = ("no_section_751b_737_or_704c1b", "no_section_732f_or_731c3_reduction",
              "marketable_securities_listed_as_property")
D732 = ("basis", "interest_acquired_date", "distribution_date", "no_section_754_election_at_transfer",
        "adjustments", "distributed_property_is_the_adjusted_property", "mandatory_conditions",
        "computation_source_id", "reviewed")
LIKE_PROPERTY = "like_property_with_relinquished_interest"
MANDATORY = ("fmv_over_110_percent_of_basis_at_transfer", "liquidation_would_shift_basis_to_depreciable_property",
             "adjustment_would_change_basis_of_distributed_property")
PROPERTY = ("asset_id", "kind", "property_class", "partnership_basis", "fair_market_value")
KINDS = ("unrealized_receivable", "inventory", "other")
CLASSES = ("capital_gain", "ordinary_income")


def _place(target, items):
    """Give items bases adding to target, starting from partnership basis (732(c)(2)/(3))."""
    have = sum(i["basis"] for i in items)
    if target == have:
        return {i["asset_id"]: 0 for i in items}
    adj, left = _increase(target - have, items) if target > have else _decrease(have - target, items)
    if left:
        raise guided("Form 7217", "Section 732(c) basis",
            "Section 732(c) could not place all of the basis; review the distributed property.",
            "Review the distributed assets' bases, values and classes so all basis can be assigned.")
    return adj


def _day(v):
    try:
        return date.fromisoformat(v) if type(v) is str and len(v) == 10 else None
    except ValueError:
        return None


def _two_years(d):
    try:
        return d.replace(year=d.year + 2)
    except ValueError:
        return date(d.year + 2, 3, 1)


def _section_732d(v, tax_year=2025):
    """Validate the section 732(d) block; return {asset_id: adjustment cents} and its review notes."""
    shape(v, D732)
    reviewed(v["reviewed"])
    ident(v["computation_source_id"])
    if v["basis"] not in ("election", "mandatory"):
        raise guided("Form 7217", "Section 732(d)",
            "Section 732(d) basis must be election or mandatory.",
            "Set basis to election or mandatory.")
    acquired, dist = _day(v["interest_acquired_date"]), _day(v["distribution_date"])
    if acquired is None or dist is None:
        raise guided("Form 7217", "Section 732(d) dates",
            "Section 732(d) dates must be YYYY-MM-DD.",
            "Enter both dates as YYYY-MM-DD.")
    if dist < acquired:
        raise guided("Form 7217", "Section 732(d) dates",
            "The distribution cannot come before the transfer.",
            "Enter a distribution date on or after the interest acquisition date.")
    if dist.year != tax_year:
        raise guided("Form 7217", "Section 732(d) dates",
            f"The distribution date must fall in tax year {tax_year}.",
            f"Use a distribution dated in {tax_year}.")
    if v["no_section_754_election_at_transfer"] is not True:
        raise guided("Form 7217", "Section 732(d)",
            "With a section 754 election in effect, section 743(b) and Treas. Reg. 1.732-2 apply "
                             "instead of section 732(d).",
            "Use the section 743(b) route when a section 754 election applied at the transfer.")
    same = v["distributed_property_is_the_adjusted_property"]
    if same is not True and same != LIKE_PROPERTY:
        raise guided("Form 7217", "Section 732(d) property",
            "Say true when the distributed property is the property that would have had the "
                             f"special adjustment, or {LIKE_PROPERTY!r} under 1.732-1(d)(1)(v).",
            "Set distributed_property_is_the_adjusted_property to true or the like-property value.")
    within = dist <= _two_years(acquired)
    notes = []
    if same == LIKE_PROPERTY:
        notes.append("Under 1.732-1(d)(1)(v) the special basis adjustment applies to like property received "
                     "because the transferee relinquished, in exchange, its interest in the property that "
                     "would have had the adjustment (whether the partnership kept or disposed of it); the "
                     "adjustments here are on the distributed like property, and both the likeness and the "
                     "relinquishment are reviewed.")
    if v["basis"] == "election":
        if v["mandatory_conditions"] is not None:
            raise guided("Form 7217", "Section 732(d) election",
                "Leave mandatory_conditions null for an election.",
                "Set mandatory_conditions to null for an election.")
        if not within:
            raise guided("Form 7217", "Section 732(d) election",
                "The section 732(d) election is only for a distribution within 2 years of the "
                                 "transfer; after that it applies only when 1.732-1(d)(4) makes it mandatory.",
                "Remove the election for a distribution more than 2 years after the transfer.")
        notes.append("Make the section 732(d) election on the return for the distribution year if depreciable "
                     "property was distributed, otherwise by the first year its basis matters, and attach a "
                     "schedule showing the special basis adjustment and its section 755 allocation "
                     "(1.732-1(d)(2)-(3)).")
    else:
        shape(v["mandatory_conditions"], MANDATORY)
        for k in MANDATORY:
            if v["mandatory_conditions"][k] is not True:
                raise guided("Form 7217", "Section 732(d) mandatory",
                    "Section 732(d) is mandatory only when all three 1.732-1(d)(4) conditions held "
                                     "at the transfer.",
                    "Confirm all three conditions, or remove the mandatory adjustment.")
        notes.append("Section 732(d) applies mandatorily under 1.732-1(d)(4); the partnership must give the "
                     "transferee the information needed (1.732-1(d)(5)).")
    adj = {}
    for a in rows(v["adjustments"], 500):
        shape(a, ("asset_id", "amount"))
        aid = ident(a["asset_id"])
        if aid in adj:
            raise guided("Form 7217", "Section 732(d) adjustments",
                "Duplicate section 732(d) adjustment.",
                "List each asset_id once.")
        adj[aid] = cents(a["amount"], signed=True)
    if not adj:
        raise guided("Form 7217", "Section 732(d) adjustments",
            "Give the section 732(d) special basis adjustment for at least one distributed asset.",
            "Enter an adjustment for at least one distributed asset.")
    return adj, notes


def calculate(q, expected_digest):
    """Return section 731 gain or loss, each asset's section 732 basis and the section 733 basis left."""
    if type(expected_digest) is not str or digest(q) != expected_digest:
        raise guided("Form 7217", "Review digest",
            "Distribution input changed after review.",
            "Review the changed distribution input again and recompute its digest.")
    if "section_732d" not in q:
        shape(q, ROOT)
    reviewed(q["reviewed"])
    ident(q["source_id"])
    if type(q["tax_year"]) is not int or q["tax_year"] not in (2024, 2025):
        raise guided("Form 7217", "Tax year",
            "Distribution workpaper supports tax years 2024 and 2025 only.",
            "Use tax_year 2024 or 2025.")
    special, notes = {}, []
    if "section_732d" in q:
        shape(q, ROOT + ("section_732d",))
        special, notes = _section_732d(q["section_732d"], q["tax_year"])
        shape(q["scope"], SCOPE_732D)
    else:
        shape(q["scope"], SCOPE)
    for v in q["scope"].values():
        reviewed(v)
    partner = ident(q["partner"])
    if type(q["liquidating"]) is not bool:
        raise guided("Form 7217", "Liquidating",
            "Say whether the distribution liquidates the partner's interest.",
            "Set liquidating to true or false.")
    outside = cents(q["basis_in_interest_before"])
    money = cents(q["money_distributed"])
    securities = cents(q["marketable_securities_fmv"])
    hot, other, seen = [], [], set()
    for p in rows(q["property"], 500):
        shape(p, PROPERTY)
        aid = ident(p["asset_id"])
        if aid in seen:
            raise guided("Form 7217", "Distributed property",
                "Duplicate distributed asset id.",
                "List each asset_id once.")
        seen.add(aid)
        if p["kind"] not in KINDS or p["property_class"] not in CLASSES:
            raise guided("Form 7217", "Distributed property",
                "Distributed property needs a kind and a section 755 property class.",
                "Enter a supported kind and section 755 property class for each asset.")
        if p["kind"] != "other" and p["property_class"] != "ordinary_income":
            raise guided("Form 7217", "Distributed property",
                "Unrealized receivables and inventory are ordinary income property.",
                "Set property_class to ordinary_income for receivables and inventory.")
        own = cents(p["partnership_basis"])
        basis = own + special.get(aid, 0)
        if basis < 0:
            raise guided("Form 7217", "Section 732(d) adjustments",
                "A section 732(d) decrease cannot take an asset's basis below zero.",
                "Reduce the section 732(d) decrease to no more than the asset's basis.")
        item = {"asset_id": aid, "kind": p["kind"], "class": p["property_class"], "own": own,
                "special": special.get(aid, 0), "basis": basis, "fmv": cents(p["fair_market_value"])}
        (other if p["kind"] == "other" else hot).append(item)
    if set(special) - seen:
        raise guided("Form 7217", "Section 732(d) adjustments",
            "A section 732(d) adjustment names an asset that was not distributed.",
            "Adjust only assets listed as distributed.")
    gain = max(0, money + securities - outside)
    available = max(0, outside - money)
    hot_basis = sum(i["basis"] for i in hot)
    other_basis = sum(i["basis"] for i in other)
    if q["liquidating"]:
        to_place = available
    else:
        to_place = min(available, hot_basis + other_basis)
    hot_target = min(to_place, hot_basis)
    other_target = to_place - hot_target
    loss = 0
    if q["liquidating"] and not other and other_target:
        loss, other_target = other_target, 0
    if other_target and not other:
        raise guided("Form 7217", "Basis allocation",
            "Basis is left for other property, but none was distributed.",
            "Add the distributed other property, or review the outside basis and cash amounts.")
    adj = _place(hot_target, hot) if hot else {}
    if other:
        adj.update(_place(other_target, other))
    assets = []
    for i in hot + other:
        new = i["basis"] + adj[i["asset_id"]]
        row = {"asset_id": i["asset_id"], "kind": i["kind"], "property_class": i["class"],
               "partnership_basis": usd(i["own"]), "distributee_basis": usd(new)}
        if "section_732d" in q:
            row["special_basis_adjustment_732d"] = usd(i["special"])
            row["basis_before_section_732"] = usd(i["basis"])
        assets.append(row)
    placed = sum(i["basis"] + adj[i["asset_id"]] for i in hot + other)
    after = 0 if q["liquidating"] else max(0, outside - money - placed)
    line3 = hot_basis + other_basis
    line5c = money + securities
    line6 = min(outside, line5c)
    line9 = max(0, outside - money)
    form7217 = None
    if hot or other:
        form7217 = {"revision": "December 2024", "1": q["liquidating"], "3": usd(line3), "4": usd(outside),
                    "5a": usd(money), "5b": usd(securities), "5c": usd(line5c), "6": usd(line6),
                    "7": usd(line5c - line6), "9": usd(line9),
                    "10": usd(line9 if q["liquidating"] else min(line3, line9)),
                    "part_ii": [{"asset_id": i["asset_id"], "b": usd(i["basis"]), "d": usd(i["fmv"]),
                                 "e": a["distributee_basis"]} for i, a in zip(hot + other, assets)]}
        if "section_732d" in q:
            for row, i in zip(form7217["part_ii"], hot + other):
                row["c_i_732d"] = bool(i["special"])
        # With a section 731(a)(2) loss, line 9 exceeds the receivables' and inventory's basis.
        if not loss and form7217["10"] != usd(placed):
            raise guided("Form 7217", "Line 10",
                "Form 7217 line 10 does not equal the Part II column (e) total.",
                "Review the distributed asset amounts so line 10 equals the Part II column (e) total.")
    inputs_734b = {"gain_recognized_731a1": usd(gain), "loss_recognized_731a2": usd(loss),
                   "distributed_property": [{"asset_id": a["asset_id"], "property_class": a["property_class"],
                                             "partnership_basis": usd(i["basis"]),
                                             "distributee_basis": a["distributee_basis"]}
                                            for i, a in zip(hot + other, assets)]}
    out = {"tax_year": q["tax_year"], "partner": partner, "liquidating": q["liquidating"],
            "gain_recognized_731a1": usd(gain), "loss_recognized_731a2": usd(loss),
            "basis_in_interest_after": usd(after), "distributed_property": assets, "form_7217": form7217,
            "section_734b_inputs": inputs_734b, "source": SOURCE}
    if "section_732d" in q:
        out["section_732d"] = {"basis": q["section_732d"]["basis"],
                               "review": notes + ["The section 734(b) inputs include each distributed asset's section "
                                                  "732(d) adjustment in the partnership's basis (Regs. 1.734-1(b) and "
                                                  "1.734-2(a)); if the transferee had a special adjustment on property "
                                                  "the partnership keeps, apply 1.734-2(b) to it by hand."]}
    return out
