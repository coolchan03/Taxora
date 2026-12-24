"""Schedule K-1 (Form 1065) reporting of section 743(b) adjustments for 2025.

Sources (read 2026-12-14):
- 2025 Partner's Instructions for Schedule K-1 (Form 1065), irs.gov/pub/irs-prior/i1065sk1--2025.pdf:
  box 11 code F reports "the net positive income adjustment resulting from all section
  743(b) basis adjustments"; box 13 code V reports "the net negative income adjustment
  resulting from all section 743(b) basis adjustments"; under both, "The partnership will
  provide your section 743(b) adjustment net of cost recovery at year end by asset
  grouping in box 20, code U." The general section 743(b) adjustments paragraph says the
  partner reports each adjustment as a separate item, following the instructions for the
  partnership item being adjusted.
- IRS "Clarifications for disregarded entity reporting and Section 743(b) reporting"
  (updated 2026-08-21): Example Q4-3 nets $1,000 of extra depreciation from a positive
  adjustment against $600 of income from a negative adjustment and reports $400 in box 13
  code V; FAQ 6 (written for 2021) reports the total net unrecovered adjustment in box 20
  code U as one number with a statement by asset category.

This module nets each partner's reviewed 2025 income adjustments from all of that
partner's 743(b) adjustments into box 11 code F or box 13 code V (never both), totals the
unrecovered adjustments at year end for box 20 code U, and builds the statement by asset
grouping and by the partnership item each adjustment changes. The asset groupings are the
partnership's reviewed categories; the instructions do not list them.
"""
from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows, guided

SOURCE = "2025 Partner's Instructions for Schedule K-1 (Form 1065), box 11 code F, box 13 code V, box 20 code U"
ROOT = ("tax_year", "partners", "source_id", "reviewed")
PARTNER = ("partner_id", "items")
ITEM = ("asset_id", "asset_grouping", "partnership_item", "income_adjustment", "unrecovered_at_year_end")
PARTNERSHIP_ITEMS = ("depreciation_or_amortization", "gain_or_loss_on_sale", "ordinary_income_from_decrease")


def calculate(q, expected_digest):
    """Return each partner's box 11 code F, box 13 code V and box 20 code U with statements."""
    if type(expected_digest) is not str or digest(q) != expected_digest:
        raise guided("Schedule K-1 (Form 1065)", "Section 743(b) review digest",
            "Section 743(b) K-1 input changed after review.",
            "Review the changed input again and recompute its digest.")
    shape(q, ROOT)
    reviewed(q["reviewed"])
    ident(q["source_id"])
    if type(q["tax_year"]) is not int or q["tax_year"] not in (2024, 2025):
        raise guided("Schedule K-1 (Form 1065)", "Tax year",
            "Section 743(b) K-1 reporting supports tax years 2024 and 2025 only.",
            "Use tax_year 2024 or 2025.")
    out, partners = [], set()
    for p in rows(q["partners"], 2000):
        shape(p, PARTNER)
        pid = ident(p["partner_id"])
        if pid in partners:
            raise guided("Schedule K-1 (Form 1065)", "Section 743(b) partners",
                "Duplicate partner in section 743(b) reporting.",
                "List each partner once.")
        partners.add(pid)
        net, unrecovered, groups, by_item, assets = 0, 0, {}, {}, set()
        for it in rows(p["items"], 500):
            shape(it, ITEM)
            key = (ident(it["asset_id"]), it["partnership_item"])
            if key in assets:
                raise guided("Schedule K-1 (Form 1065)", "Section 743(b) items",
                    "Enter each asset's adjustment to a partnership item once.",
                    "Enter each asset's adjustment to an item once.")
            assets.add(key)
            if it["partnership_item"] not in PARTNERSHIP_ITEMS:
                raise guided("Schedule K-1 (Form 1065)", "Section 743(b) items",
                    "Unknown partnership item for a section 743(b) adjustment.",
                    "Use a listed partnership item.")
            group = ident(it["asset_grouping"])
            income = cents(it["income_adjustment"], signed=True)
            left = cents(it["unrecovered_at_year_end"], signed=True)
            net += income
            unrecovered += left
            groups[group] = groups.get(group, 0) + left
            by_item[it["partnership_item"]] = by_item.get(it["partnership_item"], 0) + income
        if not assets:
            raise guided("Schedule K-1 (Form 1065)", "Section 743(b) items",
                "A partner listed for section 743(b) reporting needs at least one item.",
                "Give each listed partner at least one item.")
        row = {"partner_id": pid,
               "box_11_code_F": usd(net) if net > 0 else None,
               "box_13_code_V": usd(-net) if net < 0 else None,
               "box_20_code_U": usd(unrecovered),
               "statement": {"income_adjustment_by_partnership_item": {k: usd(v) for k, v in sorted(by_item.items())},
                             "unrecovered_by_asset_grouping": {k: usd(v) for k, v in sorted(groups.items())}}}
        out.append(row)
    return {"tax_year": q["tax_year"], "partners": out,
            "review": ["Box 11 code F and box 13 code V carry the net of all of a partner's section 743(b) income "
                       "adjustments; the statement shows each partnership item adjusted, which the partner reports "
                       "separately.",
                       "Asset groupings for box 20 code U are the partnership's reviewed categories."],
            "source": SOURCE}


