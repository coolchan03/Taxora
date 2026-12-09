"""Form 1120-S (2025) page 1: income, deductions, ordinary business income, tax and payments.

Printed 2025 captions (f1120s--2025.pdf, page 1):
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

Line 23a excess net passive income tax and line 23b built-in gains tax are accepted as explicit
reviewed tax inputs; the underlying Schedule D and passive-income workpapers remain outside this
page-1 chain. Schedule K, L, M-1, M-2 and K-1 are not here.
Every input is required. Blank or non-exact money is refused. No value is inferred.
"""
from decimal import Decimal

from taxora.money import money
from taxora.diagnostics import DiagnosticError, make

ZERO = Decimal("0.00")


class Form1120SDiagnosticError(DiagnosticError):
    """Backward-compatible structured refusal for unsupported Form 1120-S tax inputs."""


def _refused(line, message, fix):
    raise Form1120SDiagnosticError(make("blocker", "Form 1120-S", line, message, fix))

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
    ("excess_net_passive_income_tax", "line 23a excess net passive income or LIFO recapture tax"),
    ("schedule_d_tax", "line 23b tax from Schedule D (Form 1120-S, built-in gains tax)"),
)


def _req(label, value):
    if value is None:
        _refused(label, f"Missing Form 1120-S input: {label}.",
                 "Enter the reviewed amount for this Form 1120-S line.")
    try:
        return money(value)
    except ValueError as exc:
        _refused(label, f"Invalid Form 1120-S amount for {label}: {exc}",
                 "Enter a valid dollar amount with no more than two decimal places.")


def compute(*, estimated_penalty, **amounts) -> dict:
    """Return page 1 lines computed from the printed Form 1120-S (2025) chain.

    Keyword amounts are the field names above; `estimated_penalty` is line 25.
    """
    values = {}
    for name, label in INCOME_FIELDS + DEDUCTION_FIELDS + PAYMENT_FIELDS:
        values[name] = _req(label, amounts.get(name))
    tax_values = {name: _req(label, amounts.get(name)) for name, label in REFUSED_TAX_FIELDS}
    penalty = _req("line 25 estimated tax penalty", estimated_penalty)

    l1c = values["gross_receipts"] - values["returns_allowances"]
    l3 = l1c - values["cost_of_goods_sold"]
    l6 = l3 + values["gain_form_4797"] + values["other_income"]
    deduction_names = [name for name, _ in DEDUCTION_FIELDS]
    l21 = sum((values[n] for n in deduction_names), ZERO)
    l22 = l6 - l21

    l23c = sum(tax_values.values(), ZERO)
    l24z = sum((values[n] for n, _ in PAYMENT_FIELDS), ZERO)
    due = l23c + penalty
    l26 = max(due - l24z, ZERO)
    l27 = max(l24z - due, ZERO)

    return {"1c": l1c, "3": l3, "6": l6, "21": l21, "22": l22,
            "23c": l23c, "24z": l24z, "25": penalty, "26": l26, "27": l27}

def review_record(record):
    """Validate and calculate a reviewed Form 1120-S page-one record."""
    required = {name for name, _ in INCOME_FIELDS + DEDUCTION_FIELDS + PAYMENT_FIELDS}
    required.update(name for name, _ in REFUSED_TAX_FIELDS)
    required.add("estimated_penalty")
    if not isinstance(record, dict) or set(record) != required:
        raise Form1120SDiagnosticError(make("blocker", "Form 1120-S", "review record",
            "Form 1120-S review requires all bounded page-one lines and tax controls.",
            "Provide reviewed amounts for lines 1a-27, including zero values where applicable."))
    return compute(**record)
