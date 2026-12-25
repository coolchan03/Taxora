"""Fail-closed return-package envelope built on the copy selector."""

from .copies import _PAGE_KIND_COPIES, build_copies
from .diagnostics import DiagnosticError, make
from .filing_readiness import ReviewGateInputError, evaluate_case


class PackageAssemblyError(DiagnosticError):
    """A return package cannot be assembled from the supplied print model."""


def _refused(line, message, fix):
    raise PackageAssemblyError(make("blocker", "Return package", line, message, fix))


def assemble_package(*, form, tax_year, model, fileable=False):
    """Return a validated package envelope and three copy selections.

    This does not claim that page bodies are official IRS PDFs.  It provides
    the common identity, ordering, audience, and filing-state contract that
    official form adapters must satisfy before they can be attached later.
    """
    if not isinstance(form, str) or not form.strip():
        _refused("form", "A return package requires a form identifier.",
                 "Provide the verified primary form identifier before assembly.")
    if type(tax_year) is not int or tax_year < 2010:
        _refused("tax year", "Return package tax year is invalid.",
                 "Provide a supported integer tax year for the package.")
    if type(fileable) is not bool:
        _refused("filing state", "Return package fileable state must be true or false.",
                 "Set fileable explicitly after review is complete.")
    if fileable:
        _refused("filing state", "This package assembler cannot establish complete return coverage or filing eligibility.",
                 "Assemble this as a draft; a separate authorized filing workflow must verify every return source and requirement.")
    if not isinstance(model, dict) or not isinstance(model.get("pages"), list):
        _refused("pages", "Return package print model must contain a pages list.",
                 "Provide the reviewed pages before assembling copies.")
    if model.get("return_complete") is True or model.get("coverage_verified") is True:
        _refused("coverage", "The generic package envelope cannot certify return completeness or coverage.",
                 "Use the envelope only for a draft; completeness requires a separate verified return-coverage workflow.")
    page_ids = []
    for page in model["pages"]:
        if not isinstance(page, dict):
            _refused("pages", "Every return package page must be an object.",
                     "Provide page objects with stable IDs and page kinds.")
        page_id = page.get("id")
        if not isinstance(page_id, str) or not page_id.strip():
            _refused("pages", "Every return package page requires a stable ID.",
                     "Assign a non-empty stable ID to each page before assembly.")
        if page_id in page_ids:
            _refused("pages", f"Return package page ID {page_id!r} is duplicated.",
                     "Give each package page a unique stable ID before assembly.")
        page_ids.append(page_id)
        if page.get("kind") not in _PAGE_KIND_COPIES:
            _refused(page_id, "Return package page kind is unsupported.",
                     "Use return, schedule, or diagnostic for each package page.")
    if "attachments" in model and not isinstance(model["attachments"], list):
        _refused("attachments", "Return package print model attachments must be a list.",
                 "Provide reviewed package attachments as a list before assembly.")
    return_pages = [page for page in model["pages"]
                    if isinstance(page, dict) and page.get("kind") == "return"]
    if not return_pages:
        _refused("primary return", "Return package has no primary return page.",
                 "Add the verified primary return page before assembly.")
    try:
        copies = build_copies(model)
    except DiagnosticError:
        raise
    except ValueError as exc:
        _refused("copy model", str(exc),
                 "Correct the page and attachment identity/audience data before assembly.")
    return {"schema": "taxora/return-package/1", "form": form.strip(),
            "tax_year": tax_year, "fileable": fileable,
            "copies": copies, "return_complete": False}


_SCHEDULE_ATTACHMENTS = {
    "schedule1_income": "Schedule 1", "schedule2": "Schedule 2",
    "schedule3": "Schedule 3", "schedule_a": "Schedule A",
    "schedule_b": "Schedule B", "schedule_c": "Schedule C",
    "schedule_d": "Schedule D", "form8949": "Form 8949",
    "schedule_e": "Schedule E", "schedule_se": "Schedule SE",
}


def _canonical_digest(value):
    import hashlib
    import json
    try:
        raw = json.dumps(value, sort_keys=True, separators=(",", ":"),
                         ensure_ascii=False, allow_nan=False).encode("utf-8")
    except (TypeError, ValueError) as exc:
        _refused("reviewed sources", "Reviewed schedule data is not canonical JSON.",
                 "Recompute the reviewed schedule result using JSON-safe values.")
    return hashlib.sha256(raw).hexdigest()


def _gate_identity(value, fallback):
    return value.strip() if isinstance(value, str) and value.strip() else fallback


