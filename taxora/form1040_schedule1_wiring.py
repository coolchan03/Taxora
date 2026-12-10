"""Strict bridge for reviewed Schedule 1 income to Form 1040 line 8.

Other Schedule 1 components are not inferred. Schedule C/E losses require a
reconciled Form 461 result; Form 4797's long-term gain must be separately posted
to Schedule D before its ordinary line 18b amount can be used here.
"""
from taxora.diagnostics import DiagnosticError, make
from taxora.money import money
from .source_registry import require_verified

_SOURCE=require_verified("f1040s1",2025)


class Schedule1WiringError(DiagnosticError):
    """Located refusal while composing reviewed Schedule C/E income."""


def _refused(message, fix):
    raise Schedule1WiringError(make("blocker", "Form 1040", "8 / Schedule 1",
        message, fix))


def bind_schedule_c_e(lines, schedule_c_result=None, schedule_e_result=None, income_result=None,
                      form4797_result=None, schedule_d_result=None, form461_result=None):
    """Reconcile supported Schedule 1 income and Form 461 line 8p to line 8."""
    if (schedule_c_result is None and schedule_e_result is None and form4797_result is None
            and form461_result is None):
        return None
    total=money("0")
    sources={}
    try:
        if schedule_c_result is not None:
            if type(schedule_c_result) is not dict:
                raise ValueError("Schedule C result must be an object.")
            sources["schedule_c_line31"]=money(schedule_c_result["line31"])
        if schedule_e_result is not None:
            if type(schedule_e_result) is not dict:
                raise ValueError("Schedule E result must be an object.")
            sources["schedule_e_line41"]=money(schedule_e_result["total"]["line41"])
        if form4797_result is not None:
            if type(form4797_result) is not dict:
                raise ValueError("Form 4797 result must be an object.")
            form4797_lines=form4797_result["part1_2"]["lines"]
            ordinary_gain=money(form4797_lines["18b"])
            long_term_gain=money(form4797_result["part1_2"]["schedule_d_long_term_gain"])
            if long_term_gain:
                try: schedule_d_line11=money(schedule_d_result["carry_in_lines"]["11"])
                except (KeyError,TypeError,ValueError):
                    _refused("Form 4797 line 9 must be posted to Schedule D line 11 before using its line 18b amount.",
                        "Recompute Schedule D with Form 4797 line 9 on its line 11 carry-in.")
                if schedule_d_line11!=long_term_gain:
                    _refused("Schedule D line 11 differs from Form 4797 line 9.",
                        "Reconcile the Form 4797 section 1231 gain to Schedule D line 11.")
            sources["form4797_line18b"]=ordinary_gain
        schedule_c_total=sources.get("schedule_c_line31",money("0"))
        schedule_e_total=sources.get("schedule_e_line41",money("0"))
        if form461_result is not None:
            if type(form461_result) is not dict or form461_result.get("component_reconciled") is not True:
                _refused("Form 461 loss limitations are missing or unreconciled.",
                    "Reconcile the reviewed Form 461 source controls before posting Schedule 1 line 8p.")
            line_candidates=form461_result["line_candidates"]
            outputs=form461_result["outputs"]
            if type(line_candidates) is not dict or type(outputs) is not dict:
                raise ValueError("Form 461 result is missing reconciled line candidates.")
            if (money(line_candidates["2"])!=schedule_c_total
                    or money(line_candidates["5"])!=schedule_e_total):
                _refused("Form 461 lines 2 and 5 differ from the reviewed Schedule C/E results.",
                    "Reconcile Form 461 business-loss sources to Schedule C line 31 and Schedule E line 41.")
            excess_business_loss=money(outputs["schedule1_line8p_candidate"])
            if excess_business_loss<0:
                _refused("Form 461 line 8p adjustment cannot be negative.",
                    "Recompute Form 461 line 16 and use its positive excess-loss adjustment.")
            sources["form461_line8p"]=excess_business_loss
        total=sum(sources.values(),money("0"))
        if any(sources.get(key,money("0"))<0 for key in ("schedule_c_line31","schedule_e_line41")):
            if form461_result is None:
                _refused("Schedule C/E losses need Form 461 and applicable passive or at-risk limitation reconciliation before Form 1040 posting.",
                    "Complete the required loss-limitation workpapers and Form 461, then reconcile the allowed Schedule 1 income total.")
        stated=money(lines.get("8","0.00"))
    except DiagnosticError:
        raise
    except (KeyError,TypeError,ValueError):
        _refused("Reviewed Schedule 1 source results are missing valid line amounts.",
            "Recompute the reviewed Schedule C, Schedule E, and Form 4797 workpapers before Form 1040 posting.")
    if income_result is not None:
        try:
            income_line8=money(income_result["1040_line_candidates"]["8"])
        except (KeyError,TypeError,ValueError):
            _refused("Reviewed income workpaper is missing Form 1040 line 8.",
                "Recompute the income workpaper with its Schedule 1 additional-income total.")
        if income_line8!=total:
            _refused("Reviewed Schedule 1 source totals differ from Form 1040 line 8.",
                "Reconcile all Schedule 1 additional-income sources to the reviewed line 8 total.")
    elif stated not in (money("0"),total):
        _refused("Direct Form 1040 line 8 differs from the reviewed Schedule 1 source totals.",
            "Reconcile Schedule C/E line 31/41 amounts and other Schedule 1 income before posting line 8.")
    return {"schema":"taxora/schedule1-income-bridge/1","tax_year":2025,
        "line4":f"{sources.get('form4797_line18b',money('0')):.2f}",
        "line8":f"{total:.2f}","source_line_candidates":{k:f"{v:.2f}" for k,v in sources.items()},
        "source":{"form":_SOURCE.url,"sha256":_SOURCE.sha256},
        "can_finalize":False,"can_file":False,"can_efile":False}
