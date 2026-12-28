"""Form 706-GS(T) (2025), Generation-Skipping Transfer Tax Return for Terminations: one Schedule A,
Part I lines 7-10, Part II lines 11-16, Part III lines 17-21 and Part IV lines 22-28, plus Part III
lines 6a1, 7, 8, 9 and 10a for that single schedule.

Sources (pinned, data/irs-2025-pdf-sha256.json):
  f706gst--2025.pdf (hash 02e2692b..., printed Rev. December 2025, "Use for terminations made after
    December 31, 2024"): Schedule A Part I line 7, Part II lines 11-16, Part III lines 17-21, Part IV
    lines 22-28, Part III lines 6a-10a.
  i706gst--2025.pdf (hash a1082c20...): Line 15 (percentage of expense), Line 25 (inclusion ratio is
    1 minus the applicable fraction, rounded to at least 0.001), Line 26 maximum tax rate table
    ("After December 31, 2012 ... 40%").

Computed for one schedule:
  line 8 = sum of Part I line 7 values; line 10 = line 8 + line 9 (line 9 = 0);
  line 12 = sum of Part II items; line 14 = line 12 + line 13 (line 13 = 0);
  line 16 = line 14 x line 15 (percent), rounded half-up to the cent;
  line 18 = sum of Part III items; line 20 = line 18 + line 19 (line 19 = 0); line 21 = line 16 + line 20;
  line 22 = line 10; line 23 = line 21; line 24 = line 22 - line 23 (taxable amount, must not be negative);
  line 25 = inclusion ratio (entered, 0 through 1, exactly three decimals);
  line 26 = 40% for a termination after December 31, 2012;
  line 27 = line 25 x line 26; line 28 = line 24 x line 27, rounded half-up to the cent.
  Part III: line 6a1 = line 28; line 7 = line 6a1 + line 6b (6b = 0); line 9 = max(line 7 - line 8, 0);
  line 10a = max(line 8 - line 7, 0).

Refused (ValueError), not built: any "Yes" answer on Part II lines 3-5 or Part I lines 1-3 and 6
(deemed allocation under section 2632, contributions not in the inclusion ratio, special QTIP election,
terminations not reported under section 2611(b), contributions since the last filing, non-explicit
trust, alternate valuation), more than one Schedule A, Part I line 9 and Part II line 13 and Part III
line 19 additional schedules, an inclusion ratio the caller has not computed to three decimals, and
terminations before 2013 (the Part IV table is not built for earlier rates). The inclusion ratio itself
(section 2632 allocation rules, Part V line 29) is entered by the reviewer, not derived here.
"""
import datetime
from decimal import Decimal, ROUND_HALF_UP, localcontext

from taxora.money import arithmetic_context, money
from .diagnostics import refuse

ZERO = Decimal("0.00")
HUNDRED = Decimal("100")
MAX_RATE_AFTER_2012 = Decimal("0.40")  # i706gst--2025 Line 26 table
FIRST_RATE_YEAR = 2013
REFUSED_FLAGS = (
    "deemed_allocation",          # Part I line 1
    "unreported_contributions",   # Part I line 2
    "special_qtip",               # Part I line 3
    "alternate_valuation",        # Part I line 6
    "contributions_since_last",   # Part II line 3
    "unreported_terminations",    # Part II line 4
    "not_explicit_trust",         # Part II line 5
)
SOURCES = {
    "f706gst--2025.pdf": "02e2692bd45c688f6f505b2d3e4e80bfdfd8055b1283d40f4dad4777a6306d1e",
    "i706gst--2025.pdf": "a1082c204c40ceb78c96a91a9c9fae2f640881b09c0cfc3c8bbe2d9dc34ff264",
}


def _money_value(text, label):
    if isinstance(text, Decimal):
        text = str(text)
    try:
        value = money(str(text))
    except ValueError:
        raise refuse('Form 706', 'n/a', f"Form 706-GS(T) {label} must be a dollar amount with at most two cents.", f"Form 706-GS(T) {label} must be a dollar amount with at most two cents.")
    if value < ZERO:
        raise refuse('Form 706', 'n/a', f"Form 706-GS(T) {label} cannot be negative.", f"Form 706-GS(T) {label} cannot be negative.")
    return value


def _percent(text):
    try:
        value = Decimal(str(text))
    except Exception:
        raise refuse('Form 706', '15', "Form 706-GS(T) Part II line 15 must be a percentage from 0 through 100.", "Form 706-GS(T) Part II line 15 must be a percentage from 0 through 100.")
    if not value.is_finite() or value < ZERO or value > HUNDRED or value.as_tuple().exponent < -4:
        raise refuse('Form 706', '15', "Form 706-GS(T) Part II line 15 must be a percentage from 0 through 100 "
                         "with at most four decimals.", "Form 706-GS(T) Part II line 15 must be a percentage from 0 through 100 "
                         "with at most four decimals.")
    return value


