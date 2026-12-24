"""Schedule K-3 (Form 1065) 2025 Part XIII, Foreign Partner's Distributive Share of Deemed Sale Items on
Transfer of Partnership Interest: lines 1-7 summed from an asset-by-asset deemed sale.

Source: Partnership Instructions for Schedules K-2 and K-3 (Form 1065) (2025), i1065s23--2025.pdf,
pages 44-45, and the printed 2025 Schedule K-3 Part XIII:
  - "Schedule K-2 doesn't have a corresponding Part XIII";
  - item B: enter the percentage interest (B1) or the number of units (B2) transferred, zero for both
    when the partner is treated as transferring an interest because of a distribution;
  - item C: one schedule for each type of interest (capital, preferred, profits, other);
  - line 1: the section 751(a) property income or loss allocated to the transferred interest on a deemed
    sale of all property at FMV immediately before the transfer;
  - lines 2 and 3: the three steps (gain or loss per asset, the effectively connected part, the
    partner's distributive share), line 2 for section 751 property and line 3 for other property;
  - lines 4 and 5 (collectibles and unrecaptured section 1250 gain) are subsets of line 3 and "don't apply
    to a foreign transferor that is a corporation";
  - line 6 is checked when the material change in circumstances rule set any amount on lines 2-5;
  - line 7 (section 897(g)) is completed when the partnership holds U.S. real property interests and the
    transfer isn't subject to section 864(c)(8).
Each asset row carries the partner's share as allocated by the partnership (section 704(c) and the
partnership agreement are the preparer's); this module sums them and checks the line relations.
"""
from decimal import Decimal

from .individual_payroll import guided
from .k2_part2 import _amount

ZERO = Decimal("0.00")
TYPES = {"capital", "preferred", "profits", "other"}
ASSET = {"name", "section_751", "share", "eci_share", "collectible", "unrecaptured_1250"}


def _fail(line, message, fix):
    raise guided("Schedule K-3 (Form 1065) Part XIII", line, message, fix)


def build(*, transfer_date, percent=None, units=None, interest_type, corporate_transferor,
          subject_to_864c8, assets, material_change=False, section_897g=None):
    if type(transfer_date) is not str or len(transfer_date) != 10:
        _fail("A", "Item A needs the date of transfer as YYYY-MM-DD.", "Enter the transfer date.")
    if (percent is None) == (units is None):
        _fail("B", "Enter either the percentage interest (B1) or the number of units (B2), not both.",
              "Give one of percent and units (zero for a distribution that leaves the interest unchanged).")
    b1 = _amount(percent, "B1") if percent is not None else None
    if b1 is not None and not ZERO <= b1 <= Decimal("100"):
        _fail("B1", "Item B1 is a percentage from 0 to 100.", "Enter the percentage transferred.")
    if units is not None and (type(units) is not int or units < 0):
        _fail("B2", "Item B2 is a whole number of units.", "Enter the units transferred.")
    if interest_type not in TYPES:
        _fail("C", "Item C is capital, preferred, profits or other.", "Choose the type of interest transferred.")
    if type(corporate_transferor) is not bool or type(subject_to_864c8) is not bool or type(material_change) is not bool:
        _fail("1-7", "corporate_transferor, subject_to_864c8 and material_change are true or false.",
              "Answer each with true or false.")
    lines = {str(n): ZERO for n in range(1, 6)}
    if subject_to_864c8:
        if type(assets) is not list or not assets:
            _fail("1-3", "Lines 1-3 need the deemed sale, asset by asset.", "Give the assets with each share.")
        for a in assets:
            if type(a) is not dict or set(a) != ASSET or type(a["section_751"]) is not bool:
                _fail("1-3", "Each asset needs " + ", ".join(sorted(ASSET)) + ".", "Give each asset those keys.")
            share, eci = _amount(a["share"], "share"), _amount(a["eci_share"], "eci_share")
            coll, u1250 = _amount(a["collectible"], "collectible"), _amount(a["unrecaptured_1250"], "unrecaptured_1250")
            if abs(eci) > abs(share) or (eci and (eci > 0) != (share > 0)):
                _fail("2-3", f"{a['name']}: the effectively connected part can't exceed the partner's share.",
                      "Enter only the effectively connected part of the share.")
            if coll < 0 or u1250 < 0:
                _fail("4-5", f"{a['name']}: lines 4 and 5 are gains.", "Enter zero or more.")
            if (coll or u1250) and (a["section_751"] or coll + u1250 > max(eci, ZERO)):
                _fail("4-5", f"{a['name']}: collectible and unrecaptured section 1250 gain are parts of the "
                      "line 3 effectively connected capital gain.", "Keep lines 4 and 5 within that gain.")
            if a["section_751"]:
                lines["1"] += share
                lines["2"] += eci
            else:
                lines["3"] += eci
                lines["4"] += coll
                lines["5"] += u1250
        if corporate_transferor and (lines["4"] or lines["5"]):
            _fail("4-5", "Lines 4 and 5 don't apply to a foreign transferor that is a corporation.",
                  "Enter zero for collectible and unrecaptured section 1250 gain.")
    elif assets:
        _fail("1-3", "Lines 1-3 are completed only for a transfer subject to section 864(c)(8).",
              "Leave the assets out, or answer subject_to_864c8 true.")
    if section_897g is not None and subject_to_864c8:
        _fail("7", "Line 7 is completed when the transfer isn't subject to section 864(c)(8).", "Leave line 7 out.")
    out = dict(lines)
    out["6"] = bool(material_change and subject_to_864c8)
    out["7"] = _amount(section_897g, "line 7") if section_897g is not None else None
    out["8"] = None
    return {"A": transfer_date, "B1": b1, "B2": units, "C": interest_type, "lines": out,
            "source": "2025 Schedule K-3 (Form 1065) Part XIII; i1065s23 (2025) pages 44-45"}
