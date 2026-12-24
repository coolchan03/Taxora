"""Form 1040 (2024, 2025 and 2026) from entered data: the schedules and forms figure the lines
that used to be hand-entered, then form1040_chain.chain adds up lines 9-37.

2026 is a limited start: standard deduction (Schedule 1-A total entered as 13b), simplified Form 8995 QBI,
Tax Table / Tax Computation Worksheet, QDCGT worksheet, Form 8863, EIC (direct inputs or the
Schedule EIC filer/child tests), Schedule 8812 direct inputs and Form 6251 AMT. Refused for
2026: Schedule A workpaper, capital leaf forms, Form 8889, Form 8995-A, other
Schedule 1 worksheets, MFS Form 6251 line 4 above $640,200 (the 2026
instructions are not posted) and user-entered Schedule 2/3 lines.

Order (each step feeds the next, as the 2025 forms and instructions route them):
1. Forms 6252 and 4797 (capital_leaves_1040) -> Schedule D lines 4 and 11, Schedule 1 line 4;
   Schedule D (schedule_d_1040) -> Form 1040 line 7a and lines 15, 16, 18, 19.
2. Form 8889 for each HSA -> Schedule 1 lines 8f and 13, Schedule 2 lines 17c and 17d.
3. Schedule 1 -> Form 1040 lines 8 and 10; line 11a = lines 1z to 8 less line 10.
4. QBI deduction, line 13a: Form 8995 (individual_regular_tax.qbi_workpaper) when taxable income
   before the deduction (line 11a less lines 12e and 13b, Form 8995 instructions line 11) is at or
   under $197,300 ($394,600 MFJ only; QSS uses $197,300) and no cooperative amounts; otherwise Form 8995-A. Line 12 of
   both is line 3a plus net capital gain: the smaller of Schedule D lines 15 and 16 when both are
   gains, line 7a when there is no Schedule D (2025 Instructions for Form 8995, line 12).
5. Line 16: Schedule D Tax Worksheet when Schedule D line 18 or 19 has an amount, else the Qualified
   Dividends and Capital Gain Tax Worksheet when line 3a or net capital gain is more than zero, else
   the Tax Table or Tax Computation Worksheet.
6. Form 6251 (amt_6251.amt_2024, amt_2025 or amt_2026): line 2a is Schedule A line 7 when itemizing, else line 12e; 2b is the
   refund on Schedule 1 line 1 (plus any on line 8z); 2e is Schedule 1 line 8a; line 10 is line 16 plus
   Schedule 2 line 1z less Schedule 3 line 1. Part III lines 13, 14, 20 and 27 come from the regular-tax
   worksheet (QDCGT lines 4 and 5, or Schedule D Tax Worksheet lines 13, 14 and 21, line 10 for line 15)
   and Schedule D line 19; when no worksheet was completed, lines 20 and 27 are line 15. Gains that are
   different for the AMT need `amt["part3_inputs"]`. AMT -> Schedule 2 line 2.
7. Schedule 2 -> Form 1040 lines 17 and 23; line 18 = 16 + 17.
8. Form 8863 (its own Credit Limit Worksheet uses line 18 and Schedule 3 lines 1, 2, 6d and 6l) ->
   Schedule 3 line 3 and Form 1040 line 29.
9. EIC (schedule_eic_2025 or schedule_eic_2026 eic_with_schedule, or direct inputs for 2024/2026; AGI = line 11a) -> line 27a.
10. Schedule 8812: lines 4 and 6 from the dependents, Credit Limit Worksheet A (line 18 and Schedule 3
    lines 1, 2, 3, 4, 5b, 6d, 6f, 6l and 6m, less Worksheet B when it applies) for line 13, the Earned
    Income Worksheet for line 18a -> lines 19 and 28. Lines 2a/2c, Part II-B for a bona fide resident
    of Puerto Rico and the Additional Medicare Tax and RRTA Tax Worksheet come from child_credits.
    Form 8962 (`premium_tax_credit`, 2025): line 2a by Worksheet 1-1, net PTC to Schedule 3 line 9 and
    excess APTC to Schedule 2 line 1a.
11. Schedule 3 -> lines 20 and 31; form1040_chain.chain -> lines 9-37, checked against steps 3-7.

Form 8824 Part III (`capital.form8824`, a list of part3() results) and Form 4684 Section B
(`capital.form4684_b`, a part2() result) are passed to capital_leaves with the other capital
leaves; the Schedule A line 16 amount is returned and kept in the trace. When `itemized` is true,
an itemized Schedule A workpaper result (`schedule_a`, from individual_schedule_a.calculate, with
any casualty loss already passed to it through casualty_loss) supplies Form 1040 line 12e from
Schedule A line 17 and line 7 from Schedule A line 7. If both schedule_a and a 4684 Section B
result are given, the Schedule A casualty amount must match.

The Schedule A workpaper and the Schedule D path, with its leaves, are built for 2024 and 2025.

Schedule C (`schedule_c`, the result of taxora.schedule_c.schedule_c for 2024 to 2026) supplies Schedule 1
line 3 from its line 31 net profit or loss; don't give Schedule 1 part1 line 3 as well. The
Schedule C result must be for the same year. Schedule SE (`schedule_se`, the result of
taxora.schedule_se.schedule_se) supplies Schedule 1 line 15 from its line 13 (through the
se_line13 option) and Schedule 2 line 4 from its line 12; don't enter Schedule 1 line 15,
options.se_line13 or Schedule 2 line 4 as well. Build Schedule SE from the same Schedule C
line 31 (Schedule SE line 2) and any other self-employment income; a 2024 or 2026 Schedule SE
result must come from the matching year of taxora.schedule_se (checked). For 2024 the Schedule 1
worksheet options and Schedules 2 and 3 use the 2024 amounts and line layout.

Each `qbi` trade's "qbi" is its Form 8995 line 1c / Form 8995-A line 2 amount (already reduced by
the deductible part of self-employment tax, self-employed health insurance and retirement plan
contributions that belong to it). EIC earned and investment income are the EIC worksheets' inputs.
The Schedule 8812 `business_profit` input stays entered by the preparer.

`overrides` keeps hand entry where the chain always had it (lines 13a, 16, 19, 27a, 28, 29): the
entered amount replaces the figured one from that step on, and both are reported. Not built here, so
refused rather than guessed: the AMT foreign tax credit (Form 6251 line 8) except for a credit claimed
without Form 1116 (amt['ftc_without_form1116']: line 8 is Schedule 3 line 1, i6251 2025), or from the AMT Form 1116s
(foreign_tax_credit['amt']: i6251 Line 8 Steps 1-6, with the AMT Worksheet for Line 18 or the simplified limitation election). Form 2555 (`foreign_earned`,
a list of taxora.form2555_2025.form2555 results, one per spouse) gives Schedule 1 lines 8d and 24j and
puts line 16 through the Foreign Earned Income Tax Worksheet (`foreign_earned_line2b`: its line 2b,
the itemized deductions or exclusions disallowed as related to the excluded income). With it, Schedule
8812 adds lines 45 and 50 on line 2b and gives no additional child tax credit, and the EIC is zero
(i1040 2025), and Form 6251 line 7 uses the i6251 Foreign Earned Income Tax Worksheet (Part III on its
line 3, with an AMT capital gain excess refused); Form 8863 MAGI (Pub. 970 Worksheets 2-1 and
3-1) and the IRA (Pub. 590-A Worksheet 1-1) and student loan (Pub. 970 Worksheet 4-1) worksheets add
Form 2555 lines 45 and 50. Forms 8814
(child_income), 8615 (kiddie_tax, ordinary, qualified dividend and Schedule D Tax Worksheet routes), 4972 (lump_sum),
8978 line 14 (form8978: positive to line 16 box 3; negative through the Schedule 3 line 6l and Schedule 2 line 17z
Negative Form 8978 Adjustment Worksheets, and off Form 6251 line 10 and Form 1116 line 20), the Form 4952 line
4g election (form4952, through the Schedule D Tax Worksheet) and Schedule J (farm_averaging: the
elected farm income and the 2022-2024 base years; its line 23 replaces the line 16 tax, i1040sj 2025)
are wired for 2025, and so is the NOL deduction (nol: the pre-2018 and post-2017 carryovers and
deductions_fixed; Schedule 1 line 8a by taxora.individual_nol_2025, refused with itemized deductions,
the QBI deduction and the IRA and student loan worksheets), and Form 2210 (estimated_penalty: line 38 added to line 37
or taken from the line 34 overpayment). Schedule J is refused with the Schedule D Tax Worksheet, a Form 4952 election or
Form 8615, whose Schedule J routes aren't built.
Calculation only.
"""
from taxora.individual_payroll import WorkpaperError, cents, usd
from taxora import unsupported_forms
from taxora.capital_leaves_1040 import capital_leaves
from taxora.form6252 import form6252
from taxora.schedule_d_1040 import schedule_d
from taxora.schedule_3a_2026 import schedule_3a_2026
from taxora.schedule_d_2026 import SCHEDULE_D_2026_REFUSAL, schedule_d_2026
from taxora.form8889 import form8889, form8889_2026
from taxora.schedule1_1040 import schedule1 as schedule1_figure
from taxora.individual_schedules_2_3 import schedule2 as schedule2_total, schedule3 as schedule3_total
from taxora.individual_regular_tax import ordinary_tax, preferential_tax, qbi_workpaper
from taxora.schedule_d_tax_worksheet import schedule_d_tax
from taxora.form8995a import form8995a
from taxora.amt_6251 import amt_2025, amt_2024, amt_2026
from taxora.form8863 import form8863
from taxora.form4972 import figure as form4972_figure
from taxora.form8615_kiddie_tax import kiddie_tax as form8615_kiddie_tax
from taxora.schedule_j_2025 import schedule_j
from taxora.form2555_2025 import foreign_earned_income_tax
from taxora.individual_nol_2025 import deduction as nol_deduction
from taxora.form2210_underpayment import underpayment as form2210
from taxora.form2210f_2025 import form2210f
from taxora.form8814_child_income import election as form8814_election, elections as form8814_elections
from taxora.schedule_h_2025 import schedule_h
from taxora.schedule_r_2025 import schedule_r
from taxora.eic_2024 import ATTESTATIONS as EIC_2024_ATTESTATIONS, earned_income_credit as eic_2024_credit
from taxora.eic_2025 import earned_income_worksheet_b
from taxora.eic_2026 import earned_income_credit as eic_2026_credit
from taxora.schedule_eic_2025 import eic_with_schedule
from taxora.schedule_eic_2026 import eic_with_schedule as eic_with_schedule_2026
from taxora.form8962_ptc import ptc as form8962_ptc
from taxora.form8815_2025 import form8815, line6_worksheet as form8815_line6
from taxora.form1116_foreign_tax_credit import (category_credit as form1116_category, line18_worksheet as form1116_line18,
                                                lump_sum_credit as form1116_lump_sum, summary as form1116_summary,
                                                amt_line18_worksheet as form1116_amt_line18)
from taxora.schedule8812_limits import (credit_limit_worksheet_a, credit_limit_worksheet_b,
                                        dependent_counts, earned_income_worksheet, lines_1_to_11,
                                        schedule8812, LIMIT_A_LINES, LIMIT_B_LINES)
from taxora.form1040_chain import chain


class FromDataError(ValueError):
    pass


ENTERED = ("1z", "2b", "3a", "3b", "4b", "5b", "6b", "12e", "13b", "25d", "26", "30")
OPTIONAL = ("7a",)
FIGURED = ("8", "9", "10", "11a", "13a", "14", "15", "16", "17", "18", "19", "20", "21", "22", "23", "24",
           "27a", "28", "29", "31", "32", "33", "34", "37")
OVERRIDABLE = ("13a", "16", "19", "27a", "28", "29")
CARRYOVER_2026_NOTE = (
    "The 2026 loss above the Schedule D line 21 limit carries to 2027. The carryover worksheet that figures it is "
    "not built; it does not change this 2026 return."
)
QBI_SIMPLE_LIMIT = {"mfj": 39_460_000}  # else $197,300 (Form 8995 line 11 test)
QBI_SIMPLE_LIMIT_2024 = {"mfj": 38_390_000}  # else $191,950 (2024 Form 8995 line 11 test)
QBI_SIMPLE_LIMIT_2026 = {"mfj": 40_350_000, "mfs": 20_177_500}  # else $201,750 (Rev. Proc. 2025-32 .26)


