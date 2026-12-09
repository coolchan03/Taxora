"""Reviewed 2025 Form 8960 and Schedule 2 to Form 1040 wiring."""
from taxora.diagnostics import DiagnosticError, make
from taxora.money import money
from .form1040_chain import chain
from .individual_schedules_2_3 import review_schedule_record, schedule2, schedule3


class Form1040NIITWiringError(DiagnosticError):
    """Form 8960/ Schedule 2 mismatch with a line-specific repair."""


def _refused(line,message,fix):
    raise Form1040NIITWiringError(make("blocker","Form 1040",line,message,fix))


def bind_form1040_niit(lines,niit_result=None,schedule_record=None,form5329_result=None,form6251_result=None,form2441_result=None,social_security_result=None,form8949_result=None,deductions_result=None,income_result=None,employment_tax_result=None,regular_result=None,education_result=None,settlement_result=None,schedule_b_result=None,schedule1_income_result=None,schedule_se_result=None,schedule_c_result=None):
    """Bind reviewed Form 1040 workpapers and schedules to their return lines.

    MAGI must equal Form 1040 AGI in this ordinary domestic individual path;
    special MAGI additions and nonresident cases remain outside its scope.
    """
    income_line_keys=("1z","2b","3b","4b","5b","6b","7a","8","10")
    if income_result is not None:
        if (type(income_result) is not dict or income_result.get("schema")!="taxora/income-workpaper/1"
                or income_result.get("tax_year")!=2025 or type(income_result.get("input_digests")) is not dict
                or not income_result["input_digests"]):
            _refused("income","Reviewed Form 1040 income result is not a digest-bound 2025 workpaper.",
                "Recompute the reviewed 2025 income workpaper with its source digests.")
        try:
            income_candidates=income_result["1040_line_candidates"]
            amounts={key:money(income_candidates[key]) for key in income_line_keys}
            stated={key:money(lines.get(key,"0.00")) for key in income_line_keys}
        except (KeyError,TypeError,ValueError):
            _refused("income","Reviewed income workpaper is missing a required Form 1040 line candidate.",
                "Recompute the workpaper with Form 1040 lines 1z, 2b-8, and 10.")
        for key in income_line_keys:
            if stated[key]!=0 and stated[key]!=amounts[key]:
                _refused(key,f"Form 1040 line {key} differs from the reviewed income workpaper.",
                    f"Reconcile Form 1040 line {key} to the reviewed income workpaper.")
        try:
            adjustment_candidates=income_result["schedule1_adjustment_candidates"]
            adjustment_total=sum((money(value) for value in adjustment_candidates.values()),money("0"))
            if adjustment_total!=amounts["10"]:
                _refused("10 / Schedule 1","Schedule 1 adjustment lines do not add to Form 1040 line 10.",
                    "Reconcile the reviewed Schedule 1 adjustment lines to line 26 and Form 1040 line 10.")
        except (KeyError,TypeError,ValueError,AttributeError):
            _refused("10 / Schedule 1","Reviewed income workpaper is missing valid Schedule 1 adjustment candidates.",
                "Recompute the income workpaper with reviewed Schedule 1 adjustments totaling line 26.")
        lines=dict(lines);lines.update({key:f"{amounts[key]:.2f}" for key in income_line_keys})
    if schedule1_income_result is not None:
        if (type(schedule1_income_result) is not dict
                or schedule1_income_result.get("schema")!="taxora/schedule1-income-bridge/1"
                or schedule1_income_result.get("tax_year")!=2025):
            _refused("8 / Schedule 1","Reviewed Schedule C/E bridge is malformed or unsupported.",
                "Recompute the supported 2025 Schedule C/E income bridge.")
        try:
            income8=money(schedule1_income_result["line8"])
            stated8=money(lines.get("8","0.00"))
        except (KeyError,TypeError,ValueError):
            _refused("8 / Schedule 1","Reviewed Schedule C/E bridge is missing a valid line 8 total.",
                "Recompute Schedule 1 line 10 from reviewed Schedule C and Schedule E results.")
        if stated8 not in (money("0"),income8):
            _refused("8 / Schedule 1","Form 1040 line 8 differs from the reviewed Schedule C/E total.",
                "Reconcile all Schedule 1 additional-income sources before posting Form 1040 line 8.")
        lines=dict(lines);lines["8"]=f"{income8:.2f}"
    if schedule_b_result is not None:
        if type(schedule_b_result) is not dict or type(schedule_b_result.get("part3_required")) is not bool:
            _refused("Schedule B","Reviewed Schedule B result is malformed.","Recompute the reviewed Schedule B workpaper.")
        try:
            interest=money(schedule_b_result["line4"])
            dividends=money(schedule_b_result["line6"])
            stated={key:money(lines.get(key,"0.00")) for key in ("2b","3a","3b")}
        except (KeyError,TypeError,ValueError):
            _refused("Schedule B","Reviewed Schedule B result is missing valid interest or dividend totals.",
                "Recompute Schedule B lines 4 and 6 with explicit reviewed source amounts.")
        if income_result is not None:
            try:qualified_dividends=money(income_result["1040_line_candidates"]["3a"])
            except (KeyError,TypeError,ValueError):
                _refused("3a","Reviewed income workpaper is missing Form 1040 qualified dividends.",
                    "Recompute the income workpaper with Form 1040 lines 3a and 3b.")
        elif regular_result is not None:
            try:qualified_dividends=money(regular_result["capital"]["qualified_dividends"])
            except (KeyError,TypeError,ValueError):
                _refused("3a","Regular-tax workpaper is missing qualified-dividend support.",
                    "Recompute the regular-tax workpaper with reviewed qualified dividends.")
        else:
            qualified_dividends=stated["3a"]
        if qualified_dividends>dividends:
            _refused("3a","Qualified dividends on Form 1040 line 3a exceed Schedule B ordinary dividends.",
                "Reconcile qualified dividends to the ordinary-dividend total on Schedule B line 6.")
        if income_result is not None:
            try:
                if (money(income_result["1040_line_candidates"]["2b"])!=interest
                        or money(income_result["1040_line_candidates"]["3b"])!=dividends):
                    _refused("Schedule B","Schedule B totals differ from the reviewed income workpaper.",
                        "Reconcile Schedule B lines 4/6 to Form 1040 lines 2b/3b in the income workpaper.")
            except (KeyError,TypeError,ValueError):
                _refused("Schedule B","Income workpaper is missing Schedule B Form 1040 line candidates.",
                    "Recompute the income workpaper with Form 1040 lines 2b and 3b.")
        else:
            for key,amount in (("2b",interest),("3b",dividends)):
                if stated[key]!=0 and stated[key]!=amount:
                    _refused(key,f"Form 1040 line {key} differs from Schedule B.",
                        f"Reconcile Form 1040 line {key} to Schedule B line {'4' if key=='2b' else '6'}.")
            lines=dict(lines);lines["2b"]=f"{interest:.2f}";lines["3b"]=f"{dividends:.2f}"
    if form8949_result is not None:
        if type(form8949_result) is not dict:
            _refused("7a","Reviewed Form 8949/Schedule D result must be an object.","Recompute Form 8949 and Schedule D.")
        try:
            capital_line=money(form8949_result["form1040_line7a"])
            stated_capital=money(lines.get("7a","0.00"))
        except (KeyError,TypeError,ValueError):
            _refused("7a","Reviewed Schedule D result is missing a valid Form 1040 line 7a amount.",
                "Recompute Schedule D line 16 and, for a loss, its line 21 limitation.")
        if stated_capital!=0 and stated_capital!=capital_line:
            _refused("7a","Form 1040 line 7a differs from the reviewed Schedule D amount.",
                "Reconcile Form 1040 line 7a to the reviewed Schedule D result.")
        lines=dict(lines);lines["7a"]=f"{capital_line:.2f}"
    if deductions_result is not None:
        if type(deductions_result) is not dict:
            _refused("12e/13b","Reviewed individual-deductions result must be an object.","Recompute the deduction workpaper.")
        try:
            deductions_agi=money(deductions_result["schedule1a"]["line_candidates"]["1"])
            deduction_12e=money(deductions_result["return_line_candidates"]["1040.12e"])
            deduction_13b=money(deductions_result["return_line_candidates"]["1040.13b"])
            stated_12e=money(lines.get("12e","0.00"));stated_13b=money(lines.get("13b","0.00"))
        except (KeyError,TypeError,ValueError):
            _refused("12e/13b","Reviewed deduction result is missing Form 1040 line candidates or AGI.",
                "Recompute the deduction workpaper with its AGI and lines 12e and 13b.")
        if deductions_agi!=money(chain(lines)["11a"]):
            _refused("Schedule 1-A line 1","Deduction workpaper AGI differs from Form 1040 line 11a.",
                "Reconcile deduction workpaper AGI to Form 1040 line 11a.")
        if stated_12e!=0 and stated_12e!=deduction_12e:
            _refused("12e","Form 1040 line 12e differs from the reviewed deduction workpaper.",
                "Reconcile Form 1040 line 12e to the selected standard or itemized deduction.")
        if stated_13b!=0 and stated_13b!=deduction_13b:
            _refused("13b","Form 1040 line 13b differs from Schedule 1-A line 38.",
                "Reconcile Form 1040 line 13b to Schedule 1-A line 38.")
        lines=dict(lines);lines["12e"]=f"{deduction_12e:.2f}";lines["13b"]=f"{deduction_13b:.2f}"
    if social_security_result is not None:
        if type(social_security_result) is not dict:
            _refused("6b","Reviewed taxable Social Security result must be an object.","Recompute the Social Security worksheet.")
        try:
            taxable_benefits=money(social_security_result["line6b"])
            stated_benefits=money(lines.get("6b","0.00"))
        except (KeyError,TypeError,ValueError):
            _refused("6b","Reviewed taxable Social Security result or Form 1040 line 6b is invalid.",
                "Recompute the Social Security worksheet and enter a valid line 6b amount.")
        if stated_benefits!=0 and stated_benefits!=taxable_benefits:
            _refused("6b","Form 1040 line 6b differs from the reviewed taxable Social Security amount.",
                "Reconcile Form 1040 line 6b to the reviewed Publication 915 worksheet.")
        lines=dict(lines);lines["6b"]=f"{taxable_benefits:.2f}"
    regular_keys=("12e","13a","13b","16")
    if regular_result is not None:
        if (type(regular_result) is not dict or regular_result.get("schema")!="taxora/regular-tax-workpaper/1"
                or regular_result.get("tax_year")!=2025 or type(regular_result.get("input_digests")) is not dict
                or not regular_result["input_digests"]):
            _refused("regular tax","Reviewed regular-tax result is not a digest-bound 2025 workpaper.",
                "Recompute the reviewed 2025 regular-tax workpaper with its source digests.")
        try:
            regular_lines=regular_result["1040_line_candidates"]
            regular_amounts={key:money(regular_lines[key]) for key in ("11a",*regular_keys,"14","15")}
            direct={key:money(lines.get(key,"0.00")) for key in regular_keys}
        except (KeyError,TypeError,ValueError):
            _refused("regular tax","Reviewed regular-tax result is missing Form 1040 lines.",
                "Recompute the workpaper with AGI, deductions, taxable income, and line 16 tax.")
        if regular_amounts["11a"]!=money(chain(lines)["11a"]):
            _refused("11a","Regular-tax workpaper AGI differs from Form 1040 line 11a.",
                "Reconcile the income workpapers before applying regular tax.")
        for key in regular_keys:
            if direct[key]!=0 and direct[key]!=regular_amounts[key]:
                _refused(key,f"Form 1040 line {key} differs from the regular-tax workpaper.",
                    f"Reconcile Form 1040 line {key} to the reviewed regular-tax workpaper.")
        lines=dict(lines);lines.update({key:f"{regular_amounts[key]:.2f}" for key in regular_keys})
    education_credit=None
    education_refundable=None
    if education_result is not None:
        if type(education_result) is not dict:
            _refused("Schedule 3 line 3","Reviewed Form 8863 result must be an object.","Recompute Form 8863.")
        try:
            education_credit=money(education_result["return_line_candidates"]["Schedule3.3"])
            education_refundable=money(education_result["return_line_candidates"]["1040.29"])
            education_schedule3={key:money(value) for key,value in education_result["schedule3_other_lines"].items()}
            existing_29=money(lines.get("29","0.00"))
        except (KeyError,TypeError,ValueError,AttributeError):
            _refused("Form 8863","Reviewed education-credit result is missing Schedule 3 or Form 1040 line amounts.",
                "Recompute Form 8863 and include Schedule 3 lines and Form 1040 line 29.")
        if existing_29!=0 and existing_29!=education_refundable:
            _refused("29","Form 1040 line 29 differs from Form 8863 refundable credit.",
                "Reconcile Form 1040 line 29 to Form 8863 line 8.")
        lines=dict(lines);lines["29"]=f"{education_refundable:.2f}"
    if (niit_result is None and schedule_record is None and form5329_result is None
            and form6251_result is None and form2441_result is None and social_security_result is None
            and form8949_result is None and deductions_result is None and income_result is None
            and employment_tax_result is None and regular_result is None and education_result is None
            and settlement_result is None and schedule_b_result is None and schedule1_income_result is None
            and schedule_se_result is None and schedule_c_result is None):
        return {"form1040":chain(lines),"schedules":None}
    base=chain(lines)
    if income_result is not None:
        for key in income_line_keys:base[key]=lines[key]
        for key in ("9","11a"):
            if key in income_result["1040_line_candidates"] and money(base[key])!=money(income_result["1040_line_candidates"][key]):
                _refused(key,f"Form 1040 line {key} differs from the reviewed income workpaper.",
                    "Reconcile the income source lines and adjustments before using this workpaper.")
    if regular_result is not None:
        for key in regular_keys:base[key]=lines[key]
        for key in ("14","15"):
            if money(base[key])!=regular_amounts[key]:
                _refused(key,f"Form 1040 line {key} differs from the regular-tax workpaper.",
                    "Reconcile the deduction and QBI amounts before applying the regular-tax result.")
    if social_security_result is not None:base["6b"]=lines["6b"]
    if form8949_result is not None:base["7a"]=lines["7a"]
    if deductions_result is not None:base.update({"12e":lines["12e"],"13b":lines["13b"]})
    schedules={}
    if schedule_b_result is not None:schedules["schedule_b"]=schedule_b_result
    if schedule1_income_result is not None:schedules["schedule1_income"]=schedule1_income_result
    schedule2_input=None
    schedule3_input=None
    has_schedule2=False
    if schedule_record is not None:
        if type(schedule_record) is not dict:
            _refused("Schedule 2","Reviewed Schedule 2/3 data must be an object.","Provide reviewed Schedule 2 and Schedule 3 line maps.")
        if not schedule_record:
            _refused("Schedule 2/3","Reviewed schedule data cannot be empty.","Provide a reviewed Schedule 2 or Schedule 3 line map.")
        remaining=dict(schedule_record)
        has_schedule2="schedule2" in remaining
        schedule2_input=remaining.pop("schedule2",None)
        schedule3_input=remaining.get("schedule3")
        if has_schedule2 and type(schedule2_input) is not dict:
            _refused("Schedule 2","Reviewed Schedule 2 lines must be an object.","Provide a reviewed Schedule 2 line map.")
        if remaining:schedules=review_schedule_record(remaining)
    if form5329_result is not None and type(form5329_result) is not dict:
        _refused("Schedule 2 line 8","Reviewed Form 5329 result must be an object.","Recompute Form 5329 before calculating Schedule 2.")
    if form2441_result is not None:
        if type(form2441_result) is not dict or type(form2441_result.get("part2")) is not dict:
            _refused("Schedule 3 line 2","Reviewed Form 2441 result must include Part II.",
                "Recompute Form 2441 Part II before calculating Schedule 3.")
        try:
            form2441_line11=money(form2441_result["part2"]["11"])
            form2441_line3=money(form2441_result["part2"]["3"])
            form2441_agi=money(form2441_result["part2"]["7"])
            part3=form2441_result.get("part3")
            if part3 is not None and money(part3["31"])!=form2441_line3:
                _refused("Form 2441 line 3","Form 2441 Part II line 3 differs from Part III line 31.",
                    "Reconcile Form 2441 Part II line 3 to Part III line 31.")
        except (KeyError,TypeError,ValueError):
            _refused("Form 2441 line 11","Reviewed Form 2441 result is missing its calculated credit.",
                "Recompute Form 2441 and include Part II lines 3, 7, and 11.")
        if form2441_agi!=money(base["11a"]):
            _refused("Form 2441 line 7","Form 2441 AGI differs from Form 1040 line 11a.",
                "Reconcile Form 2441 line 7 to Form 1040 line 11a before routing the credit.")
        schedule3_input=dict(schedule3_input or {})
        if "2" in schedule3_input:
            try:existing_credit=money(schedule3_input["2"])
            except (TypeError,ValueError):
                _refused("Schedule 3 line 2","Schedule 3 line 2 is invalid.","Enter the reviewed Form 2441 line 11 amount.")
            if existing_credit!=form2441_line11:
                _refused("Schedule 3 line 2","Schedule 3 line 2 differs from Form 2441 line 11.",
                    "Reconcile Schedule 3 line 2 to Form 2441 line 11.")
        schedule3_input["2"]=f"{form2441_line11:.2f}"
        schedules["schedule3"]=schedule3(schedule3_input)
    if education_result is not None:
        schedule3_input=dict(schedule3_input or {})
        for line,value in education_schedule3.items():
            if line in schedule3_input:
                try:existing=money(schedule3_input[line])
                except (TypeError,ValueError):
                    _refused(f"Schedule 3 line {line}","Reviewed Schedule 3 amount is invalid.","Enter the matching Form 8863 Schedule 3 amount.")
                if existing!=value:
                    _refused(f"Schedule 3 line {line}",f"Schedule 3 line {line} differs from Form 8863 reviewed amounts.",
                        f"Reconcile Schedule 3 line {line} to the reviewed Form 8863 inputs.")
            schedule3_input[line]=f"{value:.2f}"
        if "3" in schedule3_input and money(schedule3_input["3"])!=education_credit:
            _refused("Schedule 3 line 3","Schedule 3 line 3 differs from Form 8863 line 19.",
                "Reconcile Schedule 3 line 3 to Form 8863 line 19.")
        schedule3_input["3"]=f"{education_credit:.2f}"
        schedules["schedule3"]=schedule3(schedule3_input)
    if form6251_result is not None:
        if type(form6251_result) is not dict:
            _refused("Schedule 2 line 2","Reviewed Form 6251 result must be an object.","Recompute Form 6251 before calculating Schedule 2.")
        try:
            amt_line=money(form6251_result["line11"])
            amt_agi=money(form6251_result["agi"])
            amt_deductions=money(form6251_result["line14"])
            amt_regular_tax=money(form6251_result["regular_tax"])
            return_agi=money(base["11a"])
            return_deduction=money(base["14"])
            return_regular_tax=money(lines.get("16","0.00"))
        except (KeyError,TypeError,ValueError):
            _refused("Form 6251","Reviewed Form 6251 result is missing amounts required for return reconciliation.",
                "Recompute Form 6251 with its AGI, line 14 deductions, regular tax, and line 11 AMT.")
        for line,label,amt,return_value in (("11a","AGI",amt_agi,return_agi),
                                             ("14","deductions",amt_deductions,return_deduction),
                                             ("16","regular tax",amt_regular_tax,return_regular_tax)):
            if amt!=return_value:
                _refused(f"Form 6251 {label}",f"Form 6251 {label} differs from Form 1040 line {line}.",
                    f"Reconcile Form 6251 {label} to Form 1040 line {line} before routing AMT.")
        schedule2_input=dict(schedule2_input or {})
        if "2" in schedule2_input:
            try:existing_amt=money(schedule2_input["2"])
            except (TypeError,ValueError):
                _refused("Schedule 2 line 2","Schedule 2 line 2 is invalid.","Enter the reviewed Form 6251 line 11 amount.")
            if existing_amt!=amt_line:
                _refused("Schedule 2 line 2","Schedule 2 line 2 differs from Form 6251 line 11.",
                    "Reconcile Schedule 2 line 2 to Form 6251 line 11.")
        schedule2_input["2"]=f"{amt_line:.2f}"
        has_schedule2=True
    if niit_result is not None:
        try:
            niit_line=money(niit_result["line17"])
            niit_magi=money(niit_result["line_candidates"]["13"])
        except (KeyError,TypeError,ValueError):
            _refused("Schedule 2 line 12","Reviewed Form 8960 result is incomplete.","Recompute Form 8960 and include its line 13 MAGI and line 17 tax.")
        if niit_magi!=money(base["11a"]):
            _refused("Form 8960 line 13","Form 8960 MAGI differs from Form 1040 AGI in the supported ordinary-income scope.",
                "Reconcile Form 8960 line 13 to Form 1040 line 11a or use a separately reviewed MAGI adjustment workflow.")
        schedule2_input=dict(schedule2_input or {})
        if "12" in schedule2_input:
            try:existing_niit=money(schedule2_input["12"])
            except (TypeError,ValueError):
                _refused("Schedule 2 line 12","Schedule 2 line 12 is invalid.","Enter the reviewed Form 8960 line 17 amount.")
            if existing_niit!=niit_line:
                _refused("Schedule 2 line 12","Schedule 2 line 12 differs from Form 8960 line 17.","Reconcile Schedule 2 line 12 to Form 8960 line 17.")
        schedule2_input["12"]=f"{niit_line:.2f}"
        has_schedule2=True
    payroll_candidates=None
    if income_result is not None:
        try:
            payroll_candidates=income_result["payroll"]
        except (KeyError,TypeError,ValueError):
            _refused("employment tax","Reviewed payroll result is missing Schedule 2/3 line candidates.",
                "Recompute the income workpaper with self-employment, Additional Medicare, and excess withholding amounts.")
    if employment_tax_result is not None:
        if (type(employment_tax_result) is not dict
                or employment_tax_result.get("schema")!="taxora/employment-tax-workpaper/1"
                or employment_tax_result.get("tax_year")!=2025
                or not employment_tax_result.get("input_digest")):
            _refused("employment tax","Reviewed employment-tax result is not a digest-bound 2025 workpaper.",
                "Recompute the reviewed 2025 employment-tax workpaper with its source digest.")
        standalone=employment_tax_result.get("return_line_candidates")
        if type(standalone) is not dict:
            _refused("employment tax","Reviewed employment-tax result is missing return line candidates.",
                "Recompute the workpaper with Schedule 2 and Schedule 3 amounts.")
        if payroll_candidates is not None:
            for key in ("schedule2.4","schedule2.11","schedule3.11"):
                try:matches=money(payroll_candidates[key])==money(standalone[key])
                except (KeyError,TypeError,ValueError):matches=False
                if not matches:
                    _refused(key,"Standalone and income-workpaper employment-tax amounts differ.",
                        "Use matching reviewed payroll and income workpapers before return posting.")
        payroll_candidates=standalone
    if schedule_se_result is not None:
        if type(schedule_se_result) is not dict or type(schedule_se_result.get("lines")) is not dict:
            _refused("Schedule SE","Reviewed Schedule SE result is malformed.","Recompute Schedule SE Part I.")
        try:
            se_tax=money(schedule_se_result["lines"]["12"])
            se_deduction=money(schedule_se_result["lines"]["13"])
        except (KeyError,TypeError,ValueError):
            _refused("Schedule SE","Reviewed Schedule SE result is missing line 12 or 13.","Recompute Schedule SE Part I with its self-employment tax and deduction.")
        if schedule_c_result is not None:
            try:
                schedule_c_profit=money(schedule_c_result["line31"])
                schedule_se_nonfarm=money(schedule_se_result["lines"]["2"])
                other_se_sources=[money(schedule_se_result["lines"][key]) for key in ("1a","1b","5a","8b","8c")]
            except (KeyError,TypeError,ValueError):
                _refused("Schedule C / Schedule SE","Reviewed schedule results are missing a supported profit or self-employment line.",
                    "Recompute Schedule C and Schedule SE with explicit line 31 and Part I line amounts.")
            if schedule_se_nonfarm!=schedule_c_profit:
                _refused("Schedule SE line 2","Schedule SE nonfarm income differs from Schedule C line 31.",
                    "Reconcile Schedule C profit to Schedule SE line 2 before routing self-employment tax.")
            if any(other_se_sources):
                _refused("Schedule SE","Additional farm, church, or Form 4137/8919 earnings are outside this Schedule C bridge.",
                    "Separate and review the additional self-employment income sources before calculating combined Schedule SE tax.")
        if payroll_candidates is not None and money(payroll_candidates["schedule2.4"])!=se_tax:
            _refused("Schedule 2 line 4","Reviewed Schedule SE tax differs from the digest-bound employment-tax workpaper.",
                "Reconcile Schedule SE line 12 to the payroll workpaper before posting.")
        payroll_candidates=dict(payroll_candidates or {"schedule2.4":f"{se_tax:.2f}",
            "schedule2.11":"0.00","schedule3.11":"0.00"})
        if money(payroll_candidates["schedule2.4"])!=se_tax:
            _refused("Schedule 2 line 4","Reviewed Schedule SE tax conflicts with another reviewed tax result.",
                "Use one reconciled Schedule SE tax amount for Schedule 2 line 4.")
        if income_result is not None:
            try:adjustment15=money(income_result["schedule1_adjustment_candidates"]["15"])
            except (KeyError,TypeError,ValueError):
                _refused("Schedule 1 line 15","Reviewed income workpaper is missing line 15 self-employment-tax deduction.",
                    "Recompute the income workpaper with the reviewed Schedule SE deduction.")
            if adjustment15!=se_deduction:
                _refused("Schedule 1 line 15","Schedule SE line 13 differs from the income-workpaper adjustment.",
                    "Reconcile the half self-employment tax deduction to Schedule 1 line 15.")
        else:
            _refused("Schedule 1 line 15","Schedule SE deduction needs a reviewed income workpaper to recompute AGI.",
                "Provide a digest-bound income workpaper containing Schedule 1 line 15 before posting Schedule SE.")
    if payroll_candidates is not None:
        try:
            payroll_s2={"4":money(payroll_candidates["schedule2.4"]),
                        "11":money(payroll_candidates["schedule2.11"])}
            payroll_s3=money(payroll_candidates["schedule3.11"])
        except (KeyError,TypeError,ValueError):
            _refused("employment tax","Reviewed payroll result is missing Schedule 2/3 line candidates.",
                "Recompute the workpaper with self-employment, Additional Medicare, and excess withholding amounts.")
        if any(payroll_s2.values()) or has_schedule2:
            schedule2_input=dict(schedule2_input or {})
            for line,value in payroll_s2.items():
                if line in schedule2_input:
                    try:existing=money(schedule2_input[line])
                    except (TypeError,ValueError):
                        _refused(f"Schedule 2 line {line}","Reviewed Schedule 2 amount is invalid.","Enter the matching payroll tax result.")
                    if existing!=value:
                        _refused(f"Schedule 2 line {line}",f"Schedule 2 line {line} differs from the reviewed payroll result.",
                            f"Reconcile Schedule 2 line {line} to the employment-tax workpaper.")
                schedule2_input[line]=f"{value:.2f}"
            has_schedule2=True
        if payroll_s3 or schedule3_input is not None:
            schedule3_input=dict(schedule3_input or {})
            if "11" in schedule3_input:
                try:existing=money(schedule3_input["11"])
                except (TypeError,ValueError):
                    _refused("Schedule 3 line 11","Reviewed Schedule 3 line 11 is invalid.","Enter the reviewed excess Social Security withholding credit.")
                if existing!=payroll_s3:
                    _refused("Schedule 3 line 11","Schedule 3 line 11 differs from the reviewed payroll result.",
                        "Reconcile Schedule 3 line 11 to excess Social Security withholding.")
            schedule3_input["11"]=f"{payroll_s3:.2f}"
            schedules["schedule3"]=schedule3(schedule3_input)
    if form5329_result is not None or has_schedule2:
        merged_5329={}
        if form5329_result is not None:
            for key,value in form5329_result.items():
                if isinstance(value,dict):merged_5329.update(value)
                elif key in ("4","8","17","25","33","41","49","51","55"):
                    merged_5329[key]=value
        schedules["schedule2"]=schedule2(schedule2_input or {},
            form5329=merged_5329 if form5329_result is not None else None)
    if "schedule3" in schedules:
        schedule3_total=money(schedules["schedule3"]["8"])
        schedule3_payments=money(schedules["schedule3"]["15"])
        if education_result is not None and money(education_result["schedule3_line8"])!=schedule3_total:
            _refused("Schedule 3 line 8","Combined Schedule 3 total differs from Form 8863 workpaper.",
                "Reconcile Form 8863 Schedule 3 inputs to the reviewed Schedule 3 lines.")
        try:stated_credit=money(lines.get("20","0.00"))
        except (TypeError,ValueError):
            _refused("20","Form 1040 line 20 is invalid.","Use the reviewed Schedule 3 line 8 total.")
        if stated_credit!=0 and stated_credit!=schedule3_total:
            _refused("20","Form 1040 line 20 differs from Schedule 3 line 8.","Reconcile Form 1040 line 20 to Schedule 3 line 8.")
        try:stated_payment=money(lines.get("31","0.00"))
        except (TypeError,ValueError):
            _refused("31","Form 1040 line 31 is invalid.","Use the reviewed Schedule 3 line 15 total.")
        if stated_payment!=0 and stated_payment!=schedule3_payments:
            _refused("31","Form 1040 line 31 differs from Schedule 3 line 15.","Reconcile Form 1040 line 31 to Schedule 3 line 15.")
    else:
        schedule3_total=schedule3_payments=None
    if "schedule2" in schedules:
        total=money(schedules["schedule2"]["21"])
        schedule2_line3=money(schedules["schedule2"]["3"])
        try:stated=money(lines.get("23","0.00"))
        except (TypeError,ValueError):
            _refused("23","Form 1040 line 23 is invalid.","Use the reviewed Schedule 2 line 21 total.")
        if stated!=0 and stated!=total:
            _refused("23","Form 1040 line 23 differs from Schedule 2 line 21.","Reconcile Form 1040 line 23 to the reviewed Schedule 2 total.")
        try:stated_amt=money(lines.get("17","0.00"))
        except (TypeError,ValueError):
            _refused("17","Form 1040 line 17 is invalid.","Use the reviewed Schedule 2 line 3 total.")
        if stated_amt!=0 and stated_amt!=schedule2_line3:
            _refused("17","Form 1040 line 17 differs from Schedule 2 line 3.","Reconcile Form 1040 line 17 to the reviewed Schedule 2 line 3 total.")
    else:
        total=schedule2_line3=None
    if (total is None and schedule3_total is None and settlement_result is None
            and schedule_b_result is None and schedule1_income_result is None):
        return {"form1040":base,"schedules":schedules or None}
    final_lines=dict(lines)
    if schedule2_line3 is not None:final_lines["17"]=f"{schedule2_line3:.2f}"
    if total is not None:final_lines["23"]=f"{total:.2f}"
    if schedule3_total is not None:final_lines["20"]=f"{schedule3_total:.2f}"
    if schedule3_payments is not None:final_lines["31"]=f"{schedule3_payments:.2f}"
    if education_result is not None:final_lines["29"]=f"{education_refundable:.2f}"
    settlement_candidates=None
    if settlement_result is not None:
        if (type(settlement_result) is not dict
                or settlement_result.get("schema")!="taxora/1040-settlement-workpaper/1"
                or settlement_result.get("tax_year")!=2025
                or type(settlement_result.get("trusted_receipts")) is not dict):
            _refused("payments","Reviewed settlement result is not a calculated, receipt-bound 2025 workpaper.",
                "Recompute the reviewed settlement workpaper and preserve its source receipts.")
        try:
            settlement_candidates=settlement_result["line_candidates"]
            settlement_inputs={key:money(settlement_candidates[key]) for key in
                ("16","17","19","20","23","25d","26","27a","28","29","30","31")}
            settlement_extra={key:settlement_candidates[key] for key in ("34","35a","36","37","38")}
            for key,value in settlement_extra.items():
                if value is not None:
                    money(value)
        except (KeyError,TypeError,ValueError):
            _refused("payments","Reviewed settlement result is missing valid Form 1040 payment or balance lines.",
                "Recompute the settlement with reviewed lines 25d-38 and all required tax and credit amounts.")
        for key in ("16","17","19","20","23","25d","26","27a","28","29","30","31"):
            try:stated=money(final_lines.get(key,"0.00"))
            except (TypeError,ValueError):
                _refused(key,f"Form 1040 line {key} is invalid.",f"Reconcile Form 1040 line {key} to the reviewed settlement.")
            schedule_is_authoritative=(key=="17" and schedule2_line3 is not None
                or key=="23" and total is not None
                or key=="20" and schedule3_total is not None
                or key=="31" and schedule3_payments is not None)
            if (stated!=settlement_inputs[key] and (stated!=0 or schedule_is_authoritative)):
                _refused(key,f"Form 1040 line {key} differs from the reviewed settlement.",
                    f"Reconcile Form 1040 line {key} and its supporting schedule to the reviewed settlement.")
        final_lines.update({key:f"{value:.2f}" for key,value in settlement_inputs.items()})
    calculated=chain(final_lines)
    if income_result is not None:
        for key in income_line_keys:calculated[key]=lines[key]
    if regular_result is not None:
        for key in regular_keys:calculated[key]=lines[key]
    if education_result is not None:calculated["29"]=f"{education_refundable:.2f}"
    if social_security_result is not None:calculated["6b"]=lines["6b"]
    if form8949_result is not None:calculated["7a"]=lines["7a"]
    if deductions_result is not None:calculated.update({"12e":lines["12e"],"13b":lines["13b"]})
    if schedule3_total is not None:calculated["20"]=f"{schedule3_total:.2f}"
    if schedule3_payments is not None:calculated["31"]=f"{schedule3_payments:.2f}"
    if schedule2_line3 is not None:calculated["17"]=f"{schedule2_line3:.2f}"
    if total is not None:calculated["23"]=f"{total:.2f}"
    if schedule_b_result is not None:
        calculated["2b"]=f"{interest:.2f}";calculated["3b"]=f"{dividends:.2f}"
    if schedule1_income_result is not None:calculated["8"]=f"{income8:.2f}"
    if settlement_candidates is not None:
        try:
            for key in ("18","21","22","24","32","33","34"):
                if money(settlement_candidates[key])!=money(calculated[key]):
                    _refused(key,f"Reviewed settlement line {key} does not reconcile to Form 1040 arithmetic.",
                        "Recalculate the settlement from its reviewed tax, credit, and payment lines.")
            mode=settlement_result["penalty_mode"]
            penalty=money(settlement_candidates["38"]) if settlement_candidates["38"] is not None else money("0")
            if mode not in ("reviewed_calculation","reviewed_no_penalty","irs_calculates"):
                raise ValueError("unknown penalty mode")
            if mode!="reviewed_calculation" and penalty!=0:
                raise ValueError("unexpected penalty amount")
            expected_due=max(money("0"),money(calculated["24"])+penalty-money(calculated["33"]))
            expected_refund=max(money("0"),money(calculated["34"])-penalty)-money(settlement_candidates["36"])
            absorbed=min(penalty,money(calculated["34"]))
            if (money(settlement_candidates["37"])!=expected_due
                    or money(settlement_candidates["35a"])!=expected_refund
                    or money(settlement_candidates["36"])+money(settlement_result["penalty_absorbed_by_overpayment"])
                        +money(settlement_candidates["35a"])!=money(calculated["34"])
                    or money(settlement_result["penalty_absorbed_by_overpayment"])!=absorbed):
                raise ValueError("inconsistent penalty or refund allocation")
        except (KeyError,TypeError,ValueError):
            _refused("settlement","Reviewed settlement balance, penalty, or refund lines do not reconcile.",
                "Recalculate the Form 1040 settlement and confirm its penalty and refund allocation.")
        calculated.update({key:settlement_candidates[key] for key in
            ("16","17","19","20","23","25d","26","27a","28","29","30","31","32","33","34","35a","36","37","38")})
    return {"form1040":calculated,"schedules":schedules}
