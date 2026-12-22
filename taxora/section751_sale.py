"""Sale of a partnership interest: ordinary income under section 751(a) and the capital gain or loss.

Source: 26 CFR 1.751-1 (law.cornell.edu, read 2026-12-14):
- (a)(2): the selling partner's ordinary income or loss is its share of income or loss from section 751
  property (unrealized receivables and inventory items) that would be allocated to it if the partnership
  sold all its property in a fully taxable cash sale at fair market value just before the transfer,
  including remedial allocations under 1.704-3(d), limited to the interest sold; the capital gain or loss
  is the gain or loss without section 751 less that ordinary amount.
- (a)(3): the selling partner attaches a statement showing the date of the sale, the gain or loss from
  section 751 property and the capital gain or loss.
- (c)(4)-(5): unrealized receivables include the potential ordinary gain on section 1245, 1250 and other
  recapture property, with a zero basis.
- (g) Example 1 is reproduced in the tests: $16,000 realized ($15,000 cash plus $1,000 of liabilities),
  $10,000 basis, $7,000 of ordinary income and a $1,000 capital loss.
Each partner share of hypothetical-sale gain or loss is a reviewed entry for the interest sold. The
look-through capital gain amounts of 26 CFR 1.1(h)-1 (collectibles gain and unrecaptured section 1250
gain) are optional reviewed entries; the partnership's Form 8308 filing is a review note.
"""
import datetime
from fractions import Fraction

from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows, guided

SOURCE = "26 CFR 1.751-1(a)(2)-(3), (c)(4)-(5), (g) Example 1; 26 CFR 1.1(h)-1"
ROOT = ("tax_year", "partner_id", "date_of_sale", "share_sold", "holding_period_long_term", "cash_received",
        "fmv_other_property", "liabilities_relieved", "selling_expenses", "basis_of_interest_sold",
        "section_751_items", "collectibles_gain", "unrecaptured_section_1250_gain", "source_id", "reviewed")
KINDS = ("unrealized_receivable", "inventory", "section_1245_recapture", "section_1250_recapture",
         "other_recapture")


def calculate(q, expected_digest):
    """Return the selling partner's total, ordinary and capital gain or loss and the 1.751-1(a)(3) statement."""
    if type(expected_digest) is not str or digest(q) != expected_digest:
        raise guided("Section 751(a) sale", "Review digest",
            "Section 751 sale input changed after review.",
            "Review the changed input again and recompute its digest.")
    shape(q, ROOT)
    reviewed(q["reviewed"])
    ident(q["source_id"])
    pid = ident(q["partner_id"])
    try:
        sold = datetime.date.fromisoformat(q["date_of_sale"])
    except (TypeError, ValueError):
        raise guided("Section 751(a) sale", "Date of sale",
            "Give the date of the sale like 2025-08-31.",
            "Enter the date as YYYY-MM-DD.") from None
    if q["tax_year"] != sold.year or not 2000 <= sold.year <= 2026:
        raise guided("Section 751(a) sale", "Date of sale",
            "The sale date must fall in the tax year.",
            "Enter a sale date inside the tax year.")
    try:
        share = Fraction(q["share_sold"])
    except (TypeError, ValueError, ZeroDivisionError):
        raise guided("Section 751(a) sale", "Share sold",
            "The share sold must be a fraction or decimal string.",
            "Enter a fraction or decimal string.") from None
    if not 0 < share <= 1:
        raise guided("Section 751(a) sale", "Share sold",
            "The share sold must be more than 0 and no more than all of the interest.",
            "Enter a share above 0 and no more than 1.")
    if type(q["holding_period_long_term"]) is not bool:
        raise guided("Section 751(a) sale", "Holding period",
            "Say whether the interest was held more than 1 year.",
            "Answer whether the interest was held more than 1 year.")
    realized = (cents(q["cash_received"]) + cents(q["fmv_other_property"]) + cents(q["liabilities_relieved"])
                - cents(q["selling_expenses"]))
    basis = cents(q["basis_of_interest_sold"])
    total = realized - basis
    items, ids = [], set()
    ordinary = 0
    for it in rows(q["section_751_items"], 500):
        shape(it, ("item_id", "kind", "share_of_gain_or_loss"))
        iid = ident(it["item_id"])
        if iid in ids:
            raise guided("Section 751(a) sale", "Section 751 items",
                "Enter each section 751 item once.",
                "List each item once.")
        ids.add(iid)
        if it["kind"] not in KINDS:
            raise guided("Section 751(a) sale", "Section 751 items",
                "Section 751 items are unrealized receivables, inventory or recapture amounts.",
                "Classify the item as unrealized receivables, inventory or recapture.")
        amount = cents(it["share_of_gain_or_loss"], True)
        if it["kind"].endswith("recapture") and amount < 0:
            raise guided("Section 751(a) sale", "Recapture amounts",
                f"{iid}: a recapture amount is potential gain and cannot be a loss.",
                "Enter the recapture amount as a potential gain.")
        ordinary += amount
        items.append({"item_id": iid, "kind": it["kind"], "amount": usd(amount)})
    capital = total - ordinary
    collectibles = cents(q["collectibles_gain"])
    unrecaptured = cents(q["unrecaptured_section_1250_gain"])
    if (collectibles or unrecaptured) and not q["holding_period_long_term"]:
        raise guided("Section 751(a) sale", "Look-through gain",
            "Look-through collectibles and unrecaptured section 1250 gain apply to a long-term "
                             "interest.",
            "Remove look-through amounts for a short-term interest.")
    review = ["The partnership files Form 8308 for a section 751(a) exchange and gives the partners a copy; "
              "check that it was filed."] if items else []
    if q["holding_period_long_term"] and unrecaptured and any(i["kind"] == "section_1250_recapture" for i in items):
        review.append("Unrecaptured section 1250 gain excludes the section 1250 recapture already treated as "
                      "ordinary income; check the look-through amount.")
    residual = capital - collectibles - unrecaptured if q["holding_period_long_term"] else None
    statement = [f"Statement under Treas. Reg. 1.751-1(a)(3) for partner {pid}",
                 f"(i) Date of sale or exchange: {sold.isoformat()}",
                 f"(ii) Gain or loss attributable to section 751 property: {usd(ordinary)}",
                 f"(iii) Capital gain or loss on the sale of the partnership interest: {usd(capital)}"]
    return {"partner_id": pid, "share_sold": str(share), "amount_realized": usd(realized),
            "basis": usd(basis), "total_gain_or_loss": usd(total), "section_751_ordinary": usd(ordinary),
            "capital_gain_or_loss": usd(capital),
            "capital_character": "long-term" if q["holding_period_long_term"] else "short-term",
            "collectibles_gain": usd(collectibles), "unrecaptured_section_1250_gain": usd(unrecaptured),
            "residual_long_term_capital_gain_or_loss": None if residual is None else usd(residual),
            "items": items, "statement": "\n".join(statement), "review": review, "source": SOURCE}
