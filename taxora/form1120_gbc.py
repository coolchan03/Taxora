"""Form 3800 Part I and the credit use for a Form 1120 filer's general business credits, 2025.

Sources (downloaded from irs.gov; f3800--2025.pdf sha256 cdfb169a...feef555, i3800--2025.pdf
sha256 97e4570d...a49a146e):
- f3800--2025.pdf Part I: line 1 = Part III line 2 column (e) plus nonpassive amounts in
  column (f); line 2 = passive credits; line 3 = portion of line 2 allowed; line 4 = portion of
  Part IV line 6 column (f) from carryforwards to 2025; line 5 = portion from carrybacks from
  2026; line 6 = lines 1, 3, 4 and 5. Part II line 17 = smaller of line 6 or line 16.
- i3800--2025.pdf "Credit Ordering Rule": credits are used first-in, first-out: carryforwards to
  the year, earliest first; then the credit earned in the year; then the carryback to the year.
  "Carryback and Carryforward of Unused Credit": unused general business credit is carried back
  1 year and forward 20 years; a qualified business credit still unused after the last
  carryforward year may be deducted (section 196) in the following tax year.

Specified credits (Part III lines 4a-4z) are taken the same way through ``specified_part`` and
``credit_use(..., allowed=SPECIFIED_LINES)``: f3800--2025.pdf Part II line 30 is Part III line 5
column (e) (nonpassive), line 34 the carryforward of business credit to 2025, and line 37 (the
smaller of lines 29 and 36) the limit they are used under, carryforwards first.

Passive credits of closely held and personal service corporations come from Form 8810
(taxora.form1120_8810): its Worksheet 6 allowed credits go on Form 3800 lines 3, 24 and 33 and are used
with the 2025 credit. Bounded (refused, not guessed): Part III line 3 (eligible small business credits stay a
reviewed entry on Form 3800 line 25, unless given as ``empowerment_zone`` credits: Part III
line 3, the section 38(c)(2) empowerment zone employment credit, gives Part II lines 22 and 25 and
is used under line 26, carryforwards first), transfer elections and elective payments,
marginal oil and gas well or section 6417(b) credits (other carryback periods), carrybacks from
2026 (line 5), changed or recaptured carryforwards, and vintages already past their 20 years.
The 2025 credit left unused is carried back to 2024 first; that carryback needs an amended 2024
return or Form 1139, so it is reported for review and not applied here.
"""
from decimal import Decimal

from taxora.form3800_part3_carryforward import _PART_III_LINES, carryforward_roll
from taxora.money import money

ZERO = Decimal("0.00")
TAX_YEAR = 2025
CURRENT_LINES = tuple(line for line in _PART_III_LINES if line.startswith("1"))
SPECIFIED_LINES = tuple(line for line in _PART_III_LINES if line.startswith("4"))
EMPOWERMENT_ZONE_LINES = ("3",)  # Part III line 3: section 38(c)(2) empowerment zone credit


class GeneralBusinessCreditError(ValueError):
    pass


def _positive(value, label):
    if value is None or isinstance(value, bool) or not isinstance(value, (str, int)):
        raise GeneralBusinessCreditError(f"Enter {label} as an amount.")
    amount = money(value)
    if amount <= 0:
        raise GeneralBusinessCreditError(f"{label} must be more than zero.")
    return amount


