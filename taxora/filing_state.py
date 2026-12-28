"""Evidence-based filing state and the e-filing boundary.

Calculation, checking, review, printing, approval and filing are separate
steps. This module records each step with its evidence in an append-only
history. Printing or calculating never marks a return reviewed, approved or
filed. E-filing is not available in Taxora: :func:`submit_efile` always
refuses. An accepted or rejected e-file status can be recorded only from an
authorized external e-file provider's acknowledgment.
"""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime
from hashlib import sha256
import json

from taxora.diagnostics import refuse

FORM = "Filing state"
SCHEMA = "taxora/filing-state/1"
REPORT_SCHEMA = "taxora/filing-report-state/1"
STATES = ("draft", "calculated", "checked", "reviewed", "printed", "approved", "filed")
MAIN_STATES = ("draft", "calculated", "checked", "reviewed", "approved", "filed")
EFILE_STATES = ("not_submitted", "transmitted", "accepted", "rejected")
EFILE_AVAILABLE = False
EFILE_STATUS = "not_available"
EFILE_REQUIREMENTS = (
    "an authorized e-file transmitter (EFIN/ETIN) and provider enrollment",
    "the IRS Modernized e-File (MeF) schemas and business rules for the tax year",
    "return signing with the taxpayer and preparer credentials",
    "acknowledgment handling and rejection recovery",
    "compliance tests with the authorized e-file transmitter",
)

_STATE_LABELS = {
    "draft": "Draft, not calculated.",
    "calculated": "Calculated, not checked.",
    "checked": "Checked, not reviewed.",
    "reviewed": "Reviewed, not approved.",
    "printed": "Printed from a calculation; not checked, reviewed or filed.",
    "approved": "Approved, not filed.",
    "filed": "Filed: accepted by an authorized e-file provider; Taxora did not transmit it.",
}
_EFILE_NOT_AVAILABLE = "E-filing is not available in Taxora."


def _txt(value, field, message=None, fix=None, *, form=FORM):
    if not isinstance(value, str) or not value.strip():
        label = field.replace("_", " ")
        raise refuse(form, field, message or f"{label} must be a non-empty string.",
                     fix or f"Enter the {label} and try again.")
    return value.strip()


def _stamp(value, field, *, form=FORM):
    label = field.replace("_", " ")
    text = _txt(value, field, f"{label} must be an ISO date or timestamp.",
                f"Enter the {label} in ISO format, for example 2026-12-25T10:00:00Z.", form=form)
    candidate = text[:-1] + "+00:00" if text.endswith("Z") else text
    try:
        datetime.fromisoformat(candidate)
    except ValueError:
        raise refuse(form, field, f"{label} must be an ISO date or timestamp; got {text!r}.",
                     f"Enter the {label} in ISO format, for example 2026-12-25T10:00:00Z.") from None
    return text


def _revision(value, field="revision"):
    if isinstance(value, bool) or value is None:
        raise refuse(FORM, field, f"{field} must be a whole revision number or a non-empty label.",
                     f"Enter the current return {field}.")
    if isinstance(value, int):
        if value < 1:
            raise refuse(FORM, field, f"{field} must be a whole number from 1 up.",
                         "Enter the current return revision number.")
        return value
    if isinstance(value, str) and value.strip():
        return value.strip()
    raise refuse(FORM, field, f"{field} must be a whole revision number or a non-empty label.",
                 f"Enter the current return {field}.")


def _label_for_state(state_name, *, printed=False):
    text = _STATE_LABELS[state_name]
    if printed and state_name in ("checked", "reviewed", "approved"):
        text += " A copy was printed; a printed copy is not a filing."
    return text + " " + _EFILE_NOT_AVAILABLE


def filing_state_digest(state):
    """Return the SHA-256 digest of a filing-state record, excluding the digest field."""
    if not isinstance(state, dict) or state.get("schema") != SCHEMA:
        raise refuse(FORM, "record", "A Taxora filing-state record is required.",
                     "Create one with new_filing_state().")
    body = {key: value for key, value in state.items() if key != "state_digest"}
    raw = json.dumps(body, sort_keys=True, separators=(",", ":"),
                     ensure_ascii=False, allow_nan=False).encode("utf-8")
    return sha256(raw).hexdigest()


