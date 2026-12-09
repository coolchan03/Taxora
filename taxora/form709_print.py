"""Draft text rendering for reviewed Form 709 gifts and tax workpapers."""

from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from taxora.diagnostics import DiagnosticError, make
from taxora.form709 import GST_EXEMPTION_2025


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
    future_interest = result.get("future_interest", False)
    if type(future_interest) is not bool:
        _refused("present interest", "Form 709 draft result contains an invalid gift-interest status.",
                 "Recalculate the reviewed Form 709 workpaper before printing.")
    try:
        annual_exclusion_value = Decimal(annual_exclusion)
    except Exception:
        _refused("annual exclusion", "Form 709 draft result contains an invalid annual exclusion.",
                 "Recalculate the reviewed Form 709 workpaper before printing.")
    if annual_exclusion_value < 0:
        _refused("annual exclusion", "Form 709 annual exclusion cannot be negative.",
                 "Recalculate the reviewed Form 709 workpaper with a nonnegative annual exclusion.")
    expected_annual_exclusion = Decimal("0.00") if future_interest else ANNUAL_EXCLUSION_2025
    if annual_exclusion_value != expected_annual_exclusion:
        _refused("annual exclusion", "Form 709 annual exclusion does not match the reviewed 2025 amount.",
                 "Use the pinned annual exclusion only for present-interest gifts.")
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
    interest_label = "Future-interest gifts" if future_interest else "Present-interest gifts"
    out += [f"Form 709 (2025) - {interest_label}", "-" * 112,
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
    gst = result.get("gst")
    if gst is not None:
        base_gst_fields = {"part1", "part2", "part3", "total_exemption_claimed",
                           "total_gst_tax", "return_complete"}
        if (not isinstance(gst, dict)
                or set(gst) not in (base_gst_fields,
                                    base_gst_fields | {"indirect_skip_allocations"})
                or gst["return_complete"] is not False
                or not isinstance(gst["part1"], list)
                or not isinstance(gst["part3"], list)
                or not isinstance(gst["part2"], dict)
                or set(gst["part2"]) != set(str(line) for line in range(1, 9))):
            _refused("Schedule D", "Form 709 draft result contains incomplete GST workpaper lines.",
                     "Recalculate the reviewed Schedule D direct-skip workpaper before printing.")
        try:
            part2 = {line: Decimal(gst["part2"][line]) for line in gst["part2"]}
            gst_total = Decimal(gst["total_gst_tax"])
            exemption_total = Decimal(gst["total_exemption_claimed"])
        except Exception:
            _refused("Schedule D", "Form 709 GST result contains invalid line amounts.",
                     "Recalculate the reviewed Schedule D direct-skip workpaper before printing.")
        if (part2["1"] != GST_EXEMPTION_2025
                or part2["2"] > part2["1"]
                or part2["3"] != part2["1"] - part2["2"]
                or part2["7"] != exemption_total
                or part2["8"] != part2["3"] - part2["7"]
                or min(*part2.values(), gst_total, exemption_total) < 0):
            _refused("Schedule D", "Form 709 GST exemption totals do not reconcile.",
                     "Reconcile Schedule D Part 2 lines 3-8 and Part 3 totals before printing.")
        transfer_tax = Decimal("0.00")
        transfer_exemption = Decimal("0.00")
        transfer_lines = ["", f"{'Item':>4} {'Donee':<24} {'Net transfer':>16} "
                          f"{'Exemption':>16} {'Inclusion ratio':>16} {'Rate':>10} {'GST tax':>14}"]
        if len(gst["part1"]) != len(gst["part3"]):
            _refused("Schedule D", "GST Part 1 and Part 3 transfer counts do not match.",
                     "Reconcile every direct-skip transfer to its Schedule D tax calculation row.")
        for index, (part1_row, row) in enumerate(zip(gst["part1"], gst["part3"]), 1):
            if (not isinstance(part1_row, dict)
                    or set(part1_row) != {"item_number", "donee", "value",
                                          "nontaxable_portion", "net_transfer"}
                    or not isinstance(row, dict)
                    or set(row) != {"item_number", "donee", "net_transfer",
                                    "exemption_allocated", "exemption_ratio",
                                    "inclusion_ratio", "applicable_rate", "gst_tax"}
                    or type(part1_row["item_number"]) is not int
                    or not isinstance(part1_row["donee"], str)
                    or not part1_row["donee"].strip()):
                _refused(f"Schedule D transfer {index}", "GST transfer result is malformed.",
                         "Recalculate the reviewed Schedule D transfer before printing.")
            try:
                net = Decimal(row["net_transfer"])
                part1_net = Decimal(part1_row["net_transfer"])
                transfer_value = Decimal(part1_row["value"])
                nontaxable = Decimal(part1_row["nontaxable_portion"])
                allocated = Decimal(row["exemption_allocated"])
                ratio = Decimal(row["exemption_ratio"])
                inclusion = Decimal(row["inclusion_ratio"])
                rate = Decimal(row["applicable_rate"])
                tax = Decimal(row["gst_tax"])
            except Exception:
                _refused(f"Schedule D transfer {index}", "GST transfer contains invalid reviewed tax amounts.",
                         "Recalculate the reviewed Schedule D transfer before printing.")
            expected_ratio = (allocated / net).quantize(
                Decimal("0.001"), rounding=ROUND_HALF_UP) if net > 0 else Decimal("0")
            if (net <= 0 or allocated < 0 or allocated > net
                    or part1_net != transfer_value - nontaxable
                    or nontaxable < 0 or transfer_value <= 0 or nontaxable > transfer_value
                    or net != part1_net
                    or row["item_number"] != part1_row["item_number"]
                    or row["donee"] != part1_row["donee"]
                    or ratio != expected_ratio
                    or inclusion != Decimal("1.000") - ratio
                    or rate != inclusion * Decimal("0.40")
                    or tax != (net * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)):
                _refused(f"Schedule D transfer {index}", "GST transfer inclusion ratio, rate, and tax do not reconcile.",
                         "Reconcile the Schedule D Part 3 exemption allocation and tax arithmetic.")
            transfer_tax += tax
            transfer_exemption += allocated
            transfer_lines.append(
                f"{part1_row['item_number']:>4} {part1_row['donee'][:24]:<24} "
                f"{_amount(f'Schedule D transfer {index}', net):>16} "
                f"{_amount(f'Schedule D transfer {index}', allocated):>16} "
                f"{inclusion:>16} {rate:>10} "
                f"{_amount(f'Schedule D transfer {index}', tax):>14}")
        if (transfer_tax != gst_total or transfer_exemption != part2["4"]
                or part2["4"] + part2["5"] + part2["6"] != exemption_total):
            _refused("Schedule D", "GST Part 3 transfer totals do not reconcile to the Schedule D totals.",
                     "Reconcile Part 3 column (c) exemption and column (g) GST tax totals.")
        indirect_rows = gst.get("indirect_skip_allocations", [])
        if not isinstance(indirect_rows, list) or len(indirect_rows) > 500:
            _refused("Schedule D Part 2 line 5", "Indirect-skip allocation rows are malformed.",
                     "Recalculate the reviewed automatic-allocation workpaper before printing.")
        donee_taxable = {row["donee"]: Decimal(row["taxable_gift"]) for row in donees}
        indirect_value_by_donee = {}
        indirect_auto_total = Decimal("0.00")
        previous_gift_date = None
        seen_trust_ids = set()
        for index, row in enumerate(indirect_rows, 1):
            expected_indirect_fields = {"trust_id", "donee", "gift_date", "taxable_transfer_value",
                                        "automatic_allocation_applies", "exemption_allocated",
                                        "uncovered_transfer_value"}
            if (not isinstance(row, dict) or set(row) != expected_indirect_fields
                    or not isinstance(row["trust_id"], str) or not row["trust_id"].strip()
                    or not isinstance(row["donee"], str)
                    or type(row["automatic_allocation_applies"]) is not bool):
                _refused(f"Schedule D indirect skip {index}", "Indirect-skip allocation row is malformed.",
                         "Recalculate the reviewed automatic-allocation workpaper before printing.")
            try:
                gift_date = date.fromisoformat(row["gift_date"])
                transfer_value = Decimal(row["taxable_transfer_value"])
                allocated = Decimal(row["exemption_allocated"])
                uncovered = Decimal(row["uncovered_transfer_value"])
            except Exception:
                _refused(f"Schedule D indirect skip {index}", "Indirect-skip allocation row contains an invalid date or amount.",
                         "Recalculate the reviewed automatic-allocation workpaper before printing.")
            trust_key = row["trust_id"].strip().casefold()
            if (trust_key in seen_trust_ids or gift_date.year != 2025
                    or (previous_gift_date is not None and gift_date < previous_gift_date)
                    or transfer_value <= 0 or allocated < 0 or allocated > transfer_value
                    or uncovered != transfer_value - allocated
                    or (not row["automatic_allocation_applies"] and allocated != 0)
                    or row["donee"] not in donee_taxable):
                _refused(f"Schedule D indirect skip {index}", "Indirect-skip allocation row does not reconcile.",
                         "Reconcile trust identity, chronology, transfer value, election status, and allocated exemption.")
            seen_trust_ids.add(trust_key)
            previous_gift_date = gift_date
            indirect_value_by_donee[row["donee"]] = (
                indirect_value_by_donee.get(row["donee"], Decimal("0.00")) + transfer_value)
            indirect_auto_total += allocated
        if (("indirect_skip_allocations" in gst
             and indirect_auto_total != part2["5"])
                or any(value > donee_taxable[donee]
                       for donee, value in indirect_value_by_donee.items())):
            _refused("Schedule D Part 2 line 5", "Indirect-skip transfer values or automatic allocation total do not reconcile.",
                     "Reconcile the trust records to Schedule A taxable gifts and Schedule D Part 2 line 5.")
        out += ["", "Schedule D - GST tax",
                f"Prior GST exemption used (line 2): {_amount('Schedule D line 2', part2['2'])}",
                f"GST exemption available (line 3): {_amount('Schedule D line 3', part2['3'])}",
                f"GST exemption allocated (line 4): {_amount('Schedule D line 4', part2['4'])}",
                f"Automatic indirect-skip allocation (line 5): {_amount('Schedule D line 5', part2['5'])}",
                f"Other exemption allocations (line 6): {_amount('Schedule D line 6', part2['6'])}",
                f"Total exemption allocated (line 7): {_amount('Schedule D line 7', part2['7'])}",
                f"GST exemption remaining (line 8): {_amount('Schedule D line 8', part2['8'])}",
                f"GST tax (Schedule A line 10 / Form 709 line 16): {_amount('Schedule D GST tax', gst_total)}"]
        out.extend(transfer_lines)
        if indirect_rows:
            out += ["", "Automatic indirect-skip allocation"]
            for row in indirect_rows:
                out.append(f"  {row['trust_id'][:28]:<28} {row['gift_date']}  "
                           f"allocated {_amount('Schedule D line 5', row['exemption_allocated'])}  "
                           f"uncovered {_amount('Schedule D line 5', row['uncovered_transfer_value'])}")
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
        if gst is not None:
            try:
                taxable_including_gst = Decimal(result["taxable_gifts_including_gst_tax"])
            except Exception:
                _refused("Part II line 1", "Form 709 GST result is missing the grossed-up taxable-gift amount.",
                         "Recalculate Schedule A and Part II with the reviewed GST tax.")
            if amounts["16"] != gst_total or amounts["1"] != taxable_including_gst:
                _refused("Part II", "Form 709 Part II gift-tax base or GST line does not reconcile to Schedule D.",
                         "Reconcile Schedule A line 10, Part II line 1, and Part II line 16 to Schedule D.")
        if amounts["19"] and amounts["20a"]:
            _refused("19/20a", "Form 709 tax due and overpayment cannot both be positive.",
                     "Reconcile payments to the total gift-tax liability.")
        out += ["", "Part II — Gift tax (reviewed calculation)",
                f"Gift tax due (line 19): {_amount('19', amounts['19'])}",
                f"Overpayment (line 20a): {_amount('20a', amounts['20a'])}"]
    return "\n".join(out) + "\n"
