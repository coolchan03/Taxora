"""Reviewed 2025 Form 709 annual-exclusion and bounded gift-tax workpaper.

This is a deliberately bounded computation: it handles gift amounts grouped
by donee and applies the annual exclusion only to reviewed present-interest
gifts. With an explicit tax review, it computes cumulative gift
tax, unified credit, reviewed prior-period credit, foreign gift-tax credit and
payment balance. Gift splitting is supported with reviewed eligibility and
consent confirmations. Inter vivos direct-skip GST taxes are computed from
reviewed Schedule D inputs; indirect skips, ETIP transfers, and special
valuation rules remain outside this workpaper. Automatic GST allocation is
calculated only for reviewed new indirect-skip trusts with zero prior assets;
existing trusts and ETIP transfers require separate history workpapers.
"""

from collections.abc import Mapping
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from taxora.diagnostics import DiagnosticError, make
from taxora.money import money
from taxora.form706 import unified_rate_tax
from taxora.source_registry import require_verified


_FORM_709_SOURCE = require_verified("f709", 2025)
_FORM_709_INSTRUCTIONS = require_verified("i709", 2025)
SOURCE_EVIDENCE = {
    "form709": {"url": _FORM_709_SOURCE.url, "sha256": _FORM_709_SOURCE.sha256},
    "form709_instructions": {"url": _FORM_709_INSTRUCTIONS.url,
                             "sha256": _FORM_709_INSTRUCTIONS.sha256},
}


class Form709DiagnosticError(DiagnosticError):
    """Structured refusal for unsupported or inconsistent Form 709 inputs."""


ANNUAL_EXCLUSION_2025 = money("19000.00")
BASIC_EXCLUSION_2025 = money("13990000.00")
GST_EXEMPTION_2025 = money("13990000.00")
ZERO = money("0.00")
TAX_REVIEW_FIELDS = frozenset({
    "prior_taxable_gifts", "prior_period_credit", "specific_exemption_adjustment",
    "dsue_amount", "restored_exclusion_amount",
    "foreign_gift_tax_credit", "extension_payments",
})
GIFT_SPLITTING_REVIEW_FIELDS = frozenset({
    "eligibility_confirmed", "spousal_consent_obtained",
    "all_calendar_year_gifts_included",
})


def _refused(line, message, fix):
    raise Form709DiagnosticError(make("blocker", "Form 709", line, message, fix))


def _amount(line, value):
    if value is None:
        _refused(line, f"Missing Form 709 amount for {line}.",
                 "Enter a reviewed dollar amount; enter zero explicitly when applicable.")
    try:
        amount = money(value)
    except (TypeError, ValueError) as exc:
        _refused(line, f"Invalid Form 709 amount: {exc}",
                 "Enter a valid reviewed dollar amount.")
    if amount < 0:
        _refused(line, "Form 709 gift amounts cannot be negative.",
                 "Reconcile the gift value to a nonnegative reviewed amount.")
    return amount


GST_TRANSFER_FIELDS = frozenset({
    "item_number", "donee", "value", "nontaxable_portion",
    "exemption_allocated", "direct_skip_confirmed",
})
GST_INDIRECT_SKIP_FIELDS = frozenset({
    "trust_id", "donee", "gift_date", "taxable_transfer_value",
    "automatic_allocation_applies", "new_trust_balance_confirmed_zero",
    "not_subject_to_etip_confirmed",
})


