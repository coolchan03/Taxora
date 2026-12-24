"""California 2025 Form 541, fiduciary income tax return, Side 1 lines 1-44 with Schedules A, B and G.

Sources (pinned in data/ca-2025-sources-sha256.json): 2025-541.pdf (the form) and 2025-541-booklet.html (the 2025
Fiduciary Income Tax Booklet, with the 2025 Tax Rate Schedule and the line instructions).
  Side 1: 9 = 1 to 8; 15c = 15a + 15b; 16 = 10 to 14 + 15c; 17 = 9 - 16; 18 = Schedule B line 15; 20a = 17 - 18;
  21a = the rate schedule on 20a; 21b = other taxes plus the S-portion ESBT tax (20b x 12.3%, "the highest rate
  applicable to individuals"); 21d = 21a + 21b; 22 = exemption credit ($10 estate, $1 trust, $153 qualified
  disability trust, none on a final distribution); 24 = 22 + 23; 25 = 21d - 24, not below zero;
  27 = 1% of (20a + 20b - $1,000,000) (Behavioral Health Services Tax worksheet); 28 = 25 + 26 + 27;
  34 = 29 to 33; 36 = 34 - 35 and 37 = 35 - 34 (the larger side); 38 = 28 - 36 and 39 = 36 - 28;
  41 = 39 - 40; 43 = 41 - 42 when zero or more, otherwise 44 = the difference; with nothing on 41, 44 = 37 + 38 + 42.
  Rate schedule: 1% to $11,079; $110.79 + 2% to $26,264; $414.49 + 4% to $41,452; $1,022.01 + 6% to $57,542;
  $1,987.41 + 8% to $72,724; $3,201.97 + 9.3% to $371,479; $30,986.19 + 10.3% to $445,771; $38,638.27 + 11.3% to
  $742,953; $72,219.84 + 12.3% over.
  Schedule D (541) (2025-541-d.pdf): 1 (f) = (d) - (e); 5 = 1 (f) + 2 + 3 + 4; 8 = 5 + 6 - 7 (the carryover is a loss);
  9 (c) = 8, split between beneficiaries (a) and the fiduciary (b); a net gain goes to Side 1 line 4, a net loss as
  line 10, the smaller of the loss and $3,000.
  Schedule A: 1c = 1a + 1b; 3 = 1c - 2; 5 = 3 + 4 (to Side 1 line 13).
  Schedule B: 1 = Side 1 line 17; 4 = Schedule A line 4; 6 = minus a Side 1 line 4 gain, or the loss as a positive
  number; 7 = 1 to 6; 11 = 9 + 10; 13 = 11 - 12; 14 = 7 - 2; 15 = the smaller of 13 and 14.
  Schedule G (trusts with nonresident trustees or noncontingent beneficiaries): C = B x CA trustees / all trustees;
  D = B - C; E = D x CA beneficiaries / all beneficiaries; F = A + C + E (to Side 1 lines 1-9);
  H = G x line 9 F / (line 9 A + line 9 B) (to Side 1 lines 10-15b); column G line 13 is Schedule A line 5.
Readings: whole dollars; Schedule G columns C and E rounded per line, the column H ratio not rounded;
  Schedule B line 15 not below zero.
Refused: unreviewed input; bankruptcy estates (figured on Form 540), qualified settlement funds (corporate rates) and
  REMICs; Schedule G with no trustees or beneficiaries counted, or with every trustee or beneficiary a California
  resident (all income is then taxable, so Schedule G is not completed); line 40 above line 39; unknown lines.
Entered, not computed: income and deduction lines (line 4 can come from schedule_d), Schedule B lines 2, 3, 5,
  8-10 and 12, Schedule D-1, credits (line 23 and Schedule P), AMT (line 26), payments, use tax, voluntary contributions. Line 45 (shown, not added to lines 43 and 44, as the booklet's
  instructions for those lines say) comes from form FTB 5805 when given as ftb5805 (state_ca_5805).
"""
from decimal import Decimal

from taxora._state_lines import ZERO, nonneg, signed, whole
from taxora.release_scope import require_state_package

