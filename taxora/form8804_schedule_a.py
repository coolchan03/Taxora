"""Schedule A (Form 8804) for 2025: the penalty for underpaying estimated section 1446 tax.

Sources (read 2026-12-14):
- 2025 Schedule A (Form 8804), https://www.irs.gov/pub/irs-prior/f8804sa--2025.pdf:
  Part II lines 1-3 (line 1 is Form 8804 line 5f; under $500, no penalty and no form;
  line 2 is the 2024 section 1446 tax without the certified partner-level reductions,
  under conditions; line 3 the smaller); Part III lines 4-13 (due dates on the 15th day of
  the 4th, 6th, 9th and 12th months; line 5 is 25% of line 3 or line 43; lines 6-13 carry
  overpayments forward and earlier underpayments into the next column); Part VII lines
  44-65 (days from the line 4 due date to the payment date or, if earlier, the 15th day
  of the 3rd month after the tax year, the 6th month for books kept outside the United
  States and Puerto Rico; 7% a year, 365-day year, for days after 4/15/2025 and before
  4/1/2026, and the published rate for each later quarter, a reviewed entry here).
- 2025 Instructions for Schedule A (Form 8804), https://www.irs.gov/pub/irs-prior/i8804sa--2025.pdf:
  the prior-year safe harbor needs a 12-month 2024 tax year, a timely 2024 return and 2024
  ECTI of at least 50% of 2025's; payments go to unpaid installments in due-date order, the
  excess to later ones; a payment on the next business day after a due date on a weekend
  or legal holiday counts as made on the due date to the extent applied to that
  installment; more than one payment on an installment needs a separate computation for
  each (shown here as segments). `annualized` figures Part V (lines 30-37, the printed 21/37/
  28/25/20% rates and 25/50/75/100% applicable percentages) and Part VI (lines 38-43, line 40
  being 25% of line 1 as printed); extraordinary items and section 481(a) adjustments are
  refused in Part V. The adjusted seasonal method (Part IV) is in
  `taxora/form8804_schedule_a_part4.py`; its line 43 installments feed the same reviewed entry.
  Part I's boxes are reported.

Scope: a 12-month tax year beginning in 2025. Amounts in cents; each Part VII line is
rounded half up to the cent before lines 64-65 add them.
"""
from datetime import date, timedelta
from fractions import Fraction

from .form1065_penalties import _add_months
from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows, guided
from .return_due_dates import next_business_day

SOURCE = "2025 Schedule A (Form 8804) and its instructions"
ROOT = ("tax_year", "tax_year_begins", "books_outside_us_and_puerto_rico", "line_1_form_8804_line_5f",
        "prior_year", "line_43_installments", "payments", "later_quarter_rates", "source_id", "reviewed")
PRIOR = ("section_1446_tax_without_partner_level_reductions", "twelve_months", "return_timely_filed",
         "ecti_at_least_half_of_current")
PAYMENT = ("date", "amount")
# Part VII periods printed on the 2025 form: (line, first day, last day, percent or None).
PERIODS = ((47, date(2025, 4, 16), date(2025, 6, 30), Fraction(7)),
           (49, date(2025, 7, 1), date(2025, 9, 30), Fraction(7)),
           (51, date(2025, 10, 1), date(2025, 12, 31), Fraction(7)),
           (53, date(2026, 1, 1), date(2026, 3, 31), Fraction(7)),
           (55, date(2026, 4, 1), date(2026, 6, 30), None),
           (57, date(2026, 7, 1), date(2026, 9, 30), None),
           (59, date(2026, 10, 1), date(2026, 12, 31), None),
           (61, date(2027, 1, 1), date(2027, 3, 31), None),
           (63, date(2027, 4, 1), date(2027, 5, 15), None))
