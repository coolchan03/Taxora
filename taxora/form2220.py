"""Form 2220 (2025), Underpayment of Estimated Tax by Corporations: Parts I-IV and Schedule A.

Also Form 2220 (2024) with compute(q, tax_year=2024): f2220--2024.pdf (SHA-256 9936f75d...b9d1a3; pinned in
data/irs-niche-2025-pdf-sha256.json) has the same lines, Schedule A and
instructions (i2220--2024.pdf; its CAMT relief is Notice 2024-66 in place of Notice 2025-27), one year
earlier, with its own Part IV rates.

Sources (pinned, read 2026-12-17 from irs.gov):
- Form 2220 (2025), f2220--2025.pdf, SHA-256
  8ad67abbcec3c174699b0957090fdd0903f949980934d106369463a11d4291aa.
- Instructions for Form 2220 (2025), i2220--2025.pdf, SHA-256
  b14d5662ec30b63df17690cb91f44d19663d86d0d3bf64a672d43dd0b10c54d6.
- Underpayment rates for the quarters after March 31, 2026 (the form prints "*%" for them):
  Rev. Rul. 2026-5 (IRB 2026-8, irb26-08.pdf SHA-256
  ac3604bf1e9fdc5714a6201e6afa287a5b83b7b0553902033f7a163d73cfc0bc), 6% from April 1, 2026;
  Rev. Rul. 2026-10 (IRB 2026-22, irb26-22.pdf SHA-256
  ee364d94f3b589274e36cdc7ce6bd9cb3c7a6c3d13599ccce297e2aef62c55ae), 7% from July 1, 2026;
  Rev. Rul. 2026-15 (rr-26-15.pdf SHA-256
  025d2ab1cc5bfddfc4d3e17a0bffbbf79fe13f28026d852c36356f8d91a307f1), 7% from October 1, 2026;
  Rev. Rul. 2026-25 (rr-26-25.pdf SHA-256
  6047c4d17424532cf32ac6c731d77f7e1815923df2da2145d201e20f74a17329), 8% from January 1, 2027.

What is figured, for a Form 1120 C corporation with a 12-month tax year beginning in 2025:
- Part I. Line 1 is the total tax (Form 1120 line 31) less any CAMT (Schedule J line 3: Notice
  2025-27 relief lets 2025 filers leave it out) and less any tax on a section 338(a)(1) sale
  (i2220 line 1). Lines 2a-2d, line 3 (under $500: no penalty and the form isn't completed),
  line 4 (the 2024 tax figured the same way; skipped when the 2024 return showed no tax or was
  for less than 12 months), line 5 = the smaller of lines 3 and 4.
- Part II boxes 6, 7 and 8. Box 8 is checked for a large corporation (i2220 line 8: $1 million
  of taxable income in any of the 3 preceding years, a reviewed input) that may use line 4.
- Part III lines 9-18 by column. Line 9 is the 15th day of the 4th, 6th, 9th and 12th months; a
  payment on the next business day after a due date that falls on a weekend or legal holiday is
  timely for that installment (i2220 line 11; holidays from taxora/return_due_dates.py). Line 10
  is 25% of line 5, the large corporation amounts (i2220 line 10, items 1-3), or Schedule A
  line 38. Each 25% amount is rounded half-up to the cent.
- Part IV lines 19-38. Payments are applied to unpaid required installments in the order the
  installments are due, whatever installment they were meant for (i2220 Part IV and its
  example: $1,000 April underpayment, $2,500 paid June 10, penalty on the $1,000 for 56 days).
  Each piece of underpayment runs from its installment due date to the earlier of the date it
  is paid or the 15th day of the 4th month after the year ends (3rd month for a June 30 year
  end, since the year begins before 2026). A column with more than one piece gets a separate
  computation for each, as the instructions ask. Penalty = underpayment x days in the rate
  period / 365 x rate, each computation rounded half-up to the cent, then added by line and
  column; line 38 adds the columns of line 37.
- Schedule A Part I (adjusted seasonal) lines 1-19, Part II (annualized income, standard
  option and the Form 8842 options 1 and 2 with the printed annualization amounts) lines 20-31,
  and Part III lines 32-38. Ratios are kept exact; amounts are rounded half-up to the cent. The
  tax on lines 10 and 24 is 21% (Form 1120 Schedule J line 1). The base period 70% test for the
  adjusted seasonal method needs monthly figures the form doesn't carry, so it is a reviewed
  answer with its evidence.

Form 990-T and 990-PF filers (``filer``): line 1 is the total tax figured for estimated tax on
that return (Form 990-T: tax less allowable credits, without the proxy tax, i990t 2025 "Estimated
Tax Payments"; Form 990-PF: the tax based on investment income, Part V line 5, as i990pf 2025 says the
penalty "applies to the tax on net investment income"; a foundation's unrelated business income
tax goes on its Form 990-T); the first installment is due the 15th day of the 5th month for Form 990-PF;
the penalty period ends the 15th day of the 5th month after the year ends (i2220 2025, Part IV);
a large organization for Form 990-PF is one with $1 million of net investment income in any of
the 3 preceding years (i990pf 2025). Schedule A is refused for them (its tax lines use the 21%
corporate rate here).

S corporations (optional s_corporation): line 1 is the built-in gains, excess net passive income
and investment credit recapture taxes (2025 i1120s, Estimated Tax Payments); line 4 is the 2025
investment credit recapture and built-in gains taxes plus the 2024 excess net passive income tax
(i2220 line 4); no large corporation box; Part IV runs to the 15th day of the 3rd month after the
year ends; Schedule A is refused for them.
Disaster relief (optional postponed_due_dates, one entry per installment, a date or None): the
IRS-announced date replaces that column's line 9 date (i2220 line 9 note); several columns may share one.
52-53 week years (optional week_52_53 True, Regs. 1.441-2(c)(1)): due dates and the Part IV end
come from the year deemed to begin on the first day of the month nearest its first day and to end
on the last day of the month nearest its last day; the year must begin (so deemed) in 2025.
Short years (optional short_year, Regs. 1.6655-5): "initial" for a first year that ends on the last
day of its annual period, "termination" for a year that begins on the first of a month and ends
early. Under 4 full calendar months needs no estimated tax; the due dates follow 1.6655-5(c) (an
initial year keeps the dates of its 12-month year on or after the 15th day of its 4th month; a
termination year keeps the dates within it and adds the next one, or the 15th day of the 2nd month
after the year ends when that date is within 30 days of the last day); line 10 is line 5 divided by
the number of installments; line 4 is the 2024 tax times the full months over 12. Part IV ends on
the 15th day of the 4th month after the short year ends (a June year end counts as June 30, i2220).
A short year has as many Part III and IV columns as installments.

Refused: other filers (Form 1120-L and the like), an S corporation with a 990 filer type, a 2025
tax year that isn't 12 whole months unless it is a short year above (52-53 week years, short years
with Schedule A, an S corporation's short year, an initial year that also ends early, and a large
corporation's short year that uses the 2024 tax for its first installment), payment periods past March 15, 2027 (the form's last line;
the instructions call for an attached computation), and corporate AMT on Schedule A lines 15
and 25 (repealed for corporations; CAMT is excluded for 2025). Form 1120-H filers don't make
estimated tax payments (i1120h 2025, "Estimated Tax and Alternative Minimum Tax").
"""
import calendar
import datetime
from decimal import Decimal, ROUND_HALF_UP, localcontext

