"""Alabama 2025 Form 20C: Schedules B, C, D-1 and E.

Sources (pinned in data/al-2025-sources-sha256.json): 25f20c.pdf pages 2-3 and 25f20cinstr.pdf, "Instructions For Schedule B/C/D-1/E".
  Schedule B: column 5 = column 2 - column 3 - column 4; column 4 may not exceed the unused balance; losses carry forward at most 15 years, no carryback.
    The column 4 total goes to page 1 line 13 (compute_20c also limits it to line 12).
  Schedule C: column E = A - C, column F = B - D. Page 1 line 5 is the column E total shown as (income)/loss, so it is the negative of the
    sum of A - C; page 1 line 9 is the column F total as income/(loss).
  Schedule D-1: lines 8a and 8b total lines 1-7 (Alabama, everywhere); line 9 = 8a / 8b as a percentage. All entries positive.
  Schedule E: line 3 = 1 / 2; line 5 = 3 x 4 (consolidated filers only; separate filers enter line 6); line 8c = 8a + 8b; line 9 = 7 / 8c;
    line 10 = 6 x 9; line 12 = 10 - 11 (negative is a net refund). Line 12 goes to page 1 line 11a.
Readings: the instructions state no rounding or precision for percentages; ratios are kept at full precision and money is rounded half away
from zero to the cent at lines 5 and 10. The D-1 percentage is returned to 6 decimals. Losses on Schedule E lines 1 and 2 are entered as zero.
Refused (ValueError): unreviewed input, a loss year before 2010 (more than 15 years before 2025) or after 2024, column 3 + column 4 above
column 2, an empty or zero Schedule D-1 everywhere total, Alabama sales above everywhere sales, Schedule E line 8c of zero or less, a ratio
outside 0 to 1, consolidated lines given without all of lines 1, 2 and 4.
Not built: Schedule B-1 (acquired losses), Schedule D-2, the Schedule C expense proration and interest fraction, IRC 1552 workpapers.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

ZERO = Decimal("0.00")
SALES_LINES = tuple(str(n) for n in range(1, 8))


def _reviewed(label, reviewed):
    if not reviewed:
        raise refuse('State AL Form20C Schedules', 'n/a', f"Alabama Form 20C {label} input must be reviewed.", f"Alabama Form 20C {label} input must be reviewed.")


def _a(label, v):
    m = money(v)
    if m < 0:
        raise refuse('State AL Form20C Schedules', 'n/a', f"Alabama Form 20C {label} cannot be negative.", f"Alabama Form 20C {label} cannot be negative.")
    return m


def _cents(v):
    return v.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def schedule_b_nol(*, losses, reviewed=False):
    """`losses` rows: {'loss_year': int (year the loss year ended), 'loss': col 2, 'used_prior': col 3, 'used_now': col 4}."""
    require_state_package("AL")
    _reviewed("Schedule B", reviewed)
    rows, total = [], ZERO
    for r in losses:
        year = r.get("loss_year")
        if type(year) is not int or not 2010 <= year <= 2024:
            raise refuse('State AL Form20C Schedules', 'n/a', "Alabama Form 20C Schedule B column 1 loss year must be 2010 through 2024 (15-year carryforward).", "Alabama Form 20C Schedule B column 1 loss year must be 2010 through 2024 (15-year carryforward).")
        loss = _a("Schedule B column 2", r.get("loss", "0"))
        prior = _a("Schedule B column 3", r.get("used_prior", "0"))
        now = _a("Schedule B column 4", r.get("used_now", "0"))
        if prior + now > loss:
            raise refuse('State AL Form20C Schedules', 'n/a', "Alabama Form 20C Schedule B column 4 cannot exceed the unused balance of the loss.", "Alabama Form 20C Schedule B column 4 cannot exceed the unused balance of the loss.")
        rows.append({"loss_year": year, "2": loss, "3": prior, "4": now, "5": loss - prior - now})
        total += now
    rows.sort(key=lambda x: x["loss_year"])
    return {"rows": rows, "line13": total}


def schedule_c_nonbusiness(*, items, reviewed=False):
    """`items` rows: columns 'a', 'b' (gross income or loss, signed) and 'c', 'd' (related expense)."""
    require_state_package("AL")
    _reviewed("Schedule C", reviewed)
    col_e, col_f = ZERO, ZERO
    for r in items:
        unknown = set(r) - {"a", "b", "c", "d"}
        if unknown:
            raise refuse('State AL Form20C Schedules', 'n/a', f"Alabama Form 20C Schedule C has no column {', '.join(sorted(unknown))}.", f"Alabama Form 20C Schedule C has no column {', '.join(sorted(unknown))}.")
        col_e += money(r.get("a", "0")) - _a("Schedule C column C", r.get("c", "0"))
        col_f += money(r.get("b", "0")) - _a("Schedule C column D", r.get("d", "0"))
    return {"column_e": col_e, "column_f": col_f, "line5": -col_e if col_e else ZERO, "line9": col_f}


def schedule_d1_factor(*, alabama, everywhere, reviewed=False):
    """`alabama` and `everywhere` map Schedule D-1 lines '1'-'7' to receipts."""
    require_state_package("AL")
    _reviewed("Schedule D-1", reviewed)
    cols = []
    for name, data in (("Alabama", alabama), ("everywhere", everywhere)):
        unknown = sorted(set(data) - set(SALES_LINES))
        if unknown:
            raise refuse('State AL Form20C Schedules', 'see message', f"Alabama Form 20C Schedule D-1 has no enterable line {', '.join(unknown)}.", f"Alabama Form 20C Schedule D-1 has no enterable line {', '.join(unknown)}.")
        cols.append({k: _a(f"Schedule D-1 line {k} {name}", data.get(k, "0")) for k in SALES_LINES})
    al, ev = cols
    if any(al[k] > ev[k] for k in SALES_LINES):
        raise refuse('State AL Form20C Schedules', 'n/a', "Alabama Form 20C Schedule D-1 Alabama receipts cannot exceed everywhere receipts on any line.", "Alabama Form 20C Schedule D-1 Alabama receipts cannot exceed everywhere receipts on any line.")
    l8a, l8b = sum(al.values(), ZERO), sum(ev.values(), ZERO)
    if l8b == 0:
        raise refuse('State AL Form20C Schedules', '8b', "Alabama Form 20C Schedule D-1 line 8b is zero; line 9 cannot be computed.", "Alabama Form 20C Schedule D-1 line 8b is zero; line 9 cannot be computed.")
    l9 = (l8a * 100 / l8b).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
    return {"8a": l8a, "8b": l8b, "9": l9}


def schedule_e_fit(*, line7_alabama_income, line8a_adjusted_total_income, line8b_excluded_income="0",
                   line6_federal_tax=None, consolidated=False, line1_separate_income="0",
                   line2_group_positive_income="0", line4_consolidated_tax="0", line11_refunds="0", reviewed=False):
    require_state_package("AL")
    _reviewed("Schedule E", reviewed)
    out = {}
    if consolidated:
        if line6_federal_tax is not None:
            raise refuse('State AL Form20C Schedules', '6', "Alabama Form 20C Schedule E consolidated filers get line 6 from line 5; do not enter it.", "Alabama Form 20C Schedule E consolidated filers get line 6 from line 5; do not enter it.")
        l1 = _a("Schedule E line 1", line1_separate_income)
        l2 = _a("Schedule E line 2", line2_group_positive_income)
        l4 = _a("Schedule E line 4", line4_consolidated_tax)
        if l2 <= 0 or l1 > l2:
            raise refuse('State AL Form20C Schedules', '2', "Alabama Form 20C Schedule E line 2 must be positive and at least line 1.", "Alabama Form 20C Schedule E line 2 must be positive and at least line 1.")
        l5 = _cents(l4 * l1 / l2)
        out.update({"1": l1, "2": l2, "3": l1 / l2, "4": l4, "5": l5})
        l6 = l5
    else:
        if line6_federal_tax is None:
            raise refuse('State AL Form20C Schedules', '6', "Alabama Form 20C Schedule E line 6 federal income tax must be entered.", "Alabama Form 20C Schedule E line 6 federal income tax must be entered.")
        l6 = _a("Schedule E line 6", line6_federal_tax)
    l7 = money(line7_alabama_income)
    l8a = money(line8a_adjusted_total_income)
    l8b = _a("Schedule E line 8b", line8b_excluded_income)
    l8c = l8a + l8b
    if l8c <= 0 or not 0 <= l7 <= l8c:
        raise refuse('State AL Form20C Schedules', '9', "Alabama Form 20C Schedule E line 9 ratio (line 7 / line 8c) must be 0 to 1; review lines 7 and 8c.", "Alabama Form 20C Schedule E line 9 ratio (line 7 / line 8c) must be 0 to 1; review lines 7 and 8c.")
    l10 = _cents(l6 * l7 / l8c)
    l11 = _a("Schedule E line 11", line11_refunds)
    out.update({"6": l6, "7": l7, "8a": l8a, "8b": l8b, "8c": l8c, "9": l7 / l8c, "10": l10, "11": l11, "12": l10 - l11})
    return out