def _need(ok, message):
    if not ok:
        raise FromDataError(message)


def _c(v, signed=False):
    return cents(v if type(v) is str else str(v), signed)


def _keys(name, given, allowed):
    _need(given is None or type(given) is dict, f"{name} must be a mapping.")
    extra = set(given or {}) - set(allowed)
    _need(not extra, f"{name} has unknown keys: {sorted(extra)}.")
    return dict(given or {})


def form1040_from_data(*, savings_bond_exclusion=None, **kw):
    """Form 1040 from entered data (see _form1040_from_data). savings_bond_exclusion: Form 8815 (2025) entries
    (qualified_expenses_line2, nontaxable_benefits_line3, proceeds_line5, and interest_line6 or line6_worksheet, plus
    magi_additions for Form 4563 line 15, the employer adoption benefit exclusion and the Puerto Rico exclusion, and
    reviewed). Line 2b is then entered as Schedule B line 2 (all taxable interest, the bond interest included); the return
    is figured once to get modified AGI by the Line 9 Worksheet (its AGI plus Schedule 1 line 21 plus Form 2555 lines 45
    and 50 plus magi_additions), and again with line 2b less Form 8815 line 14 (Schedule B line 3)."""
    if savings_bond_exclusion is None:
        return _form1040_from_data(**kw)
    sb = savings_bond_exclusion
    _need(kw.get("tax_year", 2025) == 2025, "Form 8815 is built for 2025 only.")
    _need(type(sb) is dict and set(sb) <= {"qualified_expenses_line2", "nontaxable_benefits_line3", "proceeds_line5",
                                          "interest_line6", "line6_worksheet", "magi_additions", "reviewed"}
          and ("interest_line6" in sb) != ("line6_worksheet" in sb),
          "savings_bond_exclusion takes qualified_expenses_line2, nontaxable_benefits_line3, proceeds_line5, "
          "interest_line6 or line6_worksheet (not both), magi_additions and reviewed.")
    _need(not (kw.get("premium_tax_credit") or {}).get("pub974_line17"),
          "Form 8815 with the Pub. 974 self-employed health insurance method isn't built; refused.")
    first = _form1040_from_data(**kw)
    s1l = first["trace"]["schedule1"]["lines"]
    f2555 = kw.get("foreign_earned") or ()
    magi = (_c(first["form1040"]["11a"], True) + _c(s1l.get("21", "0"))
            + sum(_c(str(r["45"])) + _c(str(r["50"])) for r in f2555) + _c(sb.get("magi_additions", "0")))
    try:
        line6 = sb.get("interest_line6")
        ws6 = None
        if line6 is None:
            _need(type(sb["line6_worksheet"]) is dict, "line6_worksheet must be a mapping.")
            ws6 = form8815_line6(proceeds_line5=sb["proceeds_line5"], **sb["line6_worksheet"])
            line6 = str(ws6["8"])
        f8815 = form8815(filing_status=kw["filing_status"], qualified_expenses_line2=sb["qualified_expenses_line2"],
                         nontaxable_benefits_line3=sb.get("nontaxable_benefits_line3", "0"),
                         proceeds_line5=sb["proceeds_line5"], interest_line6=line6, modified_agi_line9=usd(magi),
                         reviewed=sb.get("reviewed") is True)
    except (KeyError, ValueError) as exc:
        raise FromDataError(f"Form 8815: {exc}") from None
    excl = _c(str(f8815["14"]))
    lines = dict(kw["lines"])
    line2 = _c(str(lines.get("2b", "0")))
    _need(excl <= line2, "Form 8815 line 14 is more than line 2b (Schedule B line 2); enter all taxable interest on 2b.")
    lines["2b"] = usd(line2 - excl)
    out = _form1040_from_data(**dict(kw, lines=lines))
    out["trace"]["form8815"] = dict(f8815, line6_worksheet=ws6, schedule_b={"2": usd(line2), "3": usd(excl),
                                                                         "4": usd(line2 - excl)})
    return out