from taxora.money import money
from taxora.return_due_dates import next_business_day

ZERO = Decimal("0.00")
CENT = Decimal("0.01")
CORPORATE_RATE = Decimal("0.21")
MINIMUM_TAX = Decimal("500")
COLUMNS = ("a", "b", "c", "d")
SOURCE = ("Form 2220 (2025) and its instructions; Rev. Ruls. 2026-5, 2026-10, 2026-15, 2026-25 "
          "(underpayment rates after March 31, 2026)")

# Part IV rate periods: (form lines, first day counted, last day counted, annual rate, source).
# "Number of days on line 20 after 4/15/2025 and before 7/1/2025" counts 4/16-6/30, and so on.
PERIODS = (
    ("21-22", datetime.date(2025, 4, 16), datetime.date(2025, 6, 30), Decimal("0.07"), "Form 2220 (2025) line 22"),
    ("23-24", datetime.date(2025, 7, 1), datetime.date(2025, 9, 30), Decimal("0.07"), "Form 2220 (2025) line 24"),
    ("25-26", datetime.date(2025, 10, 1), datetime.date(2025, 12, 31), Decimal("0.07"), "Form 2220 (2025) line 26"),
    ("27-28", datetime.date(2026, 1, 1), datetime.date(2026, 3, 31), Decimal("0.07"), "Form 2220 (2025) line 28"),
    ("29-30", datetime.date(2026, 4, 1), datetime.date(2026, 6, 30), Decimal("0.06"), "Rev. Rul. 2026-5"),
    ("31-32", datetime.date(2026, 7, 1), datetime.date(2026, 9, 30), Decimal("0.07"), "Rev. Rul. 2026-10"),
    ("33-34", datetime.date(2026, 10, 1), datetime.date(2026, 12, 31), Decimal("0.07"), "Rev. Rul. 2026-15"),
    ("35-36", datetime.date(2027, 1, 1), datetime.date(2027, 3, 15), Decimal("0.08"), "Rev. Rul. 2026-25"),
)
LAST_DAY = PERIODS[-1][2]
# Form 2220 (2024), compared with the 2025 form on 2026-12-24: the same lines and Schedule A, with the
# dates one year earlier. Lines 22-26 (4/16/2024-12/31/2024) print "x 366 x 8%", line 28 (1/1/2025-
# 3/31/2025) "x 365 x 7%"; lines 30-36 print "*%", and the 2025 form's lines 22-28 give 7% for
# 4/16/2025-3/31/2026 (its line 22 begins 4/16 only because that is its first due date; the rate is
# the quarter's). Line 35 runs to 3/15/2026. Each period carries its day count divisor (366 in 2024).
PERIODS_2024 = (
    ("21-22", datetime.date(2024, 4, 16), datetime.date(2024, 6, 30), Decimal("0.08"), "Form 2220 (2024) line 22", 366),
    ("23-24", datetime.date(2024, 7, 1), datetime.date(2024, 9, 30), Decimal("0.08"), "Form 2220 (2024) line 24", 366),
    ("25-26", datetime.date(2024, 10, 1), datetime.date(2024, 12, 31), Decimal("0.08"), "Form 2220 (2024) line 26", 366),
    ("27-28", datetime.date(2025, 1, 1), datetime.date(2025, 3, 31), Decimal("0.07"), "Form 2220 (2024) line 28", 365),
    ("29-30", datetime.date(2025, 4, 1), datetime.date(2025, 6, 30), Decimal("0.07"), "Form 2220 (2025) line 22", 365),
    ("31-32", datetime.date(2025, 7, 1), datetime.date(2025, 9, 30), Decimal("0.07"), "Form 2220 (2025) line 24", 365),
    ("33-34", datetime.date(2025, 10, 1), datetime.date(2025, 12, 31), Decimal("0.07"), "Form 2220 (2025) line 26", 365),
    ("35-36", datetime.date(2026, 1, 1), datetime.date(2026, 3, 15), Decimal("0.07"), "Form 2220 (2025) line 28", 365),
)
PERIODS_BY_YEAR = {2024: PERIODS_2024, 2025: tuple(p + (365,) for p in PERIODS)}
SOURCE_2024 = "Form 2220 (2024) and its instructions; Form 2220 (2025) lines 22-28 (7% from April 1, 2025)"

