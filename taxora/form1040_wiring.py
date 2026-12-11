"""Adapter: Form 1040 chain (lines 9-37) fed from the reviewed regular-tax workpaper.

Inputs come from three places, each already reviewed upstream:
- income_lines: income workpaper "1040_line_candidates" (1z, 2b, 3b, 4b, 5b, 6b, 7a, 8, and the
  Schedule 1 adjustments total on line 10);
- regular: regular-tax workpaper (taxora/individual_regular_tax.calculate or compose), whose
  "1040_line_candidates" give lines 12e, 13a, 13b and 16, and whose line 11a/14/15 are checked
  against the chain result;
- other_lines: caller-supplied lines 17, 19, 20, 25d, 26, 27a, 28, 29, 30, 31 (required, never
  defaulted), and schedule2 (Schedule 2 result, which supplies line 23).

The adapter refuses a workpaper that is not a 2025 regular-tax workpaper, a missing or extra input,
and any disagreement between the chain and the regular-tax workpaper on 11a, 14 or 15. It does not
recompute tax; line 16 is taken from the regular-tax workpaper.
"""
from decimal import Decimal

from taxora.form1040_chain import chain, ChainError
from taxora.money import money, amount

REGULAR_SCHEMA = "taxora/regular-tax-workpaper/1"
INCOME_LINES = ("1z", "2b", "3b", "4b", "5b", "6b", "7a", "8", "10")
REGULAR_LINES = ("12e", "13a", "13b", "16")
OTHER_LINES = ("17", "19", "20", "25d", "26", "27a", "28", "29", "30", "31")


class WiringError(ValueError):
    pass


def _take(source, keys, label):
    out = {}
    for k in keys:
        if k not in source:
            raise WiringError(f"{label} line {k} is required.")
        out[k] = source[k]
    return out


def chain_from_regular_tax(*, regular, income_lines, other_lines, schedule2):
    if not isinstance(regular, dict) or regular.get("schema") != REGULAR_SCHEMA:
        raise WiringError("Form 1040 wiring needs a 2025 regular-tax workpaper.")
    if regular.get("tax_year") != 2025 or not regular.get("input_digests"):
        raise WiringError("Regular-tax workpaper must be a digest-bound 2025 workpaper.")
    if set(other_lines) - set(OTHER_LINES):
        raise WiringError(f"Unknown Form 1040 line {sorted(set(other_lines) - set(OTHER_LINES))[0]} in other_lines.")
    reg = regular["1040_line_candidates"]
    lines = {}
    lines.update(_take(income_lines, INCOME_LINES, "Income"))
    lines.update(_take(reg, REGULAR_LINES, "Regular tax"))
    lines.update(_take(other_lines, OTHER_LINES, "Other 1040"))
    result = chain(lines, schedule2=schedule2)
    for key, expected in (("11a", reg["11a"]), ("14", reg["14"]), ("15", reg["15"])):
        if money(result[key]) != money(expected):
            raise WiringError(f"Form 1040 line {key} differs from the regular-tax workpaper.")
    return {"chain": result, "inputs": lines, "regular_tax_digests": dict(regular["input_digests"])}


SETTLEMENT_SCHEMA = "taxora/1040-settlement-workpaper/1"
SETTLEMENT_CHECK_LINES = ("24", "32", "33", "34")


