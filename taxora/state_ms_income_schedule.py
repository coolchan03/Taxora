"""Mississippi 2025 Form 83-122 net taxable income schedule, lines 1-30.

Federal taxable income and each state adjustment are explicit reviewed inputs. This
module computes the printed schedule arithmetic; it does not infer tax-law eligibility,
compute Form 83-125 apportionment, or prepare Form 83-150/83-155/83-124 workpapers.

Sources in the canonical reference library:
  * Form 83-122 (2025), SHA-256 aed8d98264c0acea35b6753e28af541350690f16b388cbc398da50346319e374
  * 2025 Corporate Income and Franchise Tax Instructions (83-100), pp. 17-18,
    SHA-256 319588af52ce61eb602d224ad9b1fb19ea7569e42149d3e86b03b19818b08a5b
"""
from taxora.diagnostics import DiagnosticError
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.state_ms_apportionment import compute_83_125
from taxora.state_ms_nonbusiness import compute_83_150
from taxora.state_ms_loss_schedule import compute_83_155
from taxora.release_scope import require_state_package

ZERO = Decimal("0")
CENT = Decimal("0.01")
DOLLAR = Decimal("1")

FORM_SHA256 = "aed8d98264c0acea35b6753e28af541350690f16b388cbc398da50346319e374"
INSTRUCTIONS_SHA256 = "319588af52ce61eb602d224ad9b1fb19ea7569e42149d3e86b03b19818b08a5b"

_INPUTS = {
    "federal_taxable_income": "line 1 federal taxable income before NOL and special deductions",
    "state_local_foreign_income_taxes": "line 2 state, local, or foreign income taxes",
    "other_state_municipal_interest_net": "line 3 other-state municipal interest net of expenses",
    "excess_depletion": "line 4 depletion in excess of cost basis",
    "federal_capital_loss_carryover": "line 5 federal capital loss carryover deduction",
    "federal_special_depreciation": "line 6 federal special depreciation allowance",
    "other_additions": "line 7 other additions required by law",
    "us_obligation_interest_net": "line 9 U.S. government obligation interest net of expenses",
    "wages_reduced_for_federal_credits": "line 10 wages reduced for federal employment credits",
    "flow_through_income_loss": "line 11 partnership, S corporation, or trust income/loss",
    "construction_mineral_income_loss": "line 12 construction/mineral income/loss net of expenses",
    "additional_state_depreciation": "line 13 additional state depreciation due to basis difference",
    "other_deductions": "line 14 other deductions authorized by law",
    "ms_flow_through_income_loss": "line 22 Mississippi-source flow-through income/loss",
    "ms_construction_mineral_income_loss": "line 23 Mississippi construction/mineral income/loss",
    "credit_related_adjustment": "line 24 adjustment related to Mississippi credits claimed",
    "other_ms_adjustments": "line 26 other Mississippi adjustments required by law",
    "income_exemption": "line 29 Mississippi income exemption",
}


class MississippiIncomeScheduleError(DiagnosticError):
    default_form = 'Mississippi Form 83-122'
    default_fix = 'Supply the Mississippi Form 83-122 input named in the message, then recalculate.'
    pass


def _whole_dollar(value, label):
    if value is None:
        raise MississippiIncomeScheduleError(f"Missing Mississippi Form 83-122 input: {label}.")
    try:
        amount = money(value)
    except ValueError as exc:
        raise MississippiIncomeScheduleError(f"Invalid Mississippi Form 83-122 {label}: {exc}") from None
    return amount.quantize(DOLLAR, rounding=ROUND_HALF_UP)


