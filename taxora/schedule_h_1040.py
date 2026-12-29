"""Schedule H (Form 1040) 2025, Household Employment Taxes, lines A-C and 1-27.

Sources (pinned, data/irs-2025-pdf-sha256.json):
- f1040sh--2025.pdf, sha256 d04de932bd7d960ba09b3a913cde9bf35c1deec34c5c9b51cdff8c0b1bfdf83a.
- i1040sh--2025.pdf, sha256 3e4b07dd0867386395ea6bd162e5c2cbc172cbd350dcee66d1eaf1ea05e67f7a.

The module follows the printed form and its instructions: screening lines A-C; Part I
lines 1-9 (12.4% social security, 2.9% Medicare, 0.9% Additional Medicare withholding);
Part II Section A lines 13-16 or Section B lines 17-24 (including Worksheet 1 for late
state contributions and Worksheet 2 for credit reduction states); and Part III lines
25-27. Amounts and yes/no answers that are not printed arithmetic (wage totals, state
experience rates, contributions, the Form 1040 filing answer) are reviewed caller inputs.

All amounts are exact Decimal cents rounded half-up. Invalid, negative, missing or
conflicting inputs are refused with a structured diagnostic. Review-only workpaper.
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from taxora.diagnostics import refuse
from taxora.money import money

FORM = "Schedule H (Form 1040)"
ZERO = Decimal("0.00")
CENT = Decimal("0.01")
SOCIAL_SECURITY = Decimal("0.124")
MEDICARE = Decimal("0.029")
ADDITIONAL_MEDICARE = Decimal("0.009")
FUTA_GROSS = Decimal("0.06")
FUTA_CREDIT = Decimal("0.054")
FUTA_NET = Decimal("0.006")
LATE_CREDIT = Decimal("0.90")

SOURCES = {
    "form": {
        "file": "f1040sh--2025.pdf",
        "sha256": "d04de932bd7d960ba09b3a913cde9bf35c1deec34c5c9b51cdff8c0b1bfdf83a",
        "url": "https://www.irs.gov/pub/irs-prior/f1040sh--2025.pdf",
    },
    "instructions": {
        "file": "i1040sh--2025.pdf",
        "sha256": "3e4b07dd0867386395ea6bd162e5c2cbc172cbd350dcee66d1eaf1ea05e67f7a",
        "url": "https://www.irs.gov/pub/irs-prior/i1040sh--2025.pdf",
    },
}

STATE_CODES = frozenset((
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "DC", "FL", "GA", "HI", "ID", "IL", "IN",
    "IA", "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH",
    "NJ", "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC", "SD", "TN", "TX", "UT",
    "VT", "VA", "WA", "WV", "WI", "WY", "PR", "VI",
))

# 2025 Instructions for Schedule H, Worksheet 2. Every listed state has a 0.000 rate
# except these two.
CREDIT_REDUCTION_RATES = {code: Decimal("0.000") for code in STATE_CODES}
CREDIT_REDUCTION_RATES["CA"] = Decimal("0.012")
CREDIT_REDUCTION_RATES["VI"] = Decimal("0.045")


def _refuse(line, message, fix):
    raise refuse(FORM, line, message, fix)


def _amount(value, line, label, *, required=False):
    if value is None or value == "":
        if required:
            _refuse(line, f"{label} is required.", f"Enter {label.lower()}.")
        return ZERO
    if isinstance(value, Decimal):
        if not value.is_finite():
            _refuse(line, f"{label} must be an amount.", f"Enter {label.lower()} as a number such as 1200.50.")
        value = str(value)
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        _refuse(line, f"{label} must be an amount.", f"Enter {label.lower()} as a number such as 1200.50.")
    try:
        result = money(value)
    except ValueError:
        _refuse(line, f"{label} must be an amount with at most two decimals.",
                f"Enter {label.lower()} as a number such as 1200.50.")
    if result < 0:
        _refuse(line, f"{label} cannot be negative.", f"Enter {label.lower()} as zero or a positive amount.")
    return result


def _yesno(value, line, label, *, required=False):
    if value is None or value == "":
        if required:
            _refuse(line, f"Answer {label}.", f"Choose Yes or No for {label}.")
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, int) and value in (0, 1):
        return bool(value)
    if isinstance(value, str):
        text = value.strip().lower()
        if text in ("yes", "y", "true", "1"):
            return True
        if text in ("no", "n", "false", "0"):
            return False
    _refuse(line, f"{label} must be Yes or No.", f"Answer Yes or No for {label}.")
    return None


def _fmt(value):
    return f"{value.quantize(CENT, rounding=ROUND_HALF_UP):.2f}"


def _round(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def _state_code(value, line, label):
    if not isinstance(value, str) or value.strip().upper() not in STATE_CODES:
        _refuse(line, f"{label} must be a two-letter state, DC, PR or VI code.",
                f"Use a code from the Schedule H state list, for example CA.")
    return value.strip().upper()


def _state_rows(rows, line):
    if rows is None or rows == [] or rows == ():
        _refuse(line, "Section B needs at least one state row.", "Enter each state's wages, rate and contributions.")
    if type(rows) not in (list, tuple):
        _refuse(line, "State rows must be a list.", "Give one row for each state and experience-rate period.")
    out = []
    allowed = {"state", "wages", "rate", "contributions", "period_from", "period_to"}
    for n, row in enumerate(rows, 1):
        if type(row) is not dict:
            _refuse(line, f"State row {n} must be a mapping.", "Give state, wages, rate and contributions.")
        unknown = sorted(set(row) - allowed)
        if unknown:
            _refuse(line, f"State row {n} has unknown field {unknown[0]!r}.",
                    "Use state, wages, rate, contributions and optional period_from/period_to.")
        state = _state_code(row.get("state"), line, f"State row {n} state")
        wages = _amount(row.get("wages"), line, f"State row {n} taxable wages", required=True)
        contributions = _amount(row.get("contributions"), line, f"State row {n} contributions", required=True)
        raw_rate = row.get("rate")
        if raw_rate is None or raw_rate == "" or isinstance(raw_rate, bool):
            _refuse(line, f"State row {n} rate is required.", "Enter the state experience rate as a decimal, for example 0.027.")
        try:
            rate = Decimal(str(raw_rate).strip())
        except (InvalidOperation, ArithmeticError):
            _refuse(line, f"State row {n} rate must be a decimal.", "Enter the rate as a decimal such as 0.027 for 2.7%.")
        if not rate.is_finite():
            _refuse(line, f"State row {n} rate must be a decimal.", "Enter the rate as a decimal such as 0.027 for 2.7%.")
        if rate < 0 or rate > 1:
            _refuse(line, f"State row {n} rate must be from 0 to 1.",
                    "Enter the experience rate as a decimal from 0 to 1, such as 0.054 for 5.4%.")
        e = _round(wages * FUTA_CREDIT)
        f = _round(wages * rate)
        g = max(ZERO, e - f)
        out.append({
            "state": state,
            "wages": _fmt(wages),
            "rate": str(rate),
            "e": _fmt(e),
            "f": _fmt(f),
            "g": _fmt(g),
            "h": _fmt(contributions),
            "period_from": row.get("period_from"),
            "period_to": row.get("period_to"),
        })
    return out


def _credit_reduction(rows, line):
    if rows is None:
        return ZERO, []
    if type(rows) not in (list, tuple):
        _refuse(line, "Credit-reduction rows must be a list.",
                "Give one row for each credit-reduction state, with state and futa_wages.")
    total = ZERO
    out = []
    for n, row in enumerate(rows, 1):
        if type(row) is not dict or set(row) != {"state", "futa_wages"}:
            _refuse(line, f"Credit-reduction row {n} needs only state and futa_wages.",
                    "Give the state code and the FUTA taxable wages for that state.")
        state = _state_code(row.get("state"), line, f"Credit-reduction row {n} state")
        wages = _amount(row.get("futa_wages"), line, f"Credit-reduction row {n} FUTA taxable wages", required=True)
        rate = CREDIT_REDUCTION_RATES[state]
        reduction = _round(wages * rate)
        total += reduction
        out.append({"state": state, "futa_wages": _fmt(wages), "rate": str(rate),
                    "credit_reduction": _fmt(reduction)})
    return total, out


def schedule_h(*, line_a=None, line_b=None, line_c=None, line1="0", line3="0", line5="0",
               line7="0", line9=None, line10=None, line11=None, line12=None, line13=None,
               line14="0", line15="0", state_rows=None, line20="0", late_contributions="0",
               credit_reduction_rows=None, line27_required_1040=None, reviewed=False,
               tax_year=2025):
    """Return 2025 Schedule H lines and routing as exact decimal strings.

    Screening answers ``line_a``, ``line_b``, ``line_c``, Part II questions ``line9`` to
    ``line12`` and ``line27_required_1040`` are Yes/No booleans (or "yes"/"no" strings).
    Part I lines are reviewed wage and withholding totals. Section A uses one state
    (``line13``-``line15``); Section B uses ``state_rows`` (state, wages, rate,
    contributions) and ``line20``. ``late_contributions`` is the total paid after the
    Form 1040 due date for Worksheet 1. ``credit_reduction_rows`` gives each credit
    reduction state's FUTA taxable wages for Worksheet 2.
    """
    if type(tax_year) is not int or tax_year != 2025:
        _refuse("Tax year", "Schedule H is built for 2025 from the pinned 2025 form and instructions.",
                "Use tax_year 2025.")
    if reviewed is not True:
        _refuse("Review", "Review the answers and amounts, then mark the workpaper reviewed.",
                "Set reviewed to true after checking the inputs.")

    a = _yesno(line_a, "Line A", "line A", required=True)
    raw_b = _yesno(line_b, "Line B", "line B", required=False)
    raw_c = _yesno(line_c, "Line C", "line C", required=False)
    lines = {str(n): ZERO for n in range(1, 27)}
    lines.update({"18g": ZERO, "18h": ZERO})
    section = None
    part_ii_reached = False
    stop_reason = None
    worksheet_1 = None
    worksheet_2 = None
    state_results = []
    line18g = line18h = line19 = line21 = line22 = line23 = line24 = ZERO
    b = c = None

    if a:
        # Line A Yes: skip B and C and go to line 1. Lines 1-8 use reviewed entries.
        if raw_b is not None:
            _refuse("Line B", "Line B is skipped when line A is Yes.", "Remove the line B answer.")
        if raw_c is not None:
            _refuse("Line C", "Line C is skipped when line A is Yes.", "Remove the line C answer.")
        active_part_i = True
        lines["1"] = _amount(line1, "Line 1", "Total cash wages subject to social security tax")
        lines["2"] = _round(lines["1"] * SOCIAL_SECURITY)
        lines["3"] = _amount(line3, "Line 3", "Total cash wages subject to Medicare tax")
        lines["4"] = _round(lines["3"] * MEDICARE)
        lines["5"] = _amount(line5, "Line 5", "Total cash wages subject to Additional Medicare Tax withholding")
        lines["6"] = _round(lines["5"] * ADDITIONAL_MEDICARE)
        lines["7"] = _amount(line7, "Line 7", "Federal income tax withheld")
        lines["8"] = lines["2"] + lines["4"] + lines["6"] + lines["7"]
    else:
        b = raw_b
        if b is None:
            _refuse("Line B", "Answer line B.", "Choose Yes or No for line B.")
        if b:
            # Line B Yes: skip C and go to line 7. Lines 1-6 stay zero.
            if raw_c is not None:
                _refuse("Line C", "Line C is skipped when line B is Yes.", "Remove the line C answer.")
            active_part_i = True
            lines["7"] = _amount(line7, "Line 7", "Federal income tax withheld")
            lines["8"] = lines["7"]
        else:
            c = raw_c
            if c is None:
                _refuse("Line C", "Answer line C.", "Choose Yes or No for line C.")
            if c:
                # Line C Yes: skip lines 1-9 and go to line 10.
                active_part_i = False
            else:
                # Line C No: stop; do not file.
                active_part_i = False
                stop_reason = "Line C is No: total cash wages were under $1,000 in every quarter, so Schedule H is not filed."

    if stop_reason is None and (a or b):
        line9 = _yesno(line9, "Line 9", "line 9", required=True)
        if not line9:
            # Stop after Part I. Line 8 goes to Schedule 2 (Form 1040), line 9.
            stop_reason = "Line 9 is No: report line 8 on Schedule 2 (Form 1040), line 9, or complete Part IV if no Form 1040 is filed."
        else:
            part_ii_reached = True
    elif stop_reason is None and c:
        # Line C Yes skips lines 1-9, including line 9.
        if line9 is not None:
            _refuse("Line 9", "Line 9 is skipped when line C is Yes.", "Remove the line 9 answer.")
        part_ii_reached = True
    elif a is False and b is False and c is False:
        if line9 is not None:
            _refuse("Line 9", "Line 9 is not completed when line C is No.", "Remove the line 9 answer.")

    if part_ii_reached:
        y10 = _yesno(line10, "Line 10", "line 10", required=True)
        y11 = _yesno(line11, "Line 11", "line 11", required=True)
        y12 = _yesno(line12, "Line 12", "line 12", required=True)
        section = "A" if (y10 and y11 and y12) else "B"

        if section == "A":
            if state_rows not in (None, [], ()):
                _refuse("Line 17", "Section A uses one state; remove the Section B state rows.",
                        "Use line 13-15 for Section A or answer No on line 10, 11 or 12 for Section B.")
            if credit_reduction_rows not in (None, [], ()):
                _refuse("Line 23", "Credit reduction is figured only in Section B Worksheet 2.",
                        "Use Section B for a credit reduction state.")
            late = _amount(late_contributions, "Line 23", "Late state contributions")
            if late != ZERO:
                _refuse("Line 23", "Worksheet 1 applies only to Section B.",
                        "Remove late contributions for Section A.")
            state = _state_code(line13, "Line 13", "State where unemployment contributions were paid")
            raw14 = line14
            if isinstance(raw14, str) and raw14.strip().lower() == "0% rate":
                line14_amount = ZERO
            else:
                line14_amount = _amount(raw14, "Line 14", "Contributions paid to the state unemployment fund")
            lines["13"] = state
            lines["14"] = line14_amount
            lines["15"] = _amount(line15, "Line 15", "Total cash wages subject to FUTA tax")
            lines["16"] = _round(lines["15"] * FUTA_NET)
            lines["17"] = ZERO
            lines["20"] = ZERO
            lines["21"] = ZERO
            lines["22"] = ZERO
            lines["23"] = ZERO
            lines["24"] = ZERO
            futa_tax = lines["16"]
        else:
            # Section B: checked because at least one of lines 10-12 is No.
            if line13 not in (None, "") or _amount(line14, "Line 14", "Contributions paid to the state unemployment fund") != ZERO \
                    or _amount(line15, "Line 15", "Total cash wages subject to FUTA tax") != ZERO:
                _refuse("Line 13-15", "Section A lines 13-15 are not used when Section B applies.",
                        "Remove the Section A entries and use the line 17 state rows and line 20.")
            late = _amount(late_contributions, "Line 23", "Late state contributions")
            state_results = _state_rows(state_rows, "Line 17")
            lines["13"] = ZERO
            lines["14"] = ZERO
            lines["15"] = ZERO
            lines["16"] = ZERO
            lines["17"] = state_results
            line18g = sum((Decimal(r["g"]) for r in state_results), ZERO)
            line18h = sum((Decimal(r["h"]) for r in state_results), ZERO)
            lines["18g"] = line18g
            lines["18h"] = line18h
            line19 = line18g + line18h
            lines["19"] = line19
            lines["20"] = _amount(line20, "Line 20", "Total cash wages subject to FUTA tax", required=True)
            line21 = _round(lines["20"] * FUTA_GROSS)
            line22 = _round(lines["20"] * FUTA_CREDIT)
            lines["21"] = line21
            lines["22"] = line22
            base = min(line19, line22)
            if late > ZERO:
                w1_line3 = max(ZERO, line22 - line19)
                w1_line5 = min(w1_line3, late)
                w1_line6 = _round(w1_line5 * LATE_CREDIT)
                w1_line7 = line19 + w1_line6
                base = min(line22, w1_line7)
                worksheet_1 = {
                    "line1": _fmt(line22), "line2": _fmt(line19), "line3": _fmt(w1_line3),
                    "line4": _fmt(late), "line5": _fmt(w1_line5), "line6": _fmt(w1_line6),
                    "line7": _fmt(w1_line7), "line8": _fmt(base),
                }
            reduction, reduction_rows = _credit_reduction(credit_reduction_rows, "Line 23")
            if credit_reduction_rows not in (None, [], ()):
                w2_line1 = base
                w2_line5 = max(ZERO, w2_line1 - reduction)
                worksheet_2 = {"line1": _fmt(w2_line1), "line2": _fmt(lines["20"]),
                               "line4": _fmt(reduction), "line5": _fmt(w2_line5),
                               "rows": reduction_rows}
                base = w2_line5
            line23 = max(ZERO, base)
            line24 = line21 - line23
            lines["23"] = line23
            lines["24"] = line24
            futa_tax = line24
    else:
        futa_tax = ZERO

    line25 = ZERO if c else lines["8"]
    lines["25"] = line25
    lines["26"] = futa_tax + line25

    required_1040 = _yesno(line27_required_1040, "Line 27", "line 27", required=False)
    schedule2_line9 = None
    part_iv_required = None
    if required_1040 is True:
        schedule2_line9 = lines["26"]
        part_iv_required = False
    elif required_1040 is False:
        part_iv_required = lines["26"] > ZERO
        schedule2_line9 = None
    elif lines["26"] > ZERO:
        _refuse("Line 27", "Answer whether you must file Form 1040.", "Choose Yes or No for line 27.")

    out = {
        "form": FORM,
        "tax_year": 2025,
        "line_a": a,
        "line_b": b,
        "line_c": c,
        "section": section,
        "stop": stop_reason is not None,
        "stop_reason": stop_reason,
        "lines": {key: (_fmt(value) if isinstance(value, Decimal) else value) for key, value in lines.items()},
        "line8": _fmt(lines["8"]),
        "line16": _fmt(lines["16"]),
        "line18g": _fmt(lines["18g"]),
        "line18h": _fmt(lines["18h"]),
        "line19": _fmt(line19),
        "line22": _fmt(line22),
        "line23": _fmt(line23),
        "line24": _fmt(line24),
        "line25": _fmt(lines["25"]),
        "line26": _fmt(lines["26"]),
        "futa_tax": _fmt(futa_tax),
        "state_rows": state_results,
        "worksheet_1": worksheet_1,
        "worksheet_2": worksheet_2,
        "schedule2_line9": None if schedule2_line9 is None else _fmt(schedule2_line9),
        "part_iv_required": part_iv_required,
        "sources": SOURCES,
    }
    return out
