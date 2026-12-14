"""Form 1065 Schedule M-3 Part I reconciliation arithmetic for tax year 2025.

Implements printed lines 4a-11. Entity classification, financial statement preparation,
supporting-statement contents, and Part II/III reconciliation remain caller-reviewed.
"""
from decimal import Decimal

from taxora.diagnostics import make
from taxora.money import money
from taxora.source_registry import require_verified

ZERO = Decimal("0.00")


def _amount(label, value, *, nonnegative=False):
    if value is None:
        raise ValueError(f"Missing Schedule M-3 (Form 1065) input: {label}.")
    amount = money(str(value) if isinstance(value, Decimal) else value)
    if nonnegative and amount < ZERO:
        raise ValueError(f"Schedule M-3 {label} must be a positive amount.")
    return amount


def part1_income_reconciliation(*, line4a_worldwide_income,
                                line5a_foreign_entity_income,
                                line5b_foreign_entity_loss,
                                line6a_us_entity_income,
                                line6b_us_entity_loss,
                                line7a_other_foreign_disregarded_income_loss,
                                line7b_other_us_disregarded_income_loss,
                                line8_consolidation_adjustments,
                                line9_period_adjustment,
                                line10_other_adjustments,
                                reported_line11,
                                supporting_statements_confirmed=False):
    """Compute Form 1065 Schedule M-3 Part I lines 5-11 and reconcile reported line 11.

    Form lines 5a/5b and 6a/6b are entered as positive magnitudes; income lines are removed
    and loss lines are added. Lines 7a/b and 8-10 are signed adjustments.
    """
    require_verified("f1065sm3", 2025)
    require_verified("i1065sm3", 2025)
    values = {
        "4a": _amount("line 4a worldwide consolidated income (loss)", line4a_worldwide_income),
        "5a": _amount("line 5a nonincludible foreign income", line5a_foreign_entity_income, nonnegative=True),
        "5b": _amount("line 5b nonincludible foreign loss", line5b_foreign_entity_loss, nonnegative=True),
        "6a": _amount("line 6a nonincludible U.S. entity income", line6a_us_entity_income, nonnegative=True),
        "6b": _amount("line 6b nonincludible U.S. entity loss", line6b_us_entity_loss, nonnegative=True),
        "7a": _amount("line 7a other foreign disregarded entity income (loss)", line7a_other_foreign_disregarded_income_loss),
        "7b": _amount("line 7b other U.S. disregarded entity income (loss)", line7b_other_us_disregarded_income_loss),
        "8": _amount("line 8 consolidation adjustments", line8_consolidation_adjustments),
        "9": _amount("line 9 period adjustment", line9_period_adjustment),
        "10": _amount("line 10 other adjustments", line10_other_adjustments),
    }
    statements_required = any(values[line] != ZERO for line in ("5a", "5b", "6a", "6b", "7a", "7b", "8", "9", "10"))
    if type(supporting_statements_confirmed) is not bool:
        raise ValueError("Supporting-statement confirmation must be explicitly true or false.")
    if statements_required and not supporting_statements_confirmed:
        raise ValueError("Schedule M-3 Part I nonzero adjustments require reviewed supporting statements.")
    lines = {
        "4a": values["4a"],
        "5a": values["5a"], "5b": values["5b"],
        "5": -values["5a"] + values["5b"],
        "6a": values["6a"], "6b": values["6b"],
        "6": -values["6a"] + values["6b"],
        "7a": values["7a"], "7b": values["7b"],
        "7": values["7a"] + values["7b"],
        "8": values["8"], "9": values["9"], "10": values["10"],
    }
    lines["11"] = sum((lines[k] for k in ("4a", "5", "6", "7", "8", "9", "10")), ZERO)
    reported = _amount("reported line 11 net income (loss)", reported_line11)
    if reported != lines["11"]:
        raise ValueError(f"Schedule M-3 Part I calculated line 11 {lines['11']} does not match reported line 11 {reported}.")
    return {"lines": lines, "line11": lines["11"],
            "supporting_statements_required": statements_required,
            "supporting_statements_confirmed": supporting_statements_confirmed,
            "source_form": "Schedule M-3 (Form 1065)", "tax_year": 2025}


def tie_part1_line11_to_return(line11, analysis_line1):
    """Return a blocking diagnostic unless Part I line 11 ties to M-1 line 1 or M-3 Part II line 26a."""
    first = _amount("Part I line 11", line11)
    second = _amount("Analysis of Net Income (Loss) per Return line 1 / Part II line 26 column (a)", analysis_line1)
    if first == second:
        return []
    return [make(
        "blocker", "Schedule M-3 (Form 1065)", "Part I line 11 / Part II line 26 column (a)",
        f"Schedule M-3 Part I line 11 {first} does not equal Part II line 26 column (a) {second}.",
        "Reconcile the financial statement entity scope and correct Part I or Part II so the amounts agree.",
    )]


def part1_line12_entity_totals(*, included_line4, removed_line5, removed_line6,
                               included_line7):
    """Validate Schedule M-3 Part I line 12 total assets/liabilities by entity group.

    Each group must provide the full consolidated totals (not the partnership's share).
    The form and instructions require positive values; zero is valid where applicable.
    """
    require_verified("f1065sm3", 2025)
    require_verified("i1065sm3", 2025)
    groups = {
        "12a": ("included on Part I line 4", included_line4),
        "12b": ("removed on Part I line 5", removed_line5),
        "12c": ("removed on Part I line 6", removed_line6),
        "12d": ("included on Part I line 7", included_line7),
    }
    result = {}
    for line, (label, group) in groups.items():
        if not isinstance(group, dict) or set(group) != {"assets", "liabilities"}:
            raise ValueError(f"Schedule M-3 {line} must provide exactly total assets and total liabilities for entities {label}.")
        assets = _amount(f"{line} total assets", group["assets"], nonnegative=True)
        liabilities = _amount(f"{line} total liabilities", group["liabilities"], nonnegative=True)
        result[line] = {"assets": assets, "liabilities": liabilities}
    return {"lines": result, "source_form": "Schedule M-3 (Form 1065)", "tax_year": 2025}
