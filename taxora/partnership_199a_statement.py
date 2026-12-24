"""Section 199A information each partner gets with Schedule K-1 (Form 1065), tax year 2025.

This is the statement behind Schedule K-1 box 20, code Z. It reports, for each trade
or business the partnership conducts directly, each partner's share of qualified
business income (QBI), W-2 wages and unadjusted basis immediately after acquisition
(UBIA) of qualified property, and whether the business is a specified service trade
or business (SSTB). Items a lower-tier partnership or other relevant passthrough
entity (RPE) reported to this partnership, and each partner's share of qualified
REIT dividends and qualified publicly traded partnership (PTP) income, go on the
same attachment.

Sources (read 2026-12-14):
- 26 CFR 1.199A-6(b)(3)(i) and (ii): an RPE reports on each owner's Schedule K-1 the
  owner's allocable share of QBI, W-2 wages and UBIA for each trade or business it is
  engaged in directly, whether each is an SSTB, the same items reported to it by a
  lower-tier RPE, and the owner's share of qualified REIT dividends and qualified PTP
  income or loss. Under (b)(3)(iii), positive QBI, W-2 wages or UBIA that the RPE
  fails to report is presumed to be zero.
- 26 CFR 1.199A-2(a)(3)(ii): a partner's share of UBIA follows how the partnership
  would allocate depreciation under 1.704-1(b)(2)(iv)(g) on the last day of the year.
- 26 CFR 1.199A-2(b)(4): an RPE's wage expense is allocated and reported to its owners
  as the Code requires, with the associated W-2 wages.
- 26 CFR 1.199A-4(b)(1)(iv) and (c)(4)(i): no SSTB may be aggregated, and an RPE that
  aggregates attaches to each K-1 a statement naming each aggregated trade or
  business, with a description, the name and EIN of each entity, and any business
  formed, ceased, acquired or disposed of during the year.

What this module does not decide: whether an activity is a trade or business, whether
it is an SSTB, whether the aggregation tests are met, and the amounts of QBI, W-2
wages and UBIA. Those are reviewed inputs. Each partner's share is allocated by the
reviewed allocation weights for that item, in cents, by largest remainder.
"""
from fractions import Fraction
import re

from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows, guided
from .scorp_allocation import _allocate

SOURCE = ("26 CFR 1.199A-6(b)(3); 1.199A-2(a)(3)(ii) and (b)(4); 1.199A-4(b)(1)(iv) and (c)(4)(i)")
ROOT = ("tax_year", "partners", "businesses", "lower_tier_items", "qualified_reit_dividends",
        "qualified_ptp_income", "source_id", "reviewed")
BUSINESS = ("business_id", "name", "sstb", "aggregation", "qbi", "qbi_allocation", "w2_wages",
            "wage_expense_allocation", "ubia", "year_end_depreciation_allocation", "source_id", "reviewed")
AGGREGATION = ("trades", "requirements_reviewed")
AGGREGATED_TRADE = ("description", "entity_name", "ein", "change_this_year")
CHANGES = ("none", "formed", "ceased", "acquired", "disposed")
LOWER_TIER = ("item_id", "rpe_name", "rpe_ein", "business_name", "sstb", "qbi", "w2_wages", "ubia",
              "allocation", "source_id", "reviewed")
POOLED = ("amount", "allocation", "source_id", "reviewed")
EIN = re.compile(r"\d{2}-\d{7}")


def _text(v, label):
    if type(v) is not str or not v.strip() or len(v) > 200:
        raise guided("Section 199A statement (Schedule K-1 box 20 code Z)", label,
            f"Section 199A statement needs a {label}.",
            "Enter the " + label + " as 1 to 200 characters.")
    return v.strip()


def _ein(v):
    if type(v) is not str or not EIN.fullmatch(v):
        raise guided("Section 199A statement (Schedule K-1 box 20 code Z)", "EIN",
            "Section 199A statement EIN must use the NN-NNNNNNN form.",
            "Enter the EIN as NN-NNNNNNN.")
    return v


