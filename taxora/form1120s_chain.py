"""Form 1120-S (2025) page 1: income, deductions, ordinary business income, tax and payments.

Printed 2025 captions (`references/federal/irs/2025/f1120s--2025.pdf`, SHA-256
c4b7cae7f2283a2e3225523ea001a710109fee34aad909461421025b287cd18d; page 1):
  1a gross receipts or sales; 1b returns and allowances; 1c balance
  2 cost of goods sold (attach Form 1125-A); 3 gross profit = 1c - 2
  4 net gain (loss) from Form 4797, Part II, line 17; 5 other income (loss)
  6 total income (loss) = 3 + 4 + 5
  7 compensation of officers; 8 salaries and wages; 9 repairs and maintenance; 10 bad debts;
  11 rents; 12 taxes and licenses; 13 interest; 14 depreciation from Form 4562;
  15 depletion; 16 advertising; 17 pension, profit-sharing; 18 employee benefit programs;
  19 energy efficient commercial buildings deduction (Form 7205); 20 other deductions
  21 total deductions = 7 through 20
  22 ordinary business income (loss) = 6 - 21
  23a excess net passive income or LIFO recapture tax; 23b tax from Schedule D (Form 1120-S);
  23c = 23a + 23b
  24a estimated tax payments and prior overpayment credited; 24b tax deposited with Form 7004;
  24c credit for federal tax paid on fuels (Form 4136); 24d elective payment amount (Form 3800);
  24z = 24a through 24d
  25 estimated tax penalty (input from Form 2220 when applicable)
  26 amount owed = (23c + 25) - 24z when positive, else 0
  27 overpayment = 24z - (23c + 25) when positive, else 0

Line 23a excess net passive income tax is computed from the explicit worksheet
inputs; its separate Reg. 1.1374 taxable-income computation remains a caller input.
Line 23b built-in gains tax is computed from an explicit Schedule D (Form 1120-S)
workpaper payload.
Schedule K, L, M-1, M-2 and K-1 are separate workpapers.
Every input is required. Blank or non-exact money is refused. No value is inferred.
"""
from decimal import Decimal

from taxora.diagnostics import refuse
from taxora.money import money
from taxora.source_registry import require_verified

ZERO = Decimal("0.00")

INCOME_FIELDS = (
    ("gross_receipts", "line 1a gross receipts or sales"),
    ("returns_allowances", "line 1b returns and allowances"),
    ("cost_of_goods_sold", "line 2 cost of goods sold"),
    ("gain_form_4797", "line 4 net gain (loss) from Form 4797"),
    ("other_income", "line 5 other income (loss)"),
)
DEDUCTION_FIELDS = (
    ("compensation_officers", "line 7 compensation of officers"),
    ("salaries", "line 8 salaries and wages"),
    ("repairs", "line 9 repairs and maintenance"),
    ("bad_debts", "line 10 bad debts"),
    ("rents", "line 11 rents"),
    ("taxes_licenses", "line 12 taxes and licenses"),
    ("interest", "line 13 interest"),
    ("depreciation", "line 14 depreciation from Form 4562"),
    ("depletion", "line 15 depletion"),
    ("advertising", "line 16 advertising"),
    ("pension", "line 17 pension, profit-sharing, etc., plans"),
    ("employee_benefits", "line 18 employee benefit programs"),
    ("energy_efficient_buildings", "line 19 energy efficient commercial buildings deduction"),
    ("other_deductions", "line 20 other deductions"),
)
PAYMENT_FIELDS = (
    ("estimated_payments", "line 24a estimated tax payments and prior overpayment credited"),
    ("tax_deposited_7004", "line 24b tax deposited with Form 7004"),
    ("fuel_credit", "line 24c credit for federal tax paid on fuels"),
    ("elective_payment_3800", "line 24d elective payment election amount from Form 3800"),
)
REFUSED_TAX_FIELDS = (
    ("lifo_recapture_tax", "line 23a LIFO recapture tax"),
    ("other_line23c_taxes", "line 23c other taxes and look-back interest"),
)
ALLOWED_AMOUNT_FIELDS = (frozenset(name for name, _ in INCOME_FIELDS + DEDUCTION_FIELDS + PAYMENT_FIELDS + REFUSED_TAX_FIELDS)
                         | {"excess_net_passive_income_tax", "schedule_d_tax"})


def _line(label):
    parts = str(label).split()
    return parts[1] if len(parts) > 1 and parts[0] == "line" else "page 1"


def _req(label, value):
    if value is None:
        raise refuse("Form 1120-S", _line(label), f"Missing Form 1120-S input: {label}.",
                     f"Enter {label} on Form 1120-S page 1; enter 0 if none.")
    return money(value)


