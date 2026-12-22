"""Section 1446 tax installments (Form 8813 payments) for a partnership that is not publicly traded.

Sources read on 2026-12-14:
- 26 CFR 1.1446-3(b) (ecfr.gov): installments are figured partner by partner on annualized ECTI under
  section 6655 principles; each foreign partner's annualized ECTI by kind is multiplied by its applicable
  rate, and the installment is the section 6655(e)(2)(B)(ii) percentage of that annualized tax less the
  "aggregate amount of 1446 tax installment payments previously paid with respect to that partner", so
  payments are entered partner by partner; the partnership's installment is the sum. The prior-year
  safe harbor of (b)(3)(i) needs a 12-month prior year, a timely filed prior-year return, and prior-year
  ECTI of at least 50% of the current year's; a partnership that finds it will miss the 50% test may switch
  to annualization for that period and later ones with a statement attached to Form 8804 ((b)(3)(ii)).
  Partner estimated tax payments do not count ((b)(2)(iii)). Publicly traded partnerships follow 1.1446-4
  and are refused here. Years shorter than 12 months need a reasonable adjustment, so they are refused.
- 26 CFR 1.1446-3(d)(1)(ii): due on the 15th day of the 4th, 6th, 9th and 12th months of the tax year.
- 26 U.S.C. 6655(e)(2)(B)(ii): applicable percentages 25, 50, 75 and 100.
- Instructions for Form 8804-W (2027, irs.gov/instructions/i8804w): annualization periods 3/3/6/9 months
  (standard), 2/4/7/10 (option 1) and 3/5/8/11 (option 2); the options need Form 8842 filed by the first
  installment's due date. A due date on a weekend moves to the next business day; legal holidays are a
  reviewed check here.
- Rates as in taxora/form8804.py: 21% for corporate partners; for others 37% ordinary, 28% for 28% rate
  gain, 25% for unrecaptured section 1250 gain and 20% for adjusted net capital gain.

- 26 CFR 1.1446-6(e) Example 4: a certified deduction is subtracted at its full amount from the
  partner's annualized ECTI before the rate and the applicable percentage. A partner may carry
  optional per-installment reductions (state and local and certified, as figured by
  taxora/form8804c.py for that installment) and a flag for the $1,000 rule, under which no installment
  is due for the partner.

Not covered: the adjusted seasonal method, extraordinary items, and the addition to tax itself (only the shortfall per installment is shown; under the annualized method a shortfall
also raises the next installment, because later installments subtract only what was paid).
"""
import datetime
from fractions import Fraction

from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows, guided

SOURCE = "26 CFR 1.1446-3(b), (d)(1)(ii); 26 U.S.C. 6655(e)(2)(B)(ii); Instructions for Form 8804-W"
ROOT = ("tax_year", "year_start_month", "full_twelve_month_year", "publicly_traded_partnership", "method",
        "annualization_option", "form_8842_filed", "partners", "prior_year", "source_id", "reviewed")
KINDS = ("ordinary", "gain_28_rate", "unrecaptured_1250", "adjusted_net_capital_gain")
NONCORPORATE = {"ordinary": 37, "gain_28_rate": 28, "unrecaptured_1250": 25, "adjusted_net_capital_gain": 20}
MONTHS = {"standard": (3, 3, 6, 9), "option_1": (2, 4, 7, 10), "option_2": (3, 5, 8, 11)}
PERCENT = (25, 50, 75, 100)
PRIOR = ("total_1446_tax", "twelve_months", "return_timely_filed", "ecti_at_least_half_of_current")


def _round(f):
    """Round a Fraction of cents half up to whole cents."""
    return int(f + Fraction(1, 2)) if f >= 0 else -int(-f + Fraction(1, 2))


