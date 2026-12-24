"""Form 1065 page 1 ordinary income and deductions chain (lines 1a through 23).

Printed 2025 captions (`references/federal/irs/2025/f1065--2025.pdf`, SHA-256
0f19f556e12ef53c41ba27e5930b4373103f3abcf64693c4ea686451b2a8f56f; page 1):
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
- Line 10 guaranteed payments: deductible business amount; capitalized payments can still
  flow to Schedule K/K-1 and are reconciled separately in form1065_schedules.
- Line 6 Form 4797 ordinary gain/loss: nonzero values require Form 4797 inputs; Part II line 17 is recomputed and reconciled.
- Line 20 Form 7205 deduction: recomputed from one or more reviewed building workpapers; independent line 20 amount must reconcile.
- K-2/K-3 required (flag): refused (Schedules K-2/K-3 not built).
- Negative 1a, 1b, 2, 9, 11-21, 16a, 16b are refused; lines 4-7 may be losses.
- Line 1b cannot exceed 1a; line 16b cannot exceed 16a.
- Blank or missing required line refused. No defaults.
Exact Decimal money via taxora.money.money. No rounding beyond cents inputs.
"""
from decimal import Decimal

from taxora.diagnostics import refuse
from taxora.money import money
from taxora.source_registry import require_verified

ZERO = Decimal("0.00")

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


def _line(key):
    return REQUIRED_INPUTS[key].split()[1]


def _req(key, value):
    if value is None:
        raise refuse("Form 1065", _line(key), f"Missing Form 1065 input: {REQUIRED_INPUTS[key]}.",
                     f"Enter {REQUIRED_INPUTS[key]} on Form 1065 page 1; enter 0 if none.")
    try:
        return money(value)
    except ValueError as exc:
        raise refuse("Form 1065", _line(key), f"Invalid amount for {REQUIRED_INPUTS[key]}: {exc}",
                     "Enter the amount as a decimal with at most two decimals, such as 1234.56.") from None


