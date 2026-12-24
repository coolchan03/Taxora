"""Partnership QBAI for a domestic corporate partner (Schedule K-3 Part IV line 8), 2025.

Sources:
- 2025 Partnership Instructions for Schedules K-2 and K-3 (Form 1065) (i1065s23--2025.pdf, pinned), Part IV
  Section 1 line 8: "Enter the amount, if any, of the partnership QBAI ... See Regulations section
  1.250(b)-2(b)", with the adjusted basis "determined by using the alternative depreciation system under
  section 168(g)" (Regulations section 1.250(b)-2(e)) and "Partnership QBAI is the sum of the domestic
  corporation's proportionate share of the partnership's adjusted basis in the property and the domestic
  corporation's partner specific QBAI basis" (Regulations section 1.250(b)-2(g)(2)).
- Treas. Reg. section 1.250(b)-2 (eCFR, versioner API, 2025-12-01 point in time, read 2026-12-24):
  (b) QBAI is the average of the aggregate adjusted bases as of the close of each quarter;
  (f)(3) for a short year, the full quarters' bases divided by four plus each short quarter's basis times its
  days over 365 (paragraph (g)(2) applies these principles to a short partnership year);
  (g)(2) partnership QBAI is the sum of the partner adjusted basis in each partnership specified tangible
  property; (g)(3)(ii) for sole use property, the proportionate share of the partnership adjusted basis plus the
  partner-specific QBAI basis; (g)(3)(iii) for dual use property, that sum times the dual use ratio figured
  from the partner's distributive share of the (d)(3) amounts; (g)(4)(ii) the proportionate share ratio is the
  partner's section 704(b) share of the depreciation deduction plus the depreciation capitalized to inventory
  that is taken into account in the partner's share of income, over the partnership's totals of the same;
  (g)(6) partnership adjusted basis is the average of the quarter-end bases; (g)(7) partner-specific QBAI basis
  is the average of the section 743(b) adjustment allocated to the property as of the close of each quarter
  (a negative adjustment lowers it: Example 3).
- Hand checks: section 1.250(b)-2(g)(8) Examples 1 ($180x), 2 ($332.50x) and 3 ($200x).

Reviewed inputs (this module does not figure them): which property is partnership specified tangible
property, the ADS adjusted bases at each quarter close (with the section 734(b) limits of (g)(6)), the section
704(b) depreciation amounts and the parts of the partner's share that go to its gross DEI (the partner's own
determination under section 1.250(b)-1(d)(2)), and the section 743(b) amounts.

Rounding: the regulation sets none; the exact total is rounded to the cent (half up) and a review note says so.
"""
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction

from .individual_payroll import guided

SOURCE = "Treas. Reg. section 1.250(b)-2(b), (f), (g); 2025 i1065s23 Part IV line 8"
ASSET = {"property", "quarters", "depreciation", "capitalized_in_income", "partner"}
PARTNER = {"depreciation", "capitalized_in_income", "dei_depreciation", "dei_capitalized", "section_743b"}


def _amount(value, label, negative=False):
    try:
        f = Fraction(Decimal(value)) if type(value) is str else None
    except ArithmeticError:
        f = None
    if f is None or (f < 0 and not negative) or f * 100 != int(f * 100):
        raise guided("Schedule K-3 Part IV", "8", f"{label} must be a cents amount string"
                     + ("" if negative else " of zero or more") + ".", f"Enter {label} like \"1250.00\".")
    return f


def _average(quarters, label, negative=False):
    """Section 1.250(b)-2(b) and (f)(3): full quarters / 4 plus short quarters x days / 365."""
    if type(quarters) is not list or not 1 <= len(quarters) <= 5:
        raise guided("Schedule K-3 Part IV", "8", f"{label}: give one entry for each quarter close.",
                     "List the quarters as {basis, short_days}; short_days is null for a full quarter.")
    total = Fraction(0)
    full = 0
    for q in quarters:
        if type(q) is not dict or set(q) != {"basis", "short_days"}:
            raise guided("Schedule K-3 Part IV", "8", f"{label}: each quarter needs basis and short_days.",
                         "Give {basis, short_days} for each quarter.")
        basis = _amount(q["basis"], f"{label} quarter basis", negative)
        days = q["short_days"]
        if days is None:
            full += 1
            total += basis / 4
        elif type(days) is int and 1 <= days <= 91:
            total += basis * days / 365
        else:
            raise guided("Schedule K-3 Part IV", "8", f"{label}: short_days is a whole number of days, 1 to 91.",
                         "Enter the days in the short quarter, or null for a full quarter.")
    if full > 4:
        raise guided("Schedule K-3 Part IV", "8", f"{label}: a year has at most four full quarters.",
                     "Mark the extra quarters as short quarters with their days.")
    return total