def _weights(v, partners, label):
    if type(v) is not dict or set(v) != set(partners):
        raise guided("Section 199A statement (Schedule K-1 box 20 code Z)", label,
            f"Section 199A {label} must give a weight for every partner and no one else.",
            "Give " + label + " a weight for each listed partner and no other.")
    raw = {p: cents(w) for p, w in v.items()}
    total = sum(raw.values())
    if total <= 0:
        raise guided("Section 199A statement (Schedule K-1 box 20 code Z)", label,
            f"Section 199A {label} weights must add up to more than zero.",
            "Enter " + label + " weights whose total is above zero.")
    return {p: Fraction(n, total) for p, n in raw.items()}


def _split(amount, weights):
    return _allocate(amount, weights) if amount else {p: 0 for p in weights}


def _aggregation(v, sstb):
    if v is None:
        return None
    shape(v, AGGREGATION)
    reviewed(v["requirements_reviewed"])
    trades = rows(v["trades"], 100)
    if len(trades) < 2:
        raise guided("Section 199A statement (Schedule K-1 box 20 code Z)", "Aggregation",
            "An aggregated trade or business must list at least two trades or businesses.",
            "List at least two trades or businesses, or remove the aggregation.")
    if sstb:
        raise guided("Section 199A statement (Schedule K-1 box 20 code Z)", "Aggregation",
            "An SSTB can't be aggregated (26 CFR 1.199A-4(b)(1)(iv)).",
            "Remove the SSTB from the aggregation.")
    out = []
    for t in trades:
        shape(t, AGGREGATED_TRADE)
        if t["change_this_year"] not in CHANGES:
            raise guided("Section 199A statement (Schedule K-1 box 20 code Z)", "Aggregation",
                "Aggregated trade change must be none, formed, ceased, acquired or disposed.",
                "Set change_this_year to none, formed, ceased, acquired or disposed.")
        out.append({"description": _text(t["description"], "trade description"),
                    "entity_name": _text(t["entity_name"], "entity name"),
                    "ein": _ein(t["ein"]), "change_this_year": t["change_this_year"]})
    return out