_P = "California 541"
ENTITY = ("estate", "trust", "qualified_disability_trust")
ENTRY_CHOICES = {"entity": ENTITY}
EXEMPTION_CREDIT = {"estate": 10, "trust": 1, "qualified_disability_trust": 153}
ESBT_RATE = Decimal("0.123")
SCHEDULE = ((11079, Decimal("0"), Decimal("0.01"), 0), (26264, Decimal("110.79"), Decimal("0.02"), 11079),
            (41452, Decimal("414.49"), Decimal("0.04"), 26264), (57542, Decimal("1022.01"), Decimal("0.06"), 41452),
            (72724, Decimal("1987.41"), Decimal("0.08"), 57542), (371479, Decimal("3201.97"), Decimal("0.093"), 72724),
            (445771, Decimal("30986.19"), Decimal("0.103"), 371479),
            (742953, Decimal("38638.27"), Decimal("0.113"), 445771), (None, Decimal("72219.84"), Decimal("0.123"), 742953))
INCOME = ("1", "2", "3", "4", "5", "6", "7", "8")
INCOME_SIGNED = ("3", "4", "5", "6", "7", "8")
DEDUCTIONS = ("10", "11", "12", "14", "15a", "15b")
B_ENTERED = ("2", "3", "5", "8", "9", "10", "12")
PAYMENTS = ("29", "30", "31", "32", "33", "35", "40", "42")


def tax(amount):
    require_state_package("CA")
    a = max(Decimal(amount), ZERO)
    for top, base, rate, over in SCHEDULE:
        if top is None or a <= top:
            return whole(base + rate * (a - over))


def _amt(label, v, negative=False):
    v = "0" if v in (None, "") else str(v)
    return signed(v) if negative else nonneg(_P, label, v)


def _known(label, given, allowed):
    extra = set(given) - set(allowed)
    if extra:
        raise ValueError(f"{_P} {label}: unknown lines {sorted(extra)}.")


def schedule_d(*, sales=(), installment="0", pass_through="0", distributions="0", d1_gain="0", carryover="0",
               beneficiaries_share="0"):
    """Schedule D (541): sales are (gross sales price, cost or other basis) pairs."""
    require_state_package("CA")
    out = {"1f": ZERO}
    for i, (price, basis) in enumerate(sales, 1):
        out[f"1f_{i}"] = _amt(f"Schedule D line 1 row {i} sales price", price) - _amt(f"Schedule D line 1 row {i} basis", basis)
        out["1f"] += out[f"1f_{i}"]
    out["2"] = _amt("Schedule D line 2", installment)
    out["3"] = _amt("Schedule D line 3", pass_through, True)
    out["4"] = _amt("Schedule D line 4", distributions)
    out["5"] = out["1f"] + out["2"] + out["3"] + out["4"]
    out["6"] = _amt("Schedule D line 6", d1_gain)
    out["7"] = _amt("Schedule D line 7 (capital loss carryover)", carryover)
    out["8"] = out["5"] + out["6"] - out["7"]
    out["9c"] = out["8"]
    out["9a"] = _amt("Schedule D line 9 column (a)", beneficiaries_share, True)
    out["9b"] = out["9c"] - out["9a"]
    out["10"] = min(-out["9c"], Decimal(3000)) if out["9c"] < 0 else ZERO
    out["to_541_line_4"] = out["9c"] if out["9c"] >= 0 else -out["10"]
    return out