# i2220 2025, Schedule A line 20 and line 22 tables (corporations).
ANNUALIZATION = {
    "standard": ((3, 3, 6, 9), ("4", "4", "2", "1.33333")),
    "option1": ((2, 4, 7, 10), ("6", "3", "1.71429", "1.2")),
    "option2": ((3, 5, 8, 11), ("4", "2.4", "1.5", "1.09091")),
}
APPLICABLE_PERCENT = (Decimal("0.25"), Decimal("0.50"), Decimal("0.75"), Decimal("1.00"))

ROOT = {"tax_year_begins", "tax_year_ends", "line_1_total_tax", "camt", "section_338_tax",
        "line_2a", "line_2b", "line_2c", "prior_year", "large_corporation", "payments"}
OPTIONAL = {"adjusted_seasonal", "annualized", "filer", "s_corporation", "short_year", "week_52_53", "postponed_due_dates"}
SHORT_YEARS = ("initial", "termination")
FILERS = ("1120", "990-T", "990-PF")
S_CORP = {"built_in_gains_tax", "excess_net_passive_income_tax", "investment_credit_recapture_tax"}


class Form2220Error(ValueError):
    """The Form 2220 input can't be figured as entered."""


def _cents(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def _amount(label, value, signed=False):
    try:
        out = money(value)
    except ValueError as exc:
        raise Form2220Error(f"Form 2220 {label}: {exc}") from None
    if not signed and out < ZERO:
        raise Form2220Error(f"Form 2220 {label} can't be negative.")
    return out


def _date(label, value):
    try:
        if type(value) is str and len(value) == 10:
            return datetime.date.fromisoformat(value)
    except ValueError:
        pass
    raise Form2220Error(f"Form 2220 {label} must be a YYYY-MM-DD date.")


def _add_months(d, n):
    m = d.month - 1 + n
    return d.year + m // 12, m % 12 + 1


def _due_dates(begins, filer="1120"):
    """Line 9: the 15th day of the 4th (Form 990-PF filers: 5th), 6th, 9th and 12th months."""
    first = 5 if filer == "990-PF" else 4
    return tuple(datetime.date(*_add_months(begins, n - 1), 15) for n in (first, 6, 9, 12))


def _columns(label, raw, signed=False):
    if type(raw) is not list or len(raw) != 4:
        raise Form2220Error(f"Form 2220 {label} needs four amounts, columns (a) through (d).")
    return [_amount(f"{label} column ({c})", v, signed) for c, v in zip(COLUMNS, raw)]


def _tax(taxable_income):
    """Tax on lines 10 and 24 'using the instructions for Form 1120, Schedule J, line 1': 21%."""
    return _cents(max(taxable_income, ZERO) * CORPORATE_RATE)


def _adjusted_seasonal(raw):
    keys = {"base_period_70_percent_met", "evidence", "line_1a", "line_1b", "line_1c", "line_2",
            "line_3a", "line_3b", "line_3c", "line_9b", "line_15", "line_16", "line_18"}
    if type(raw) is not dict or set(raw) != keys:
        raise Form2220Error(f"Schedule A Part I needs exactly: {', '.join(sorted(keys))}.")
    if raw["base_period_70_percent_met"] is not True or type(raw["evidence"]) is not str \
            or not raw["evidence"].strip():
        raise Form2220Error("Schedule A Part I: use the adjusted seasonal installment method only when the base "
                            "period percentage for some 6 consecutive months is at least 70%; confirm it with "
                            "its evidence (i2220 2025, Part I).")
    l1 = {k: _columns(f"Schedule A line {k}", raw[f"line_{k}"], True) for k in ("1a", "1b", "1c")}
    l3 = {k: _columns(f"Schedule A line {k}", raw[f"line_{k}"], True) for k in ("3a", "3b", "3c")}
    for k, row in l3.items():
        if row[3] <= 0:
            raise Form2220Error(f"Schedule A line {k} column (d), the year's taxable income, must be more than "
                                "zero to divide by.")
    l2 = _columns("Schedule A line 2", raw["line_2"], True)
    l9b = _columns("Schedule A line 9b", raw["line_9b"], True)
    l15 = _columns("Schedule A line 15", raw["line_15"])
    if any(l15):
        raise Form2220Error("Schedule A line 15: corporate AMT is repealed and 2025 CAMT is excluded (Notice "
                            "2025-27); line 15 is only for trusts filing Form 990-T.")
    l16 = _columns("Schedule A line 16", raw["line_16"])
    l18 = _columns("Schedule A line 18", raw["line_18"])
    with localcontext() as ctx:
        ctx.prec = 40
        ratios = {k: [v / l3[r][3] for v in l1[k]] for k, r in (("1a", "3a"), ("1b", "3b"), ("1c", "3c"))}
        l4, l5, l6 = ratios["1a"], ratios["1b"], ratios["1c"]
        l7 = [a + b + c for a, b, c in zip(l4, l5, l6)]
        l8 = [x / 3 for x in l7]
        if any(x <= 0 for x in l8):
            raise Form2220Error("Schedule A line 8 must be more than zero in every column to divide line 2 by it.")
        l9a = [_cents(a / b) for a, b in zip(l2, l8)]
        l9c = [a + b for a, b in zip(l9a, l9b)]
        l10 = [_tax(x) for x in l9c]
        l11 = {k: [l3[k][i] / l3[k][3] for i in range(3)] for k in ("3a", "3b", "3c")}
        l12 = [l11["3a"][i] + l11["3b"][i] + l11["3c"][i] for i in range(3)]
        l13 = [x / 3 for x in l12]
        l14 = [_cents(l10[i] * l13[i]) for i in range(3)] + [l10[3]]
    l17 = [a + b + c for a, b, c in zip(l14, l15, l16)]
    l19 = [max(a - b, ZERO) for a, b in zip(l17, l18)]
    return {"4": l4, "5": l5, "6": l6, "7": l7, "8": l8, "9a": l9a, "9b": l9b, "9c": l9c, "10": l10,
            "11a": l11["3a"], "11b": l11["3b"], "11c": l11["3c"], "12": l12, "13": l13, "14": l14,
            "15": l15, "16": l16, "17": l17, "18": l18, "19": l19}


def _annualized(raw):
    keys = {"option", "line_21", "line_23b", "line_25", "line_26", "line_28"}
    if type(raw) is not dict or set(raw) != keys:
        raise Form2220Error(f"Schedule A Part II needs exactly: {', '.join(sorted(keys))}.")
    if raw["option"] not in ANNUALIZATION:
        raise Form2220Error("Schedule A line 20: option is standard, option1 or option2 (options 1 and 2 only "
                            "with a Form 8842 election filed by the first installment's due date).")
    periods, amounts = ANNUALIZATION[raw["option"]]
    l21 = _columns("Schedule A line 21", raw["line_21"], True)
    l22 = [Decimal(x) for x in amounts]
    l23a = [_cents(a * b) for a, b in zip(l21, l22)]
    l23b = _columns("Schedule A line 23b", raw["line_23b"], True)
    l23c = [a + b for a, b in zip(l23a, l23b)]
    l24 = [_tax(x) for x in l23c]
    l25 = _columns("Schedule A line 25", raw["line_25"])
    if any(l25):
        raise Form2220Error("Schedule A line 25: corporate AMT is repealed and 2025 CAMT is excluded (Notice "
                            "2025-27); line 25 is only for trusts filing Form 990-T.")
    l26 = _columns("Schedule A line 26", raw["line_26"])
    l27 = [a + b + c for a, b, c in zip(l24, l25, l26)]
    l28 = _columns("Schedule A line 28", raw["line_28"])
    l29 = [max(a - b, ZERO) for a, b in zip(l27, l28)]
    l31 = [_cents(a * p) for a, p in zip(l29, APPLICABLE_PERCENT)]
    return {"20": list(periods), "21": l21, "22": l22, "23a": l23a, "23b": l23b, "23c": l23c, "24": l24,
            "25": l25, "26": l26, "27": l27, "28": l28, "29": l29, "30": list(APPLICABLE_PERCENT), "31": l31}


def _full_months(begins, ends):
    """Full calendar months inside a short year (Regs. 1.6655-5(b)(1) and (d)(2)(ii))."""
    first = begins if begins.day == 1 else datetime.date(*_add_months(begins, 1), 1)
    count = 0
    while True:
        y, m = first.year, first.month
        last = datetime.date(y, m, calendar.monthrange(y, m)[1])
        if last > ends:
            return count
        count += 1
        first = last + datetime.timedelta(days=1)


def _short_year_dues(kind, begins, ends, filer):
    """Required installment due dates for a short year (Regs. 1.6655-5(c)).

    initial: the due dates of the 12-month year ending with the short year (1.6655-1(f)(2)), less any
    before the 15th day of the short year's 4th month, a partial month counting as a month
    (1.6655-5(c)(1)(ii)(A), 1.6655-1(f)(2)(iv)). termination: the dues of the 12-month year beginning
    with the short year that fall within it, then the next one as the final installment, or the 15th
    day of the 2nd month after the month the year ends when that next date is within 30 days of the
    year's last day (1.6655-5(c)(2)).
    """
    if kind == "initial":
        frame = datetime.date(*_add_months(ends, -11), 1)
        floor = datetime.date(*_add_months(begins, 3), 15)
        return tuple(d for d in _due_dates(frame, filer) if d >= floor)
    regular = _due_dates(begins, filer) + (datetime.date(*_add_months(begins, 14), 15),)
    within = tuple(d for d in regular if d <= ends)
    if len(within) == 4:
        # All four installments fell due inside the year; there is no next one (1.6655-1(f)(1)).
        return within
    nxt = next(d for d in regular if d > ends)
    if (nxt - ends).days <= 30:
        nxt = datetime.date(*_add_months(ends, 2), 15)
    return within + (nxt,)


def _regular_installments(line3, line4, line5, box8, n=4):
    """Line 10 without Schedule A, or Schedule A line 35 (i2220 2025 line 10, items 1-3).

    With n installments in a short year, each is 100% of line 5 divided by n (Regs. 1.6655-5(d)(1)),
    figured from the cumulative amounts so the installments add up to line 5."""
    if n != 4:
        return [_cents(line5 * (i + 1) / n) - _cents(line5 * i / n) for i in range(n)]
    if box8 and line4 is not None and line4 < line3:
        b = _cents((line3 + (line3 - line4)) * Decimal("0.25"))
        return [_cents(line4 * Decimal("0.25")), b, _cents(line3 * Decimal("0.25")),
                _cents(line3 * Decimal("0.25"))]
    if box8:
        return [_cents(line3 * Decimal("0.25"))] * 4
    return [_cents(line5 * Decimal("0.25"))] * 4


def _schedule_a_part3(part1, part2, line35):
    l32 = []
    for i in range(4):
        options = [p[k][i] for p, k in ((part1, "19"), (part2, "31")) if p is not None]
        l32.append(min(options))
    rows = {k: [] for k in ("32", "33", "34", "35", "36", "37", "38")}
    for i in range(4):
        l33 = sum(rows["38"], ZERO)
        l34 = max(l32[i] - l33, ZERO)
        l36 = rows["37"][i - 1] - rows["38"][i - 1] if i else ZERO
        l37 = line35[i] + l36
        l38 = min(l34, l37)
        for k, v in zip(("32", "33", "34", "35", "36", "37", "38"), (l32[i], l33, l34, line35[i], l36, l37, l38)):
            rows[k].append(v)
    return rows


def _penalty_pieces(amount, due, paid_on, timely, periods=None):
    """Penalty computations for one piece of underpayment (Part IV lines 20-36)."""
    if paid_on <= timely:
        return []
    out = []
    for lines, first, last, rate, source, divisor in (periods or PERIODS_BY_YEAR[2025]):
        lo, hi = max(first, due + datetime.timedelta(days=1)), min(last, paid_on)
        days = (hi - lo).days + 1
        if days > 0:
            with localcontext() as ctx:
                ctx.prec = 40
                penalty = _cents(amount * days / divisor * rate)
            out.append({"lines": lines, "days": days, "rate": rate, "penalty": penalty, "source": source})
    return out


def compute(q, tax_year=2025):
    """Figure Form 2220 (2025, or 2024 with tax_year=2024) for a Form 1120 corporation. See the module docstring."""
    if tax_year not in PERIODS_BY_YEAR:
        raise Form2220Error("Form 2220 is built for tax years beginning in 2024 and 2025 only.")
    periods = PERIODS_BY_YEAR[tax_year]
    last_day = periods[-1][2]
    if type(q) is not dict or not ROOT <= set(q) or set(q) - ROOT - OPTIONAL:
        raise Form2220Error(f"Form 2220 input needs exactly: {', '.join(sorted(ROOT))} "
                            f"(and may give {', '.join(sorted(OPTIONAL))}).")
    filer = q.get("filer", "1120")
    if filer not in FILERS:
        raise Form2220Error(f"Form 2220 filer must be one of {', '.join(FILERS)}; other filers aren't built.")
    if filer != "1120" and (q.get("adjusted_seasonal") is not None or q.get("annualized") is not None):
        raise Form2220Error("Form 2220 Schedule A is figured here at the Form 1120 21% rate only; for a "
                            f"Form {filer} filer it isn't built.")
    begins = _date("tax_year_begins", q["tax_year_begins"])
    ends = _date("tax_year_ends", q["tax_year_ends"])
    y, m = _add_months(begins, 11)
    short = q.get("short_year")
    months = 12
    week = q.get("week_52_53", False)
    if type(week) is not bool:
        raise Form2220Error("week_52_53 must be true or false.")
    if week:
        # Regs. 1.441-2(c)(1) (eCFR): for due dates a 52-53 week year "is deemed to begin on the first
        # day of the calendar month nearest to the first day" of the year and "to end or close on the
        # last day of the calendar month nearest to the last day". The penalty days still run on the
        # actual payment and due dates.
        if short is not None:
            raise Form2220Error("A short 52-53 week year isn't built.")
        if (ends - begins).days + 1 not in (364, 371):
            raise Form2220Error("A 52-53 week year runs 364 or 371 days.")
        later = datetime.date(*_add_months(begins, 1), 1)
        start = begins.replace(day=1)
        begins = later if (later - begins) < (begins - start) else start
        last = ends.replace(day=calendar.monthrange(ends.year, ends.month)[1])
        prior = ends.replace(day=1) - datetime.timedelta(days=1)
        ends = prior if (ends - prior) < (last - ends) else last
        y, m = _add_months(begins, 11)
    if short is None:
        if begins.year != tax_year or begins.day != 1 or ends != datetime.date(y, m, calendar.monthrange(y, m)[1]):
            raise Form2220Error(f"Form 2220 ({tax_year}) is figured here for a 12-month tax year beginning on the first "
                                f"day of a month in {tax_year}, or a short year marked short_year initial or "
                                "termination, or a 52-53 week year marked week_52_53.")
    else:
        if short not in SHORT_YEARS:
            raise Form2220Error("short_year must be initial (the corporation's first tax year, ending on its "
                                "annual period's last day) or termination (a year that ends early).")
        if begins.year != tax_year or ends < begins:
            raise Form2220Error(f"Form 2220 ({tax_year}) is for a tax year beginning in {tax_year}.")
        month_end = ends == datetime.date(ends.year, ends.month, calendar.monthrange(ends.year, ends.month)[1])
        if short == "initial" and (not month_end or begins <= datetime.date(*_add_months(ends, -11), 1)):
            raise Form2220Error("An initial short year ends on the last day of a month and is shorter than 12 "
                                "months; one that also ends early (Regs. 1.6655-5(c)) isn't built.")
        if short == "termination" and (begins.day != 1 or ends >= datetime.date(*_add_months(begins, 12), 1)
                                       - datetime.timedelta(days=1)):
            raise Form2220Error("A termination short year here begins on the first day of a month and ends before "
                                "its 12 months are up; an initial year that also ends early isn't built.")
        if q.get("adjusted_seasonal") is not None or q.get("annualized") is not None:
            raise Form2220Error("Schedule A for a short year (Regs. 1.6655-5(g)) isn't built.")
        if q.get("s_corporation") is not None:
            raise Form2220Error("A short year for an S corporation isn't built.")
        months = _full_months(begins, ends)

    total = _amount("line 1 total tax (Form 1120 line 31 or the filer's total tax line)",
                    q["line_1_total_tax"])
    camt = _amount("CAMT (Schedule J line 3)", q["camt"])
    sec338 = _amount("section 338 tax", q["section_338_tax"])
    scorp = q.get("s_corporation")
    if scorp is not None and filer != "1120":
        raise Form2220Error("An S corporation files Form 1120-S; leave filer at 1120 (the corporate default).")
    if scorp is not None:
        # 2025 i1120s, Estimated Tax Payments: the built-in gains tax, the excess net passive income tax
        # and the investment credit recapture tax; i2220 line 4 for S corporations: the investment credit
        # recapture tax and built-in gains tax for 2025 plus the 2024 excess net passive income tax.
        if type(scorp) is not dict or set(scorp) != S_CORP:
            raise Form2220Error("s_corporation needs " + ", ".join(sorted(S_CORP)) + ".")
        taxes = {k: _amount(k, scorp[k]) for k in S_CORP}
        if total != sum(taxes.values(), ZERO):
            raise Form2220Error("For an S corporation, line 1 is the built-in gains, excess net passive income and "
                                "investment credit recapture taxes (2025 i1120s, Estimated Tax Payments).")
        if camt or sec338 or q["large_corporation"] is not False:
            raise Form2220Error("An S corporation has no CAMT or section 338 tax here and isn't a large corporation "
                                "(i2220 line 8).")
        if q.get("adjusted_seasonal") is not None or q.get("annualized") is not None:
            raise Form2220Error("Schedule A for an S corporation figures the installments from its own taxes; "
                                "it isn't built here.")
    if camt + sec338 > total:
        raise Form2220Error("Form 2220 line 1: CAMT and section 338 tax can't be more than Form 1120 line 31.")
    line1 = total - camt - sec338
    line2 = {k: _amount(f"line {k}", q[f"line_{k}"]) for k in ("2a", "2b", "2c")}
    line2d = line2["2a"] + line2["2b"] + line2["2c"]
    line3 = line1 - line2d
    out = {"source": SOURCE if tax_year == 2025 else SOURCE_2024, "tax_year": tax_year, "1": line1, "camt_excluded": camt, "section_338_excluded": sec338,
           **line2, "2d": line2d, "3": line3}
    if short is not None:
        out.update(short_year=short, full_months=months)
        if months < 4:
            return dict(out, required=False, penalty=ZERO, attach=False,
                        note="A short year of less than 4 full calendar months needs no estimated tax "
                             "(Regs. 1.6655-5(b)(1)); no penalty is owed.")
    if line3 < MINIMUM_TAX:
        return dict(out, required=False, penalty=ZERO, attach=False,
                    note="Line 3 is less than $500: don't complete or file Form 2220; no penalty is owed.")

    prior = q["prior_year"]
    line4 = None
    if scorp is not None:
        # Line 4 for an S corporation; with a 2024 tax year under 12 months, line 3 is used. With no 2024
        # return, the 2024 excess net passive income tax is taken as zero (a reading: the instructions
        # don't say).
        if prior is not None and (type(prior) is not dict or set(prior) != {"tax", "full_12_months"}
                                  or type(prior["full_12_months"]) is not bool):
            raise Form2220Error("prior_year needs tax (the 2024 excess net passive income tax) and full_12_months.")
        if prior is None or prior["full_12_months"]:
            prior_enpi = _amount("2024 excess net passive income tax", prior["tax"]) if prior else ZERO
            line4 = taxes["built_in_gains_tax"] + taxes["investment_credit_recapture_tax"] + prior_enpi
    elif prior is not None:
        if type(prior) is not dict or set(prior) != {"tax", "full_12_months"} \
                or type(prior["full_12_months"]) is not bool:
            raise Form2220Error("prior_year needs tax (the 2024 tax figured like line 3) and full_12_months, "
                                "or null when no 2024 return was filed.")
        if short == "initial":
            raise Form2220Error("An initial short year has no preceding tax year, so line 4 doesn't apply; "
                                "leave prior_year null.")
        tax = _amount("line 4 2024 tax", prior["tax"])
        if tax > 0 and prior["full_12_months"]:
            # A short year takes the 2024 tax times its full months over 12 (Regs. 1.6655-5(d)(2)).
            line4 = tax if months == 12 else _cents(tax * months / 12)
    line5 = line3 if line4 is None else min(line3, line4)
    if type(q["large_corporation"]) is not bool:
        raise Form2220Error("large_corporation must be true or false (i2220 2025, line 8).")
    box8 = q["large_corporation"] and line4 is not None
    seasonal = q.get("adjusted_seasonal")
    annual = q.get("annualized")
    part1 = _adjusted_seasonal(seasonal) if seasonal is not None else None
    part2 = _annualized(annual) if annual is not None else None
    out.update({"4": line4, "5": line5, "6": part1 is not None, "7": part2 is not None, "8": box8})

    if short is not None:
        dues = _short_year_dues(short, begins, ends, filer)
        if box8 and line4 is not None and line4 < line3:
            raise Form2220Error("A large corporation in a short year using the prior-year tax for its first "
                                "installment isn't built.")
    else:
        dues = _due_dates(begins, filer)
    n = len(dues)
    regular = _regular_installments(line3, line4, line5, box8, n)
    schedule_a = None
    if part1 is not None or part2 is not None:
        schedule_a = {"part1": part1, "part2": part2, "part3": _schedule_a_part3(part1, part2, regular)}
        line10 = schedule_a["part3"]["38"]
    else:
        line10 = regular

    post = q.get("postponed_due_dates")
    if post is not None:
        # i2220 line 9 note: "Multiple columns can have the same due date if the due date has been extended
        # by relief provided by the IRS (for example, disaster relief)." The relief dates are entered
        # (from the IRS announcement); each replaces its column's line 9 date, and the penalty runs
        # from it.
        if type(post) is not list or len(post) != n:
            raise Form2220Error(f"postponed_due_dates needs {n} entries (a date, or None where not postponed).")
        moved = list(dues)
        for i, d in enumerate(post):
            if d is None:
                continue
            d = _date(f"postponed due date ({COLUMNS[i]})", d)
            if d < dues[i]:
                raise Form2220Error(f"Column ({COLUMNS[i]}): a postponed due date can't be earlier than {dues[i]}.")
            moved[i] = d
        if any(moved[i] > moved[i + 1] for i in range(n - 1)):
            raise Form2220Error("Postponed due dates must stay in installment order.")
        dues = tuple(moved)
    timely = [next_business_day(d) for d in dues]
    # i2220 line 11 instructions: the period ends on the 15th day of the 4th month after the year
    # ends; the 3rd month for C corporations with a June 30 year end and for S corporations ("C
    # corporations with tax years ending June 30 and S corporations use the third month", i2220
    # Part IV); the 5th month for Form 990-PF and 990-T filers.
    if filer != "1120":
        ey, em = _add_months(ends, 5)
    else:
        ey, em = _add_months(ends, 4 if ends.month != 6 and scorp is None else 3)
    end_date = datetime.date(ey, em, 15)
    if dues[-1] > end_date:
        raise Form2220Error("A due date postponed past the end of the penalty period isn't built.")
    if end_date > last_day:
        raise Form2220Error(f"Form 2220 ({tax_year}) Part IV ends {last_day:%B} 15, {last_day.year}; a later underpayment period needs "
                            "an attached computation that isn't built.")

    payments = []
    if type(q["payments"]) is not list:
        raise Form2220Error("payments must be a list of {date, amount}.")
    for i, p in enumerate(q["payments"], 1):
        if type(p) is not dict or set(p) != {"date", "amount"}:
            raise Form2220Error(f"Form 2220 payment {i} needs date and amount.")
        d = _date(f"payment {i} date", p["date"])
        a = _amount(f"payment {i} amount", p["amount"])
        if a > 0:
            payments.append((d, a))
    payments.sort(key=lambda x: x[0])

    # Part III lines 11-18.
    line11 = []
    for i in range(n):
        lo = timely[i - 1] if i else None
        line11.append(sum((a for d, a in payments if d <= timely[i] and (lo is None or d > lo)), ZERO))
    part3 = {k: [] for k in ("12", "13", "14", "15", "16", "17", "18")}
    for i in range(n):
        l12 = part3["18"][i - 1] if i else ZERO
        l13 = line11[i] + l12
        l14 = part3["16"][i - 1] + part3["17"][i - 1] if i else ZERO
        l15 = line11[i] if i == 0 else max(l13 - l14, ZERO)
        l16 = l14 - l13 if i and l15 == 0 else ZERO
        l17 = line10[i] - l15 if l15 <= line10[i] else ZERO
        l18 = l15 - line10[i] if line10[i] < l15 else ZERO
        for k, v in zip(("12", "13", "14", "15", "16", "17", "18"), (l12, l13, l14, l15, l16, l17, l18)):
            part3[k].append(v)

    # Part IV: payments go to the earliest unpaid installment.
    remaining = list(line10)
    pieces = [[] for _ in range(n)]
    for d, a in payments:
        for i in range(n):
            if a <= 0:
                break
            if remaining[i] <= 0:
                continue
            used = min(a, remaining[i])
            remaining[i] -= used
            a -= used
            if d > timely[i]:
                pieces[i].append((used, min(d, end_date)))
    for i in range(n):
        if remaining[i] > 0:
            pieces[i].append((remaining[i], end_date))
    columns = []
    for i in range(n):
        late = sum((amt for amt, _ in pieces[i]), ZERO)
        if late != part3["17"][i]:
            raise Form2220Error(f"Form 2220 column ({COLUMNS[i]}): Part IV underpayment {late} does not agree with "
                                f"Part III line 17 {part3['17'][i]}.")
        comps = [{"underpayment": amt, "line_19": d.isoformat(), "line_20": (d - dues[i]).days,
                  "periods": _penalty_pieces(amt, dues[i], d, timely[i], periods)} for amt, d in pieces[i]]
        line37 = sum((p["penalty"] for c in comps for p in c["periods"]), ZERO)
        columns.append({"computations": comps, "37": line37})
    penalty = sum((c["37"] for c in columns), ZERO)
    attach = bool(out["6"] or out["7"] or out["8"])
    return dict(out, required=True, attach=attach, penalty=penalty, schedule_a=schedule_a,
                **{"9": [d.isoformat() for d in dues], "10": line10, "11": line11, **part3,
                   "part4": columns, "38": penalty})
