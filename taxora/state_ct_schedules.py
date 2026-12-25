"""Connecticut 2025 schedules shared by Forms CT-1040 and CT-1040NR/PY.

Sources (pinned in data/ct-2025-sources-sha256.json): both returns with their instructions, Schedules CT-EITC, CT-IT Credit, CT-SI and
CT-1040AW. Line numbers of Schedule 1 and later are two higher on CT-1040NR/PY; `shift` is 0 or 2.
  Social Security adjustment = all taxable benefits when AGI is under $75,000 (single, separate) or $100,000 (others); otherwise
  taxable benefits less 25% of the smaller of federal worksheet lines 1 and 9.
  Pension and annuity subtraction = (75% of IRA distributions + 100% of pensions) x the phase-out decimal for AGI.
  Credit for tax paid elsewhere = the smaller of tax paid and (income there / Connecticut AGI, four places, at most 1.0000) x tax.
  CT-EITC = 40% of the federal credit, times separate over joint AGI when filing separately here only, plus $250 with a qualifying child.
  CT-IT Credit line 10 = the credits applied, at most the tax. Late payment = 10% penalty and 1% interest a month on the tax due.
Refused: a surviving spouse with AGI of $75,000 or more in the pension worksheet (the table names no column), more than two
jurisdictions, credits applied above the tax.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, count, detail, form_lines, nonneg, whole
from taxora.entry_state_tables import Box, record, rows
from taxora.release_scope import require_state_package
from .diagnostics import refuse

_ADD = ("Other states' bond interest", "Other states' exempt-interest dividends", "Lump-sum distributions", "Fiduciary adjustment, positive",
        "Loss on Connecticut bonds", "Bonus depreciation", "80% of Section 179 deduction", "Other")
_SUB = ("U.S. obligation interest", "Exempt dividends from U.S. obligations", "Social Security adjustment, if not computed",
        "State income tax refunds", "Railroad retirement", "Military retirement pay", "50% of teachers' retirement",
        "Fiduciary adjustment, negative", "Gain on Connecticut bonds", "CHET contributions", "25% of earlier bonus depreciation",
        "Pension and IRA income, if not computed", "Cannabis business expenses", "ABLE contributions", "Other")


def _numbers(first, letters_at, count_letters, last):
    out = []
    for n in range(first, last + 1):
        out.append(str(n))
        if n == letters_at:
            out += [f"{n}{c}" for c in "abcd"[:count_letters]]
    return tuple(out)


ADD_LINES = {0: _numbers(31, 36, 1, 37), 2: _numbers(33, 38, 1, 39)}
SUB_LINES = {0: _numbers(39, 48, 4, 49), 2: _numbers(41, 50, 4, 51)}
TABLES = {s: {"additions": form_lines("; ".join(f"{n} {t}" for n, t in zip(ADD_LINES[s], _ADD))),
              "subtractions": form_lines("; ".join(f"{n} {t}" for n, t in zip(SUB_LINES[s], _SUB)))} for s in (0, 2)}
SOCIAL_SECURITY = record(("taxable", "Taxable Social Security (1040 line 6b)"), ("benefits", "Federal worksheet line 1"),
                         ("line_9", "Federal worksheet line 9 (line 7 if separate and living together)"))
PENSIONS = record(("ira", "Taxable IRA distributions, not Roth"), ("pensions", "Taxable pensions and annuities"),
                  ("exempt_part", "Military, railroad and teachers' part"))
JURISDICTIONS = rows(Box("name", "State or province code", "text", True), Box("income", "Income taxed there", "text", True),
                     Box("tax", "Income tax paid there", "text", True), limit=2)
IT_CREDITS = form_lines("2 Youth development contribution; 3 ABLE account; 4 Birth of a stillborn child; 5 Employer CHET contributions; "
                        "6 Angel investor; 7 Real estate conveyance; 8 Theater production; 8a UConn incentive; 8b Workforce housing; "
                        "9 Prior-year minimum tax")
USE_TAX = record(("one", "Tax at 1%"), ("general", "Tax at 6.35%"), ("luxury", "Tax at 7.75%"), ("vessels", "Tax at 2.99%"))
CHARITY = record(("aids", "AIDS research"), ("organ", "Organ transplant"), ("wildlife", "Endangered species"), ("cancer", "Breast cancer"),
                 ("safety_net", "Safety net services"), ("military", "Military relief"), ("baby_bond", "Baby Bond Trust"),
                 ("mental_health", "Mental health"))
_HIGH = ("mfj", "widowed", "hoh")
_PHASE = ("0.85", "0.70", "0.55", "0.40", "0.25", "0.10", "0.05", "0.05", "0.025", "0.025")
ONE = Decimal("1.0000")


def social_security(prefix, filing_status, agi, *, taxable, benefits="0", line_9="0"):
    require_state_package("CT")
    n = lambda label, v: nonneg(prefix, "Social Security worksheet " + label, v)
    amount = n("taxable benefits", taxable)
    if agi < (100000 if filing_status in _HIGH else 75000):
        return amount
    if amount and not n("line A", benefits):
        raise refuse('State CT Schedules', '1', f"{prefix} Social Security worksheet needs lines 1 and 9 of the federal worksheet at this income.", f"{prefix} Social Security worksheet needs lines 1 and 9 of the federal worksheet at this income.")
    return max(ZERO, amount - whole(min(n("line A", benefits), n("line B", line_9)) / 4))


def pension_subtraction(prefix, filing_status, agi, *, ira="0", pensions="0", exempt_part="0"):
    require_state_package("CT")
    n = lambda label, v: nonneg(prefix, "pension worksheet " + label, v)
    eligible = whole(n("IRA", ira) * Decimal("0.75")) + max(ZERO, n("pensions", pensions) - n("exempt part", exempt_part))
    if filing_status == "widowed" and agi >= 75000:
        raise refuse('State CT Schedules', 'n/a', f"{prefix} the pension phase-out table does not name a column for a surviving spouse; enter the subtraction.", f"{prefix} the pension phase-out table does not name a column for a surviving spouse; enter the subtraction.")
    start, step = (100000, 5000) if filing_status == "mfj" else (75000, 2500)
    if agi < start:
        return eligible
    place = int((agi - start) // step)
    return whole(eligible * Decimal(_PHASE[place])) if place < len(_PHASE) else ZERO


def modifications(prefix, shift, out, filing_status, agi, additions, subtractions, social, pensions):
    """Schedule 1 into `out`; returns (total additions, total subtractions)."""
    require_state_package("CT")
    plus = detail(prefix, "additions", additions, ADD_LINES[shift], out)
    minus = detail(prefix, "subtractions", subtractions, SUB_LINES[shift], out)
    for line, value, fn in ((str(41 + shift), social, social_security), (f"{48 + shift}b", pensions, pension_subtraction)):
        if value:
            if line in out:
                raise refuse('State CT Schedules', 'see message', f"{prefix} line {line}: enter the worksheet or the amount, not both.", f"{prefix} line {line}: enter the worksheet or the amount, not both.")
            out[line] = fn(prefix, filing_status, agi, **value)
            minus += out[line]
    out[str(38 + shift)], out[str(50 + shift)] = plus, minus
    return plus, minus


def jurisdiction_credit(prefix, shift, claims, base_income, tax, out):
    """Schedule 2 into `out` (keys end in a or b); returns the total credit."""
    require_state_package("CT")
    if len(claims) > 2:
        raise refuse('State CT Schedules', 'n/a', f"{prefix} Schedule 2 takes two jurisdictions; more need another schedule.", f"{prefix} Schedule 2 takes two jurisdictions; more need another schedule.")
    k = lambda line, c="": f"{line + shift}{c}"
    out[k(51)], total = base_income, ZERO
    for c, claim in zip("ab", claims):
        if str(claim.get("name", "")).strip().upper() in ("", "CT"):
            raise refuse('State CT Schedules', 'n/a', f"{prefix} Schedule 2 needs the code of a jurisdiction outside Connecticut.", f"{prefix} Schedule 2 needs the code of a jurisdiction outside Connecticut.")
        out[k(53, c)] = nonneg(prefix, "line " + k(53), claim.get("income", "0"))
        out[k(54, c)] = min(ONE, out[k(53, c)] / base_income).quantize(ONE) if base_income > 0 else ZERO
        out[k(55, c)] = tax
        out[k(56, c)] = whole(out[k(54, c)] * tax)
        out[k(57, c)] = nonneg(prefix, "line " + k(57), claim.get("tax", "0"))
        out[k(58, c)] = min(out[k(56, c)], out[k(57, c)])
        total += out[k(58, c)]
    out[k(59)] = total
    return total


def earned_income_credit(prefix, federal_eic, qualifying_child, separate_agi=None, joint_agi=None):
    """Schedule CT-EITC lines 8-16; line 16 is the credit."""
    require_state_package("CT")
    s = {"8": nonneg(prefix, "federal earned income credit", federal_eic)}
    if not s["8"]:
        return {}
    s["10"] = whole(s["8"] * Decimal("0.40"))
    base = s["10"]
    if joint_agi is not None:
        s["12"], s["13"] = nonneg(prefix, "Schedule CT-EITC line 12", separate_agi), nonneg(prefix, "Schedule CT-EITC line 13", joint_agi)
        if not s["13"]:
            raise refuse('State CT Schedules', '13', f"{prefix} Schedule CT-EITC line 13 needs the joint federal adjusted gross income.", f"{prefix} Schedule CT-EITC line 13 needs the joint federal adjusted gross income.")
        s["14"] = min(ONE, s["12"] / s["13"]).quantize(ONE)
        s["15"] = base = whole(s["10"] * s["14"])
    if qualifying_child:
        s["15a"] = Decimal(250)
    s["16"] = base + s.get("15a", ZERO)
    return s


def income_tax_credits(prefix, applied, tax):
    """Schedule CT-IT Credit Part 1: a typed total or {line: amount applied to 2025}."""
    require_state_package("CT")
    s = {"1": tax}
    s["10"] = detail(prefix, "Schedule CT-IT Credit", applied, tuple(b.name for b in IT_CREDITS.boxes), s)
    if s["10"] > tax:
        raise refuse('State CT Schedules', '10', f"{prefix} Schedule CT-IT Credit line 10 cannot be more than the tax on line 1.", f"{prefix} Schedule CT-IT Credit line 10 cannot be more than the tax on line 1.")
    return s


def use_tax(prefix, value, line, out):
    """A typed total or the four rate lines."""
    require_state_package("CT")
    if isinstance(value, dict):
        for c, name in zip("abcd", ("one", "general", "luxury", "vessels")):
            out[f"{line}{c}"] = nonneg(prefix, f"line {line}{c}", value.get(name) or "0")
        return sum((out[f"{line}{c}"] for c in "abcd"), ZERO)
    return nonneg(prefix, f"line {line}", value)


def charities(prefix, value, line, out):
    require_state_package("CT")
    if isinstance(value, dict):
        for c, name in zip("abcdefgh", (b.name for b in CHARITY.boxes)):
            out[f"{line}{c}"] = nonneg(prefix, f"line {line}{c}", value.get(name) or "0")
        return sum((out[f"{line}{c}"] for c in "abcdefgh"), ZERO)
    return nonneg(prefix, f"line {line}", value)


def finish(prefix, l, shift, *, apply_to_estimates, chet, charity, months_late, underpayment_interest):
    """CT-1040 lines 22-30 (shift 0) or CT-1040NR/PY lines 24-32 (shift 2) from tax line 17/19 and payments line 21/23."""
    require_state_package("CT")
    k = lambda line, c="": f"{line + shift}{c}"
    n = lambda line, v: nonneg(prefix, "line " + line, v)
    l[k(22)], l[k(26)] = max(ZERO, l[k(21)] - l[k(17)]), max(ZERO, l[k(17)] - l[k(21)])
    l[k(23)], l[k(24)], l[k(24, "a")] = n(k(23), apply_to_estimates), n(k(24), chet), charity
    used = l[k(23)] + l[k(24)] + l[k(24, "a")]
    if used > l[k(22)]:
        raise refuse('State CT Schedules', 'see message', f"{prefix} lines {k(23)} to {k(24, 'a')} cannot exceed the line {k(22)} overpayment.", f"{prefix} lines {k(23)} to {k(24, 'a')} cannot exceed the line {k(22)} overpayment.")
    l[k(25)] = l[k(22)] - used
    late = count(prefix, "months late", months_late)
    l[k(27)] = whole(l[k(26)] / 10) if late else ZERO
    l[k(28)] = whole(l[k(26)] * late / 100)
    l[k(29)] = n(k(29), underpayment_interest)
    l[k(30)] = l[k(26)] + l[k(27)] + l[k(28)] + l[k(29)]
