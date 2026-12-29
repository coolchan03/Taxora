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

Bounded (refused, not guessed): passive credits (Part I lines 2-3, closely held and personal
service corporations), Part III lines 3 and 4a-4z (eligible small business and specified credits
stay reviewed entries on Form 3800 lines 25 and 30-35), transfer elections and elective payments,
marginal oil and gas well or section 6417(b) credits (other carryback periods), carrybacks from
2026 (line 5), changed or recaptured carryforwards, and vintages already past their 20 years.
The 2025 credit left unused is carried back to 2024 first; that carryback needs an amended 2024
return or Form 1139, so it is reported for review and not applied here.
"""
from taxora.diagnostics import DiagnosticError
from decimal import Decimal

from taxora.form3800_part3_carryforward import _PART_III_LINES, carryforward_roll
from taxora.money import money

ZERO = Decimal("0.00")
TAX_YEAR = 2025
CURRENT_LINES = tuple(line for line in _PART_III_LINES if line.startswith("1"))


class GeneralBusinessCreditError(DiagnosticError):
    default_form = 'Form 3800'
    default_fix = 'Enter the credit amount named in the message as a positive amount, then recalculate.'
    pass


def _positive(value, label):
    if value is None or isinstance(value, bool) or not isinstance(value, (str, int)):
        raise GeneralBusinessCreditError(f"Enter {label} as an amount.")
    amount = money(value)
    if amount <= 0:
        raise GeneralBusinessCreditError(f"{label} must be more than zero.")
    return amount


def _rows(credits):
    if type(credits) is not dict or set(credits) - {"current", "carryforwards"}:
        raise GeneralBusinessCreditError("Form 3800 credits take 'current' and 'carryforwards' lists.")
    current, carry = credits.get("current", []), credits.get("carryforwards", [])
    if type(current) is not list or type(carry) is not list:
        raise GeneralBusinessCreditError("Form 3800 'current' and 'carryforwards' must be lists.")
    lines = {}
    for row in current:
        if type(row) is not dict or set(row) != {"line", "amount"}:
            raise GeneralBusinessCreditError("Each current credit needs only its Part III line and amount.")
        if row["line"] not in CURRENT_LINES:
            raise GeneralBusinessCreditError(
                f"Part III line {row['line']!s} isn't a general credit line 1a-1zz; enter eligible small "
                "business and specified credits on Form 3800 lines 25 and 30-35.")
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


def credit_use(credits, line17) -> dict:
    """Apply the Part II line 17 limit: carryforwards earliest first, then the 2025 credit."""
    lines, vintages = _rows(credits)
    limit = money(f"{line17:.2f}") if isinstance(line17, Decimal) else money(line17)
    roll = carryforward_roll(
        [{"tax_year": TAX_YEAR, "current": f"{sum(lines.values(), ZERO):.2f}", "limit": f"{limit:.2f}"}],
        opening_vintages=[{"origin_year": y, "amount": f"{a:.2f}"} for y, a in sorted(vintages.items())])[0]
    if roll["allowed"] != limit:
        raise GeneralBusinessCreditError("Form 3800 line 17 is more than the credits available.")
    left = {row["origin_year"]: row["amount"] for row in roll["carryforward_out"]}
    unused_2025 = left.pop(TAX_YEAR, ZERO)
    oldest = TAX_YEAR - 20
    return {"allowed": roll["allowed"], "carryforward_used": roll["carryforward_used"],
            "current_used": roll["current_used"],
            "used_by_origin": dict(sorted(roll["used_by_origin"].items())),
            "unused_2025_credit": unused_2025,
            "carryforward_to_2026": dict(sorted((y, a) for y, a in left.items() if y > oldest)),
            "section_196_deduction_2026": left.get(oldest, ZERO)}
