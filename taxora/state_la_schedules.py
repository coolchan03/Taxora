"""Louisiana IT-540 credit schedules C, F, I and J (tax year 2025).

Sources:
- `references/state-local/US-LA/2025/IT540WEB-BC-2025-F.pdf`, SHA-256
  `4a500da8ec82f6cad99a059d7cf25eccafb82962a53499f260baf29238ad8627` (printed totals and lines 7-12).
- `IT540i-WEB-2025.pdf`, SHA-256 `79a918a73b8f2f0eff7f57d32a0b8699e2d2b15d2c0dfa7ac51b8ef78a099643`.
- `R-10606i-1-26.pdf`, SHA-256 `e59623e11af3ac7138f513c5b7a3fe130a009af7041b17fd36b1510707e97e6c`.

The official R-10606 instructions give the line-by-line other-state credit calculation:
  - Column 3 = Column 2 / IT-540 line 7 (or Schedule E line 1 when applicable), rounded to 2 percent decimals.
  - Column 4 = (IT-540 lines 8 + 9D) x Column 3, rounded to dollars.
  - Column 5 = Column 2 - Column 4; Column 6 = Column 5 / line 10, rounded to 2 percent decimals.
  - Column 7 = Column 6 x line 11, rounded to dollars; Column 9 = min(columns 7, 8).
  - Total column 9 feeds Schedule C line 1B and IT-540 line 12; total column 8 is Schedule C line 1A only.

Printed schedule roll-up rules:
- Schedule C line 6 = add lines 1B and 2 through 5; enter on IT-540 line 12 (nonrefundable priority 1).
- Schedule F line 9 = add lines 1 through 8; enter on IT-540 line 17 (other refundable priority 2).
- Schedule I line 6 = add lines 1 through 5; enter on IT-540 line 26 (refundable priority 4).
- Schedule J line 16 = add lines 2 through 15; enter on IT-540 line 21 (nonrefundable priority 3).
Other Schedule C/F/I/J credit computations remain reviewed inputs. Negative amounts are refused.
"""
from decimal import Decimal, ROUND_HALF_UP, localcontext
from taxora.money import money, arithmetic_context


class LaScheduleError(ValueError):
    pass


R10606_SOURCES = (
    {"name": "IT540i-WEB-2025.pdf", "sha256": "79a918a73b8f2f0eff7f57d32a0b8699e2d2b15d2c0dfa7ac51b8ef78a099643"},
    {"name": "R-10606i-1-26.pdf", "sha256": "e59623e11af3ac7138f513c5b7a3fe130a009af7041b17fd36b1510707e97e6c"},
    {"name": "IT540WEB-BC-2025-F.pdf", "sha256": "4a500da8ec82f6cad99a059d7cf25eccafb82962a53499f260baf29238ad8627"},
)


def _sum(name, values):
    total = Decimal("0")
    for key, v in values.items():
        amt = money(v)
        if amt < 0:
            raise LaScheduleError(f"{name} line {key} cannot be negative.")
        total += amt
    return total


def _rounded_ratio(numerator, denominator):
    if denominator == 0:
        return Decimal("0.00")
    return (Decimal(numerator) * Decimal("100") / Decimal(denominator)).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP)