def efiling_status():
    """Return the e-filing availability block. Taxora does not transmit returns."""
    return {
        "available": EFILE_AVAILABLE,
        "status": EFILE_STATUS,
        "label": "E-filing not available",
        "message": ("Taxora has no authorized e-file transmitter and does not submit "
                    "returns electronically. A PDF, calculation or saved file is not a filed return."),
        "requirements": list(EFILE_REQUIREMENTS),
    }


def new_filing_state(*, client_id, return_id, tax_year, form=""):
    """Start a new filing attempt in the draft state; no step has evidence yet."""
    client_id = _txt(client_id, "client_id")
    return_id = _txt(return_id, "return_id")
    if type(tax_year) is not int or not 2010 <= tax_year <= 2100:
        raise refuse(FORM, "tax year", "tax_year must be a whole year from 2010 through 2100.",
                     "Use the four-digit tax year of the return.")
    if form is None:
        form = ""
    if not isinstance(form, str):
        raise refuse(FORM, "form", "form must be a form name or an empty string.",
                     "Use the return form name, for example 1040.")
    state = {
        "schema": SCHEMA,
        "client_id": client_id,
        "return_id": return_id,
        "tax_year": tax_year,
        "form": form.strip(),
        "state": "draft",
        "attempt": None,
        "evidence": {name: None for name in ("calculated", "checked", "reviewed", "printed",
                                             "approved", "filed")},
        "efile": {
            "available": False,
            "status": "not_submitted",
            "submission_id": None,
            "transporter": None,
            "transporter_authorized": False,
            "transmitted_at": None,
            "acknowledged_at": None,
            "reason": None,
        },
        "history": [],
        "e_file_available": False,
    }
    state["label"] = filing_state_label(state)
    state["state_digest"] = filing_state_digest(state)
    return state


def _check(state):
    if not isinstance(state, dict) or state.get("schema") != SCHEMA:
        raise refuse(FORM, "record", "A Taxora filing-state record is required.",
                     "Create one with new_filing_state().")
    if state.get("state") not in STATES:
        raise refuse(FORM, "state", "The filing-state record has an unknown state.",
                     "Load the record again or start a new filing state.")
    if not isinstance(state.get("evidence"), dict) or not isinstance(state.get("efile"), dict) \
            or not isinstance(state.get("history"), list):
        raise refuse(FORM, "record", "The filing-state record is incomplete.",
                     "Load the record again or start a new filing state.")
    evidence = state["evidence"]
    if evidence.get("checked") is not None and evidence.get("calculated") is None:
        raise refuse(FORM, "state", "A checked state without a calculation cannot be trusted.",
                     "Record the calculation first or load a valid record.")
    if evidence.get("reviewed") is not None and evidence.get("checked") is None:
        raise refuse(FORM, "state", "A reviewed state without a check cannot be trusted.",
                     "Record the check first or load a valid record.")
    if evidence.get("approved") is not None and evidence.get("reviewed") is None:
        raise refuse(FORM, "state", "An approved state without a review cannot be trusted.",
                     "Record the review first or load a valid record.")
    if evidence.get("filed") is not None and (
            state["efile"].get("status") != "accepted" or evidence.get("approved") is None):
        raise refuse(FORM, "state", "A filed state needs an accepted acknowledgment and an approval.",
                     "Load a valid record or record the missing evidence.")
    return state


def _attempt_matches(state, revision=None, digest=None):
    attempt = state.get("attempt") or {}
    if revision is not None and _revision(revision) != attempt.get("revision"):
        raise refuse(FORM, "revision",
                     "The event belongs to a different return revision than this filing attempt.",
                     "Use the current revision or start a new filing state for the other revision.")
    if digest is not None and _txt(digest, "digest") != attempt.get("digest"):
        raise refuse(FORM, "digest",
                     "The event belongs to different return content than this filing attempt.",
                     "Recalculate the current content or start a new filing state for it.")


def _append(state, event, at, detail, *, efile=None, evidence_key=None, evidence=None,
            state_name=None):
    new = deepcopy(state)
    new["history"].append({
        "seq": len(new["history"]) + 1,
        "event": event,
        "at": at,
        "detail": detail,
    })
    if efile is not None:
        new["efile"] = deepcopy(efile)
    if evidence_key is not None:
        new["evidence"][evidence_key] = deepcopy(evidence)
    if state_name is not None:
        new["state"] = state_name
    new["label"] = filing_state_label(new)
    new["state_digest"] = filing_state_digest(new)
    return new