def _form1040_from_data(*, filing_status, lines, itemized, schedule_a_line7=None, schedule_a=None, schedule1=None,
                       schedule2=None, schedule3=None, capital=None, hsa=(), qbi=None, amt=None,
                       education=None, child_credits=None, eic=None, overrides=None, schedule_c=None,
                       schedule_se=None, schedule3a=None, elderly_disabled=None, household=None,
                       child_income=None, lump_sum=None, kiddie_tax=None, form4952=None,
                       farm_averaging=None, foreign_earned=None, foreign_earned_line2b="0", nol=None, estimated_penalty=None,
                       dual_status=False, premium_tax_credit=None, foreign_tax_credit=None,
                       form8978=None, tax_year=2025):
    _need(filing_status in ("single", "mfj", "mfs", "hoh", "qss"), "Unsupported filing status.")
    # Dual-status return (resident at the end of the year; Pub. 519 2025 chapter 6, Form 1040
    # line 12c): no standard deduction, no joint return or head of household, and no EIC,
    # education credits or credit for the elderly or disabled. The nonresident period's income that
    # isn't effectively connected goes on the attached statement (Form 1040-NR); its 30% tax isn't
    # placed on this return here.
    _need(type(dual_status) is bool, "dual_status is True or False.")
    if dual_status:
        _need(filing_status not in ("mfj", "hoh"),
              "A dual-status alien can't file a joint return or as head of household (Pub. 519 chapter 6).")
        _need(itemized or _c(str((lines if type(lines) is dict else {}).get("12e", "0"))) == 0,
              "A dual-status alien's standard deduction is zero (line 12c); itemize or enter 0 on line 12e.")
        _need(eic is None and education is None and elderly_disabled is None,
              "A dual-status alien can't claim the EIC, education credits or the credit for the elderly "
              "or disabled (Pub. 519 chapter 6).")
        _s3 = schedule3 or {}
        _need(not _c(str((overrides or {}).get("27a", "0")), True) and not _c(str(_s3.get("3", "0")), True)
              and not _c(str(_s3.get("6d", "0")), True),
              "A dual-status alien can't claim the EIC, education credits or the credit for the elderly "
              "or disabled (Pub. 519 chapter 6).")
    _need(type(itemized) is bool, "Say whether the return itemizes (itemized True or False).")
    _need(type(tax_year) is int and tax_year in (2024, 2025, 2026), "Tax year must be 2024, 2025 or 2026.")
    _need(schedule3a is None or tax_year == 2026, "Schedule 3-A is a 2026 schedule; leave schedule3a out.")
    sched_total, sched_line7 = None, None
    if schedule_a is not None:
        _need(tax_year in (2024, 2025), f"The {tax_year} Schedule A workpaper is not built; for {tax_year} pass reviewed "
              "line 7 and line 12e amounts (itemized=True with schedule_a_line7). The 2026 Schedule A form and "
              "instructions are not pinned yet (see YEAR_2026_STATUS.md).")
        _need(type(schedule_a) is dict, "schedule_a must be a Schedule A workpaper result.")
        _need(itemized, "schedule_a can only be used when the return itemizes.")
        _need(schedule_a_line7 is None, "Give the Schedule A line 7 amount inside schedule_a; don't pass schedule_a_line7 too.")
        _need(schedule_a.get("tax_year", 2025) == tax_year, f"schedule_a must be a {tax_year} Schedule A result.")
        _need(schedule_a.get("itemize") is True, "schedule_a must be a reviewed Schedule A workpaper that itemizes.")
        sc = schedule_a.get("line_candidates")
        _need(type(sc) is dict and "7" in sc and "17" in sc,
              "schedule_a needs line_candidates 7 (state and local taxes) and 17 (itemized deductions).")
        sched_line7, sched_total = _c(sc["7"]), _c(sc["17"])
    else:
        _need((schedule_a_line7 is not None) == itemized,
              "Give Schedule A line 7 (state and local taxes) exactly when the return itemizes.")
        if itemized:
            sched_line7 = _c(schedule_a_line7)
    figured_here = sorted(set(lines or {}) & set(FIGURED))
    _need(not figured_here, f"Form 1040 lines {figured_here} are figured here; to replace lines 13a, 16, 19, "
          "27a, 28 or 29 with an amount of your own, use overrides.")
    entered = _keys("lines", lines, ENTERED + OPTIONAL)
    required = ENTERED if sched_total is None else tuple(k for k in ENTERED if k != "12e")
    missing = [k for k in required if k not in entered]
    _need(not missing, f"Form 1040 lines {missing} are required; enter zero explicitly.")
    if sched_total is not None:
        if "12e" in entered:
            _need(_c(entered["12e"]) == sched_total,
                  "Form 1040 line 12e must equal Schedule A line 17 when schedule_a is given.")
        entered["12e"] = usd(sched_total)
    ov = _keys("overrides", overrides, OVERRIDABLE)
    trace, used_overrides = {}, {}

    def override(line, figured):
        if line in ov:
            used_overrides[line] = {"figured": usd(figured), "entered": usd(_c(ov[line]))}
            return _c(ov[line])
        return figured

    # Form 8814 (parents' election for a child's interest and dividends, i8814 2025): line 9 goes on
    # lines 3a and 3b, line 10 on Schedule D line 13 (or line 7a without Schedule D), line 12 on
    # Schedule 1 line 8z and line 15 on line 16 (box 1).
    child_l10 = child_l12 = child_l15 = 0
    if child_income is not None:
        _need(tax_year == 2025, "Form 8814 is wired for 2025 only.")
        _need(type(child_income) in (dict, list), "child_income must be a mapping of Form 8814 entries, or a list of "
              "them (one Form 8814 for each child).")
        try:
            if type(child_income) is dict:
                f8814 = form8814_election(**child_income)
                tot = {k: f8814.get(k, "0") for k in ("line9", "line10", "line12", "line15")}
            else:
                f8814 = form8814_elections(child_income)
                tot = f8814["totals"]
        except (TypeError, ValueError) as exc:
            raise FromDataError(f"Form 8814: {exc}") from None
        child_l9 = _c(str(tot["line9"]))
        child_l10 = _c(str(tot["line10"]))
        child_l12, child_l15 = _c(str(tot["line12"])), _c(str(tot["line15"]))
        entered["3a"] = usd(_c(entered["3a"]) + child_l9)
        entered["3b"] = usd(_c(entered["3b"]) + child_l9)
        trace["form8814"] = f8814
    qdiv = _c(entered["3a"])
    _need(qdiv <= _c(entered["3b"]), "Qualified dividends (line 3a) can't be more than line 3b.")

    # 1. Capital gains: Forms 6252 and 4797, Schedule D, line 7a.
    s1in = _keys("schedule1", schedule1, ("part1", "part2", "options"))
    part1 = dict(s1in.get("part1") or {})
    part2 = dict(s1in.get("part2") or {})
    s1_options = dict(s1in.get("options") or {})
    if child_l12:
        part1["8z"] = usd(_c(part1.get("8z", "0"), True) + child_l12)
    form_year = 2024 if tax_year == 2024 else 2025  # 2026 passes only leaf lines
    if tax_year == 2026:
        extra = set(s1_options) - {"se_line13"}
        _need(not extra, f"{tax_year} Schedule 1 worksheets are not built for {sorted(extra)}; enter reviewed line "
              "amounts directly (se_line13 may still be passed).")
    # 0. Schedule C and Schedule SE workpapers, when given.
    if schedule_c is not None:
        _need(type(schedule_c) is dict, "schedule_c must be the result of taxora.schedule_c.schedule_c.")
        _need(schedule_c.get("tax_year", 2025) == tax_year,
              f"schedule_c must be a {tax_year} Schedule C result; build it with tax_year={tax_year}.")
        sc_keys = ("line3", "line4", "line5", "line7", "line27b", "line28", "line29", "line31")
        if tax_year != 2025:
            sc_keys += ("line27a",)
        _need(type(schedule_c) is dict and all(k in schedule_c for k in sc_keys),
              "schedule_c must be the result of taxora.schedule_c.schedule_c "
              "(lines 3, 4, 5, 7, 27b, 28, 29 and 31).")
        sc_extra = sorted(set(schedule_c) - set(sc_keys) - {"form4562_amortization", "tax_year"})
        _need(not sc_extra, f"schedule_c has an unknown key: {sc_extra}.")
        try:
            sc_vals = {k: _c(schedule_c[k], True) for k in sc_keys}
        except ValueError as exc:
            raise FromDataError(f"schedule_c has an invalid amount: {exc}") from None
        _need(sc_vals["line29"] == sc_vals["line7"] - sc_vals["line28"],
              "schedule_c line 29 must equal line 7 less line 28; rebuild the Schedule C result.")
        _need("3" not in part1, "Schedule 1 line 3 comes from Schedule C; don't enter it too.")
        part1["3"] = usd(sc_vals["line31"])
        trace["schedule_c"] = schedule_c
    se_tax = None
    if schedule_se is not None:
        se_lines = schedule_se.get("lines") if type(schedule_se) is dict else None
        _need(type(schedule_se) is dict and schedule_se.get("form") == "Schedule SE"
              and type(se_lines) is dict and "12" in se_lines and "13" in se_lines,
              "schedule_se must be the result of taxora.schedule_se.schedule_se (with lines 12 and 13).")
        _need(schedule_se.get("tax_year", 2025) == tax_year,
              f"schedule_se must be a {tax_year} Schedule SE result; build it with year={tax_year}.")
        try:
            se_tax, se_deduct = _c(se_lines["12"]), _c(se_lines["13"])
        except ValueError as exc:
            raise FromDataError(f"schedule_se has an invalid amount: {exc}") from None
        _need(se_deduct == (se_tax + 1) // 2,
              "schedule_se line 13 must be one-half of line 12 (Schedule SE line 13); "
              "rebuild the Schedule SE result.")
        _need("15" not in part2 and "se_line13" not in s1_options,
              "Schedule 1 line 15 comes from Schedule SE; don't enter se_line13 or line 15 too.")
        s1_options["se_line13"] = se_lines["13"]
        trace["schedule_se"] = schedule_se
    sd = None
    leaves = None
    schedule_a_line16 = 0
    form2439_box2 = 0
    if capital is not None and tax_year == 2026:
        # 2026 Schedule D: lines 1a-16, 20 and 21 from taxora.schedule_d_2026 (reviewed Form 8949 totals). Net capital
        # gain (smaller of lines 15 and 16) goes to the 2026 Qualified Dividends and Capital Gain Tax Worksheet.
        cap = _keys("capital", capital, ("schedule_d", "form4797_part1", "form6252", "form4797_inputs", "form8824",
                                         "form4684_b", "line4_other", "line11_other"))
        leaf_keys = [k for k in ("form4797_part1", "form6252", "form4797_inputs", "form8824", "form4684_b")
                     if cap.get(k)]
        _need(not leaf_keys, f"{leaf_keys} for 2026 are not built: Forms 4797, 6252, 4684 and 8824 (2026) are not "
              "pinned. Enter the reviewed Schedule D line 4 and line 11 amounts as capital.line4_other and "
              "capital.line11_other. See YEAR_2026_STATUS.md.")
        _need("7a" not in entered, "Line 7a comes from Schedule D; don't enter it too.")
        _need("schedule_d" in cap, "capital needs schedule_d (the Schedule D entries).")
        sd_raw = cap["schedule_d"]
        _need(type(sd_raw) is dict, "capital.schedule_d must be a mapping.")
        unpinned = sorted(set(sd_raw) & {"rows", "prior_year", "rate_28", "section_1250"})
        if unpinned:
            raise FromDataError(f"{unpinned} for 2026 are not built. " + SCHEDULE_D_2026_REFUSAL)
        sd_in = _keys("capital.schedule_d", sd_raw,
                      ("line1a", "line1b", "line2", "line3", "line4", "line5", "line8a", "line8b", "line9",
                       "line10", "line11", "line12", "line13", "carryover", "part3"))
        sd_in["line4"] = cap.get("line4_other", sd_in.get("line4", "0"))
        sd_in["line11"] = cap.get("line11_other", sd_in.get("line11", "0"))
        try:
            sd = schedule_d_2026(filing_status=filing_status, **sd_in)
        except WorkpaperError as exc:
            raise FromDataError(str(exc)) from None
        if sd.get("carryover_worksheet_required"):
            sd = dict(sd, carryover_note=CARRYOVER_2026_NOTE)
        sd15, sd16 = _c(sd["lines"]["15"], True), _c(sd["lines"]["16"], True)
        sd18 = sd19 = 0
        netcg = max(0, min(sd15, sd16))
        line7a = _c(sd["form1040_line7a"], True)
        trace["schedule_d"] = sd
    elif capital is not None:
        cap = _keys("capital", capital, ("form4797_part1", "form6252", "form4797_inputs", "form8824",
                                         "form4684_b", "line4_other", "line11_other", "schedule_d", "form6781",
                                         "form2439"))
        _need("7a" not in entered, "Line 7a comes from Schedule D; don't enter it too.")
        _need("schedule_d" in cap, "capital needs schedule_d (the Schedule D entries).")
        _need(cap.get("form8824") is None or type(cap.get("form8824")) in (list, tuple),
              "capital.form8824 must be a list of Form 8824 Part III results.")
        _need(cap.get("form4684_b") is None or type(cap.get("form4684_b")) is dict,
              "capital.form4684_b must be a Form 4684 Section B Part II result.")
        sd_in = _keys("capital.schedule_d", cap["schedule_d"],
                      ("rows", "line1a", "line5", "line8a", "line12", "line13", "carryover", "prior_year",
                       "rate_28", "section_1250"))
        if child_l10:
            sd_in = dict(sd_in, line13=usd(_c(sd_in.get("line13", "0"), True) + child_l10))
        for name, results in (("form8824", cap.get("form8824") or ()),
                              ("form4684_b", [cap["form4684_b"]] if cap.get("form4684_b") is not None else [])):
            _need(all(type(r) is dict and r.get("tax_year", 2025) == tax_year for r in results),
                  f"capital.{name} must be {tax_year} results; build them with tax_year={tax_year}.")
        want_leaves = (any(cap.get(k) for k in ("form4797_part1", "form6252", "form4797_inputs", "form8824"))
                       or cap.get("form4684_b") is not None)
        if want_leaves:
            sales = [form6252(**k) for k in (cap.get("form6252") or ())]
            exchanges = list(cap.get("form8824") or ())
            casualty_b = cap.get("form4684_b")
            leaves = capital_leaves(part1=cap.get("form4797_part1") or (), form6252=sales,
                                    form4797_inputs=cap.get("form4797_inputs"),
                                    line4_other=cap.get("line4_other", "0"),
                                    line11_other=cap.get("line11_other", "0"),
                                    form8824=exchanges, form4684_b=casualty_b)
            _need("4" not in part1, "Schedule 1 line 4 comes from Form 4797 line 18b; don't enter it too.")
            part1["4"] = leaves["schedule1"]["4"]
            line4, line11 = leaves["schedule_d"]["line4"], leaves["schedule_d"]["line11"]
            schedule_a_line16 = _c(leaves["schedule_a_line16"])
            trace["form4797"], trace["form6252"] = leaves["form4797"], sales
            trace["form8824"] = exchanges
            if casualty_b is not None:
                trace["form4684_b"] = casualty_b
            trace["schedule_a_line16"] = usd(schedule_a_line16)
        else:
            line4, line11 = cap.get("line4_other", "0"), cap.get("line11_other", "0")
        if cap.get("form6781") is not None:
            # Form 6781 (2025): lines 8, 11a and 13a to Schedule D line 4; lines 9, 11b and 13b to line 11
            # (the form's own line instructions; 11a and 11b are losses).
            from taxora.form6781_section1256 import form6781
            given = cap["form6781"]
            _need(type(given) is dict and not {"reviewed", "tax_year"} & set(given),
                  "capital.form6781 takes the Form 6781 entries (not reviewed or tax_year).")
            f6781 = form6781(**given, reviewed=True, tax_year=tax_year)
            short = _c(f6781["line8"], True) - _c(f6781["line11a"]) + _c(f6781["line13a"])
            long_ = _c(f6781["line9"], True) - _c(f6781["line11b"]) + _c(f6781["line13b"])
            line4, line11 = usd(_c(line4, True) + short), usd(_c(line11, True) + long_)
            trace["form6781"] = f6781
        if cap.get("form2439"):
            # Form 2439 (i1040sd 2025, Undistributed Capital Gains): box 1a to Schedule D line 11, box 1b to the
            # Unrecaptured Section 1250 Gain Worksheet line 11, box 1d to the 28% Rate Gain Worksheet line 4, box 2
            # to Schedule 3 line 13a. Box 1c (section 1202 gain) is refused: its Form 8949 code Q route isn't built.
            notices = cap["form2439"]
            _need(type(notices) in (list, tuple) and all(type(n) is dict for n in notices),
                  "capital.form2439 is a list of Form 2439 notices (box_1a, box_1b, box_1c, box_1d, box_2).")
            for n in notices:
                _need(not set(n) - {"box_1a", "box_1b", "box_1c", "box_1d", "box_2"},
                      "A Form 2439 notice takes box_1a, box_1b, box_1c, box_1d and box_2.")
                _need(not _c(n.get("box_1c", "0")), "Form 2439 box 1c (section 1202 gain) isn't built; report it on "
                      "Form 8949 with code Q and enter the result as capital.line11_other.")
                _need(_c(n.get("box_1b", "0")) + _c(n.get("box_1d", "0")) <= _c(n.get("box_1a", "0"))
                      and _c(n.get("box_2", "0")) <= _c(n.get("box_1a", "0")),
                      "Form 2439 boxes 1b, 1d and 2 are parts of box 1a.")
            add = lambda box: sum(_c(n.get(box, "0")) for n in notices)
            line11 = usd(_c(line11, True) + add("box_1a"))
            form2439_box2 = add("box_2")
            if add("box_1b"):
                s1250 = dict(sd_in.get("section_1250") or {})
                s1250["reported_other"] = usd(_c(s1250.get("reported_other", "0")) + add("box_1b"))
                sd_in["section_1250"] = s1250
            if add("box_1d"):
                r28 = dict(sd_in.get("rate_28") or {})
                r28["reported_collectibles"] = usd(_c(r28.get("reported_collectibles", "0")) + add("box_1d"))
                sd_in["rate_28"] = r28
            trace["form2439"] = {"box_1a": usd(add("box_1a")), "box_1b": usd(add("box_1b")),
                                 "box_1d": usd(add("box_1d")), "box_2": usd(form2439_box2)}
        if sched_total is not None and cap.get("form4684_b") is not None:
            shown = schedule_a.get("casualty_loss_line16", "0")
            _need(_c(shown) == schedule_a_line16,
                  "Schedule A casualty loss (line 16) must equal the Form 4684 Section B result; "
                  "build schedule_a with casualty_loss=capital['form4684_b']." )
        base = dict(filing_status=filing_status, line4=line4, line11=line11, qualified_dividends=entered["3a"],
                    **{k: v for k, v in sd_in.items() if k not in ("rate_28", "section_1250")})
        base["tax_year"] = tax_year
        sd = schedule_d(**base)
        if sd["questions"].get("17") == "yes":
            sec1250 = dict(sd_in.get("section_1250") or {})
            if leaves is not None:
                for k, line in (("form4797_line7", "form4797_line7"), ("form4797_line8", "form4797_line8")):
                    _need(k not in sec1250, f"{k} comes from Form 4797; don't enter it in section_1250.")
                    sec1250[k] = leaves["unrecaptured_1250_inputs"][line]
            sd = schedule_d(**base, rate_28=sd_in.get("rate_28"), section_1250=sec1250 or None)
        else:
            _need(not sd_in.get("rate_28") and not sd_in.get("section_1250"),
                  "Schedule D lines 18 and 19 apply only when lines 15 and 16 are both gains.")
        trace["schedule_d"] = sd
        line7a = _c(sd["1040_line_candidates"]["7a"], True)
        sd15, sd16 = _c(sd["lines"]["15"], True), _c(sd["lines"]["16"], True)
        sd18, sd19 = _c(sd["lines"].get("18", "0")), _c(sd["lines"].get("19", "0"))
        netcg = max(0, min(sd15, sd16)) if sd15 > 0 and sd16 > 0 else 0
    else:
        line7a = _c(entered.get("7a", "0"), True) + child_l10
        _need(line7a >= 0, "A capital loss on line 7a needs Schedule D; give capital.")
        sd15 = sd16 = sd18 = sd19 = 0
        netcg = line7a                      # capital gain distributions reported without Schedule D

    # 2. Form 8889 for each HSA beneficiary.
    hsa = list(hsa or ())
    s2_8889 = {"17c": 0, "17d": 0}
    if hsa:
        for k in ("8f", "13"):
            _need(k not in (part1 if k == "8f" else part2), f"Schedule 1 line {k} comes from Form 8889; "
                  "don't enter it too.")
        s1_8f = s1_13 = 0
        _need(all(type(h) is dict and "tax_year" not in h for h in hsa), "Each hsa entry is a mapping; the "
              "return supplies the tax year.")
        figured = [form8889_2026(**h) if tax_year == 2026 else form8889(**h, tax_year=tax_year) for h in hsa]
        hsa_keys = ("13c", "13d") if tax_year == 2026 else ("17c", "17d")
        for f in figured:
            s1_8f += _c(f["schedule1"]["8f"])
            s1_13 += _c(f["schedule1"]["13"])
            # s2_8889 is keyed the 2025 way; the 2026 result is renumbered to 13c and 13d below.
            s2_8889["17c"] += _c(f["schedule2"][hsa_keys[0]])
            s2_8889["17d"] += _c(f["schedule2"][hsa_keys[1]])
        part1["8f"], part2["13"] = usd(s1_8f), usd(s1_13)
        trace["form8889"] = figured

    # 2b. Form 2555: line 45 onto Schedule 1 line 8d (subtracted), line 50 onto line 24j.
    f2555 = list(foreign_earned or ())
    if f2555:
        _need(tax_year == 2025, "Form 2555 is wired for 2025 only.")
        _need(len(f2555) <= (2 if filing_status == "mfj" else 1),
              "Give one Form 2555 per person (two only on a joint return).")
        _need(all(type(r) is dict and "45" in r and "50" in r for r in f2555),
              "foreign_earned must be taxora.form2555_2025.form2555 results.")
        _need("8d" not in part1 and "24j" not in part2,
              "Schedule 1 lines 8d and 24j come from Form 2555; don't enter them too.")
        part1["8d"] = usd(sum(_c(str(r["45"])) for r in f2555))
        part2["24j"] = usd(sum(_c(str(r["50"])) for r in f2555))
        trace["form2555"] = f2555

    # 3. Schedule 1 and AGI.
    other = sum(_c(entered[k], k == "7a") for k in ("1z", "2b", "3b", "4b", "5b", "6b")) + line7a
    if nol is not None:
        # Schedule 1 line 8a from the NOL carryovers (taxora.individual_nol_2025, i172 Rev. 12-2024):
        # figured once on AGI before the NOL, so the deductions must not move with AGI.
        _need(tax_year == 2025, "The NOL deduction is wired for 2025 only.")
        _need(type(nol) is dict and set(nol) == {"pre2018_carryover", "post2017_carryover", "deductions_fixed"},
              "nol needs pre2018_carryover, post2017_carryover and deductions_fixed.")
        _need("8a" not in part1, "Schedule 1 line 8a comes from the NOL carryovers; don't enter it too.")
        _need(not itemized and qbi is None and not ({"ira", "student_loan"} & set(s1_options)),
              "The NOL deduction is figured before the deductions that depend on income after it "
              "(itemized deductions, the QBI deduction, the IRA and student loan worksheets); refused.")
        s1_pre = schedule1_figure(filing_status, part1, part2, form1040_other_income=usd(other), year=form_year,
                                  **s1_options)
        agi_pre = other + _c(s1_pre["lines"]["10"], True) - _c(s1_pre["lines"]["26"])
        try:
            figured_nol = nol_deduction(agi_before_nol=usd(agi_pre), line12e=entered["12e"],
                                        line13b=entered["13b"], **nol)
        except ValueError as exc:
            raise FromDataError(f"NOL deduction: {exc}") from None
        part1["8a"] = f"{figured_nol['deduction']:.2f}"
        trace["nol"] = figured_nol
    s1 = schedule1_figure(filing_status, part1, part2, form1040_other_income=usd(other), year=form_year,
                          **s1_options)
    agi = other + _c(s1["lines"]["10"], True) - _c(s1["lines"]["26"])
    trace["schedule1"] = s1

    # 4. QBI deduction, line 13a.
    l12e, l13b = _c(entered["12e"]), _c(entered["13b"])
    before = max(0, agi - l12e - l13b)
    line13a = 0
    if qbi is not None:
        q = _keys("qbi", qbi, ("trades", "reit_ptp", "reit_ptp_loss_carryforward", "qbi_loss_carryforward",
                              "dpad"))
        trades = list(q.get("trades") or ())
        _need(trades or _c(q.get("reit_ptp", "0"), True), "qbi needs trades or REIT/PTP income.")
        coop = _c(q.get("dpad", "0")) > 0 or any(t.get("patron_qbi") or t.get("patron_w2") for t in trades)
        if tax_year == 2024:
            simple_limit = QBI_SIMPLE_LIMIT_2024.get(filing_status, 19_195_000)
        elif tax_year == 2026:
            simple_limit = QBI_SIMPLE_LIMIT_2026.get(filing_status, 20_175_000)
        else:
            simple_limit = QBI_SIMPLE_LIMIT.get(filing_status, 19_730_000)
        if before <= simple_limit and not coop:
            business = sum(_c(t["qbi"], True) for t in trades)
            w = qbi_workpaper(before, qdiv, netcg, business, _c(q.get("reit_ptp", "0"), True),
                              _c(q.get("qbi_loss_carryforward", "0")),
                              _c(q.get("reit_ptp_loss_carryforward", "0")), filing_status, True, year=tax_year)
            line13a = _c(w["deduction"])
            trace["qbi"] = dict(w, form="8995")
        else:
            _need(tax_year in (2024, 2025), f"Form 8995-A for {tax_year} is not built; only the simplified Form 8995 path "
                  "(taxable income at or under the year's Form 8995 threshold and no cooperative amounts) is supported.")
            _need(trades, "Form 8995-A needs at least one trade or business.")
            w = form8995a(trades=trades, taxable_income=usd(before), filing_status=filing_status,
                          reit_ptp=q.get("reit_ptp", "0"),
                          reit_ptp_carryforward=usd(-_c(q.get("reit_ptp_loss_carryforward", "0"))),
                          net_capital_gain_and_qualified_dividends=usd(qdiv + netcg),
                          dpad=q.get("dpad", "0"), qbi_loss_carryforward=q.get("qbi_loss_carryforward", "0"),
                          tax_year=tax_year)
            line13a = _c(w["lines"]["39"])
            trace["qbi"] = dict(w, form="8995-A")
    line13a = override("13a", line13a)
    line14 = l12e + line13a + l13b
    line15 = max(0, agi - line14)

    # 5. Regular tax, line 16. A Form 4952 line 4g election sends line 16 to the Schedule D Tax
    # Worksheet (its lines 3 and 4 take Form 4952 lines 4g and 4e; 2025 Form 1040 Line 16).
    sdtw = None
    f4952_4g = f4952_4e = 0
    if form4952 is not None:
        _need(tax_year == 2025, "The Form 4952 election is wired for 2025 only.")
        _need(type(form4952) is dict and "4g" in form4952 and "4e" in form4952,
              "form4952 must be a taxora.form4952.investment_interest result (lines 4e and 4g).")
        f4952_4g, f4952_4e = _c(str(form4952["4g"])), _c(str(form4952["4e"]))
        _need(not (f4952_4g and capital is None and line7a > 0),
              "A Form 4952 election with capital gain distributions needs Schedule D; give capital.")
        trace["form4952"] = form4952
    if f4952_4g:
        method = "schedule_d_tax_worksheet"
        if line15 > 0:
            tax16, sdtw = schedule_d_tax(line15, qdiv, sd15, sd16, sd18, sd19, filing_status,
                                         f4952_4g=f4952_4g, f4952_4e=f4952_4e, tax_year=tax_year)
        else:
            tax16 = 0
    elif sd18 or sd19:
        method = "schedule_d_tax_worksheet"
        if line15 > 0:
            tax16, sdtw = schedule_d_tax(line15, qdiv, sd15, sd16, sd18, sd19, filing_status, tax_year=tax_year)
        else:
            tax16 = 0
    elif qdiv or netcg:
        method = "qualified_dividends_capital_gain_tax_worksheet"
        tax16, qdcgt = preferential_tax(line15, qdiv, netcg, filing_status, tax_year)
        trace["qdcgt"] = qdcgt
    else:
        method = "tax_table_or_tax_computation_worksheet"
        tax16, _ = ordinary_tax(line15, filing_status, tax_year)
    if sdtw is not None:
        trace["schedule_d_tax_worksheet"] = sdtw
    if kiddie_tax is not None:
        # Form 8615 line 18 is the child's line 16 tax (i8615 2025); the Schedule J routes aren't built.
        _need(tax_year == 2025, "Form 8615 is wired for 2025 only.")
        _need(type(kiddie_tax) is dict, "kiddie_tax must be a mapping of Form 8615 entries.")
        _need(method in ("tax_table_or_tax_computation_worksheet",
                         "qualified_dividends_capital_gain_tax_worksheet", "schedule_d_tax_worksheet")
              and not f4952_4g,
              "Form 8615 with a Form 4952 election on the child's return isn't wired; refused.")
        _need(not ({"child_taxable_income", "child_status", "child_qualified_dividends", "child_net_capital_gain",
                    "child_agi", "child_standard_deduction", "child_itemized"} & set(kiddie_tax)),
              "Form 8615 line 4, the child's status, AGI, standard deduction, qualified dividends and net "
              "capital gain come from this return; don't enter them.")
        kt = dict(kiddie_tax)
        if "unearned_income" not in kt:
            # i8615 2025 Line 1: AGI when the child had no earned income; otherwise the Child's Unearned
            # Income Worksheet (line 9 less earned income and Schedule 1 line 18), or the Alternate
            # Worksheet with Form 2555, a net loss from self-employment or an NOL deduction (line 9 plus
            # those amounts as positive numbers, less earned income and line 18). Earned income here is
            # line 1z plus Schedule 1 lines 3 and 6 (a loss counts as zero); a business where capital is
            # a material factor needs the 30% allowance, so enter kiddie_tax['earned_income'] for it.
            s1l = s1["lines"]
            l3s1, l6s1 = _c(s1l.get("3", "0"), True), _c(s1l.get("6", "0"), True)
            earned = (_c(kt.pop("earned_income")) if "earned_income" in kt
                      else _c(entered["1z"]) + max(0, l3s1) + max(0, l6s1))
            line9 = other + _c(s1l["10"], True)
            penalty18 = _c(s1l.get("18", "0"))
            if not earned:
                kt["unearned_income"] = usd(agi)
                trace["form8615_line1"] = {"worksheet": "none (no earned income): AGI", "1": usd(agi)}
            else:
                extra = max(0, -l3s1) + max(0, -l6s1) + _c(s1l.get("8a", "0")) + _c(s1l.get("8d", "0"))
                name = "Alternate Worksheet" if extra else "Child's Unearned Income Worksheet"
                kt["unearned_income"] = usd(max(0, line9 + extra - earned - penalty18))
                trace["form8615_line1"] = {"worksheet": name, "line9": usd(line9), "B": usd(extra),
                                           "earned_plus_line18": usd(earned + penalty18), "1": kt["unearned_income"]}
        else:
            _need("earned_income" not in kt, "Give unearned_income or earned_income, not both.")
        child_qd = usd(qdiv) if method != "tax_table_or_tax_computation_worksheet" else "0"
        child_cg = usd(netcg) if method != "tax_table_or_tax_computation_worksheet" else "0"
        given_sdtw = kt.pop("sdtw", None)
        if method == "schedule_d_tax_worksheet" or given_sdtw is not None:
            # i8615 2025 Schedule D Tax Worksheet routes: the child's Schedule D lines 15, 16, 18 and 19 come from this
            # return; the parent's and other children's amounts (and all Forms 4952) are entered in kiddie_tax['sdtw'].
            _need(given_sdtw is None or (type(given_sdtw) is dict and not (
                {"child_28", "child_1250", "child_sd15", "child_sd16"} & set(given_sdtw))),
                  "kiddie_tax['sdtw'] holds the parent's and other children's amounts; the child's come from this return.")
            kt["sdtw"] = dict(given_sdtw or {}, child_28=usd(sd18), child_1250=usd(sd19),
                              child_sd15=usd(max(0, sd15)), child_sd16=usd(max(0, sd16)))
        child_line4 = line15
        if f2555:
            # i8615 2025 Line 4: the child's Foreign Earned Income Tax Worksheet line 3 (line 15 plus line 2c);
            # line 18 then goes on that worksheet's line 4 (below). Built for the ordinary tax route only.
            _need(method == "tax_table_or_tax_computation_worksheet" and line15 > 0,
                  "Form 8615 with Form 2555 and qualified dividends or net capital gain isn't built; refused.")
            _need(kt.get("form_2555", "child") in ("child", "both"),
                  "This return has Form 2555: kiddie_tax['form_2555'] is 'child' or 'both'.")
            kt["form_2555"] = kt.get("form_2555", "child")
            l2c = max(0, sum(_c(str(r["45"])) + _c(str(r["50"])) for r in f2555) - _c(foreign_earned_line2b or "0"))
            child_line4 = line15 + l2c
        try:
            f8615 = form8615_kiddie_tax(child_taxable_income=usd(child_line4), child_status=filing_status,
                                        child_qualified_dividends=child_qd, child_net_capital_gain=child_cg,
                                        child_agi=usd(agi), child_itemized=bool(itemized),
                                        child_standard_deduction=None if itemized else entered["12e"],
                                        **kt)
        except (TypeError, ValueError) as exc:
            raise FromDataError(f"Form 8615: {exc}") from None
        trace["form8615"] = f8615
        if f8615.get("line18") is not None:
            tax16 = _c(str(f8615["line18"]))
            method = "form_8615"
    if f2555:
        # Foreign Earned Income Tax Worksheet (i1040 2025, line 16): tax on line 15 plus the excluded
        # amount, less the tax on the excluded amount.
        _need(farm_averaging is None, "Form 2555 with Schedule J isn't built; refused.")
        ordinary_route = method == "tax_table_or_tax_computation_worksheet"
        sdtw_tax = None
        if method == "schedule_d_tax_worksheet":
            def sdtw_tax(l3):
                return schedule_d_tax(l3, qdiv, sd15, sd16, sd18, sd19, filing_status, f4952_4g=f4952_4g,
                                      f4952_4e=f4952_4e, form_2555=True, tax_year=tax_year,
                                      feitw_form1040_line15=line15)
        try:
            feitw = foreign_earned_income_tax(
                line15=usd(line15), form2555_results=f2555, filing_status=filing_status,
                related_disallowed=foreign_earned_line2b,
                qualified_dividends=usd(0 if ordinary_route else qdiv),
                net_capital_gain=usd(0 if ordinary_route else netcg),
                line4_tax=(sdtw_tax if "form8615" not in trace or trace["form8615"].get("line18") is None else
                           (lambda l3: (_c(str(trace["form8615"]["line18"])), {"form8615_line18": True}))))
        except (ValueError, WorkpaperError) as exc:
            raise FromDataError(f"Form 2555: {exc}") from None
        trace["foreign_earned_income_tax_worksheet"] = feitw
        tax16 = _c(str(feitw["6"]))
        method = "foreign_earned_income_tax_worksheet"
    if farm_averaging is not None:
        # Schedule J line 23 goes on Form 1040 line 16 in place of the regular tax (i1040sj 2025).
        _need(tax_year == 2025, "Schedule J is wired for 2025 only.")
        _need(type(farm_averaging) is dict, "farm_averaging must be a mapping of Schedule J entries.")
        _need(method in ("tax_table_or_tax_computation_worksheet",
                         "qualified_dividends_capital_gain_tax_worksheet"),
              "Schedule J with the Schedule D Tax Worksheet, a Form 4952 election or Form 8615 "
              "needs routes that aren't built; refused.")
        _need(not ({"filing_status", "taxable_income", "qualified_dividends_2025",
                    "net_capital_gain_2025", "regular_tax_2025"} & set(farm_averaging)),
              "Schedule J line 1, the filing status and the 2025 capital amounts come from this return; "
              "don't enter them.")
        try:
            sj = schedule_j(filing_status=filing_status, taxable_income=usd(line15),
                            qualified_dividends_2025=usd(qdiv if method != "tax_table_or_tax_computation_worksheet" else 0),
                            net_capital_gain_2025=usd(netcg if method != "tax_table_or_tax_computation_worksheet" else 0),
                            regular_tax_2025=usd(tax16), **farm_averaging)
        except (TypeError, ValueError) as exc:
            raise FromDataError(f"Schedule J: {exc}") from None
        trace["schedule_j"] = sj
        tax16 = _c(str(sj["23"]), True)
        _need(tax16 >= 0, "Schedule J line 23 came out below zero; check the base-year entries.")
        method = "schedule_j"
    lump = 0
    if lump_sum is not None:
        # Form 4972 line 30 is added to line 16 (box 3).
        _need(tax_year == 2025, "Form 4972 is wired for 2025 only here.")
        _need(type(lump_sum) is dict, "lump_sum must be a mapping of Form 4972 entries.")
        f4972 = form4972_figure(tax_year=2025, **lump_sum)
        lump = _c(str(f4972["lines"]["30"]))
        trace["form4972"] = f4972
    # Form 8978 line 14 (partner's additional reporting year tax, i1040 2025): a positive amount is
    # added to line 16 (box 3, "Form 8978"); a negative one goes through the Negative Form 8978
    # Adjustment Worksheets to Schedule 3 line 6l and Schedule 2 line 17z (below, after line 18).
    f8978_14, f8978_ch1 = 0, 0
    if form8978 is not None:
        _need(tax_year == 2025, "Form 8978 line 14 is wired for 2025 only.")
        f = _keys("form8978", form8978, ("line14", "chapter1_on_line17z"))
        _need("line14" in f, "form8978 needs line14 (Form 8978 line 14).")
        f8978_14 = _c(f["line14"], True)
        f8978_ch1 = _c(f.get("chapter1_on_line17z", "0"))
        trace["form8978"] = {"line14": usd(f8978_14)}
        if f8978_14 > 0:
            trace["form8978"]["line16_box3"] = usd(f8978_14)
    trace["line16_method"] = method
    line16 = override("16", tax16 + child_l15 + lump + max(0, f8978_14))

    # 6. Form 6251.
    _need(schedule2 is None or type(schedule2) is dict, "schedule2 must be a mapping of line to amount.")
    _need(schedule3 is None or type(schedule3) is dict, "schedule3 must be a mapping of line to amount.")
    s2_in = dict(schedule2 or {})
    s3_in = dict(schedule3 or {})
    if form2439_box2:
        _need("13a" not in s3_in, "Schedule 3 line 13a comes from Form 2439 box 2; don't enter it too.")
        s3_in["13a"] = usd(form2439_box2)
    if premium_tax_credit is not None:
        # Form 8962 (2025): line 2a by Worksheet 1-1 (AGI, tax-exempt interest, Form 2555 lines 45 and 50, and line 6a
        # over 6b); line 26 -> Schedule 3 line 9, line 29 -> Schedule 2 line 1a.
        _need(tax_year == 2025, "Form 8962 is built for 2025 only.")
        _need(type(premium_tax_credit) is dict, "premium_tax_credit must be a mapping of Form 8962 entries.")
        p = dict(premium_tax_credit)
        _need("modified_agi" not in p, "Form 8962 line 2a is figured here (Worksheet 1-1); don't enter modified_agi.")
        _need("filing_status" not in p, "Form 8962 uses the return's filing status.")
        _need("9" not in s3_in and "1a" not in s2_in,
              "Schedule 3 line 9 and Schedule 2 line 1a come from Form 8962; don't enter them too.")
        pub974 = p.pop("pub974_line17", False) is True
        _need(pub974 or not _c(s1["lines"].get("17", "0")),
              "Form 8962 with the self-employed health insurance deduction: use "
              "taxora.ptc_se_health_2025.iterative (Pub. 974 Iterative Calculation Method).")
        ws = {"1": agi, "2": _c(str(p.pop("tax_exempt_interest", "0"))),
              "3": sum(_c(str(r["45"])) + _c(str(r["50"])) for r in f2555)}
        line6a = _c(str(p.pop("social_security_6a", "0")))
        ws["4"] = max(0, line6a - _c(entered["6b"]))
        ws["5"] = ws["1"] + ws["2"] + ws["3"] + ws["4"]
        try:
            f8962 = form8962_ptc(filing_status=filing_status, modified_agi=usd(ws["5"]), **p)
        except (TypeError, ValueError) as exc:
            raise FromDataError(f"Form 8962: {exc}") from None
        trace["form8962"] = dict(f8962, worksheet_1_1={k: usd(v) for k, v in ws.items()})
        if f8962["line26"]:
            s3_in["9"] = f"{f8962['line26']:.2f}"
        if f8962.get("line29"):
            s2_in["1a"] = f"{f8962['line29']:.2f}"
    if foreign_tax_credit is not None:
        # Form 1116 (2025): line 18 from this return (i1116 Line 18 and its worksheet from the line 16 worksheet), line
        # 20 = line 16 + Schedule 2 line 1z less Form 4972 tax; line 35 -> Schedule 3 line 1.
        _need(tax_year == 2025, "Form 1116 is wired for 2025 only.")
        _need(type(foreign_tax_credit) is dict and set(foreign_tax_credit) <= {
            "categories", "boycott_reduction_line34", "schedule1a_line37", "foreign_qd_and_net_capital_gain",
            "elect_adjustment_exception", "reviewed", "amt"}, "foreign_tax_credit takes categories, "
              "boycott_reduction_line34, schedule1a_line37, foreign_qd_and_net_capital_gain, elect_adjustment_exception, "
              "amt and reviewed.")
        _need("1" not in s3_in, "Schedule 3 line 1 comes from Form 1116; don't enter it too.")
        ft = foreign_tax_credit
        ws_method = {"qualified_dividends_capital_gain_tax_worksheet": "qdcgt",
                     "schedule_d_tax_worksheet": "sdtw"}.get(method, "ordinary")
        _need(method in ("qualified_dividends_capital_gain_tax_worksheet", "schedule_d_tax_worksheet",
                         "tax_table_or_tax_computation_worksheet"),
              f"Form 1116 with line 16 figured by {method} isn't wired; refused.")
        ws_lines = (trace.get("qdcgt") if ws_method == "qdcgt" else trace.get("schedule_d_tax_worksheet")) or {}
        try:
            l18_1116, l18_ws = form1116_line18(
                form1040_line11b=usd(agi), form1040_line14=usd(line14),
                schedule1a_line37=ft.get("schedule1a_line37", "0"), filing_status=filing_status, method=ws_method,
                worksheet=ws_lines.get("line_candidates") or {},
                foreign_qd_and_net_capital_gain=ft.get("foreign_qd_and_net_capital_gain", "0"),
                elect_adjustment_exception=ft.get("elect_adjustment_exception", False) is True)
            s2_1z_now = sum(_c(s2_in.get(k, "0")) for k in ("1a", "1b", "1c", "1d", "1e", "1f", "1y"))
            # i1116 2025: a negative Form 8978 line 14 also lowers line 20 (a positive one is already in line 16).
            l20_1116 = max(0, line16 + s2_1z_now - lump - max(0, -f8978_14))
            cats = ft.get("categories")
            _need(type(cats) is list and cats, "foreign_tax_credit needs a list of categories.")
            rows = []
            for c in cats:
                _need(type(c) is dict and not {"taxable_income_line18", "regular_tax_line20", "reviewed"} & set(c),
                      "Form 1116 lines 18 and 20 come from this return; don't enter them in a category.")
                if c.get("category") == "lump_sum":
                    # Category g: the Worksheet for Lump-Sum Distributions from this return's Form 4972 (i1116 2025).
                    _need(lump_sum is not None, "Form 1116 category g needs the Form 4972 (lump_sum) on this return.")
                    _need(set(c) == {"category", "taxes_paid_line9", "foreign_source_form4972_lines_6_12"},
                          "Form 1116 category g takes taxes_paid_line9 and foreign_source_form4972_lines_6_12.")
                    fl = f4972["lines"]
                    rows.append(form1116_lump_sum(
                        taxes_paid_line9=c["taxes_paid_line9"],
                        foreign_source_form4972_lines_6_12=c["foreign_source_form4972_lines_6_12"],
                        form4972_line6=str(fl.get("6", "0")), form4972_line12=str(fl.get("12", "0")),
                        form4972_line30=str(fl["30"]), reviewed=ft.get("reviewed") is True))
                    continue
                rows.append(form1116_category(**c, taxable_income_line18=f"{l18_1116:.2f}",
                                              regular_tax_line20=usd(l20_1116), reviewed=ft.get("reviewed") is True))
            f1116 = form1116_summary(rows, boycott_reduction_line34=ft.get("boycott_reduction_line34", "0"),
                                     reviewed=ft.get("reviewed") is True)
        except (TypeError, ValueError) as exc:
            raise FromDataError(f"Form 1116: {exc}") from None
        trace["form1116"] = {"line18": f"{l18_1116:.2f}", "line18_worksheet": l18_ws, "line20": usd(l20_1116),
                             "categories": rows, "summary": f1116}
        if f1116["line35"]:
            s3_in["1"] = f"{f1116['line35']:.2f}"
    _need("2" not in s2_in, "Schedule 2 line 2 is the AMT figured here; don't enter it.")
    if tax_year == 2026:
        _need(not s2_in, "Schedule 2 entries for 2026 are not built; leave schedule2 empty for a 2026 return "
              "(the AMT on line 2 is figured here).")
        _need(not s3_in, "Schedule 3 entries for 2026 are not built; leave schedule3 empty for a 2026 return.")
    if se_tax is not None:
        _need("4" not in s2_in, "Schedule 2 line 4 comes from Schedule SE; don't enter it too.")
        s2_in["4"] = usd(se_tax)
    def derive_part3():
        if not (qdiv or netcg):
            return None
        if method == "schedule_d_tax_worksheet":
            if sdtw is not None:
                sl = sdtw["line_candidates"]
                return {"line13": sl["13"], "line14": usd(sd19), "sdtw_line10": sl["10"],
                        "line20": sl["14"], "line27": sl["21"]}
            l7 = max(0, min(sd15, sd16))    # line 15 is zero: worksheet lines 2-13 still set line 13
            l10 = qdiv + l7
            l13 = l10 - min(l7, sd18 + sd19)
            return {"line13": usd(l13), "line14": usd(sd19), "sdtw_line10": usd(l10),
                    "line20": "0.00", "line27": "0.00"}
        if f2555:
            # i6251 2025 lines 20 and 27 with Form 2555: the regular-tax worksheet figured on the
            # Foreign Earned Income Tax Worksheet line 3 (or that line 3 when no worksheet was used).
            fw = trace["foreign_earned_income_tax_worksheet"]
            if fw.get("schedule_d_tax_worksheet"):
                sl = fw["schedule_d_tax_worksheet"]["line_candidates"]
                return {"line13": sl["13"], "line14": usd(sd19), "sdtw_line10": sl["10"],
                        "line20": sl["14"], "line27": sl["21"]}
            qw = fw.get("qualified_worksheet")
            l5 = (qw.get("line_candidates") or {}).get("5") if qw else None
            l5 = l5 if l5 is not None else f"{fw['3']:.2f}"
            return {"line13": usd(qdiv + netcg), "line14": "0.00", "line20": l5, "line27": l5}
        l5 = (trace["qdcgt"].get("line_candidates") or {}).get("5", usd(line15))
        return {"line13": usd(qdiv + netcg), "line14": "0.00", "line20": l5, "line27": l5}

    amt_line11 = 0
    if tax_year == 2024:
        a = _keys("amt", amt, ("taxes_line2a", "other_adjustments", "part3_inputs"))
        part3 = a.get("part3_inputs") if a.get("part3_inputs") is not None else derive_part3()
        s2_1z = sum(_c(s2_in.get(k, "0")) for k in ("1a", "1b", "1c", "1d", "1e", "1f", "1y"))
        line10_6251 = max(0, line16 + s2_1z - _c(s3_in.get("1", "0")))
        salt = usd(sched_line7) if itemized else entered["12e"]
        salt_text = salt if type(salt) is str else usd(salt)
        taxes_2a = a.get("taxes_line2a", salt_text)
        _need(_c(taxes_2a) == _c(salt_text), "Form 6251 line 2a must equal Schedule A line 7 when "
              "itemizing, or Form 1040 line 12e when not itemizing.")
        other_adj = dict(a.get("other_adjustments") or {})
        _need("2a" not in other_adj, "Form 6251 line 2a is given as amt['taxes_line2a']; "
              "don't also put it in other_adjustments.")
        _need("2b" not in other_adj, "Form 6251 line 2b is figured from the Schedule 1 line 1 refund; "
              "don't enter it in other_adjustments.")
        _need("2e" not in other_adj, "Form 6251 line 2e is the Schedule 1 line 8a NOL deduction; "
              "don't enter it in other_adjustments.")
        refund_c = _c(part1.get("1", "0"))
        nol_c = _c(s1["lines"]["8a"])
        if refund_c:
            other_adj["2b"] = usd(refund_c)
        if nol_c:
            other_adj["2e"] = usd(nol_c)
        line1_6251 = line15 if line15 > 0 else agi - line14
        figured_amt = amt_2024(filing_status=filing_status, line1=usd(line1_6251), taxes_line2a=usd(_c(taxes_2a)),
                               other_adjustments=other_adj, regular_tax=usd(line10_6251),
                               net_capital_gain=usd(netcg), qualified_dividends=usd(qdiv), part3_inputs=part3)
        amt_line11 = _c(figured_amt["line11"])
        _need(not (amt_line11 and _c(s3_in.get("1", "0"))),
              "This return owes AMT and claims a foreign tax credit; the AMT foreign tax credit (Form 6251 "
              "line 8) is not built. Figure Form 6251 by hand.")
        trace["form6251"] = figured_amt
    a = None
    if tax_year == 2025:
        a = _keys("amt", amt, ("schedule1a_line37", "refund_in_line_8z", "other_adjustments", "part3_inputs",
                               "ftc_without_form1116"))
    elif tax_year == 2026:
        a = _keys("amt", amt, ("schedule1a_line43", "refund_in_line_8z", "other_adjustments", "part3_inputs"))
    if a is not None:
        part3 = a.get("part3_inputs") if a.get("part3_inputs") is not None else derive_part3()
    if tax_year == 2025:
        # Form 6251 (2025) line 10: line 16 less any Form 4972 tax, plus Schedule 2 line 1z, less Schedule 3
        # line 1 and any negative Form 8978 line 14 (as a positive number).
        s2_1z = sum(_c(s2_in.get(k, "0")) for k in ("1a", "1b", "1c", "1d", "1e", "1f", "1y"))
        line10_6251 = max(0, line16 - lump + s2_1z - _c(s3_in.get("1", "0")) - max(0, -f8978_14))
        salt = usd(sched_line7) if itemized else entered["12e"]
        refund = usd(_c(part1.get("1", "0")) + _c(a.get("refund_in_line_8z", "0")))
        figured_amt = amt_2025(filing_status=filing_status, agi=usd(agi), line14=usd(line14),
                               sch1a37=a.get("schedule1a_line37", "0"), salt_addback=salt, refund=refund,
                               nol=s1["lines"].get("8a", "0.00"), regular_tax=usd(line10_6251),
                               other_adjustments=a.get("other_adjustments") or {}, net_capital_gain=usd(netcg),
                               qualified_dividends=usd(qdiv), part3_inputs=part3,
                               form2555_line2c=(f'{trace["foreign_earned_income_tax_worksheet"]["2c"]:.2f}'
                                                if f2555 else None),
                               amtftc=(usd(_c(s3_in.get("1", "0"))) if a.get("ftc_without_form1116") is True
                                       else None))
        amt_line11 = _c(figured_amt["line11"])
        if amt_line11 and foreign_tax_credit is not None and foreign_tax_credit.get("amt") is not None:
            # AMT Form 1116s (i6251 2025 Line 8, Steps 1-6): line 20 = Form 6251 line 7, line 18 = line 4 or the AMT
            # Worksheet for Line 18; line 35 of the summary goes on Form 6251 line 8.
            _need(a.get("ftc_without_form1116") is not True,
                  "amt['ftc_without_form1116'] and an AMT Form 1116 can't both be given.")
            fa = foreign_tax_credit["amt"]
            _need(type(fa) is dict and set(fa) <= {"simplified_limitation_election", "categories",
                                                    "boycott_reduction_line34"},
                  "foreign_tax_credit['amt'] takes simplified_limitation_election, categories and "
                  "boycott_reduction_line34.")
            simplified = fa.get("simplified_limitation_election") is True
            by_cat = {c.get("category"): c for c in (fa.get("categories") or [])}
            try:
                amt18, amt18_ws = form1116_amt_line18(
                    form6251_line4=figured_amt["line4"], part3_lines=(figured_amt.get("part3") or {}).get("lines"),
                    filing_status=filing_status,
                    foreign_qd_and_net_capital_gain=foreign_tax_credit.get("foreign_qd_and_net_capital_gain", "0"),
                    elect_adjustment_exception=foreign_tax_credit.get("elect_adjustment_exception", False) is True)
                amt_rows = []
                for c in foreign_tax_credit["categories"]:
                    _need(c.get("category") != "lump_sum",
                          "An AMT Form 1116 for lump-sum distributions isn't built; refused.")
                    ac = by_cat.get(c["category"], {})
                    _need(type(ac) is dict and set(ac) <= {"category", "foreign_income_line15", "adjustments_line16",
                                                           "carryover_line10"},
                          "An AMT category takes foreign_income_line15, adjustments_line16 and carryover_line10.")
                    reg = next(r for r in trace["form1116"]["categories"] if r["category"] == c["category"])
                    if simplified:
                        _need(not {"foreign_income_line15", "adjustments_line16"} & set(ac),
                              "With the simplified limitation election, AMT line 17 is the regular line 17; don't "
                              "enter AMT lines 15 or 16.")
                        l15, l16 = str(reg["line17"]), "0"
                    else:
                        _need("foreign_income_line15" in ac, f"AMT Form 1116 ({c['category']}) needs "
                              "foreign_income_line15 figured with AMT amounts, or the simplified limitation election.")
                        l15, l16 = ac["foreign_income_line15"], ac.get("adjustments_line16", "0")
                    keep = {k: c[k] for k in ("taxes_paid_line9", "reduction_line12", "reclassified_line13",
                                              "increase_line22", "sanctioned_country_taxes") if k in c}
                    amt_rows.append(form1116_category(
                        category=c["category"], **keep, carryover_line10=ac.get("carryover_line10", "0"),
                        foreign_income_line15=l15, adjustments_line16=l16, taxable_income_line18=f"{amt18:.2f}",
                        regular_tax_line20=figured_amt["line7"], reviewed=foreign_tax_credit.get("reviewed") is True))
                amt_sum = form1116_summary(amt_rows, boycott_reduction_line34=fa.get("boycott_reduction_line34", "0"),
                                           reviewed=foreign_tax_credit.get("reviewed") is True)
            except (TypeError, ValueError, StopIteration) as exc:
                raise FromDataError(f"AMT Form 1116: {exc}") from None
            figured_amt = amt_2025(filing_status=filing_status, agi=usd(agi), line14=usd(line14),
                                   sch1a37=a.get("schedule1a_line37", "0"), salt_addback=salt, refund=refund,
                                   nol=s1["lines"].get("8a", "0.00"), regular_tax=usd(line10_6251),
                                   other_adjustments=a.get("other_adjustments") or {}, net_capital_gain=usd(netcg),
                                   qualified_dividends=usd(qdiv), part3_inputs=part3,
                                   form2555_line2c=(f'{trace["foreign_earned_income_tax_worksheet"]["2c"]:.2f}'
                                                    if f2555 else None),
                                   amtftc=f"{amt_sum['line35']:.2f}")
            trace["amt_form1116"] = {"line18": f"{amt18:.2f}", "line18_worksheet": amt18_ws,
                                     "line20": figured_amt["line7"], "categories": amt_rows, "summary": amt_sum}
            amt_line11 = _c(figured_amt["line11"])
        _need(a.get("ftc_without_form1116") is not True
              or _c(s3_in.get("1", "0")) <= (60000 if filing_status == "mfj" else 30000),
              "A foreign tax credit claimed without Form 1116 is limited to $300 ($600 joint) of foreign "
              "taxes (Schedule 3 line 1 instructions); use Form 1116.")
        _need(not (amt_line11 and _c(s3_in.get("1", "0"))) or a.get("ftc_without_form1116") is True
              or "amt_form1116" in trace,
              "This return owes AMT and claims a foreign tax credit with Form 1116: give foreign_tax_credit['amt'] "
              "for the AMT Form 1116 (Form 6251 line 8), or set amt['ftc_without_form1116'] when the credit was "
              "claimed without Form 1116.")
        trace["form6251"] = figured_amt
    if tax_year == 2026:
        # Schedule 1-A 2026 line 43 (senior deduction) is added back on Form 6251 line 1a. It is part of the
        # line 44 total entered as "13b", so it must be stated whenever 13b has an amount.
        _need(not l13b or "schedule1a_line43" in a, "Line 13b (Schedule 1-A total) has an amount; give "
              "amt['schedule1a_line43'] (the senior deduction on Schedule 1-A line 43, or zero).")
        line43 = _c(a.get("schedule1a_line43", "0"))
        _need(0 <= line43 <= min(l13b, 1_200_000),
              "amt['schedule1a_line43'] can't exceed the Schedule 1-A total or $12,000.")
        line10_6251 = max(0, line16)  # Schedule 2 line 1z and Schedule 3 line 1 are refused for 2026.
        salt = usd(sched_line7) if itemized else entered["12e"]
        salt_text = salt if type(salt) is str else usd(salt)
        refund = usd(_c(part1.get("1", "0")) + _c(a.get("refund_in_line_8z", "0")))
        figured_amt = amt_2026(filing_status=filing_status, agi=usd(agi), line14=usd(line14),
                               sch1a43=usd(line43), salt_addback=salt_text, refund=refund,
                               nol=s1["lines"].get("8a", "0.00"), regular_tax=usd(line10_6251),
                               other_adjustments=a.get("other_adjustments") or {}, net_capital_gain=usd(netcg),
                               qualified_dividends=usd(qdiv), part3_inputs=part3)
        amt_line11 = _c(figured_amt["line11"])
        trace["form6251"] = figured_amt

    # 7. Schedule 2.
    for k in ("17c", "17d"):
        _need(not (hsa and k in s2_in), f"Schedule 2 line {k} comes from Form 8889; don't enter it too.")
    s2_leaves = dict(s2_in, **{"2": usd(amt_line11)})
    if household is not None:
        # Schedule H line 26 -> Schedule 2 line 9 (f1040sh 2025, line 27 Yes).
        _need(tax_year == 2025, "Schedule H is built for 2025 only.")
        _need("9" not in s2_in, "Schedule 2 line 9 comes from Schedule H; don't enter it too.")
        _need(type(household) is dict, "household must be a mapping of schedule_h entries.")
        sh = schedule_h(**household)
        s2_leaves["9"] = str(sh["schedule2_line9"])
        trace["schedule_h"] = sh
    if hsa:
        s2_leaves.update({k: usd(v) for k, v in s2_8889.items()})
    s2 = schedule2_total(s2_leaves, year=form_year)
    line17 = _c(s2["3"])
    line18 = line16 + line17
    if f8978_14 < 0:
        # Negative Form 8978 Adjustment Worksheet, Schedule 3 line 6l (i1040 2025): line 6l is the smaller of
        # line 18 and the negative amount; what's left (its line 3) goes to the Schedule 2 line 17z worksheet,
        # limited to the chapter 1 taxes in Schedule 2 Part II (not lines 4, 7, 9, 11-13, 17k-17m or 17z, plus
        # any chapter 1 tax on line 17z the preparer names). Anything beyond that is not used on this return.
        _need("6l" not in s3_in, "Schedule 3 line 6l comes from Form 8978 line 14; don't enter it too.")
        neg = -f8978_14
        l6l = min(line18, neg)
        s3_in["6l"] = usd(l6l)
        ws = {"schedule3_line6l": {"1": usd(line18), "2": usd(neg), "6l": usd(l6l), "3": usd(-(neg - l6l))}}
        rest = neg - l6l
        if rest:
            not_ch1 = {"1a", "1b", "1c", "1d", "1e", "1f", "1y", "1z", "2", "3", "4", "5", "6", "7", "9", "11",
                       "12", "13", "17k", "17l", "17m", "17z"}
            ch1 = sum(_c(str(v)) for k, v in s2_leaves.items() if k not in not_ch1) + f8978_ch1
            adj = min(rest, ch1)
            ws["schedule2_line17z"] = {"1": usd(ch1), "2": usd(rest), "form8978_adj": usd(-adj),
                                       "not_used": usd(rest - adj)}
            if adj:
                s2 = schedule2_total(s2_leaves, year=form_year, form8978_adjustment=usd(adj))
        trace["form8978"]["negative_adjustment_worksheets"] = ws

    # 7b. Schedule R (credit for the elderly or the disabled) -> Schedule 3 line 6d. Its Credit
    # Limit Worksheet uses line 18 less Schedule 3 lines 1, 2 and 6l (i1040sr 2025).
    if elderly_disabled is not None:
        _need(tax_year == 2025, "Schedule R is built for 2025 only.")
        _need("6d" not in s3_in, "Schedule 3 line 6d comes from Schedule R; don't enter it too.")
        er = _keys("elderly_disabled", elderly_disabled,
                   ("box", "nontaxable_social_security", "other_nontaxable_pensions",
                    "disability_statement", "taxable_disability_income",
                    "spouse_taxable_disability_income", "resident_for_the_credit"))
        limit2 = sum(_c(s3_in.get(k, "0")) for k in ("1", "2", "6l"))
        sr = schedule_r(filing_status=filing_status, agi=usd(agi), form1040_line18=usd(line18),
                        schedule3_lines_1_2_6l=usd(limit2), **er)
        s3_in = dict(s3_in, **{"6d": str(sr["22"])})
        trace["schedule_r"] = sr

    # 8. Form 8863.
    s3_leaves = dict(s3_in)
    line29 = 0
    if education is not None:
        e = _keys("education", education, ("students", "no_refundable_aoc"))
        _need("3" not in s3_in, "Schedule 3 line 3 comes from Form 8863; don't enter it too.")
        prio = sum(_c(s3_in.get(k, "0")) for k in ("1", "2", "6d", "6l"))
        # Pub. 970 (2025) Worksheets 2-1 and 3-1: with Form 2555, MAGI adds its lines 45 and 50.
        magi_8863 = agi + sum(_c(str(r["45"])) + _c(str(r["50"])) for r in f2555)
        f8863 = form8863(filing_status, magi=usd(magi_8863), students=e["students"], form1040_line18=usd(line18),
                         schedule3_priority=usd(prio), no_refundable_aoc=e.get("no_refundable_aoc", False),
                         tax_year=tax_year)
        s3_leaves["3"] = f8863["line_candidates"]["schedule3.3"]
        line29 = _c(f8863["line_candidates"]["1040.29"])
        trace["form8863"] = f8863
    line29 = override("29", line29)

    # 9. EIC.
    eic_result, line27a = None, 0
    if eic is not None and f2555:
        # i1040 2025 EIC step 2 question 3: filing Form 2555, "You can't take the credit."
        trace["eic"] = {"credit": "0.00", "not_allowed": "Form 2555 is filed (i1040 2025, EIC step 2)."}
    elif eic is not None:
        if tax_year == 2024 and type(eic) is dict and set(eic) & {"filer", "spouse", "children", "married"}:
            ei = _keys("eic", eic, ("filer", "spouse", "children", "married", "earned_income", "investment_income",
                                    "no_disallowance_requiring_8862", "worksheet"))
            eic_result = eic_with_schedule(filing_status=filing_status, agi=usd(agi), year=2024, **ei)
        elif tax_year == 2024:
            _need(type(eic) is dict, "eic must be a mapping.")
            ei = _keys("eic", eic, ("qualifying_children", "earned_income", "investment_income", "attestations",
                                    "worksheet", "age_25_to_64", "mfs_separated_rule_met"))
            _need("attestations" in ei and "earned_income" in ei and "qualifying_children" in ei
                  and "investment_income" in ei,
                  "2024 eic needs qualifying_children, earned_income, investment_income and attestations.")
            eic_result = eic_2024_credit(filing_status=filing_status, agi=usd(agi), **ei)
        elif tax_year == 2026 and not (set(eic) & {"filer", "spouse", "children", "married"}):
            ei = _keys("eic", eic, ("qualifying_children", "earned_income", "investment_income", "attestations",
                                    "worksheet", "age_25_to_64", "mfs_separated_rule_met"))
            _need("attestations" in ei and "earned_income" in ei and "qualifying_children" in ei
                  and "investment_income" in ei,
                  "2026 eic needs qualifying_children, earned_income, investment_income and attestations.")
            eic_result = eic_2026_credit(filing_status=filing_status, agi=usd(agi), **ei)
        elif tax_year == 2026:
            ei = _keys("eic", eic, ("filer", "spouse", "children", "married", "earned_income", "investment_income",
                                    "no_disallowance_requiring_8862", "worksheet"))
            eic_result = eic_with_schedule_2026(filing_status=filing_status, agi=usd(agi), **ei)
        else:
            ei = _keys("eic", eic, ("filer", "spouse", "children", "married", "earned_income", "investment_income",
                                    "no_disallowance_requiring_8862", "worksheet", "medicaid_waiver_excluded",
                                    "combat_pay_elected", "tax_exempt_interest", "no_pub596_worksheet",
                                    "farm_profit_no_se", "business_profit_no_se", "statutory_employee_income"))
            step = {}
            no_se = {k: ei.pop(k) for k in ("farm_profit_no_se", "business_profit_no_se", "statutory_employee_income")
                     if k in ei}
            if "earned_income" not in ei and ei.get("worksheet", "A") == "B":
                # i1040 2025 EIC Worksheet B, Parts 1-4: Schedule SE Part I lines 3, 4b + 5a and 13 from the Schedule SE
                # result, the Step 5 earned income on line 4a (figured as below). Clergy and church employees adjust
                # line 1 of the Step 5 worksheet first, so they enter earned income.
                _need(se_tax is not None, "EIC Worksheet B needs the Schedule SE result (schedule_se).")
                _need(_c(se_lines.get("5a", "0")) == 0,
                      "Church employee income (Schedule SE line 5a) changes the Step 5 worksheet; enter eic earned_income.")
                step["1"] = _c(entered["1z"])
                step["2"] = _c(str(ei.pop("medicaid_waiver_excluded", "0")))
                step["3"] = step["1"] - step["2"]
                step["4"] = _c(str(ei.pop("combat_pay_elected", "0")))
                step["5"] = step["3"] + step["4"]
                wb = earned_income_worksheet_b(
                    step5_earned_income=usd(step["5"]), schedule_se_line3=se_lines["3"],
                    schedule_se_4b_and_5a=usd(_c(se_lines.get("4b", "0"), True) + _c(se_lines.get("5a", "0"), True)),
                    schedule_se_line13=se_lines["13"], **no_se)
                step["worksheet_b"] = wb
                ei["earned_income"] = usd(_c(str(wb["4b"]), True))
            elif no_se:
                raise FromDataError("farm_profit_no_se, business_profit_no_se and statutory_employee_income are "
                                    "EIC Worksheet B lines; give them with worksheet 'B'.")
            if "earned_income" not in ei:
                # i1040 2025 EIC Step 5 worksheet: 1 = line 1z; 2 = Medicaid waiver payments excluded on Schedule 1
                # line 8s (unless chosen to include); 3 = 1 - 2; 4 = nontaxable combat pay elected (line 1i);
                # 5 = 3 + 4. Self-employment and clergy use Worksheet B, so earned income is entered then.
                _need(se_tax is None and schedule_c is None and ei.get("worksheet", "A") == "A",
                      "With self-employment or Schedule SE, enter eic['earned_income'] from EIC Worksheet B.")
                step["1"] = _c(entered["1z"])
                step["2"] = _c(str(ei.pop("medicaid_waiver_excluded", "0")))
                step["3"] = step["1"] - step["2"]
                step["4"] = _c(str(ei.pop("combat_pay_elected", "0")))
                step["5"] = step["3"] + step["4"]
                ei["earned_income"] = usd(step["5"])
            else:
                _need(not {"medicaid_waiver_excluded", "combat_pay_elected"} & set(ei),
                      "Give eic earned_income or the Step 5 amounts, not both.")
            if "investment_income" not in ei:
                # i1040 2025 EIC Step 2: lines 2a + 2b + 3b + 7a (a loss counts as zero). Question 4 sends Schedule E,
                # personal property rental, Form 8814 and passive activity filers to Pub. 596 Worksheet 1.
                _need(ei.pop("no_pub596_worksheet", False) is True and child_income is None,
                      "Enter eic['investment_income'], or confirm no_pub596_worksheet (no Schedule E, personal "
                      "property rental, Form 8814 or passive activity: i1040 EIC Step 2 question 4).")
                ei["investment_income"] = usd(_c(str(ei.pop("tax_exempt_interest", "0"))) + _c(entered["2b"])
                                              + _c(entered["3b"]) + max(0, line7a))
                step["investment_income"] = ei["investment_income"]
            else:
                _need(not {"tax_exempt_interest", "no_pub596_worksheet"} & set(ei),
                      "Give eic investment_income or the Step 2 amounts, not both.")
            eic_result = eic_with_schedule(filing_status=filing_status, agi=usd(agi), **ei)
            if step:
                eic_result = dict(eic_result, figured_inputs={k: usd(v) if type(v) is int else v for k, v in step.items()})
        line27a = _c(eic_result["credit"])
        trace["eic"] = eic_result
        if line27a != 0 and unsupported_forms.is_unverified_2025(tax_year, "8867"):
            trace["unverified_forms"] = [unsupported_forms.warning("8867", "Schedule EIC / line 27a")]
    line27a = override("27a", line27a)

    # 10. Schedule 8812.
    s3_check = schedule3_total(s3_leaves, year=form_year)
    line19 = line28 = 0
    if child_credits is not None:
        cc = _keys("child_credits", child_credits,
                   ("filer_tins", "dependents", "nontaxable_combat_pay", "statutory_employee", "business_profit",
                    "farm_profit", "farm_optional_line15", "medicaid_waiver_not_included", "ss_medicare_withheld",
                    "additional_medicare_or_rrta", "amt_rrta_worksheet", "puerto_rico_resident",
                    "puerto_rico_excluded", "form4563_line15"))
        ctc, odc, dep_trace = dependent_counts(filer_tins=cc["filer_tins"], dependents=cc["dependents"])
        earned, eiw = earned_income_worksheet(
            form1040_line1z=entered["1z"], nontaxable_combat_pay=cc.get("nontaxable_combat_pay", "0"),
            statutory_employee=cc.get("statutory_employee", "0"), business_profit=cc.get("business_profit", "0"),
            farm_profit=cc.get("farm_profit", "0"), farm_optional_line15=cc.get("farm_optional_line15"),
            medicaid_waiver_not_included=cc.get("medicaid_waiver_not_included", "0"),
            schedule1_line15=s1["lines"]["15"])
        excl_2555 = usd(sum(_c(str(r["45"])) + _c(str(r["50"])) for r in f2555)) if f2555 else None
        pre = lines_1_to_11(filing_status=filing_status, form1040_line11=usd(agi), ctc_children=ctc,
                            other_dependents=odc, tax_year=tax_year, form2555_lines_45_50=excl_2555 or "0",
                            puerto_rico_excluded=cc.get("puerto_rico_excluded", "0"),
                            form4563_line15=cc.get("form4563_line15", "0"))
        pr_rrta = dict(additional_medicare_or_rrta=cc.get("additional_medicare_or_rrta", False),
                       amt_rrta_worksheet=cc.get("amt_rrta_worksheet"),
                       puerto_rico_resident=cc.get("puerto_rico_resident", False))
        line12 = max(0, pre["8"] - pre["11"])
        b_lines = {k: s3_leaves[k] for k in LIMIT_B_LINES if _c(s3_leaves.get(k, "0"))}
        wb15, wb = 0, None
        if b_lines and ctc > 0 and line12 and not f2555:   # Worksheet B isn't used with Form 2555
            wb15, wb = credit_limit_worksheet_b(
                line12_8812=usd(line12), ctc_children=ctc, earned_income=earned,
                ss_medicare_withheld=cc.get("ss_medicare_withheld", "0"), schedule1_line15=s1["lines"]["15"],
                schedule2_5=s2.get("5", "0.00"), schedule2_6=s2.get("6", "0.00"), schedule2_13=s2.get("13", "0.00"),
                form1040_27a=usd(line27a), schedule3_11=s3_leaves.get("11", "0"), schedule3=b_lines, **pr_rrta)
        a_lines = {k: s3_leaves[k] for k in LIMIT_A_LINES if k in s3_leaves}
        line13, wa = credit_limit_worksheet_a(form1040_line18=usd(line18), schedule3=a_lines,
                                              worksheet_b_line15=wb15)
        s8812 = schedule8812(filing_status=filing_status, form1040_line11=usd(agi), ctc_children=ctc,
                             other_dependents=odc, line13=line13, earned_income=earned,
                             nontaxable_combat_pay=cc.get("nontaxable_combat_pay", "0"),
                             ss_medicare_withheld=cc.get("ss_medicare_withheld", "0"),
                             schedule1_line15=s1["lines"]["15"], schedule2_5=s2.get("5", "0.00"),
                             schedule2_6=s2.get("6", "0.00"), schedule2_13=s2.get("13", "0.00"),
                             form1040_27a=usd(line27a), schedule3_11=s3_leaves.get("11", "0"),
                             tax_year=tax_year, form2555_lines_45_50=excl_2555, **pr_rrta,
                             puerto_rico_excluded=cc.get("puerto_rico_excluded", "0"),
                             form4563_line15=cc.get("form4563_line15", "0"))
        line19 = _c(s8812["1040_line_candidates"]["19"])
        line28 = _c(s8812["1040_line_candidates"]["28"])
        trace["schedule8812"] = dict(s8812, dependents=dep_trace, earned_income_worksheet=eiw,
                                     credit_limit_worksheet_a=wa, credit_limit_worksheet_b=wb)
    line19 = override("19", line19)
    line28 = override("28", line28)

    # 11. Schedule 3 and the chain.
    s3 = s3_check
    chain_lines = {k: entered[k] for k in ("1z", "2b", "3b", "4b", "5b", "6b", "12e", "13b", "25d", "26", "30")}
    chain_lines.update({"7a": usd(line7a), "13a": usd(line13a), "16": usd(line16), "19": usd(line19),
                        "28": usd(line28), "29": usd(line29)})
    use_eic = (eic_result is not None and "27a" not in used_overrides and "lines" in eic_result)
    if not use_eic:
        chain_lines["27a"] = usd(line27a)
    result = chain(chain_lines, schedule2=s2, schedule1=s1, schedule3=s3, eic=eic_result if use_eic else None)
    for line, mine in (("11a", agi), ("14", line14), ("15", line15), ("18", line18)):
        _need(_c(result[line], True) == mine, f"Form 1040 line {line} doesn't agree between steps; please report.")
    form = dict(chain_lines, **result, **{"8": s1["lines"]["10"], "10": s1["lines"]["26"], "17": s2["3"],
                                         "20": s3["8"], "23": s2["21"], "27a": usd(line27a), "31": s3["15"],
                                         "3a": entered["3a"]})
    if schedule_a is not None:
        trace["schedule_a"] = schedule_a
    fpb = None
    if tax_year == 2026:
        refundable = sum(_c(form[k]) for k in ("27a", "28", "29", "30"))
        if refundable and schedule3a is None:
            fpb = {"required": True, "figured": False,
                   "note": "Schedule 3-A was not figured (give schedule3a); lines 33, 34 and 37 do not allow for "
                           "a line 32b amount."}
        elif refundable:
            fpb = dict(schedule_3a_2026(line32a=form["32"], line31=form["31"], line24a=form["24"],
                                        schedule2_line20="0", answers=schedule3a), required=True, figured=True)
            line32b = _c(fpb["form1040_line32b"])
            total = _c(form["33"]) - line32b
            form["32b"] = usd(line32b)
            form["33"] = usd(total)
            form["34"] = usd(max(0, total - _c(form["24"])))
            form["37"] = usd(max(0, _c(form["24"]) - total))
            form = dict(sorted(form.items(), key=lambda kv: _order(kv[0])))
        else:
            _need(schedule3a is None, "schedule3a is only used with an amount on line 27a, 28, 29 or 30.")
    if estimated_penalty is not None:
        # Form 2210 (2025) Part I from this return (i2210 2025): line 1 = Form 1040 line 22; line 2 =
        # Schedule 2 lines 4, 8 (additional tax on distributions only), 9 (household employment taxes,
        # unless the instructions' exception applies), 11, 12, 14-16, 17a, 17c-17j, 17l, 17z and 19;
        # line 3 = the refundable credits (lines 27a, 28, 29, Schedule 3 lines 9 and 12, and other
        # refundable credits entered); line 6 = line 25d and Schedule 3 line 11. Line 38 = line 19;
        # it is added to line 37, or taken from the overpayment on line 34 (i1040 2025, line 38).
        _need(tax_year == 2025, "Form 2210 is wired for 2025 only.")
        ep = _keys("estimated_penalty", estimated_penalty,
                   ("prior_year_amount_line8", "payments", "reviewed", "box_a", "box_b", "box_c", "box_d", "box_e",
                    "waiver_amount", "schedule_ai_columns", "withholding_payments", "line8_distribution_tax",
                    "household_exception", "other_refundable_credits", "farmer_or_fisher", "paid_on"))
        line2_keys = ("4", "11", "12", "14", "15", "16", "17a", "17c", "17d", "17e", "17f", "17g", "17h", "17i",
                      "17j", "17l", "17z", "19")
        line2 = sum(_c(str(s2.get(k, "0")), True) for k in line2_keys) + _c(ep.get("line8_distribution_tax", "0"))
        if not ep.get("household_exception"):
            line2 += _c(str(s2.get("9", "0")))
        line3 = (sum(_c(form[k]) for k in ("27a", "28", "29")) + _c(str(s3.get("9", "0")))
                 + _c(str(s3.get("12", "0"))) + _c(ep.get("other_refundable_credits", "0")))
        line6 = _c(form["25d"]) + _c(str(s3.get("11", "0")))
        try:
            if ep.get("farmer_or_fisher") is True:
                _need(not any(ep.get(k) for k in ("box_b", "box_c", "box_d", "schedule_ai_columns",
                                                  "withholding_payments")),
                      "Form 2210-F has no annualized method or withholding-date boxes; only a waiver (box_a "
                      "with waiver_amount).")
                f2210 = form2210f(tax_after_credits=form["22"], other_taxes=usd(line2), refundable_credits=usd(line3),
                                  withholding=usd(line6), prior_year_tax=ep["prior_year_amount_line8"],
                                  payments=ep.get("payments") or [], paid_on=ep.get("paid_on"),
                                  waiver_amount=ep.get("waiver_amount"), qualifies_as_farmer_or_fisher=True,
                                  reviewed=ep.get("reviewed"))
            else:
                f2210 = form2210(tax_after_credits=form["22"], other_taxes=usd(line2), other_payments=usd(line3),
                                 withholding=usd(line6), prior_year_amount_line8=ep["prior_year_amount_line8"],
                                 payments=ep.get("payments") or [], box_a=ep.get("box_a", False),
                                 box_b=ep.get("box_b", False), box_c=ep.get("box_c", False), box_d=ep.get("box_d", False),
                                 box_e=ep.get("box_e", False), waiver_amount=ep.get("waiver_amount"),
                                 schedule_ai_columns=ep.get("schedule_ai_columns"), filing_status=filing_status,
                                 withholding_payments=ep.get("withholding_payments"), reviewed=ep.get("reviewed"))
        except (KeyError, ValueError) as exc:
            raise FromDataError(f"Form 2210: {exc}") from None
        trace["form2210f" if ep.get("farmer_or_fisher") is True else "form2210"] = f2210
        pen = _c(str(f2210["penalty"]))
        if pen:
            form["38"] = usd(pen)
            over = _c(form["34"])
            if over >= pen:
                trace["line35a_plus_36"] = usd(over - pen)    # lines 35a, 36 and 38 add up to line 34
            else:
                trace["line35a_plus_36"] = "0.00"
                form["37"] = usd(_c(form["37"]) + pen - over)
    extra = {} if fpb is None else {"schedule3a": fpb}
    if tax_year == 2026 and hsa:
        s2 = dict(s2)
        s2["13c"], s2["13d"] = usd(s2_8889["17c"]), usd(s2_8889["17d"])
        s2["14"] = usd(s2_8889["17c"] + s2_8889["17d"])
        for k in ("17c", "17d", "17z", "18"):
            s2.pop(k, None)
    return {**extra, "tax_year": tax_year,
            "form1040": dict(sorted(form.items(), key=lambda kv: _order(kv[0]))),
            "schedule1": s1["lines"], "schedule2": s2, "schedule3": s3,
            "schedule_a_line16": usd(schedule_a_line16),
            "overrides": used_overrides, "trace": trace,
            "can_file": False}


def _order(line):
    digits = "".join(ch for ch in line if ch.isdigit())
    return (int(digits), line)