def assemble_2025_1040_draft_package(result, *, current_input_digest=None,
                                     reviewed_source_digests=None, review=None,
                                     fileable=False):
    """Build a deterministic, always non-fileable 2025 Form 1040 draft package.

    Every attached schedule must be present in the calculation's reviewed
    schedule map, bound to the current return input digest, and have its
    canonical result digest supplied. This is integrity binding,
    not reviewer authentication or proof of filing eligibility.

    The returned manifest includes the unified filing-readiness report for the
    underlying return result, its required schedules and the optional reviewer
    sign-off ``review``. The package itself stays a draft: partial coverage is
    always reported separately and this builder never marks it fileable. Asking
    for ``fileable=True`` is refused with a readiness or coverage diagnostic.
    """
    import re
    from decimal import Decimal, InvalidOperation
    from .attachment_catalog import attachment_metadata

    if (type(result) is not dict or result.get("form") != "1040"
            or type(result.get("tax_year")) is not int or result["tax_year"] != 2025
            or result.get("jurisdiction") not in (None, "US")
            or type(result.get("lines")) is not dict):
        _refused("return identity", "A reviewed 2025 federal Form 1040 result is required.",
                 "Recalculate the current 2025 Form 1040 before building its package.")
    if type(fileable) is not bool:
        _refused("filing state", "Return package fileable state must be true or false.",
                 "Set fileable to false for a draft package.")
    if result.get("can_file") is True or result.get("stale") is True or result.get("unreviewed_sources"):
        _refused("review status", "The Form 1040 result is fileable, stale, or contains unreviewed sources.",
                 "Recalculate and review every source; the Agent 4 package path accepts draft results only.")
    current_digest = result.get("input_digest")
    if (not isinstance(current_digest, str) or not re.fullmatch(r"[0-9a-f]{64}", current_digest)
            or current_input_digest != current_digest):
        _refused("input digest", "The Form 1040 result is missing or stale against the current input digest.",
                 "Recalculate after edits and provide the matching current canonical input digest.")
    schedules = result.get("reviewed_schedules")
    if type(schedules) is not dict:
        _refused("reviewed schedules", "Reviewed schedules must be supplied as a mapping.",
                 "Review the required schedules and recalculate the return before assembly.")
    supplied_digests = reviewed_source_digests
    if type(supplied_digests) is not dict:
        _refused("reviewed sources", "Independent reviewed-schedule digest bindings are required.",
                 "Provide a current input digest and canonical result digest for every attached schedule.")
    if set(supplied_digests) != set(schedules):
        _refused("reviewed sources", "The reviewed-source inventory does not exactly match the schedule results.",
                 "Recalculate and bind each current schedule result once; remove stale or unmatched source entries.")

    rows = []
    for key, value in schedules.items():
        if key not in _SCHEDULE_ATTACHMENTS:
            _refused(key, "A reviewed schedule has no source-backed 2025 Form 1040 attachment mapping.",
                     "Add a verified attachment catalog mapping before package assembly.")
        if type(value) is not dict or not value:
            _refused(key, "Reviewed schedule result is missing or malformed.",
                     "Recompute and review this schedule before package assembly.")
        evidence = supplied_digests.get(key)
        if (type(evidence) is not dict or evidence.get("status") != "reviewed"
                or evidence.get("input_digest") != current_digest
                or evidence.get("result_digest") != _canonical_digest(value)
                or not re.fullmatch(r"[0-9a-f]{64}", str(evidence.get("result_digest", "")))):
            _refused(key, "Schedule review evidence is absent, stale, or does not match the current result.",
                     "Re-review the current schedule and provide matching input and result digests.")
        name = _SCHEDULE_ATTACHMENTS[key]
        metadata = attachment_metadata("1040", 2025, name)
        rows.append((metadata["order"], key, name, value, metadata))

    line_values = result["lines"]
    schedule1 = schedules.get("schedule1_income")
    if schedule1 is not None:
        try:
            posted = Decimal(str(line_values.get("8", "0")))
            reviewed = Decimal(str(schedule1["line8"]))
            ok = posted.is_finite() and reviewed.is_finite() and posted == reviewed
        except (KeyError, InvalidOperation, TypeError, ValueError):
            ok = False
        if not ok:
            _refused("Form 1040 line 8", "Form 1040 line 8 does not reconcile to reviewed Schedule 1 income.",
                     "Reconcile Schedule 1 line 10 to Form 1040 line 8 before assembly.")
    for schedule_key, schedule_line, return_line, title in (
        ("schedule2", "21", "23", "Form 1040 line 23"),
        ("schedule2", "3", "17", "Form 1040 line 17"),
        ("schedule3", "8", "20", "Form 1040 line 20"),
        ("schedule3", "15", "31", "Form 1040 line 31"),
    ):
        schedule = schedules.get(schedule_key)
        if schedule is not None:
            try:
                ok = Decimal(str(schedule[schedule_line])) == Decimal(str(line_values[return_line]))
            except (KeyError, InvalidOperation, TypeError, ValueError):
                ok = False
            if not ok:
                _refused(title, f"{title} does not reconcile to its reviewed schedule.",
                         "Reconcile the Form 1040 line to its reviewed schedule total before assembly.")
    schedule_b = schedules.get("schedule_b")
    if schedule_b is not None:
        for schedule_line, return_line, title in (
            ("line4", "2b", "Form 1040 line 2b"),
            ("line6", "3b", "Form 1040 line 3b"),
        ):
            try:
                ok = Decimal(str(schedule_b[schedule_line])) == Decimal(str(line_values[return_line]))
            except (KeyError, InvalidOperation, TypeError, ValueError):
                ok = False
            if not ok:
                _refused(title, f"{title} does not reconcile to reviewed Schedule B.",
                         "Reconcile the Form 1040 line to reviewed Schedule B before assembly.")

    from .form1040_print import render_lines, required_attachments
    try:
        render_lines(line_values)
        required_names = set(required_attachments(line_values))
    except (DiagnosticError, TypeError, ValueError) as exc:
        _refused("Form 1040 lines", f"Form 1040 print model is incomplete or invalid: {exc}",
                 "Correct the reviewed Form 1040 lines before assembling its draft package.")
    present_names = {row[2] for row in rows}
    missing = sorted(required_names - present_names)
    if "form8949" in schedules and "schedule_d" not in schedules:
        missing.append("Schedule D (required to reconcile Form 8949 into Form 1040 line 7a)")
    if missing:
        _refused("required attachments", f"Required reviewed attachments are missing: {', '.join(missing)}.",
                 "Review and attach each required schedule/form before package assembly.")

    rows.sort(key=lambda row: (row[0], row[1]))
    pages = [{"id": "form1040-2025-page-1", "kind": "return", "sequence": 0,
              "title": "Form 1040 (2025)", "body": dict(line_values)}]
    attachments = []
    for order, key, name, value, metadata in rows:
        identifier = f"schedule-{order:02d}-{key}"
        pages.append({"id": identifier + "-page-1", "kind": "schedule",
                      "sequence": order, "title": name + " (2025)",
                      "body": value, "source": metadata["source"]})
        attachments.append({"id": identifier, "name": name, "title": metadata["title"],
                            "audience": ["government", "client", "preparer"],
                            "sequence": order, "page_id": identifier + "-page-1",
                            "reviewed_result_digest": _canonical_digest(value)})
    diagnostics = result.get("diagnostics", [])
    if type(diagnostics) is not list:
        _refused("diagnostics", "Form 1040 diagnostics must be a list.",
                 "Recalculate the return with a structured diagnostic list.")
    for index, diagnostic in enumerate(diagnostics, start=1):
        pages.append({"id": f"diagnostic-{index}", "kind": "diagnostic",
                      "sequence": 1000 + index, "title": "Return diagnostic",
                      "body": diagnostic})
    # A present diagnostic is evidence that coverage or review remains partial.
    # Preserve it in the preparer copy and explicitly mark the envelope incomplete.
    pages.append({"id": "package-coverage-blocker", "kind": "diagnostic",
                  "sequence": 1000000, "title": "Package coverage blocker",
                  "body": {"code": "PACKAGE_NOT_FILEABLE", "severity": "error",
                           "message": "This reviewed-schedule package is a draft only. Full return coverage, official forms, reviewer authorization, and filing eligibility are not established."}})
    model = {"pages": pages, "attachments": attachments}
    copies = build_copies(model)
    # The readiness gate is computed on the return result and its attachments,
    # not on the package-level partial-coverage blocker. A clean gate means the
    # return evidence is ready for filing review; the package envelope below is
    # still a draft and remains non-fileable.
    try:
        readiness = evaluate_case(
            client_id=_gate_identity(result.get("client_id"), "draft-client"),
            return_id=_gate_identity(result.get("return_id"), "draft-return"),
            tax_year=2025,
            form="1040",
            result=result,
            required_attachments=sorted(required_names),
            attachments=attachments,
            review=review,
            unsupported_forms=(),
        )
    except (ReviewGateInputError, ValueError) as exc:
        _refused("filing readiness", f"The filing-readiness gate could not evaluate this package: {exc}",
                 "Correct the return result, schedule evidence and reviewer sign-off, then run the check again.")
    if fileable:
        if not readiness["fileable"] or readiness["blocker_count"]:
            _refused("filing state",
                     f"The filing-readiness gate blocks fileable status: {readiness['blocker_count']} blocker(s) remain.",
                     "Clear every readiness blocker, then use a complete return assembly for a fileable package.")
        _refused("filing state",
                 "This reviewed-schedule draft package cannot be marked fileable because full return coverage is not established.",
                 "Use a complete return assembly and filing workflow for a fileable package.")
    return {"schema": "taxora/return-package/2", "form": "1040", "tax_year": 2025,
            "fileable": False, "return_complete": False, "coverage": "partial",
            "copies": copies, "pages": pages, "attachments": attachments,
            "diagnostics": [p["body"] for p in pages if p["kind"] == "diagnostic"],
            "filing_readiness": readiness,
            "filing_readiness_digest": readiness["report_digest"]}