def _event_evidence(state, name, **fields):
    attempt = state.get("attempt") or {}
    return {"revision": attempt.get("revision"), "digest": attempt.get("digest"), **fields}


def record_calculated(state, *, revision, digest, calculated_at):
    """Record the calculation that starts this filing attempt."""
    state = _check(state)
    if state["evidence"].get("calculated") is not None or state["state"] != "draft":
        raise refuse(FORM, "calculated",
                     "This filing state already has a calculation; a repeated calculation event is refused.",
                     "Start a new filing state for another revision or for changed content.")
    rev = _revision(revision)
    dig = _txt(digest, "digest")
    at = _stamp(calculated_at, "calculated_at")
    new = deepcopy(state)
    new["attempt"] = {"revision": rev, "digest": dig}
    return _append(new, "calculated", at, f"Calculation recorded for revision {rev}.",
                   evidence_key="calculated",
                   evidence={"revision": rev, "digest": dig, "at": at},
                   state_name="calculated")


def record_checked(state, *, checker, checked_at, revision=None, digest=None):
    """Record a check of the calculated return. The workflow order is strict."""
    state = _check(state)
    if state["evidence"].get("calculated") is None:
        raise refuse(FORM, "checked", "The return must be calculated before it can be checked.",
                     "Record the calculation first.")
    if state["evidence"].get("checked") is not None:
        raise refuse(FORM, "checked", "This filing state is already checked; a repeated check is refused.",
                     "Start a new filing state for a later revision or correction.")
    if state["state"] not in ("calculated", "printed"):
        raise refuse(FORM, "checked", "The check is out of order for the current filing state.",
                     "Record the check before the review.")
    _attempt_matches(state, revision, digest)
    who = _txt(checker, "checker")
    at = _stamp(checked_at, "checked_at")
    return _append(state, "checked", at, f"Checked by {who}.",
                   evidence_key="checked", evidence=_event_evidence(state, "checked", checker=who, at=at),
                   state_name="checked")


def record_reviewed(state, *, reviewer, reviewed_at, revision=None, digest=None):
    """Record a reviewer sign-off after the check."""
    state = _check(state)
    if state["evidence"].get("checked") is None:
        raise refuse(FORM, "reviewed", "The return must be checked before it can be reviewed.",
                     "Record the check first.")
    if state["evidence"].get("reviewed") is not None:
        raise refuse(FORM, "reviewed", "This filing state is already reviewed; a repeated review is refused.",
                     "Start a new filing state for a later revision or correction.")
    if state["state"] not in ("checked", "printed"):
        raise refuse(FORM, "reviewed", "The review is out of order for the current filing state.",
                     "Record the review before approval.")
    _attempt_matches(state, revision, digest)
    who = _txt(reviewer, "reviewer")
    at = _stamp(reviewed_at, "reviewed_at")
    return _append(state, "reviewed", at, f"Reviewed by {who}.",
                   evidence_key="reviewed", evidence=_event_evidence(state, "reviewed", reviewer=who, at=at),
                   state_name="reviewed")


def record_printed(state, *, printed_at, copy="review", revision=None, digest=None):
    """Record that a copy was printed. Printing never marks the return reviewed, approved or filed."""
    state = _check(state)
    if state["evidence"].get("calculated") is None:
        raise refuse(FORM, "printed", "There is no calculation to print yet.",
                     "Record the calculation before printing.")
    if state["evidence"].get("printed") is not None:
        raise refuse(FORM, "printed", "This filing state already has a print record; a repeated print event is refused.",
                     "Start a new filing state for a later revision or correction.")
    if state["state"] == "filed":
        raise refuse(FORM, "printed", "This return is already filed; a further print event is refused.",
                     "Keep the filed record as it is.")
    _attempt_matches(state, revision, digest)
    at = _stamp(printed_at, "printed_at")
    copy = _txt(copy, "copy")
    new_state = "printed" if state["state"] == "calculated" else state["state"]
    return _append(state, "printed", at, f"Printed copy ({copy}) recorded; it is not a filing.",
                   evidence_key="printed",
                   evidence=_event_evidence(state, "printed", at=at, copy=copy, filed=False),
                   state_name=new_state)


