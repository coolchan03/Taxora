"""Schedule K-1 (Form 1041) 2025: each beneficiary's share of DNI by class (boxes 1-8, 14A),
the two-tier rule, and Schedule B line 12 for tax-exempt interest.

Sources (pinned, official IRS 2025 text):
  f1041sk1--2025.pdf: Part III boxes 1 (interest), 2a/2b (ordinary/qualified dividends),
    3 (net short-term gain), 4a-4c (net long-term, 28% rate, unrecaptured section 1250 gain),
    5 (other portfolio and nonbusiness income), 6-8 (business, rental real estate, other
    rental), 13 code A (estimated taxes from Form 1041-T), 14 code A (tax-exempt interest).
  i1041--2025.pdf "Inclusion of Amounts in Beneficiaries' Income" (simple trusts; estates and
    complex trusts: income required currently first, then other amounts, each limited to DNI
    and shared in proportion), "Character of income" (each beneficiary's income has the same
    proportion of each class as the class has to DNI), "Allocation of deductions" (no negative
    class in boxes 1-8), Schedule B "Line 12—Adjustment for Tax-Exempt Income", and the box
    instructions (box 3/4a from Schedule D column (1)).

The preparer allocates deductions to classes (the instructions leave indirect deductions to a
reasonable choice), so classes are entered net of deductions; they must add up to DNI.
Refused (ValueError): a negative class; classes that don't add up to Schedule B line 7;
distributions that don't add up to Schedule B line 11; a charitable deduction when income
required currently is more than DNI (the tier 1 limit is then DNI figured without the charitable
deduction, section 662(a)(1), which isn't built; when tier 1 is within DNI that limit can't bind,
and tier 2 is limited to DNI less tier 1 as usual); qualified dividends,
28% gain or section 1250 gain above their parent class; beneficiary box 13A amounts that don't
add up to Schedule G line 11; a K-1 total that doesn't match Schedule B line 15.
Exact Decimal shares; each box rounds half up to cents and the last beneficiary takes the
cent left over so each box adds up to the class total distributed.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from .diagnostics import refuse

CENT = Decimal("0.01")
ZERO = Decimal("0.00")

CLASSES = (("1", "interest"), ("2a", "ordinary_dividends"), ("3", "net_short_term_gain"),
           ("4a", "net_long_term_gain"), ("5", "other_portfolio"), ("6", "business"),
           ("7", "rental_real_estate"), ("8", "other_rental"), ("14A", "tax_exempt"))
SUBSETS = (("2b", "qualified_dividends", "ordinary_dividends"),
           ("4b", "rate_28_gain", "net_long_term_gain"),
           ("4c", "unrecaptured_1250", "net_long_term_gain"))


def _amt(label, value):
    if value is None:
        raise refuse('Form 1041', 'n/a', f"Missing Schedule K-1 (Form 1041) entry: {label}.", f"Missing Schedule K-1 (Form 1041) entry: {label}.")
    if isinstance(value, Decimal):
        value = str(value)
    amount = money(value)
    if amount < 0:
        raise refuse('Form 1041', 'n/a', f"Schedule K-1 (Form 1041) {label} can't be negative.", f"Schedule K-1 (Form 1041) {label} can't be negative.")
    return amount


def _round(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def line12_tax_exempt_interest(*, line2, line7, line11):
    """Schedule B line 12 when tax-exempt interest is the only tax-exempt income in line 11."""
    l2, l7, l11 = (_amt(f"Schedule B line {n}", v) for n, v in
                   (("2", line2), ("7", line7), ("11", line11)))
    if l7 <= l11:
        return l2
    return _round(l2 * l11 / l7)


def beneficiary_shares(*, schedule_b_result, classes, beneficiaries,
                       charitable_deduction_in_dni="0.00", schedule_g_line11=None):
    """Each beneficiary's boxes 1-8, 2b, 4b, 4c and 14A.

    classes: amounts net of allocated deductions, keyed by the names in CLASSES and SUBSETS.
    beneficiaries: [{"name", "required_current", "other_amounts", "estimated_tax_credit"?}].
    """
    charity = _amt("charitable deduction in DNI", charitable_deduction_in_dni)
    known = {n for _, n in CLASSES} | {n for _, n, _ in SUBSETS}
    extra = set(classes) - known
    if extra:
        raise refuse('Form 1041', 'n/a', f"Unknown DNI classes: {sorted(extra)}.", f"Unknown DNI classes: {sorted(extra)}.")
    amounts = {name: _amt(f"DNI class {name}", classes.get(name, "0")) for name in known}
    for box, sub, parent in SUBSETS:
        if amounts[sub] > amounts[parent]:
            raise refuse('Form 1041', 'n/a', f"Box {box} ({sub}) can't be more than {parent}.", f"Box {box} ({sub}) can't be more than {parent}.")
    dni = schedule_b_result["7"]
    if sum((amounts[n] for _, n in CLASSES), ZERO) != dni:
        raise refuse('Form 1041', '7', "DNI classes must add up to Schedule B line 7.", "DNI classes must add up to Schedule B line 7.")
    if not beneficiaries:
        raise refuse('Form 1041', 'n/a', "At least one beneficiary is needed for Schedule K-1.", "At least one beneficiary is needed for Schedule K-1.")
    t1 = [_amt(f"{b.get('name')} income required currently", b.get("required_current"))
          for b in beneficiaries]
    t2 = [_amt(f"{b.get('name')} other amounts", b.get("other_amounts")) for b in beneficiaries]
    if sum(t1, ZERO) + sum(t2, ZERO) != schedule_b_result["11"]:
        raise refuse('Form 1041', '11', "Beneficiary distributions must add up to Schedule B line 11.", "Beneficiary distributions must add up to Schedule B line 11.")

    total1, total2 = sum(t1, ZERO), sum(t2, ZERO)
    if charity and total1 > dni:
        # Tier 1 is limited by DNI figured without the charitable deduction (section
        # 662(a)(1)), which then differs from the DNI the classes add up to; not built.
        raise refuse('Form 1041', 'n/a', "Income required currently is more than DNI and the trust has a "
                         "charitable deduction: the tier 1 limit (DNI figured without the "
                         "charitable deduction) isn't built; refused.", "Income required currently is more than DNI and the trust has a "
                         "charitable deduction: the tier 1 limit (DNI figured without the "
                         "charitable deduction) isn't built; refused.")
    inc1 = t1 if total1 <= dni else [dni * a / total1 for a in t1]
    left = dni - sum(inc1, ZERO)
    inc2 = t2 if total2 <= left else [left * a / total2 for a in t2]
    inclusion = [a + b for a, b in zip(inc1, inc2)]
    included = sum(inclusion, ZERO)

    taxable_exact = (dni - amounts["tax_exempt"]) * included / dni if dni else ZERO
    if abs(taxable_exact - schedule_b_result["15"]) > CENT:
        raise refuse('Form 1041', '15', f"K-1 taxable total {_round(taxable_exact)} doesn't match Schedule B "
                         f"line 15 {schedule_b_result['15']}; check Schedule B line 12.", f"K-1 taxable total {_round(taxable_exact)} doesn't match Schedule B "
                         f"line 15 {schedule_b_result['15']}; check Schedule B line 12.")

    out = [{"name": b.get("name"), "tier1": _round(i1), "tier2": _round(i2)}
           for b, i1, i2 in zip(beneficiaries, inc1, inc2)]
    boxes = [(box, name) for box, name in CLASSES] + [(box, sub) for box, sub, _ in SUBSETS]
    for box, name in boxes:
        total = _round(amounts[name] * included / dni) if dni else ZERO
        given = ZERO
        for i, k1 in enumerate(out):
            if i < len(out) - 1:
                share = _round(amounts[name] * inclusion[i] / dni) if dni else ZERO
                given += share
            else:
                share = total - given
            k1[box] = share
    for box, sub, parent_name in SUBSETS:
        parent_box = dict((n, b) for b, n in CLASSES)[parent_name]
        for k1 in out:
            if k1[box] > k1[parent_box]:  # a rounding cent can't push a subset over its parent
                k1[box] = k1[parent_box]

    credits = [b.get("estimated_tax_credit") for b in beneficiaries]
    if schedule_g_line11 is not None or any(c is not None for c in credits):
        amounts13 = [_amt(f"{b.get('name')} box 13 code A", c if c is not None else "0")
                     for b, c in zip(beneficiaries, credits)]
        line11 = _amt("Schedule G line 11", schedule_g_line11 if schedule_g_line11 is not None
                      else "0")
        if sum(amounts13, ZERO) != line11:
            raise refuse('Form 1041', '11', "Box 13 code A amounts must add up to Schedule G line 11 "
                             "(Form 1041-T).", "Box 13 code A amounts must add up to Schedule G line 11 "
                             "(Form 1041-T).")
        for k1, a in zip(out, amounts13):
            k1["13A"] = a
    return {"dni": dni, "included": _round(included), "taxable_total": _round(taxable_exact),
            "k1": out}
