"""Alaska 2025 corporation net income tax from the statute. UNVERIFIED LAYOUT: Forms 6000 and 6100 could not be opened (tax.alaska.gov answered 403).

Source, read 2026-12-23 at akleg.gov (cited, not pinned): AS 43.20.011(e) (rate table), AS 43.19.010 art. IV.9 (property, payroll and sales
factors, equally weighted). Alaska has no individual income tax (AS 43.20.012).
Reading: a loss is deducted after apportionment.
Refused: unreviewed input, credits above the tax, a factor without an amount everywhere when another factor is entered.
Not built: oil and gas corporations, combined groups, the 4.5% alternative tax on capital gains, 18% of the federal minimum tax and federal-based
  credits (AS 43.20.021), and the list of adjustments (entered as totals).
"""
from decimal import Decimal

from taxora._state_corporation_law import CAPTIONS, brackets, factor, finish, label, less_loss, start
from taxora._state_lines import nonneg, whole
from taxora.release_scope import require_state_package
from .diagnostics import refuse

RATES = ((0, 0, "0"), (25000, 0, "0.02"), (49000, 480, "0.03"), (74000, 1230, "0.04"), (99000, 2230, "0.05"), (124000, 3480, "0.06"),
         (148000, 4920, "0.07"), (173000, 6670, "0.08"), (198000, 8670, "0.09"), (222000, 10830, "0.094"))
ENTRY_CAPTIONS = CAPTIONS


def compute_ak_corporate(*, federal_taxable_income="0", additions=0, subtractions=0, property_in_state=0, property_everywhere=0, payroll_in_state=0,
                         payroll_everywhere=0, sales_in_state=0, sales_everywhere=0, loss_deduction=0, credits=0, payments=0, reviewed=False):
    require_state_package("AK")
    p = "Alaska corporation net income tax"
    s = start(p, reviewed, federal_taxable_income, additions, subtractions)
    pairs = (("property", property_in_state, property_everywhere), ("payroll", payroll_in_state, payroll_everywhere),
             ("sales", sales_in_state, sales_everywhere))
    entered = [nonneg(p, f"{name} everywhere", b) > 0 for name, _, b in pairs]
    if any(entered) and not all(entered):
        raise refuse('State AK Corporate', 'n/a', f"{p}: enter property, payroll and sales everywhere; a missing factor is not built.", f"{p}: enter property, payroll and sales everywhere; a missing factor is not built.")
    for name, a, b in pairs:
        s[name + "_factor"] = factor(p, a, b, name)
    s["apportionment_factor"] = (sum(s[name + "_factor"] for name, _, _ in pairs) / 3).quantize(Decimal("0.000001"))
    s["apportioned_income"] = whole(s["net_income"] * s["apportionment_factor"])
    less_loss(p, s, "taxable_income", s["apportioned_income"], loss_deduction)
    return {**finish(p, s, brackets(RATES, s["taxable_income"]), 0, credits, payments),
            "verification": label("Alaska", "Form 6000", "AS 43.20.011(e), 43.19.010")}
