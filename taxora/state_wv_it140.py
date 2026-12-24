"""West Virginia 2025 Form IT-140 (full-year resident): lines 1-28.

Sources (pinned in data/wv-2025-sources-sha256.json): the 2025 Personal Income Tax booklet (IT-140 and instructions), the 2025 Tax Rate Schedules and the 2025 Tax Table.
  Line 4 = 1 + 2 - 3; line 6 = total exemptions x $2,000, or $500 when box (e) is zero; line 7 = line 4 - lines 5 and 6, not below zero;
  line 10 = line 8 - line 9 (credits cannot exceed line 8). Amounts are whole dollars.
  Line 8: filing status married filing separately always uses Rate Schedule II. Other statuses use the Tax Table below $100,000 and Rate Schedule I at $100,000 or more.
  Rate Schedule I: 2.22% under $10,000; $222.00 + 2.96% over $10,000 to $25,000; $666.00 + 3.33% over $25,000 to $40,000; $1,165.50 + 4.44% over $40,000 to $60,000;
  $2,053.50 + 4.82% over $60,000. Rate Schedule II is the same rates on half-size brackets (5,000 / 12,500 / 20,000 / 30,000; $111.00, $333, $582.75, $1,026.75).
  The Tax Table has 1,702 contiguous rows from $25 to $100,000 (data/wv-2025-tax-table.json); each row's tax equals Rate Schedule I at the row midpoint, rounded half up.
  Lines 11-28 (printed 2025 IT-140 pages 1-2 and line instructions): 14 = 10 + 11 + 12 penalty IT-210 + 13 use tax;
  23 = 15 withholding + 16 estimated/extended payments + 17 adoption credit + 18 senior credit + 19 homestead credit + 20 Build WV credit +
  21 property tax adjustment credits + 22 paid with original; 24 = 14 - 23 when positive (balance due); 25 = 23 - 14 when positive (overpayment);
  28 refund = 25 - 26 donations - 27 credit to 2026 estimated tax. Lines 11 and 22 are amended-return entries only.
  Part-year and nonresident: line 8 is the Schedule A Part I line 4 tax (taxora/state_wv_schedules.py).
Refused (ValueError): part-year/nonresident without that tax, taxable income from $1 to $24 (the table starts at $25), filing status outside 1-5,
negative inputs, credits above tax, lines 11 or 22 on an original return, refundable credits/donations that exceed the overpayment, an unreviewed input.
Entered, not computed: Schedule M additions (line 2) and subtractions (line 3), the low-income earned income exclusion (line 5), credits (Tax Credit Recap, SCTC-A, NFA-1, HEPTC-1, PVA-2, property tax credits), the IT-210 penalty (unless the IT-210 is given as it210, state_wv_it210) and Schedule UT use tax.
Schedules M, A, E, HEPTC-1, UT and the recap are in taxora/state_wv_schedules.py. Not built: Schedule SCTC-A, the IT-210 Part II annualized worksheet (its line 19 is entered), direct deposit fields.
"""
import json
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

from taxora.money import money
from taxora.release_scope import require_state_package

_TABLE = Path(__file__).resolve().parent.parent / "data" / "wv-2025-tax-table.json"
_ROWS = None


def _w(v):
    return v.quantize(Decimal("1"), rounding=ROUND_HALF_UP)


def _bands(mfs):
    if mfs:
        return ((5000, Decimal("0"), None), (12500, Decimal("111.00"), 5000), (20000, Decimal("333"), 12500),
                (30000, Decimal("582.75"), 20000), (None, Decimal("1026.75"), 30000))
    return ((10000, Decimal("0"), None), (25000, Decimal("222.00"), 10000), (40000, Decimal("666.00"), 25000),
            (60000, Decimal("1165.50"), 40000), (None, Decimal("2053.50"), 60000))


RATES = (Decimal("0.0222"), Decimal("0.0296"), Decimal("0.0333"), Decimal("0.0444"), Decimal("0.0482"))


def rate_schedule_tax(taxable_income, mfs=False):
    require_state_package("WV")
    x = Decimal(taxable_income)
    if x <= 0:
        return Decimal(0)
    for i, (upper, base, over) in enumerate(_bands(mfs)):
        if upper is None or x < upper:
            return _w(base + (x if over is None else x - over) * RATES[i])
    raise AssertionError("unreachable")


def tax_table_tax(taxable_income):
    require_state_package("WV")
    global _ROWS
    x = Decimal(taxable_income)
    if x == 0:
        return Decimal(0)
    if _ROWS is None:
        _ROWS = json.loads(_TABLE.read_text())
    for low, high, tax in _ROWS:
        if low <= x < high:
            return Decimal(tax)
    raise ValueError("West Virginia IT-140 taxable income from $1 to $24 is not covered by the tax table.")


def _a(label, v):
    m = money(v)
    if m < 0:
        raise ValueError(f"West Virginia IT-140 {label} cannot be negative.")
    return m