def route_settlement(settlement, chain_result):
    """Route a reviewed 2025 settlement workpaper into the Form 1040 result.

    Source: 2025 Form 1040 page 2 captions (f1040--2025.pdf): line 24 total tax, line 32 total
    other payments and refundable credits, line 33 total payments, line 34 overpayment, line 35a
    refund, line 36 applied to 2026 estimated tax, line 37 amount owed (line 24 minus line 33),
    line 38 estimated tax penalty. Lines 35a and 36 are settlement outputs only; the chain has no
    lines for them.

    The settlement candidates must agree with the chain on every line the chain computes. Line 37
    is the Form 1040 amount owed; the amount to pay with the return is line 37 plus line 38 less any
    part of line 38 absorbed by the overpayment, and that total is routed separately. An IRS-calculates
    penalty (line 38 None) leaves the total unresolved, not zero.
    """
    if not isinstance(settlement, dict) or settlement.get("schema") != SETTLEMENT_SCHEMA:
        raise WiringError("Form 1040 routing needs a 2025 reviewed settlement workpaper.")
    if settlement.get("tax_year") != 2025:
        raise WiringError("Settlement workpaper must be for tax year 2025.")
    lc = settlement.get("line_candidates")
    if not isinstance(lc, dict):
        raise WiringError("Settlement workpaper has no line candidates.")
    for key in SETTLEMENT_CHECK_LINES + ("35a", "36", "37", "38"):
        if key not in lc:
            raise WiringError(f"Settlement line {key} is required.")
    for key in SETTLEMENT_CHECK_LINES:
        if money(lc[key]) != money(chain_result[key]):
            raise WiringError(f"Settlement line {key} differs from the Form 1040 chain.")
    chain_37 = money(chain_result["37"])
    chain_34 = money(chain_result["34"])
    penalty = None if lc["38"] is None else money(lc["38"])
    if penalty is None:
        if money(lc["35a"]) != 0 or money(lc["36"]) != 0:
            raise WiringError("Refund or application requires a determined line 38 penalty.")
        if money(lc["37"]) != chain_37:
            raise WiringError("Settlement amount owed differs from the Form 1040 chain.")
        owed_with_penalty = None
    else:
        if penalty < 0:
            raise WiringError("Line 38 cannot be negative.")
        owed_with_penalty = chain_37 + max(0, penalty - chain_34)
        if money(lc["37"]) != owed_with_penalty:
            raise WiringError("Settlement amount owed does not include line 38 as routed.")
    def s(x):
        return None if x is None else amount(x if isinstance(x, Decimal) else money(x))
    return {
        "total_payments_33": s(chain_result["33"]),
        "total_other_payments_32": s(chain_result["32"]),
        "overpayment_34": s(chain_34),
        "refund_35a": s(lc["35a"]),
        "applied_to_2026_36": s(lc["36"]),
        "amount_owed_37": s(chain_37),
        "estimated_penalty_38": s(penalty),
        "amount_due_with_penalty": s(owed_with_penalty),
        "penalty_unresolved": penalty is None,
    }


def route_schedule_b(schedule_b_result, income_lines):
    """Route reviewed Schedule B lines to Form 1040 lines 2b and 3b (checklist 4.1d).

    Source: f1040sb--2025.pdf, Schedule B line 4 "Enter the result here and on Form 1040 ... line 2b"
    and line 6 "Enter the total here and on Form 1040 ... line 3b"; Form 1040 captions 2b "Taxable
    interest" and 3b "Ordinary dividends" (f1040--2025.pdf page 1).

    The reviewed income workpaper must carry the same 2b and 3b amounts; any difference is refused,
    never overwritten. Returns the amounts to use for lines 2b and 3b.
    """
    if not isinstance(schedule_b_result, dict) or "line4" not in schedule_b_result or "line6" not in schedule_b_result:
        raise WiringError("Schedule B result with lines 4 and 6 is required.")
    if not isinstance(income_lines, dict):
        raise WiringError("Reviewed income lines are required.")
    routed = {"2b": money(schedule_b_result["line4"]), "3b": money(schedule_b_result["line6"])}
    for key in ("2b", "3b"):
        if key not in income_lines:
            raise WiringError(f"Form 1040 line {key} is required and must match Schedule B.")
        if money(income_lines[key]) != routed[key]:
            raise WiringError(f"Form 1040 line {key} conflicts with Schedule B.")
    return {k: amount(v) for k, v in routed.items()}


