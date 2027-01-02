"""Form 1040 (2024, 2025 and 2026) from entered data: the schedules and forms figure the lines
that used to be hand-entered, then form1040_chain.chain adds up lines 9-37.

2026 is a limited start: standard deduction (Schedule 1-A total entered as 13b), simplified Form 8995 QBI,
Tax Table / Tax Computation Worksheet, QDCGT worksheet, Form 8863, EIC (direct inputs or the
Schedule EIC filer/child tests), Schedule 8812 direct inputs, Form 6251 AMT, Form 8889 and the
final 2026 Schedule 2 and Schedule 3 line layout (line 3 to Form 1040 line 17, line 21 to line 23;
Schedule 3 line 8 to line 20, line 15 to line 31). For 2026 only the Schedule 2/3 leaf lines from
built 2026 calculators or the printed form face are accepted (S2_INPUT_2026 and S3_INPUT_2026);
lines that need unbuilt 2026 forms or the final 2026 instructions are refused. Refused for 2026:
Schedule 1 worksheets and 8949 rows. Built 2026 calculators can be passed by name (or in a `calculators` mapping) and flow
to Schedule 1/2/3 or the capital path through `taxora.calculator_flow_2026`; capital leaf forms use
the provisional 2026 Form 4797 (2025 layout) and mark `f4797`.

Order (each step feeds the next, as the 2025 forms and instructions route them):
1. Forms 6252 and 4797 (capital_leaves_1040) -> Schedule D lines 4 and 11, Schedule 1 line 4;
   Schedule D (schedule_d_1040) -> Form 1040 line 7a and lines 15, 16, 18, 19.
2. Form 8889 for each HSA -> Schedule 1 lines 8f and 13, Schedule 2 lines 17c and 17d (13c and 13d
   on the 2026 form).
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
    Income Worksheet for line 18a -> lines 19 and 28.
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
refused rather than guessed: Schedule 1 line 8a NOL deduction (enter the reviewed amount, or use
chain's nol route), Form 4952 investment interest election, Form 8615 / 8814 child's tax, Schedule J,
Form 2555, and the AMT foreign tax credit (Form 6251 line 8); Form 4972 now flows to Schedule 2
line 7 through the 2026 calculator path. Calculation only.
"""
from taxora.diagnostics import DiagnosticError
from taxora.individual_payroll import WorkpaperError, cents, usd
from taxora import unsupported_forms
from taxora import provisional_2026 as provisional
from taxora.capital_leaves_1040 import capital_leaves
from taxora.form6252 import form6252 as form6252_calculator
from taxora.calculator_flow_2026 import (
    CALCULATOR_NAMES, CalculatorFlowError, build_2026_capital_leaves, resolve_2026_calculators,
)
from taxora.schedule_d_1040 import schedule_d
from taxora.schedule_3a_2026 import schedule_3a_2026
from taxora.schedule_d_2026 import SCHEDULE_D_2026_REFUSAL, schedule_d_2026
from taxora.form8889 import form8889, form8889_2026
from taxora.schedule1_1040 import schedule1 as schedule1_figure
from taxora.schedule_fe_2024 import ScheduleFE2024Error, apply_2024_schedule_fe
from taxora.individual_schedules_2_3 import (
    schedule2 as schedule2_total, schedule3 as schedule3_total,
    S2_COMPUTED_2026, S3_COMPUTED_2026,
)
from taxora.individual_regular_tax import ordinary_tax, preferential_tax, qbi_workpaper
from taxora.schedule_d_tax_worksheet import schedule_d_tax
from taxora.form8995a import form8995a
from taxora import deductions_2026
from taxora.amt_6251 import amt_2025, amt_2024, amt_2026
from taxora.form8863 import form8863
from taxora.eic_2024 import ATTESTATIONS as EIC_2024_ATTESTATIONS, earned_income_credit as eic_2024_credit
from taxora.eic_2026 import earned_income_credit as eic_2026_credit
from taxora.schedule_eic_2025 import eic_with_schedule
from taxora.schedule_eic_2026 import eic_with_schedule as eic_with_schedule_2026
from taxora.schedule8812_limits import (credit_limit_worksheet_a, credit_limit_worksheet_b,
                                        dependent_counts, earned_income_worksheet, lines_1_to_11,
                                        schedule8812, LIMIT_A_LINES, LIMIT_B_LINES)
from taxora.form1040_chain import chain


class FromDataError(DiagnosticError):
    default_form = 'Form 1040'
    default_fix = 'Correct the schedule, line or input named in the message, then recalculate.'
    pass


ENTERED = ("1z", "2b", "3a", "3b", "4b", "5b", "6b", "12e", "13b", "25d", "26", "30")
OPTIONAL = ("7a",)
FIGURED = ("8", "9", "10", "11a", "13a", "14", "15", "16", "17", "18", "19", "20", "21", "22", "23", "24",
           "27a", "28", "29", "31", "32", "33", "34", "37")
OVERRIDABLE = ("13a", "16", "19", "27a", "28", "29")
# 2026 Schedule 2 and 3 inputs the data path takes as reviewed leaf amounts from built 2026
# calculators or directly from the printed 2026 form faces. Everything else printed on the
# final 2026 forms is refused below with its reason. Computed lines (totals, AMT, Schedule SE,
# Form 8889, Form 8863) are never accepted as inputs.
# Owner direction 2026-12-25: lines that only need the missing final 2026 Form 1040 instructions use
# the 2025 instructions as a provisional placeholder and are marked provisional_2026.
S2_PROVISIONAL_INPUT_2026 = ("1y", "7", "8", "13a", "13b", "13g", "13h", "13i", "13j", "13k", "13l",
                             "13m", "13n", "13o", "13z")
