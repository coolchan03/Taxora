"""Bounded Mississippi 2025 resident individual income-tax preparation.

Sources, locally inspected 2025 MDoR documents:
* Form 80-105-25, Rev. 09/25, `80105258.pdf`, SHA-256
  `57fa91016bf72d1ad734b83528985d8ea0a85501e4a0dbf1f44db83c6827d4fa`.
* Form 80-100-25 resident/nonresident instructions, Rev. 12/25,
  `80100251.pdf`, SHA-256
  `f0d2eb70d26f0934db9a7d7dbceb21ee519d038061210f703c084cfcc85f85824`.

This module calculates the resident exemption/deduction/tax/payment lines from
reviewed upstream line 13 AGI, and the page 2 income lines 38-49 and adjustment
lines 50-66 from reviewed per-taxpayer source amounts. Line 21 (consumer use tax) and line 22
(catastrophe savings tax) are carried in only from the reviewed results of
`state_ms_use_catastrophe`. 80-107 withholding and 80-108 Parts I and II are optional workpapers.
Line 19 and automatic penalty calculations remain unsupported. Lines 18 and 26 (Form 80-160 and 80-161) are UNVERIFIED computations in
`taxora.state_ms_individual_credits`, refused unless `allow_unverified_credits=True`. Nonresident/part-year returns, other credits, and interest or penalties fail closed. It does not authorize filing.
"""
from decimal import Decimal, ROUND_HALF_UP, localcontext
from taxora.release_scope import require_state_package
from taxora.state_ms_use_catastrophe import validate_line_result
from taxora.state_ms_individual_credits import (
    MSCreditRefused, other_state_credit_2025, pass_through_credit_2025,
)

FORM_SHA256 = "57fa91016bf72d1ad734b83528985d8ea0a85501e4a0dbf1f44db83c6827d4fa"
INSTRUCTIONS_SHA256 = "f0d2eb70d26f0934dba9d7dbceb21ee519d038061210f703c084cfcc85f85824"
SOURCES = {
    "form": "references/state-local/US-MS/2025/80105258.pdf",
    "form_sha256": FORM_SHA256,
    "instructions": "references/state-local/US-MS/2025/80100251.pdf",
    "instructions_sha256": INSTRUCTIONS_SHA256,
}
FORM = "80-105"
YEAR = 2025
CENT = Decimal("0.01")
ZERO = Decimal("0")
ADDITIONAL_EXEMPTION = Decimal("1500")
STATUS = {
    "married_joint": {"exemption": Decimal("12000"), "standard_deduction": Decimal("4600")},
    "married_combined": {"exemption": Decimal("12000"), "standard_deduction": Decimal("4600")},
    "married_separate": {"exemption": Decimal("6000"), "standard_deduction": Decimal("2300")},
    "head_of_family": {"exemption": Decimal("8000"), "standard_deduction": Decimal("3400")},
    "single": {"exemption": Decimal("6000"), "standard_deduction": Decimal("2300")},
    "spouse_died": {"exemption": Decimal("12000"), "standard_deduction": Decimal("4600")},
}


class MSRefused(ValueError):
    """Unsupported or invalid Mississippi return facts."""


def _money(value, label, *, signed=False):
    if not isinstance(value, Decimal):
        raise MSRefused(f"{label} must be an exact Decimal amount.")
    if not value.is_finite() or (not signed and value < ZERO):
        raise MSRefused(f"{label} has an invalid sign or value.")
    try:
        return value.quantize(CENT, rounding=ROUND_HALF_UP)
    except Exception as exc:
        raise MSRefused(f"{label} is outside supported exact-money bounds.") from exc


def _whole(value):
    return value.quantize(Decimal("1"), rounding=ROUND_HALF_UP)


def individual_status(tax_year: int) -> dict:
    require_state_package("MS")
    return {
        "jurisdiction": "MS", "kind": "individual", "form": FORM,
        "tax_year": tax_year, "status": "partial_workpaper" if tax_year == YEAR else "unverified",
        "computable": False,
        "diagnostics": ["A bounded resident line computation exists; income source schedules and full return composition are incomplete."],
        "sources": dict(SOURCES), "return_complete": False,
    }