# 2024 Schedule A (Form 8804), f8804sa--2024.pdf (compared with 2025 on 2026-12-24: the same lines and
# instructions, one year earlier): lines 47-51 print "x 366 x 8%", line 53 "x 365 x 7%", lines 55-63 "*%"
# (the reviewed later_quarter_rates entries). The 2025 lines use 365 days.
PERIODS_2024 = ((47, date(2024, 4, 16), date(2024, 6, 30), Fraction(8), 366),
                (49, date(2024, 7, 1), date(2024, 9, 30), Fraction(8), 366),
                (51, date(2024, 10, 1), date(2024, 12, 31), Fraction(8), 366),
                (53, date(2025, 1, 1), date(2025, 3, 31), Fraction(7), 365),
                (55, date(2025, 4, 1), date(2025, 6, 30), None, 365),
                (57, date(2025, 7, 1), date(2025, 9, 30), None, 365),
                (59, date(2025, 10, 1), date(2025, 12, 31), None, 365),
                (61, date(2026, 1, 1), date(2026, 3, 31), None, 365),
                (63, date(2026, 4, 1), date(2026, 5, 15), None, 365))
PERIODS_BY_YEAR = {2024: PERIODS_2024, 2025: tuple(p + (365,) for p in PERIODS)}
SOURCE_2024 = "2024 Schedule A (Form 8804) and its instructions"


def _day(v, label):
    try:
        d = date.fromisoformat(v) if type(v) is str else None
    except ValueError:
        d = None
    if d is None or d.isoformat() != v:
        raise guided("Schedule A (Form 8804)", label,
            f"{label} must be a YYYY-MM-DD date.",
            "Enter " + label + " as YYYY-MM-DD.")
    return d


def _round(f):
    return int(f + Fraction(1, 2))