def compute(*, estimated_penalty, excess_net_passive_inputs,
            schedule_d_builtin_gains_inputs=None, form4797_inputs=None,
            other_income_inputs=None, other_deductions_inputs=None,
            tax_year=2025, line23c_joined=None, **amounts) -> dict:
    """Return page 1 lines computed from the printed Form 1120-S chain (2024 or 2025).

    Keyword amounts are the field names above; `estimated_penalty` is line 25.
    """
    from taxora.form1120_year_sources import business_source, validate_business_year
    validate_business_year(tax_year)
    business_source("f1120s", tax_year)
    business_source("i1120s", tax_year)
    if tax_year == 2024:
        for value, label, line in ((schedule_d_builtin_gains_inputs, "Schedule D built-in gains", "23b"),
                                   (form4797_inputs, "Form 4797", "4")):
            if value is not None:
                raise refuse("Form 1120-S", line,
                             f"Form 1120-S {label} inputs are not verified for tax year 2024.",
                             "Leave this input out for tax year 2024 or use the 2025 return.")
    unknown = set(amounts) - ALLOWED_AMOUNT_FIELDS
    if unknown:
        raise refuse("Form 1120-S", "page 1", f"Unknown Form 1120-S input field(s): {', '.join(sorted(unknown))}.",
                     "Remove the unknown field name(s); use only the printed page 1 field names.")
    values = {}
    for name, label in INCOME_FIELDS + DEDUCTION_FIELDS + PAYMENT_FIELDS:
        values[name] = _req(label, amounts.get(name))
    if other_deductions_inputs is None:
        if values["other_deductions"] != ZERO:
            raise refuse("Form 1120-S", "20", "Nonzero Form 1120-S line 20 requires an itemized deduction statement.",
                         "Give other_deductions_inputs with the reviewed line 20 itemized deduction statement.")
    else:
        if type(other_deductions_inputs) is not dict:
            raise refuse("Form 1120-S", "20", "Form 1120-S line 20 statement inputs must be an object.",
                         "Pass other_deductions_inputs as a JSON object.")
        from taxora.form1120s_other_deductions import compute_line20
        try:
            line20_result = compute_line20(tax_year=tax_year, **other_deductions_inputs)
        except (KeyError, TypeError, ValueError) as exc:
            raise refuse("Form 1120-S", "20",
                         f"Invalid source statement for Form 1120-S line 20: {exc}",
                         "Correct the line 20 statement inputs and recalculate.") from None
        if values["other_deductions"] != line20_result["line20"]:
            raise refuse("Form 1120-S", "20",
                         "Form 1120-S line 20 does not reconcile to its itemized deduction statement.",
                         "Make line 20 equal the reviewed itemized deduction statement total.")
    if other_income_inputs is None:
        if values["other_income"] != ZERO:
            raise refuse("Form 1120-S", "5",
                         "Nonzero Form 1120-S line 5 requires a reviewed type-and-amount statement.",
                         "Give other_income_inputs with the reviewed line 5 type-and-amount statement.")
    else:
        if type(other_income_inputs) is not dict:
            raise refuse("Form 1120-S", "5", "Form 1120-S line 5 statement inputs must be an object.",
                         "Pass other_income_inputs as a JSON object.")
        from taxora.form1120s_other_income import compute_line5
        try:
            line5_result = compute_line5(tax_year=tax_year, **other_income_inputs)
        except (KeyError, TypeError, ValueError) as exc:
            raise refuse("Form 1120-S", "5", f"Invalid source statement for Form 1120-S line 5: {exc}",
                         "Correct the line 5 statement inputs and recalculate.") from None
        if values["other_income"] != line5_result["line5"]:
            raise refuse("Form 1120-S", "5",
                         "Form 1120-S line 5 does not reconcile to its reviewed type-and-amount statement.",
                         "Make line 5 equal the reviewed statement total.")
    if form4797_inputs is None:
        if values["gain_form_4797"] != ZERO:
            raise refuse("Form 1120-S", "4", "Nonzero Form 1120-S line 4 requires Form 4797 Part II worksheet inputs.",
                         "Give form4797_inputs with the reviewed Form 4797 Part II inputs.")
    else:
        if type(form4797_inputs) is not dict:
            raise refuse("Form 1120-S", "4", "Form 1120-S Form 4797 inputs must be an object.",
                         "Pass form4797_inputs as a JSON object.")
        require_verified("f4797", 2025)
        try:
            from taxora.form4797 import form4797
            calculated_4797 = form4797(**form4797_inputs, pass_through=True)["lines"]["17"]
            if values["gain_form_4797"] != money(calculated_4797):
                raise refuse("Form 1120-S", "4", "Form 1120-S line 4 does not reconcile to Form 4797 line 17.",
                             "Make line 4 equal Form 4797 Part II line 17.")
        except (KeyError, TypeError, ValueError) as exc:
            if "does not reconcile" in str(exc):
                raise
            raise refuse("Form 1120-S", "4", f"Invalid Form 4797 inputs for Form 1120-S line 4: {exc}",
                         "Correct the Form 4797 inputs and recalculate.") from None
    joined_other = ZERO
    if line23c_joined is not None:
        # Look-back interest from Forms 8697 and 8866 and investment credit recapture from Form 4255, entered "to
        # the left of the total on line 23c" (2025 i1120s, line 23c), when the return joins those forms.
        joined_other = Decimal(str(line23c_joined))
        if _req("line 23c other taxes and look-back interest", amounts.get("other_line23c_taxes")) != joined_other:
            raise refuse("Form 1120-S", "23c", f"Line 23c other taxes and look-back interest must be "
                         f"{joined_other:.2f}, from Forms 8697, 8866 and 4255.", "Enter the joined amounts.")
    for name, label in REFUSED_TAX_FIELDS:
        raw = _req(label, amounts.get(name))
        if name == "other_line23c_taxes" and line23c_joined is not None:
            continue
        if raw != ZERO:
            raise refuse("Form 1120-S", _line(label), f"Form 1120-S {label} is not built; refused.",
                         "Leave this amount at zero; the form or workpaper is not built.")
    legacy_passive_tax = _req("line 23a excess net passive income or LIFO recapture tax",
                              amounts.get("excess_net_passive_income_tax"))
    if legacy_passive_tax != ZERO:
        raise refuse("Form 1120-S", "23a",
                     "Supply excess net passive income worksheet inputs; a standalone line 23a amount is not accepted.",
                     "Leave line 23a zero and give excess_net_passive_inputs instead.")
    if type(excess_net_passive_inputs) is not dict:
        raise refuse("Form 1120-S", "23a", "Explicit excess net passive income worksheet inputs are required.",
                     "Give excess_net_passive_inputs as a JSON object.")
    from taxora.form1120s_excess_net_passive import calculate as calculate_passive_tax
    try:
        line23a = calculate_passive_tax(tax_year=tax_year, **excess_net_passive_inputs)["line23a"]
    except (KeyError, TypeError, ValueError) as exc:
        raise refuse("Form 1120-S", "23a", f"Invalid excess net passive income worksheet inputs: {exc}",
                     "Correct the excess net passive income worksheet inputs and recalculate.") from None
    legacy_schedule_d_tax = _req("line 23b Schedule D (Form 1120-S) tax", amounts.get("schedule_d_tax"))
    if legacy_schedule_d_tax != ZERO:
        raise refuse("Form 1120-S", "23b",
                     "Supply Schedule D built-in gains inputs; a standalone line 23b amount is not accepted.",
                     "Leave line 23b zero and give schedule_d_builtin_gains_inputs instead.")
    if schedule_d_builtin_gains_inputs is None:
        line23b = ZERO
    else:
        if type(schedule_d_builtin_gains_inputs) is not dict:
            raise refuse("Form 1120-S", "23b", "Schedule D built-in gains inputs must be an object.",
                         "Pass schedule_d_builtin_gains_inputs as a JSON object.")
        from taxora.form1120s_builtin_gains import built_in_gains_tax
        try:
            line23b = built_in_gains_tax(**schedule_d_builtin_gains_inputs)["line23b"]
        except (KeyError, TypeError, ValueError) as exc:
            raise refuse("Form 1120-S", "23b", f"Invalid Schedule D built-in gains inputs: {exc}",
                         "Correct the Schedule D built-in gains inputs and recalculate.") from None
    penalty = _req("line 25 estimated tax penalty", estimated_penalty)
    if penalty < ZERO:
        raise refuse("Form 1120-S", "25", "Form 1120-S line 25 estimated tax penalty cannot be negative.",
                     "Enter the estimated tax penalty as zero or a positive amount.")

    l1c = values["gross_receipts"] - values["returns_allowances"]
    l3 = l1c - values["cost_of_goods_sold"]
    l6 = l3 + values["gain_form_4797"] + values["other_income"]
    deduction_names = [name for name, _ in DEDUCTION_FIELDS]
    l21 = sum((values[n] for n in deduction_names), ZERO)
    l22 = l6 - l21

    l23c = line23a + line23b + joined_other  # line 23c: lines 23a and 23b, plus joined look-back interest.
    l24z = sum((values[n] for n, _ in PAYMENT_FIELDS), ZERO)
    due = l23c + penalty
    l26 = max(due - l24z, ZERO)
    l27 = max(l24z - due, ZERO)

    return {"1c": l1c, "3": l3, "6": l6, "21": l21, "22": l22,
            "23a": line23a, "23b": line23b,
            "23c": l23c, "24z": l24z, "25": penalty, "26": l26, "27": l27}