def corporate_status(tax_year: int) -> dict:
    require_state_package("MS")
    return {
        "jurisdiction": "MS", "kind": "corporate", "form": "83-105",
        "tax_year": tax_year, "status": "partial" if tax_year == YEAR else "unverified",
        "computable": False,
        "diagnostics": ["Mississippi corporate income/franchise return composition is incomplete."],
        "return_complete": False,
    }


def individual_income_tax(tax_year: int, taxable_income, pins=None) -> dict:
    """Tax Schedule of Tax Computation: 0% through $10,000, then 4.4%.

    Accepts either a single signed taxable amount or joint/combined taxpayer
    and spouse amounts. Each column has its own $10,000 at 0%; a loss in one
    column first offsets the other; other filing statuses support only a nonnegative taxpayer
    column. Returns whole-dollar tax as printed.
    """
    require_state_package("MS")
    if tax_year != YEAR:
        raise MSRefused("Only the pinned 2025 Mississippi individual rate schedule is supported.")
    package = pins
    if package is not None:
        if (type(package) is not dict or package.get("tax_year") != YEAR
                or package.get("form_sha256") != FORM_SHA256
                or package.get("instructions_sha256") != INSTRUCTIONS_SHA256):
            raise MSRefused("Mississippi source package does not match pinned 2025 documents.")
    if isinstance(taxable_income, dict):
        if set(taxable_income) - {"filing_status", "taxpayer", "spouse"} or "filing_status" not in taxable_income or "taxpayer" not in taxable_income:
            raise MSRefused("Taxable-income object requires filing_status and taxpayer, with optional spouse.")
        filing_status = taxable_income["filing_status"]
        if filing_status not in STATUS:
            raise MSRefused("Unsupported Mississippi filing status.")
        taxpayer = _money(taxable_income["taxpayer"], "Taxpayer taxable income", signed=True)
        spouse = _money(taxable_income.get("spouse", ZERO), "Spouse taxable income", signed=True)
        if filing_status not in {"married_joint", "married_combined", "spouse_died"} and spouse != ZERO:
            raise MSRefused("A spouse taxable-income column is supported only for joint/combined filing.")
        taxable = taxpayer + spouse if filing_status in {"married_joint", "married_combined", "spouse_died"} else taxpayer
        taxable = max(taxable, ZERO)
        untaxed = Decimal("20000") if min(taxpayer, spouse) >= 10000 else Decimal("10000") + min(max(ZERO, min(taxpayer, spouse)), Decimal("10000"))
    else:
        taxable = max(_money(taxable_income, "Mississippi taxable income", signed=True), ZERO)
        filing_status, untaxed = None, Decimal("10000")
    with localcontext() as ctx:
        ctx.prec = 28
        amount_above_threshold = max(taxable - untaxed, ZERO)
        tax = _whole(amount_above_threshold * Decimal("0.044"))
    return {"form": FORM, "tax_year": YEAR, "taxable_income": taxable,
            "tax": int(tax), "filing_status": filing_status, "sources": dict(SOURCES),
            "can_file": False}


INCOME_LINES = tuple(str(n) for n in range(38, 49))
ADJUSTMENT_LINES = tuple(str(n) for n in range(50, 65))
SIGNED_INCOME = {"39", "40", "41", "42", "48"}
MACS_JOINT_CAP = Decimal("20000")
MACS_OTHER_CAP = Decimal("10000")
GUARD_PAY_CAP = Decimal("15000")
JOINT_STATUSES = {"married_joint", "married_combined", "spouse_died"}


def _column(value, label, *, signed=False):
    """Read one line as a single taxpayer column or a {taxpayer, spouse} pair."""
    if isinstance(value, dict):
        if set(value) != {"taxpayer", "spouse"}:
            raise MSRefused(f"{label} must have exactly taxpayer and spouse columns.")
        return (_money(value["taxpayer"], label + " taxpayer", signed=signed),
                _money(value["spouse"], label + " spouse", signed=signed))
    return _money(value, label, signed=signed), ZERO