def compute_541(*, entity="trust", income=None, deductions=None, schedule_a=None, schedule_b=None, schedule_g=None,
                final_distribution=False, esbt_s_portion="0", other_taxes="0", credits="0", amt="0", payments=None,
                special=None, ftb5805=None, reviewed=False):
    """income: Side 1 lines 1-8; deductions: 10, 11, 12, 14, 15a, 15b; schedule_a: 1a, 1b, 2, 4;
    schedule_b: 2, 3, 5, 8, 9, 10, 12; schedule_g: {"ca_trustees", "trustees", "ca_beneficiaries", "beneficiaries",
    "income": {line: (column A, column B)}, "deductions": {line: column G}} in place of income and deductions;
    payments: 29-33, 35 (use tax), 40, 42; special: "bankruptcy", "qsf" or "remic" (refused).
    """
    require_state_package("CA")
    if reviewed is not True:
        raise ValueError(f"{_P} input must be reviewed.")
    if special:
        raise ValueError(f"{_P}: bankruptcy estates, qualified settlement funds and REMICs are not figured here.")
    if entity not in ENTITY:
        raise ValueError(f"{_P}: entity must be one of {ENTITY}.")
    out = {}
    sa = dict(schedule_a or {})
    _known("Schedule A", sa, ("1a", "1b", "2", "4"))
    for k in ("1a", "1b", "2", "4"):
        out[f"A{k}"] = _amt(f"Schedule A line {k}", sa.get(k))
    out["A1c"] = out["A1a"] + out["A1b"]
    out["A3"] = max(out["A1c"] - out["A2"], ZERO)
    out["A5"] = out["A3"] + out["A4"]
    if schedule_g:
        if income or deductions:
            raise ValueError(f"{_P}: with Schedule G, Side 1 income and deductions come from columns F and H.")
        g = dict(schedule_g)
        _known("Schedule G", g, ("ca_trustees", "trustees", "ca_beneficiaries", "beneficiaries", "income", "deductions"))
        cnt = {k: int(g.get(k, 0)) for k in ("ca_trustees", "trustees", "ca_beneficiaries", "beneficiaries")}
        if min(cnt.values()) < 0 or cnt["trustees"] < 1 or cnt["beneficiaries"] < 1 \
                or cnt["ca_trustees"] > cnt["trustees"] or cnt["ca_beneficiaries"] > cnt["beneficiaries"]:
            raise ValueError(f"{_P} Schedule G: trustee and beneficiary counts are not valid.")
        if cnt["ca_trustees"] == cnt["trustees"] or cnt["ca_beneficiaries"] == cnt["beneficiaries"]:
            raise ValueError(f"{_P} Schedule G: all income is taxable when every trustee or every noncontingent "
                             "beneficiary is a California resident; Schedule G is not completed.")
        out.update({f"G1{x}": cnt[k] for x, k in zip("abdf", ("ca_trustees", "trustees", "ca_beneficiaries",
                                                                "beneficiaries"))})
        out["G1b"], out["G1c"] = cnt["trustees"] - cnt["ca_trustees"], cnt["trustees"]
        out["G1e"] = cnt["beneficiaries"] - cnt["ca_beneficiaries"]
        gi = dict(g.get("income") or {})
        _known("Schedule G income", gi, INCOME)
        for ln in INCOME:
            a, b = gi.get(ln, (0, 0))
            a, b = _amt(f"Schedule G line {ln} column A", a, True), _amt(f"Schedule G line {ln} column B", b, True)
            c = whole(b * cnt["ca_trustees"] / cnt["trustees"])
            d = b - c
            e = whole(d * cnt["ca_beneficiaries"] / cnt["beneficiaries"])
            for col, v in zip("ABCDEF", (a, b, c, d, e, a + c + e)):
                out[f"G{ln}{col}"] = v
            out[ln] = out[f"G{ln}F"]
        for col in "ABCDEF":
            out[f"G9{col}"] = sum((out[f"G{n}{col}"] for n in INCOME), ZERO)
        gd = dict(g.get("deductions") or {})
        _known("Schedule G deductions", gd, DEDUCTIONS)
        share_top, share_bottom = out["G9F"], out["G9A"] + out["G9B"]
        for ln in DEDUCTIONS + ("13",):
            gv = out["A5"] if ln == "13" else _amt(f"Schedule G line {ln} column G", gd.get(ln))
            out[f"G{ln}G"] = gv
            out[f"G{ln}H"] = out[ln] = whole(gv * share_top / share_bottom) if share_bottom > 0 else ZERO
        out["G16G"] = sum((out[f"G{n}G"] for n in DEDUCTIONS + ("13",)), ZERO)
        out["G16H"] = sum((out[f"G{n}H"] for n in DEDUCTIONS + ("13",)), ZERO)
    else:
        inc, ded = dict(income or {}), dict(deductions or {})
        _known("income", inc, INCOME)
        _known("deductions", ded, DEDUCTIONS)
        for ln in INCOME:
            out[ln] = _amt(f"line {ln}", inc.get(ln), ln in INCOME_SIGNED)
        for ln in DEDUCTIONS:
            out[ln] = _amt(f"line {ln}", ded.get(ln))
        out["13"] = out["A5"]
    out["9"] = sum((out[n] for n in INCOME), ZERO)
    out["15c"] = out["15a"] + out["15b"]
    out["16"] = out["10"] + out["11"] + out["12"] + out["13"] + out["14"] + out["15c"]
    out["17"] = out["9"] - out["16"]
    # Schedule B
    sb = dict(schedule_b or {})
    _known("Schedule B", sb, B_ENTERED)
    for k in B_ENTERED:
        out[f"B{k}"] = _amt(f"Schedule B line {k}", sb.get(k))
    out["B1"], out["B4"], out["B6"] = out["17"], out["A4"], -out["4"]
    out["B7"] = sum((out[f"B{n}"] for n in "123456"), ZERO)
    out["B11"] = out["B9"] + out["B10"]
    out["B13"] = out["B11"] - out["B12"]
    out["B14"] = out["B7"] - out["B2"]
    out["B15"] = out["18"] = max(min(out["B13"], out["B14"]), ZERO)
    # tax
    out["20a"] = out["17"] - out["18"]
    out["20b"] = _amt("line 20b", esbt_s_portion)
    out["21a"] = tax(out["20a"])
    out["21b"] = _amt("line 21b other taxes", other_taxes) + whole(out["20b"] * ESBT_RATE)
    out["21d"] = out["21a"] + out["21b"]
    out["22"] = ZERO if final_distribution else Decimal(EXEMPTION_CREDIT[entity])
    out["23"] = _amt("line 23", credits)
    out["24"] = out["22"] + out["23"]
    out["25"] = max(out["21d"] - out["24"], ZERO)
    out["26"] = _amt("line 26", amt)
    out["27"] = whole(max(out["20a"] + out["20b"] - 1000000, ZERO) * Decimal("0.01"))
    out["28"] = out["25"] + out["26"] + out["27"]
    pm = dict(payments or {})
    _known("payments", pm, PAYMENTS)
    for k in PAYMENTS:
        out[k] = _amt(f"line {k}", pm.get(k))
    if ftb5805 is not None:
        from taxora.state_ca_5805 import compute_5805
        given = dict(ftb5805)
        if {"line1", "line3", "separate"} & set(given):
            raise ValueError(f"{_P}: form FTB 5805 takes lines 1 and 3 from Form 541 (lines 28, 29 and 31) and fills line 45.")
        out["ftb_5805"] = compute_5805(line1=str(out["28"]), line3=str(out["29"] + out["31"]), **given)
        out["45"] = out["ftb_5805"]["penalty"]
    out["34"] = out["29"] + out["30"] + out["31"] + out["32"] + out["33"]
    out["36"] = max(out["34"] - out["35"], ZERO)
    out["37"] = max(out["35"] - out["34"], ZERO)
    out["38"] = max(out["28"] - out["36"], ZERO)
    out["39"] = max(out["36"] - out["28"], ZERO)
    if out["40"] > out["39"]:
        raise ValueError(f"{_P} line 40 cannot be more than the overpayment on line 39.")
    out["41"] = out["39"] - out["40"]
    if out["41"] > 0:
        rest = out["41"] - out["42"]
        out["43"], out["44"] = max(rest, ZERO), max(-rest, ZERO) + out["37"] + out["38"]
    else:
        out["43"], out["44"] = ZERO, out["37"] + out["38"] + out["42"]
    return out


from taxora.entry_state_tables import record as _record, tuples as _tuples  # noqa: E402

_COLS4 = _record(("a", "Column A"), ("b", "Column B"), ("c", "Column C"), ("d", "Column D"))
ENTRY_TABLES = {**globals().get("ENTRY_TABLES", {}), "ftb5805": _record(
    ("prior_year_tax", "FTB 5805 line 5: 2024 tax (blank with no full-year 2024 return)"),
    ("prior_agi_over_limit", "2024 AGI over $150,000", "bool"),
    ("agi_over_million", "2025 AGI of $1,000,000 or more", "bool"),
    ("short_method", "Short method", _record(("estimated_payments", "Estimated tax paid"),
                                             ("days_paid_early", "Days the underpayment was paid before April 15, 2026", "count"))),
    ("regular_method", "Worksheet II, regular method", _record(
        ("estimated_payments", "Line 2: estimated tax paid in each period", _COLS4),
        ("withheld", "Withholding actually withheld in each period", _COLS4),
        ("subsequent_payments", "Payments after the due dates", _tuples(("date", "Date (YYYY-MM-DD)"), ("amount", "Amount"))),
        ("annualized_line1", "Line 1 from the annualized schedule", _COLS4))))}