def items_from_recovery(recovery, groupings):
    """Turn a taxora.section743b_recovery result into reviewed K-1 items for its transferee.

    groupings maps each asset id to its reviewed asset grouping. A positive adjustment's
    recovery lowers income; a recovered decrease raises it (the part beyond the transferee's
    depreciation shares is the ordinary income in (j)(4)(ii)(A)); a sale changes the
    transferee's gain by the adjustment left before the sale ((j)(3)(i)).
    """
    if type(recovery) is not dict or type(groupings) is not dict:
        raise guided("Schedule K-1 (Form 1065)", "Section 743(b) items",
            "A section 743(b) recovery result and asset groupings are required.",
            "Pass a recovery result and asset groupings.")
    items = []
    for p in recovery["properties"]:
        aid = p["asset_id"]
        if aid not in groupings:
            raise guided("Schedule K-1 (Form 1065)", "Asset groupings",
                "Every asset needs a reviewed grouping.",
                "Give every asset a reviewed grouping.")
        adj = cents(p["adjustment"], signed=True)
        if adj > 0:
            change = -cents(p.get("first_year_recovery", "0.00"))
        else:
            change = cents(p.get("decrease_recovered", "0.00"))
        if change:
            items.append({"asset_id": aid, "asset_grouping": groupings[aid],
                          "partnership_item": "depreciation_or_amortization",
                          "income_adjustment": usd(change), "unrecovered_at_year_end": usd(0)})
        left = adj + change  # unrecovered after this year's recovery
        if "transferee_gain_loss_on_sale" in p:
            items.append({"asset_id": aid, "asset_grouping": groupings[aid], "partnership_item": "gain_or_loss_on_sale",
                          "income_adjustment": usd(-left), "unrecovered_at_year_end": usd(0)})
            left = 0
        if items and items[-1]["asset_id"] == aid:
            items[-1]["unrecovered_at_year_end"] = usd(left)
        elif left:
            items.append({"asset_id": aid, "asset_grouping": groupings[aid],
                          "partnership_item": "depreciation_or_amortization",
                          "income_adjustment": usd(0), "unrecovered_at_year_end": usd(left)})
    return {"partner_id": recovery["transferee"], "items": items}


def k1_amounts(partner_row):
    """Return the coded Schedule K-1 amounts for one partner row of calculate()."""
    out = {"20U": partner_row["box_20_code_U"]}
    if partner_row["box_11_code_F"] is not None:
        out["11F"] = partner_row["box_11_code_F"]
    if partner_row["box_13_code_V"] is not None:
        out["13V"] = partner_row["box_13_code_V"]
    return out
