"""Draft text rendering for the reviewed Form 706 estate workpaper."""

from decimal import Decimal

from taxora.diagnostics import DiagnosticError, make


class Form706PrintError(DiagnosticError):
    """Structured refusal for incomplete Form 706 draft output."""


CAPTIONS = {
    "gross_estate_total": ("gross estate", "Gross estate total"),
    "deductions_total": ("deductions", "Total deductions"),
    "adjusted_taxable_gifts": ("adjusted taxable gifts", "Adjusted taxable gifts"),
    "taxable_estate": ("taxable estate", "Taxable estate"),
    "taxable_base_before_credits": ("taxable base", "Taxable base before credits"),
}


def _refused(line, message, fix):
    raise Form706PrintError(make("blocker", "Form 706", line, message, fix))


def _amount(line, value):
    try:
        return f"{Decimal(value):,.2f}"
    except Exception:
        _refused(line, "Form 706 draft result contains an invalid amount.",
                 "Recalculate the reviewed Form 706 workpaper before printing.")


def render(result, *, fileable=False):
    if not isinstance(result, dict) or result.get("tax_year") != 2025:
        _refused("result", "A reviewed 2025 Form 706 result is required.",
                 "Provide the result from the reviewed 2025 Form 706 calculation.")
    for key in CAPTIONS:
        if key not in result:
            _refused(key, "Reviewed Form 706 result is incomplete.",
                     "Recalculate the reviewed Form 706 workpaper before printing.")
    try:
        gross = Decimal(result["gross_estate_total"])
        deductions = Decimal(result["deductions_total"])
        gifts = Decimal(result["adjusted_taxable_gifts"])
        taxable_estate = Decimal(result["taxable_estate"])
        taxable_base = Decimal(result["taxable_base_before_credits"])
    except Exception:
        _refused("result", "Reviewed Form 706 totals contain an invalid amount.",
                 "Recalculate the reviewed Form 706 workpaper before printing.")
    if taxable_estate != max(gross - deductions, Decimal("0.00")):
        _refused("taxable estate", "Form 706 taxable estate does not reconcile to gross estate less deductions.",
                 "Reconcile gross estate, deductions, and taxable estate before printing.")
    if taxable_base != taxable_estate + gifts:
        _refused("taxable base", "Form 706 taxable base does not reconcile to taxable estate plus adjusted taxable gifts.",
                 "Reconcile taxable estate, adjusted taxable gifts, and taxable base before printing.")
    out = [] if fileable else ["DRAFT - NOT FOR FILING. Reviewed Form 706 summary."]
    out += ["Form 706 (2025) - Estate and taxable-estate workpaper", "-" * 88]
    for key, (line, caption) in CAPTIONS.items():
        out.append(f"  {caption:<42} {_amount(line, result[key]):>18}")
    return "\n".join(out) + "\n"
