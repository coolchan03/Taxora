"""K-3 (Form 1065) Part VIII to Form 1118 Schedule C: tax deemed paid under section 960(a) for a subpart F income
group of a CFC held through a partnership.

Sources (pinned): i1065sk3--2025.pdf (Partner's Instructions for Schedule K-3, "Part VIII", Example 7 and the
"Example--Domestic Corporate Partner's Form 1118, Schedule C") and i1118--2025.pdf (Form 1118 Schedule C, columns 6, 7,
8(a), 9, 10: "multiply the amount in column 7 by the amount in column 9 ... This is the tax deemed paid computed
under section 960(a)"). Column 9 is "Divide column 8(a) by column 6" on the form.
  column 9 = column 8(a) / column 6 (both in functional currency; the K-3 Part VIII (ii) and (iii) columns);
  column 10 = column 7 (U.S. dollar current year taxes, K-3 column (iv)) x column 9.
Reproduced in the tests: Example 7: 50u / 100u = 0.500, 20 x 0.500 = 10; Form 1118 Example 1: 800,000u /
1,000,000u = 0.800, 50,000 x 0.800 = 40,000.
The pinned instructions don't say how many decimals column 9 carries, and a rounded ratio changes the credit, so
the ratio must be exact at three decimals (as in both examples) or the caller must enter the column 9 figure used.
Refused (ValueError): column 6 at or below zero; an inclusion above the CFC's net income (ratio over 1);
a negative amount; a ratio that isn't exact at three decimals without an entered column 9; an entered column 9 that
differs from the exact ratio by more than 0.0005; an unreviewed input set.
Not built: the tested income group (section 960(d), Form 1118 Schedule D), the qualified deficit and PTEP rules, Form
1116 / section 962 election, and the other Part VIII lines (1b-1m, 2-4).
"""
from decimal import ROUND_HALF_UP, Decimal

from taxora.money import CENT, money
from .diagnostics import refuse

THREE = Decimal("0.001")


def deemed_paid(*, column6_net_income, column7_taxes_usd, column8a_inclusion, column9_entered=None, reviewed=False):
    if reviewed is not True:
        raise refuse('K3 Part8 Deemed Paid', 'n/a', "K-3 Part VIII deemed paid requires an explicitly reviewed input set.", "K-3 Part VIII deemed paid requires an explicitly reviewed input set.")
    c6, c7, c8 = (money(v if isinstance(v, str) else str(v))
                  for v in (column6_net_income, column7_taxes_usd, column8a_inclusion))
    if min(c7, c8) < 0:
        raise refuse('K3 Part8 Deemed Paid', 'n/a', "K-3 Part VIII amounts cannot be negative.", "K-3 Part VIII amounts cannot be negative.")
    if c6 <= 0:
        raise refuse('K3 Part8 Deemed Paid', 'n/a', "K-3 Part VIII column 6 net income must be above zero to divide by.", "K-3 Part VIII column 6 net income must be above zero to divide by.")
    if c8 > c6:
        raise refuse('K3 Part8 Deemed Paid', 'n/a', "K-3 Part VIII inclusion cannot exceed the income group's net income.", "K-3 Part VIII inclusion cannot exceed the income group's net income.")
    exact = c8 / c6
    if column9_entered is None:
        if exact != exact.quantize(THREE):
            raise refuse('K3 Part8 Deemed Paid', 'n/a', "K-3 Part VIII column 9 isn't exact at three decimals and the pinned instructions "
                             "give no rounding rule; enter the column 9 ratio used.", "K-3 Part VIII column 9 isn't exact at three decimals and the pinned instructions "
                             "give no rounding rule; enter the column 9 ratio used.")
        col9 = exact
    else:
        if not isinstance(column9_entered, str):
            raise refuse('K3 Part8 Deemed Paid', 'n/a', "K-3 Part VIII column 9 must be an exact decimal string.", "K-3 Part VIII column 9 must be an exact decimal string.")
        col9 = Decimal(column9_entered)
        if abs(col9 - exact) > Decimal("0.0005") or col9 < 0 or col9 > 1:
            raise refuse('K3 Part8 Deemed Paid', 'n/a', "K-3 Part VIII entered column 9 doesn't match column 8(a) / column 6.", "K-3 Part VIII entered column 9 doesn't match column 8(a) / column 6.")
    return {"column9": col9, "column10": (c7 * col9).quantize(CENT, rounding=ROUND_HALF_UP)}
