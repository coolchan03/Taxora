"""Virginia 2025 Form 770, fiduciary income tax return, Schedules 1 to 4.

Sources (pinned in data/va-2025-sources-sha256.json): 770-2025.pdf, 770i-2025.pdf (the rate schedule equals the Form 760 schedule).
  Schedule 1: 3 = 1 + 2(a) or 1 - 2(b); 4 = 2%, 3%, 5% and 5.75% brackets; 5 = 5(a) to 5(n); 13 and 14 settle lines 6, 7 and 12.
  Schedule 2 (nonresident): net Virginia income is shared by federal distributable net income; 5 and 6 take the lesser of the federal and Virginia
  shares; 8 = 6 - 7. Schedule 3: 11 = 5 - 10. Schedule 4: line 1 / line 2 (nonresident: line 2 / line 1), to 0.1%, at most 100%.
Readings: percentages of Schedule 2 are kept to 0.01%, the larger share takes the rounding.
Refused: unreviewed input, Schedule 2 on a resident return, nonrefundable credits above the tax, line 11 above the overpayment.
Entered, not computed: Form 760C, penalties and interest, credit worksheets, conformity amounts. Not built: Schedule 5 (beneficiary statement).
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import Sheet, ZERO, form_lines, nonneg, signed, split, whole
from taxora.entry_state_tables import grid
from taxora.release_scope import require_state_package
from taxora.state_va_form760 import tax_rate_schedule
from .diagnostics import refuse

ENTRY_CHOICES = {"residency": ("resident", "nonresident")}
ENTRY_TABLES = {
    "virginia_income": grid((("1", "Income from Virginia sources"), ("2", "Federal deductions on that income")), ("a", "Distributable"),
                            ("b", "Not distributable")),
    "distributable_net_income": form_lines("a Beneficiaries; b Fiduciary"),
    "modifications": form_lines("1 Other states' interest; 2 Income taxes deducted; 3 Conformity additions; 4 Other additions; 6 U.S. obligations;"
                                " 7 State tax refunds; 8 Conformity subtractions; 9 Other subtractions"),
    "other_state": form_lines("1 Taxable income in the other state; 3 Tax paid to the other state"),
    "payments": form_lines("5a Withholding; 5b Estimated payments; 5c Extension payments; 5n Pass-through entity tax credit; 8 Form 760C or 760F;"
                           " 9 Penalty; 10 Interest; 11 Credit to 2026"),
    "credits": form_lines("5e Neighborhood assistance; 5f Enterprise zone; 5g Major business facility; 5h Historic rehabilitation; 5i Barge and rail;"
                          " 5j Qualified equity; 5k Land preservation; 5l Worker training; 5m Housing opportunity")}
ENTRY_CAPTIONS = {"virginia_income": "Schedule 2 lines 1 and 2 (nonresident)", "distributable_net_income": "Schedule 2 federal distributable net income",
                  "exemption": "Schedule 2 federal exemption", "modifications": "Schedule 3 fiduciary's modifications",
                  "other_state": "Schedule 4 credit for another state"}


def compute_770(*, residency="resident", federal_taxable_income="0", virginia_income=None, distributable_net_income=None, exemption=0, modifications=None,
                other_state=None, credits=None, payments=None, reviewed=False):
    require_state_package("VA")
    p = "Virginia Form 770"
    if not reviewed:
        raise refuse('State VA Form770', 'n/a', f"{p} input must be reviewed.", f"{p} input must be reviewed.")
    if residency not in ENTRY_CHOICES["residency"]:
        raise refuse('State VA Form770', 'n/a', f"{p}: residency must be resident or nonresident.", f"{p}: residency must be resident or nonresident.")
    resident = residency == "resident"
    if resident == bool(virginia_income or distributable_net_income or exemption):
        raise refuse('State VA Form770', 'n/a', f"{p}: Schedule 2 is needed for a nonresident return, and only then.", f"{p}: Schedule 2 is needed for a nonresident return, and only then.")
    s, b, c, d = Sheet(p), Sheet(p + " Schedule 2", "b"), Sheet(p + " Schedule 3", "c"), Sheet(p + " Schedule 4", "d")
    if resident:
        s["1"] = signed(federal_taxable_income)
    else:
        if signed(federal_taxable_income):
            raise refuse('State VA Form770', '1', f"{p}: a nonresident return takes line 1 from Schedule 2.", f"{p}: a nonresident return takes line 1 from Schedule 2.")
        b.columns(virginia_income, {"1": "ab", "2": "ab"}, ("1",))
        b.total("3a", "1a -2a")
        b.total("3b", "1b -2b")
        shares = Sheet(p + " Schedule 2").typed(distributable_net_income, "a b", label="line 4")
        parts = split(b["b3a"], [shares("a"), shares("b")], lambda v: v.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
        if b["b3a"] and not parts:
            raise refuse('State VA Form770', '4', f"{p} Schedule 2 line 4: enter the federal distributable net income.", f"{p} Schedule 2 line 4: enter the federal distributable net income.")
        for k, (percent, amount) in zip("ab", parts):
            b[f"b4{k}2"], b[f"b4{k}3"], b[f"b4{k}4"] = shares(k), percent, amount
        b["b4b5"] = b["b4c5"] = b["b3b"]
        b.total("4c2", "4a2 4b2")
        b.total("4c4", "4a4 4b4")
        b["b5"], b["b7"] = min(b("4a4"), b("4a2")), nonneg(p, "exemption", exemption)
        b["b6"] = min(b("4b4"), b("4b2")) + b["b3b"]
        s["1"] = b.total("8", "6 -7")
    c.typed(modifications, "1 2 3 4 6 7 8 9", label="line")
    c.total("5", "1 2 3 4")
    c.total("10", "6 7 8 9")
    net = c.total("11", "5 -10")
    s["2a" if net >= 0 else "2b"], s["2fa"], s["2fs"] = abs(net), c("3"), c("8")
    s.total("3", "1 2a -2b")
    income = max(s["3"], ZERO)
    s["4"] = tax_rate_schedule(income)
    if other_state:
        d.typed(other_state, "1 3", label="line")
        d["d2"], d["d4"] = income, s["4"]
        top, bottom, base, limit = (d("1"), income, s["4"], d("3")) if resident else (income, d("1"), d("3"), s["4"])
        share = min(top / bottom, Decimal(1)) if bottom else ZERO
        d["d5"] = (share * 100).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
        d["d6"] = whole(base * d["d5"] / 100)
        s["5d"] = d["d7"] = min(limit, d["d6"])
    s.typed(credits, " ".join("5" + k for k in "efghijklm"), label="credit line")
    if sum((s("5" + k) for k in "defghijklm"), ZERO) > s["4"]:
        raise refuse('State VA Form770', '4', f"{p}: the nonrefundable credits cannot be more than the tax on line 4.", f"{p}: the nonrefundable credits cannot be more than the tax on line 4.")
    s.typed(payments, "5a 5b 5c 5n 8 9 10 11", label="payment line")
    s.total("5", " ".join("5" + k for k in "abcdefghijklmn"))
    s.total("6", "4 -5", least=0)
    s.total("7", "5 -4", least=0)
    if s("11") > s["7"]:
        raise refuse('State VA Form770', '11', f"{p} line 11 cannot be more than the overpayment.", f"{p} line 11 cannot be more than the overpayment.")
    s.total("12", "8 9 10 11")
    s.total("13", "6 12 -7", least=0)
    s.total("14", "7 -12", least=0)
    return {**s, **b, **c, **d}