def route_schedule1_business_rental(*, schedule_c, schedule_e, schedule1_income, form1040_line8=None):
    """Route Schedule C line 31 to Schedule 1 line 3 and Schedule E line 41 to Schedule 1 line 5,
    then Schedule 1 line 10 to Form 1040 line 8 (checklist 4.1e).

    Sources: f1040s1--2025.pdf line 3 "Business income or (loss). Attach Schedule C", line 5 "Rental
    real estate, royalties, partnerships, S corporations, trusts, etc. Attach Schedule E", line 10
    "Combine lines 1 through 7 and 9 ... Form 1040"; f1040sc--2025.pdf line 31 "Net profit or
    (loss)"; f1040se--2025.pdf line 41 "Total income or (loss)".

    Schedule 1 lines 3 and 5 must equal the Schedule C and Schedule E amounts; a typed value that
    differs is refused. When `form1040_line8` is given it must equal Schedule 1 line 10.
    """
    for label, obj, key in (("Schedule C", schedule_c, "line31"), ("Schedule E", schedule_e, "line41")):
        if not isinstance(obj, dict) or key not in obj:
            raise WiringError(f"{label} {key} result is required.")
    if not isinstance(schedule1_income, dict):
        raise WiringError("Schedule 1 income lines are required.")
    expected = {"3": money(schedule_c["line31"]), "5": money(schedule_e["line41"])}
    for key, value in expected.items():
        if key not in schedule1_income:
            raise WiringError(f"Schedule 1 line {key} is required and must match its source.")
        if money(schedule1_income[key]) != value:
            raise WiringError(f"Schedule 1 line {key} differs from its source schedule.")
    line10 = money(schedule1_income.get("line10", "0.00")) if "line10" in schedule1_income else None
    # Line 10 = lines 1 through 7 and line 9 (the 8a-8z lines); lines 3 and 5 are checked above.
    total = sum(expected.values())
    for key in ("1", "2a", "4", "6", "7"):
        total += money(schedule1_income.get(key, "0.00"))
    total += sum((money(v) for k, v in schedule1_income.items() if k.startswith("8")), money("0.00"))
    if form1040_line8 is not None and money(form1040_line8) != total:
        raise WiringError("Form 1040 line 8 differs from Schedule 1 line 10.")
    if line10 is not None and line10 != total:
        raise WiringError("Schedule 1 line 10 does not reconcile.")
    return {"schedule1_line3": amount(expected["3"]), "schedule1_line5": amount(expected["5"]),
            "schedule1_line10": amount(total), "form1040_line8": amount(total)}


def route_schedule_se(payroll, *, schedule1_15, schedule2_4):
    """Reconcile reviewed Schedule SE lines 12 and 13 to the digest-bound employment-tax workpaper,
    then to Schedule 2 line 4 (SE tax) and Schedule 1 line 15 (deductible half) (checklist 4.1f).

    Sources: f1040sse--2025.pdf line 12 "Self-employment tax ... Schedule 2 (Form 1040), line 4" and
    line 13 "Deduction for one-half of self-employment tax"; f1040s1--2025.pdf line 15 "Deductible
    part of self-employment tax"; f1040s2--2025.pdf line 4 "Self-employment tax".

    The sum of each person's Schedule SE line 12 must equal the workpaper's schedule2.4, and the sum
    of line 13 must equal schedule1.15. Typed Schedule 1 line 15 and Schedule 2 line 4 values must
    equal the routed amounts; a difference is refused.
    """
    if not isinstance(payroll, dict) or payroll.get("schema") != "taxora/employment-tax-workpaper/1" \
            or payroll.get("tax_year") != 2025 or not payroll.get("input_digest"):
        raise WiringError("Schedule SE routing needs a digest-bound 2025 employment-tax workpaper.")
    persons = payroll.get("persons")
    if not isinstance(persons, dict) or not persons:
        raise WiringError("Employment-tax workpaper has no persons.")
    tot12 = sum((money(p["schedule_se"]["line_candidates"]["12"]) for p in persons.values()), money("0.00"))
    tot13 = sum((money(p["schedule_se"]["line_candidates"]["13"]) for p in persons.values()), money("0.00"))
    rc = payroll["return_line_candidates"]
    if tot12 != money(rc["schedule2.4"]):
        raise WiringError("Schedule SE line 12 total does not reconcile to the employment-tax workpaper.")
    if tot13 != money(rc["schedule1.15"]):
        raise WiringError("Schedule SE line 13 total does not reconcile to the employment-tax workpaper.")
    if money(schedule1_15) != tot13:
        raise WiringError("Schedule 1 line 15 differs from Schedule SE line 13.")
    if money(schedule2_4) != tot12:
        raise WiringError("Schedule 2 line 4 differs from Schedule SE line 12.")
    return {"schedule2_line4": amount(tot12), "schedule1_line15": amount(tot13)}