# 2025 DOR revisions 80-107-25-8-1-000 and 80-108-25-8-1-000.
# Reviewed worksheet inputs only. Neither PDF is byte-pinned by this change.
def _ms107(rows):
    if not isinstance(rows, list) or not rows:
        raise MSRefused("80-107 requires statement rows, including zero withholding.")
    seen = set()
    total = ZERO
    for row in rows:
        if (type(row) is not dict or set(row) != {"statement_id", "tax_year", "kind",
                "ms_withholding", "reviewed"} or row["tax_year"] != YEAR
                or row["reviewed"] is not True or row["kind"] not in ("W-2", "1099", "W-2G")):
            raise MSRefused("Expected a reviewed 2025 Form 80-107 statement.")
        key = row["statement_id"]
        if type(key) is not str or not key.strip() or key.strip() in seen:
            raise MSRefused("Missing or duplicate 80-107 statement identifier.")
        seen.add(key.strip())
        total += _money(row["ms_withholding"], "80-107 Mississippi withholding only")
    return total


def _ms108(values, fields):
    if (type(values) is not dict or set(values) != set(fields) | {"tax_year", "reviewed"}
            or values["reviewed"] is not True or values["tax_year"] != YEAR):
        raise MSRefused("Supply exactly the reviewed 2025 Form 80-108 inputs.")
    return {k: _money(values[k], "80-108 line " + k) for k in fields}


def _ms108_itemized(values):
    # Whole-dollar worksheet. Require explicit election via itemized_108.
    a = _ms108(values, ("1", "2a", "3a", "3b", "4", "5", "6", "7a", "7b"))
    if any(v != _whole(v) for v in a.values()):
        raise MSRefused("Enter reviewed whole-dollar 80-108 Schedule A lines.")
    from taxora.state_ms_form80_105 import itemized_deductions
    labels = ("federal_agi", "medical", "taxes", "state_income_tax", "interest",
              "gifts", "casualty", "other", "gaming")
    try:
        return itemized_deductions(dict(zip(labels, a.values())), separate=False)
    except ValueError as exc:
        raise MSRefused(str(exc)) from exc