S3_PROVISIONAL_INPUT_2026 = ("6z", "13b", "13z")
S2_INPUT_2026 = ("1a", "4", "5", "6", "11", "13c", "13d", "16a", "16b", "17b", "17c", "18") + S2_PROVISIONAL_INPUT_2026
S3_INPUT_2026 = ("2", "3", "4", "5a", "6a", "6b", "6c", "6g", "6h", "9", "10", "11") + S3_PROVISIONAL_INPUT_2026
S2_WHY_2026 = {
    "1b": "Form 8936 and Schedule A (Form 8936) for 2026 are not built.",
    "1c": "Form 8936 and Schedule A (Form 8936) for 2026 are not built.",
    "1d": "Form 4255 for 2026 is not built.",
    "1e": "Form 4255 for 2026 is not built.",
    "1f": "Form 4255 for 2026 is not built.",
    "1y": "line 1y needs the final 2026 Form 1040 instructions, which are not posted.",
    "7": "line 7 needs the final 2026 Form 1040 instructions.",
    "8": "line 8 needs the final 2026 Form 1040 instructions.",
    "9": "Form 8611 for 2026 is not built.",
    "10": "Form 4255 for 2026 is not built.",
    "12": "Form 965-A for 2026 is not built.",
    "13a": "line 13a (recapture of other credits) needs the final 2026 Form 1040 instructions.",
    "13b": "line 13b needs the final 2026 Form 1040 instructions.",
    "13e": "Form 8853 for 2026 is not built.",
    "13f": "Form 8853 for 2026 is not built.",
    "13g": "line 13g needs the final 2026 Form 1040 instructions.",
    "13h": "line 13h needs the final 2026 Form 1040 instructions.",
    "13i": "line 13i needs the final 2026 Form 1040 instructions.",
    "13j": "line 13j needs the final 2026 Form 1040 instructions.",
    "13k": "line 13k needs the final 2026 Form 1040 instructions.",
    "13l": "line 13l needs the final 2026 Form 1040 instructions.",
    "13m": "line 13m needs the final 2026 Form 1040 instructions.",
    "13n": "line 13n needs the final 2026 Form 1040 instructions.",
    "13o": "line 13o needs the final 2026 Form 1040 instructions.",
    "13z": "line 13z needs the final 2026 Form 1040 instructions.",
    "17a": "Schedule H (Form 1040) for 2026 is not built.",
    "19a": "Form 8621 for 2026 is not built.",
    "19b": "Form 8621 for 2026 is not built.",
}
S3_WHY_2026 = {
    "1": "Form 1116 for 2026 is not built.",
    "5b": "reserved for future use on the 2026 form.",
    "6d": "Schedule R (Form 1040) for 2026 is not built.",
    "6e": "reserved for future use on the 2026 form.",
    "6f": "Form 8936 for 2026 is not built.",
    "6i": "Form 8834 is not built in this package.",
    "6j": "Form 8911 for 2026 is not built.",
    "6k": "Form 8912 is not built in this package.",
    "6l": "Form 8978 for 2026 is not built.",
    "6m": "Form 8936 for 2026 is not built.",
    "6z": "line 6z needs the final 2026 Form 1040 instructions.",
    "12": "Form 4136 for 2026 is not built.",
    "13a": "Form 2439 is not built in this package.",
    "13b": "line 13b needs the final 2026 Form 1040 instructions.",
    "13c": "Form 3800 Part III for 2026 is not built.",
    "13d": "Form 965-A for 2026 is not built.",
    "13e": "Form 1062 for 2026 is not built.",
    "13z": "line 13z needs the final 2026 Form 1040 instructions.",
}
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


def _check_2026_schedule_input(schedule, given, allowed, totals, why):
    for key in sorted(given):
        if key in allowed:
            continue
        if key in totals:
            raise FromDataError(f"Schedule {schedule} line {key} is a total figured here; leave it out.")
        if key in why:
            raise FromDataError(f"Schedule {schedule} line {key} for 2026 is not built: {why[key]}")
        raise FromDataError(f"Unknown Schedule {schedule} line {key!r} for 2026.")