def calculate(q, expected_digest):
    """Return Schedule A lines 1-13 and 44-65 for a 2025 (or 2024) tax year."""
    if type(expected_digest) is not str or digest(q) != expected_digest:
        raise guided("Schedule A (Form 8804)", "Review digest",
            "Schedule A (Form 8804) input changed after review.",
            "Review the changed input again and recompute its digest.")
    shape(q, ROOT)
    reviewed(q["reviewed"])
    ident(q["source_id"])
    year = q["tax_year"]
    if type(year) is not int or year not in PERIODS_BY_YEAR:
        raise guided("Schedule A (Form 8804)", "Tax year",
            "Schedule A (Form 8804) supports the 2024 and 2025 forms only.",
            "Use tax_year 2024 or 2025.")
    source = SOURCE if year == 2025 else SOURCE_2024
    begins = _day(q["tax_year_begins"], "Tax year beginning")
    if begins.year != year:
        raise guided("Schedule A (Form 8804)", "Tax year",
            f"The {year} Schedule A is for a tax year beginning in {year}.",
            f"Use a tax year beginning in {year}.")
    if type(q["books_outside_us_and_puerto_rico"]) is not bool:
        raise guided("Schedule A (Form 8804)", "Books location",
            "Say whether the books are kept outside the United States and Puerto Rico.",
            "Answer true or false for books kept outside the United States and Puerto Rico.")
    line1 = cents(q["line_1_form_8804_line_5f"])
    if line1 < 50000:
        return {"tax_year": year, "line_1": usd(line1), "must_attach": False, "line_65_penalty": usd(0),
                "note": "Line 1 is less than $500: no penalty, and don't complete or file Schedule A.",
                "source": source}
    prior = q["prior_year"]
    line2 = None
    if prior is not None:
        shape(prior, PRIOR)
        if not all(prior[k] is True for k in PRIOR[1:]):
            raise guided("Schedule A (Form 8804)", "Line 2",
                f"Line 2 needs a 12-month {year - 1} tax year, a timely {year - 1} return and {year - 1} ECTI of at "
                                 f"least 50% of {year}'s; otherwise skip line 2.",
                f"Skip line 2 unless the {year - 1} year, return and ECTI meet the listed conditions.")
        line2 = cents(prior["section_1446_tax_without_partner_level_reductions"])
    line3 = line1 if line2 is None else min(line1, line2)

    dues = [_add_months(begins, m).replace(day=15) for m in (3, 5, 8, 11)]
    close = _add_months(begins, 12) - timedelta(days=1)
    cap = _add_months(close.replace(day=1), 6 if q["books_outside_us_and_puerto_rico"] else 3).replace(day=15)
    if q["line_43_installments"] is None:
        line5 = [_round(Fraction(line3, 4))] * 4
        boxes = []
    else:
        if type(q["line_43_installments"]) is not list or len(q["line_43_installments"]) != 4:
            raise guided("Schedule A (Form 8804)", "Line 43",
                "Line 43 has four installments.",
                "Supply four installments.")
        line5 = [cents(v) for v in q["line_43_installments"]]
        boxes = ["Part I: check the adjusted seasonal and/or annualized income installment method box, complete "
                 "Parts IV-VI as they apply, attach Schedule A and check the box on Form 8804 line 8."]

    pays = []
    for p in rows(q["payments"], 200):
        shape(p, PAYMENT)
        pays.append((_day(p["date"], "Payment date"), cents(p["amount"])))
    pays.sort(key=lambda x: x[0])
    rates = q["later_quarter_rates"]
    if type(rates) is not dict:
        raise guided("Schedule A (Form 8804)", "Quarter rates",
            "Later quarter rates must be a map of quarter start date to percent.",
            "Supply later quarter rates as a map of quarter start date to percent.")

    # Columns (a)-(d) of lines 6-13.
    grace = [next_business_day(d) for d in dues]
    line6 = [0] * 4
    for d, a in pays:
        for i in range(4):
            if d <= grace[i] and (i == 0 or d > grace[i - 1]):
                line6[i] += a
                break
    cols, l12_prev, l11_prev, l13_prev = [], 0, 0, 0
    for i in range(4):
        l6, l7 = line6[i], (l13_prev if i else 0)
        l8 = l6 + l7
        l9 = l11_prev + l12_prev if i else 0
        l10 = max(0, l8 - l9)
        l11 = l9 - l8 if l10 == 0 else 0
        l12 = line5[i] - l10 if l10 <= line5[i] else 0
        l13 = l10 - line5[i] if line5[i] < l10 else 0
        cols.append({"4": dues[i].isoformat(), "5": usd(line5[i]), "6": usd(l6), "7": usd(l7), "8": usd(l8),
                     "9": usd(l9), "10": usd(l10), "11": usd(l11), "12": usd(l12), "13": usd(l13)})
        l11_prev, l12_prev, l13_prev = l11, l12, l13

    # Part VII: apply payments to unpaid installments in due-date order.
    outstanding, credit, segments, k = [], 0, [], 0
    def pay_until(limit):
        nonlocal k, credit
        while k < len(pays) and pays[k][0] <= limit:
            d, a = pays[k]
            k += 1
            while a and outstanding and d < cap:
                o = outstanding[0]
                x = min(a, o[1])
                segments.append((o[0], d, x))
                o[1] -= x
                a -= x
                if not o[1]:
                    outstanding.pop(0)
            credit += a
    for i in range(4):
        pay_until(grace[i])
        take = min(credit, line5[i])
        credit -= take
        if line5[i] - take != cents(cols[i]["12"]):
            raise guided("Schedule A (Form 8804)", "Part VII",
                "Part VII payment order does not match Part III line 12; review the payments.",
                "Review the payments so the order matches Part III line 12.")
        if line5[i] - take:
            outstanding.append([i, line5[i] - take])
    pay_until(cap - timedelta(days=1))
    for i, left in outstanding:
        segments.append((i, cap, left))

    lines = {i: {} for i in range(4)}
    detail = []
    for i, end, amount in segments:
        start = dues[i]
        if end <= start:
            continue
        seg = {"column": "abcd"[i], "underpayment": usd(amount), "line_44": end.isoformat(),
               "line_45": (end - start).days}
        for line, lo, hi, pct, divisor in PERIODS_BY_YEAR[year]:
            first, last = max(lo, start + timedelta(days=1)), min(hi, end)
            days = (last - first).days + 1
            if days <= 0:
                continue
            if pct is None:
                key = lo.isoformat()
                if key not in rates:
                    raise guided("Schedule A (Form 8804)", "Quarter rates",
                        f"Enter the published penalty rate for the quarter beginning {key}.",
                        "Add the published rate for the quarter this message names.")
                try:
                    pct = Fraction(str(rates[key]))
                except (ValueError, ZeroDivisionError):
                    raise guided("Schedule A (Form 8804)", "Quarter rates",
                        "Quarter rates are percent strings.",
                        "Enter each rate as a percent string.") from None
                if not 0 <= pct <= 20:
                    raise guided("Schedule A (Form 8804)", "Quarter rates",
                        "A quarter rate must be a percent between 0 and 20.",
                        "Enter a percent from 0 to 20.")
            value = _round(Fraction(amount * days, divisor) * pct / 100)
            seg[str(line - 1)] = days
            seg[str(line)] = usd(value)
            lines[i][line] = lines[i].get(line, 0) + value
        detail.append(seg)
    line64 = [sum(lines[i].values()) for i in range(4)]
    review = list(boxes)
    per_column = [s[0] for s in segments if s[2] and s[1] > dues[s[0]]]
    if any(per_column.count(c) > 1 for c in set(per_column)):
        review.append("More than one payment applies to an installment: attach a separate Part VII computation for "
                      "each payment (the segments here).")
    if not boxes:
        review.append("Without the adjusted seasonal or annualized method the partnership generally need not file "
                      "Schedule A; the IRS figures the penalty and sends a notice.")
    return {"tax_year": year, "must_attach": bool(boxes), "line_1": usd(line1),
            "line_2": None if line2 is None else usd(line2), "line_3": usd(line3), "columns": cols,
            "part_vii_segments": detail,
            "line_64": {"abcd"[i]: usd(line64[i]) for i in range(4)},
            "line_65_penalty": usd(sum(line64)), "form_8804_line_8": usd(sum(line64)),
            "review": review, "source": source}


