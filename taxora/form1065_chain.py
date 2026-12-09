"""Form 1065 page 1 ordinary income and deductions chain (lines 1a through 23).

Printed 2025 captions (references/federal/irs/2025/f1065--2025.pdf, page 1):
1a gross receipts or sales; 1b less returns and allowances; 1c balance;
2 cost of goods sold (attach Form 1125-A); 3 gross profit = 1c - 2;
4 ordinary income (loss) from other partnerships, estates, and trusts; 5 net farm profit (loss);
6 net gain (loss) from Form 4797, Part II, line 17; 7 other income (loss); 8 total income = 3 through 7;
9 salaries and wages (other than to partners); 10 guaranteed payments to partners;
11 repairs and maintenance; 12 bad debts; 13 rent; 14 taxes and licenses; 15 interest;
16a depreciation; 16b less depreciation reported on Form 1125-A and elsewhere; 16c = 16a - 16b;
17 depletion; 18 retirement plans; 19 employee benefit programs;
20 energy efficient commercial buildings deduction (Form 7205); 21 other deductions;
22 total deductions = 9 through 21 (with 16c); 23 ordinary business income (loss) = 8 - 22.

Scope and refusals (no guessing):
- Line 10 guaranteed payments: accepted as an explicit reviewed deduction input; partner-level
  allocation and Schedule K/K-1 reporting remain outside this page-1 chain.
- Line 20 Form 7205 deduction: accepted as an explicit reviewed page-1 amount; Form 7205
  underlying eligibility and computation remain outside this chain.
- K-2/K-3 required (flag): refused (Schedules K-2/K-3 not built).
- Negative 1a, 1b, 2, 9, 11-21, 16a, 16b are refused; lines 4-7 may be losses.
- Line 1b cannot exceed 1a; line 16b cannot exceed 16a.
- Blank or missing required line refused. No defaults.
Exact Decimal money via taxora.money.money. No rounding beyond cents inputs.
"""
from decimal import Decimal

from taxora.money import money
from taxora.diagnostics import DiagnosticError, make

ZERO = Decimal("0.00")


class Form1065DiagnosticError(DiagnosticError):
    """Backward-compatible structured refusal for an unsupported Form 1065 input."""


def _refused(line, message, fix):
    raise Form1065DiagnosticError(make("blocker", "Form 1065", line, message, fix))

# Required page 1 money inputs and their printed line labels for error messages.
REQUIRED_INPUTS = {
    "gross_receipts": "line 1a gross receipts or sales",
    "returns_allowances": "line 1b returns and allowances",
    "cost_of_goods_sold": "line 2 cost of goods sold",
    "ordinary_income_other_partnerships": "line 4 ordinary income (loss) from other partnerships",
    "net_farm_profit": "line 5 net farm profit (loss)",
    "net_gain_4797": "line 6 net gain (loss) from Form 4797",
    "other_income": "line 7 other income (loss)",
    "salaries": "line 9 salaries and wages",
    "guaranteed_payments": "line 10 guaranteed payments to partners",
    "repairs": "line 11 repairs and maintenance",
    "bad_debts": "line 12 bad debts",
    "rent": "line 13 rent",
    "taxes_licenses": "line 14 taxes and licenses",
    "interest": "line 15 interest",
    "depreciation_16a": "line 16a depreciation",
    "depreciation_1125a_16b": "line 16b less depreciation reported on Form 1125-A",
    "depletion": "line 17 depletion",
    "retirement": "line 18 retirement plans",
    "employee_benefits": "line 19 employee benefit programs",
    "energy_efficient_20": "line 20 energy efficient commercial buildings deduction",
    "other_deductions": "line 21 other deductions",
}

LOSS_ALLOWED = {"ordinary_income_other_partnerships", "net_farm_profit", "net_gain_4797", "other_income"}
DEDUCTION_KEYS = ("salaries", "repairs", "bad_debts", "rent", "taxes_licenses", "interest",
                  "depletion", "retirement", "employee_benefits", "other_deductions")


