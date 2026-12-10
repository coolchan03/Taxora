"""Strict bridge for reviewed Schedule 1 income to Form 1040 line 8.

Only reconciled Schedule C/E/Form 4797 income, Form 461 line 8p, and Form 172
line 8a candidates are composed. Unsupported or unlinked Form 461 sources fail
closed; this bridge never admits a return for filing.
"""
from taxora.diagnostics import DiagnosticError, make
from taxora.money import money
from .individual_payroll import digest
from .source_registry import require_verified

_SOURCE=require_verified("f1040s1",2025)


class Schedule1WiringError(DiagnosticError):
    """Located refusal while composing reviewed Schedule 1 income."""


def _refused(message, fix):
    raise Schedule1WiringError(make("blocker", "Form 1040", "8 / Schedule 1",
        message, fix))


def _reviewed_calculation(record, review_record, label):
    if type(record) is not dict or set(record)!={"questionnaire","source_digest"}:
        _refused(f"{label} is not bound to its reviewed questionnaire.",
            f"Recalculate {label} from its exact reviewed questionnaire and digest.")
    questionnaire=record["questionnaire"]
    if type(questionnaire) is not dict or digest(questionnaire)!=record["source_digest"]:
        _refused(f"{label} reviewed input digest is stale or altered.",
            f"Recalculate {label} from its exact reviewed questionnaire and digest.")
    try:
        result=review_record(record)
    except DiagnosticError:
        raise
    if not result["component_reconciled"]:
        _refused(f"{label} source controls are unreconciled.",
            f"Resolve all reviewed source controls for {label} before posting Schedule 1.")
    return result


