"""Reviewed 2025 Form 8960 and Schedule 2 to Form 1040 wiring."""
from taxora.diagnostics import DiagnosticError, make
from taxora.money import money
from .form1040_chain import chain
from .individual_schedules_2_3 import review_schedule_record, schedule2


class Form1040NIITWiringError(DiagnosticError):
    """Form 8960/ Schedule 2 mismatch with a line-specific repair."""


def _refused(line,message,fix):
    raise Form1040NIITWiringError(make("blocker","Form 1040",line,message,fix))


def bind_form1040_niit(lines,niit_result=None,schedule_record=None,form5329_result=None,form6251_result=None):
    """Bind reviewed Forms 5329, 6251, and 8960 to Schedule 2 and Form 1040.

    MAGI must equal Form 1040 AGI in this ordinary domestic individual path;
    special MAGI additions and nonresident cases remain outside its scope.
    """
    if niit_result is None and schedule_record is None and form5329_result is None and form6251_result is None:
        return {"form1040":chain(lines),"schedules":None}
    base=chain(lines)
    schedules={}
    schedule2_input=None
    has_schedule2=False
    if schedule_record is not None:
        if type(schedule_record) is not dict:
            _refused("Schedule 2","Reviewed Schedule 2/3 data must be an object.","Provide reviewed Schedule 2 and Schedule 3 line maps.")
        if not schedule_record:
            _refused("Schedule 2/3","Reviewed schedule data cannot be empty.","Provide a reviewed Schedule 2 or Schedule 3 line map.")
        remaining=dict(schedule_record)
        has_schedule2="schedule2" in remaining
        schedule2_input=remaining.pop("schedule2",None)
        if has_schedule2 and type(schedule2_input) is not dict:
            _refused("Schedule 2","Reviewed Schedule 2 lines must be an object.","Provide a reviewed Schedule 2 line map.")
        if remaining:schedules=review_schedule_record(remaining)
    if form5329_result is not None and type(form5329_result) is not dict:
        _refused("Schedule 2 line 8","Reviewed Form 5329 result must be an object.","Recompute Form 5329 before calculating Schedule 2.")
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
    if form5329_result is not None or has_schedule2:
        merged_5329={}
        if form5329_result is not None:
            for key,value in form5329_result.items():
                if isinstance(value,dict):merged_5329.update(value)
                elif key in ("4","8","17","25","33","41","49","51","55"):
                    merged_5329[key]=value
        schedules["schedule2"]=schedule2(schedule2_input or {},
            form5329=merged_5329 if form5329_result is not None else None)
    if "schedule2" not in schedules:
        return {"form1040":base,"schedules":schedules or None}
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
    final_lines=dict(lines);final_lines["17"]=f"{schedule2_line3:.2f}";final_lines["23"]=f"{total:.2f}"
    calculated=chain(final_lines)
    calculated["17"]=f"{schedule2_line3:.2f}"
    calculated["23"]=f"{total:.2f}"
    return {"form1040":calculated,"schedules":schedules}
