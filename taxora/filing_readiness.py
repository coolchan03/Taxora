"""Unified review and filing-readiness gate at the headless level.

The gate takes a return result, diagnostics, required attachments and a review
sign-off, and returns a deterministic report. It is fail-closed: a return is
fileable only when there are zero blockers, no unsupported forms, every
required attachment is present, and a reviewer has signed off on the current
revision. A warning or information item does not block. This gate does not
submit an e-file and never sets ``can_efile`` true.

Every report is JSON-safe and carries a SHA-256 digest of its canonical
content. No taxpayer data is needed for the checks and nothing is persisted.
"""
from __future__ import annotations
from taxora.diagnostics import DiagnosticError

from copy import deepcopy
from hashlib import sha256
import json

from taxora.diagnostics import Diagnostic, DiagnosticError, Target, make, refuse
from taxora.filing_state import filing_state_for_report

SCHEMA = "taxora/filing-readiness/1"
SEVERITIES = ("blocker", "warning", "info")
OPEN_ITEM_KEYS = (
    "open_items",
    "unhandled_items",
    "unresolved_items",
    "missing_inputs",
    "errors",
    "unsupported_items",
)
RESULT_FAILURE_KEYS = ("return_complete", "coverage_verified")


class ReviewGateInputError(DiagnosticError):
    """A batch case or gate input is malformed and cannot be evaluated."""
    default_form = 'Filing-readiness gate'
    default_fix = 'Supply the review-gate input named in the message in the required list or tuple form.'


def _nonempty_text(value):
    return isinstance(value, str) and bool(value.strip())


def _text(value, field):
    if not _nonempty_text(value):
        raise refuse("Filing readiness", field, f"{field} must be a non-empty string.",
                     f"Enter a non-empty {field.replace('_', ' ')} and run the readiness check again.")
    return value.strip()


def _normalize_form(value):
    text = " ".join(str(value).split()).lower()
    if text.startswith("form "):
        text = text[5:].strip()
    return text


def _normalize_target(target):
    if target is None:
        return None
    if isinstance(target, Target):
        return target
    if isinstance(target, dict):
        screen = target.get("screen")
        field = target.get("field")
        if _nonempty_text(screen) and _nonempty_text(field):
            return Target(screen.strip(), field.strip())
    return None


def _coerce_diagnostic(item, *, default_form="Return", default_line="review"):
    """Turn an existing Diagnostic, dict or text item into a Diagnostic."""
    if isinstance(item, Diagnostic):
        return item
    if isinstance(getattr(item, "diagnostic", None), Diagnostic):
        return item.diagnostic
    if isinstance(item, dict):
        severity = item.get("severity", "blocker")
        form = item.get("form", default_form)
        line = item.get("line", default_line)
        message = item.get("message")
        fix = item.get("fix")
        if not _nonempty_text(message):
            raise refuse("Filing readiness", "diagnostic",
                         "A diagnostic object needs a non-empty message.",
                         "Add a message that names the issue.")
        if not _nonempty_text(fix):
            raise refuse("Filing readiness", "diagnostic",
                         "A diagnostic object needs a non-empty fix.",
                         "Add a fix that says how to clear the issue.")
        return make(severity, form, line, message, fix,
                    _normalize_target(item.get("target")))
    if isinstance(item, BaseException):
        text = " ".join(str(item).split()) or "The calculation refused this input."
        return make("blocker", default_form, default_line, text,
                    "Correct the input named in the message, then recalculate.")
    if _nonempty_text(item):
        text = " ".join(str(item).split())
        return make("blocker", default_form, default_line, text,
                    "Resolve this open item, then recalculate.")
    raise refuse("Filing readiness", "diagnostic",
                 "A diagnostic item must name an issue and a fix.",
                 "Use a Diagnostic, a mapping with message and fix, or non-empty text.")


def _as_diagnostics(values, *, default_form):
    if values is None:
        return []
    if isinstance(values, (Diagnostic, DiagnosticError)):
        return [_coerce_diagnostic(values, default_form=default_form)]
    if isinstance(values, (list, tuple)):
        return [_coerce_diagnostic(item, default_form=default_form) for item in values]
    raise refuse("Filing readiness", "diagnostics",
                 "Diagnostics must be a list of Diagnostic objects or plain text items.",
                 "Pass the diagnostics as a list.")


def _attachment_name(item):
    if isinstance(item, str):
        return item.strip()
    if isinstance(item, dict):
        for key in ("name", "title", "id"):
            if _nonempty_text(item.get(key)):
                return item[key].strip()
    return None


