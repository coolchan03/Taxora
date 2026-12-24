"""Form 1120-S (2025) Schedule M-2 columns (a) and (d) derived from Schedule K.

Source: 2025 Instructions for Form 1120-S, "Schedule M-2. Analysis of Accumulated
Adjustments Account, ..." (references/federal/irs/2025/i1120s--2025.pdf, pages 50-51,
SHA-256 eab655cf...), and the printed Schedule M-2 lines 1-8 of the 2025 Form 1120-S
(f1120s--2025.pdf page 5, SHA-256 c4b7cae7...).

Column (a), the accumulated adjustments account (AAA), is adjusted in this order:
  1. increased by income other than tax-exempt income;
  2. decreased by deductible losses and expenses and by nondeductible expenses other
     than expenses related to tax-exempt income; when these decreases exceed the
     increases, the excess is a net negative adjustment, left out of step 2;
  3. decreased (but not below zero) by distributions;
  4. decreased by any net negative adjustment.
Column (d), the other adjustments account (OAA), is increased by tax-exempt income,
decreased by the related expenses, then reduced by distributions left after the AAA.
Distributions left after both are not entered on Schedule M-2 (the instructions'
worksheet example).

On the printed form, page 1 line 22 income goes on line 2 and a loss on line 4; the
other Schedule K income items go on line 3 (gains) or line 5 (losses); lines 6 and 8 are
printed arithmetic. Because the net negative adjustment comes after distributions, the
line 7 distribution amount for column (a) is limited to the AAA figured without that
adjustment, never below zero.

Scope (each must be attested): no PTEP or accumulated earnings and profits (columns (b)
and (c) are zero), cash distributions only with no distribution elections, no oil and gas
property depletion, no taxes attributable to a C corporation year, no contributed
property valued at FMV in deductions, and no redemptions, reorganizations or corporate
separations. Taxes on page 1 line 23c are refused, because sections 1366(f)(2)-(3) reduce
the items passed through and that reduction is not built.
"""
from decimal import Decimal

from taxora.form1120s_schedules import m2_roll_forward_all_columns
from taxora.money import money
from taxora.source_registry import require_verified
from taxora.diagnostics import refuse

ZERO = Decimal("0.00")
FORM = "Schedule M-2 (Form 1120-S)"

# Schedule K income lines whose gains increase AAA and whose losses decrease it.
# Lines 5b, 8b and 8c are parts of 5a and 8a and are not counted again.
INCOME_LINES = {
    "2": "Net rental real estate income (loss)",
    "3c": "Other net rental income (loss)",
    "4": "Interest income",
    "5a": "Ordinary dividends",
    "6": "Royalties",
    "7": "Net short-term capital gain (loss)",
    "8a": "Net long-term capital gain (loss)",
    "9": "Net section 1231 gain (loss)",
    "10": "Other income (loss)",
}
DEDUCTION_LINES = {
    "11": "Section 179 deduction",
    "12a": "Cash charitable contributions",
    "12b": "Noncash charitable contributions",
    "12c": "Investment interest expense",
    "12d": "Section 59(e)(2) expenditures",
    "12e": "Other deductions",
    "16f": "Foreign taxes paid or accrued",
}
EXEMPT_LINES = {"16a": "Tax-exempt interest income", "16b": "Other tax-exempt income"}
K_LINES = ("1",) + tuple(INCOME_LINES) + tuple(DEDUCTION_LINES) + tuple(EXEMPT_LINES) + ("16c", "16d")
SCOPE = (
    "no_ptep_or_accumulated_earnings_and_profits",
    "cash_distributions_no_elections",
    "no_oil_and_gas_depletion",
    "no_c_corporation_year_taxes",
    "no_contributed_property_fmv_deductions",
    "no_redemption_reorganization_or_separation",
)
ROOT = {"scope", "schedule_k", "page1_line23c", "beginning", "tax_exempt_related_expenses",
        "other_adjustments"}
ADJUSTMENT = {"column", "line", "description", "amount", "reviewed"}


def _amt(label, value):
    if value is None:
        raise refuse(FORM, 'Schedule M-2', f"Missing {FORM} input: {label}.", 'Enter every Schedule M-2 input; enter zero where the amount is zero.')
    try:
        return money(value)
    except ValueError as exc:
        raise refuse(FORM, 'Schedule M-2', f"Invalid amount for {FORM} {label}: {exc}", 'Enter a valid dollar amount.') from None


