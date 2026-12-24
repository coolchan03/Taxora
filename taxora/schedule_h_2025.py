"""Schedule H (Form 1040) 2025: household employment taxes, lines A-C and 1-26.

Sources (official IRS 2025 text, fetched from irs.gov/pub/irs-prior):
  f1040sh--2025.pdf (sha256 d04de932bd7d960ba09b3a913cde9bf35c1deec34c5c9b51cdff8c0b1bfdf83a):
    lines A-C, Part I lines 1-9 (12.4%, 2.9%, 0.9%), Part II lines 10-24 (Section A 0.6%;
    Section B columns (a)-(h), 6.0% and 5.4%), Part III lines 25-27.
  i1040sh--2025.pdf (sha256 3e4b07dd0867386395ea6bd162e5c2cbc172cbd350dcee66d1eaf1ea05e67f7a):
    the $2,800 test (all of that employee's cash wages count once it is met); line 1 limited to
    the first $176,100 of each employee's cash wages; line 5 the wages over $200,000 per
    employee; line 15/20 the first $7,000 per employee, leaving out cash wages paid to your
    spouse, your child under 21 or your parent; Section A only when lines 10-12 are all Yes and
    line 10 is answered No for a credit reduction state; Section B column (h) holds contributions
    paid by April 15, 2026; Worksheet 1 (late contributions, 90%) and Worksheet 2 (credit
    reduction states: for 2025 California 0.012 and the U.S. Virgin Islands 0.045, every other
    state 0.000).

Entered facts, because they need the records and Pub. 926: whether an employee's wages are
exempt from social security and Medicare (spouse, child under 21, parent, an employee under 18
whose principal occupation isn't household work); whether they're left out of FUTA wages
(spouse, child under 21, parent); the line C / line 9 quarterly $1,000 test across 2024 and
2025; the state experience rates and contributions; contributions paid late; and the FUTA
taxable wages of each credit reduction state. Fiscal year filers and Puerto Rico employers
(no line 7) aren't covered. Each multiplication rounds half up to cents. Part IV (address and
signature for those not filing Form 1040) is the filer's, not figured here.
"""
from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money

ZERO = Decimal("0.00")
CENT = Decimal("0.01")
TEST_2800 = Decimal("2800")
SS_WAGE_BASE = Decimal("176100")
ADDL_MEDICARE_THRESHOLD = Decimal("200000")
FUTA_WAGE_BASE = Decimal("7000")
CREDIT_REDUCTION_2025 = {"CA": Decimal("0.012"), "VI": Decimal("0.045")}
STATES = ("AK AL AR AZ CA CO CT DC DE FL GA HI IA ID IL IN KS KY LA MA MD ME MI MN MO MS MT NC "
          "ND NE NH NJ NM NV NY OH OK OR PA PR RI SC SD TN TX UT VA VI VT WA WI WV WY").split()


def _amt(label, value):
    if value is None:
        raise ValueError(f"Missing Schedule H (Form 1040) entry: {label}.")
    v = money(str(value))
    if v < 0:
        raise ValueError(f"Schedule H (Form 1040) {label} can't be negative.")
    return v


