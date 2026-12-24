"""Form 706 (Rev. 8-2025) Schedule Q Credit for Tax on Prior Transfers, with the Schedule Q worksheet
(i706--2025.pdf, Rev. 9-2025, "Worksheet for Schedule Q") lines 1-35 and Part II lines 1-6.

Source (pinned, verified against data/irs-2025-pdf-sha256.json): f706sq--2025.pdf, i706--2025.pdf.
Worksheet Part I per transferor (A-C): 6 = 2 + 3 + 4 + 5; 7 = 1 - 6; 8 = sum of line 7; 14 = 10 + 11 +
12 + 13; 15 = 9 - 14; 19 = 16 + 17 + 18; 20 = (7 / 15) x 19.
Part II (transferee): 24 = 22 - 23 (23 = line 8); 28 = [23 / (22 - 25)] x 27; 29 = 27 - 28;
30 = 25 + 26 + 29; 31a = 24 - 30; 31c = 31a + 31b; 32 = Table A tentative tax on 31c;
33e = 33a + 33b + 33c + 33d; 34 = 32 - 33e; 35 = 21 - 34.
Schedule Q Part II: 1 = (line 7 / line 8) x line 35; 2 = worksheet line 20; 3 = smaller of 1 or 2;
4 = percent allowed; 5 = 3 x 4; 6 = sum of 5 -> Form 706 Part II line 14.
Percent allowed (instructions): transferee died first and within 2 years of the transferor = 100%,
later = none; transferor died first: up to 2 years 100%, to 4 years 80%, 6 = 60%, 8 = 40%,
10 = 20%, beyond 10 years none. Years are counted from the dates of death by anniversary.
Divisions and the 28 / 20 / 1 line results are rounded half-up to whole cents (taxora.money cent rule).
Worksheet line 21 (the transferee's tax before the credit, built from Part II lines 8, 11, 13, 15 per
the instructions) and the Part I tax lines taken from the transferor's Form 706 are entered.

Refused (ValueError): missing or negative entries; line 7 above line 1; line 15 not above zero; line
22 - 25 not above zero; reduced taxable estate (31a) or net tax (34) below zero, which the instructions
don't address; more than three transferors; unreviewed.
Section 2013(f) (i706--2025 "Section 2032A additional tax"): section_2013f_adjustments is False, or a list with
one entry per transferor, None or {"fmv_increase_line1", "fmv_increase_line9", "additional_tax",
"imposed_date"}. The box is checked; lines 1 and 9 take the property at FMV (line 1 only the part transferred
to this transferee, line 9 all of it, so line 1's increase can't be more than line 9's), line 10 takes the
additional estate tax paid, and line 16 takes it too, since section 2013(f)(2) treats it as federal estate
tax payable for the transferor's estate (the instructions name only line 10); refused unless the tax was imposed no later than 2 years after the
decedent's (transferee's) death.
Not built: the foreign-situs 2014 computation,
and the community-property reduced adjusted gross estate.
"""
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from taxora.form709_tax import tentative_tax
from taxora.money import CENT, money

ZERO = Decimal("0.00")
PERCENT_TABLE = ((2, 100), (4, 80), (6, 60), (8, 40), (10, 20))


def _amt(label, value):
    if value is None:
        raise ValueError(f"Missing Form 706 Schedule Q entry: {label}; enter 0 if none.")
    amount = money(value if isinstance(value, str) else str(value))
    if amount < 0:
        raise ValueError(f"Form 706 Schedule Q {label} can't be negative.")
    return amount


def _cents(x):
    return x.quantize(CENT, rounding=ROUND_HALF_UP)


def _date(value, label):
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value))
    except ValueError:
        raise ValueError(f"Form 706 Schedule Q {label} must be a date (YYYY-MM-DD).")


def _add_years(d, years):
    try:
        return d.replace(year=d.year + years)
    except ValueError:  # Feb 29 -> Feb 28 in a non-leap year
        return d.replace(year=d.year + years, day=28)


def percent_allowed(transferor_death, transferee_death):
    """100/80/60/40/20 or 0, from the two dates of death."""
    if not isinstance(transferor_death, date) or not isinstance(transferee_death, date):
        raise ValueError("Form 706 Schedule Q needs both dates of death.")
    if transferee_death < transferor_death:  # transferee predeceased
        return 100 if transferee_death >= _add_years(transferor_death, -2) else 0
    for years, pct in PERCENT_TABLE:
        if transferee_death <= _add_years(transferor_death, years):
            return pct
    return 0


