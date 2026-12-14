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

This module recovers a 2025 increase with the MACRS General Depreciation System tables in
taxora.macrs (half-year or mid-quarter convention, 3 to 20 years); the recovery period and
the convention are reviewed inputs. Bonus depreciation, section 179, other methods and the
recovery of a negative adjustment ((j)(4)(ii)) are not built and are refused.
"""
from datetime import date
from decimal import Decimal

from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows
from .macrs import MacrsError, schedule

SOURCE = "26 CFR 1.743-1(j)(1)-(4)(i)"
ROOT = ("tax_year", "transferee", "transfer_date", "properties", "source_id", "reviewed")
PROPERTY = ("asset_id", "adjustment", "recovery", "sale")
RECOVERY = ("method", "recovery_years", "convention")
SALE = ("transferee_share_of_partnership_gain_loss",)


def calculate(q, expected_digest):
    """Return the 2025 recovery of each positive adjustment and the (j)(3)(i) sale effect."""
    if type(expected_digest) is not str or digest(q) != expected_digest:
        raise WorkpaperError("Section 743(b) recovery input changed after review.")
    shape(q, ROOT)
    reviewed(q["reviewed"])
    ident(q["source_id"])
    if q["tax_year"] != 2025:
        raise WorkpaperError("Section 743(b) recovery supports tax year 2025 only.")
    transferee = ident(q["transferee"])
    try:
        when = date.fromisoformat(q["transfer_date"]) if type(q["transfer_date"]) is str else None
    except ValueError:
        when = None
    if when is None or when.isoformat() != q["transfer_date"] or when.year != 2025:
        raise WorkpaperError("The adjustment is placed in service at a 2025 transfer (YYYY-MM-DD).")
    out, seen, total = [], set(), 0
    for p in rows(q["properties"], 500):
        shape(p, PROPERTY)
        aid = ident(p["asset_id"])
        if aid in seen:
            raise WorkpaperError("Duplicate section 743(b) asset id.")
        seen.add(aid)
        adj = cents(p["adjustment"], signed=True)
        if adj < 0:
            raise WorkpaperError("Recovery of a negative section 743(b) adjustment is not built.")
        row = {"asset_id": aid, "adjustment": usd(adj)}
        deduction = 0
        if p["recovery"] is not None:
            r = p["recovery"]
            shape(r, RECOVERY)
            if r["method"] != "macrs_gds":
                raise WorkpaperError("Only MACRS GDS recovery of a section 743(b) increase is built.")
            try:
                sched = schedule(Decimal(adj) / 100, r["recovery_years"], r["convention"])
            except MacrsError as e:
                raise WorkpaperError(str(e)) from None
            deduction = int(sched[0]["amount"] * 100)
            row.update({"recovery_years": r["recovery_years"], "convention": r["convention"],
                        "first_year_recovery": usd(deduction),
                        "schedule": [usd(int(s["amount"] * 100)) for s in sched]})
            total += deduction
        remaining = adj - deduction
        row["adjustment_remaining"] = usd(remaining)
        if p["sale"] is not None:
            shape(p["sale"], SALE)
            share = cents(p["sale"]["transferee_share_of_partnership_gain_loss"], signed=True)
            row["transferee_gain_loss_on_sale"] = usd(share - remaining)
            row["adjustment_remaining"] = usd(0)
        out.append(row)
    return {"tax_year": 2025, "transferee": transferee, "properties": out,
            "additional_depreciation_to_transferee": usd(total),
            "review": ["Report the recovery as an adjustment to the transferee's distributive share on Schedules K "
                       "and K-1; it does not change the transferee's capital account (1.743-1(j)(2))."],
            "source": SOURCE}