def _attachment_names(values, *, field):
    if values is None:
        return []
    if not isinstance(values, (list, tuple)):
        raise refuse("Filing readiness", field, f"{field} must be a list or tuple.",
                     f"Pass {field} as a list.")
    names = []
    seen = set()
    for item in values:
        name = _attachment_name(item)
        if name is None or not name:
            raise refuse("Filing readiness", field, f"Every item in {field} needs a name.",
                         f"Give every {field.replace('_', ' ')} item a name.")
        key = name.casefold()
        if key not in seen:
            seen.add(key)
            names.append(name)
    return names


def _review_blockers(review, result, form):
    """Return blockers for an absent, malformed or stale reviewer sign-off."""
    blockers = []
    if not isinstance(review, dict):
        blockers.append(make(
            "blocker", "Review", "sign-off",
            "No reviewer sign-off is attached to this return.",
            "Complete a reviewer sign-off naming the reviewer, date and current revision."))
        return blockers
    if review.get("reviewed") is not True:
        blockers.append(make(
            "blocker", "Review", "sign-off",
            "This return has not been marked reviewed.",
            "Complete the reviewer review and record reviewed=true for the current revision."))
    if not _nonempty_text(review.get("reviewer")):
        blockers.append(make(
            "blocker", "Review", "reviewer",
            "The reviewer sign-off does not name the reviewer.",
            "Enter the reviewer's name on the sign-off."))
    if not _nonempty_text(review.get("reviewed_at")):
        blockers.append(make(
            "blocker", "Review", "reviewed_at",
            "The reviewer sign-off does not give a review date or timestamp.",
            "Record when the reviewer signed off."))
    if result is not None:
        result_revision = result.get("revision", result.get("revision_id"))
        if result_revision is not None:
            if review.get("revision") is None:
                blockers.append(make(
                    "blocker", "Review", "revision",
                    "The reviewer sign-off does not identify the return revision it covers.",
                    "Record the current return revision on the reviewer sign-off."))
            elif review.get("revision") != result_revision:
                blockers.append(make(
                    "blocker", "Review", "revision",
                    "The reviewer sign-off belongs to a different return revision.",
                    "Reload the current revision and review it again."))
        result_digest = result.get("snapshot_digest", result.get("digest"))
        review_digest = review.get("snapshot_digest", review.get("revision_digest"))
        if result_digest is not None and review_digest is not None and review_digest != result_digest:
            blockers.append(make(
                "blocker", "Review", "snapshot_digest",
                "The reviewer sign-off belongs to different return content.",
                "Review the current return content and record its digest on the sign-off."))
    return blockers


def _result_blockers(result, *, form, tax_year, client_id, return_id, form_label):
    blockers = []
    if not isinstance(result, dict):
        raise refuse("Filing readiness", "result",
                     "A return result must be a dict for the filing gate.",
                     "Calculate the return and pass its result mapping.")
    if "tax_year" in result and result.get("tax_year") != tax_year:
        blockers.append(make(
            "blocker", form_label, "tax year",
            "The return result tax year does not match the filing case.",
            f"Recalculate the return for tax year {tax_year}."))
    if "form" in result and result.get("form") is not None:
        if _normalize_form(result.get("form")) != _normalize_form(form):
            blockers.append(make(
                "blocker", form_label, "form",
                "The return result form does not match the filing case.",
                f"Use the {form} result for this filing case."))
    if "client_id" in result and result.get("client_id") is not None and result.get("client_id") != client_id:
        blockers.append(make(
            "blocker", form_label, "client",
            "The return result belongs to a different client.",
            "Reload the selected client's return and recalculate."))
    if "return_id" in result and result.get("return_id") is not None and result.get("return_id") != return_id:
        blockers.append(make(
            "blocker", form_label, "return",
            "The return result belongs to a different return.",
            "Reload the selected return and recalculate."))
    if "component_reconciled" in result and result.get("component_reconciled") is not True:
        blockers.append(make(
            "blocker", form_label, "reconciliation",
            "The return components do not reconcile.",
            "Resolve the component differences reported by the calculation, then recalculate."))
    for key in RESULT_FAILURE_KEYS:
        if key in result and result.get(key) is not True:
            blockers.append(make(
                "blocker", form_label, "completeness",
                f"The calculation does not verify {key.replace('_', ' ')}.",
                "Complete every required return part and rerun the readiness check."))
    for key in OPEN_ITEM_KEYS:
        value = result.get(key)
        if value is None:
            continue
        if isinstance(value, (list, tuple)):
            label = key.replace("_", " ")
            for item in value:
                blockers.append(_coerce_diagnostic(item, default_form=form_label, default_line=label))
        elif value:
            blockers.append(make(
                "blocker", form_label, key.replace("_", " "),
                f"The result reports {key.replace('_', ' ')}: {value}",
                "Clear this open item in the return and recalculate."))
    diagnostics = result.get("diagnostics")
    if diagnostics is not None:
        if not isinstance(diagnostics, (list, tuple)):
            blockers.append(make(
                "blocker", form_label, "diagnostics",
                "The calculation returned diagnostics in an unsupported form.",
                "Return diagnostics as a list and rerun the readiness check."))
        else:
            blockers.extend(_as_diagnostics(diagnostics, default_form=form_label))
    return blockers