def compute_gst(gst_review, donee_rows):
    """Compute reviewed direct-skip and bounded new-trust GST allocations."""
    shared_fields = {"prior_exemption_used", "all_direct_skips_reviewed",
                     "other_transfer_allocations", "other_allocations_reviewed", "transfers"}
    legacy_fields = shared_fields | {"automatic_indirect_allocations"}
    indirect_fields = shared_fields | {"all_indirect_skips_reviewed", "indirect_skip_transfers"}
    if (not isinstance(gst_review, Mapping)
            or set(gst_review) not in (legacy_fields, indirect_fields)):
        _refused("Schedule D", "GST review requires prior exemption used, a completeness confirmation, and direct-skip transfers.",
                 "Provide the reviewed Schedule D inputs for all direct skips and, in computed-indirect mode, every indirect-skip trust.")
    if type(gst_review["all_direct_skips_reviewed"]) is not bool or not gst_review["all_direct_skips_reviewed"]:
        _refused("Schedule D", "All current direct-skip transfers must be reviewed and included.",
                 "Confirm the transfer list includes every inter vivos direct skip subject to gift and GST tax.")
    prior_exemption = _amount("Schedule D Part 2 line 2", gst_review["prior_exemption_used"])
    has_indirect_records = set(gst_review) == indirect_fields
    automatic_allocations = (money("0") if has_indirect_records else _amount(
        "Schedule D Part 2 line 5", gst_review["automatic_indirect_allocations"]))
    other_allocations = _amount(
        "Schedule D Part 2 line 6", gst_review["other_transfer_allocations"])
    if (type(gst_review["other_allocations_reviewed"]) is not bool
            or not gst_review["other_allocations_reviewed"]):
        _refused("Schedule D Part 2", "Automatic and other current GST exemption allocations must be reviewed.",
                 "Confirm the current-year Part 2 line 5 and line 6 allocation amounts, entering zero when none apply.")
    if prior_exemption > GST_EXEMPTION_2025:
        _refused("Schedule D Part 2 line 2", "Prior GST exemption used cannot exceed the 2025 lifetime GST exemption.",
                 "Reconcile prior GST allocations to the $13,990,000 2025 maximum.")
    if not isinstance(gst_review["transfers"], list) or len(gst_review["transfers"]) > 500:
        _refused("Schedule D Part 1", "Direct-skip transfers must be a list of at most 500 reviewed entries.",
                 "Provide a reviewed list of Schedule D direct-skip transfers.")
    available = GST_EXEMPTION_2025 - prior_exemption
    reviewed_gifts = {row["donee"]: row["taxable_gift"] for row in donee_rows}
    reviewed_exclusions = {row["donee"]: row["annual_exclusion"] for row in donee_rows}
    used_by_donee = {}
    nontaxable_by_donee = {}
    item_numbers = set()
    part1, part3 = [], []
    total_allocated = money("0")
    total_tax = money("0")
    for position, raw in enumerate(gst_review["transfers"], 1):
        line = f"Schedule D transfer {position}"
        if not isinstance(raw, Mapping) or set(raw) != GST_TRANSFER_FIELDS:
            _refused(line, "Each direct-skip transfer must contain exactly the reviewed Schedule D fields.",
                     "Provide item number, donee, value, nontaxable portion, exemption allocation, and direct-skip confirmation.")
        item = raw["item_number"]
        if type(item) is not int or item < 1 or item in item_numbers:
            _refused(f"{line} column (a)", "Schedule D item numbers must be unique positive integers.",
                     "Use a unique positive Schedule A Part 2 item number for each direct skip.")
        item_numbers.add(item)
        donee = raw["donee"]
        if not isinstance(donee, str) or donee not in reviewed_gifts:
            _refused(f"{line} donee", "Each GST transfer must match a reviewed Form 709 donee.",
                     "Use the same stable donee identifier as the reviewed gift record.")
        if raw["direct_skip_confirmed"] is not True:
            _refused(line, "GST treatment requires confirmation that the transfer is an inter vivos direct skip subject to gift and GST tax.",
                     "Confirm the transfer is a reviewed direct skip and is not an ETIP or other unsupported GST event.")
        value = _amount(f"{line} column (c)", raw["value"])
        nontaxable = _amount(f"{line} column (d)", raw["nontaxable_portion"])
        exemption = _amount(f"{line} Schedule D Part 3 column (c)", raw["exemption_allocated"])
        if value <= 0 or nontaxable > value:
            _refused(line, "Direct-skip value must be positive and its nontaxable portion cannot exceed value.",
                     "Reconcile Schedule D columns (c) and (d) to the reviewed gift and exclusion amounts.")
        net_transfer = value - nontaxable
        if net_transfer <= 0:
            _refused(line, "The direct-skip net transfer must be greater than zero for this tax calculation.",
                     "Include only direct skips with a positive net transfer subject to GST tax.")
        if exemption > net_transfer:
            _refused(line, "GST exemption allocated to a transfer cannot exceed its net transfer.",
                     "Limit the reviewed exemption allocation to Schedule D column (b).")
        used_by_donee[donee] = used_by_donee.get(donee, money("0")) + net_transfer
        nontaxable_by_donee[donee] = nontaxable_by_donee.get(donee, money("0")) + nontaxable
        total_allocated += exemption
        exemption_ratio = (exemption / net_transfer).quantize(
            Decimal("0.001"), rounding=ROUND_HALF_UP)
        inclusion_ratio = Decimal("1.000") - exemption_ratio
        applicable_rate = inclusion_ratio * Decimal("0.40")
        gst_tax = (net_transfer * applicable_rate).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP)
        total_tax += gst_tax
        part1.append({"item_number": item, "donee": donee, "value": value,
                      "nontaxable_portion": nontaxable,
                      "net_transfer": net_transfer})
        part3.append({"item_number": item, "donee": donee,
                      "net_transfer": net_transfer,
                      "exemption_allocated": exemption,
                      "exemption_ratio": exemption_ratio,
                      "inclusion_ratio": inclusion_ratio,
                      "applicable_rate": applicable_rate,
                      "gst_tax": gst_tax})
    for donee, net_amount in used_by_donee.items():
        if nontaxable_by_donee[donee] > reviewed_exclusions[donee]:
            _refused("Schedule D Part 1", "Direct-skip nontaxable portions exceed the reviewed annual exclusion for that donee.",
                     "Reconcile Schedule D column (d) to the annual exclusions allowed for the direct-skip gifts.")
        if net_amount > reviewed_gifts[donee]:
            _refused("Schedule D Part 1", "Direct-skip net transfers exceed that donee's reviewed taxable gifts after exclusions.",
                     "Reconcile each Schedule D transfer to Schedule A Part 2 and Form 709 Schedule A Part 4.")
    indirect_allocations = []
    if has_indirect_records:
        if (type(gst_review["all_indirect_skips_reviewed"]) is not bool
                or not gst_review["all_indirect_skips_reviewed"]):
            _refused("Schedule D Part 2 line 5", "The indirect-skip review must include every current trust transfer.",
                     "Confirm the reviewed trust list is complete for Schedule A Part 3.")
        raw_indirect = gst_review["indirect_skip_transfers"]
        if not isinstance(raw_indirect, list) or len(raw_indirect) > 500:
            _refused("Schedule D Part 2 line 5", "Indirect-skip transfers must be a list of at most 500 reviewed trust records.",
                     "Provide the reviewed Schedule A Part 3 trust transfers.")
        seen_trusts = set()
        taxable_value_by_donee = {}
        previous_date = None
        remaining_for_auto = max(available - total_allocated, ZERO)
        for position, raw in enumerate(raw_indirect, 1):
            line = f"Schedule D indirect skip {position}"
            if not isinstance(raw, Mapping) or set(raw) != GST_INDIRECT_SKIP_FIELDS:
                _refused(line, "Indirect-skip trust record is malformed.",
                         "Provide trust ID, donee, gift date, taxable transfer value, and reviewed allocation/ETIP facts.")
            trust_id = raw["trust_id"]
            if (not isinstance(trust_id, str) or not trust_id.strip()
                    or trust_id.strip().casefold() in seen_trusts):
                _refused(line, "Indirect-skip trust IDs must be nonblank and unique.",
                         "Combine current-year transfers to the same trust into one reviewed trust record.")
            seen_trusts.add(trust_id.strip().casefold())
            donee = raw["donee"]
            if not isinstance(donee, str) or donee not in reviewed_gifts:
                _refused(line, "Indirect-skip trust must match a reviewed Schedule A donee.",
                         "Use the same stable trust/donee identifier as the reviewed gift record.")
            try:
                gift_date = date.fromisoformat(raw["gift_date"])
            except (TypeError, ValueError):
                _refused(line, "Indirect-skip gift date must be a valid ISO calendar date.",
                         "Enter the gift date as YYYY-MM-DD.")
            if gift_date.year != 2025 or (previous_date is not None and gift_date < previous_date):
                _refused(line, "Indirect-skip records must be dated in 2025 and listed chronologically.",
                         "Sort the reviewed Schedule A Part 3 transfers by their 2025 gift dates.")
            previous_date = gift_date
            value = _amount(f"{line} taxable transfer value", raw["taxable_transfer_value"])
            if value <= ZERO:
                _refused(line, "Indirect-skip taxable transfer value must be greater than zero.",
                         "Enter the reviewed trust transfer value after applicable exclusions.")
            taxable_value_by_donee[donee] = taxable_value_by_donee.get(donee, ZERO) + value
            applies = raw["automatic_allocation_applies"]
            if type(applies) is not bool:
                _refused(line, "Automatic-allocation applicability must be a reviewed yes/no value.",
                         "Confirm GST-trust status and any section 2632(c) election for this trust.")
            new_trust = raw["new_trust_balance_confirmed_zero"]
            if type(new_trust) is not bool:
                _refused(line, "New-trust balance confirmation must be a reviewed yes/no value.",
                         "Confirm whether this trust had zero prior assets and GST allocations before this transfer.")
            if applies and not new_trust:
                _refused(line, "Automatic allocation for an existing trust requires its prior inclusion-ratio history.",
                         "Provide the trust's prior assets and GST allocations or use a reviewed allocation workpaper.")
            if raw["not_subject_to_etip_confirmed"] is not True:
                _refused(line, "ETIP transfers are outside automatic indirect-skip allocation calculation.",
                         "Complete the ETIP close-of-period GST workpaper for this transfer.")
            allocation = min(value, remaining_for_auto) if applies else ZERO
            remaining_for_auto -= allocation
            automatic_allocations += allocation
            indirect_allocations.append({
                "trust_id": trust_id.strip(), "donee": donee,
                "gift_date": gift_date.isoformat(), "taxable_transfer_value": value,
                "automatic_allocation_applies": applies,
                "exemption_allocated": allocation,
                "uncovered_transfer_value": value - allocation,
            })
        for donee, value in taxable_value_by_donee.items():
            if value > reviewed_gifts[donee]:
                _refused("Schedule D Part 2 line 5", "Indirect-skip trust values exceed that donee's reviewed taxable gifts.",
                         "Reconcile Schedule A Part 3 trust values to the donee's taxable gifts after exclusions.")
    if total_allocated + automatic_allocations + other_allocations > available:
        _refused("Schedule D Part 2", "Current GST exemption allocations exceed exemption available after prior-period use.",
                 "Reduce current allocations or reconcile the $13,990,000 lifetime exemption and prior use.")
    line1 = GST_EXEMPTION_2025
    line2 = prior_exemption
    line3 = available
    line4 = total_allocated
    line5 = automatic_allocations
    line6 = other_allocations
    line7 = line4 + line5 + line6
    line8 = line3 - line7
    result = {
        "part1": part1,
        "part2": {"1": line1, "2": line2, "3": line3, "4": line4,
                  "5": line5, "6": line6, "7": line7, "8": line8},
        "part3": part3,
        "total_exemption_claimed": line7,
        "total_gst_tax": total_tax,
        "return_complete": False,
    }
    if has_indirect_records:
        result["indirect_skip_allocations"] = indirect_allocations
    return result


