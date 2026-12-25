"""Form 1041 (estates and trusts) page 1 income, deductions, taxable income, Schedule B
distribution deduction, and Schedule G Part I line 1a/9 tax via the printed 2025 Tax Rate Schedule.

Sources (pinned, official IRS 2025 text):
  f1041--2025.pdf (SHA-256 95540fbdb580102735b89866554bb0b556d37f3e6c8781c677c8398db7908c10),
  page 1 lines 1-23; line 24 = Schedule G Part I line 9 (page 2).
  f1041--2025.pdf page 2 Schedule B lines 1-15.
  i1041--2025.pdf (SHA-256 46b0412208e267bc26c3fd1542983a9a376c2685279286f5e285773b3196ffbb):
  2025 Tax Rate Schedule (Schedule G line 1a); Line 21 exemptions;
  Line 23 minimum taxable income; Line 18 Schedule B requirement.

Refused (raise ValueError), never estimated:
  - any missing input (every page 1 line must be stated; zero must be entered explicitly)
  - distribution deduction without a complete Schedule B support set, or with
    total distributions (Schedule B line 11) above accounting income (line 8) (accumulation / Schedule J)
  - entity types whose exemption/tax rules are not built here (ESBT, grantor, pooled income fund, other)
  - tax when capital gain (line 4) or qualified dividends (line 2b(2)) are present: Schedule D Tax
    Worksheet / Qualified Dividends Tax Worksheet not implemented
  - other Schedule G Part I taxes (lines 1b-8) when nonzero
Exact Decimal money. Taxable income (line 23) cannot be less than the larger of inversion gain and
excess inclusions; a negative line 22/23 result is reported as a loss (see instructions) with tax 0.
Not included: NOL computation, Schedule D, Schedule I/J, AMT, credits, QBI computation (line 20 is an input).
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from .diagnostics import refuse

CENT = Decimal("0.01")
ZERO = Decimal("0.00")

# Exemption amounts printed in i1041--2025.pdf, Line 21--Exemption.
EXEMPTIONS = {
    "decedent_estate": Decimal("600.00"),
    "simple_trust": Decimal("300.00"),              # trust required to distribute all income currently
    "qualified_disability_trust": Decimal("5100.00"),
    "other_trust": Decimal("100.00"),               # all other trusts (complex)
}

# 2025 Tax Rate Schedule printed in i1041--2025.pdf (Schedule G, line 1a).
# (over, not_over, base_tax, rate, excess_over)
RATE_SCHEDULE = (
    (Decimal("0"), Decimal("3150"), Decimal("0"), Decimal("0.10"), Decimal("0")),
    (Decimal("3150"), Decimal("11450"), Decimal("315.00"), Decimal("0.24"), Decimal("3150")),
    (Decimal("11450"), Decimal("15650"), Decimal("2307.00"), Decimal("0.35"), Decimal("11450")),
    (Decimal("15650"), None, Decimal("3777.00"), Decimal("0.37"), Decimal("15650")),
)

LINE_1_TO_8 = ("interest", "ordinary_dividends", "business_income", "capital_gain",
               "rents_royalties", "farm_income", "ordinary_gain", "other_income")
LINE_10_TO_15B = ("interest_expense", "taxes", "fiduciary_fees", "charitable",
                  "attorney_accountant_fees", "other_deductions", "nol_deduction")
REQUIRED_PAGE1 = LINE_1_TO_8 + LINE_10_TO_15B + (
    "qualified_dividends_beneficiaries", "qualified_dividends_estate",
    "estate_tax_deduction", "qbi_deduction", "inversion_gain", "excess_inclusions",
    "other_schedule_g_taxes")
SCHEDULE_B_FIELDS = ("adjusted_total_income", "tax_exempt_interest", "net_gain_schedule_d",
                     "schedule_a_line4", "schedule_a_line5", "page1_line4_gain",
                     "accounting_income", "required_current", "other_distributions",
                     "tax_exempt_in_distributions")


def _amt(name, value):
    if value is None:
        raise refuse('Form 1041', 'n/a', f"Missing Form 1041 input: {name}.", f"Missing Form 1041 input: {name}.")
    if isinstance(value, Decimal):
        value = str(value)
    return money(value)


def _sum(values):
    total = ZERO
    for v in values:
        total += v
    return total


def exemption_for(entity_type):
    if entity_type not in EXEMPTIONS:
        raise refuse('Form 1041', 'n/a', f"Form 1041 entity type not supported: {entity_type!r}.", f"Form 1041 entity type not supported: {entity_type!r}.")
    return EXEMPTIONS[entity_type]


def schedule_b(**kw):
    """Schedule B lines 1-15 (distribution deduction). All support lines are required."""
    v = {}
    for name in SCHEDULE_B_FIELDS:
        v[name] = _amt(f"Schedule B {name}", kw.get(name))
    # Line 6: page 1 line 4 gain entered as a negative number (loss entered as positive).
    line6 = -v["page1_line4_gain"]
    line1_to_6 = [v["adjusted_total_income"], v["tax_exempt_interest"], v["net_gain_schedule_d"],
                  v["schedule_a_line4"], v["schedule_a_line5"], line6]
    line7 = max(_sum(line1_to_6), ZERO)
    line11 = v["required_current"] + v["other_distributions"]
    if line11 > v["accounting_income"]:
        raise refuse('Form 1041', '11', "Schedule B line 11 exceeds line 8 accounting income: "
                         "accumulation distribution requires Schedule J; refused.", "Schedule B line 11 exceeds line 8 accounting income: "
                         "accumulation distribution requires Schedule J; refused.")
    line13 = line11 - v["tax_exempt_in_distributions"]
    line14 = max(line7 - v["tax_exempt_interest"], ZERO)
    line15 = min(line13, line14)
    return {"1": v["adjusted_total_income"], "6": line6, "7": line7, "11": line11,
            "13": line13, "14": line14, "15": line15}


def rate_tax(amount) -> Decimal:
    """Tax on an amount from the printed 2025 Tax Rate Schedule (unrounded)."""
    if amount <= 0:
        return ZERO
    for _over, not_over, base, rate, excess_over in RATE_SCHEDULE:
        if not_over is None or amount <= not_over:
            return base + rate * (amount - excess_over)
    raise AssertionError("unreachable: rate schedule is open-ended")


def qualified_dividends_worksheet(*, taxable_income, qualified_dividends,
                                  investment_interest_4952="0.00") -> Decimal:  # = Form 4952 line 4g (elected amount)
    """Qualified Dividends Tax Worksheet--Schedule G, Part I, Line 1a (2025 i1041, 23 lines).

    Only for estates/trusts that do not have to complete Schedule D (no line 4 capital gain).
    Thresholds 3,250 (0% band) and 15,900 (15% band) are the printed 2025 worksheet amounts.
    Returns the tax on all taxable income (worksheet line 23), before rounding.
    """
    l1 = _amt("taxable income (form line 23)", taxable_income)
    l2 = _amt("qualified dividends (line 2b(2))", qualified_dividends)
    l3 = _amt("Form 4952 line 4g (amount elected to include in investment income)", investment_interest_4952)
    l4 = max(l2 - l3, ZERO)
    l5 = max(l1 - l4, ZERO)
    l6 = min(l1, Decimal("3250.00"))
    l7 = min(l5, l6)
    l8 = max(l6 - l7, ZERO)
    l9 = min(l1, l4)
    l10 = l4 - l8
    l11 = min(l1, Decimal("15900.00"))
    l12 = l5 + l8
    l13 = max(l11 - l12, ZERO)
    l14 = min(l10, l13)
    l15 = l14 * Decimal("0.15")
    l16 = l9
    l17 = l8 + l14
    l18 = max(l16 - l17, ZERO)
    l19 = l18 * Decimal("0.20")
    l20 = rate_tax(l5)
    l21 = l15 + l19 + l20
    l22 = rate_tax(l1)
    return min(l21, l22)


def schedule_d_tax_worksheet(*, taxable_income, qualified_dividends, sd_18a_col2, sd_18b_col2,
                             sd_18c_col2, sd_19_col2, form4952_4e="0.00", form4952_4g="0.00") -> Decimal:
    """Schedule D Tax Worksheet (2025 Instructions for Schedule D (Form 1041), lines 1-44).

    Inputs are the Schedule D column (2) amounts 18a, 18b, 18c and 19 and Form 4952 lines 4e and 4g.
    Blank inputs are refused. Lines 20-40 are skipped exactly where the worksheet says to skip.
    Returns line 44 (tax on all taxable income), unrounded.
    """
    l1 = _amt("taxable income (line 23)", taxable_income)
    l2 = _amt("qualified dividends (line 2b(2))", qualified_dividends)
    l3 = _amt("Form 4952 line 4g", form4952_4g)
    l4 = _amt("Form 4952 line 4e", form4952_4e)
    s18a = _amt("Schedule D line 18a col (2)", sd_18a_col2)
    s18b = _amt("Schedule D line 18b col (2)", sd_18b_col2)
    s18c = _amt("Schedule D line 18c col (2)", sd_18c_col2)
    s19 = _amt("Schedule D line 19 col (2)", sd_19_col2)
    l5 = max(l3 - l4, ZERO)
    l6 = max(l2 - l5, ZERO)
    l7 = min(s18a, s19)
    l8 = min(l3, l4)
    l9 = max(l7 - l8, ZERO)
    l10 = l6 + l9
    l11 = s18b + s18c
    l12 = min(l9, l11)
    l13 = l10 - l12
    l14 = max(l1 - l13, ZERO)
    l15 = min(l1, Decimal("3250.00"))
    l16 = min(l14, l15)
    l17a = max(l1 - l10, ZERO)
    l17b = min(l1, Decimal("11450.00"))
    l17c = min(l14, l17b)
    l18 = max(l17a, l17c)
    l19 = l15 - l16
    l41 = rate_tax(l18)
    l43 = rate_tax(l1)
    if l1 == l15:  # skip lines 20 through 40
        return min(l41, l43)
    l20 = min(l1, l13)
    l21 = l19
    l22 = max(l20 - l21, ZERO)
    l23 = min(l1, Decimal("15900.00"))
    l24 = l18 + l19
    l25 = max(l23 - l24, ZERO)
    l26 = min(l22, l25)
    l27 = l26 * Decimal("0.15")
    l29 = l19 + l26
    if l1 == l29:  # skip lines 30 through 40
        return min(l27 + l41, l43)
    l30 = max(l20 - l29, ZERO)
    l31 = l30 * Decimal("0.20")
    l32 = min(l9, s18b)
    l33 = l10 + l18
    l35 = max(l33 - l1, ZERO)
    l36 = max(l32 - l35, ZERO)
    l37 = l36 * Decimal("0.25")
    if s18c == 0:  # skip lines 38 through 40
        l40 = ZERO
    else:
        l38 = l18 + l19 + l26 + l30 + l36
        l39 = l1 - l38
        l40 = l39 * Decimal("0.28")
    l42 = l27 + l31 + l37 + l40 + l41
    return min(l42, l43)


def schedule_g_tax(*, taxable_income, capital_gain="0.00", qualified_dividends_estate="0.00",
                   other_schedule_g_taxes="0.00", investment_interest_4952="0.00",
                   schedule_d=None):
    """Schedule G Part I line 1a and line 9 from the printed 2025 Tax Rate Schedule.

    With qualified dividends and no capital gain, the Qualified Dividends Tax Worksheet is used.
    Capital gain (line 4) uses schedule_d_tax_worksheet when schedule_d amounts are given; refused otherwise.
    """
    ti = _amt("taxable income (line 23)", taxable_income)
    line8 = _amt("Schedule G line 8 other taxes (including Form 4970 when applicable)",
                 other_schedule_g_taxes)
    qd = _amt("qualified dividends (line 2b(2))", qualified_dividends_estate)
    if _amt("capital gain (line 4)", capital_gain) != 0:
        if schedule_d is None:
            raise refuse('Form 1041', 'n/a', "Capital gain present: Schedule D Tax Worksheet needs Schedule D "
                             "column (2) amounts; refused.", "Capital gain present: Schedule D Tax Worksheet needs Schedule D "
                             "column (2) amounts; refused.")
        tax = schedule_d_tax_worksheet(taxable_income=ti, qualified_dividends=qd, **schedule_d)
    elif qd > 0 and ti > 0:
        tax = qualified_dividends_worksheet(taxable_income=ti, qualified_dividends=qd,
                                            investment_interest_4952=investment_interest_4952)
    else:
        tax = rate_tax(ti)
    tax = tax.quantize(CENT, rounding=ROUND_HALF_UP)
    return {"1a": tax, "8": line8, "9": tax + line8}


def compute_page1(*, entity_type, no_distributions=False, schedule_b=None, schedule_d=None,
                  form4952_4e="0.00", form4952_4g="0.00", **kw):
    """Form 1041 page 1 lines 1-24. Every line input is required (zero must be stated).

    schedule_d: a taxora.form1041_schedule_d.schedule_d result; line 4 must equal its Part III
    line 19 column (3) gain or Part IV line 20 loss, and line 1a then follows Part V or the
    Schedule D Tax Worksheet (i1041 2025 Schedule G line 1a).
    """
    if entity_type is None:
        raise refuse('Form 1041', 'n/a', "Missing Form 1041 input: entity_type.", "Missing Form 1041 input: entity_type.")
    exemption = exemption_for(entity_type)
    v = {name: _amt(name, kw.get(name)) for name in REQUIRED_PAGE1}
    x ={name: _amt(name, kw[name]) for name in LINE_1_TO_8}
    y = {name: _amt(name, kw[name]) for name in LINE_10_TO_15B}

    if v["qualified_dividends_beneficiaries"] + v["qualified_dividends_estate"] > x["ordinary_dividends"]:
        raise refuse('Form 1041', '2b', "Qualified dividends (line 2b) exceed ordinary dividends (line 2a).", "Qualified dividends (line 2b) exceed ordinary dividends (line 2a).")

    line9 = _sum(x.values())
    line16 = _sum(y.values())
    line17 = line9 - line16
    if no_distributions and schedule_b is not None:
        raise refuse('Form 1041', 'n/a', "Give either a Schedule B support set or no_distributions, not both.", "Give either a Schedule B support set or no_distributions, not both.")
    if schedule_b is not None:
        sb = schedule_b_for(schedule_b, line17, line4=x["capital_gain"], entity_type=entity_type,
                            ordinary_dividends=x["ordinary_dividends"])
        line18 = sb["15"]
        sb_lines = sb
    elif no_distributions:
        line18 = ZERO
        sb_lines = None
    else:
        raise refuse('Form 1041', '18', "Income distribution deduction (line 18) refused: Schedule B support "
                         "not provided. State no_distributions=True only if none were made.", "Income distribution deduction (line 18) refused: Schedule B support "
                         "not provided. State no_distributions=True only if none were made.")
    line19 = v["estate_tax_deduction"]
    line20 = v["qbi_deduction"]
    line22 = line18 + line19 + line20 + exemption
    line23_raw = line17 - line22
    floor = max(v["inversion_gain"], v["excess_inclusions"])
    loss = line23_raw < 0
    line23 = max(line23_raw, floor, ZERO)
    sd_extra = {}
    if schedule_d is not None:
        from taxora.form1041_schedule_d import capital_loss_carryover, tax_line_1a
        if x["capital_gain"] != schedule_d["page1_line4"]:
            raise refuse('Form 1041', '4', "Form 1041 line 4 must equal Schedule D line 19 column (3) gain "
                             "or the line 20 loss; refused.", "Form 1041 line 4 must equal Schedule D line 19 column (3) gain "
                             "or the line 20 loss; refused.")
        line_1a = tax_line_1a(taxable_income=line23, schedule_d_result=schedule_d,
                              qualified_dividends_estate=v["qualified_dividends_estate"],
                              qualified_dividends_beneficiaries=v["qualified_dividends_beneficiaries"],
                              form4952_4e=form4952_4e, form4952_4g=form4952_4g)
        tax = {"1a": line_1a["1a"], "8": v["other_schedule_g_taxes"],
               "9": line_1a["1a"] + v["other_schedule_g_taxes"]}
        sd_extra = {"schedule_g_1a_method": line_1a["method"],
                    "schedule_d_part_v": line_1a.get("part_v"),
                    "capital_loss_carryover": capital_loss_carryover(
                        schedule_d_result=schedule_d, line23_before_floor=line23_raw,
                        exemption=exemption)}
    else:
        tax = schedule_g_tax(taxable_income=line23,
                             capital_gain=x["capital_gain"],
                             qualified_dividends_estate=v["qualified_dividends_estate"],
                             other_schedule_g_taxes=v["other_schedule_g_taxes"])
    return {**sd_extra, "9": line9, "16": line16, "17": line17, "18": line18, "19": line19,
            "20": line20, "21": exemption, "22": line22, "23": line23,
            "loss_see_instructions": loss, "24": tax["9"], "schedule_b": sb_lines}


def schedule_b_line1(*, line17, line4, entity_type, ordinary_dividends="0.00",
                     corpus_dividends="0.00"):
    """Schedule B line 1, adjusted total income (i1041 2025, Schedule B Line 1).

    Generally page 1 line 17. If line 4 and line 17 are both losses, the smaller of those
    losses; if line 4 is zero or a gain and line 17 is a loss, zero. For a simple trust,
    subtract extraordinary dividends or taxable stock dividends included on page 1 line 2
    and allocable to corpus under the governing instrument and local law.
    """
    l17 = _amt("page 1 line 17", line17)
    l4 = _amt("page 1 line 4", line4)
    corpus = _amt("corpus dividends", corpus_dividends)
    if corpus < 0:
        raise refuse('Form 1041', 'n/a', "Dividends allocable to corpus can't be negative; refused.", "Dividends allocable to corpus can't be negative; refused.")
    if corpus > 0 and entity_type != "simple_trust":
        raise refuse('Form 1041', '1', "The Schedule B line 1 subtraction for dividends allocable to corpus "
                         "applies to a simple trust only; refused.", "The Schedule B line 1 subtraction for dividends allocable to corpus "
                         "applies to a simple trust only; refused.")
    if corpus > _amt("page 1 line 2a", ordinary_dividends):
        raise refuse('Form 1041', '2a', "Dividends allocable to corpus can't be more than page 1 line 2a; "
                         "refused.", "Dividends allocable to corpus can't be more than page 1 line 2a; "
                         "refused.")
    if l17 < 0:
        line1 = max(l4, l17) if l4 < 0 else ZERO   # smaller loss = the one nearer zero
    else:
        line1 = l17
    return line1 - corpus


def schedule_b_for(sb_kwargs, line17, *, line4=None, entity_type=None,
                   ordinary_dividends="0.00"):
    """Schedule B with cross-checks against page 1.

    Line 1 follows schedule_b_line1; an entered adjusted_total_income must agree with it.
    corpus_dividends (simple trusts only) may be given in sb_kwargs. page1_line4_gain must
    equal page 1 line 4.
    """
    kw = dict(sb_kwargs)
    corpus = kw.pop("corpus_dividends", "0.00")
    if line4 is None:
        line4 = kw.get("page1_line4_gain", "0.00")
    if kw.get("page1_line4_gain") is not None and _amt(
            "Schedule B page1_line4_gain", kw["page1_line4_gain"]) != _amt("page 1 line 4", line4):
        raise refuse('Form 1041', '6', "Schedule B line 6 must use page 1 line 4; refused.", "Schedule B line 6 must use page 1 line 4; refused.")
    line1 = schedule_b_line1(line17=line17, line4=line4, entity_type=entity_type,
                             ordinary_dividends=ordinary_dividends, corpus_dividends=corpus)
    entered = kw.get("adjusted_total_income")
    if entered is not None and _amt("Schedule B adjusted_total_income", entered) != line1:
        raise refuse('Form 1041', '1', f"Schedule B line 1 must be {line1} (i1041 Schedule B line 1 rules); "
                         "refused.", f"Schedule B line 1 must be {line1} (i1041 Schedule B line 1 rules); "
                         "refused.")
    kw["adjusted_total_income"] = line1
    return schedule_b(**kw)