def _req(key, value):
    if value is None:
        _refused(REQUIRED_INPUTS[key].split()[1], f"Missing Form 1065 input: {REQUIRED_INPUTS[key]}.",
                 "Enter a reviewed amount for this Form 1065 line; enter zero explicitly when applicable.")
    try:
        return money(value)
    except ValueError as exc:
        _refused(REQUIRED_INPUTS[key].split()[1], f"Invalid amount for {REQUIRED_INPUTS[key]}: {exc}",
                 "Enter a valid reviewed money amount for this Form 1065 line.")


def compute(*, k2_k3_required=False, **amounts) -> dict:
    """Return lines 1c through 23 as exact Decimal values keyed by printed line number."""
    if k2_k3_required:
        _refused("K-2/K-3", "Schedules K-2 and K-3 are not built; Form 1065 chain is refused.",
                 "Complete and review Schedules K-2 and K-3 before using this Form 1065 chain.")
    missing = [k for k in REQUIRED_INPUTS if k not in amounts]
    if missing:
        _refused(REQUIRED_INPUTS[missing[0]].split()[1],
                 f"Missing Form 1065 input: {REQUIRED_INPUTS[missing[0]]}.",
                 "Enter a reviewed amount for every required Form 1065 line.")
    v = {k: _req(k, amounts[k]) for k in REQUIRED_INPUTS}

    for k in ("gross_receipts", "returns_allowances", "cost_of_goods_sold", "salaries", "repairs",
              "bad_debts", "rent", "taxes_licenses", "interest", "depreciation_16a",
              "depreciation_1125a_16b", "depletion", "retirement", "employee_benefits",
              "other_deductions"):
        if v[k] < ZERO:
            _refused(REQUIRED_INPUTS[k].split()[1], f"{REQUIRED_INPUTS[k].capitalize()} cannot be negative.",
                     "Enter a nonnegative reviewed amount for this Form 1065 line.")
    if v["returns_allowances"] > v["gross_receipts"]:
        _refused("1b", "Line 1b returns and allowances cannot exceed line 1a.",
                 "Reconcile returns and allowances to gross receipts before calculating Form 1065.")
    if v["depreciation_1125a_16b"] > v["depreciation_16a"]:
        _refused("16b", "Line 16b cannot exceed line 16a.",
                 "Reconcile depreciation reported elsewhere to total depreciation on line 16a.")

    l1c = v["gross_receipts"] - v["returns_allowances"]
    l3 = l1c - v["cost_of_goods_sold"]
    l8 = l3 + v["ordinary_income_other_partnerships"] + v["net_farm_profit"] \
        + v["net_gain_4797"] + v["other_income"]
    l16c = v["depreciation_16a"] - v["depreciation_1125a_16b"]
    deductions = {k: v[k] for k in DEDUCTION_KEYS}
    l22 = sum(deductions.values(), ZERO) + l16c + v["guaranteed_payments"] + v["energy_efficient_20"]
    l23 = l8 - l22
    return {"1c": l1c, "2": v["cost_of_goods_sold"], "3": l3,
            "4": v["ordinary_income_other_partnerships"], "5": v["net_farm_profit"],
            "6": v["net_gain_4797"], "7": v["other_income"], "8": l8,
            "9": v["salaries"], "10": v["guaranteed_payments"], "11": v["repairs"],
            "12": v["bad_debts"], "13": v["rent"], "14": v["taxes_licenses"],
            "15": v["interest"], "16c": l16c, "17": v["depletion"], "18": v["retirement"],
            "19": v["employee_benefits"], "20": v["energy_efficient_20"],
            "21": v["other_deductions"], "22": l22, "23": l23}

def review_record(record):
    """Validate and calculate a reviewed Form 1065 page-one record."""
    required = set(REQUIRED_INPUTS) | {"k2_k3_required"}
    if not isinstance(record, dict) or set(record) != required:
        raise Form1065DiagnosticError(make("blocker", "Form 1065", "review record",
            "Form 1065 review requires every bounded page-one line and the K-2/K-3 control.",
            "Provide reviewed amounts for lines 1a-23 and explicitly state whether K-2/K-3 is required."))
    return compute(**record)