# Part V and Part VI, printed on the 2025 form; annualization periods and amounts from the
# 2025 instructions (standard 3, 3, 6, 9 months and 4, 4, 2, 1.33333; option 1 2, 4, 7, 10
# and 6, 3, 1.71429, 1.2; option 2 3, 5, 8, 11 and 4, 2.4, 1.5, 1.09091; options 1 and 2
# need Form 8842 filed by the first installment's due date).
OPTIONS = {"standard": ((3, 3, 6, 9), ("4", "4", "2", "1.33333")),
           "option_1": ((2, 4, 7, 10), ("6", "3", "1.71429", "1.2")),
           "option_2": ((3, 5, 8, 11), ("4", "2.4", "1.5", "1.09091"))}
KINDS = (("a", "corporate", "21"), ("b", "non_corporate_other", "37"), ("c", "rate_28_gain", "28"),
         ("d", "unrecaptured_1250_gain", "25"), ("e", "adjusted_net_capital_gain", "20"))
PART_V = ("tax_year", "annualization_option", "form_8842_filed", "line_1_form_8804_line_5f", "periods",
          "no_extraordinary_items_or_481a_adjustments", "source_id", "reviewed")
PERIOD = ("ecti", "state_and_local_reductions", "form_8804c_reductions")
APPLICABLE = (Fraction(1, 4), Fraction(1, 2), Fraction(3, 4), Fraction(1))