def compute_it140(*, filing_status, federal_agi, additions="0", subtractions="0", low_income_exclusion="0",
                  total_exemptions=0, credits="0", prior_overpayment="0", penalty_it210="0", use_tax="0",
                  withholding="0", estimated_payments="0", adoption_credit="0", senior_credit="0",
                  homestead_credit="0", build_wv_credit="0", property_tax_credits="0", paid_original="0",
                  donations="0", credit_next_year="0", amended_return=False, part_year_or_nonresident=False,
                  schedule_a_tax=None, it210=None, reviewed=False):
    require_state_package("WV")
    if not reviewed:
        raise ValueError("West Virginia IT-140 input must be reviewed.")
    if part_year_or_nonresident and schedule_a_tax in (None, ""):
        raise ValueError("West Virginia IT-140 part-year and nonresident returns need the Schedule A Part I line 4 tax. Fill Schedule A first.")
    if schedule_a_tax not in (None, "") and not part_year_or_nonresident:
        raise ValueError("West Virginia IT-140 Schedule A tax is only for a part-year or nonresident return.")
    if filing_status not in (1, 2, 3, 4, 5):
        raise ValueError("West Virginia IT-140 filing status must be 1 (single), 2 (head of household), 3 (joint), 4 (separate) or 5 (widow[er]).")
    if isinstance(total_exemptions, bool) or not isinstance(total_exemptions, int) or total_exemptions < 0:
        raise ValueError("West Virginia IT-140 total exemptions must be a non-negative whole number.")
    l1 = money(federal_agi)
    l2, l3, l5, cr = _a("line 2", additions), _a("line 3", subtractions), _a("line 5", low_income_exclusion), _a("credits", credits)
    l4 = l1 + l2 - l3
    l6 = Decimal(total_exemptions) * 2000 if total_exemptions else Decimal(500)
    l7 = max(Decimal(0), _w(l4 - l5 - l6))
    if part_year_or_nonresident:
        l8 = _w(_a("Schedule A tax", schedule_a_tax))
    elif filing_status == 4 or l7 >= 100000:
        l8 = rate_schedule_tax(l7, mfs=filing_status == 4)
    else:
        l8 = tax_table_tax(l7)
    if cr > l8:
        raise ValueError("West Virginia IT-140 credits (line 9) cannot exceed line 8.")
    l10 = l8 - cr
    l11 = _a("line 11", prior_overpayment)
    l12 = _a("line 12", penalty_it210)
    l13 = _a("line 13", use_tax)
    l15 = _a("line 15", withholding)
    l16 = _a("line 16", estimated_payments)
    l17 = _a("line 17", adoption_credit)
    l18 = _a("line 18", senior_credit)
    l19 = _a("line 19", homestead_credit)
    l20 = _a("line 20", build_wv_credit)
    l21 = _a("line 21", property_tax_credits)
    l22 = _a("line 22", paid_original)
    if (l11 or l22) and not amended_return:
        raise ValueError("West Virginia IT-140 lines 11 and 22 (amended return entries) are only allowed on an amended return.")
    form210 = None
    if it210 is not None:
        from taxora.state_wv_it210 import compute_it210
        given = {**it210}
        if set(given) & {"line1", "line2", "line4", "estimated_payments_total"}:
            raise ValueError("West Virginia IT-210 takes its tax, credits, withholding and estimates from this IT-140.")
        if l12:
            raise ValueError("West Virginia IT-140 line 12: enter the penalty or the IT-210, not both.")
        form210 = compute_it210(line1=l8, line2=cr + l17 + l18 + l19 + l20 + l21, line4=l15, estimated_payments_total=l16, **given)
        l12 = form210["penalty"]
    l14 = l10 + l11 + l12 + l13
    l23 = l15 + l16 + l17 + l18 + l19 + l20 + l21 + l22
    l24 = max(Decimal(0), l14 - l23)
    l25 = max(Decimal(0), l23 - l14)
    l26 = _a("line 26", donations)
    l27 = _a("line 27", credit_next_year)
    if l26 + l27 > l25:
        raise ValueError("West Virginia IT-140 donations (line 26) and credit to 2026 (line 27) cannot exceed the line 25 overpayment.")
    l28 = l25 - l26 - l27
    f = lambda d: Decimal(d).quantize(Decimal("0.00"))
    return {"e": Decimal(total_exemptions), "line1": f(l1), "line2": f(l2), "line3": f(l3), "line5": f(l5), "line4": f(l4), "line6": f(l6), "line7": f(l7), "line8": f(l8), "line9": f(cr), "line10": f(l10),
            "line11": f(l11), "line12": f(l12), "line13": f(l13), "line14": f(l14), "line15": f(l15),
            "line16": f(l16), "line17": f(l17), "line18": f(l18), "line19": f(l19), "line20": f(l20),
            "line21": f(l21), "line22": f(l22), "line23": f(l23), "line24": f(l24), "line25": f(l25),
            "line26": f(l26), "line27": f(l27), "line28": f(l28), **({"it210": form210} if form210 else {})}


from taxora.entry_state_tables import record as _record, tuples as _tuples  # noqa: E402

_COLS = _record(("a", "April 15"), ("b", "June 15"), ("c", "September 15"), ("d", "January 15"))
ENTRY_TABLES = {**globals().get("ENTRY_TABLES", {}), "it210": _record(
    ("prior_year_tax", "Part I line 7: prior year tax after credits"),
    ("farmer", "Qualified farmer (two-thirds of gross income from farming)", "bool"),
    ("return_paid_on", "Date the return was filed with its balance (YYYY-MM-DD)"),
    ("short_method", "Part III, short method", _record(("equal_payments", "Four equal estimates on the due dates", "bool"),
                                                       ("days_paid_early", "Days the line 5 amount was paid before April 15", "count"))),
    ("regular_method", "Part IV, regular method", _record(
        ("estimated_payments", "Line 2: estimates paid in each period", _COLS),
        ("withheld", "Box 11: tax withheld in each period", _COLS),
        ("annualized_installments", "Part II line 19", _COLS),
        ("later_payments", "Payments after a due date", _tuples(("date", "Date (YYYY-MM-DD)"), ("amount", "Amount"))))))}
