"""Form 706 (Rev. 8-2025) Schedule M Bequests, etc., to Surviving Spouse: lines 5-14 into Part V
item 21.

Source (pinned, verified against data/irs-2025-pdf-sha256.json): f706sm--2025.pdf.
  Line 5 = QTIP items (column iv); 6 = Schedule W; 7 = 5 + 6; 9 = other items (column iv);
  10 = Schedule W; 11 = 9 + 10; 12 = 7 + 11; 13d = 13a + 13b + 13c (taxes payable out of the
  interests); 14 = 12 - 13d -> Form 706 Part V item 21.
Item values are entered already reduced as the Schedule M instructions require (net of
encumbrances); this module doesn't value or classify interests.

An item is either a bare amount (already classified by the caller) or a dict
{"amount", "interest", "qdot"} so the deduction rules in i706 (Rev. 9-2025), Schedule M, can be
checked item by item:
  - "Nondeductible terminable interests. Unless you are making a QTIP election, do not enter a
    terminable interest on Schedule M": an other-property item with interest "terminable" is
    refused. Other-property interests that may be listed: "outright" (passes outright, including
    as surviving joint tenant, heir or insurance beneficiary with no other interest after the
    spouse's), "life_estate_power" (life estate with power of appointment, five conditions),
    "insurance_power" (life insurance, endowment or annuity proceeds with power of appointment,
    five conditions) and "charitable_remainder_trust" (the spouse is the only noncharitable
    beneficiary).
  - QTIP items (line 4) are interest "qtip" (qualifying income interest for life, election by
    listing) or "joint_survivor_annuity" (automatic QTIP under section 2056(b)(7)(C)); with line 3
    answered Yes (election out) a joint and survivor annuity can't be deducted.
  - Noncitizen spouse (line 2a No): "The marital deduction is allowed for transfers to a surviving
    spouse who is not a U.S. citizen only if the property passes to the surviving spouse in a QDOT
    or if such property is transferred or irrevocably assigned to a QDOT before the decedent's
    estate tax return is filed", and the QDOT election is made by listing it. So every item must
    be a dict with qdot True, and Schedule W totals (whose items this module can't see) must be 0.

Refused (ValueError): the cases above; missing answers or amounts; negative amounts; line 13d above
line 12; an unreviewed input set.
Not built: the survivorship tests of section 2056(b)(3), the section 2056A tax on QDOT
distributions, partial-interest fractions (the deductible portion is entered), and the Part 2
line 4 interaction of taxes payable out of the marital share (the 13a-13c amounts are entered).
"""
from decimal import Decimal

from taxora.money import money

ZERO = Decimal("0.00")
OTHER_INTERESTS = ("outright", "life_estate_power", "insurance_power", "charitable_remainder_trust")
QTIP_INTERESTS = ("qtip", "joint_survivor_annuity")


def _amt(label, value):
    if value is None:
        raise ValueError(f"Missing Form 706 Schedule M amount: {label}; enter 0 if none.")
    amount = money(value if isinstance(value, str) else str(value))
    if amount < 0:
        raise ValueError(f"Form 706 Schedule M {label} can't be negative.")
    return amount


def _bool(label, value):
    if value is not True and value is not False:
        raise ValueError(f"Form 706 Schedule M {label} needs an explicit Yes or No.")
    return value


def schedule_m(*, spouse_us_citizen, line1_disclaimer, line3_election_out_of_annuity_qtip,
               qtip_items, w_qtip, other_items, w_other, tax_13a, tax_13b, tax_13c, reviewed):
    if reviewed is not True:
        raise ValueError("Form 706 Schedule M requires an explicitly reviewed input set.")
    citizen = _bool("line 2a (spouse is a U.S. citizen)", spouse_us_citizen)
    _bool("line 1 (qualified disclaimer)", line1_disclaimer)
    election_out = _bool("line 3 (election out of QTIP for annuities)",
                         line3_election_out_of_annuity_qtip)
    qdot = ZERO

    def item(label, v, allowed):
        nonlocal qdot
        if not isinstance(v, dict):
            if not citizen:
                raise ValueError("Form 706 Schedule M: for a spouse who isn't a U.S. citizen, enter "
                                 "each item with qdot True; the deduction needs a QDOT.")
            return _amt(label, v)
        interest = v.get("interest")
        if interest == "terminable":
            raise ValueError("Form 706 Schedule M: a nondeductible terminable interest isn't listed "
                             "unless it's a QTIP item (line 4).")
        if interest not in allowed:
            raise ValueError(f"Form 706 Schedule M {label}: interest must be one of {allowed}.")
        if interest == "joint_survivor_annuity" and election_out:
            raise ValueError("Form 706 Schedule M: with the line 3 election out of QTIP, a joint "
                             "and survivor annuity can't be deducted.")
        amount = _amt(label, v.get("amount"))
        if v.get("qdot") is True:
            qdot += amount
        elif not citizen:
            raise ValueError("Form 706 Schedule M: a spouse who isn't a U.S. citizen gets the "
                             "marital deduction only for property passing to a QDOT (or assigned "
                             "to one before the return is filed).")
        return amount

    l5 = sum((item("line 4 QTIP item", v, QTIP_INTERESTS) for v in qtip_items), ZERO)
    w_q = _amt("line 6 (Schedule W)", w_qtip)
    l7 = l5 + w_q
    l9 = sum((item("line 8 item", v, OTHER_INTERESTS) for v in other_items), ZERO)
    w_o = _amt("line 10 (Schedule W)", w_other)
    l11 = l9 + w_o
    if not citizen and (w_q or w_o):
        raise ValueError("Form 706 Schedule M: for a spouse who isn't a U.S. citizen, list QDOT "
                         "items here rather than on Schedule W, so each can be checked.")
    l12 = l7 + l11
    l13d = _amt("line 13a", tax_13a) + _amt("line 13b", tax_13b) + _amt("line 13c", tax_13c)
    if l13d > l12:
        raise ValueError("Form 706 Schedule M line 13d can't be more than line 12.")
    return {"7": l7, "11": l11, "12": l12, "13d": l13d, "14": l12 - l13d,
            "part5_item_21": l12 - l13d, "qdot_total": qdot}
