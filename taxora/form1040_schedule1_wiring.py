"""Strict bridge for reviewed Schedule C/E positive income to Form 1040 line 8.

Other Schedule 1 components are not inferred. The supported Schedule C/E total
must match line 8 exactly; loss cases are refused until their applicable
limitations have been reconciled.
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


def bind_schedule_c_e(lines, schedule_c_result=None, schedule_e_result=None, income_result=None):
    """Reconcile Schedule C line 31 and Schedule E line 41 to Schedule 1 line 10."""
    if schedule_c_result is None and schedule_e_result is None:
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
        total=sum(sources.values(),money("0"))
        if any(value<0 for value in sources.values()):
            _refused("Schedule C/E losses need Form 461 and applicable passive or at-risk limitation reconciliation before Form 1040 posting.",
                "Complete the required loss-limitation workpapers, then reconcile the allowed Schedule 1 income total.")
        stated=money(lines.get("8","0.00"))
    except DiagnosticError:
        raise
    except (KeyError,TypeError,ValueError):
        _refused("Reviewed Schedule C/E results are missing valid line 31 or line 41 amounts.",
            "Recompute the reviewed Schedule C and Schedule E workpapers before Form 1040 posting.")
    if income_result is not None:
        try:
            income_line8=money(income_result["1040_line_candidates"]["8"])
        except (KeyError,TypeError,ValueError):
            _refused("Reviewed income workpaper is missing Form 1040 line 8.",
                "Recompute the income workpaper with its Schedule 1 additional-income total.")
        if income_line8!=total:
            _refused("Schedule C/E income differs from the reviewed Schedule 1/Form 1040 line 8 total.",
                "Reconcile all Schedule 1 additional-income sources to the reviewed line 8 total.")
    elif stated not in (money("0"),total):
        _refused("Direct Form 1040 line 8 differs from the reviewed Schedule C/E total.",
            "Reconcile Schedule C/E line 31/41 amounts and other Schedule 1 income before posting line 8.")
    return {"schema":"taxora/schedule1-income-bridge/1","tax_year":2025,
        "line8":f"{total:.2f}","source_line_candidates":{k:f"{v:.2f}" for k,v in sources.items()},
        "source":{"form":_SOURCE.url,"sha256":_SOURCE.sha256},
        "can_finalize":False,"can_file":False,"can_efile":False}