def route_form4797(form4797_result, *, schedule_d_line11, schedule1_line4):
    """Route Form 4797 line 18b to Schedule 1 line 4 and a nonzero Form 4797 line 9 to Schedule D
    line 11 (checklist 4.1g).

    Sources: f4797--2025.pdf line 9 (gain from line 9 carried to Schedule D, line 11 "Gain from Form
    4797, Part I"; f1040sd--2025.pdf line 11), line 18b "Redetermine the gain or (loss) on line 17 ...
    Enter here and on Schedule 1 (Form 1040), Part I, line 4" (f4797--2025.pdf page 1).

    Schedule 1 line 4 then feeds Form 1040 line 8 through Schedule 1 line 10 (see
    route_schedule1_business_rental). A nonzero line 9 must equal Schedule D line 11 exactly.
    """
    if not isinstance(form4797_result, dict) or "lines" not in form4797_result:
        raise WiringError("Form 4797 result with lines is required.")
    lines = form4797_result["lines"]
    for key in ("9", "18b"):
        if key not in lines:
            raise WiringError(f"Form 4797 line {key} is required.")
    l9 = money(lines["9"])
    if l9 != money("0.00"):
        if money(schedule_d_line11) != l9:
            raise WiringError("Schedule D line 11 must equal Form 4797 line 9 when line 9 is nonzero.")
    elif money(schedule_d_line11) != money("0.00"):
        raise WiringError("Schedule D line 11 has a Form 4797 amount but Form 4797 line 9 is zero.")
    l18b = money(lines["18b"])
    if money(schedule1_line4) != l18b:
        raise WiringError("Schedule 1 line 4 must equal Form 4797 line 18b.")
    return {"schedule1_line4": amount(l18b), "schedule_d_line11": amount(l9)}


def route_form8863(form8863_result, *, schedule3_line3, form1040_line29):
    """Route Form 8863 line 19 (nonrefundable education credit) to Schedule 3 line 3 and line 8
    (refundable American opportunity credit) to Form 1040 line 29 (checklist 4.4).

    Sources: f8863--2025.pdf line 8 "Refundable American opportunity credit ... Enter the amount
    here and ..." and line 19 "Nonrefundable education credits ... line 7 of the Credit Limit
    Worksheet"; f1040s3--2025.pdf line 3 "Education credits from Form 8863, line 19"; f1040--2025.pdf
    page 2 line 29 "American opportunity credit from Form 8863, line 8".

    Caveat: the Form 8863 module computes line 19 with a simplified credit-limit step (smaller of
    line 9 and tax left), not the full Credit Limit Worksheet; this routing only passes the amount on.
    """
    if not isinstance(form8863_result, dict) or "19" not in form8863_result or "8" not in form8863_result:
        raise WiringError("Form 8863 result with lines 8 and 19 is required.")
    if schedule3_line3 is None or form1040_line29 is None:
        raise WiringError("Schedule 3 line 3 and Form 1040 line 29 are required and must match Form 8863.")
    if money(schedule3_line3) != money(form8863_result["19"]):
        raise WiringError("Schedule 3 line 3 differs from Form 8863 line 19.")
    if money(form1040_line29) != money(form8863_result["8"]):
        raise WiringError("Form 1040 line 29 differs from Form 8863 line 8.")
    return {"schedule3_line3": amount(money(form8863_result["19"])),
            "form1040_line29": amount(money(form8863_result["8"]))}


