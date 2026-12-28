"""Form 1065 Schedule M-3 Part I reconciliation arithmetic for tax year 2025.

Implements printed lines 4a-11. Entity classification, financial statement preparation,
supporting-statement contents, and Part II/III reconciliation remain caller-reviewed.
"""
from decimal import Decimal

from taxora.diagnostics import make
from taxora.money import money
from taxora.source_registry import require_verified
from .diagnostics import refuse

ZERO = Decimal("0.00")


def _amount(label, value, *, nonnegative=False):
    if value is None:
        raise refuse('Form 1065', 'n/a', f"Missing Schedule M-3 (Form 1065) input: {label}.", f"Missing Schedule M-3 (Form 1065) input: {label}.")
    amount = money(str(value) if isinstance(value, Decimal) else value)
    if nonnegative and amount < ZERO:
        raise refuse('Form 1065', 'n/a', f"Schedule M-3 {label} must be a positive amount.", f"Schedule M-3 {label} must be a positive amount.")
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
        raise refuse('Form 1065', 'n/a', "Supporting-statement confirmation must be explicitly true or false.", "Supporting-statement confirmation must be explicitly true or false.")
    if statements_required and not supporting_statements_confirmed:
        raise refuse('Form 1065', 'n/a', "Schedule M-3 Part I nonzero adjustments require reviewed supporting statements.", "Schedule M-3 Part I nonzero adjustments require reviewed supporting statements.")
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
        raise refuse('Form 1065', '11', f"Schedule M-3 Part I calculated line 11 {lines['11']} does not match reported line 11 {reported}.", f"Schedule M-3 Part I calculated line 11 {lines['11']} does not match reported line 11 {reported}.")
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
            raise refuse('Form 1065', 'n/a', f"Schedule M-3 {line} must provide exactly total assets and total liabilities for entities {label}.", f"Schedule M-3 {line} must provide exactly total assets and total liabilities for entities {label}.")
        assets = _amount(f"{line} total assets", group["assets"], nonnegative=True)
        liabilities = _amount(f"{line} total liabilities", group["liabilities"], nonnegative=True)
        result[line] = {"assets": assets, "liabilities": liabilities}
    return {"lines": result, "source_form": "Schedule M-3 (Form 1065)", "tax_year": 2025}


# ---------- Part I questions 1a-4a (accounting standard) ----------
# Printed text of Schedule M-3 (Form 1065) (Rev. December 2021), Part I, as read from the
# IRS ATS 2025 Form 1065 packet https://www.irs.gov/pub/irs-wi/TY25-F1065-ats-scenario03.pdf
# (2026-12-14):
#   1a Yes: skip lines 1b and 1c, complete lines 2-11 for that SEC Form 10-K. No: go to 1b.
#   1b Yes: skip line 1c, complete lines 2-11 for that income statement. No: go to 1c.
#   1c Yes: complete lines 2-11 for that income statement. No: skip lines 2 through 3b and
#      enter net income (loss) per books and records on line 4a.
#   3a/3b Yes: attach a statement and the amount of each item restated.
#   4a accounting standard: 1 GAAP, 2 IFRS, 3 Section 704(b), 4 Tax-basis, 5 Other (specify).
M3_STANDARDS = ("GAAP", "IFRS", "Section 704(b)", "Tax-basis", "Other")
_SOURCE_NAMES = {"1a": "SEC Form 10-K", "1b": "certified audited non-tax-basis income statement",
                 "1c": "non-tax-basis income statement", None: "books and records"}


def _yes_no(label, value):
    if type(value) is not bool:
        raise refuse('Form 1065', 'n/a', f"Schedule M-3 (Form 1065) Part I {label} must be answered Yes (true) or No (false).", f"Schedule M-3 (Form 1065) Part I {label} must be answered Yes (true) or No (false).")
    return value


def _skipped(label, value, reason):
    if value is not None:
        raise refuse('Form 1065', 'n/a', f"Schedule M-3 (Form 1065) Part I {label} must be left blank: {reason}.", f"Schedule M-3 (Form 1065) Part I {label} must be left blank: {reason}.")