def compute(*, tax_year, gifts, gift_splitting=False, future_interest=False,
            gst_allocations=None, tax_review=None, spouse_gifts=None,
            gift_splitting_review=None):
    """Compute reviewed 2025 present-interest gifts and optional Part II tax.

    gifts maps stable donee identifiers to this donor's reviewed amounts.
    When splitting, spouse_gifts supplies the other donor's amounts. The
    combined gift is divided equally before applying the annual exclusion.
    """
    if tax_year != 2025:
        _refused("tax year", "Only the reviewed 2025 Form 709 rules are supported.",
                 "Select tax year 2025 or complete a source review for another year.")
    if type(gift_splitting) is not bool:
        _refused("gift splitting", "Form 709 gift-splitting election must be an explicit yes/no value.",
                 "Confirm whether the donors elect gift splitting for the calendar year.")
    if type(future_interest) is not bool:
        _refused("present interest", "Form 709 interest type must be an explicit yes/no value.",
                 "Confirm whether all gifts in this reviewed amount set are future interests.")
    if not isinstance(gifts, Mapping):
        _refused("gifts", "Form 709 gifts must be a donee-to-amount mapping.",
                 "Enter each donee and the reviewed present-interest gift amount.")
    if gift_splitting:
        if (not isinstance(spouse_gifts, Mapping)
                or not isinstance(gift_splitting_review, Mapping)
                or set(gift_splitting_review) != GIFT_SPLITTING_REVIEW_FIELDS):
            _refused("gift splitting", "Gift splitting requires the spouse's gift totals and complete eligibility and consent review.",
                     "Provide spouse gift totals and confirm eligibility, spouse consent, and inclusion of all calendar-year gifts.")
        if any(type(gift_splitting_review[field]) is not bool
               or gift_splitting_review[field] is not True
               for field in GIFT_SPLITTING_REVIEW_FIELDS):
            _refused("gift splitting", "Gift splitting requires all statutory eligibility, consent, and completeness confirmations.",
                     "Confirm all gift-splitting requirements and attach the signed Notice of Consent before proceeding.")
        if not gifts and not spouse_gifts:
            _refused("gifts", "A gift-splitting return requires gifts from at least one spouse.",
                     "Enter the calendar-year gifts made by either spouse.")
    else:
        if not gifts:
            _refused("gifts", "Form 709 gifts must be a nonempty donee-to-amount mapping.",
                     "Enter each donee and the reviewed total present-interest gift for that donee.")
        if spouse_gifts is not None or gift_splitting_review is not None:
            _refused("gift splitting", "Spouse gift totals and consent review require an elected gift-splitting return.",
                     "Elect gift splitting or remove the spouse gift and consent-review inputs.")
    allowed_exclusion = money("0") if future_interest else ANNUAL_EXCLUSION_2025
    own_gifts = {}
    spouse_gift_values = {}
    total_gifts = money("0")
    spouse_gift_total = money("0")
    taxable_gifts = money("0")
    for source, entries, totals in (
            ("gift", gifts, own_gifts),
            ("spouse gift", spouse_gifts or {}, spouse_gift_values)):
        for donee, raw_amount in entries.items():
            if not isinstance(donee, str) or not donee.strip():
                _refused("donee", "Each Form 709 gift must identify a donee.",
                         "Provide a stable nonblank donee identifier for each gift total.")
            amount = _amount(f"{source} to {donee}", raw_amount)
            key = donee.strip()
            totals[key] = totals.get(key, money("0")) + amount
            if source == "gift":
                total_gifts += amount
            else:
                spouse_gift_total += amount
    rows = []
    for donee in dict.fromkeys((*own_gifts, *spouse_gift_values)):
        own_amount = own_gifts.get(donee, money("0"))
        spouse_amount = spouse_gift_values.get(donee, money("0"))
        combined_amount = own_amount + spouse_amount
        gift_for_this_donor = combined_amount / Decimal("2")
        if gift_splitting:
            gift_for_this_donor = gift_for_this_donor.quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP)
        else:
            gift_for_this_donor = own_amount
        annual_exclusion = min(gift_for_this_donor, allowed_exclusion)
        taxable = max(gift_for_this_donor - annual_exclusion, money("0"))
        taxable_gifts += taxable
        row = {"donee": donee, "gift": own_amount,
               "annual_exclusion": annual_exclusion, "taxable_gift": taxable}
        if gift_splitting:
            row.update({"spouse_gift": spouse_amount, "combined_gift": combined_amount,
                        "split_gift": gift_for_this_donor})
        rows.append(row)
    gst_result = (compute_gst(gst_allocations, rows)
                  if gst_allocations is not None else None)
    gst_tax = gst_result["total_gst_tax"] if gst_result else money("0")
    taxable_gifts_with_gst = taxable_gifts + gst_tax
    result = {"tax_year": tax_year, "annual_exclusion": allowed_exclusion,
              "future_interest": future_interest,
              "donees": rows, "total_gifts": total_gifts,
              "total_taxable_gifts_after_exclusion": taxable_gifts,
              "return_complete": False}
    if gst_result:
        result["gst"] = gst_result
        result["taxable_gifts_including_gst_tax"] = taxable_gifts_with_gst
    if gift_splitting:
        result["spouse_gifts_total"] = spouse_gift_total
        result["combined_gifts_total"] = total_gifts + spouse_gift_total
        result["split_gifts_total"] = sum(
            (row["split_gift"] for row in rows), money("0"))
        result["gift_splitting"] = True
    if tax_review is not None:
        result["gift_tax"] = compute_tax(taxable_gifts_with_gst, tax_review,
                                         gst_tax=gst_tax)
    return result