def route_form2441(form2441_result, *, schedule3_line2):
    """Route Form 2441 line 11 (child and dependent care credit) to Schedule 3 line 2 (checklist 4.6a).

    Sources: f2441--2025.pdf line 11 "Credit for child and dependent care expenses ... on Schedule 3
    (Form 1040), line 2"; f1040s3--2025.pdf line 2 "Credit for child and dependent care expenses from
    Form 2441, line 11".
    """
    if not isinstance(form2441_result, dict) or "11" not in form2441_result:
        raise WiringError("Form 2441 result with line 11 is required.")
    if schedule3_line2 is None or money(schedule3_line2) != money(form2441_result["11"]):
        raise WiringError("Schedule 3 line 2 must equal Form 2441 line 11.")
    return {"schedule3_line2": amount(money(form2441_result["11"]))}


def route_form4835(form4835_result, *, schedule_e_line40, line34c=None):
    """Route Form 4835 line 32 to Schedule E line 40 (checklist 4.1h).

    Sources: f4835--2025.pdf line 32 "Net farm rental income or (loss) ... If the result is income,
    enter it here and on Schedule E (Form 1040), line 40. If the result is a loss, you must go to
    line 34"; line 34c "enter the deductible loss here and on Schedule E (Form 1040), line 40";
    f1040se--2025.pdf line 40 "Net farm rental income or (loss) from Form 4835".

    Income: Schedule E line 40 equals Form 4835 line 32. Loss: the deductible loss (line 34c) must be
    supplied explicitly because it depends on the at-risk review, and it must equal Schedule E line 40.
    """
    if not isinstance(form4835_result, dict) or "line32" not in form4835_result:
        raise WiringError("Form 4835 result with line 32 is required.")
    l32 = money(form4835_result["line32"])
    e40 = money(schedule_e_line40)
    if l32 >= 0:
        if line34c is not None:
            raise WiringError("Line 34c applies only when Form 4835 line 32 is a loss.")
        if e40 != l32:
            raise WiringError("Schedule E line 40 must equal Form 4835 line 32 when it is income.")
        return {"schedule_e_line40": amount(l32)}
    if line34c is None:
        raise WiringError("A Form 4835 loss requires the deductible loss on line 34c.")
    l34c = money(line34c)
    if l34c != l32:
        raise WiringError("Form 4835 line 34c must equal the loss on line 32 when fully deductible; review the at-risk limit before routing a partial loss.")
    if e40 != l34c:
        raise WiringError("Schedule E line 40 must equal Form 4835 line 34c.")
    return {"schedule_e_line40": amount(l34c)}


def route_form461(form461_result, *, schedule1_income, form1040_line8=None):
    """Route a reviewed Form 461 excess business loss to Schedule 1 line 8p and Form 1040 line 8
    (checklist item 14, draft).

    Source: f461--2025.pdf line 16 "Add lines 14 and 15. If less than zero, enter the amount from line
    16 as a positive number on Schedule 1 (Form 1040), line 8p"; f1040s1--2025.pdf line 8 (8a-8z) and
    line 10 (lines 1-7 and 9 include the 8 lines). The excess comes from taxora.excess_business_loss
    (key schedule1_line8p_candidate). A typed Schedule 1 line 8p that differs is refused.
    """
    if not isinstance(form461_result, dict) or "schedule1_line8p_candidate" not in form461_result:
        raise WiringError("Reviewed Form 461 result with schedule1_line8p_candidate is required.")
    if not isinstance(schedule1_income, dict):
        raise WiringError("Schedule 1 income lines are required.")
    candidate = money(form461_result["schedule1_line8p_candidate"])
    if "8p" not in schedule1_income or money(schedule1_income["8p"]) != candidate:
        raise WiringError("Schedule 1 line 8p must equal the Form 461 line 16 excess.")
    total = money("0.00")
    for key in ("1", "2a", "3", "4", "5", "6", "7"):
        total += money(schedule1_income.get(key, "0.00"))
    total += sum((money(v) for k, v in schedule1_income.items() if k.startswith("8")), money("0.00"))
    if form1040_line8 is not None and money(form1040_line8) != total:
        raise WiringError("Form 1040 line 8 differs from Schedule 1 line 10 after Form 461.")
    return {"schedule1_line8p": amount(candidate), "schedule1_line10": amount(total),
            "form1040_line8": amount(total)}