def resident_income_schedules_2025(*, filing_status, income=None, adjustments=None,
                                   catastrophe_savings_limit=None, pins=None, schedule_b_108=None):
    """Form 80-105 page 2 (2025): income lines 38-49, adjustments 50-65 and AGI 66.

    Every income line 38-48 must be supplied (or zero); lines 39-42 and 48 accept
    losses, all other income lines and all adjustments are non-negative. Column B
    is allowed only for married-joint, married-combined or spouse-died filing.
    Line 55 is limited to $15,000 per taxpayer column; line 57 to $20,000 on a
    joint/combined return and $10,000 otherwise; line 60 requires and is capped by
    the reviewed catastrophe-savings limit (Form 80-100 instructions, pp. 12-13).
    Line 65 = lines 50-64; line 66 = line 49 - line 65 for each column, and the
    combined line 66 is the total of columns A and B.
    """
    require_state_package("MS")
    if pins is not None:
        if (type(pins) is not dict or pins.get("tax_year") != YEAR
                or pins.get("form_sha256") != FORM_SHA256
                or pins.get("instructions_sha256") != INSTRUCTIONS_SHA256):
            raise MSRefused("Mississippi source package does not match pinned 2025 documents.")
    if filing_status not in STATUS:
        raise MSRefused("Unsupported Mississippi filing status.")
    income = {} if income is None else income
    adjustments = {} if adjustments is None else adjustments
    if type(income) is not dict or type(adjustments) is not dict:
        raise MSRefused("Income and adjustment lines must be keyed by printed line number.")
    if set(income) - set(INCOME_LINES):
        raise MSRefused("Unknown Mississippi income line: " + ", ".join(sorted(set(income) - set(INCOME_LINES))))
    if set(adjustments) - set(ADJUSTMENT_LINES):
        raise MSRefused("Unknown Mississippi adjustment line: " + ", ".join(sorted(set(adjustments) - set(ADJUSTMENT_LINES))))
    joint = filing_status in JOINT_STATUSES
    transfers = {}
    if schedule_b_108 is not None:
        people = ("taxpayer", "spouse") if joint else ("taxpayer",)
        if type(schedule_b_108) is not dict or set(schedule_b_108) != set(people):
            raise MSRefused("80-108 Schedule B needs each applicable taxpayer column.")
        income = dict(income)
        for person in people:
            b = _ms108(schedule_b_108[person], ("1", "2", "4", "5"))
            if b["2"] > b["1"] or b["5"] > b["4"]:
                raise MSRefused("80-108 exclusion exceeds corresponding income.")
            b["3"], b["6"] = b["1"] - b["2"], b["4"] - b["5"]
            transfers[person] = b
        for dest, src in (("43", "3"), ("44", "6")):
            pair = tuple(transfers.get(p, {}).get(src, ZERO) for p in ("taxpayer", "spouse"))
            if dest in income and _column(income[dest], dest) != pair:
                raise MSRefused("80-108 transfer mismatch at 80-105 line " + dest)
            income[dest] = dict(zip(("taxpayer", "spouse"), pair))
    inc_a, inc_b = {}, {}
    for line in INCOME_LINES:
        value = income.get(line, ZERO)
        a, b = _column(value, f"line {line}", signed=line in SIGNED_INCOME)
        if not joint and b != ZERO:
            raise MSRefused("A spouse income column is allowed only on a joint, combined or spouse-died return.")
        inc_a[line], inc_b[line] = a, b
    line49_a = sum(inc_a.values(), ZERO)
    line49_b = sum(inc_b.values(), ZERO)
    adj_a, adj_b = {}, {}
    for line in ADJUSTMENT_LINES:
        value = adjustments.get(line, ZERO)
        a, b = _column(value, f"line {line}")
        if not joint and b != ZERO:
            raise MSRefused("A spouse adjustment column is allowed only on a joint, combined or spouse-died return.")
        adj_a[line], adj_b[line] = a, b
    # Line 55 National Guard/Reserve pay: lesser of pay or $15,000 per taxpayer.
    adj_a["55"], adj_b["55"] = min(adj_a["55"], GUARD_PAY_CAP), min(adj_b["55"], GUARD_PAY_CAP)
    # Line 57 MACS: annual cap is per return ($20,000 joint/combined, $10,000 other).
    cap57 = MACS_JOINT_CAP if joint else MACS_OTHER_CAP
    total57 = adj_a["57"] + adj_b["57"]
    if total57 > cap57:
        if adj_a["57"] and adj_b["57"]:
            raise MSRefused("Combined MACS contributions exceed the annual cap; split the deductible amount before entry.")
        if adj_b["57"]:
            adj_b["57"] = cap57
        else:
            adj_a["57"] = cap57
    # Line 60 catastrophe savings: no limit is guessed; a reviewed limit is required.
    if adj_a["60"] or adj_b["60"]:
        if catastrophe_savings_limit is None:
            raise MSRefused("Catastrophe savings deduction on line 60 requires the reviewed contribution limit.")
        limit = _money(catastrophe_savings_limit, "Catastrophe savings limit")
        total60 = adj_a["60"] + adj_b["60"]
        if total60 > limit:
            if adj_a["60"] and adj_b["60"]:
                raise MSRefused("Combined catastrophe savings contributions exceed the reviewed limit; split the deductible amount before entry.")
            if adj_b["60"]:
                adj_b["60"] = limit
            else:
                adj_a["60"] = limit
    line65_a = sum(adj_a.values(), ZERO)
    line65_b = sum(adj_b.values(), ZERO)
    line66_a = line49_a - line65_a
    line66_b = line49_b - line65_b
    lines = {}
    for line in INCOME_LINES:
        lines[line + "A"], lines[line + "B"] = f"{inc_a[line]:.2f}", f"{inc_b[line]:.2f}"
    lines["49A"], lines["49B"] = f"{line49_a:.2f}", f"{line49_b:.2f}"
    for line in ADJUSTMENT_LINES:
        lines[line + "A"], lines[line + "B"] = f"{adj_a[line]:.2f}", f"{adj_b[line]:.2f}"
    lines["65A"], lines["65B"] = f"{line65_a:.2f}", f"{line65_b:.2f}"
    lines["66A"], lines["66B"] = f"{line66_a:.2f}", f"{line66_b:.2f}"
    return {
        "form": FORM, "tax_year": YEAR, "filing_status": filing_status, "lines": lines,
        "line49_total": f"{line49_a + line49_b:.2f}", "line65_total": f"{line65_a + line65_b:.2f}",
        "schedule_b_108": {p: {k: f"{v:.2f}" for k,v in b.items()} for p,b in transfers.items()},
        "line66_total": f"{line66_a + line66_b:.2f}",
        "sources": dict(SOURCES), "can_file": False,
    }


