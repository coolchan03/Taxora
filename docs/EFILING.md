# E-filing and filing states

Taxora does **not** file returns electronically. It has no authorized e-file
transmitter, no IRS Modernized e-File (MeF) schemas, no signing credentials
and no acknowledgment channel. E-filing is not available.

A calculation, a saved client file, a readiness report or a printed PDF is
**not** a filed return. Only an accepted acknowledgment from an authorized
e-file provider can make a return filed.

## Filing states

`taxora/filing_state.py` records each step of a filing attempt as evidence in
an append-only history. The record is plain JSON and carries a SHA-256 digest.

| State | Meaning | Evidence needed |
|---|---|---|
| `draft` | The attempt exists; nothing has been calculated. | None. |
| `calculated` | The return was calculated for one revision and content digest. | Revision, digest and calculation timestamp. |
| `checked` | A person checked the calculated return. | Checker name, timestamp and the same revision and digest. |
| `reviewed` | A reviewer signed off after the check. | Reviewer name and timestamp. |
| `printed` | A copy was printed from the calculation. Printing does not check, review, approve or file the return. | Print timestamp and copy label. |
| `approved` | A person approved the reviewed return. | Approver name and timestamp. |
| `filed` | An authorized e-file provider accepted the return. | Accepted acknowledgment with transporter, submission ID and timestamp. |

A `printed` record made after the review does not replace the `reviewed`
state. A repeated event, an event out of order, or an event for a different
revision or digest is refused with a structured diagnostic. A new revision
or changed content needs a new filing attempt from `new_filing_state(...)`;
the old record and its history stay as they were.

## E-file submission statuses

The e-file block has one of four statuses:

- `not_submitted`: no transmission was recorded.
- `transmitted`: an external authorized provider recorded a transmission.
- `accepted`: the provider accepted the submission; the state becomes `filed`.
- `rejected`: the provider rejected the submission; a reason is required and
  the return stays approved, not filed. A corrected return needs a new
  submission ID.

Taxora itself never transmits. `submit_efile(...)` always refuses with a
structured diagnostic that names the missing authorized e-file transmitter.
`record_transmission(...)` and `record_efile_acknowledgment(...)` only record
events from an external provider. They require the literal
`transporter_authorized=True` plus the transporter name, submission ID and
timestamps. An unauthorized or incomplete acknowledgment is refused. No code
creates or invents an acknowledgment.

## Readiness report

`taxora.filing_readiness.evaluate_case(...)` now includes a `filing_state`
section. It shows the state derived from the review checklist (`draft`,
`calculated`, `checked` or `reviewed`), the checklist evidence, and the
e-filing status (always unavailable). A readiness report never marks a return
printed, approved or filed. Those steps need their own evidence records.

`filing_state_label(...)` returns plain text for the screen, for example:

> Reviewed, not approved. E-filing is not available in Taxora.

## What an authorized e-file path would require

Before Taxora can transmit a return, it needs all of the following:

- an authorized e-file transmitter (EFIN/ETIN) and provider enrollment;
- the IRS MeF schemas and business rules for the tax year;
- return signing with taxpayer and preparer credentials;
- acknowledgment handling, rejection recovery and resubmission;
- compliance tests with the authorized transmitter.

Until then, the output is a review copy for a preparer and must not be sent
to the IRS as an electronic filing. The existing readiness gate still reports
`can_efile: false`, and no PDF, saved file or printed copy is a filing.

## Tests and limits

`tests/test_filing_state.py` checks every state, invalid and repeated events,
printing without review or approval, refusal of e-file submission, rejection
without a reason, unauthorized acknowledgments, and a valid external accepted
acknowledgment that sets `accepted` and `filed`. Tests also check that the
readiness report never claims printed, approved or filed status.

Not built: an actual e-file transmitter, MeF payload generation, taxpayer or
preparer signing, acknowledgment polling, and filing history storage beyond
the in-memory JSON record. No real e-file acknowledgment has been tested.