def _group_diagnostics(diagnostics):
    grouped = {severity: {} for severity in SEVERITIES}
    for item in diagnostics:
        by_form = grouped[item.severity].setdefault(item.form, {})
        by_form.setdefault(item.line, []).append(item.message)
    return grouped


def _sort_key(item):
    return (SEVERITIES.index(item.severity), item.form.casefold(), item.line.casefold(),
            item.message.casefold(), item.fix.casefold())


def _diagnostic_dict(item):
    return {
        "severity": item.severity,
        "form": item.form,
        "line": item.line,
        "message": item.message,
        "fix": item.fix,
        "target": item.target.as_dict() if item.target is not None else None,
        "text": item.text(),
    }


def _canonical_digest(value):
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"),
                     ensure_ascii=False, allow_nan=False).encode("utf-8")
    return sha256(raw).hexdigest()


def _checklist(*, identity_ok, calculation_ok, unsupported_ok, attachments_ok,
               review_ok, blockers_ok, attachments_detail, review_detail):
    return [
        {"id": "identity", "label": "Return identity and tax year match the case", "ok": identity_ok,
         "detail": "Client, return, form and tax year agree." if identity_ok else "Fix the identity mismatch before filing."},
        {"id": "calculation", "label": "Calculation reconciled with no open items", "ok": calculation_ok,
         "detail": "No calculation open items." if calculation_ok else "Resolve calculation blockers and recalculate."},
        {"id": "unsupported_forms", "label": "No unsupported forms or items are present", "ok": unsupported_ok,
         "detail": "Every included form is supported." if unsupported_ok else "Remove or complete unsupported forms."},
        {"id": "attachments", "label": "Every required attachment is present", "ok": attachments_ok,
         "detail": attachments_detail},
        {"id": "review", "label": "Reviewer sign-off is complete for this revision", "ok": review_ok,
         "detail": review_detail},
        {"id": "blockers", "label": "No blocking diagnostics remain", "ok": blockers_ok,
         "detail": "No blockers." if blockers_ok else "Clear every blocker listed in this report."},
    ]


def _base_report(*, client_id, return_id, tax_year, form):
    return {
        "schema": SCHEMA,
        "client_id": client_id,
        "return_id": return_id,
        "tax_year": tax_year,
        "form": form,
        "fileable": False,
        "can_efile": False,
        "status": "blocked",
        "summary": "Filing is blocked.",
        "blocker_count": 0,
        "warning_count": 0,
        "info_count": 0,
        "diagnostics": [],
        "blockers": [],
        "warnings": [],
        "info": [],
        "groups": {severity: {} for severity in SEVERITIES},
        "checklist": [],
    }


def _finalize(report, diagnostics):
    ordered = sorted(diagnostics, key=_sort_key)
    unique = []
    seen = set()
    for item in ordered:
        key = (item.severity, item.form, item.line, item.message, item.fix,
               item.target.screen if item.target else None,
               item.target.field if item.target else None)
        if key not in seen:
            seen.add(key)
            unique.append(item)
    serialized = [_diagnostic_dict(item) for item in unique]
    blockers = [row for row in serialized if row["severity"] == "blocker"]
    warnings = [row for row in serialized if row["severity"] == "warning"]
    info = [row for row in serialized if row["severity"] == "info"]
    report["diagnostics"] = serialized
    report["blockers"] = blockers
    report["warnings"] = warnings
    report["info"] = info
    report["blocker_count"] = len(blockers)
    report["warning_count"] = len(warnings)
    report["info_count"] = len(info)
    report["groups"] = _group_diagnostics(unique)
    report["fileable"] = not blockers
    report["status"] = "ready" if not blockers else "blocked"
    if not blockers:
        report["summary"] = "Ready for filing review; no blockers remain."
    elif len(blockers) == 1:
        report["summary"] = "Filing is blocked by 1 issue."
    else:
        report["summary"] = f"Filing is blocked by {len(blockers)} issues."
    unsigned = deepcopy(report)
    report["report_digest"] = _canonical_digest(unsigned)
    return report