def _rows(credits, allowed=CURRENT_LINES):
    if type(credits) is not dict or set(credits) - {"current", "carryforwards"}:
        raise GeneralBusinessCreditError("Form 3800 credits take 'current' and 'carryforwards' lists.")
    current, carry = credits.get("current", []), credits.get("carryforwards", [])
    if type(current) is not list or type(carry) is not list:
        raise GeneralBusinessCreditError("Form 3800 'current' and 'carryforwards' must be lists.")
    lines = {}
    for row in current:
        if type(row) is not dict or set(row) != {"line", "amount"}:
            raise GeneralBusinessCreditError("Each current credit needs only its Part III line and amount.")
        if row["line"] not in allowed:
            if allowed is EMPOWERMENT_ZONE_LINES:
                raise GeneralBusinessCreditError(
                    f"Part III line {row['line']!s} isn't the empowerment zone credit line 3.")
            if allowed is SPECIFIED_LINES:
                raise GeneralBusinessCreditError(
                    f"Part III line {row['line']!s} isn't a specified credit line 4a-4z.")
            raise GeneralBusinessCreditError(
                f"Part III line {row['line']!s} isn't a general credit line 1a-1zz; enter specified "
                "credits (lines 4a-4z) as specified_credits and the empowerment zone credit (line 3) "
                "as empowerment_zone.")
        if row["line"] in lines:
            raise GeneralBusinessCreditError("Combine the credits for each Part III line.")
        lines[row["line"]] = _positive(row["amount"], f"Part III line {row['line']} credit")
    vintages = {}
    for row in carry:
        if type(row) is not dict or set(row) != {"origin_year", "amount"}:
            raise GeneralBusinessCreditError("Each carryforward needs only origin_year and amount.")
        year = row["origin_year"]
        if type(year) is not int or not TAX_YEAR - 20 <= year < TAX_YEAR:
            raise GeneralBusinessCreditError(
                f"Carryforwards to 2025 come from 2005 through 2024; an older credit is past its 20 "
                "years (any section 196 deduction is a reviewed entry).")
        if year in vintages:
            raise GeneralBusinessCreditError("Enter one carryforward amount for each origin year.")
        vintages[year] = _positive(row["amount"], f"the {year} carryforward")
    return lines, vintages


def part_i(credits) -> dict:
    """Form 3800 Part I lines 1-6 from nonpassive current credits and carryforwards."""
    lines, vintages = _rows(credits)
    line1 = sum(lines.values(), ZERO)
    line4 = sum(vintages.values(), ZERO)
    return {"part_iii": dict(sorted(lines.items())), "1": line1, "2": ZERO, "3": ZERO,
            "4": line4, "5": ZERO, "6": line1 + line4}


def specified_part(credits) -> dict:
    """Form 3800 Part II lines 30 and 34 from nonpassive specified credits (Part III lines 4a-4z,
    totaled on line 5, column (e)) and specified credit carryforwards to 2025 (Part IV)."""
    lines, vintages = _rows(credits, SPECIFIED_LINES)
    return {"part_iii": dict(sorted(lines.items())), "30": sum(lines.values(), ZERO),
            "34": sum(vintages.values(), ZERO)}


def empowerment_zone_part(credits) -> dict:
    """Form 3800 Part II line 22 (Part III line 3 column (e) plus the Part IV line 3 column (f)
    carryforward) and line 25 (= 22 + 24; passive line 24 isn't built, so 0)."""
    lines, vintages = _rows(credits, EMPOWERMENT_ZONE_LINES)
    l22 = sum(lines.values(), ZERO) + sum(vintages.values(), ZERO)
    return {"part_iii": dict(lines), "22": l22, "24": ZERO, "25": l22}


def credit_use(credits, line17, *, allowed=CURRENT_LINES, label="line 17", passive_allowed=ZERO) -> dict:
    """Apply the Part II line 17 (or line 37) limit: carryforwards earliest first, then the 2025
    credit. passive_allowed: the Form 8810 allowed passive credit on the matching Form 3800 line (3, 24
    or 33), used with the 2025 credit (it is this year's allowed credit)."""
    lines, vintages = _rows(credits, allowed)
    limit = money(f"{line17:.2f}") if isinstance(line17, Decimal) else money(line17)
    roll = carryforward_roll(
        [{"tax_year": TAX_YEAR, "current": f"{sum(lines.values(), ZERO) + passive_allowed:.2f}", "limit": f"{limit:.2f}"}],
        opening_vintages=[{"origin_year": y, "amount": f"{a:.2f}"} for y, a in sorted(vintages.items())])[0]
    if roll["allowed"] != limit:
        raise GeneralBusinessCreditError(f"Form 3800 {label} is more than the credits available.")
    left = {row["origin_year"]: row["amount"] for row in roll["carryforward_out"]}
    unused_2025 = left.pop(TAX_YEAR, ZERO)
    oldest = TAX_YEAR - 20
    return {"allowed": roll["allowed"], "carryforward_used": roll["carryforward_used"],
            "current_used": roll["current_used"],
            "used_by_origin": dict(sorted(roll["used_by_origin"].items())),
            "unused_2025_credit": unused_2025,
            "carryforward_to_2026": dict(sorted((y, a) for y, a in left.items() if y > oldest)),
            "section_196_deduction_2026": left.get(oldest, ZERO)}
