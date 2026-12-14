# Item 12.1 — Import proposal validation

Status: validation increment built and tested. Not committed (see Blocked). Nothing is posted.

## Built

- `taxora/import_validation.py`: `validate_import_proposal(...)` checks a `prepare_import` proposal before posting.
  - Every proposed value's contributing source split needs evidence: a source document ID plus a page (positive int) or box (text). Missing evidence yields one blocker per split.
  - Evidence must match the selected taxpayer and tax year; a mismatch is a blocker.
  - Duplicate detection by (taxpayer, year, source document) against a caller-supplied `prior_accepted` set, and a blocker for a proposal `prepare_import` already marked `duplicate`.
  - Taxpayer and tax year must match the expected values.
  - Explicit approval is required: `{approved_by, content_digest}`, and the digest must equal the proposal's `content_digest`.
  - Blockers use the existing `taxora/diagnostics.py` `make("blocker", ...)` pattern (form, line, message, fix).
  - Result: `posted` is always `False`; `postable` is `True` only when there are no blockers.
- `tests/test_import_validation.py`: 10 synthetic-fixture tests covering the rules above, plus non-mutation of the input.

## Verification

- `python -B -m unittest discover -s tests -p "test_import_validation.py"`: 10 tests, OK.
- Related regression: `test_integration.py` (11 tests) and `test_diagnostics.py` (6 tests), both OK.

## Refused

- Posting, persisting, and approval recording: out of scope for this increment; the validator only reports.
- Accepting a value with no evidence, or evidence from another taxpayer or year: refused as blockers, not repaired.
- Global git config change (`safe.directory`): denied by the auto-mode classifier; not worked around.

## Remaining gaps

- Commit not made: `git` refuses the repo with "dubious ownership" and the fix needs a global config change that was denied. Needs the user (or an approved command) to add `safe.directory` for this worktree, then commit on the session branch.
- Evidence is supplied by the caller as a split-ID map; nothing yet extracts document IDs or page/box references from OCR or source documents.
- Duplicate detection only checks the caller's `prior_accepted` set; there is no durable accepted-import ledger (already noted in `docs/aera-import-boundary.md`).
- The same document/locator reused under two different splits inside one proposal is not flagged.
- `taxpayer` is currently the proposal's `company_id`; a separate taxpayer identifier in the wire format is not defined.
- Not done in this session: COMPLETION_CHECKLIST.md and PROGRESS.md were intentionally left untouched per task rules.