def calculate(q, expected_digest):
    """Return each partner's Section 199A statement and the aggregation disclosures."""
    if type(expected_digest) is not str or digest(q) != expected_digest:
        raise guided("Section 199A statement (Schedule K-1 box 20 code Z)", "Review digest",
            "Section 199A statement input changed after review.",
            "Review the changed input again and recompute its digest.")
    shape(q, ROOT)
    reviewed(q["reviewed"])
    ident(q["source_id"])
    # The 2024 Instructions for Form 1065, box 20 code Z, read the same as 2025's (compared 2026-12-24),
    # and the regulations cited above apply to both years.
    if q["tax_year"] not in (2024, 2025) or type(q["tax_year"]) is not int:
        raise guided("Section 199A statement (Schedule K-1 box 20 code Z)", "Tax year",
            "Section 199A statement supports tax years 2024 and 2025 only.",
            "Use tax_year 2024 or 2025.")
    partners = [ident(p) for p in rows(q["partners"], 1000)]
    if not partners or len(set(partners)) != len(partners):
        raise guided("Section 199A statement (Schedule K-1 box 20 code Z)", "Partners",
            "Section 199A statement needs a unique, nonempty partner list.",
            "List each partner id once, with at least one partner.")
    statements = {p: {"direct": [], "lower_tier": [], "qualified_reit_dividends": "0.00",
                      "qualified_ptp_income": "0.00"} for p in partners}
    disclosures = []
    totals = []
    seen = set()
    for b in rows(q["businesses"], 200):
        shape(b, BUSINESS)
        reviewed(b["reviewed"])
        ident(b["source_id"])
        bid = ident(b["business_id"])
        if bid in seen:
            raise guided("Section 199A statement (Schedule K-1 box 20 code Z)", "Businesses",
                "Duplicate Section 199A business id.",
                "Give each business a unique business_id.")
        seen.add(bid)
        if type(b["sstb"]) is not bool:
            raise guided("Section 199A statement (Schedule K-1 box 20 code Z)", "SSTB status",
                "SSTB status must be an explicit true or false.",
                "Set sstb to true or false.")
        name = _text(b["name"], "trade or business name")
        trades = _aggregation(b["aggregation"], b["sstb"])
        qbi = cents(b["qbi"], signed=True)
        wages = cents(b["w2_wages"])
        ubia = cents(b["ubia"])
        shares = {
            "qbi": _split(qbi, _weights(b["qbi_allocation"], partners, "QBI allocation")),
            "w2_wages": _split(wages, _weights(b["wage_expense_allocation"], partners, "wage expense allocation")),
            "ubia": _split(ubia, _weights(b["year_end_depreciation_allocation"], partners,
                                          "year-end depreciation allocation")),
        }
        for p in partners:
            statements[p]["direct"].append({"business_id": bid, "name": name, "sstb": b["sstb"],
                                            "aggregated": trades is not None,
                                            "qbi": usd(shares["qbi"][p]), "w2_wages": usd(shares["w2_wages"][p]),
                                            "ubia": usd(shares["ubia"][p]), "source_id": b["source_id"]})
        totals.append({"business_id": bid, "qbi": usd(qbi), "w2_wages": usd(wages), "ubia": usd(ubia)})
        if trades is not None:
            disclosures.append({"business_id": bid, "name": name, "trades": trades})
    for item in rows(q["lower_tier_items"], 500):
        shape(item, LOWER_TIER)
        reviewed(item["reviewed"])
        ident(item["source_id"])
        iid = ident(item["item_id"])
        if iid in seen:
            raise guided("Section 199A statement (Schedule K-1 box 20 code Z)", "Items",
                "Duplicate Section 199A item id.",
                "Give each item a unique item_id.")
        seen.add(iid)
        if type(item["sstb"]) is not bool:
            raise guided("Section 199A statement (Schedule K-1 box 20 code Z)", "SSTB status",
                "SSTB status must be an explicit true or false.",
                "Set sstb to true or false.")
        w = _weights(item["allocation"], partners, "lower-tier item allocation")
        amounts = {"qbi": cents(item["qbi"], signed=True), "w2_wages": cents(item["w2_wages"]),
                   "ubia": cents(item["ubia"])}
        split = {k: _split(v, w) for k, v in amounts.items()}
        for p in partners:
            statements[p]["lower_tier"].append({
                "item_id": iid, "reported_by": _text(item["rpe_name"], "lower-tier RPE name"),
                "reported_by_ein": _ein(item["rpe_ein"]), "business_name": _text(item["business_name"], "business name"),
                "sstb": item["sstb"], **{k: usd(split[k][p]) for k in amounts}, "source_id": item["source_id"]})
    for key, signed in (("qualified_reit_dividends", False), ("qualified_ptp_income", True)):
        v = q[key]
        if v is None:
            continue
        shape(v, POOLED)
        reviewed(v["reviewed"])
        ident(v["source_id"])
        split = _split(cents(v["amount"], signed=signed), _weights(v["allocation"], partners, key.replace("_", " ")))
        for p in partners:
            statements[p][key] = usd(split[p])
    return {"form": "Schedule K-1 (Form 1065) box 20 code Z statement", "tax_year": q["tax_year"],
            "statements": statements, "business_totals": totals, "aggregation_disclosures": disclosures,
            "review": ["Positive QBI, W-2 wages or UBIA left off this statement is presumed to be zero for the "
                       "partner (26 CFR 1.199A-6(b)(3)(iii)), so every trade or business must be listed.",
                       "Trade or business status, SSTB status, aggregation tests and the amounts are reviewed "
                       "inputs; this statement only allocates and reports them."],
            "source": SOURCE}


def render_text(result, partner):
    """Text of one partner's box 20 code Z statement."""
    s = result["statements"][partner]
    out = [f"Schedule K-1 box 20, code Z - Section 199A information for partner {partner} (tax year {result['tax_year']})"]
    for row in s["direct"]:
        out.append(f"  {row['name']}: SSTB {'Yes' if row['sstb'] else 'No'}"
                   f"{'; aggregated' if row['aggregated'] else ''}; QBI {row['qbi']}; "
                   f"W-2 wages {row['w2_wages']}; UBIA {row['ubia']}")
    for row in s["lower_tier"]:
        out.append(f"  {row['business_name']} (reported by {row['reported_by']}, {row['reported_by_ein']}): "
                   f"SSTB {'Yes' if row['sstb'] else 'No'}; QBI {row['qbi']}; W-2 wages {row['w2_wages']}; "
                   f"UBIA {row['ubia']}")
    out.append(f"  Qualified REIT dividends {s['qualified_reit_dividends']}; "
               f"qualified PTP income (loss) {s['qualified_ptp_income']}")
    return "\n".join(out)
