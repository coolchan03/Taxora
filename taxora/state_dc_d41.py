"""District of Columbia 2025 Form D-41, fiduciary income tax return, with Calculations A, B and C.

Sources (pinned in data/dc-2025-sources-sha256.json): 2025_D41b.pdf (form), 2025_D41_Book.pdf (Calculations A to C on page 8).
  3 = 1 + 2a + 2b; 6 = 3 - 5; 13 = 6 - (7 to 11), 11 = $100 for a trust; 14 = the rate schedule; 17 = 14 - 15 - 16a - 16b; 22 = 18a to 20.
  When line 6 is zero or a loss the rest of the income part is left blank and the tax is zero.
Refused: unreviewed input, a line 4a deferral above line 2a, a credit on line 15 above line 14, a 2026 credit above the overpayment.
Readings: refunds on an original return (line 21) reduce the payments when an amended return is settled; the form only says not to add them.
"""
from decimal import Decimal

from taxora._state_lines import Sheet, ZERO, form_lines, signed, whole
from taxora.release_scope import require_state_package
from taxora.state_dc_d40 import SCHEDULE
from .diagnostics import refuse

ENTITIES = ("estate", "simple trust", "complex trust")
ENTRY_CHOICES = {"entity": ENTITIES}
ENTRY_TABLES = {
    "adjustments": form_lines("2a Opportunity fund gain deferred on the federal return; aa Franchise tax, business income; ab Franchise tax, rental and partnership;"
                              " ac S corporation deductions; ad Lump-sum distributions (Form 4972); ae Bonus depreciation; 4a DC approved opportunity fund gain;"
                              " ba U.S. interest; bb Social security and tier 1 railroad; bc Income taxed on a DC franchise return"),
    "deductions": form_lines("7 Interest; 8 Taxes less state and DC franchise taxes; 9 Distributions to beneficiaries; 10 Other deductions"),
    "credits": form_lines("15 Taxes paid to other states; 16a Low-income housing credit; 16b Housing provider credit"),
    "payments": form_lines("18a Tax withheld; 18b Estimated payments; 19 Paid with extension; 20 Paid with original return; 21 Refund on original return;"
                           " 24 Applied to 2026")}
ENTRY_CAPTIONS = {"federal_total_income": "Line 1 federal total income"}


def compute_d41(*, entity="estate", federal_total_income="0", adjustments=None, deductions=None, credits=None, payments=None, reviewed=False):
    require_state_package("DC")
    p = "DC D-41"
    if not reviewed:
        raise refuse('State DC D41', 'n/a', f"{p} input must be reviewed.", f"{p} input must be reviewed.")
    if entity not in ENTITIES:
        raise refuse('State DC D41', 'n/a', f"{p}: the entity must be one of " + ", ".join(ENTITIES) + ".", f"{p}: the entity must be one of " + ", ".join(ENTITIES) + ".")
    s = Sheet(p)
    s["1"] = signed(federal_total_income)
    s.typed(adjustments, "2a aa ab ac ad ae 4a ba bb bc", label="line")
    if s("4a") > s("2a"):
        raise refuse('State DC D41', '4a', f"{p} line 4a: only gain also included on line 2a can be deferred.", f"{p} line 4a: only gain also included on line 2a can be deferred.")
    s.total("af", "aa ab ac ad ae")
    s.total("bd", "ba bb bc")
    s["2b"], s["4b"] = s["af"], s["bd"]
    s.total("3", "1 2a 2b")
    s.total("5", "4a 4b")
    s.total("6", "3 -5")
    s["17"] = ZERO
    if s["6"] > 0:
        s.typed(deductions, "7 8 9 10", label="deduction line")
        s["11"] = ZERO if entity == "estate" else Decimal(100)
        s.total("12", "7 8 9 10 11")
        s.total("13", "6 -12")
        t = s["13"]
        s["14"] = next((whole(base + (t - over) * Decimal(rate)) for over, base, rate in SCHEDULE if t > over), ZERO)
        s.typed(credits, "15 16a 16b", label="credit line")
        if s("15") > s["14"]:
            raise refuse('State DC D41', '15', f"{p} line 15 cannot be more than line 14.", f"{p} line 15 cannot be more than line 14.")
        s.total("17", "14 -15 -16a -16b", least=0)
    s.typed(payments, "18a 18b 19 20 21 24", label="payment line")
    s.total("22", "18a 18b 19 20")
    balance = s["22"] - s("21") - s["17"]
    if balance >= 0:
        s["23"] = balance
    else:
        s["26"] = -balance
    if s("24") > s("23"):
        raise refuse('State DC D41', '24', f"{p} line 24 cannot be more than the overpayment.", f"{p} line 24 cannot be more than the overpayment.")
    s.total("25", "23 -24")
    return {**s, **{"minus" + n: "X" for n in ("1", "3", "6", "13") if s(n) < 0}}