def prepare_resident_2025(*, filing_status, adjusted_gross_income=None, dependents,
                          taxpayer_age65_or_blind=0, spouse_age65_or_blind=0,
                          withholding=None, estimated_payments=ZERO, statements_107=None, itemized_108=None,
                          applied_next_year=ZERO, contributions_108=ZERO, amendment=None,
                          extension_payment=ZERO, income_schedules=None, pins=None,
                          consumer_use_tax=None, catastrophe_savings_tax=None,
                          other_states=None, pass_through_entities=None,
                          allow_unverified_credits=False):
    """Compute supported 80-105 resident lines; require unsupported items absent/zero.

    `adjusted_gross_income` is line 13. Pass either the reviewed amount or the
    result of `resident_income_schedules_2025` (which computes page 2 lines
    38-66); if both are given they must agree. The bounded composition computes
    form lines 10-17, 19-29, 31-35 and 37. Line 14 defaults to the
    standard deduction unless itemized_108 is supplied. `consumer_use_tax` and `catastrophe_savings_tax`
    are optional results of `consumer_use_tax_2025` and `catastrophe_savings_tax_2025`
    and are added into line 23; any other value is refused.
    """
    require_state_package("MS")
    if filing_status not in STATUS:
        raise MSRefused("Unsupported Mississippi filing status.")
    if pins is not None and (type(pins) is not dict or pins.get("tax_year") != YEAR
                             or pins.get("form_sha256") != FORM_SHA256
                             or pins.get("instructions_sha256") != INSTRUCTIONS_SHA256):
        raise MSRefused("Mississippi source package does not match pinned 2025 documents.")
    if filing_status in {"married_combined", "married_separate"}:
        raise MSRefused("Combined or separate spouse exemptions and deduction allocations need reviewed person-level inputs.")
    schedule_lines = None
    if income_schedules is not None:
        if type(income_schedules) is not dict or income_schedules.get("filing_status") != filing_status:
            raise MSRefused("Income schedules must match the return filing status.")
        if (income_schedules.get("tax_year") != YEAR or income_schedules.get("form") != FORM
                or type(income_schedules.get("lines")) is not dict or "line66_total" not in income_schedules):
            raise MSRefused("Income schedules must be the result of resident_income_schedules_2025.")
        try:
            from_schedules = _money(Decimal(str(income_schedules["line66_total"])), "Form 80-105 line 66", signed=True)
        except Exception as exc:
            raise MSRefused("Income schedule line 66 is not a valid amount.") from exc
        expected = {n + p for n in INCOME_LINES + ADJUSTMENT_LINES + ("49","65","66") for p in "AB"}
        if set(income_schedules["lines"]) != expected:
            raise MSRefused("80-105 page 2 must contain only the expected income and adjustment lines.")
        try:
            page = {k: _money(Decimal(str(v)), k, signed=True) for k,v in income_schedules["lines"].items()}
        except Exception as exc:
            raise MSRefused("Invalid amount on 80-105 page 2.") from exc
        for p in "AB":
            if (sum(page[n+p] for n in INCOME_LINES) != page["49"+p]
                    or sum(page[n+p] for n in ADJUSTMENT_LINES) != page["65"+p]
                    or page["49"+p] - page["65"+p] != page["66"+p]):
                raise MSRefused("80-105 page 2 subtotals do not reconcile.")
        if page["66A"] + page["66B"] != from_schedules:
            raise MSRefused("80-105 line 66 does not reconcile.")
        if adjusted_gross_income is not None:
            stated = _money(adjusted_gross_income, "Form 80-105 line 13", signed=True)
            if stated != from_schedules:
                raise MSRefused("Form 80-105 line 13 must equal page 2 line 66 when income schedules are supplied.")
        agi = from_schedules
        schedule_lines = {k: f"{v:.2f}" for k,v in page.items()}
    elif adjusted_gross_income is not None:
        agi = _money(adjusted_gross_income, "Form 80-105 line 13", signed=True)
    else:
        raise MSRefused("Form 80-105 line 13 or income schedules are required.")
    if type(dependents) is not int or not 0 <= dependents <= 100:
        raise MSRefused("Dependent count must be an explicit whole number from 0 through 100.")
    if filing_status == "head_of_family" and dependents < 1:
        raise MSRefused("Head of family requires a qualifying dependent in the household.")
    for value, label in ((taxpayer_age65_or_blind, "Taxpayer age/blindness count"),
                         (spouse_age65_or_blind, "Spouse age/blindness count")):
        if type(value) is not int or value not in (0, 1, 2):
            raise MSRefused(f"{label} must count explicitly reviewed age/blindness boxes (0-2).")
    if filing_status in {"single", "head_of_family"} and spouse_age65_or_blind:
        raise MSRefused("Spouse age/blindness exemption is not valid for this filing status.")
    use_tax = validate_line_result(consumer_use_tax, "21") if consumer_use_tax is not None else ZERO
    catastrophe_tax = validate_line_result(catastrophe_savings_tax, "22") if catastrophe_savings_tax is not None else ZERO
    withheld = ZERO if withholding is None else _money(withholding, "Mississippi withholding")
    if statements_107 is not None:
        detail = _ms107(statements_107)
        if withholding is not None and detail != withheld:
            raise MSRefused("80-107 withholding does not reconcile to line 24.")
        withheld = detail
    estimates = _money(estimated_payments, "Estimated payments")
    extension = _money(extension_payment, "Extension payment")
    exemption = STATUS[filing_status]["exemption"]
    itemized = _ms108_itemized(itemized_108) if itemized_108 is not None else None
    deduction = itemized["8"] if itemized else STATUS[filing_status]["standard_deduction"]
    exemption_count = dependents + taxpayer_age65_or_blind + spouse_age65_or_blind
    additional = Decimal(exemption_count) * ADDITIONAL_EXEMPTION
    line12 = exemption + additional
    taxable = max(agi - deduction - line12, ZERO)
    tax_result = individual_income_tax(YEAR, {"filing_status": filing_status, "taxpayer": taxable})
    line17 = Decimal(tax_result["tax"])
    # Lines 18 and 26 are UNVERIFIED computations (Form 80-160 / 80-161 2025 not pinned). Each is refused
    # unless allow_unverified_credits=True; with no input supplied the lines stay at zero as before.
    unverified_lines = []
    credit18 = ZERO
    credit26 = ZERO
    if other_states is not None:
        if type(other_states) is not dict or set(other_states) != {"reviewed", "states"}:
            raise MSCreditRefused("other_states must be {'reviewed': True, 'states': [...]}.")
        credit18 = _money(Decimal(other_state_credit_2025(
            ms_tax_due=line17, states=other_states["states"], reviewed=other_states["reviewed"],
            allow_unverified=allow_unverified_credits)["credit"]), "Form 80-105 line 18")
        unverified_lines.append("18")
    if pass_through_entities is not None:
        if type(pass_through_entities) is not dict or set(pass_through_entities) != {"reviewed", "entities"}:
            raise MSCreditRefused("pass_through_entities must be {'reviewed': True, 'entities': [...]}.")
        credit26 = _money(Decimal(pass_through_credit_2025(
            entities=pass_through_entities["entities"], reviewed=pass_through_entities["reviewed"],
            allow_unverified=allow_unverified_credits)["credit"]), "Form 80-105 line 26")
        unverified_lines.append("26")
    line20 = line17 - credit18
    original_paid = original_refund = ZERO
    if amendment is not None:
        if (type(amendment) is not dict or set(amendment) != {"paid", "refunded_or_carried", "reviewed", "tax_year"}
                or amendment["reviewed"] is not True or amendment["tax_year"] != YEAR):
            raise MSRefused("Supply both reviewed original return amounts for 2025.")
        original_paid = _money(amendment["paid"], "80-105 line 25 original payment")
        original_refund = _money(amendment["refunded_or_carried"], "80-105 line 27")
    line25 = estimates + extension + original_paid
    payments = withheld + line25 + credit26 - original_refund
    use_tax_total = _money(use_tax, "Form 80-105 line 21")
    catastrophe_total = _money(catastrophe_tax, "Form 80-105 line 22")
    total_due = line20 + use_tax_total + catastrophe_total
    overpayment = max(payments - total_due, ZERO)
    balance = max(total_due - payments, ZERO)
    applied = _money(applied_next_year, "80-105 line 32")
    gifts = _money(contributions_108, "80-108 Part III reviewed total")
    if applied != _whole(applied) or gifts != _whole(gifts) or applied + gifts > overpayment:
        raise MSRefused("Use whole-dollar refund elections within the available overpayment.")
    lines = {
        "9": exemption_count,
        "10": additional, "11": exemption, "12": line12, "13": agi,
        "14": deduction, "15": line12, "16": taxable, "17": line17,
        "18": credit18, "19": ZERO, "20": line20,
        "21": use_tax_total, "22": catastrophe_total, "23": total_due,
        "24": withheld, "25": line25, "26": credit26,
        "27": original_refund, "28": payments, "29": overpayment,
        "30": ZERO, "31": overpayment, "32": applied,
        "33": gifts, "34": overpayment - applied - gifts, "35": balance, "36": ZERO,
        "37": balance,
    }
    out_lines = {k: (v if k == "9" else f"{v:.2f}") for k, v in lines.items()}
    if schedule_lines is not None:
        out_lines.update({k: str(v) for k, v in schedule_lines.items()})
        out_lines["13"] = f"{agi:.2f}"
    return {
        "form": FORM, "tax_year": YEAR, "filing_status": filing_status,
        "lines": out_lines,
        "schedule_a_108": {k: f"{v:.2f}" for k,v in (itemized or {}).items()},
        "amended": amendment is not None,
        "statement_count_107": None if statements_107 is None else len(statements_107),
        "income_schedules": income_schedules if schedule_lines is not None else None,
        "reviewed_line13_adjusted_gross_income": f"{agi:.2f}",
        "sources": dict(SOURCES), "unverified_lines": unverified_lines,
        "verification_status": "unverified" if unverified_lines else "not_applicable",
        "diagnostics": [
            "Income lines 38-49 and adjustments 50-65 are computed when resident_income_schedules_2025 is supplied; source Form 80-107/80-108 detail remains independently reviewed.",
            "80-107/108 are unpinned workpapers. Attach and review federal Schedule A and applicable Form 4684 for itemization.",
            "Credits other than lines 18 and 26 (Form 80-401 line 19), nonresident/part-year, interest and penalties, and filing are unsupported.",
        ] + ([
            "UNVERIFIED: lines " + " and ".join(unverified_lines) + " are computed from the unpinned 2025 Form 80-160/80-161 "
            "line structure; they must be checked against the official 2025 form before reliance."
        ] if unverified_lines else []), "can_finalize": False, "can_file": False, "can_efile": False,
    }


def corporate_income_franchise_tax(tax_year: int, base, pins=None) -> dict:
    require_state_package("MS")
    raise MSRefused("Mississippi corporate return computation is not integrated; use the separate 83-105 prototype only for review.")