def compute_83_122(*, is_100_percent_mississippi, apportionment_ratio=None,
                   apportionment_schedule_inputs=None, nonbusiness_schedule_inputs=None,
                   loss_schedule_inputs=None,
                   **inputs):
    """Compute Mississippi Form 83-122 lines 1-30 for a 2025 corporate return.

    A multistate taxpayer must provide Form 83-125 inputs; its rounded line 19 ratio
    feeds this schedule. Line 17 is required only for a multistate taxpayer. All
    named schedule amounts must be supplied, with explicit zero for nonapplicable rows.
    """
    require_state_package("MS")
    if type(is_100_percent_mississippi) is not bool:
        raise MississippiIncomeScheduleError("The 100%-Mississippi indicator must be explicitly true or false.")
    unknown = set(inputs) - set(_INPUTS)
    if unknown:
        raise MississippiIncomeScheduleError(f"Unknown Form 83-122 input(s): {', '.join(sorted(unknown))}.")
    missing = set(_INPUTS) - set(inputs)
    if is_100_percent_mississippi:
        if apportionment_ratio is not None or apportionment_schedule_inputs is not None:
            raise MississippiIncomeScheduleError("Do not provide apportionment inputs for a 100%-Mississippi return.")
        if nonbusiness_schedule_inputs is not None:
            raise MississippiIncomeScheduleError("Do not provide Form 83-150 for a 100%-Mississippi return.")
    if type(loss_schedule_inputs) is not dict:
        raise MississippiIncomeScheduleError("Form 83-122 requires reviewed Form 83-155 loss schedule inputs.")
    if missing:
        if "nonbusiness_income_loss" in missing:
            raise MississippiIncomeScheduleError("Missing Form 83-122 line 17 nonbusiness income/loss.")
        raise MississippiIncomeScheduleError(f"Missing Form 83-122 input(s): {', '.join(sorted(missing))}.")
    if is_100_percent_mississippi:
        allocation_result = None
        nonbusiness_result = None
    else:
        if type(nonbusiness_schedule_inputs) is not dict:
            raise MississippiIncomeScheduleError("A multistate return requires reviewed Form 83-150 inputs for lines 17 and 21.")
        try:
            nonbusiness_result = compute_83_150(**nonbusiness_schedule_inputs)
        except (KeyError, TypeError, ValueError) as exc:
            raise MississippiIncomeScheduleError(f"Invalid Form 83-150 inputs: {exc}") from None
        if apportionment_ratio is not None:
            raise MississippiIncomeScheduleError("Pass reviewed Form 83-125 inputs instead of an opaque ratio.")
        if type(apportionment_schedule_inputs) is not dict:
            raise MississippiIncomeScheduleError("A multistate return requires reviewed Form 83-125 inputs for line 19.")
        try:
            allocation_result = compute_83_125(**apportionment_schedule_inputs)
        except (KeyError, TypeError, ValueError) as exc:
            raise MississippiIncomeScheduleError(f"Invalid Form 83-125 inputs: {exc}") from None
        ratio = allocation_result["line19_ratio_fraction"]

    amounts = {key: _whole_dollar(inputs.get(key), label) for key, label in _INPUTS.items()
               if key in inputs}
    lines = {
        "1": amounts["federal_taxable_income"],
        "2": amounts["state_local_foreign_income_taxes"],
        "3": amounts["other_state_municipal_interest_net"],
        "4": amounts["excess_depletion"],
        "5": amounts["federal_capital_loss_carryover"],
        "6": amounts["federal_special_depreciation"],
        "7": amounts["other_additions"],
    }
    lines["8"] = sum((lines[str(n)] for n in range(2, 8)), ZERO)
    for n, field in ((9, "us_obligation_interest_net"),
                     (10, "wages_reduced_for_federal_credits"),
                     (11, "flow_through_income_loss"),
                     (12, "construction_mineral_income_loss"),
                     (13, "additional_state_depreciation"),
                     (14, "other_deductions")):
        lines[str(n)] = amounts[field]
    lines["15"] = sum((lines[str(n)] for n in range(9, 15)), ZERO)
    lines["16"] = lines["1"] + lines["8"] - lines["15"]

    if is_100_percent_mississippi:
        lines["20"] = lines["16"]
        lines["21"] = ZERO
    else:
        lines["17"] = nonbusiness_result["line17_everywhere_net"]
        lines["21"] = nonbusiness_result["line21_mississippi_net"]
        lines["18"] = lines["16"] - lines["17"]
        lines["19"] = ratio
        lines["20"] = (lines["18"] * ratio).quantize(DOLLAR, rounding=ROUND_HALF_UP)

    for line, field in ((22, "ms_flow_through_income_loss"),
                        (23, "ms_construction_mineral_income_loss"),
                        (24, "credit_related_adjustment"),
                        (26, "other_ms_adjustments")):
        lines[str(line)] = amounts[field]
    lines["25"] = ZERO
    lines["27"] = sum((lines[str(n)] for n in range(20, 27)), ZERO)
    try:
        loss_result = compute_83_155(
            tax_year=2025,
            mississippi_taxable_income_before_nol=str(max(lines["27"], ZERO)),
            **loss_schedule_inputs,
        )
        lines["25"] = loss_result["part_ii"]["line2_capital_loss_used_current_year"]
        lines["27"] = sum((lines[str(n)] for n in range(20, 27)), ZERO)
        loss_result = compute_83_155(
            tax_year=2025,
            mississippi_taxable_income_before_nol=str(max(lines["27"], ZERO)),
            **loss_schedule_inputs,
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise MississippiIncomeScheduleError(f"Invalid Form 83-155 inputs: {exc}") from None
    nol = loss_result["part_i"]["line2_nol_used_current_year"]
    exemption = amounts["income_exemption"]
    if nol < ZERO or exemption < ZERO:
        raise MississippiIncomeScheduleError("Form 83-122 lines 28 and 29 deductions cannot be negative.")
    if nol > max(lines["27"], ZERO):
        raise MississippiIncomeScheduleError("Form 83-122 line 28 NOL deduction cannot exceed positive line 27 income.")
    lines["28"] = nol
    lines["29"] = exemption
    lines["30"] = max(lines["27"] - nol - exemption, ZERO)
    return {
        "form": "Mississippi Form 83-122",
        "tax_year": 2025,
        "lines": lines,
        "ms_net_taxable_income": lines["30"],
        "supporting_schedules": {"83-155": loss_result}
                               | ({"83-125": allocation_result} if allocation_result else {})
                               | ({"83-150": nonbusiness_result} if nonbusiness_result else {}),
        "source_hashes": {"form_83_122_2025": FORM_SHA256,
                          **({"form_83_125_2025": allocation_result["source_hashes"]["form_83_125_2025"]}
                             if allocation_result else {}),
                          **({"form_83_150_2025": nonbusiness_result["source_hashes"]["form_83_150_2025"]}
                             if nonbusiness_result else {}),
                          "instructions_83_100_2025": INSTRUCTIONS_SHA256},
    }