def compute(*, k2_k3_required=False, form7205_buildings=None, form1125a_inputs=None,
            form4797_inputs=None, schedule_f_inputs=None, other_pass_through_inputs=None,
            other_income_inputs=None, tax_year=2025,
            **amounts) -> dict:
    """Return lines 1c through 23 as exact Decimal values keyed by printed line number.

    ``tax_year`` is 2025 by default.  For 2024 the printed page 1 lines 1a-23 are the
    same; supporting inputs whose workpapers pin 2025 sources are refused for 2024.
    """
    from taxora.form1120_year_sources import business_source, validate_business_year
    validate_business_year(tax_year)
    if tax_year == 2024:
        business_source("f1065", 2024)
        business_source("i1065", 2024)
        for value, label, line in ((form7205_buildings, "Form 7205 building workpapers", "20"),
                                   (form4797_inputs, "Form 4797 inputs", "6"),
                                   (schedule_f_inputs, "Schedule F inputs", "5"),
                                   (other_pass_through_inputs, "line 4 other pass-through statement", "4"),
                                   (other_income_inputs, "line 7 other-income statement", "7")):
            if value is not None:
                raise refuse("Form 1065", line, f"Form 1065 {label} are not verified for tax year 2024.",
                             "Leave this input out for tax year 2024 or use the 2025 return.")
    else:
        require_verified("f1065", 2025)
        require_verified("i1065", 2025)
    unknown = set(amounts) - set(REQUIRED_INPUTS)
    if unknown:
        raise refuse("Form 1065", "page 1", f"Unknown Form 1065 input(s): {', '.join(sorted(unknown))}.",
                     "Remove the unknown input name(s); use only the printed page 1 line inputs.")
    if k2_k3_required:
        raise refuse("Form 1065", "Schedules K-2 and K-3",
                     "Schedules K-2 and K-3 are not built; refusing Form 1065 chain.",
                     "Set k2_k3_required to false until Schedules K-2 and K-3 are built.")
    missing = [k for k in REQUIRED_INPUTS if k not in amounts]
    if missing:
        raise refuse("Form 1065", _line(missing[0]),
                     f"Missing Form 1065 input: {REQUIRED_INPUTS[missing[0]]}.",
                     f"Enter {REQUIRED_INPUTS[missing[0]]} on Form 1065 page 1; enter 0 if none.")
    v = {k: _req(k, amounts[k]) for k in REQUIRED_INPUTS}
    if v["guaranteed_payments"] < ZERO:
        raise refuse("Form 1065", "10", "Line 10 guaranteed payments cannot be negative.",
                     "Enter line 10 guaranteed payments to partners as zero or more.")

    if other_pass_through_inputs is None:
        if v["ordinary_income_other_partnerships"] != ZERO:
            raise refuse("Form 1065", "4", "Nonzero Form 1065 line 4 requires reviewed source statement inputs.",
                         "Give other_pass_through_inputs with the reviewed Schedule K-1 source statement.")
    else:
        if type(other_pass_through_inputs) is not dict:
            raise refuse("Form 1065", "4", "Form 1065 line 4 source statement inputs must be an object.",
                         "Pass other_pass_through_inputs as a JSON object.")
        from taxora.form1065_other_pass_through import compute_line4
        try:
            line4_result = compute_line4(**other_pass_through_inputs)
        except (KeyError, TypeError, ValueError) as exc:
            raise refuse("Form 1065", "4", f"Invalid source statement for Form 1065 line 4: {exc}",
                         "Correct the line 4 source statement inputs and recalculate.") from None
        if v["ordinary_income_other_partnerships"] != line4_result["line4"]:
            raise refuse("Form 1065", "4", "Form 1065 line 4 does not reconcile to its reviewed source statement.",
                         "Make line 4 equal the reviewed source statement total.")

    if other_income_inputs is None:
        if v["other_income"] != ZERO:
            raise refuse("Form 1065", "7", "Nonzero Form 1065 line 7 requires reviewed type-and-amount statement inputs.",
                         "Give other_income_inputs with the reviewed type-and-amount statement.")
    else:
        if type(other_income_inputs) is not dict:
            raise refuse("Form 1065", "7", "Form 1065 line 7 statement inputs must be an object.",
                         "Pass other_income_inputs as a JSON object.")
        from taxora.form1065_other_income import compute_line7
        try:
            line7_result = compute_line7(**other_income_inputs)
        except (KeyError, TypeError, ValueError) as exc:
            raise refuse("Form 1065", "7", f"Invalid source statement for Form 1065 line 7: {exc}",
                         "Correct the line 7 statement inputs and recalculate.") from None
        if v["other_income"] != line7_result["line7"]:
            raise refuse("Form 1065", "7", "Form 1065 line 7 does not reconcile to its reviewed type-and-amount statement.",
                         "Make line 7 equal the reviewed statement total.")

    if form1125a_inputs is None:
        if v["cost_of_goods_sold"] != ZERO:
            raise refuse("Form 1065", "2", "Nonzero Form 1065 line 2 requires Form 1125-A worksheet inputs.",
                         "Give form1125a_inputs with the reviewed Form 1125-A cost-of-goods-sold inputs.")
    else:
        if type(form1125a_inputs) is not dict:
            raise refuse("Form 1065", "2", "Form 1065 Form 1125-A inputs must be an object.",
                         "Pass form1125a_inputs as a JSON object.")
        from taxora.form1125a import cost_of_goods_sold
        business_source("f1125a", tax_year)
        try:
            calculated_cogs = cost_of_goods_sold(**form1125a_inputs)["8"]
        except (KeyError, TypeError, ValueError) as exc:
            raise refuse("Form 1065", "2", f"Invalid Form 1125-A inputs for Form 1065 line 2: {exc}",
                         "Correct the Form 1125-A inputs and recalculate.") from None
        if v["cost_of_goods_sold"] != calculated_cogs:
            raise refuse("Form 1065", "2", "Form 1065 line 2 does not reconcile to Form 1125-A line 8.",
                         "Make line 2 equal Form 1125-A line 8 cost of goods sold.")

    if form4797_inputs is None:
        if v["net_gain_4797"] != ZERO:
            raise refuse("Form 1065", "6", "Nonzero Form 1065 line 6 requires Form 4797 Part II worksheet inputs.",
                         "Give form4797_inputs with the reviewed Form 4797 Part II inputs.")
    else:
        if type(form4797_inputs) is not dict:
            raise refuse("Form 1065", "6", "Form 1065 Form 4797 inputs must be an object.",
                         "Pass form4797_inputs as a JSON object.")
        from taxora.form4797 import form4797
        require_verified("f4797", 2025)
        try:
            calculated_line6 = money(form4797(**form4797_inputs, pass_through=True)["lines"]["17"])
        except (KeyError, TypeError, ValueError) as exc:
            raise refuse("Form 1065", "6", f"Invalid Form 4797 inputs for Form 1065 line 6: {exc}",
                         "Correct the Form 4797 inputs and recalculate.") from None
        if v["net_gain_4797"] != calculated_line6:
            raise refuse("Form 1065", "6", "Form 1065 line 6 does not reconcile to Form 4797 line 17.",
                         "Make line 6 equal Form 4797 Part II line 17.")

    if schedule_f_inputs is None:
        if v["net_farm_profit"] != ZERO:
            raise refuse("Form 1065", "5", "Nonzero Form 1065 line 5 requires 2025 Schedule F cash-method inputs.",
                         "Give schedule_f_inputs with method cash and the reviewed Schedule F amounts.")
    else:
        if type(schedule_f_inputs) is not dict:
            raise refuse("Form 1065", "5", "Form 1065 Schedule F inputs must be an object.",
                         "Pass schedule_f_inputs as a JSON object with method cash or accrual.")
        from taxora.schedule_f import compute_accrual_method, compute_cash_method
        try:
            schedule_f_method = schedule_f_inputs.get("method")
            schedule_f_data = {key: value for key, value in schedule_f_inputs.items() if key != "method"}
            if schedule_f_method == "cash":
                farm_result = compute_cash_method(**schedule_f_data)
            elif schedule_f_method == "accrual":
                farm_result = compute_accrual_method(**schedule_f_data)
            else:
                raise refuse("Schedule F", "Part I", "Schedule F accounting method must be explicitly cash or accrual.",
                             "Set schedule_f_inputs['method'] to cash or accrual.")
        except (KeyError, TypeError, ValueError) as exc:
            raise refuse("Form 1065", "5", f"Invalid Schedule F inputs for Form 1065 line 5: {exc}",
                         "Correct the Schedule F inputs and recalculate.") from None
        if v["net_farm_profit"] != farm_result["lines"]["34"]:
            raise refuse("Form 1065", "5", "Form 1065 line 5 does not reconcile to Schedule F line 34.",
                         "Make line 5 equal Schedule F line 34 net farm profit.")

    # Line 10 is the deductible business portion; Schedule K/K-1 guaranteed payments may
    # also include capitalized or separately reported amounts. The schedule workpaper ties
    # K lines 4a/4b to K-1 boxes 4a/4b and separately accounts for non-line-10 payments.
    if form7205_buildings is None:
        if v["energy_efficient_20"] != ZERO:
            raise refuse("Form 1065", "20", "Line 20 requires Form 7205 building workpaper inputs; refusing.",
                         "Give form7205_buildings with the reviewed building workpapers, or leave line 20 zero.")
        line20 = ZERO
    else:
        if type(form7205_buildings) is not list or not form7205_buildings:
            raise refuse("Form 1065", "20", "Form 1065 line 20 requires a nonempty list of Form 7205 building inputs.",
                         "Give at least one building workpaper, or leave line 20 zero without form7205_buildings.")
        from taxora.form7205 import building_deduction
        require_verified("f7205", 2025)
        require_verified("i7205", 2025)
        computed_buildings = []
        for building in form7205_buildings:
            if type(building) is not dict:
                raise refuse("Form 7205", "Part I", "Each Form 7205 building input must be an object.",
                             "Pass each building's Form 7205 inputs as a JSON object.")
            computed_buildings.append(building_deduction(**building)["line3"])
        line20 = sum(computed_buildings, ZERO)
        if v["energy_efficient_20"] != line20:
            raise refuse("Form 1065", "20",
                         "Form 1065 line 20 independent amount does not match Form 7205 building deductions.",
                         "Make line 20 equal the Form 7205 building deductions, or remove the form7205_buildings input.")
    if line20 < ZERO:
        raise refuse("Form 1065", "20", "Form 1065 line 20 energy efficient deduction cannot be negative.",
                     "Enter line 20 as zero or a positive amount.")
    v["energy_efficient_20"] = line20

    for k in ("gross_receipts", "returns_allowances", "cost_of_goods_sold", "salaries", "repairs",
              "bad_debts", "rent", "taxes_licenses", "interest", "depreciation_16a",
              "depreciation_1125a_16b", "depletion", "retirement", "employee_benefits",
              "other_deductions"):
        if v[k] < ZERO:
            raise refuse("Form 1065", _line(k), f"{REQUIRED_INPUTS[k].capitalize()} cannot be negative.",
                         f"Enter {REQUIRED_INPUTS[k]} as zero or a positive amount.")
    if v["returns_allowances"] > v["gross_receipts"]:
        raise refuse("Form 1065", "1b", "Line 1b returns and allowances cannot exceed line 1a (refusing).",
                     "Reduce line 1b to line 1a or less.")
    if v["depreciation_1125a_16b"] > v["depreciation_16a"]:
        raise refuse("Form 1065", "16b", "Line 16b cannot exceed line 16a (refusing).",
                     "Reduce line 16b to line 16a or less.")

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