def _r(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def _bool(label, value):
    if type(value) is not bool:
        raise ValueError(f"Schedule H (Form 1040) {label} must be True or False.")
    return value


def _state(label, value):
    if value not in STATES:
        raise ValueError(f"Schedule H (Form 1040) {label} must be a state's two-letter "
                         "abbreviation (Worksheet 2 list).")
    return value


def schedule_h(*, employees, income_tax_withheld="0", quarter_1000_test, futa=None):
    """Schedule H lines A-C and 1-26.

    employees: [{"name", "cash_wages", "fica_exempt": bool, "futa_exempt": bool}], cash wages
        paid in 2025. quarter_1000_test: the line C / line 9 answer.
    futa (needed when the quarterly test is met): either
        {"section": "A", "state", "contributions"} (lines 10-12 all Yes), or
        {"section": "B", "rows": [{"state", "taxable_wages", "experience_rate" (optional decimal
         fraction), "contributions_paid"}], "late_contributions" (Worksheet 1 line 4, optional),
         "credit_reduction_wages" ({state: FUTA taxable wages}, for California or the U.S.
         Virgin Islands)}.
    """
    if not isinstance(employees, (list, tuple)):
        raise ValueError("employees must be a list.")
    rows = []
    for i, e in enumerate(employees):
        label = e.get("name") or f"employee {i + 1}"
        rows.append({"name": label, "wages": _amt(f"{label} cash wages", e.get("cash_wages")),
                     "fica_exempt": _bool(f"{label} fica_exempt", e.get("fica_exempt")),
                     "futa_exempt": _bool(f"{label} futa_exempt", e.get("futa_exempt"))})
    withheld = _amt("line 7 federal income tax withheld", income_tax_withheld)
    quarter = _bool("quarter_1000_test", quarter_1000_test)

    fica = [r for r in rows if not r["fica_exempt"] and r["wages"] >= TEST_2800]
    out = {"A": bool(fica)}
    out["B"] = None if out["A"] else withheld > 0
    out["C"] = None if (out["A"] or out["B"]) else quarter
    if not out["A"] and not out["B"] and not quarter:
        out.update({"file": False, "26": ZERO, "schedule2_line9": ZERO})
        return out
    out["file"] = True
    part1 = out["A"] or out["B"]
    if part1:
        out["1"] = sum((min(r["wages"], SS_WAGE_BASE) for r in fica), ZERO)
        out["2"] = _r(out["1"] * Decimal("0.124"))
        out["3"] = sum((r["wages"] for r in fica), ZERO)
        out["4"] = _r(out["3"] * Decimal("0.029"))
        out["5"] = sum((max(r["wages"] - ADDL_MEDICARE_THRESHOLD, ZERO) for r in fica), ZERO)
        out["6"] = _r(out["5"] * Decimal("0.009"))
        out["7"] = withheld
        out["8"] = out["2"] + out["4"] + out["6"] + out["7"]
        out["9"] = quarter
        if not quarter:
            out.update({"26": out["8"], "schedule2_line9": out["8"]})
            return out
    elif withheld:
        raise ValueError("Line 7 is reached only through line A or B.")

    futa_wages = sum((min(r["wages"], FUTA_WAGE_BASE) for r in rows if not r["futa_exempt"]),
                     ZERO)
    if not isinstance(futa, dict) or futa.get("section") not in ("A", "B"):
        raise ValueError("The quarterly $1,000 test is met, so Part II needs futa with "
                         "section 'A' or 'B'.")
    if futa["section"] == "A":
        extra = set(futa) - {"section", "state", "contributions"}
        if extra:
            raise ValueError(f"Unknown Section A entries: {sorted(extra)}.")
        st = _state("line 13 state", futa.get("state"))
        if st in CREDIT_REDUCTION_2025:
            raise ValueError(f"{st} is a 2025 credit reduction state: line 10 is No, so use "
                             "Section B.")
        out.update({"13": st, "14": _amt("line 14 contributions", futa.get("contributions")),
                    "15": futa_wages})
        out["16"] = _r(futa_wages * Decimal("0.006"))
        futa_tax = out["16"]
    else:
        futa_tax = _section_b(out, futa, futa_wages)
    out["25"] = out["8"] if part1 else ZERO
    out["26"] = futa_tax + out["25"]
    out["schedule2_line9"] = out["26"]
    return out


def _section_b(out, futa, futa_wages):
    extra = set(futa) - {"section", "rows", "late_contributions", "credit_reduction_wages"}
    if extra:
        raise ValueError(f"Unknown Section B entries: {sorted(extra)}.")
    rows = futa.get("rows")
    if not rows:
        raise ValueError("Section B needs at least one line 17 row (columns (a), (b) and (h)).")
    line17, tot_g, tot_h = [], ZERO, ZERO
    for i, r in enumerate(rows):
        st = _state(f"line 17 row {i + 1} column (a)", r.get("state"))
        b = _amt(f"line 17 row {i + 1} column (b)", r.get("taxable_wages"))
        h = _amt(f"line 17 row {i + 1} column (h)", r.get("contributions_paid"))
        row = {"a": st, "b": b, "h": h}
        if r.get("experience_rate") is not None:
            d = Decimal(str(r["experience_rate"]))
            if not (0 <= d <= 1):
                raise ValueError("An experience rate is a fraction between 0 and 1.")
            row["d"] = d
            row["e"] = _r(b * Decimal("0.054"))
            row["f"] = _r(b * d)
            row["g"] = max(row["e"] - row["f"], ZERO)
        else:
            row["g"] = ZERO  # no experience rate: only columns (a), (b) and (h)
        tot_g += row["g"]
        tot_h += h
        line17.append(row)
    out["17"] = line17
    out["18"] = {"g": tot_g, "h": tot_h}
    out["19"] = tot_g + tot_h
    out["20"] = futa_wages
    out["21"] = _r(futa_wages * Decimal("0.06"))
    out["22"] = _r(futa_wages * Decimal("0.054"))
    credit = min(out["19"], out["22"])
    late = _amt("late contributions (Worksheet 1 line 4)", futa.get("late_contributions", "0"))
    if late:
        w = {"1": out["22"], "2": out["19"]}
        w["3"] = max(w["1"] - w["2"], ZERO)
        w["4"] = late
        w["5"] = min(w["3"], w["4"])
        w["6"] = _r(w["5"] * Decimal("0.90"))
        w["7"] = w["2"] + w["6"]
        w["8"] = min(w["1"], w["7"])
        out["worksheet1"] = w
        credit = w["8"]
    reduction_states = sorted({r["a"] for r in line17} & set(CREDIT_REDUCTION_2025))
    if reduction_states:
        given = futa.get("credit_reduction_wages") or {}
        missing = [s for s in reduction_states if s not in given]
        if missing:
            raise ValueError(f"Worksheet 2 needs the FUTA taxable wages for {', '.join(missing)} "
                             "(a 2025 credit reduction state).")
        lines = {}
        for s in reduction_states:
            wages = _amt(f"Worksheet 2 {s} FUTA taxable wages", given[s])
            lines[s] = {"wages": wages, "rate": CREDIT_REDUCTION_2025[s],
                        "reduction": _r(wages * CREDIT_REDUCTION_2025[s])}
        total = sum((v["reduction"] for v in lines.values()), ZERO)
        out["worksheet2"] = {"1": credit, "2": futa_wages, "3": lines, "4": total,
                             "5": max(credit - total, ZERO)}
        credit = out["worksheet2"]["5"]
    out["23"] = credit
    out["24"] = out["21"] - credit
    return out["24"]