def record_approved(state, *, approver, approved_at, revision=None, digest=None):
    """Record approval after review and before any filing."""
    state = _check(state)
    if state["evidence"].get("reviewed") is None:
        raise refuse(FORM, "approved", "The return must be reviewed before it can be approved.",
                     "Record the review first.")
    if state["evidence"].get("approved") is not None:
        raise refuse(FORM, "approved", "This filing state is already approved; a repeated approval is refused.",
                     "Start a new filing state for a later revision or correction.")
    if state["state"] not in ("reviewed", "printed"):
        raise refuse(FORM, "approved", "The approval is out of order for the current filing state.",
                     "Record the review before approval.")
    _attempt_matches(state, revision, digest)
    who = _txt(approver, "approver")
    at = _stamp(approved_at, "approved_at")
    return _append(state, "approved", at, f"Approved by {who}.",
                   evidence_key="approved", evidence=_event_evidence(state, "approved", approver=who, at=at),
                   state_name="approved")


def record_transmission(state, *, transporter, submission_id, transmitted_at,
                        transporter_authorized=False):
    """Record an external authorized provider's transmission; Taxora itself never transmits."""
    state = _check(state)
    if state["evidence"].get("approved") is None:
        raise refuse("E-filing", "transmitted",
                     "The return must be approved before an e-file transmission can be recorded.",
                     "Record the approval first.")
    if transporter_authorized is not True:
        raise refuse("E-filing", "transmitter",
                     "A transmission can only be recorded for an authorized e-file transmitter.",
                     "Use the record from an authorized e-file provider with transporter_authorized=True.")
    who = _txt(transporter, "transporter", form="E-filing")
    submission = _txt(submission_id, "submission_id", form="E-filing")
    at = _stamp(transmitted_at, "transmitted_at", form="E-filing")
    efile = state["efile"]
    if efile.get("status") in ("transmitted", "accepted"):
        raise refuse("E-filing", "submitted",
                     "This attempt already has a transmission or an accepted acknowledgment.",
                     "Start a new filing state for a corrected return.")
    if efile.get("status") == "rejected" and submission == efile.get("submission_id"):
        raise refuse("E-filing", "submission_id",
                     "The rejected submission id cannot be transmitted again as the same submission.",
                     "Use the new submission id from the provider for the corrected return.")
    new_efile = {
        "available": False,
        "status": "transmitted",
        "submission_id": submission,
        "transporter": who,
        "transporter_authorized": True,
        "transmitted_at": at,
        "acknowledged_at": None,
        "reason": None,
    }
    return _append(state, "transmitted", at,
                   f"External transmission recorded by {who} for submission {submission}.",
                   efile=new_efile, state_name=state["state"])


def record_efile_acknowledgment(state, *, transporter, submission_id, disposition,
                                acknowledged_at, transporter_authorized=False, reason=None):
    """Record an external authorized provider's accepted or rejected acknowledgment.

    Only an ``accepted`` disposition sets the ``filed`` state. A rejected
    acknowledgment needs a reason and does not make the return filed.
    """
    state = _check(state)
    if state["evidence"].get("approved") is None:
        raise refuse("E-filing", "acknowledgment",
                     "The return must be approved before an e-file acknowledgment can be recorded.",
                     "Record the approval first.")
    if transporter_authorized is not True:
        raise refuse("E-filing", "acknowledgment",
                     "An e-file acknowledgment can only be recorded from an authorized e-file transmitter.",
                     "Use the acknowledgment from an authorized provider with transporter_authorized=True.")
    who = _txt(transporter, "transporter", form="E-filing")
    submission = _txt(submission_id, "submission_id", form="E-filing")
    if disposition not in ("accepted", "rejected"):
        raise refuse("E-filing", "disposition",
                     "The acknowledgment disposition must be accepted or rejected.",
                     "Use the exact disposition from the provider acknowledgment.")
    at = _stamp(acknowledged_at, "acknowledged_at", form="E-filing")
    efile = state["efile"]
    if efile.get("status") in ("accepted", "rejected"):
        raise refuse("E-filing", "acknowledgment",
                     "An acknowledgment is already recorded for this filing attempt; a repeated acknowledgment is refused.",
                     "Start a new filing state for a corrected return.")
    if efile.get("status") == "transmitted" and efile.get("submission_id") != submission:
        raise refuse("E-filing", "submission_id",
                     "The acknowledgment submission id does not match the recorded transmission.",
                     "Use the acknowledgment for the transmitted submission or record the correct transmission.")
    rejection_reason = None
    if disposition == "rejected":
        rejection_reason = _txt(reason, "reason",
                                "A rejected acknowledgment needs a reason.",
                                "Enter the rejection reason from the provider acknowledgment.",
                                form="E-filing")
    new_efile = {
        "available": False,
        "status": disposition,
        "submission_id": submission,
        "transporter": who,
        "transporter_authorized": True,
        "transmitted_at": efile.get("transmitted_at"),
        "acknowledged_at": at,
        "reason": rejection_reason,
    }
    if disposition == "accepted":
        evidence = {
            "transporter": who,
            "transporter_authorized": True,
            "submission_id": submission,
            "acknowledged_at": at,
            "disposition": "accepted",
            "reason": None,
        }
        return _append(state, "accepted", at,
                       f"Accepted by {who} for submission {submission}; Taxora did not transmit it.",
                       efile=new_efile, evidence_key="filed", evidence=evidence, state_name="filed")
    return _append(state, "rejected", at,
                   f"Rejected by {who} for submission {submission}: {rejection_reason}",
                   efile=new_efile, state_name=state["state"])