def evaluate_case(*, client_id, return_id, tax_year, form, result=None,
                  diagnostics=(), required_attachments=(), attachments=(),
                  review=None, unsupported_forms=()):
    """Evaluate one return or workpaper case and return a readiness report.

    Required positional identity is the client, return, tax year and form.
    ``result`` must be a calculation result dict. ``diagnostics`` adds
    diagnostics from the caller; warnings and information items never block.
    A malformed case raises ValueError; missing evidence becomes a blocker.
    """
    client_id = _text(client_id, "client_id")
    return_id = _text(return_id, "return_id")
    form = _text(form, "form")
    if type(tax_year) is not int or not 2010 <= tax_year <= 2100:
        raise refuse("Filing readiness", "tax year",
                     "tax_year must be a whole year from 2010 through 2100.",
                     "Use the four-digit tax year of the return.")
    form_label = f"Form {form}" if not form.lower().startswith(("form ", "schedule ")) else form

    try:
        own_diagnostics = _as_diagnostics(diagnostics, default_form=form_label)
    except ValueError as exc:
        raise ReviewGateInputError(str(exc)) from None
    try:
        required = _attachment_names(required_attachments, field="required_attachments")
        provided = _attachment_names(attachments, field="attachments")
    except ValueError as exc:
        raise ReviewGateInputError(str(exc)) from None
    if isinstance(unsupported_forms, str) or unsupported_forms is None:
        raise ReviewGateInputError("unsupported_forms must be a list or tuple of form names.")
    try:
        unsupported = _attachment_names(unsupported_forms, field="unsupported_forms")
    except ValueError as exc:
        raise ReviewGateInputError(str(exc)) from None

    report = _base_report(client_id=client_id, return_id=return_id,
                          tax_year=tax_year, form=form)
    collected = list(own_diagnostics)

    result_ok = isinstance(result, dict)
    if not result_ok:
        collected.append(make(
            "blocker", form_label, "calculation",
            "No calculation result is attached to this return.",
            "Calculate the return and include its result before filing."))
    else:
        result_blockers = _result_blockers(
            result, form=form, tax_year=tax_year, client_id=client_id,
            return_id=return_id, form_label=form_label)
        collected.extend(result_blockers)
        result_unsupported = result.get("unsupported_forms")
        if result_unsupported is not None:
            if isinstance(result_unsupported, (list, tuple)):
                for name in result_unsupported:
                    if _nonempty_text(name) and name.strip().casefold() not in {
                            item.casefold() for item in unsupported}:
                        unsupported.append(name.strip())
            elif result_unsupported:
                collected.append(make(
                    "blocker", form_label, "unsupported forms",
                    "The calculation result reports unsupported forms.",
                    "Complete or remove the unsupported form and recalculate."))

    for name in unsupported:
        collected.append(make(
            "blocker", form_label, "unsupported form",
            f"{name} is not supported for filing.",
            f"Remove {name} from the return or complete its supported calculation."))

    present = {name.casefold(): name for name in provided}
    missing = [name for name in required if name.casefold() not in present]
    for name in missing:
        collected.append(make(
            "blocker", form_label, "attachments",
            f"Required attachment {name} is missing.",
            f"Attach {name} to the return package before filing."))

    review_issues = _review_blockers(review, result if result_ok else None, form_label)
    collected.extend(review_issues)

    identity_ok = not any(item.message in (
        "The return result tax year does not match the filing case.",
        "The return result form does not match the filing case.",
        "The return result belongs to a different client.",
        "The return result belongs to a different return.") for item in collected)
    calculation_ok = not any(item.form == form_label and item.line in {
        "calculation", "reconciliation", "completeness", "diagnostics",
        "open items", "unhandled items", "unresolved items", "missing inputs",
        "errors", "unsupported items"} for item in collected)
    unsupported_ok = not unsupported
    attachments_ok = not missing
    review_ok = not review_issues
    blockers_ok = not any(item.severity == "blocker" for item in collected)
    attachments_detail = ("All required attachments are present."
                          if attachments_ok else "Missing: " + ", ".join(missing) + ".")
    review_detail = ("Reviewer sign-off is complete."
                     if review_ok else "Complete the reviewer sign-off for the current revision.")
    report["checklist"] = _checklist(
        identity_ok=identity_ok, calculation_ok=calculation_ok,
        unsupported_ok=unsupported_ok, attachments_ok=attachments_ok,
        review_ok=review_ok, blockers_ok=blockers_ok,
        attachments_detail=attachments_detail, review_detail=review_detail)
    other_blockers_ok = not any(item.severity == "blocker" and item.form != "Review"
                                for item in collected)
    report["filing_state"] = filing_state_for_report(report["checklist"], has_calculation=result_ok,
                                                      blockers_ok=other_blockers_ok)
    return _finalize(report, collected)


