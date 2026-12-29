"""Mississippi 2025 Form 83-155 loss carryforward schedule arithmetic.

The caller supplies reviewed remaining balances by original loss year. This module
applies eligible vintages oldest-first and computes the current-year deduction.
Carryback-year recomputation and amended-return processing are outside this
workpaper and must be resolved before the balances are supplied.

Sources: Mississippi Form 83-155 (2025), SHA-256
fc0ff6b05e101e0560ef8fe524bef8efbb1314d580fe5033374a656b801ee515; Instructions
for Form 83-100 (2025), pp. 9 and 19, SHA-256
319588af52ce61eb602d224ad9b1fb19ea7569e42149d3e86b03b19818b08a5b.
"""
from taxora.diagnostics import DiagnosticError
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.release_scope import require_state_package

FORM_SHA256 = "fc0ff6b05e101e0560ef8fe524bef8efbb1314d580fe5033374a656b801ee515"
INSTRUCTIONS_SHA256 = "319588af52ce61eb602d224ad9b1fb19ea7569e42149d3e86b03b19818b08a5b"
ZERO = Decimal("0")
DOLLAR = Decimal("1")


class MississippiLossScheduleError(DiagnosticError):
    default_form = 'Mississippi Form 83-155'
    default_fix = 'Supply the Mississippi Form 83-155 input named in the message, then recalculate.'
    pass


def _amount(value, label):
    if value is None:
        raise MississippiLossScheduleError(f"Missing Form 83-155 {label}.")
    try:
        result = money(value).quantize(DOLLAR, rounding=ROUND_HALF_UP)
    except ValueError as exc:
        raise MississippiLossScheduleError(f"Invalid Form 83-155 {label}: {exc}") from None
    if result < ZERO:
        raise MississippiLossScheduleError(f"Form 83-155 {label} must be nonnegative.")
    return result


def _apply_vintages(vintages, *, kind, tax_year, carryback_years, carryforward_years, limit):
    if type(vintages) is not list:
        raise MississippiLossScheduleError(f"Form 83-155 {kind} vintages must be a list.")
    seen = set()
    rows = []
    for index, item in enumerate(vintages):
        if type(item) is not dict or set(item) != {"loss_year", "remaining_balance"}:
            raise MississippiLossScheduleError(
                f"Form 83-155 {kind} vintage {index + 1} requires only loss_year and remaining_balance."
            )
        year = item["loss_year"]
        if type(year) is not int or not 1900 <= year <= tax_year:
            raise MississippiLossScheduleError(f"Form 83-155 {kind} loss year must be a calendar year through {tax_year}.")
        if year == tax_year:
            raise MississippiLossScheduleError("Do not enter current-year losses in Form 83-155 vintage rows.")
        if year in seen:
            raise MississippiLossScheduleError(f"Duplicate Form 83-155 {kind} loss year {year}.")
        seen.add(year)
        balance = _amount(item["remaining_balance"], f"{kind} remaining balance for {year}")
        first_eligible = tax_year - carryforward_years
        last_eligible = tax_year + carryback_years
        expired = year < first_eligible or year > last_eligible
        rows.append({"loss_year": year, "beginning_balance": balance,
                     "eligible": not expired, "used": ZERO, "ending_balance": balance if not expired else ZERO,
                     "expired_balance": balance if expired else ZERO})
    rows.sort(key=lambda row: row["loss_year"])
    available = sum((r["beginning_balance"] for r in rows if r["eligible"]), ZERO)
    remaining_limit = limit
    for row in rows:
        if not row["eligible"] or remaining_limit <= ZERO:
            continue
        used = min(row["beginning_balance"], remaining_limit)
        row["used"] = used
        row["ending_balance"] = row["beginning_balance"] - used
        remaining_limit -= used
    used_total = sum((r["used"] for r in rows), ZERO)
    return {"available": available, "used": used_total, "remaining": available - used_total,
            "expired": sum((r["expired_balance"] for r in rows), ZERO), "vintages": rows}


def compute_83_155(*, tax_year, nol_vintages, capital_loss_vintages,
                   mississippi_taxable_income_before_nol,
                   mississippi_capital_gains_available):
    """Compute prior-vintage usage for Form 83-155 and 83-122.

    Balances must be reviewed remaining amounts after prior-year utilization and
    carryback history. For a 2025 return the computed windows are NOL 2005-2045
    and capital loss 2020-2030; current-year losses are intentionally excluded.
    """
    require_state_package("MS")
    if type(tax_year) is not int or tax_year < 1900:
        raise MississippiLossScheduleError("Form 83-155 tax_year must be a four-digit year.")
    taxable = _amount(mississippi_taxable_income_before_nol, "income before NOL")
    capital_gains = _amount(mississippi_capital_gains_available, "Mississippi capital gains available")
    nol = _apply_vintages(nol_vintages, kind="NOL", tax_year=tax_year,
                          carryback_years=2, carryforward_years=20, limit=taxable)
    capital = _apply_vintages(capital_loss_vintages, kind="capital loss", tax_year=tax_year,
                              carryback_years=3, carryforward_years=5, limit=capital_gains)
    return {"form": "Mississippi Form 83-155", "tax_year": tax_year,
            "part_i": {"line1_available_nol": nol["available"],
                       "line2_nol_used_current_year": nol["used"],
                       "line3_nol_remaining_carryforward": nol["remaining"],
                       "expired_balance": nol["expired"], "vintages": nol["vintages"]},
            "part_ii": {"line1_available_capital_loss": capital["available"],
                        "line2_capital_loss_used_current_year": capital["used"],
                        "line3_capital_loss_remaining_carryforward": capital["remaining"],
                        "expired_balance": capital["expired"], "vintages": capital["vintages"]},
            "source_hashes": {"form_83_155_2025": FORM_SHA256,
                              "instructions_83_100_2025": INSTRUCTIONS_SHA256}}