def submit_efile(state=None, **kwargs):
    """Always refuse: Taxora has no authorized e-file transmitter."""
    raise refuse("E-filing", "submit",
                 "E-filing is not available: Taxora has no authorized e-file transmitter, "
                 "MeF schemas, signatures or acknowledgment channel.",
                 "Print the return for review, or transmit it through an authorized e-file "
                 "provider. A PDF, calculation or saved file is not a filed return.")


def filing_state_label(value):
    """Return a plain label for a filing-state record or a readiness report."""
    if isinstance(value, dict) and value.get("schema") == SCHEMA:
        state = _check(value)
        return _label_for_state(state["state"], printed=bool(state["evidence"].get("printed")))
    if isinstance(value, dict) and value.get("schema") == "taxora/filing-readiness/1":
        section = value.get("filing_state")
        if isinstance(section, dict) and isinstance(section.get("label"), str) and section["label"].strip():
            return section["label"]
        raise refuse(FORM, "label", "The readiness report has no filing-state label.",
                     "Evaluate the case again with this version of Taxora.")
    raise refuse(FORM, "label",
                 "Pass a Taxora filing-state record or a Taxora filing-readiness report.",
                 "Create a filing state with new_filing_state() or call evaluate_case().")


def filing_state_for_report(checklist, *, has_calculation, blockers_ok=None):
    """Build the filing_state section for a readiness report from its checklist.

    The report can show draft, calculated, checked or reviewed. Printing,
    approval and filing always need their own evidence records and are never
    inferred from a readiness checklist. ``blockers_ok`` lets the caller exclude
    the reviewer sign-off blocker when deciding whether the return is checked:
    an unchecked sign-off leaves a return checked, not less.
    """
    checks = {}
    if isinstance(checklist, (list, tuple)):
        for item in checklist:
            if isinstance(item, dict) and isinstance(item.get("id"), str):
                checks[item["id"]] = item.get("ok") is True
    other_ok = checks.get("blockers") is True if blockers_ok is None else blockers_ok is True
    checked_ok = all(checks.get(name) is True for name in
                     ("identity", "calculation", "unsupported_forms", "attachments")) and other_ok
    if not has_calculation:
        state = "draft"
    elif checked_ok and checks.get("review") is True:
        state = "reviewed"
    elif checked_ok:
        state = "checked"
    else:
        state = "calculated"
    return {
        "schema": REPORT_SCHEMA,
        "state": state,
        "label": _label_for_state(state),
        "calculated": bool(has_calculation),
        "checked": checked_ok,
        "reviewed": state == "reviewed",
        "printed": False,
        "approved": False,
        "filed": False,
        "evidence": {
            "calculation_result": bool(has_calculation),
            "checklist": dict(checks),
            "other_blockers_ok": other_ok is True,
            "note": ("A readiness report shows calculation, checking and review only. "
                     "Printing, approval and filing need their own evidence records."),
        },
        "efile": efiling_status(),
        "e_file_available": False,
    }
