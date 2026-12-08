"""Draft text rendering for the reviewed Form 990-EZ core."""

from decimal import Decimal

from taxora.diagnostics import DiagnosticError, make


class Form990EZPrintError(DiagnosticError):
    """Structured refusal for incomplete Form 990-EZ draft output."""


CAPTIONS = {
    "total_revenue": ("1", "Total revenue"),
    "total_expenses": ("17", "Total expenses"),
    "excess_or_deficit": ("18", "Excess or (deficit) for the year"),
    "beginning_net_assets": ("19", "Net assets or fund balances, beginning"),
    "other_changes": ("20", "Other changes in net assets or fund balances"),
    "ending_net_assets": ("22", "Net assets or fund balances, end"),
}
BALANCE_CAPTIONS = {
    "total_assets": (28, "Total assets"),
    "liabilities": (29, "Total liabilities"),
    "net_assets": (30, "Net assets or fund balances"),
    "total_liabilities_net_assets": (31, "Total liabilities and net assets"),
}


def _refused(line, message, fix):
    raise Form990EZPrintError(make("blocker", "Form 990-EZ", line, message, fix))


def _amount(line, value):
    if value is None:
        _refused(line, "Form 990-EZ draft result is missing an amount.",
                 "Recalculate the reviewed Form 990-EZ core before printing.")
    try:
        return f"{Decimal(value):,.2f}"
    except Exception:
        _refused(line, "Form 990-EZ draft result contains an invalid amount.",
                 "Recalculate the reviewed Form 990-EZ core before printing.")


def render(result, *, fileable=False):
    if not isinstance(result, dict):
        _refused("result", "A reviewed Form 990-EZ result is required.",
                 "Provide the result from the reviewed Form 990-EZ calculation.")
    for key in CAPTIONS:
        if key not in result:
            _refused(key, "Reviewed Form 990-EZ result is incomplete.",
                     "Recalculate the reviewed Form 990-EZ core before printing.")
    try:
        expected_ending = (Decimal(result["beginning_net_assets"])
                           + Decimal(result["excess_or_deficit"])
                           + Decimal(result["other_changes"]))
        actual_ending = Decimal(result["ending_net_assets"])
    except Exception:
        _refused("22", "Reviewed Form 990-EZ net-asset roll-forward contains an invalid amount.",
                 "Recalculate the reviewed Form 990-EZ net-asset roll-forward before printing.")
    if expected_ending != actual_ending:
        _refused("22", "Form 990-EZ ending net assets do not reconcile to the reviewed roll-forward.",
                 "Reconcile lines 18, 19, 20, and 22 before printing the Form 990-EZ draft.")
    out = [] if fileable else ["DRAFT - NOT FOR FILING. Reviewed Form 990-EZ summary."]
    out += ["Form 990-EZ (2025)", "-" * 78, "Part I and Part II"]
    for key, (line, caption) in CAPTIONS.items():
        out.append(f"  Line {line:>2}  {caption:<46} {_amount(line, result[key]):>16}")
    if "balance_sheet" in result:
        balance = result["balance_sheet"]
        if not isinstance(balance, dict):
            _refused("balance sheet", "Form 990-EZ balance-sheet print data must be a mapping.",
                     "Recalculate the reviewed Form 990-EZ balance sheet before printing.")
        try:
            balance_net_assets = Decimal(balance["net_assets"])
            ending_net_assets = Decimal(result["ending_net_assets"])
        except Exception:
            _refused("balance sheet line 30", "Reviewed Form 990-EZ balance-sheet net assets are invalid.",
                     "Recalculate the reviewed Form 990-EZ balance sheet before printing.")
        if balance_net_assets != ending_net_assets:
            _refused("balance sheet line 30",
                     "Form 990-EZ balance-sheet net assets do not agree with line 22.",
                     "Reconcile Part II line 30 to Form 990-EZ line 22 before printing.")
        out.append("Part II balance sheet")
        for key, (line, caption) in BALANCE_CAPTIONS.items():
            if key not in balance:
                _refused(f"balance sheet line {line}", "Reviewed Form 990-EZ balance-sheet output is incomplete.",
                         "Recalculate the reviewed Form 990-EZ balance sheet before printing.")
            out.append(f"  Line {line:>2}  {caption:<46} {_amount(str(line), balance[key]):>16}")
    return "\n".join(out) + "\n"