def bind_schedule_c_e(lines, schedule_c_result=None, schedule_e_result=None, income_result=None,
                      form4797_result=None, schedule_d_result=None, form461_result=None,
                      form172_result=None,form461_record=None,form172_record=None):
    """Reconcile supported Schedule 1 sources and compose Form 1040 line 8."""
    if (schedule_c_result is None and schedule_e_result is None and form4797_result is None
            and form461_result is None and form172_result is None):
        return None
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
        income_lines=None
        if income_result is not None:
            income_lines=income_result["1040_line_candidates"]
            sources["other_schedule1_line8_sources"]=money(income_lines["8"])
        ordinary_gain=money("0")
        if form4797_result is not None:
            if type(form4797_result) is not dict:
                raise ValueError("Form 4797 result must be an object.")
            form4797_lines=form4797_result["part1_2"]["lines"]
            ordinary_gain=money(form4797_lines["18b"])
            long_term_gain=money(form4797_result["part1_2"]["schedule_d_long_term_gain"])
            if long_term_gain:
                try:
                    schedule_d_line11=money(schedule_d_result["carry_in_lines"]["11"])
                except (KeyError,TypeError,ValueError):
                    _refused("Form 4797 line 9 must be posted to Schedule D line 11 before using its line 18b amount.",
                        "Recompute Schedule D with Form 4797 line 9 on its line 11 carry-in.")
                if schedule_d_line11!=long_term_gain:
                    _refused("Schedule D line 11 differs from Form 4797 line 9.",
                        "Reconcile the Form 4797 section 1231 gain to Schedule D line 11.")
            sources["form4797_line18b"]=ordinary_gain
    except DiagnosticError:
        raise
    except (KeyError,TypeError,ValueError):
        _refused("Reviewed Schedule 1 source results are missing valid line amounts.",
            "Recompute the reviewed Schedule C, Schedule E, Form 4797, and income workpapers.")

    line8p=money("0")
    if form172_result is not None and form461_result is None:
        _refused("Form 172 NOL continuity requires its linked Form 461 workpaper.",
            "Recompute Form 172 with the same reviewed Form 461 source.")
    if form461_result is not None:
        try:
            from .excess_business_loss import review_record as review_form461
            form461_fresh=_reviewed_calculation(form461_record,
                review_form461,"Form 461")
            if form461_fresh!=form461_result:
                _refused("Form 461 calculated result was altered after review.",
                    "Recalculate Form 461 from its exact reviewed questionnaire and digest.")
            line_candidates=form461_fresh["line_candidates"]
            if type(line_candidates) is not dict:
                raise ValueError
        except DiagnosticError:
            raise
        except (KeyError,TypeError,ValueError):
            _refused("Form 461 result is missing reviewed line candidates.",
                "Recalculate the reviewed Form 461 before posting Schedule 1.")
        if income_result is None or income_lines is None:
            _refused("Form 461 requires an independently reviewed Form 1040 income inventory.",
                "Complete the reviewed income workpaper before applying Form 461.")
        if money(income_lines["8"])!=money("0"):
            _refused("Other Form 1040 line 8 income is not itemized separately from Form 461/Form 172 sources.",
                "Classify and reconcile each additional Schedule 1 source before combining it with line 8a or 8p.")
        if any(form461_fresh.get(k)!=income_result.get(k) for k in
               ("client_id","revision_id","filing_status")):
            _refused("Form 461 and the reviewed income workpaper have different return identity.",
                "Reconcile the taxpayer, filing status, and revision before posting Schedule 1.")
        if money(line_candidates["2"])!=sources.get("schedule_c_line31",money("0")):
            _refused("Form 461 line 2 differs from reviewed Schedule C line 31.",
                "Reconcile Form 461 line 2 to the reviewed Schedule C result.")
        if money(line_candidates["5"])!=sources.get("schedule_e_line41",money("0")):
            _refused("Form 461 line 5 differs from reviewed Schedule E line 41.",
                "Reconcile Form 461 line 5 to the reviewed Schedule E result.")
        if money(line_candidates["3"])!=money(income_lines["7a"]):
            _refused("Form 461 line 3 differs from reviewed Form 1040 line 7a.",
                "Reconcile Form 461 line 3 to the complete reviewed capital-gain source.")
        if "7a" in lines and money(lines["7a"])!=money(income_lines["7a"]):
            _refused("Form 1040 line 7a differs from the reviewed income workpaper.",
                "Reconcile the Form 1040 capital gain to the reviewed income inventory.")
        if money(line_candidates["4"])!=ordinary_gain:
            _refused("Form 461 line 4 differs from supported reviewed Schedule 1 line 4 sources.",
                "Reconcile every Schedule 1 line 4 item; unsupported Form 4684 or other sources block posting.")
        if money(line_candidates["6"])!=money("0"):
            _refused("Form 461 line 6 farming income/loss is not linked to a reviewed Schedule F source.",
                "Reconcile Schedule F, its Form 461 line 6 amount, and the farming threshold allocation.")
        if money(line_candidates["8"])!=money("0"):
            _refused("Form 461 line 8 other business items are not linked to reviewed return sources.",
                "Reconcile each Form 461 line 8 item to its supported Schedule 1 source.")
        if form172_result is None:
            _refused("Form 172 review is required to prove the Schedule 1 line 8a NOL amount.",
                "Complete and reconcile Form 172, including an explicit zero deduction, before posting Form 461.")
        try:
                from .individual_nol import review_record as review_form172
                form172_fresh=_reviewed_calculation(form172_record,
                    review_form172,"Form 172")
                if form172_fresh!=form172_result:
                    _refused("Form 172 calculated result was altered after review.",
                        "Recalculate Form 172 from its exact reviewed questionnaire and digest.")
                if any(form172_fresh.get(k)!=form461_fresh.get(k) for k in
                       ("client_id","return_id","revision_id","filing_status")):
                    _refused("Form 172 and Form 461 return identities differ.",
                        "Reconcile taxpayer, return, filing status, and revision across both workpapers.")
                if form172_fresh["source_digests"]["form461_digest"]!=form461_fresh["input_digest"]:
                    _refused("Form 172 is not bound to the exact reviewed Form 461 digest.",
                        "Recompute Form 172 using the current Form 461 questionnaire and digest.")
                nol_outputs=form172_fresh["outputs"]
                line8a=money(nol_outputs["schedule1_line8a_candidate"])
                if line8a>0 or money(form172_fresh["line_candidates"]["23"])!=-line8a:
                    _refused("Form 172 line 23 and Schedule 1 line 8a do not reconcile in sign or amount.",
                        "Use the positive Form 172 deduction amount and its negative Schedule 1 line 8a amount.")
                if "8a" in lines and money(lines["8a"])!=line8a:
                    _refused("Direct Schedule 1 line 8a differs from reviewed Form 172.",
                        "Post the reviewed prior NOL deduction exactly once on Schedule 1 line 8a.")
                sources["form172_line8a"]=line8a
                if money(nol_outputs["schedule1_line8p_candidate"])!=money(
                        form461_fresh["outputs"]["schedule1_line8p_candidate"]):
                    _refused("Form 172 line 8p differs from Form 461.",
                        "Reconcile the excess-business-loss adjustment across Form 461 and Form 172.")
        except DiagnosticError:
            raise
        except (KeyError,TypeError,ValueError):
            _refused("Form 172 is missing or stale against reviewed Form 461.",
                "Recompute Form 172 and reconcile its exact source digest and line 8a candidate.")
        line8p=money(form461_fresh["outputs"]["schedule1_line8p_candidate"])
        if line8p<0:
            _refused("Form 461 line 8p adjustment cannot be negative.",
                "Recompute Form 461 line 16 and report its positive excess-loss amount.")
        sources["form461_line8p"]=line8p
    elif form172_result is not None:
        _refused("Form 172 NOL continuity requires its linked Form 461 workpaper.",
            "Recompute Form 172 with the same reviewed Form 461 source.")

    if form461_result is None and any(sources.get(k,money("0"))<0 for k in
                                      ("schedule_c_line31","schedule_e_line41")):
        _refused("Schedule C/E losses require reviewed loss limitations and Form 461.",
            "Complete at-risk, passive-loss, and Form 461 workpapers before Form 1040 posting.")
    total=sum(sources.values(),money("0"))
    stated=money(lines.get("8","0.00"))
    if income_result is not None:
        try:
            income_line8=money(income_lines["8"])
        except (KeyError,TypeError,ValueError):
            _refused("Reviewed income workpaper is missing its Form 1040 line 8 inventory.",
                "Recompute the reviewed income workpaper with a complete Schedule 1 source inventory.")
        if income_line8!=sources.get("other_schedule1_line8_sources",money("0")):
            _refused("Reviewed income line 8 source inventory is inconsistent.",
                "Reconcile the reviewed Schedule 1 other-income inventory before line 8 posting.")
    if stated not in (money("0"),total):
        _refused("Form 1040 line 8 differs from the complete supported Schedule 1 bridge total.",
            "Reconcile Schedule 1 lines 3 through 8, including all reviewed sources and loss limitations.")
    return {"schema":"taxora/schedule1-income-bridge/1","tax_year":2025,
        "line4":f"{ordinary_gain:.2f}","line8":f"{total:.2f}",
        "source_line_candidates":{k:f"{v:.2f}" for k,v in sources.items()},
        "source":{"form":_SOURCE.url,"sha256":_SOURCE.sha256},
        "can_finalize":False,"can_file":False,"can_efile":False}
