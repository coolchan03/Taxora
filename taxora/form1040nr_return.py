"""Form 1040-NR (2025) Schedule NEC and lines 11b-37, for individuals.

Sources: f1040nr--2025.pdf (lines 11b-38), f1040nrn--2025.pdf (Schedule NEC lines 1-18),
i1040nr--2025.pdf (Line 16; Schedule NEC line 8: 85% of U.S. social security benefits;
lines 16-18: gains and losses count only if the taxpayer was in the United States at least
183 days in 2025, no capital loss carryover, losses beyond gains aren't allowed).

Line 16 uses the 2025 Tax Table or Tax Computation Worksheet and, for effectively connected
qualified dividends or net capital gain, the Qualified Dividends and Capital Gain Tax
Worksheet (taxora/individual_regular_tax.py), as the i1040nr Line 16 instructions direct.
Refused: estates and trusts (Schedule W, line 13b), treaty-exempt income, column (d) without
a stated rate. Screens and printing belong to the UI work.
"""
from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP

from taxora.individual_regular_tax import ordinary_tax, preferential_tax
from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
CENT = Decimal("0.01")
NEC_LINES = ("1a", "1b", "1c", "2a", "2b", "2c", "3", "4", "5", "6", "7", "11", "12")
COLUMNS = {"a": Decimal("0.10"), "b": Decimal("0.15"), "c": Decimal("0.30")}
STATUSES = ("single", "mfs", "qss")
INPUTS = ("12", "13a", "13c", "17", "19", "20", "23b", "23c", "25a", "25b", "25c", "25e",
          "25f", "25g", "26", "28", "29", "30", "31")
SS_INCLUDED = Decimal("0.85")
DAYS_REQUIRED = 183


def _amt(label, value, *, signed=False):
    if value is None:
        raise refuse('Form 1040NR', 'n/a', f"Missing Form 1040-NR input: {label}.", f"Missing Form 1040-NR input: {label}.")
    v = money(str(value))
    if v < 0 and not signed:
        raise refuse('Form 1040NR', 'n/a', f"Form 1040-NR {label} can't be negative.", f"Form 1040-NR {label} can't be negative.")
    return v


