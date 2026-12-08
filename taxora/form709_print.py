"""Draft text rendering for the reviewed Form 709 annual-exclusion workpaper."""

from decimal import Decimal

from taxora.diagnostics import DiagnosticError, make


ANNUAL_EXCLUSION_2025 = Decimal("19000.00")


class Form709PrintError(DiagnosticError):
    """Structured refusal for incomplete Form 709 draft output."""


def _refused(line, message, fix):
    raise Form709PrintError(make("blocker", "Form 709", line, message, fix))


def _amount(line, value):
    try:
        return f"{Decimal(value):,.2f}"
    except Exception:
        _refused(line, "Form 709 draft result contains an invalid amount.",
                 "Recalculate the reviewed Form 709 workpaper before printing.")


def render(result, *, fileable=False):
    if not isinstance(result, dict) or result.get("tax_year") != 2025:
        _refused("result", "A reviewed 2025 Form 709 result is required.",
                 "Provide the result from the reviewed 2025 Form 709 calculation.")
    donees = result.get("donees")
    if not isinstance(donees, list):
        _refused("donees", "Form 709 draft result is missing donee rows.",
                 "Recalculate the reviewed Form 709 workpaper before printing.")
    annual_exclusion = result.get("annual_exclusion")
    try:
        annual_exclusion_value = Decimal(annual_exclusion)
    except Exception:
        _refused("annual exclusion", "Form 709 draft result contains an invalid annual exclusion.",
                 "Recalculate the reviewed Form 709 workpaper before printing.")
    if annual_exclusion_value < 0:
        _refused("annual exclusion", "Form 709 annual exclusion cannot be negative.",
                 "Recalculate the reviewed Form 709 workpaper with a nonnegative annual exclusion.")
    if annual_exclusion_value != ANNUAL_EXCLUSION_2025:
        _refused("annual exclusion", "Form 709 annual exclusion does not match the reviewed 2025 amount.",
                 "Use the pinned 2025 Form 709 annual exclusion before printing.")
    total_gifts = Decimal("0.00")
    total_taxable = Decimal("0.00")
    for index, row in enumerate(donees, start=1):
        if not isinstance(row, dict) or not isinstance(row.get("donee"), str) or not row["donee"].strip():
            _refused(f"donee {index}", "Form 709 draft contains an invalid donee row.",
                     "Recalculate the reviewed Form 709 workpaper with stable donee identifiers.")
        try:
            gift = Decimal(row["gift"])
            exclusion = Decimal(row["annual_exclusion"])
            taxable = Decimal(row["taxable_gift"])
        except Exception:
            _refused(f"donee {index}", "Form 709 draft contains an invalid donee amount.",
                     "Recalculate the reviewed Form 709 workpaper before printing.")
        if gift < 0 or exclusion < 0 or taxable < 0:
            _refused(f"donee {index}", "Form 709 donee amounts cannot be negative.",
                     "Recalculate the reviewed Form 709 workpaper with nonnegative gift amounts.")
        if exclusion != min(gift, annual_exclusion_value) or taxable != max(gift - exclusion, Decimal("0.00")):
            _refused(f"donee {index}", "Form 709 donee row does not reconcile to the annual exclusion.",
                     "Reconcile each donee gift, exclusion, and taxable-gift amount before printing.")
        total_gifts += gift
        total_taxable += taxable
    try:
        reported_gifts = Decimal(result["total_gifts"])
        reported_taxable = Decimal(result["total_taxable_gifts_after_exclusion"])
    except Exception:
        _refused("totals", "Form 709 draft result contains invalid gift totals.",
                 "Recalculate the reviewed Form 709 workpaper before printing.")
    if reported_gifts != total_gifts or reported_taxable != total_taxable:
        _refused("totals", "Form 709 totals do not reconcile to the reviewed donee rows.",
                 "Reconcile total gifts and total taxable gifts to the donee rows before printing.")
    out = [] if fileable else ["DRAFT - NOT FOR FILING. Reviewed Form 709 summary."]
    out += ["Form 709 (2025) - Present-interest gifts", "-" * 88,
            f"Annual exclusion per donee: {_amount('annual exclusion', annual_exclusion)}",
            "", f"{'Donee':<32} {'Gift':>16} {'Exclusion':>16} {'Taxable gift':>16}"]
    for index, row in enumerate(donees, start=1):
        out.append(f"{row['donee'][:32]:<32} {_amount(f'donee {index}', row.get('gift')):>16} "
                   f"{_amount(f'donee {index}', row.get('annual_exclusion')):>16} "
                   f"{_amount(f'donee {index}', row.get('taxable_gift')):>16}")
    out += ["", f"Total gifts: {_amount('total gifts', result.get('total_gifts'))}",
            f"Total taxable gifts after exclusion: {_amount('taxable gifts', result.get('total_taxable_gifts_after_exclusion'))}"]
    return "\n".join(out) + "\n"
