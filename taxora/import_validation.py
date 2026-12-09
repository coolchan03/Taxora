"""Validate an Aera import proposal before it may be posted.

Every proposed value must trace to source evidence (document ID plus page or box),
the evidence must belong to the selected taxpayer and tax year, previously accepted
sources are detected, and an explicit approval must bind to the reviewed content digest.
Nothing here posts, persists, or calculates tax; the result only reports blockers.
"""
import re
from .diagnostics import DiagnosticError, make

_IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:/-]{0,199}\Z")
_DIGEST = re.compile(r"[0-9a-f]{64}\Z")


def _is_identifier(value):
    return isinstance(value, str) and _IDENTIFIER.fullmatch(value) is not None


def _blocker(form, line, message, fix):
    return make("blocker", form, line, message, fix)


def _refused(line, message, fix):
    raise DiagnosticError(_blocker("IMPORT", line, message, fix))


def _locator_ok(record):
    page, box = record.get("page"), record.get("box")
    if type(page) is int and page >= 1:
        return True
    return isinstance(box, str) and bool(box.strip())


def validate_import_proposal(result, *, expected_company_id, expected_taxpayer_id,
                             expected_tax_year, evidence, approval, prior_accepted=None):
    """Return {'postable', 'posted', 'blockers', ...}. Blockers are Diagnostic objects.

    evidence maps each original source split ID to {document_id, taxpayer_id, tax_year,
    and page (positive int) or box (text)}. prior_accepted is a set of
    (taxpayer_id, tax_year, document_id) tuples already accepted.
    """
    blockers = []
    if not isinstance(result, dict):
        _refused("proposal", "An import proposal must be a mapping produced by prepare_import.",
                 "Regenerate the import proposal from a valid Aera export.")
    required = {"schema_version", "status", "company_id", "tax_year", "content_digest", "import_key"}
    missing = required - result.keys()
    if missing:
        _refused("proposal", "Import proposal is missing required contract fields: " + ", ".join(sorted(missing)) + ".",
                 "Regenerate the proposal using the current Aera export contract.")
    if result.get("schema_version") != "aera-taxora/1.0":
        _refused("schema_version", "Unsupported import proposal schema version.",
                 "Regenerate the proposal using the current Aera-Taxora integration schema.")
    if type(expected_tax_year) is not int or not 1900 <= expected_tax_year <= 9999:
        _refused("tax_year", "Selected tax year must be a four-digit integer.",
                 "Select a valid tax year before reviewing this import.")
    if not _is_identifier(expected_company_id) or not _is_identifier(expected_taxpayer_id):
        _refused("identity", "Selected company and taxpayer IDs must be stable identifiers.",
                 "Select a valid client identity before reviewing this import.")
    prior = set() if prior_accepted is None else set(prior_accepted)
    evidence = {} if evidence is None else evidence
    if not isinstance(evidence, dict):
        _refused("evidence", "Evidence must map source split IDs to evidence records.",
                 "Provide an evidence mapping keyed by source split ID.")

    if result.get("status") == "duplicate":
        blockers.append(_blocker("IMPORT", "status",
            "Duplicate import: this export or content was already accepted.",
            "Do not re-import; review the existing accepted import instead."))
    elif result.get("status") != "review_required":
        blockers.append(_blocker("IMPORT", "status", "Import proposal is not in a reviewable state.",
            "Resolve preparation errors and regenerate the proposal."))

    if result.get("company_id") != expected_company_id or expected_taxpayer_id != expected_company_id:
        blockers.append(_blocker("IMPORT", "identity",
            "Proposal taxpayer does not match the selected taxpayer.",
            "Select the matching taxpayer or regenerate the proposal for it."))
    if result.get("tax_year") != expected_tax_year:
        blockers.append(_blocker("IMPORT", "tax_year",
            "Proposal tax year does not match the selected tax year.",
            "Select the matching tax year or regenerate the proposal for it."))

    proposed_inputs = result.get("proposed_inputs")
    if not isinstance(proposed_inputs, list):
        blockers.append(_blocker("IMPORT", "proposed_inputs",
            "Malformed import proposal; proposed inputs must be a list.",
            "Regenerate the import proposal from a valid Aera export."))
        proposed_inputs = []

    used_sources = set()
    seen_splits = set()
    seen_targets = set()
    for item in proposed_inputs:
        if not isinstance(item, dict):
            blockers.append(_blocker("IMPORT", "proposed_inputs",
                "Malformed proposed input; each proposed input must be an object.",
                "Regenerate the import proposal from a valid Aera export."))
            continue
        raw_form, raw_line = item.get("form", "IMPORT"), item.get("field", "value")
        form = raw_form if _is_identifier(raw_form) else "IMPORT"
        line = raw_line if _is_identifier(raw_line) else "proposed_inputs"
        if not _is_identifier(raw_form) or not _is_identifier(raw_line):
            blockers.append(_blocker(form, line,
                "Malformed proposed input; form and field must be stable identifiers.",
                "Regenerate the import proposal with valid form and field identifiers."))
            continue
        target = (raw_form, raw_line)
        if target in seen_targets:
            blockers.append(_blocker(form, line, "Multiple proposal rows target the same form field.",
                "Merge source splits into one reviewed value for this form field."))
        seen_targets.add(target)
        if "amount" not in item or not isinstance(item.get("amount"), str) or not item["amount"].strip():
            blockers.append(_blocker(form, line, "Proposed input is missing its reviewed amount.",
                "Regenerate the proposal with a reviewed amount for every mapped form field."))
        elif not re.fullmatch(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]{1,2})?", item["amount"]):
            blockers.append(_blocker(form, line, "Proposed amount is not a valid exact dollar value.",
                "Provide a decimal amount with no more than two fractional digits."))
        splits = item.get("source_split_ids") or []
        if not isinstance(splits, list) or any(not _is_identifier(split) for split in splits):
            blockers.append(_blocker(form, line,
                "Malformed proposed input source split IDs; expected a list of valid IDs.",
                "Regenerate the import proposal with valid source split mappings."))
            continue
        if not splits:
            blockers.append(_blocker(form, line,
                "Proposed value has no source split and therefore no evidence.",
                "Map the value to original source splits before review."))
        for split in splits:
            if split in seen_splits:
                blockers.append(_blocker(form, line,
                    "Source split " + split + " is mapped to more than one proposed value.",
                    "Assign each source split to one proposed value or reconcile the source mapping before review."))
            seen_splits.add(split)
            record = evidence.get(split)
            if not isinstance(record, dict):
                blockers.append(_blocker(form, line,
                    "No evidence for source split " + str(split) + " behind this value.",
                    "Attach the source document ID and page or box for this split."))
                continue
            document = record.get("document_id")
            if not _is_identifier(document):
                blockers.append(_blocker(form, line,
                    "Evidence for split " + split + " lacks a source document ID.",
                    "Attach the source document ID for this split."))
                continue
            if not _locator_ok(record):
                blockers.append(_blocker(form, line,
                    "Evidence for split " + split + " lacks a page or box reference.",
                    "Attach the page number or box reference in the source document."))
            if record.get("taxpayer_id") != expected_taxpayer_id or record.get("tax_year") != expected_tax_year:
                blockers.append(_blocker(form, line,
                    "Evidence for split " + split + " belongs to another taxpayer or tax year.",
                    "Use evidence for the selected taxpayer and tax year, or exclude this value."))
            used_sources.add((record.get("taxpayer_id"), record.get("tax_year"), document))

    for source in sorted(used_sources, key=repr):
        if source in prior:
            blockers.append(_blocker("IMPORT", "source",
                "Duplicate source document " + str(source[2]) + " already accepted for this taxpayer and year.",
                "Remove the duplicate source or confirm it is a distinct document."))

    digest = result.get("content_digest")
    if not isinstance(digest, str) or not _DIGEST.fullmatch(digest):
        blockers.append(_blocker("IMPORT", "content_digest", "Proposal content digest is malformed.",
            "Regenerate the proposal and review its valid SHA-256 content digest."))
    if not _DIGEST.fullmatch(result.get("import_key", "")):
        blockers.append(_blocker("IMPORT", "import_key", "Proposal import key is malformed.",
            "Regenerate the proposal with a valid SHA-256 import key."))
    if not isinstance(approval, dict) or not _is_identifier(approval.get("approved_by")):
        blockers.append(_blocker("IMPORT", "approval",
            "Explicit approval is missing; nothing is posted without a reviewer approval.",
            "Record a reviewer approval naming the reviewed content digest."))
    elif not isinstance(digest, str) or not _DIGEST.fullmatch(digest) or approval.get("content_digest") != digest:
        blockers.append(_blocker("IMPORT", "approval",
            "Approval does not match the reviewed content digest.",
            "Re-review the current proposal and approve its digest."))

    return {
        "posted": False,
        "postable": not blockers,
        "blockers": blockers,
        "content_digest": digest,
        "import_key": result.get("import_key"),
    }