def _nonnegative(label, value):
    amount = _amt(label, value)
    if amount < ZERO:
        raise refuse(FORM, 'Schedule M-2', f"{FORM} {label} must be zero or more.", 'Enter this amount as zero or more.')
    return amount


def derive(q, *, tax_year=2025):
    """Return Schedule M-2 lines 1-8 for all four columns and the line 3/5 statements."""
    if tax_year == 2024:
        from taxora.form1120_year_sources import business_source, validate_business_year
        validate_business_year(tax_year)
        business_source("i1120s", 2024)
        business_source("f1120s", 2024)
    elif tax_year == 2025:
        require_verified("i1120s", 2025)
        require_verified("f1120s", 2025)
    else:
        raise refuse(FORM, 'n/a', "Form 1120-S Schedule M-2 derivation supports tax years 2024 and 2025.", 'Set the tax year to 2024 or 2025.')
    if type(q) is not dict or set(q) != ROOT:
        raise refuse(FORM, 'Schedule M-2', f"{FORM} derivation needs exactly: {', '.join(sorted(ROOT))}.", 'Provide exactly the listed Schedule M-2 inputs.')
    scope = q["scope"]
    if type(scope) is not dict or set(scope) != set(SCOPE) or any(scope[k] is not True for k in SCOPE):
        raise refuse(FORM, "Schedule M-2", f"{FORM} derivation is built only when each scope item is attested true: "
                     f"{', '.join(SCOPE)}.", "Attest each scope item true, or figure the derivation by review.")
    if _amt("page 1 line 23c", q["page1_line23c"]) != ZERO:
        raise refuse(FORM, "23c", f"{FORM}: page 1 line 23c tax reduces the items passed through "
                     "(section 1366(f)); that reduction is not built, so the derivation is refused.",
                     "Enter zero on page 1 line 23c, or figure the section 1366(f) reduction by review.")
    k = q["schedule_k"]
    if type(k) is not dict or set(k) != set(K_LINES):
        raise refuse(FORM, 'Schedule K', f"{FORM} derivation needs Schedule K lines {', '.join(K_LINES)}.", 'Enter every Schedule K line listed for the derivation.')
    line = {key: _amt(f"Schedule K line {key}", k[key]) for key in K_LINES}
    for key in tuple(DEDUCTION_LINES) + tuple(EXEMPT_LINES) + ("16c", "16d"):
        if line[key] < ZERO:
            raise refuse(FORM, 'Schedule K', f"{FORM}: Schedule K line {key} is entered as a positive amount.", 'Enter this Schedule K amount as a positive number; the schedule sets its direction.')
    begin = q["beginning"]
    if type(begin) is not dict or set(begin) != {"a", "b", "c", "d"}:
        raise refuse(FORM, 'Schedule M-2 line 1', f"{FORM} beginning balances need columns a, b, c and d.", 'Enter beginning balances for columns a, b, c and d.')
    opening = {col: _amt(f"column ({col}) line 1", begin[col]) for col in "abcd"}
    if opening["b"] != ZERO or opening["c"] != ZERO:
        raise refuse(FORM, "Schedule M-2 line 1", f"{FORM}: columns (b) and (c) must be zero in this scope; PTEP and "
                     "accumulated earnings and profits change the distribution order.",
                     "Enter zero in beginning columns (b) and (c).")
    related = _nonnegative("expenses related to tax-exempt income", q["tax_exempt_related_expenses"])
    if related > line["16c"]:
        raise refuse(FORM, "Schedule K line 16c", f"{FORM}: expenses related to tax-exempt income can't exceed "
                     "Schedule K line 16c nondeductible expenses.",
                     "Enter tax-exempt related expenses no greater than Schedule K line 16c.")

    additions = {"a": [], "d": []}
    reductions = {"a": [], "d": []}
    for key, caption in INCOME_LINES.items():
        if line[key] > ZERO:
            additions["a"].append((f"Schedule K line {key} - {caption}", line[key]))
        elif line[key] < ZERO:
            reductions["a"].append((f"Schedule K line {key} - {caption}", -line[key]))
    for key, caption in DEDUCTION_LINES.items():
        if line[key]:
            reductions["a"].append((f"Schedule K line {key} - {caption}", line[key]))
    if line["16c"] - related:
        reductions["a"].append(("Schedule K line 16c - Nondeductible expenses", line["16c"] - related))
    for key, caption in EXEMPT_LINES.items():
        if line[key]:
            additions["d"].append((f"Schedule K line {key} - {caption}", line[key]))
    if related:
        reductions["d"].append(("Expenses related to tax-exempt income (part of line 16c)", related))

    extra = q["other_adjustments"]
    if type(extra) is not list:
        raise refuse(FORM, 'Schedule M-2 line 3/5', f"{FORM} other adjustments must be a list.", 'Enter other adjustments as a list, or an empty list.')
    for item in extra:
        if type(item) is not dict or set(item) != ADJUSTMENT:
            raise refuse(FORM, 'Schedule M-2 line 3/5', f"{FORM} other adjustment needs: {', '.join(sorted(ADJUSTMENT))}.", 'Give each other adjustment exactly the listed fields.')
        if item["reviewed"] is not True:
            raise refuse(FORM, 'Schedule M-2 line 3/5', f"{FORM} other adjustment must be reviewed.", 'Review each other adjustment before the derivation uses it.')
        if item["column"] not in ("a", "d") or item["line"] not in ("3", "5"):
            raise refuse(FORM, 'Schedule M-2 line 3/5', f"{FORM} other adjustment goes in column a or d, on line 3 or 5.", 'Place each other adjustment in column a or d, on line 3 or 5.')
        text = item["description"]
        if type(text) is not str or not text.strip() or len(text) > 120:
            raise refuse(FORM, 'Schedule M-2 line 3/5', f"{FORM} other adjustment needs a description.", 'Describe each other adjustment in up to 120 characters.')
        amount = _amt(f"other adjustment {text!r}", item["amount"])
        if amount <= ZERO:
            raise refuse(FORM, 'Schedule M-2 line 3/5', f"{FORM} other adjustment {text!r} is entered as a positive amount.", 'Enter the adjustment as a positive number; the line sets its direction.')
        (additions if item["line"] == "3" else reductions)[item["column"]].append((text.strip(), amount))

    ordinary = line["1"]
    increases = max(ordinary, ZERO) + sum((a for _, a in additions["a"]), ZERO)
    decreases = max(-ordinary, ZERO) + sum((a for _, a in reductions["a"]), ZERO)
    net_negative = max(decreases - increases, ZERO)
    # AAA at year end before distributions, figured without the net negative adjustment.
    aaa_before = opening["a"] + increases - min(decreases, increases)
    distributions = line["16d"]
    aaa_dist = min(distributions, max(aaa_before, ZERO))
    oaa_before = opening["d"] + sum((a for _, a in additions["d"]), ZERO) - sum((a for _, a in reductions["d"]), ZERO)
    oaa_dist = min(distributions - aaa_dist, max(oaa_before, ZERO))

    columns = {
        "a": {"1": opening["a"], "2": max(ordinary, ZERO),
              "3": sum((a for _, a in additions["a"]), ZERO), "4": max(-ordinary, ZERO),
              "5": sum((a for _, a in reductions["a"]), ZERO), "7": aaa_dist},
        "b": {"1": ZERO, "2": ZERO, "3": ZERO, "4": ZERO, "5": ZERO, "7": ZERO},
        "c": {"1": ZERO, "2": ZERO, "3": ZERO, "4": ZERO, "5": ZERO, "7": ZERO},
        "d": {"1": opening["d"], "2": ZERO, "3": sum((a for _, a in additions["d"]), ZERO),
              "4": ZERO, "5": sum((a for _, a in reductions["d"]), ZERO), "7": oaa_dist},
    }
    lines = m2_roll_forward_all_columns({col: {k2: format(v, ".2f") for k2, v in vals.items()}
                                         for col, vals in columns.items()})
    if lines["a"]["8"] != aaa_before - aaa_dist - net_negative:
        raise AssertionError("Schedule M-2 column (a) line 8 does not follow the ordering rules.")
    return {
        "lines": lines,
        "statements": {
            "a3": additions["a"], "a5": reductions["a"], "d3": additions["d"], "d5": reductions["d"],
        },
        "net_negative_adjustment": net_negative,
        "aaa_before_distributions": aaa_before,
        "distributions_not_on_m2": distributions - aaa_dist - oaa_dist,
        "sources": ["i1120s--2025.pdf pp. 50-51, Schedule M-2 column (a) items 1-4, column (d), "
                    "Distributions (general rule) and the Schedule M-2 Worksheet example",
                    "f1120s--2025.pdf page 5, Schedule M-2 lines 1-8"],
    }
