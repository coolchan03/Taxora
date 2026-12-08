"""Strict draft rendering bridge for the reviewed 2025 Form 1065 page 1 chain."""

from .form1065_print import build_page_print, build_k1_print, render_text
from .form1065_schedules import K1_BOX_CAPTIONS
from .form1065_print import Form1065PrintError
from taxora.diagnostics import make
from taxora.money import money


LINE_ORDER = ("1c", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13",
              "14", "15", "16c", "17", "18", "19", "20", "21", "22", "23")
CAPTIONS = {
    "1c": "Balance",
    "2": "Cost of goods sold",
    "3": "Gross profit",
    "4": "Ordinary income (loss) from other partnerships, estates, and trusts",
    "5": "Net farm profit (loss)",
    "6": "Net gain (loss) from Form 4797, Part II, line 17",
    "7": "Other income (loss)",
    "8": "Total income",
    "9": "Salaries and wages",
    "10": "Guaranteed payments to partners",
    "11": "Repairs and maintenance",
    "12": "Bad debts",
    "13": "Rent",
    "14": "Taxes and licenses",
    "15": "Interest",
    "16c": "Depreciation",
    "17": "Depletion",
    "18": "Retirement plans",
    "19": "Employee benefit programs",
    "20": "Energy efficient commercial buildings deduction",
    "21": "Other deductions",
    "22": "Total deductions",
    "23": "Ordinary business income (loss)",
}


def _validate_reconciliations(lines):
    checks = (
        ("3", ("1c", "2"), lambda v: v[0] - v[1]),
        ("8", tuple(str(n) for n in range(3, 8)), lambda v: sum(v)),
        ("22", tuple(str(n) for n in range(9, 16)) + ("16c",) + tuple(str(n) for n in range(17, 22)), lambda v: sum(v)),
        ("23", ("8", "22"), lambda v: v[0] - v[1]),
    )
    for target, components, calculate in checks:
        try:
            actual = money(lines[target])
            expected = calculate([money(lines[key]) for key in components])
        except (TypeError, ValueError) as exc:
            raise Form1065PrintError(make("blocker", "Form 1065", target,
                                          f"Form 1065 page 1 contains an invalid amount: {exc}",
                                          "Recalculate the reviewed Form 1065 page one before printing.")) from exc
        if actual != expected:
            raise Form1065PrintError(make("blocker", "Form 1065", target,
                                          f"Form 1065 line {target} does not reconcile to its printed components.",
                                          "Reconcile the supplied Form 1065 page-one lines before printing."))


def render_page1(lines, *, fileable=False):
    if not isinstance(lines, dict) or set(lines) != set(LINE_ORDER):
        raise Form1065PrintError(make("blocker", "Form 1065", "page 1",
                                      "Form 1065 page 1 chain output must contain every printable line exactly once.",
                                      "Recalculate the reviewed Form 1065 page one before printing."))
    try:
        normalized = {key: f"{value:.2f}" if value is not None else None
                      for key, value in lines.items()}
    except (TypeError, ValueError) as exc:
        raise Form1065PrintError(make("blocker", "Form 1065", "page 1",
                                      f"Form 1065 page 1 contains an invalid amount: {exc}",
                                      "Recalculate the reviewed Form 1065 page one before printing.")) from exc
    _validate_reconciliations(normalized)
    model = build_page_print("Form 1065 page 1", LINE_ORDER, normalized, CAPTIONS)
    text = render_text(model)
    if not fileable:
        text = "DRAFT - NOT FOR FILING. Reviewed Form 1065 page 1.\n" + text
    return text


def render_k1(amounts, *, partner_name, fileable=False):
    """Render reviewed plain-amount Schedule K-1 rows with verified captions."""
    if not isinstance(partner_name, str) or not partner_name.strip():
        raise Form1065PrintError(make("blocker", "Form 1065", "Schedule K-1",
                                      "Schedule K-1 partner name is required.",
                                      "Provide the reviewed partner name before printing Schedule K-1."))
    model = build_k1_print(tuple(K1_BOX_CAPTIONS), amounts, K1_BOX_CAPTIONS)
    text = render_text(model)
    header = f"Schedule K-1 (Form 1065) - {partner_name.strip()}\n"
    if not fileable:
        header = "DRAFT - NOT FOR FILING. Reviewed Schedule K-1.\n" + header
    return header + text