def partner_qbai(assets):
    """Return {"assets": [...], "total": Decimal, "review": [...]} for one domestic corporate partner."""
    if type(assets) is not list or not assets:
        raise guided("Schedule K-3 Part IV", "8", "List the partnership specified tangible property.",
                     "Give at least one property.")
    rows, total, review, seen = [], Fraction(0), [], set()
    for a in assets:
        if type(a) is not dict or set(a) != ASSET or type(a["partner"]) is not dict or set(a["partner"]) != PARTNER:
            raise guided("Schedule K-3 Part IV", "8",
                "Each property needs property, quarters, depreciation, capitalized_in_income and the partner's "
                "depreciation, capitalized_in_income, dei_depreciation, dei_capitalized and section_743b.",
                "Give exactly those fields; section_743b is null when there is no section 743(b) adjustment.")
        name = a["property"]
        if type(name) is not str or not name.strip() or name in seen:
            raise guided("Schedule K-3 Part IV", "8", "Each property needs its own name.", "Name each property once.")
        seen.add(name)
        p = a["partner"]
        basis = _average(a["quarters"], name)
        dep, cap = _amount(a["depreciation"], f"{name} depreciation"), _amount(a["capitalized_in_income"],
                                                                              f"{name} capitalized depreciation")
        pdep, pcap = _amount(p["depreciation"], f"{name} partner depreciation"), _amount(
            p["capitalized_in_income"], f"{name} partner capitalized depreciation")
        ddep, dcap = _amount(p["dei_depreciation"], f"{name} DEI depreciation"), _amount(
            p["dei_capitalized"], f"{name} DEI capitalized depreciation")
        if dep + cap == 0:
            raise guided("Schedule K-3 Part IV", "8",
                f"{name} has no depreciation, so its proportionate share ratio can't be figured "
                "(section 1.250(b)-2(g)(4)(ii)).", "Enter the property's depreciation, or leave it out.")
        if pdep > dep or pcap > cap or ddep > pdep or dcap > pcap:
            raise guided("Schedule K-3 Part IV", "8",
                f"{name}: the partner's share can't exceed the partnership's amount, and the DEI part can't exceed "
                "the partner's share.", "Check the depreciation amounts.")
        share = basis * (pdep + pcap) / (dep + cap)
        specific = Fraction(0) if p["section_743b"] is None else _average(p["section_743b"], f"{name} section 743(b)",
                                                                           negative=True)
        sole = ddep == pdep and dcap == pcap
        if sole:
            amount = share + specific
        elif pdep + pcap == 0:
            amount = Fraction(0)
        else:
            amount = (share + specific) * (ddep + dcap) / (pdep + pcap)
        total += amount
        rows.append({"property": name, "partnership_adjusted_basis": basis, "proportionate_share": share,
                     "partner_specific": specific, "use": "sole" if sole else "dual", "partner_adjusted_basis": amount})
    if total < 0:
        raise guided("Schedule K-3 Part IV", "8", "Partnership QBAI comes to less than zero.",
                     "Check the section 743(b) amounts.")
    cents = (Decimal(total.numerator) / Decimal(total.denominator)).quantize(Decimal("0.01"), ROUND_HALF_UP) \
        if total.denominator != 1 else Decimal(total.numerator).quantize(Decimal("0.01"))
    if Fraction(cents) != total:
        review.append("Partnership QBAI was rounded to the cent; the regulation sets no rounding rule.")
    return {"assets": rows, "total": cents, "review": review, "source": SOURCE}