def part1_questions(*, line1a, line1b=None, line1c=None, line2=None, line3a=None, line3b=None,
                    restatement_statements_attached=False, line4a_standard, line4a_other=None):
    """Validate the Part I answers and their skip pattern; return the income statement source."""
    from datetime import date
    if _yes_no("line 1a", line1a):
        _skipped("line 1b", line1b, "line 1a is Yes")
        _skipped("line 1c", line1c, "line 1a is Yes")
        source = "1a"
    elif _yes_no("line 1b", line1b):
        _skipped("line 1c", line1c, "line 1b is Yes")
        source = "1b"
    elif _yes_no("line 1c", line1c):
        source = "1c"
    else:
        source = None
    answers = {"1a": line1a, "1b": line1b, "1c": line1c}
    if source is None:
        for label, value in (("line 2", line2), ("line 3a", line3a), ("line 3b", line3b)):
            _skipped(label, value, "line 1c is No, so lines 2 through 3b are skipped")
    else:
        if type(line2) is not dict or set(line2) != {"beginning", "ending"}:
            raise refuse('Form 1065', '2', "Schedule M-3 (Form 1065) Part I line 2 needs the income statement beginning and ending dates.", "Schedule M-3 (Form 1065) Part I line 2 needs the income statement beginning and ending dates.")
        try:
            begin, end = (date.fromisoformat(line2[k]) for k in ("beginning", "ending"))
        except (TypeError, ValueError):
            raise refuse('Form 1065', '2', "Schedule M-3 (Form 1065) Part I line 2 dates must be YYYY-MM-DD.", "Schedule M-3 (Form 1065) Part I line 2 dates must be YYYY-MM-DD.") from None
        if begin > end:
            raise refuse('Form 1065', '2', "Schedule M-3 (Form 1065) Part I line 2 begins after it ends.", "Schedule M-3 (Form 1065) Part I line 2 begins after it ends.")
        if end.year != 2025:
            raise refuse('Form 1065', '2', "Schedule M-3 (Form 1065) Part I line 2 income statement period must end with or within the 2025 tax year.", "Schedule M-3 (Form 1065) Part I line 2 income statement period must end with or within the 2025 tax year.")
        restated = [_yes_no("line 3a", line3a), _yes_no("line 3b", line3b)]
        if any(restated) and restatement_statements_attached is not True:
            raise refuse('Form 1065', '3a', "A Yes on Schedule M-3 (Form 1065) Part I line 3a or 3b needs an attached statement "
                             "with the amount of each item restated.", "A Yes on Schedule M-3 (Form 1065) Part I line 3a or 3b needs an attached statement "
                             "with the amount of each item restated.")
        answers.update({"2": {"beginning": begin.isoformat(), "ending": end.isoformat()},
                        "3a": line3a, "3b": line3b})
    if line4a_standard not in M3_STANDARDS:
        raise refuse('Form 1065', '4a', "Schedule M-3 (Form 1065) Part I line 4a accounting standard must be GAAP, IFRS, "
                         "Section 704(b), Tax-basis or Other.", "Schedule M-3 (Form 1065) Part I line 4a accounting standard must be GAAP, IFRS, "
                         "Section 704(b), Tax-basis or Other.")
    if line4a_standard == "Other":
        if type(line4a_other) is not str or not line4a_other.strip():
            raise refuse('Form 1065', '4a', "Specify the Other accounting standard for Schedule M-3 (Form 1065) Part I line 4a.", "Specify the Other accounting standard for Schedule M-3 (Form 1065) Part I line 4a.")
        answers["4a_standard"] = f"Other: {line4a_other.strip()}"
    else:
        if line4a_other is not None:
            raise refuse('Form 1065', '4a', "Only an Other accounting standard takes a description on line 4a.", "Only an Other accounting standard takes a description on line 4a.")
        answers["4a_standard"] = line4a_standard
    attachments = ("Restatement statement",) if answers.get("3a") or answers.get("3b") else ()
    return {"answers": answers, "income_statement_source": _SOURCE_NAMES[source],
            "line4a_is_books_and_records": source is None, "attachments": attachments,
            "source_form": "Schedule M-3 (Form 1065)", "tax_year": 2025}