def _rounded_dollars(value):
    return int(Decimal(value).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def credit_for_taxes_paid_to_other_states(*, income_base, line8, line9d, taxable_income,
                                          louisiana_tax, states) -> dict:
    """Calculate the 2025 R-10606 worksheet and Schedule C lines 1A/1B.

    `income_base` is IT-540 line 7, or Schedule E line 1 where the instructions say
    to use that value. Each state row requires a reviewed `eligible=True` determination
    that the other state does not allow the relevant nonresident credit.
    """
    with localcontext(arithmetic_context()):
        return _credit_for_taxes_paid_to_other_states(
            income_base=income_base, line8=line8, line9d=line9d,
            taxable_income=taxable_income, louisiana_tax=louisiana_tax, states=states)


def _credit_for_taxes_paid_to_other_states(*, income_base, line8, line9d, taxable_income,
                                           louisiana_tax, states) -> dict:
    values = {}
    for key, value in (("income_base", income_base), ("line8", line8), ("line9d", line9d),
                       ("taxable_income", taxable_income), ("louisiana_tax", louisiana_tax)):
        if type(value) is not int or value < 0:
            raise LaScheduleError(f"{key} must be a nonnegative whole-dollar amount.")
        values[key] = value
    if type(states) is not list or not 1 <= len(states) <= 14:
        raise LaScheduleError("R-10606 requires one through fourteen state rows per worksheet.")
    deductions = values["line8"] + values["line9d"]
    total_income = 0
    total_other_tax = 0
    total_credit = 0
    seen = set()
    rows = []
    for index, row in enumerate(states, 1):
        if type(row) is not dict or set(row) != {"state", "income", "net_tax_paid", "eligible"}:
            raise LaScheduleError(f"R-10606 row {index} requires state, income, net_tax_paid and eligible.")
        state = row["state"]
        if type(state) is not str or len(state.strip()) != 2 or state.strip().upper() in seen:
            raise LaScheduleError(f"R-10606 row {index} must have a unique two-letter state code.")
        state = state.strip().upper()
        seen.add(state)
        if type(row["eligible"]) is not bool or row["eligible"] is not True:
            raise LaScheduleError(f"R-10606 row {index} requires reviewed eligibility under La. R.S. 47:33.")
        income, other_tax = row["income"], row["net_tax_paid"]
        if type(income) is not int or income <= 0 or type(other_tax) is not int or other_tax < 0:
            raise LaScheduleError(f"R-10606 row {index} amounts must be nonnegative whole dollars.")
        total_income += income
        if total_income > values["income_base"]:
            raise LaScheduleError("Total other-state income exceeds the applicable Louisiana income base.")

        ratio_income = _rounded_ratio(income, values["income_base"])
        deduction_allocation = _rounded_dollars(Decimal(deductions) * ratio_income / Decimal("100"))
        taxable_attributable = income - deduction_allocation
        if taxable_attributable < 0:
            raise LaScheduleError(f"R-10606 row {index} deductions exceed state-attributable income.")
        ratio_taxable = _rounded_ratio(taxable_attributable, values["taxable_income"])
        louisiana_tax_on_state_income = _rounded_dollars(
            Decimal(values["louisiana_tax"]) * ratio_taxable / Decimal("100"))
        credit = min(louisiana_tax_on_state_income, other_tax)
        total_other_tax += other_tax
        total_credit += credit
        rows.append({"line": index, "state": state, "column2_income": income,
                     "column3_income_ratio_percent": f"{ratio_income:.2f}",
                     "column4_deductions": deduction_allocation,
                     "column5_taxable_income": taxable_attributable,
                     "column6_taxable_income_ratio_percent": f"{ratio_taxable:.2f}",
                     "column7_louisiana_tax": louisiana_tax_on_state_income,
                     "column8_net_tax_paid": other_tax, "column9_credit": credit})
    return {"line1a": total_other_tax, "line1b": total_credit,
            "rows": rows, "sources": R10606_SOURCES,
            "source_review_required": True}


def rollup(*, schedule_c=None, schedule_f=None, schedule_i=None, schedule_j=None,
           schedule_c_other_state=None) -> dict:
    """Each argument is a dict of printed line keys to amounts. Returns IT-540 lines 12, 17, 21, 26."""
    c = {} if schedule_c is None else schedule_c
    f = {} if schedule_f is None else schedule_f
    i = {} if schedule_i is None else schedule_i
    j = {} if schedule_j is None else schedule_j
    if any(type(rows) is not dict for rows in (c, f, i, j)):
        raise LaScheduleError("Louisiana credit schedules must be line-keyed dictionaries.")
    c_allowed = ("1A", "1B", "2", "3", "4", "5")
    c_keys = {k: v for k, v in c.items() if k in ("1B", "2", "3", "4", "5")}
    f_keys = {k: v for k, v in f.items() if k in ("1", "2", "3", "4", "5", "6", "7", "8")}
    i_keys = {k: v for k, v in i.items() if k in ("1", "2", "3", "4", "5")}
    j_keys = {k: v for k, v in j.items() if k in tuple(str(n) for n in range(2, 16))}
    for name, given, allowed in (("Schedule C", c, c_allowed), ("Schedule F", f, tuple(str(n) for n in range(1, 9))),
                                 ("Schedule I", i, tuple(str(n) for n in range(1, 6))),
                                 ("Schedule J", j, tuple(str(n) for n in range(2, 16)))):
        extra = set(given) - set(allowed)
        if extra:
            raise LaScheduleError(f"{name} has lines outside the printed total: {sorted(extra)}")
    line1a = f"{money(c.get('1A', '0')):.2f}"
    if money(line1a) < 0:
        raise LaScheduleError("Schedule C line 1A cannot be negative.")
    if schedule_c_other_state is not None:
        if type(schedule_c_other_state) is not dict or not {"line1a", "line1b"}.issubset(schedule_c_other_state):
            raise LaScheduleError("R-10606 result with line1a and line1b is required.")
        computed_1a = schedule_c_other_state["line1a"]
        computed_1b = schedule_c_other_state["line1b"]
        if type(computed_1a) is not int or type(computed_1b) is not int or min(computed_1a, computed_1b) < 0:
            raise LaScheduleError("R-10606 line totals must be nonnegative whole dollars.")
        if "1A" in c and money(c["1A"]) != money(str(computed_1a)):
            raise LaScheduleError("Schedule C line 1A differs from R-10606 total net tax paid.")
        if "1B" in c and money(c["1B"]) != money(str(computed_1b)):
            raise LaScheduleError("Schedule C line 1B differs from R-10606 total credit.")
        c_keys["1B"] = str(computed_1b)
        line1a = f"{computed_1a:.2f}"
    return {"it540_line12": f"{_sum('Schedule C', c_keys):.2f}",
            "it540_line17": f"{_sum('Schedule F', f_keys):.2f}",
            "it540_line21": f"{_sum('Schedule J', j_keys):.2f}",
            "it540_line26": f"{_sum('Schedule I', i_keys):.2f}",
            "schedule_c_line1a": line1a}
