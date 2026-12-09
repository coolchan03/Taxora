"""Draft text rendering for reviewed Form 709 gifts and tax workpapers."""

from decimal import Decimal, ROUND_HALF_UP

from taxora.diagnostics import DiagnosticError, make


ANNUAL_EXCLUSION_2025 = Decimal("19000.00")
TAX_LINES = (
    "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11",
    "12", "13", "14", "15", "16", "17", "18", "19", "20a",
)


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
    gift_splitting = result.get("gift_splitting", False)
    if type(gift_splitting) is not bool:
        _refused("gift splitting", "Form 709 draft result contains an invalid gift-splitting status.",
                 "Recalculate the reviewed Form 709 workpaper before printing.")
    total_gifts = Decimal("0.00")
    spouse_gifts_total = Decimal("0.00")
    combined_gifts_total = Decimal("0.00")
    split_gifts_total = Decimal("0.00")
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
        spouse_gift = Decimal("0.00")
        combined_gift = gift
        taxable_basis = gift
        if gift_splitting:
            try:
                spouse_gift = Decimal(row["spouse_gift"])
                combined_gift = Decimal(row["combined_gift"])
                taxable_basis = Decimal(row["split_gift"])
            except Exception:
                _refused(f"donee {index}", "Gift-split Form 709 row is missing reviewed split amounts.",
                         "Recalculate the gift-splitting workpaper before printing.")
            expected_split = (combined_gift / Decimal("2")).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP)
            if combined_gift != gift + spouse_gift or taxable_basis != expected_split:
                _refused(f"donee {index}", "Form 709 split amounts do not reconcile to both spouses' gifts.",
                         "Reconcile each combined gift and equal split before printing.")
        if min(gift, spouse_gift, combined_gift, taxable_basis, exclusion, taxable) < 0:
            _refused(f"donee {index}", "Form 709 donee amounts cannot be negative.",
                     "Recalculate the reviewed Form 709 workpaper with nonnegative gift amounts.")
        if exclusion != min(taxable_basis, annual_exclusion_value) or taxable != max(taxable_basis - exclusion, Decimal("0.00")):
            _refused(f"donee {index}", "Form 709 donee row does not reconcile to the annual exclusion.",
                     "Reconcile each donee gift, exclusion, and taxable-gift amount before printing.")
        total_gifts += gift
        spouse_gifts_total += spouse_gift
        combined_gifts_total += combined_gift
        split_gifts_total += taxable_basis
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
    if gift_splitting:
        try:
            reported_spouse_gifts = Decimal(result["spouse_gifts_total"])
            reported_combined_gifts = Decimal(result["combined_gifts_total"])
            reported_split_gifts = Decimal(result["split_gifts_total"])
        except Exception:
            _refused("gift splitting", "Gift-split Form 709 result is missing reconciled totals.",
                     "Recalculate the gift-splitting workpaper before printing.")
        if (reported_spouse_gifts != spouse_gifts_total
                or reported_combined_gifts != combined_gifts_total
                or reported_split_gifts != split_gifts_total):
            _refused("gift splitting", "Gift-split Form 709 totals do not reconcile to the donee rows.",
                     "Reconcile spouse, combined, and split totals before printing.")
    out = [] if fileable else ["DRAFT - NOT FOR FILING. Reviewed Form 709 summary."]
    out += ["Form 709 (2025) - Present-interest gifts", "-" * 112,
            f"Annual exclusion per donee: {_amount('annual exclusion', annual_exclusion)}"]
    if gift_splitting:
        out += ["Gift splitting: each combined donee gift is divided equally between spouses.",
                "", f"{'Donee':<18} {'Donor gift':>12} {'Spouse gift':>12} {'Combined':>12} "
                f"{'Split share':>12} {'Exclusion':>12} {'Taxable':>12}"]
        for index, row in enumerate(donees, start=1):
            out.append(f"{row['donee'][:18]:<18} {_amount(f'donee {index}', row.get('gift')):>12} "
                       f"{_amount(f'donee {index}', row.get('spouse_gift')):>12} "
                       f"{_amount(f'donee {index}', row.get('combined_gift')):>12} "
                       f"{_amount(f'donee {index}', row.get('split_gift')):>12} "
                       f"{_amount(f'donee {index}', row.get('annual_exclusion')):>12} "
                       f"{_amount(f'donee {index}', row.get('taxable_gift')):>12}")
    else:
        out += ["", f"{'Donee':<32} {'Gift':>16} {'Exclusion':>16} {'Taxable gift':>16}"]
        for index, row in enumerate(donees, start=1):
            out.append(f"{row['donee'][:32]:<32} {_amount(f'donee {index}', row.get('gift')):>16} "
                       f"{_amount(f'donee {index}', row.get('annual_exclusion')):>16} "
                       f"{_amount(f'donee {index}', row.get('taxable_gift')):>16}")
    out += ["", f"Total gifts: {_amount('total gifts', result.get('total_gifts'))}",
            f"Total taxable gifts after exclusion: {_amount('taxable gifts', result.get('total_taxable_gifts_after_exclusion'))}"]
    if gift_splitting:
        out += [f"Spouse gifts: {_amount('spouse gifts', spouse_gifts_total)}",
                f"Combined gifts: {_amount('combined gifts', combined_gifts_total)}",
                f"Split gifts on this return: {_amount('split gifts', split_gifts_total)}"]
    gift_tax = result.get("gift_tax")
    if gift_tax is not None:
        if not isinstance(gift_tax, dict) or set(gift_tax) != set(TAX_LINES):
            _refused("Part II", "Form 709 draft result contains incomplete tax lines.",
                     "Recalculate Part II using the reviewed Form 709 tax workpaper.")
        amounts = {}
        for line in TAX_LINES:
            try:
                amounts[line] = Decimal(gift_tax[line])
            except Exception:
                _refused(line, "Form 709 draft tax line contains an invalid amount.",
                         "Recalculate Part II using the reviewed Form 709 tax workpaper.")
            if amounts[line] < 0:
                _refused(line, "Form 709 draft tax lines cannot be negative.",
                         "Recalculate Part II using the reviewed Form 709 tax workpaper.")
        if amounts["19"] and amounts["20a"]:
            _refused("19/20a", "Form 709 tax due and overpayment cannot both be positive.",
                     "Reconcile payments to the total gift-tax liability.")
        out += ["", "Part II — Gift tax (reviewed calculation)",
                f"Gift tax due (line 19): {_amount('19', amounts['19'])}",
                f"Overpayment (line 20a): {_amount('20a', amounts['20a'])}"]
    return "\n".join(out) + "\n"
