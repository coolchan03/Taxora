"""South Carolina 2025 SC1040 subtraction worksheets: lines p-1 to p-6, q-1, q-2, t and w.

Sources (pinned in data/sc-2025-sources-sha256.json): SC1040Instr_2025.pdf, "Line p-1 through line p-3: Retirement deduction",
"Line p-4 through line p-6", "Line q: Age 65 and older deduction", the dependents under 6 and dependent exemption worksheets.
  p-1/p-2: lesser of qualified retirement income and ($3,000 under 65, $10,000 at 65 or older, less that person's military retirement deduction).
  p-3: per deceased spouse, lesser of the age-based maximum (age the deceased would have been) and the income received.
  p-4 to p-6: all military retirement income included in SC taxable income.
  q-1/q-2: age 65 or older: $15,000 less that person's p-1/p-2 and p-4/p-5, not below zero. p-3 and p-6 do not reduce it.
  t: $4,930 per federal dependent not yet 6 at year end. w: $4,930 per federal dependent. Amounts are whole dollars, halves up.
Refused (ValueError): unreviewed input, negative amounts, a spouse on a non-joint return, under-6 count above the dependent count.
Entered, not computed: the qualified retirement and military retirement income (premature-penalty distributions already removed), ages
(age reached during 2025), dependent counts.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import count
from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

ZERO = Decimal(0)
DEPENDENT = Decimal(4930)
AGE65 = Decimal(15000)


def _a(label, v):
    m = money(v)
    if m < 0:
        raise refuse('State SC Sc1040 Worksheets', 'n/a', f"South Carolina SC1040 {label} cannot be negative.", f"South Carolina SC1040 {label} cannot be negative.")
    return m.quantize(Decimal(1), rounding=ROUND_HALF_UP)


def _max(age):
    return Decimal(10000) if age >= 65 else Decimal(3000)


def _age(label, v):
    return count("South Carolina SC1040", label, v, 130)


def retirement_and_age_deductions(*, people, surviving=(), joint=False, reviewed=False):
    """`people`: one or two rows {'age', 'retirement_income', 'military_income'} (taxpayer first).

    `surviving` rows: {'deceased_age', 'retirement_income', 'military_income'} for each deceased spouse.
    """
    require_state_package("SC")
    if not reviewed:
        raise refuse('State SC Sc1040 Worksheets', 'n/a', "South Carolina SC1040 retirement input must be reviewed.", "South Carolina SC1040 retirement input must be reviewed.")
    people = list(people)
    if not 1 <= len(people) <= 2 or (len(people) == 2 and not joint):
        raise refuse('State SC Sc1040 Worksheets', 'n/a', "South Carolina SC1040 lines p and q take the taxpayer, plus the spouse only on a joint return.", "South Carolina SC1040 lines p and q take the taxpayer, plus the spouse only on a joint return.")
    out = {f"p{i}": ZERO for i in range(1, 7)}
    out["q1"] = out["q2"] = ZERO
    for n, p in enumerate(people, 1):
        age = _age("age", p.get("age"))
        military = _a("military retirement income", p.get("military_income", "0"))
        other = _a("retirement income", p.get("retirement_income", "0"))
        deduction = min(max(ZERO, _max(age) - military), other)
        out[f"p{n}"], out[f"p{n + 3}"] = deduction, military
        if age >= 65:
            out[f"q{n}"] = max(ZERO, AGE65 - deduction - military)
    for s in surviving:
        age = _age("deceased spouse age", s.get("deceased_age"))
        out["p3"] += min(_max(age), _a("surviving spouse retirement income", s.get("retirement_income", "0")))
        out["p6"] += _a("surviving spouse military income", s.get("military_income", "0"))
    out["total"] = sum(out.values(), ZERO)
    return out


def dependent_deductions(*, dependents, dependents_under_6=0, reviewed=False):
    require_state_package("SC")
    if not reviewed:
        raise refuse('State SC Sc1040 Worksheets', 'n/a', "South Carolina SC1040 dependent input must be reviewed.", "South Carolina SC1040 dependent input must be reviewed.")
    dependents, dependents_under_6 = (count("South Carolina SC1040", "number of dependents", n) for n in (dependents, dependents_under_6))
    if dependents_under_6 > dependents:
        raise refuse('State SC Sc1040 Worksheets', 'n/a', "South Carolina SC1040 line t dependents under 6 cannot exceed all dependents.", "South Carolina SC1040 line t dependents under 6 cannot exceed all dependents.")
    return {"t": DEPENDENT * dependents_under_6, "w": DEPENDENT * dependents}