def _round(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def schedule_nec(*, rows=None, column_d_rate=None, social_security_benefits="0.00",
                 canada_gambling=None, capital_rows=None, days_in_us=None, schedule_oi=None):
    """Schedule NEC lines 1-18.

    rows: {line: {"a"|"b"|"c"|"d": amount}} for lines 1a-7, 11 and 12.
    column_d_rate: the rate for column (d), as a decimal fraction string (e.g. "0.05").
    social_security_benefits: total U.S. benefits; 85% goes on line 8, column (c).
    canada_gambling: {"winnings", "losses"} for a resident of Canada (line 10, column (c)).
    capital_rows: [{"d": sales price, "e": cost}] for line 16; days_in_us is then required.
    schedule_oi: a form1040nr_schedule_oi.schedule_oi result. Its item H days for 2025 is the
        day count for lines 16-18; days_in_us, if also given, must equal it.
    """
    if schedule_oi is not None:
        if not isinstance(schedule_oi, dict) or not isinstance(schedule_oi.get("H"), dict) \
                or 2025 not in schedule_oi["H"]:
            raise refuse('Form 1040NR', 'n/a', "schedule_oi must be a Schedule OI result with item H days for 2025.", "schedule_oi must be a Schedule OI result with item H days for 2025.")
        oi_days = schedule_oi["H"][2025]
        if days_in_us is not None and days_in_us != oi_days:
            raise refuse('Form 1040NR', 'n/a', "Days in the United States in 2025 must equal Schedule OI item H (2025).", "Days in the United States in 2025 must equal Schedule OI item H (2025).")
        days_in_us = oi_days
    cols = {c: {} for c in ("a", "b", "c", "d")}
    for line, entry in (rows or {}).items():
        if line not in NEC_LINES:
            raise refuse('Form 1040NR', 'see message', f"Schedule NEC line {line!r} isn't an entry line here.", f"Schedule NEC line {line!r} isn't an entry line here.")
        for col, value in entry.items():
            if col not in cols:
                raise refuse('Form 1040NR', 'n/a', f"Schedule NEC column {col!r} doesn't exist.", f"Schedule NEC column {col!r} doesn't exist.")
            cols[col][line] = _amt(f"Schedule NEC line {line} column ({col})", value)
    ss = _amt("social security benefits", social_security_benefits)
    cols["c"]["8"] = _round(ss * SS_INCLUDED)

    l17_loss = l17_gain = ZERO
    if capital_rows:
        if days_in_us is None or type(days_in_us) is not int or days_in_us < 0:
            raise refuse('Form 1040NR', '16', "Days in the United States in 2025 are required for lines 16-18.", "Days in the United States in 2025 are required for lines 16-18.")
        for i, r in enumerate(capital_rows):
            d = _amt(f"line 16 row {i + 1} sales price", r.get("d"))
            e = _amt(f"line 16 row {i + 1} cost", r.get("e"))
            if e > d:
                l17_loss += e - d
            else:
                l17_gain += d - e
    l18 = max(l17_gain - l17_loss, ZERO)
    if capital_rows and days_in_us < DAYS_REQUIRED:
        l18 = ZERO  # gains aren't subject to U.S. tax under 183 days (i1040nr lines 16-18)
    cols["c"]["9"] = l18

    if canada_gambling is not None:
        w = _amt("Canada gambling winnings", canada_gambling.get("winnings"))
        lo = _amt("Canada gambling losses", canada_gambling.get("losses"))
        cols["c"]["10c"] = max(w - lo, ZERO)

    rates = dict(COLUMNS)
    if cols["d"]:
        if column_d_rate is None:
            raise refuse('Form 1040NR', 'n/a', "Schedule NEC column (d) needs its rate; refused.", "Schedule NEC column (d) needs its rate; refused.")
        rate = Decimal(str(column_d_rate))
        if not (ZERO <= rate <= 1):
            raise refuse('Form 1040NR', 'n/a', "Schedule NEC column (d) rate must be between 0 and 1.", "Schedule NEC column (d) rate must be between 0 and 1.")
        rates["d"] = rate
    l13 = {c: sum(cols[c].values(), ZERO) for c in cols}
    l14 = {c: _round(l13[c] * rates[c]) if c in rates else ZERO for c in cols}
    return {"columns": cols, "17": {"loss": l17_loss, "gain": l17_gain}, "18": l18,
            "13": l13, "14": l14, "15": sum(l14.values(), ZERO)}


def tax_lines(*, income, filing_status, lines, nec=None, eci_qualified_dividends="0.00",
              eci_net_capital_gain="0.00", line35a="0.00", line36="0.00", schedule_a=None,
              india_student=False):
    """Lines 11b-37 for an individual.

    income: a taxora.form1040nr_chain.compute_income result (line 11a).
    lines: entries for 12, 13a, 13c, 17, 19, 20, 23b, 23c, 25a-25c, 25e-25g, 26, 28-31.
    nec: a schedule_nec result; its line 15 goes on line 23a.
    schedule_a: a form1040nr_schedule_a.schedule_a result; its line 8 goes on line 12.
    india_student: True for an eligible student or business apprentice under Article 21(2) of the
        U.S.-India treaty; line 12 is the 2025 Form 1040 standard deduction for the filing status
        (i1040nr 2025, Line 12). Cannot be combined with Schedule A or an entered line 12.
    """
    if filing_status not in STATUSES:
        raise refuse('Form 1040NR', 'n/a', "Form 1040-NR individuals file as single, mfs or qss here; estates and "
                         "trusts (Schedule W) are refused.", "Form 1040-NR individuals file as single, mfs or qss here; estates and "
                         "trusts (Schedule W) are refused.")
    if "13b" in lines and _amt("line 13b", lines["13b"]) != 0:
        raise refuse('Form 1040NR', 'n/a', "Line 13b exemptions are for estates and trusts only; refused.", "Line 13b exemptions are for estates and trusts only; refused.")
    extra = set(lines) - set(INPUTS) - {"13b"}
    if extra:
        raise refuse('Form 1040NR', 'n/a', f"Unknown Form 1040-NR lines: {sorted(extra)}.", f"Unknown Form 1040-NR lines: {sorted(extra)}.")
    if type(india_student) is not bool:
        raise refuse('Form 1040NR', 'n/a', "india_student must be True or False.", "india_student must be True or False.")
    if india_student:
        if schedule_a is not None or "12" in lines:
            raise refuse('Form 1040NR', '12', "Give India student standard deduction, Schedule A (Form 1040-NR) or line "
                             "12, not more than one.", "Give India student standard deduction, Schedule A (Form 1040-NR) or line "
                             "12, not more than one.")
        from taxora.individual_deductions import BASE as STANDARD_BASE
        lines = {**lines, "12": f"{Decimal(STANDARD_BASE[filing_status]) / 100:.2f}"}
    if schedule_a is not None:
        if "12" in lines:
            raise refuse('Form 1040NR', '12', "Give either Schedule A (Form 1040-NR) or line 12, not both.", "Give either Schedule A (Form 1040-NR) or line 12, not both.")
        if not isinstance(schedule_a, dict):
            raise refuse('Form 1040NR', 'n/a', "schedule_a must be a Schedule A (Form 1040-NR) result.", "schedule_a must be a Schedule A (Form 1040-NR) result.")
        needed = ("1b", "5", "6", "7", "8", "filing_status", "line11b")
        if any(key not in schedule_a for key in needed):
            raise refuse('Form 1040NR', 'n/a', "schedule_a is an incomplete Schedule A (Form 1040-NR) result; "
                             "re-run taxora.form1040nr_schedule_a.schedule_a.", "schedule_a is an incomplete Schedule A (Form 1040-NR) result; "
                             "re-run taxora.form1040nr_schedule_a.schedule_a.")
        if schedule_a["filing_status"] != filing_status:
            raise refuse('Form 1040NR', 'n/a', "Schedule A (Form 1040-NR) filing status does not match this return.", "Schedule A (Form 1040-NR) filing status does not match this return.")
        line_11b = _amt("Schedule A line 11b", schedule_a["line11b"])
        if line_11b != _amt("Form 1040-NR line 11b", income["11a"]):
            raise refuse('Form 1040NR', '11b', "Schedule A (Form 1040-NR) line 11b must equal Form 1040-NR line 11b.", "Schedule A (Form 1040-NR) line 11b must equal Form 1040-NR line 11b.")
        rebuilt = (_amt("Schedule A line 1b", schedule_a["1b"])
                   + _amt("Schedule A line 5", schedule_a["5"])
                   + _amt("Schedule A line 6", schedule_a["6"])
                   + _amt("Schedule A line 7", schedule_a["7"]))
        line_8 = _amt("Schedule A line 8", schedule_a["8"])
        if line_8 != rebuilt:
            raise refuse('Form 1040NR', '8', "Schedule A (Form 1040-NR) line 8 does not equal lines 1b + 5 + 6 + 7.", "Schedule A (Form 1040-NR) line 8 does not equal lines 1b + 5 + 6 + 7.")
        lines = {**lines, "12": line_8}
    v = {k: _amt(f"line {k}", lines.get(k)) for k in INPUTS}
    out = {"11b": income["11a"]}
    out["14"] = v["12"] + v["13a"] + v["13c"]
    out["15"] = max(out["11b"] - out["14"], ZERO)
    taxable = int(out["15"] * 100)
    qd = int(_amt("ECI qualified dividends", eci_qualified_dividends) * 100)
    cg = int(_amt("ECI net capital gain", eci_net_capital_gain) * 100)
    sp = income.get("schedule_p_lines") or {}
    if "net_capital_gain" in sp and cg != int(sp["net_capital_gain"] * 100):
        raise refuse('Form 1040NR', 'n/a', f"ECI net capital gain must equal {sp['net_capital_gain']} from Schedule D (Schedule P).", f"ECI net capital gain must equal {sp['net_capital_gain']} from Schedule D (Schedule P).")
    if qd or cg:
        due, trace = preferential_tax(taxable, qd, cg, filing_status)
    else:
        due, trace = ordinary_tax(taxable, filing_status)
    out["16"] = (Decimal(due) / 100).quantize(CENT)
    out["16_method"] = trace["method"]
    out["18"] = out["16"] + v["17"]
    out["21"] = v["19"] + v["20"]
    out["22"] = max(out["18"] - out["21"], ZERO)
    out["23a"] = nec["15"] if nec is not None else ZERO
    out["23d"] = out["23a"] + v["23b"] + v["23c"]
    out["24"] = out["22"] + out["23d"]
    out["25d"] = v["25a"] + v["25b"] + v["25c"]
    out["32"] = v["28"] + v["29"] + v["30"] + v["31"]
    out["33"] = out["25d"] + v["25e"] + v["25f"] + v["25g"] + v["26"] + out["32"]
    out["34"] = max(out["33"] - out["24"], ZERO)
    out["37"] = max(out["24"] - out["33"], ZERO)
    a35, a36 = _amt("line 35a", line35a), _amt("line 36", line36)
    if a35 + a36 > out["34"]:
        raise refuse('Form 1040NR', '34', "Lines 35a and 36 together can't be more than line 34.", "Lines 35a and 36 together can't be more than line 34.")
    out["35a"], out["36"] = a35, a36
    out.update({k: v[k] for k in INPUTS})
    return out