def _error_report(raw, exc):
    client_id = raw.get("client_id") if isinstance(raw, dict) else None
    return_id = raw.get("return_id") if isinstance(raw, dict) else None
    tax_year = raw.get("tax_year") if isinstance(raw, dict) else None
    form = raw.get("form") if isinstance(raw, dict) else None
    client_id = client_id if _nonempty_text(client_id) else "unknown-client"
    return_id = return_id if _nonempty_text(return_id) else "unknown-return"
    form = form if _nonempty_text(form) else "Return"
    tax_year = tax_year if type(tax_year) is int else 0
    report = _base_report(client_id=client_id.strip(), return_id=return_id.strip(),
                          tax_year=tax_year, form=form.strip())
    item = make(
        "blocker", "Filing readiness", "case",
        "The preflight case could not be evaluated: " + str(exc),
        "Correct the case input and rerun the preflight.")
    report["checklist"] = _checklist(
        identity_ok=False, calculation_ok=False, unsupported_ok=False,
        attachments_ok=False, review_ok=False, blockers_ok=False,
        attachments_detail="Case not evaluated.", review_detail="Case not evaluated.")
    report["filing_state"] = filing_state_for_report(report["checklist"], has_calculation=False)
    return _finalize(report, [item])


def batch_preflight(cases):
    """Evaluate many return cases and return one deterministic batch report.

    Each case is a mapping of keyword arguments for :func:`evaluate_case`.
    A malformed case becomes a blocked report with a case diagnostic; it never
    disappears from the batch and never makes the batch ready. Duplicate
    client/return/year/form keys are refused because one return would otherwise
    be counted twice.
    """
    if isinstance(cases, (str, bytes)) or not isinstance(cases, (list, tuple)):
        raise ReviewGateInputError("cases must be a list or tuple of case mappings.")
    results = []
    keys = set()
    for raw in cases:
        if not isinstance(raw, dict):
            report = _error_report(raw, "Each case must be a mapping.")
            results.append(report)
            continue
        case = dict(raw)
        try:
            key = (str(case.get("client_id", "")).strip(), str(case.get("return_id", "")).strip(),
                   case.get("tax_year"), str(case.get("form", "")).strip().casefold())
            if key in keys:
                raise ReviewGateInputError(
                    "Duplicate preflight case for the same client, return, year and form.")
            keys.add(key)
            report = evaluate_case(**case)
        except (TypeError, ValueError, ReviewGateInputError) as exc:
            report = _error_report(case, exc)
        results.append(report)
    results.sort(key=lambda row: (
        row["client_id"].casefold(), row["return_id"].casefold(),
        row["tax_year"] if isinstance(row["tax_year"], int) else 0,
        row["form"].casefold()))
    ready = bool(results) and all(row["fileable"] for row in results)
    report = {
        "schema": "taxora/filing-readiness-batch/1",
        "ready": ready,
        "status": "ready" if ready else ("empty" if not results else "blocked"),
        "case_count": len(results),
        "ready_count": sum(1 for row in results if row["fileable"]),
        "blocked_count": sum(1 for row in results if not row["fileable"]),
        "blocker_count": sum(row["blocker_count"] for row in results),
        "warning_count": sum(row["warning_count"] for row in results),
        "cases": results,
        "summary": ("No returns were supplied for preflight." if not results else
                    f"{sum(1 for row in results if row['fileable'])} of {len(results)} returns are ready; "
                    f"{sum(row['blocker_count'] for row in results)} blockers remain."),
    }
    unsigned = deepcopy(report)
    report["report_digest"] = _canonical_digest(unsigned)
    return report