def _inclusion_ratio(text):
    try:
        value = Decimal(str(text))
    except Exception:
        raise refuse('Form 706', '25', "Form 706-GS(T) line 25 inclusion ratio must be entered as a decimal.", "Form 706-GS(T) line 25 inclusion ratio must be entered as a decimal.")
    if not value.is_finite() or value < ZERO or value > Decimal("1") \
            or value.as_tuple().exponent != -3:
        raise refuse('Form 706', '25', "Form 706-GS(T) line 25 inclusion ratio must be from 0 through 1 with "
                         "exactly three decimals (instructions: round to at least 0.001).", "Form 706-GS(T) line 25 inclusion ratio must be from 0 through 1 with "
                         "exactly three decimals (instructions: round to at least 0.001).")
    return value


def _termination_date(text):
    try:
        d = datetime.date.fromisoformat(str(text))
    except ValueError:
        raise refuse('Form 706', 'n/a', "Form 706-GS(T) termination date must be YYYY-MM-DD.", "Form 706-GS(T) termination date must be YYYY-MM-DD.")
    if d.year < FIRST_RATE_YEAR:
        raise refuse('Form 706', 'n/a', "Form 706-GS(T) terminations before 2013 need the older maximum-rate table; "
                         "not built, refused.", "Form 706-GS(T) terminations before 2013 need the older maximum-rate table; "
                         "not built, refused.")
    return d


def _sum_items(items, key, label):
    total = ZERO
    for item in items or []:
        total += _money_value(item[key], label)
    return total


def schedule_a(*, termination_date, value_items, general_expenses=(), specific_expenses=(),
               allocation_percent, inclusion_ratio, payments="0.00", reviewed,
               additional_schedules=0, **flags):
    """Compute one Form 706-GS(T) Schedule A and the Part III tax lines for it.

    value_items: list of {"description", "value"} (Part I line 7, column (e)).
    general_expenses: list of {"description", "amount"} (Part II line 11, column (c)).
    specific_expenses: list of {"description", "amount"} (Part III line 17, column (c)).
    allocation_percent: Part II line 15, the percentage allocated to this termination (0-100).
    inclusion_ratio: line 25, exactly three decimals (computed by the reviewer under section 2632).
    payments: Part III line 8 (Form 7004 payment).
    """
    if reviewed is not True:
        raise refuse('Form 706', 'n/a', "Form 706-GS(T) requires an explicitly reviewed input set.", "Form 706-GS(T) requires an explicitly reviewed input set.")
    for flag in REFUSED_FLAGS:
        if flags.pop(flag, False):
            raise refuse('Form 706', 'n/a', f"Form 706-GS(T) '{flag}' answer is not built; refused.", f"Form 706-GS(T) '{flag}' answer is not built; refused.")
    if flags:
        raise refuse('Form 706', 'n/a', f"Form 706-GS(T) unknown input: {', '.join(sorted(flags))}.", f"Form 706-GS(T) unknown input: {', '.join(sorted(flags))}.")
    if additional_schedules:
        raise refuse('Form 706', '9', "Form 706-GS(T) additional Schedules A (Part I line 9, Part II line 13, "
                         "Part III line 19, Part III line 6b) are not built; refused.", "Form 706-GS(T) additional Schedules A (Part I line 9, Part II line 13, "
                         "Part III line 19, Part III line 6b) are not built; refused.")
    _termination_date(termination_date)
    if not value_items:
        raise refuse('Form 706', '7', "Form 706-GS(T) Schedule A needs at least one property item in Part I line 7.", "Form 706-GS(T) Schedule A needs at least one property item in Part I line 7.")

    with localcontext(arithmetic_context()):
        line8 = _sum_items(value_items, "value", "Part I line 7 value")
        line10 = line8 + ZERO                       # line 9 (additional schedules) is 0
        line12 = _sum_items(general_expenses, "amount", "Part II line 11 amount")
        line14 = line12                              # line 13 is 0
        pct = _percent(allocation_percent)
        line16 = money(str((line14 * pct / HUNDRED).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)))
        line18 = _sum_items(specific_expenses, "amount", "Part III line 17 amount")
        line20 = line18                              # line 19 is 0
        line21 = line16 + line20
        line22 = line10
        line23 = line21
        line24 = line22 - line23
        if line24 < ZERO:
            raise refuse('Form 706', '24', "Form 706-GS(T) line 24 taxable amount is negative; refused.", "Form 706-GS(T) line 24 taxable amount is negative; refused.")
        line25 = _inclusion_ratio(inclusion_ratio)
        line26 = MAX_RATE_AFTER_2012
        line27 = line25 * line26
        line28 = money(str((line24 * line27).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)))
        line6a1 = line28
        line7 = line6a1
        line8_pay = _money_value(payments, "Part III line 8 payment")
        line9 = max(line7 - line8_pay, ZERO)
        line10a = max(line8_pay - line7, ZERO)

    return {
        "part1_line8": line8, "part1_line10": line10,
        "part2_line12": line12, "part2_line14": line14, "part2_line15": pct, "part2_line16": line16,
        "part3_line18": line18, "part3_line20": line20,
        "part4_line21": line21, "part4_line22": line22, "part4_line23": line23, "part4_line24": line24,
        "part4_line25": line25, "part4_line26": line26, "part4_line27": line27, "part4_line28": line28,
        "part3_line6a1": line6a1, "part3_line7": line7, "part3_line8": line8_pay,
        "part3_line9": line9, "part3_line10a": line10a,
        "sources": dict(SOURCES),
    }