def form1040_from_data(*, filing_status, lines, itemized, schedule_a_line7=None, schedule_a=None, schedule1=None,
                       schedule2=None, schedule3=None, capital=None, hsa=(), qbi=None, amt=None,
                       education=None, child_credits=None, eic=None, overrides=None, schedule_c=None,
                       schedule_se=None, schedule3a=None, tax_year=2025, nonitemizer_gifts=None, prior_capital=None,
                       schedule_e_inputs=None, calculators=None, schedule_b=None, schedule_e=None, schedule_f=None,
                       form461=None, form4835=None, form8829=None, form5329=None, form4137=None, form8919=None,
                       form8959=None, form2441=None, form8880=None, form5695=None, form8801=None, form8839=None,
                       form8941=None, form8396=None, form8859=None, form4952=None, form4972=None, form6781=None,
                       form8582=None, form8606=None, form6252=None, form4684_b=None, form8824=None,
                       form8962=None, form3800=None):
    _need(filing_status in ("single", "mfj", "mfs", "hoh", "qss"), "Unsupported filing status.")
    provisional_used = set()
    _need(type(itemized) is bool, "Say whether the return itemizes (itemized True or False).")
    _need(type(tax_year) is int and tax_year in (2024, 2025, 2026), "Tax year must be 2024, 2025 or 2026.")
    _need(schedule3a is None or tax_year == 2026, "Schedule 3-A is a 2026 schedule; leave schedule3a out.")
    named_calculators = {
        "schedule_b": schedule_b, "schedule_e": schedule_e, "schedule_f": schedule_f, "form461": form461,
        "form4835": form4835, "form8829": form8829, "form5329": form5329, "form4137": form4137,
        "form8919": form8919, "form8959": form8959, "form2441": form2441, "form8880": form8880,
        "form5695": form5695, "form8801": form8801, "form8839": form8839, "form8941": form8941,
        "form8396": form8396, "form8859": form8859, "form4952": form4952, "form4972": form4972,
        "form6781": form6781, "form8582": form8582, "form8606": form8606, "form6252": form6252,
        "form4684_b": form4684_b, "form8824": form8824,
        "form8962": form8962, "form3800": form3800,
    }
    calc_results = {name: value for name, value in named_calculators.items() if value is not None}
    if tax_year == 2026:
        if calculators is not None:
            _need(type(calculators) is dict, "calculators must be a mapping of calculator name to result.")
            unknown = sorted(set(calculators) - set(CALCULATOR_NAMES))
            _need(not unknown, f"Unknown 2026 calculator(s) in calculators: {unknown}.")
            both = sorted(set(calculators) & set(calc_results))
            _need(not both, f"Give {both} once: as a named argument or in calculators, not both.")
            calc_results.update(calculators)
    elif tax_year == 2024:
        others = sorted(name for name in calc_results if name not in ("schedule_e", "schedule_f"))
        _need(calculators is None and not others,
              "Only schedule_e and schedule_f calculator results can be used with tax_year=2024; "
              "remove the other calculator results.")
    else:
        _need(calculators is None and not calc_results,
              "The 2026 calculator results can only be used with tax_year=2026.")
    calc_plan = None
    calculator_notes = []
    sched_total, sched_line7 = None, None
    if schedule_a is not None:
        _need(tax_year in (2024, 2025, 2026), f"The {tax_year} Schedule A workpaper is not built; for {tax_year} pass reviewed "
              "line 7 and line 12e amounts (itemized=True with schedule_a_line7).")
        if tax_year == 2026:
            provisional_used.add("f1040sa")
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
    activity_result = None
    if schedule_e_inputs is not None:
        from .activity_review import build as build_activities
        activity_result = build_activities(schedule_e_inputs, filing_status, tax_year)
        lines = dict(lines)
        for line, amount in activity_result["portfolio"].items():
            _need(line not in lines or _c(lines[line]) == _c(amount),
                  f"Reconcile Form 1040 line {line} to K-1 plus nonlinked income.")
            lines[line] = amount
    figured_here = sorted(set(lines or {}) & set(FIGURED))
    _need(not figured_here, f"Form 1040 lines {figured_here} are figured here; to replace lines 13a, 16, 19, "
          "27a, 28 or 29 with an amount of your own, use overrides.")
    entered = _keys("lines", lines, ENTERED + OPTIONAL)
    required = ENTERED if sched_total is None else tuple(k for k in ENTERED if k != "12e")
    missing = [k for k in required if k not in entered]
    _need(not missing, f"Form 1040 lines {missing} are required; enter zero explicitly.")
    control_12e = entered.get("12e")
    if sched_total is not None:
        if tax_year != 2026 and "12e" in entered:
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

    qdiv = _c(entered["3a"])
    _need(qdiv <= _c(entered["3b"]), "Qualified dividends (line 3a) can't be more than line 3b.")

    # 1. Capital gains: Forms 6252 and 4797, Schedule D, line 7a.
    s1in = _keys("schedule1", schedule1, ("part1", "part2", "options"))
    part1 = dict(s1in.get("part1") or {})
    if activity_result is not None:
        _need("5" not in part1, "Schedule E supplies Schedule 1 line 5. Remove the manual amount.")
        part1["5"] = activity_result["summary"]["line41"]
        trace["schedule_e"] = activity_result
    if tax_year == 2024 and calc_results:
        try:
            notes = apply_2024_schedule_fe(part1, trace, schedule_f=calc_results.get("schedule_f"),
                                           schedule_e=calc_results.get("schedule_e"))
        except ScheduleFE2024Error as exc:
            raise FromDataError(str(exc)) from None
        if notes:
            trace["schedule_fe_notes"] = notes
    part2 = dict(s1in.get("part2") or {})
    s1_options = dict(s1in.get("options") or {})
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
    if tax_year == 2026:
        try:
            calc_plan = resolve_2026_calculators(results=calc_results, entered=entered, itemized=itemized,
                                                  schedule_a=schedule_a, schedule_c=schedule_c)
        except CalculatorFlowError as exc:
            raise FromDataError(str(exc)) from None
        for part, target in (("part1", part1), ("part2", part2)):
            for line, value in calc_plan["schedule1"][part].items():
                source = calc_plan["sources"][("schedule1", line)]
                _need(line not in target, f"Schedule 1 line {line} comes from {source} or is already entered; give it once.")
                target[line] = value
        if calc_plan["line4b"] is not None:
            entered["4b"] = f"{calc_plan['line4b']:.2f}"
            calc_plan["trace"]["form8606_line4b_set"] = True
        trace.update(calc_plan["trace"])
        provisional_used.update(calc_plan["provisional"])
        calculator_notes.extend(calc_plan["notes"])
        cap_extra = calc_plan["capital"]
        if (any(key in cap_extra for key in ("form6252", "form4684_b", "form8824"))
                or cap_extra["line4_add"] or cap_extra["line11_add"]):
            if capital is None:
                capital = {"schedule_d": {}}
            else:
                _need(type(capital) is dict, "capital must be a mapping.")
                capital = dict(capital)
            for key in ("form6252", "form4684_b", "form8824"):
                if key in cap_extra:
                    _need(key not in capital,
                          f"{key} is given both as a 2026 calculator and in capital; give it once.")
                    capital[key] = cap_extra[key]
            add4 = int((cap_extra["line4_add"] * 100).to_integral_value())
            add11 = int((cap_extra["line11_add"] * 100).to_integral_value())
            if add4 or add11:
                old4 = _c(capital.get("line4_other", "0"), True)
                old11 = _c(capital.get("line11_other", "0"), True)
                capital["line4_other"] = usd(old4 + add4)
                capital["line11_other"] = usd(old11 + add11)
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
        # Both spouses' schedules added together can round up a cent more than one would.
        _need(0 <= se_deduct - (se_tax + 1) // 2 <= (1 if schedule_se.get("people") == 2 else 0),
              "schedule_se line 13 must be one-half of line 12 (Schedule SE line 13); "
              "rebuild the Schedule SE result.")
        _need("15" not in part2 and "se_line13" not in s1_options,
              "Schedule 1 line 15 comes from Schedule SE; don't enter se_line13 or line 15 too.")
        s1_options["se_line13"] = se_lines["13"]
        trace["schedule_se"] = schedule_se
    sd = None
    leaves = None
    schedule_a_line16 = 0
    if prior_capital is not None:
        from taxora.capital_loss_carryover import from_return
        _need(tax_year in (2025, 2026) and type(prior_capital) is dict and
              set(prior_capital) == {"same_filer", "ordinary_loss", "inputs"} and
              prior_capital["same_filer"] is True and prior_capital["ordinary_loss"] is True,
              "Confirm same filer and ordinary loss. Exclude split ownership and canceled debt adjustments.")
        old = prior_capital["inputs"]
        _need(type(old) is dict and old.get("tax_year") == tax_year - 1 and
              old.get("filing_status") == filing_status and "prior_capital" not in old,
              "Use one prior return with matching filing status.")
        worksheet = from_return(form1040_from_data(**old), filing_status, tax_year)
        _need(capital is None or type(capital) is dict, "Expected current capital workpapers.")
        capital = dict(capital or {})
        current = capital.get("schedule_d", {})
        _need(type(current) is dict and not {"carryover", "prior_year"}.intersection(current),
              "Do not combine manual and calculated carryovers.")
        capital["schedule_d"] = dict(current, carryover=worksheet["carryover"])
        trace["capital_loss_carryover"] = worksheet
    if capital is not None and tax_year == 2026:
        # 2026 Schedule D: lines 1a-16, 20 and 21 from taxora.schedule_d_2026 (reviewed Form 8949 totals). Net capital
        # gain (smaller of lines 15 and 16) goes to the 2026 Qualified Dividends and Capital Gain Tax Worksheet.
        cap = _keys("capital", capital, ("schedule_d", "form4797_part1", "form6252", "form4797_inputs", "form8824",
                                         "form4684_b", "line4_other", "line11_other"))
        want_leaves = (any(cap.get(k) for k in ("form4797_part1", "form6252", "form4797_inputs", "form8824"))
                       or cap.get("form4684_b") is not None)
        if "schedule_d" not in cap:
            _need(want_leaves, "capital needs schedule_d (the Schedule D entries).")
            cap["schedule_d"] = {}
        _need("7a" not in entered, "Line 7a comes from Schedule D; don't enter it too.")
        sd_raw = cap["schedule_d"]
        _need(type(sd_raw) is dict, "capital.schedule_d must be a mapping.")
        unpinned = sorted(set(sd_raw) & {"rows", "prior_year", "rate_28", "section_1250"})
        if unpinned:
            raise FromDataError(f"{unpinned} for 2026 are not built. " + SCHEDULE_D_2026_REFUSAL)
        sd_in = _keys("capital.schedule_d", sd_raw,
                      ("line1a", "line1b", "line2", "line3", "line4", "line5", "line8a", "line8b", "line9",
                       "line10", "line11", "line12", "line13", "carryover", "part3"))
        for line in ("line4", "line11"):
            _need(line not in sd_in or line+"_other" not in cap,
                  f"Enter Schedule D {line} once. Two sources would overwrite each other.")
            if line in sd_in:
                cap[line + "_other"] = sd_in.pop(line)      # both paths below rebuild the line from here
        if want_leaves:
            _need(cap.get("form6252") is None or type(cap.get("form6252")) in (list, tuple),
                  "capital.form6252 must be a list of 2026 Form 6252 results.")
            for row in cap.get("form6252") or ():
                if not (type(row) is dict and row.get("tax_year") == 2026 and type(row.get("route")) is dict):
                    raise FromDataError("form6252 for 2026 are not built from raw keyword dicts; pass results of "
                                        "taxora.form6252.form6252(... tax_year=2026).")
            _need(cap.get("form8824") is None or type(cap.get("form8824")) in (list, tuple),
                  "capital.form8824 must be a list of 2026 Form 8824 Part III results.")
            for row in cap.get("form8824") or ():
                if not (type(row) is dict and row.get("tax_year") == 2026
                        and "to_form_4797_line_17" in row
                        and ("to_form_4797_section_1231" in row or "to_schedule_d" in row)):
                    raise FromDataError("capital.form8824 must contain 2026 Form 8824 results with the 2026 "
                                        "routing keys; build them with tax_year=2026.")
            if cap.get("form4684_b") is not None:
                casualty = cap["form4684_b"]
                _need(type(casualty) is dict and casualty.get("tax_year") == 2026
                      and all(k in casualty for k in ("to_form_4797_line_15", "to_form_4797_line_3",
                                                      "to_schedule_a_line_17d")),
                      "capital.form4684_b must be a 2026 Form 4684 Section B Part II result with the 2026 "
                      "routing keys; build it with tax_year=2026.")
            try:
                leaves = build_2026_capital_leaves(cap)
            except (CalculatorFlowError, WorkpaperError) as exc:
                raise FromDataError(str(exc)) from None
            if leaves["form4797"] is not None:
                _need("4" not in part1, "Schedule 1 line 4 comes from Form 4797 line 18b; don't enter it too.")
                part1["4"] = leaves["schedule1_line4"]
                trace["form4797"] = leaves["form4797"]
                provisional_used.update(leaves["provisional"])
            if leaves["form6252"]:
                trace["form6252"] = leaves["form6252"]
            if leaves["form4684_b"] is not None:
                trace["form4684_b"] = leaves["form4684_b"]
                trace["schedule_a_line17d"] = f"{leaves['schedule_a_line17d']:.2f}"
                trace["schedule_a_line16"] = trace["schedule_a_line17d"]
            if leaves["form8824"]:
                trace["form8824"] = leaves["form8824"]
            calculator_notes.extend(leaves["notes"])
            line4, line11 = leaves["schedule_d"]["line4"], leaves["schedule_d"]["line11"]
            schedule_a_line17d = leaves["schedule_a_line17d"]
            sd_in["line4"], sd_in["line11"] = line4, line11
            if sched_total is not None and leaves["form4684_b"] is not None and schedule_a_line17d:
                sc17d = (schedule_a.get("line_candidates") or {}).get("17d")
                _need(sc17d is not None
                      and _c(sc17d) == int((schedule_a_line17d * 100).to_integral_value()),
                      "Schedule A line 17d casualty loss must equal the Form 4684 Section B line 17d amount; "
                      "build schedule_a with that casualty loss.")
        else:
            line4, line11 = cap.get("line4_other", "0"), cap.get("line11_other", "0")
            sd_in["line4"], sd_in["line11"] = line4, line11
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
                                         "form4684_b", "line4_other", "line11_other", "schedule_d"))
        _need("7a" not in entered, "Line 7a comes from Schedule D; don't enter it too.")
        _need("schedule_d" in cap, "capital needs schedule_d (the Schedule D entries).")
        _need(cap.get("form8824") is None or type(cap.get("form8824")) in (list, tuple),
              "capital.form8824 must be a list of Form 8824 Part III results.")
        _need(cap.get("form4684_b") is None or type(cap.get("form4684_b")) is dict,
              "capital.form4684_b must be a Form 4684 Section B Part II result.")
        sd_in = _keys("capital.schedule_d", cap["schedule_d"],
                      ("rows", "line1a", "line5", "line8a", "line12", "line13", "carryover", "prior_year",
                       "rate_28", "section_1250"))
        for name, results in (("form8824", cap.get("form8824") or ()),
                              ("form4684_b", [cap["form4684_b"]] if cap.get("form4684_b") is not None else [])):
            _need(all(type(r) is dict and r.get("tax_year", 2025) == tax_year for r in results),
                  f"capital.{name} must be {tax_year} results; build them with tax_year={tax_year}.")
        want_leaves = (any(cap.get(k) for k in ("form4797_part1", "form6252", "form4797_inputs", "form8824"))
                       or cap.get("form4684_b") is not None)
        if want_leaves:
            sales = [form6252_calculator(**k) for k in (cap.get("form6252") or ())]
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
        line7a = _c(entered.get("7a", "0"), True)
        _need(line7a >= 0, "A capital loss on line 7a needs Schedule D; give capital.")
        sd15 = sd16 = sd18 = sd19 = 0
        netcg = line7a                      # capital gain distributions reported without Schedule D

    # 2. Form 8889 for each HSA beneficiary.
    hsa = list(hsa or ())
    hsa_keys = ("13c", "13d") if tax_year == 2026 else ("17c", "17d")
    s2_8889 = {hsa_keys[0]: 0, hsa_keys[1]: 0}
    if hsa:
        for k in ("8f", "13"):
            _need(k not in (part1 if k == "8f" else part2), f"Schedule 1 line {k} comes from Form 8889; "
                  "don't enter it too.")
        s1_8f = s1_13 = 0
        _need(all(type(h) is dict and "tax_year" not in h for h in hsa), "Each hsa entry is a mapping; the "
              "return supplies the tax year.")
        figured = [form8889_2026(**h) if tax_year == 2026 else form8889(**h, tax_year=tax_year) for h in hsa]
        for f in figured:
            s1_8f += _c(f["schedule1"]["8f"])
            s1_13 += _c(f["schedule1"]["13"])
            s2_8889[hsa_keys[0]] += _c(f["schedule2"][hsa_keys[0]])
            s2_8889[hsa_keys[1]] += _c(f["schedule2"][hsa_keys[1]])
        part1["8f"], part2["13"] = usd(s1_8f), usd(s1_13)
        trace["form8889"] = figured

    # 3. Schedule 1 and AGI.
    other = sum(_c(entered[k], k == "7a") for k in ("1z", "2b", "3b", "4b", "5b", "6b")) + line7a
    s1 = schedule1_figure(filing_status, part1, part2, form1040_other_income=usd(other), year=form_year,
                          **s1_options)
    agi = other + _c(s1["lines"]["10"], True) - _c(s1["lines"]["26"])
    trace["schedule1"] = s1

    # 4. QBI deduction, line 13a.
    l12e, l13b = _c(entered["12e"]), _c(entered["13b"])
    if tax_year == 2026 and schedule_a is not None:
        _need(schedule_a.get("filing_status", filing_status) == filing_status,
              "Schedule A filing status differs from the return.")
        if "agi" in schedule_a:
            _need(_c(schedule_a["agi"], True) == agi, "Recompute Schedule A with the current AGI.")
        if "before_section_68" in schedule_a:
            _need(_c(schedule_a["before_section_68"]) == l12e, "Schedule A subtotal mismatch.")
            _need(all(k in sc for k in ("4","7","10","15","16","17z")) and
                  sum(_c(sc[k]) for k in ("4","7","10","15","16","17z")) == l12e,
                  "Reconcile 2026 Schedule A deduction components before transferring.")
    l12f = 0
    if nonitemizer_gifts is not None:
        _need(tax_year == 2026, "Non-itemizer gifts require tax year 2026.")
        trace["nonitemizer"] = deductions_2026.nonitemizer(nonitemizer_gifts, filing_status, agi, itemized)
        l12f = _c(trace["nonitemizer"]["12f"])
    before = max(0, agi - l12e - l12f - l13b)
    line13a = 0
    if qbi is not None:
        q = _keys("qbi", qbi, ("trades", "reit_ptp", "reit_ptp_loss_carryforward", "qbi_loss_carryforward",
                              "qbi_loss_carryforward_active", "dpad"))
        active_loss = q.get("qbi_loss_carryforward_active")
        _need(active_loss is None or tax_year == 2026, "qbi_loss_carryforward_active applies to 2026 only.")
        active_loss = None if active_loss is None else _c(active_loss)
        trades = list(q.get("trades") or ())
        _need(trades or _c(q.get("reit_ptp", "0"), True), "qbi needs trades or REIT/PTP income.")
        _need(all(type(t) is dict and "qbi" in t for t in trades), "Each trade must supply QBI.")
        _need(all(type(t.get("sstb", False)) is bool for t in trades), "SSTB classification must be boolean.")
        coop = _c(q.get("dpad", "0")) > 0 or any(
            _c(t.get("patron_qbi", "0")) or _c(t.get("patron_w2", "0")) for t in trades)
        _need(not any(_c(t.get("patron", "0")) for t in trades), "Use patron_qbi and patron_w2.")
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
                              _c(q.get("reit_ptp_loss_carryforward", "0")), filing_status, True, year=tax_year,
                              active=deductions_2026.active_income(trades, [_c(t["qbi"], True) for t in trades],
                                                                   _c(q.get("qbi_loss_carryforward", "0")), active_loss)
                              if tax_year == 2026 else None)
            line13a = _c(w["deduction"])
            trace["qbi"] = dict(w, form="8995")
        else:
            _need(tax_year in (2024, 2025, 2026), f"Form 8995-A for {tax_year} is not built; only the simplified Form 8995 path "
                  "(taxable income at or under the year's Form 8995 threshold and no cooperative amounts) is supported.")
            if tax_year == 2026:
                provisional_used.add("f8995a")
            _need(trades or _c(q.get("reit_ptp", "0"), True), "Form 8995-A needs at least one trade or business, or REIT dividends.")
            w = form8995a(trades=trades, taxable_income=usd(before), filing_status=filing_status,
                          reit_ptp=q.get("reit_ptp", "0"),
                          reit_ptp_carryforward=usd(-_c(q.get("reit_ptp_loss_carryforward", "0"))),
                          net_capital_gain_and_qualified_dividends=usd(qdiv + netcg),
                          dpad=q.get("dpad", "0"), qbi_loss_carryforward=q.get("qbi_loss_carryforward", "0"),
                          tax_year=tax_year, qbi_loss_carryforward_active=active_loss)
            line13a = _c(w["lines"]["41" if tax_year == 2026 else "39"])
            trace["qbi"] = dict(w, form="8995-A")
    line13a = override("13a", line13a)
    if tax_year == 2026 and itemized:
        limits = deductions_2026.itemized_limit(filing_status, agi, l12e, l13b, line13a)
        if _c(limits["base"]):
            _need(schedule_a is not None and "before_section_68" in schedule_a,
                  "Provide the 2026 Schedule A subtotal before the section 68 limitation.")
        trace["section_68"] = limits
        l12e = _c(limits["18"])
        if control_12e is not None:
            _need(_c(control_12e) == l12e, "Line 12e differs from Schedule A after section 68.")
        entered["12e"] = usd(l12e)
        if schedule_a is not None:
            schedule_a = dict(schedule_a, line_candidates={**sc, "18":usd(l12e)},
                              return_line_candidate_if_itemized=usd(l12e), needs_return_limit=False)
    line14 = l12e + l12f + line13a + l13b
    line15 = max(0, agi - line14)

    # 5. Regular tax, line 16.
    sdtw = None
    if sd18 or sd19:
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
    trace["line16_method"] = method
    line16 = override("16", tax16)

    # 6. Form 6251.
    _need(schedule2 is None or type(schedule2) is dict, "schedule2 must be a mapping of line to amount.")
    _need(schedule3 is None or type(schedule3) is dict, "schedule3 must be a mapping of line to amount.")
    s2_in = dict(schedule2 or {})
    s3_in = dict(schedule3 or {})
    _need(all(type(k) is str for k in s2_in), "schedule2 line names must be text.")
    _need(all(type(k) is str for k in s3_in), "schedule3 line names must be text.")
    _need("2" not in s2_in, "Schedule 2 line 2 is the AMT figured here; don't enter it.")
    if tax_year == 2026:
        _check_2026_schedule_input("2", s2_in, S2_INPUT_2026, S2_COMPUTED_2026, S2_WHY_2026)
        # Section 904(j): up to $300 ($600 joint) of foreign tax needs no Form 1116. The caller confirms the other conditions.
        small = "1" in s3_in and _c(s3_in["1"]) <= (60000 if filing_status == "mfj" else 30000)
        _check_2026_schedule_input("3", s3_in, S3_INPUT_2026 + (("1",) if small else ()), S3_COMPUTED_2026, S3_WHY_2026)
        if calc_plan is not None:
            for schedule, target, incoming in (("2", s2_in, calc_plan["schedule2"]),
                                               ("3", s3_in, calc_plan["schedule3"])):
                for line, value in incoming.items():
                    source = calc_plan["sources"][("schedule" + schedule, line)]
                    _need(line not in target,
                          f"Schedule {schedule} line {line} comes from {source}; don't enter it too.")
                    target[line] = value
        if any(k in s2_in for k in S2_PROVISIONAL_INPUT_2026) or any(k in s3_in for k in S3_PROVISIONAL_INPUT_2026):
            provisional_used.add("i1040gi")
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
        l5 = (trace["qdcgt"].get("line_candidates") or {}).get("5", usd(line15))
        return {"line13": usd(qdiv + netcg), "line14": "0.00", "line20": l5, "line27": l5}

    amt_line11 = 0
    if tax_year == 2024:
        a = _keys("amt", amt, ("taxes_line2a", "other_adjustments", "part3_inputs"))
        part3 = a.get("part3_inputs") if a.get("part3_inputs") is not None else derive_part3()
        s2_1z = sum(_c(s2_in.get(k, "0")) for k in ("1a", "1b", "1c", "1d", "1e", "1f", "1y"))
        line10_6251 = max(0, line16 + s2_1z - _c(s3_in.get("1", "0")))
        salt = sched_line7 if itemized else entered["12e"]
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
        a = _keys("amt", amt, ("schedule1a_line37", "refund_in_line_8z", "other_adjustments", "part3_inputs"))
    elif tax_year == 2026:
        a = _keys("amt", amt, ("schedule1a_line43", "refund_in_line_8z", "other_adjustments", "part3_inputs"))
    if a is not None:
        part3 = a.get("part3_inputs") if a.get("part3_inputs") is not None else derive_part3()
    if tax_year == 2025:
        # Form 6251 line 1a adds back the senior deduction, which is part of the total entered as "13b".
        _need(not l13b or "schedule1a_line37" in a, "Line 13b (Schedule 1-A total) has an amount; give "
              "amt['schedule1a_line37'] (the senior deduction on Schedule 1-A line 37, or zero).")
        s2_1z = sum(_c(s2_in.get(k, "0")) for k in ("1a", "1b", "1c", "1d", "1e", "1f", "1y"))
        line10_6251 = max(0, line16 + s2_1z - _c(s3_in.get("1", "0")))
        salt = sched_line7 if itemized else entered["12e"]
        salt_text = salt if type(salt) is str else usd(salt)
        refund = usd(_c(part1.get("1", "0")) + _c(a.get("refund_in_line_8z", "0")))
        figured_amt = amt_2025(filing_status=filing_status, agi=usd(agi), line14=usd(line14),
                               sch1a37=a.get("schedule1a_line37", "0"), salt_addback=salt_text, refund=refund,
                               nol=s1["lines"].get("8a", "0.00"), regular_tax=usd(line10_6251),
                               other_adjustments=a.get("other_adjustments") or {}, net_capital_gain=usd(netcg),
                               qualified_dividends=usd(qdiv), part3_inputs=part3)
        amt_line11 = _c(figured_amt["line11"])
        _need(not (amt_line11 and _c(s3_in.get("1", "0"))),
              "This return owes AMT and claims a foreign tax credit; the AMT foreign tax credit (Form 6251 "
              "line 8) is not built. Figure Form 6251 by hand.")
        trace["form6251"] = figured_amt
    if tax_year == 2026:
        # Schedule 1-A 2026 line 43 (senior deduction) is added back on Form 6251 line 1a. It is part of the
        # line 44 total entered as "13b", so it must be stated whenever 13b has an amount.
        _need(not l13b or "schedule1a_line43" in a, "Line 13b (Schedule 1-A total) has an amount; give "
              "amt['schedule1a_line43'] (the senior deduction on Schedule 1-A line 43, or zero).")
        line43 = _c(a.get("schedule1a_line43", "0"))
        _need(0 <= line43 <= min(l13b, 1_200_000),
              "amt['schedule1a_line43'] can't exceed the Schedule 1-A total or $12,000.")
        line10_6251 = max(0, line16 - _c(s3_in.get("1", "0")))  # Schedule 2 line 1z is refused for 2026.
        salt = sched_line7 if itemized else entered["12e"]
        salt_text = salt if type(salt) is str else usd(salt)
        refund = usd(_c(part1.get("1", "0")) + _c(a.get("refund_in_line_8z", "0")))
        figured_amt = amt_2026(filing_status=filing_status, agi=usd(agi), line14=usd(line14),
                               sch1a43=usd(line43), salt_addback=salt_text, refund=refund,
                               nol=s1["lines"].get("8a", "0.00"), regular_tax=usd(line10_6251),
                               other_adjustments=a.get("other_adjustments") or {}, net_capital_gain=usd(netcg),
                               qualified_dividends=usd(qdiv), part3_inputs=part3)
        amt_line11 = _c(figured_amt["line11"])
        _need(not (amt_line11 and _c(s3_in.get("1", "0"))),
              "This return owes AMT and claims a foreign tax credit; the AMT foreign tax credit (Form 6251 "
              "line 8) is not built. Figure Form 6251 by hand.")
        trace["form6251"] = figured_amt

    # 7. Schedule 2. 2026 uses the final 2026 Schedule 2 layout (line 3 to Form 1040 line 17;
    # line 21 to Form 1040 line 23). Forms 8889 and 8863 are figured here; other 2026 leaves
    # accepted by S2_INPUT_2026 come from built 2026 calculators or the printed form face.
    for k in hsa_keys:
        _need(not (hsa and k in s2_in), f"Schedule 2 line {k} comes from Form 8889; don't enter it too.")
    s2_leaves = dict(s2_in, **{"2": usd(amt_line11)})
    if hsa:
        s2_leaves.update({k: usd(v) for k, v in s2_8889.items()})
    s2 = schedule2_total(s2_leaves, year=2026 if tax_year == 2026 else form_year)
    line17 = _c(s2["3"])
    line18 = line16 + line17

    # 8. Form 8863.
    s3_leaves = dict(s3_in)
    line29 = 0
    if education is not None:
        e = _keys("education", education, ("students", "no_refundable_aoc"))
        _need("3" not in s3_in, "Schedule 3 line 3 comes from Form 8863; don't enter it too.")
        prio = sum(_c(s3_in.get(k, "0")) for k in ("1", "2", "6d", "6l"))
        f8863 = form8863(filing_status, magi=usd(agi), students=e["students"], form1040_line18=usd(line18),
                         schedule3_priority=usd(prio), no_refundable_aoc=e.get("no_refundable_aoc", False),
                         tax_year=tax_year)
        s3_leaves["3"] = f8863["line_candidates"]["schedule3.3"]
        line29 = _c(f8863["line_candidates"]["1040.29"])
        trace["form8863"] = f8863
    line29 = override("29", line29)

    # 9. EIC.
    eic_result, line27a = None, 0
    if eic is not None:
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
                                    "no_disallowance_requiring_8862", "worksheet"))
            eic_result = eic_with_schedule(filing_status=filing_status, agi=usd(agi), **ei)
        line27a = _c(eic_result["credit"])
        trace["eic"] = eic_result
        if tax_year == 2025 and line27a != 0:
            trace["unverified_forms"] = [unsupported_forms.warning("8867", "Schedule EIC / line 27a")]
    line27a = override("27a", line27a)

    # 10. Schedule 8812.
    s3_check = schedule3_total(s3_leaves, year=2026 if tax_year == 2026 else form_year)
    if tax_year == 2026:
        # The 2026 Schedule 8812 Part II-B line 22 and Credit Limit Worksheet B line 8 add
        # Schedule 2 line 16c and line 17c (f1040s8--2026.pdf page 2); the shared helper
        # names those inputs by their 2025 Schedule 2 lines 5, 6 and 13.
        s2_8812 = {"5": s2.get("16c", "0.00"), "6": "0.00", "13": s2.get("17c", "0.00")}
    else:
        s2_8812 = {"5": s2.get("5", "0.00"), "6": s2.get("6", "0.00"), "13": s2.get("13", "0.00")}
    line19 = line28 = 0
    if child_credits is not None:
        cc = _keys("child_credits", child_credits,
                   ("filer_tins", "dependents", "nontaxable_combat_pay", "statutory_employee", "business_profit",
                    "farm_profit", "farm_optional_line15", "medicaid_waiver_not_included", "ss_medicare_withheld",
                    "additional_medicare_or_rrta"))
        ctc, odc, dep_trace = dependent_counts(filer_tins=cc["filer_tins"], dependents=cc["dependents"])
        earned, eiw = earned_income_worksheet(
            form1040_line1z=entered["1z"], nontaxable_combat_pay=cc.get("nontaxable_combat_pay", "0"),
            statutory_employee=cc.get("statutory_employee", "0"), business_profit=cc.get("business_profit", "0"),
            farm_profit=cc.get("farm_profit", "0"), farm_optional_line15=cc.get("farm_optional_line15"),
            medicaid_waiver_not_included=cc.get("medicaid_waiver_not_included", "0"),
            schedule1_line15=s1["lines"]["15"])
        pre = lines_1_to_11(filing_status=filing_status, form1040_line11=usd(agi), ctc_children=ctc,
                            other_dependents=odc, tax_year=tax_year)
        line12 = max(0, pre["8"] - pre["11"])
        b_lines = {k: s3_leaves[k] for k in LIMIT_B_LINES if _c(s3_leaves.get(k, "0"))}
        wb15, wb = 0, None
        if b_lines and ctc > 0 and line12:
            wb15, wb = credit_limit_worksheet_b(
                line12_8812=usd(line12), ctc_children=ctc, earned_income=earned,
                ss_medicare_withheld=cc.get("ss_medicare_withheld", "0"), schedule1_line15=s1["lines"]["15"],
                schedule2_5=s2_8812["5"], schedule2_6=s2_8812["6"], schedule2_13=s2_8812["13"],
                form1040_27a=usd(line27a), schedule3_11=s3_leaves.get("11", "0"), schedule3=b_lines,
                additional_medicare_or_rrta=cc.get("additional_medicare_or_rrta", False))
        a_lines = {k: s3_leaves[k] for k in LIMIT_A_LINES if k in s3_leaves}
        line13, wa = credit_limit_worksheet_a(form1040_line18=usd(line18), schedule3=a_lines,
                                              worksheet_b_line15=wb15)
        s8812 = schedule8812(filing_status=filing_status, form1040_line11=usd(agi), ctc_children=ctc,
                             other_dependents=odc, line13=line13, earned_income=earned,
                             nontaxable_combat_pay=cc.get("nontaxable_combat_pay", "0"),
                             ss_medicare_withheld=cc.get("ss_medicare_withheld", "0"),
                             schedule1_line15=s1["lines"]["15"], schedule2_5=s2_8812["5"],
                             schedule2_6=s2_8812["6"], schedule2_13=s2_8812["13"],
                             form1040_27a=usd(line27a), schedule3_11=s3_leaves.get("11", "0"),
                             additional_medicare_or_rrta=cc.get("additional_medicare_or_rrta", False),
                             tax_year=tax_year)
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
    if l12f:
        chain_lines["12f"] = usd(l12f)
    result = chain(chain_lines, tax_year=tax_year, schedule2=s2, schedule1=s1, schedule3=s3, eic=eic_result if use_eic else None)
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
                                        schedule2_line20=s2.get("20", "0"), answers=schedule3a),
                       required=True, figured=True)
            line32b = _c(fpb["form1040_line32b"])
            total = _c(form["33"]) - line32b
            form["32b"] = usd(line32b)
            form["33"] = usd(total)
            form["34"] = usd(max(0, total - _c(form["24"])))
            form["37"] = usd(max(0, _c(form["24"]) - total))
            form = dict(sorted(form.items(), key=lambda kv: _order(kv[0])))
        else:
            _need(schedule3a is None, "schedule3a is only used with an amount on line 27a, 28, 29 or 30.")
    extra = {} if fpb is None else {"schedule3a": fpb}
    out = {**extra, "tax_year": tax_year,
            "form1040": dict(sorted(form.items(), key=lambda kv: _order(kv[0]))),
            "schedule1": s1["lines"], "schedule2": s2, "schedule3": s3,
            "schedule_a_line16": usd(schedule_a_line16),
            "overrides": used_overrides, "trace": trace,
            "can_file": False}
    if tax_year == 2026:
        out.update(can_finalize=False, can_efile=False, filing_status=filing_status)
        checks = []
        if trace.get("section_68",{}).get("needs_review"):
            checks.append("Section 68 uses 2/37. Check the draft worksheet's rounded 5.4% against final instructions.")
        if fpb and not fpb["figured"]:
            checks.append("Schedule 3-A is missing. Payment and refund totals are incomplete.")
        if "capital_loss_carryover" in trace:
            checks.append("Verify the carryover against final 2026 Schedule D instructions before use.")
        if "form8824" in trace:
            for row in trace["form8824"] if isinstance(trace["form8824"], list) else [trace["form8824"]]:
                if row.get("unverified"):
                    checks.append(str(row["unverified"]))
        if calculator_notes:
            out["calculator_notes"] = list(dict.fromkeys(calculator_notes))
            checks.extend(out["calculator_notes"])
        if "qbi" in trace:
            info = trace["qbi"]["minimum_2026"]
            if info["needs_review"]:
                checks.append("Review material participation, and how much of last year's business loss came from a "
                              "business the owner materially participated in, before relying on QBI or the tax total.")
            simple = trace["qbi"]["form"] == "8995"
            out["draft_qbi_layout"] = not simple
            out["qbi_warning"] = ("Provisional 2026 QBI: Form 8995 is final, but the 2026 Form 1040 instructions are not."
                                  if simple else "Provisional 2026 QBI: Form 8995-A and its instructions are not final.")
        if checks:
            out["calculation_blockers"] = checks
    if tax_year == 2026 and provisional_used:
        out = provisional.mark(out, *sorted(provisional_used))
    return out


def _order(line):
    digits = "".join(ch for ch in line if ch.isdigit())
    return (int(digits), line)