def annualized(q, expected_digest):
    """Return Part V lines 30-37 and Part VI lines 38-43 (annualized income installment method)."""
    if type(expected_digest) is not str or digest(q) != expected_digest:
        raise guided("Part V", "Review digest",
            "Schedule A Part V input changed after review.",
            "Review the changed input again and recompute its digest.")
    shape(q, PART_V)
    reviewed(q["reviewed"])
    ident(q["source_id"])
    if type(q["tax_year"]) is not int or q["tax_year"] not in PERIODS_BY_YEAR:
        # The 2024 Parts V and VI print the same lines, rates and percentages (f8804sa--2024.pdf).
        raise guided("Schedule A (Form 8804)", "Tax year",
            "Schedule A (Form 8804) supports the 2024 and 2025 forms only.",
            "Use tax_year 2024 or 2025.")
    if q["annualization_option"] not in OPTIONS:
        raise guided("Part V", "Annualization option",
            "Annualization option must be standard, option_1 or option_2.",
            "Choose standard, option_1 or option_2.")
    if q["annualization_option"] != "standard" and q["form_8842_filed"] is not True:
        raise guided("Part V", "Form 8842",
            "Options 1 and 2 need Form 8842 filed by the first installment's due date.",
            "File Form 8842 on time, or use the standard option.")
    if q["no_extraordinary_items_or_481a_adjustments"] is not True:
        raise guided("Part V", "Line 33",
            "Extraordinary items and section 481(a) adjustments on line 33 are not built.",
            "Figure extraordinary items and section 481(a) adjustments outside the package.")
    months, amounts = OPTIONS[q["annualization_option"]]
    line1 = cents(q["line_1_form_8804_line_5f"])
    if type(q["periods"]) is not list or len(q["periods"]) != 4:
        raise guided("Part V", "Periods",
            "Give the four annualization periods.",
            "Supply the four annualization periods.")
    cols, line43 = [], []
    prev42 = prev43 = 0
    for i, p in enumerate(q["periods"]):
        shape(p, PERIOD)
        for k in PERIOD:
            shape(p[k], tuple(kind for _, kind, _ in KINDS))
        factor = Fraction(amounts[i])
        col = {"30": months[i], "32": amounts[i]}
        tax = 0
        for letter, kind, pct in KINDS:
            n = ord(letter) - ord("a")
            first = "abcdefghijklmnopqrst"[4 * n:4 * n + 4]
            ecti = cents(p["ecti"][kind])
            sl, fc = cents(p["state_and_local_reductions"][kind]), cents(p["form_8804c_reductions"][kind])
            gross = _round(ecti * factor)
            net = gross - sl - fc
            if net < 0:
                raise guided("Part V", "Reductions",
                    "Reductions cannot take an annualized ECTI line below zero.",
                    "Lower the reductions so no annualized ECTI line is below zero.")
            col["31" + letter] = usd(ecti)
            col.update({"33" + first[0]: usd(gross), "33" + first[1]: usd(-sl), "33" + first[2]: usd(-fc),
                        "33" + first[3]: usd(net)})
            part = _round(net * Fraction(pct) / 100)
            col["34" + letter] = usd(part)
            tax += part
        col["34f"] = usd(tax)
        l36 = _round(tax * APPLICABLE[i])
        l38 = sum(line43)
        l39 = max(0, l36 - l38)
        l40 = _round(Fraction(line1, 4))
        l41 = prev42 - prev43 if i else 0
        l42 = l40 + l41
        l43 = min(l39, l42)
        col.update({"35": str(APPLICABLE[i] * 100) + "%", "36": usd(l36), "37": usd(l36), "38": usd(l38),
                    "39": usd(l39), "40": usd(l40), "41": usd(l41), "42": usd(l42), "43": usd(l43)})
        prev42, prev43 = l42, l43
        line43.append(l43)
        cols.append(col)
    return {"tax_year": q["tax_year"], "annualization_option": q["annualization_option"], "columns": cols,
            "line_43": [usd(v) for v in line43],
            "review": ["Check the annualized income installment method box in Part I and attach Schedule A."],
            "source": SOURCE if q["tax_year"] == 2025 else SOURCE_2024}
