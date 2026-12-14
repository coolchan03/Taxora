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
  each (shown here as segments). Line 43 amounts from the adjusted seasonal or annualized
  method (Parts IV-V) are reviewed entries, and Part I's boxes are reported.

Scope: a 12-month tax year beginning in 2025. Amounts in cents; each Part VII line is
rounded half up to the cent before lines 64-65 add them.
"""
from datetime import date, timedelta
from fractions import Fraction

from .form1065_penalties import _add_months
from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows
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


def _day(v, label):
    try:
        d = date.fromisoformat(v) if type(v) is str else None
    except ValueError:
        d = None
    if d is None or d.isoformat() != v:
        raise WorkpaperError(f"{label} must be a YYYY-MM-DD date.")
    return d


def _round(f):
    return int(f + Fraction(1, 2))


def calculate(q, expected_digest):
    """Return Schedule A lines 1-13 and 44-65 for a 2025 tax year."""
    if type(expected_digest) is not str or digest(q) != expected_digest:
        raise WorkpaperError("Schedule A (Form 8804) input changed after review.")
    shape(q, ROOT)
    reviewed(q["reviewed"])
    ident(q["source_id"])
    if q["tax_year"] != 2025:
        raise WorkpaperError("Schedule A (Form 8804) supports the 2025 form only.")
    begins = _day(q["tax_year_begins"], "Tax year beginning")
    if begins.year != 2025:
        raise WorkpaperError("The 2025 Schedule A is for a tax year beginning in 2025.")
    if type(q["books_outside_us_and_puerto_rico"]) is not bool:
        raise WorkpaperError("Say whether the books are kept outside the United States and Puerto Rico.")
    line1 = cents(q["line_1_form_8804_line_5f"])
    if line1 < 50000:
        return {"tax_year": 2025, "line_1": usd(line1), "must_attach": False, "line_65_penalty": usd(0),
                "note": "Line 1 is less than $500: no penalty, and don't complete or file Schedule A.",
                "source": SOURCE}
    prior = q["prior_year"]
    line2 = None
    if prior is not None:
        shape(prior, PRIOR)
        if not all(prior[k] is True for k in PRIOR[1:]):
            raise WorkpaperError("Line 2 needs a 12-month 2024 tax year, a timely 2024 return and 2024 ECTI of at "
                                 "least 50% of 2025's; otherwise skip line 2.")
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
            raise WorkpaperError("Line 43 has four installments.")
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
        raise WorkpaperError("Later quarter rates must be a map of quarter start date to percent.")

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
            raise WorkpaperError("Part VII payment order does not match Part III line 12; review the payments.")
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
        for line, lo, hi, pct in PERIODS:
            first, last = max(lo, start + timedelta(days=1)), min(hi, end)
            days = (last - first).days + 1
            if days <= 0:
                continue
            if pct is None:
                key = lo.isoformat()
                if key not in rates:
                    raise WorkpaperError(f"Enter the published penalty rate for the quarter beginning {key}.")
                try:
                    pct = Fraction(str(rates[key]))
                except (ValueError, ZeroDivisionError):
                    raise WorkpaperError("Quarter rates are percent strings.") from None
                if not 0 <= pct <= 20:
                    raise WorkpaperError("A quarter rate must be a percent between 0 and 20.")
            value = _round(Fraction(amount * days, 365) * pct / 100)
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
    return {"tax_year": 2025, "must_attach": bool(boxes), "line_1": usd(line1),
            "line_2": None if line2 is None else usd(line2), "line_3": usd(line3), "columns": cols,
            "part_vii_segments": detail,
            "line_64": {"abcd"[i]: usd(line64[i]) for i in range(4)},
            "line_65_penalty": usd(sum(line64)), "form_8804_line_8": usd(sum(line64)),
            "review": review, "source": SOURCE}
