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
704(c)(1)(B), 732(d), 732(f) and the section 731(c)(3) reductions are not modeled; their
absence is a reviewed attestation.
"""
from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows
from .section734b import _increase, _decrease

SOURCE = "26 USC 731(a), 732(a)-(c), 733"
ROOT = ("tax_year", "partner", "liquidating", "basis_in_interest_before", "money_distributed",
        "marketable_securities_fmv", "property", "scope", "source_id", "reviewed")
SCOPE = ("no_section_751b_737_or_704c1b", "no_section_732d_732f_or_731c3_reduction",
         "marketable_securities_listed_as_property")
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
        raise WorkpaperError("Section 732(c) could not place all of the basis; review the distributed property.")
    return adj


def calculate(q, expected_digest):
    """Return section 731 gain or loss, each asset's section 732 basis and the section 733 basis left."""
    if type(expected_digest) is not str or digest(q) != expected_digest:
        raise WorkpaperError("Distribution input changed after review.")
    shape(q, ROOT)
    reviewed(q["reviewed"])
    ident(q["source_id"])
    if q["tax_year"] != 2025:
        raise WorkpaperError("Distribution workpaper supports tax year 2025 only.")
    shape(q["scope"], SCOPE)
    for v in q["scope"].values():
        reviewed(v)
    partner = ident(q["partner"])
    if type(q["liquidating"]) is not bool:
        raise WorkpaperError("Say whether the distribution liquidates the partner's interest.")
    outside = cents(q["basis_in_interest_before"])
    money = cents(q["money_distributed"])
    securities = cents(q["marketable_securities_fmv"])
    hot, other, seen = [], [], set()
    for p in rows(q["property"], 500):
        shape(p, PROPERTY)
        aid = ident(p["asset_id"])
        if aid in seen:
            raise WorkpaperError("Duplicate distributed asset id.")
        seen.add(aid)
        if p["kind"] not in KINDS or p["property_class"] not in CLASSES:
            raise WorkpaperError("Distributed property needs a kind and a section 755 property class.")
        if p["kind"] != "other" and p["property_class"] != "ordinary_income":
            raise WorkpaperError("Unrealized receivables and inventory are ordinary income property.")
        item = {"asset_id": aid, "kind": p["kind"], "class": p["property_class"],
                "basis": cents(p["partnership_basis"]), "fmv": cents(p["fair_market_value"])}
        (other if p["kind"] == "other" else hot).append(item)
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
        raise WorkpaperError("Basis is left for other property, but none was distributed.")
    adj = _place(hot_target, hot) if hot else {}
    if other:
        adj.update(_place(other_target, other))
    assets = []
    for i in hot + other:
        new = i["basis"] + adj[i["asset_id"]]
        assets.append({"asset_id": i["asset_id"], "kind": i["kind"], "property_class": i["class"],
                       "partnership_basis": usd(i["basis"]), "distributee_basis": usd(new)})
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
                    "part_ii": [{"asset_id": a["asset_id"], "b": a["partnership_basis"],
                                 "d": usd(next(i["fmv"] for i in hot + other if i["asset_id"] == a["asset_id"])),
                                 "e": a["distributee_basis"]} for a in assets]}
        # With a section 731(a)(2) loss, line 9 exceeds the receivables' and inventory's basis.
        if not loss and form7217["10"] != usd(placed):
            raise WorkpaperError("Form 7217 line 10 does not equal the Part II column (e) total.")
    return {"tax_year": 2025, "partner": partner, "liquidating": q["liquidating"],
            "gain_recognized_731a1": usd(gain), "loss_recognized_731a2": usd(loss),
            "basis_in_interest_after": usd(after), "distributed_property": assets, "form_7217": form7217,
            "section_734b_inputs": {"gain_recognized_731a1": usd(gain), "loss_recognized_731a2": usd(loss),
                                    "distributed_property": [{k: a[k] for k in ("asset_id", "property_class",
                                                                                 "partnership_basis",
                                                                                 "distributee_basis")}
                                                             for a in assets]},
            "source": SOURCE}