def schedule_q(*, transferors, transferee, section_2013f_adjustments, reviewed):
    """transferors: list of 1-3 dicts with worksheet Part I entries: gross_value (1), death_taxes (2),
    encumbrances (3), obligations (4), marital (5), tentative_taxable_estate (9), federal_tax (10),
    state_tax (11), foreign_tax (12), other_tax (13), net_federal_tax (16), credit_2012 (17),
    credit_prior (18), death_date.  transferee: dict with death_date, line21, line22, line25, line26,
    line27, line31b, line33a, line33b, line33c, line33d."""
    if reviewed is not True:
        raise ValueError("Form 706 Schedule Q requires an explicitly reviewed input set.")
    if not 1 <= len(transferors) <= 3:
        raise ValueError("Form 706 Schedule Q handles one to three transferors per worksheet.")
    adjust = [None] * len(transferors)
    if section_2013f_adjustments is not False:
        if type(section_2013f_adjustments) is not list or len(section_2013f_adjustments) != len(transferors):
            raise ValueError("Form 706 Schedule Q section 2013(f): give one entry per transferor (None for none).")
        decedent_death = _date(transferee.get("death_date"), "transferee death_date")
        for i, a in enumerate(section_2013f_adjustments):
            if a is None:
                continue
            if type(a) is not dict or set(a) != {"fmv_increase_line1", "fmv_increase_line9", "additional_tax",
                                                 "imposed_date"}:
                raise ValueError("Form 706 Schedule Q section 2013(f) entry needs fmv_increase_line1, "
                                 "fmv_increase_line9, additional_tax and imposed_date.")
            imposed = _date(a["imposed_date"], "section 2032A additional tax imposed_date")
            if imposed > _add_years(decedent_death, 2):
                raise ValueError("Form 706 Schedule Q section 2013(f): the additional tax was imposed more than "
                                 "2 years after the decedent's death, so the box doesn't apply.")
            adjust[i] = {"fmv1": _amt("section 2013(f) fmv_increase_line1", a["fmv_increase_line1"]),
                         "fmv9": _amt("section 2013(f) fmv_increase_line9", a["fmv_increase_line9"]),
                         "tax": _amt("section 2013(f) additional_tax", a["additional_tax"])}
            if adjust[i]["fmv1"] > adjust[i]["fmv9"]:
                raise ValueError("Form 706 Schedule Q section 2013(f): line 1's FMV increase is part of line 9's, "
                                 "so it can't be more.")
        if all(a is None for a in adjust):
            raise ValueError("Form 706 Schedule Q section 2013(f): no transferor has an adjustment; use False.")
    cols = []
    for i, t in enumerate(transferors):
        g = lambda k, i=i, t=t: _amt(f"transferor {'ABC'[i]} {k}", t.get(k))
        adj = adjust[i] or {"fmv1": ZERO, "fmv9": ZERO, "tax": ZERO}
        l1 = g("gross_value") + adj["fmv1"]
        l6 = g("death_taxes") + g("encumbrances") + g("obligations") + g("marital")
        l7 = l1 - l6
        if l7 < 0:
            raise ValueError(f"Form 706 Schedule Q transferor {'ABC'[i]}: line 7 can't be negative.")
        l10 = g("federal_tax") + adj["tax"]
        l14 = l10 + g("state_tax") + g("foreign_tax") + g("other_tax")
        l15 = g("tentative_taxable_estate") + adj["fmv9"] - l14
        if l15 <= 0:
            raise ValueError(f"Form 706 Schedule Q transferor {'ABC'[i]}: line 15 must be above zero.")
        l19 = g("net_federal_tax") + adj["tax"] + g("credit_2012") + g("credit_prior")
        cols.append({"7": l7, "15": l15, "19": l19, "20": _cents(l7 / l15 * l19),
                     "death_date": t.get("death_date")})
    l8 = sum((c["7"] for c in cols), ZERO)
    x = transferee
    gx = lambda k: _amt(f"transferee {k}", x.get(k))
    l21, l22, l25, l26, l27 = gx("line21"), gx("line22"), gx("line25"), gx("line26"), gx("line27")
    if l22 - l25 <= 0:
        raise ValueError("Form 706 Schedule Q line 22 minus line 25 must be above zero.")
    l24 = l22 - l8
    l28 = _cents(l8 / (l22 - l25) * l27)
    l29 = l27 - l28
    l30 = l25 + l26 + l29
    l31a = l24 - l30
    if l31a < 0:
        raise ValueError("Form 706 Schedule Q line 31(a) is below zero; the instructions don't say "
                         "how to treat it.")
    l31c = l31a + gx("line31b")
    l32 = _cents(tentative_tax(l31c))
    l33e = gx("line33a") + gx("line33b") + gx("line33c") + gx("line33d")
    l34 = l32 - l33e
    if l34 < 0:
        raise ValueError("Form 706 Schedule Q line 34 is below zero; the instructions don't say "
                         "how to treat it.")
    l35 = l21 - l34
    if l35 < 0:
        raise ValueError("Form 706 Schedule Q line 35 can't be negative.")
    out = []
    total = ZERO
    for c in cols:
        pct = percent_allowed(c["death_date"], x.get("death_date"))
        q1 = _cents(c["7"] / l8 * l35) if l8 > 0 else ZERO
        q3 = min(q1, c["20"])
        q5 = _cents(q3 * Decimal(pct) / Decimal(100))
        total += q5
        out.append({"line1": q1, "line2": c["20"], "line3": q3, "percent": pct, "line5": q5})
    return {"worksheet": {"8": l8, "24": l24, "28": l28, "31a": l31a, "32": l32, "34": l34,
                          "35": l35},
            "columns": out, "line6_to_part2_line14": total,
            "section_2013f_box": section_2013f_adjustments is not False}