def due_dates(tax_year, start_month):
    """The four due dates, with a Saturday or Sunday moved to Monday (holidays are checked by a reviewer)."""
    out = []
    for offset in (3, 5, 8, 11):
        m = start_month - 1 + offset
        d = datetime.date(tax_year + m // 12, m % 12 + 1, 15)
        while d.weekday() >= 5:
            d += datetime.timedelta(days=1)
        out.append(d.isoformat())
    return out


def calculate(q, expected_digest):
    """Return each installment's required amount, the payment made and any shortfall."""
    if type(expected_digest) is not str or digest(q) != expected_digest:
        raise guided("Form 8813", "Review digest",
            "Section 1446 installment input changed after review.",
            "Review the changed input again and recompute its digest.")
    shape(q, ROOT)
    reviewed(q["reviewed"])
    ident(q["source_id"])
    if type(q["tax_year"]) is not int or not 2000 <= q["tax_year"] <= 2026:
        raise guided("Form 8813", "Tax year",
            "Section 1446 installments need the tax year.",
            "Enter the tax year.")
    if type(q["year_start_month"]) is not int or not 1 <= q["year_start_month"] <= 12:
        raise guided("Form 8813", "Tax year start",
            "Give the month the tax year starts.",
            "Enter the month the tax year starts.")
    if q["publicly_traded_partnership"] is not False:
        raise guided("Form 8813", "Publicly traded partnership",
            "A publicly traded partnership withholds on distributions under 1.1446-4, not here.",
            "Figure withholding on distributions under section 1.1446-4 instead.")
    if q["full_twelve_month_year"] is not True:
        raise guided("Form 8813", "Short tax year",
            "A short tax year needs a reasonable adjustment (1.1446-3(b)(2)(v)); not handled here.",
            "Figure the short-year adjustment outside the package.")
    method = q["method"]
    if method not in ("annualized", "prior_year_safe_harbor"):
        raise guided("Form 8813", "Method",
            "Choose the annualized method or the prior-year safe harbor.",
            "Choose the annualized method or the prior-year safe harbor.")
    option = q["annualization_option"]
    if option not in MONTHS:
        raise guided("Form 8813", "Annualization periods",
            "Choose the standard annualization periods or option 1 or 2.",
            "Choose standard, option 1 or option 2.")
    if option != "standard" and q["form_8842_filed"] is not True:
        raise guided("Form 8813", "Form 8842",
            "Annualization options 1 and 2 need Form 8842 filed by the first installment's due date.",
            "File Form 8842 on time, or choose the standard periods.")
    review = ["Check each due date against legal holidays; the next business day applies."]

    partners, seen = [], set()
    for p in rows(q["partners"], 5000):
        base = ("partner_id", "corporate", "cumulative_ecti", "payments")
        shape(p, base + ("reductions",) if type(p) is dict and "reductions" in p else base)
        pid = ident(p["partner_id"])
        if pid in seen:
            raise guided("Form 8813", "Partners",
                "Enter each foreign partner once.",
                "List each foreign partner once.")
        seen.add(pid)
        if type(p["corporate"]) is not bool:
            raise guided("Form 8813", "Partners",
                "Say whether each foreign partner is a corporation.",
                "Answer whether the partner is a corporation.")
        periods = rows(p["cumulative_ecti"], 4)
        if len(periods) != 4:
            raise guided("Form 8813", "Annualized ECTI",
                "Each partner needs cumulative ECTI for the four annualization periods.",
                "Enter cumulative ECTI for all four periods.")
        vals = []
        for per in periods:
            shape(per, KINDS)
            vals.append({k: cents(per[k]) for k in KINDS})
        pays = rows(p["payments"], 4)
        if len(pays) != 4:
            raise guided("Form 8813", "Payments",
                "Enter the four installment payments made for each partner, using 0 for none.",
                "Enter four payments for the partner, using 0 for none.")
        cuts = [(dict.fromkeys(KINDS, 0), False)] * 4
        if p.get("reductions") is not None:
            if q["method"] != "annualized":
                raise guided("Form 8813", "Certificate reductions",
                    "Certificate reductions apply to annualized installments only.",
                    "Remove the certificate reductions, or use the annualized method.")
            red = rows(p["reductions"], 4)
            if len(red) != 4:
                raise guided("Form 8813", "Certificate reductions",
                    "Give the reductions for each of the four installments.",
                    "Give reductions for all four installments.")
            cuts = []
            for r in red:
                shape(r, ("by_kind", "de_minimis_no_tax"))
                shape(r["by_kind"], KINDS)
                if type(r["de_minimis_no_tax"]) is not bool:
                    raise guided("Form 8813", "$1,000 rule",
                        "Say whether the $1,000 rule applies to each installment.",
                        "Answer the $1,000 rule question for each installment.")
                cuts.append(({k: cents(r["by_kind"][k]) for k in KINDS}, r["de_minimis_no_tax"]))
        partners.append((pid, p["corporate"], vals, [cents(x) for x in pays], cuts))
    if not partners:
        raise guided("Form 8813", "Partners",
            "Section 1446 installments need at least one foreign partner.",
            "Add at least one foreign partner.")

    required = [0, 0, 0, 0]
    paid = [sum(p[3][i] for p in partners) for i in range(4)]
    by_partner = {}
    if method == "annualized":
        months = MONTHS[option]
        for pid, corp, vals, pays, cuts in partners:
            rows_out = []
            for i, v in enumerate(vals):
                annual = {k: Fraction(v[k] * 12, months[i]) for k in KINDS}
                cut, none_due = cuts[i]
                for k in KINDS:
                    if cut[k] > annual[k]:
                        raise guided("Form 8813", f"Installment {i + 1} reductions",
                            f"{pid}: installment {i + 1} reductions to {k} exceed annualized ECTI.",
                            "Lower the reductions to no more than annualized ECTI.")
                    annual[k] -= cut[k]
                tax = 0 if none_due else sum(annual[k] * (21 if corp else NONCORPORATE[k]) / 100 for k in KINDS)
                inst = max(0, _round(tax * PERCENT[i] / 100) - sum(pays[:i]))
                required[i] += inst
                rows_out.append({"annualized_tax": usd(_round(tax)), "installment": usd(inst), "paid": usd(pays[i]),
                                 "shortfall": usd(max(0, inst - pays[i]))})
            by_partner[pid] = rows_out
        shortfall = [sum(cents(by_partner[p][i]["shortfall"]) for p in by_partner) for i in range(4)]
    else:
        prior = q["prior_year"]
        shape(prior, PRIOR)
        if not (prior["twelve_months"] is True and prior["return_timely_filed"] is True
                and prior["ecti_at_least_half_of_current"] is True):
            raise guided("Form 8813", "Prior-year safe harbor",
                "The prior-year safe harbor needs a 12-month prior year, a timely prior-year return "
                                 "and prior-year ECTI of at least half the current year's (1.1446-3(b)(3)(i)).",
                "Use the annualized method unless all the safe harbor conditions are met.")
        total = cents(prior["total_1446_tax"])
        quarter = [_round(Fraction(total * PERCENT[i], 100)) for i in range(4)]
        required = [quarter[0]] + [quarter[i] - quarter[i - 1] for i in range(1, 4)]
        shortfall = [max(0, quarter[i] - sum(paid[:i + 1])) for i in range(4)]
        review.append("The safe harbor holds while the payments so far average at least 25% of the prior year's "
                      "1446 tax; if the 50% test turns out to fail, switch to annualization for that period and "
                      "later ones and attach a statement to Form 8804 (1.1446-3(b)(3)(ii)).")

    dates = due_dates(q["tax_year"], q["year_start_month"])
    installments = [{"number": i + 1, "due": dates[i], "required": usd(required[i]), "paid": usd(paid[i]),
                     "shortfall": usd(shortfall[i])} for i in range(4)]
    if any(shortfall):
        review.append("An installment was underpaid: the addition to tax is figured under section 6655 as modified "
                      "by 1.1446-3(b)(2)(v) (Form 8804, Schedule A).")
    return {"method": method, "annualization_option": option if method == "annualized" else None,
            "installments": installments, "by_partner": by_partner,
            "total_required": usd(sum(required)), "total_paid": usd(sum(paid)), "review": review, "source": SOURCE}