def compute_tax(taxable_gifts, tax_review, *, gst_tax=money("0")):
    """Compute Form 709 Part II with reviewed prior gift and credit history."""
    if not isinstance(tax_review, Mapping) or set(tax_review) != TAX_REVIEW_FIELDS:
        _refused("Part II", "Form 709 tax review must provide the bounded credit, exclusion, and payment amounts.",
                 "Provide all seven reviewed Form 709 tax-review amounts, entering zero explicitly where applicable.")
    values = {name: _amount(f"Part II {name}", tax_review[name])
              for name in TAX_REVIEW_FIELDS}
    l = {
        "1": taxable_gifts,
        "2": values["prior_taxable_gifts"],
        "7": unified_rate_tax(BASIC_EXCLUSION_2025 + values["dsue_amount"] +
                               values["restored_exclusion_amount"]),
        "8": values["prior_period_credit"],
        "10": values["specific_exemption_adjustment"],
        "13": values["foreign_gift_tax_credit"],
        "16": gst_tax,
        "18": values["extension_payments"],
    }
    l["3"] = l["1"] + l["2"]
    l["4"] = unified_rate_tax(l["3"])
    l["5"] = unified_rate_tax(l["2"])
    l["6"] = max(l["4"] - l["5"], money("0"))
    if l["10"] > money("6000"):
        _refused("10", "The specific-exemption credit adjustment cannot exceed $6,000.",
                 "Enter 20% of the reviewed pre-1977 specific exemption, capped at $6,000.")
    if l["8"] > l["7"]:
        _refused("8", "Prior-period credit cannot exceed the reviewed applicable credit amount.",
                 "Reconcile Schedule B credit used in prior periods to the total applicable credit on line 7.")
    l["9"] = max(l["7"] - l["8"], money("0"))
    l["11"] = max(l["9"] - l["10"], money("0"))
    l["12"] = min(l["6"], l["11"])
    l["14"] = l["12"] + l["13"]
    l["15"] = max(l["6"] - l["14"], money("0"))
    l["17"] = l["15"] + l["16"]
    l["19"] = max(l["17"] - l["18"], money("0"))
    l["20a"] = max(l["18"] - l["17"], money("0"))
    return l

def review_record(record):
    """Validate and calculate a reviewed Form 709 record."""
    required={"tax_year","gifts","gift_splitting","future_interest","gst_allocations"}
    allowed = {
        frozenset(required), frozenset(required | {"tax_review"}),
        frozenset(required | {"spouse_gifts", "gift_splitting_review"}),
        frozenset(required | {"tax_review", "spouse_gifts", "gift_splitting_review"}),
    }
    if not isinstance(record, dict) or frozenset(record) not in allowed:
        raise Form709DiagnosticError(make("blocker", "Form 709", "review record",
            "Form 709 review requires all bounded gift-workpaper fields.",
            "Provide tax year, gifts, and explicit unsupported-feature controls."))
    return compute(**record)
