# Form 1065 Schedule Review Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Add a tested desktop calculation bridge for reviewed Form 1065 schedules without changing page-1 or filing behavior.

**Architecture:** Add a headless adapter that validates a JSON-safe schedule review object and delegates arithmetic to `taxora.form1065_schedules`; call it from the existing Form 1065 calculation record and persist the record through the existing review container. Reuse the current worksheet and diagnostic rendering surfaces.

**Tech Stack:** Python 3.13, `unittest`, `Decimal`, existing Taxora diagnostic and UI-session contracts.

**Spec:** `docs/superpowers/specs/2026-12-08-form1065-schedule-review-design.md`

## Global Constraints

- No official/fileable package claims.
- No invented K-1 coded-box semantics.
- Preserve the D: drive runtime boundary and existing CLI contracts.
- Run focused tests, then `python -m unittest discover -s tests -p 'test*.py'`.

## Review Focus

- Missing schedule containers must produce a structured Form 1065 blocker.
- Unknown K-1 boxes must remain refused rather than silently discarded.
- Decimal amounts and negative/invalid values must follow existing schedule validators.
- A reviewed schedule record must not overwrite page-1 inputs.
- Existing page-1-only drafts must calculate exactly as before.

---

### Task 1: Define the headless schedule review adapter

**Files:** Modify `taxora/form1065_schedules.py`; test `tests/test_form1065_schedules.py`.

- [ ] Write failing tests for a valid combined review record and malformed/unknown-box refusals.
- [ ] Run the focused tests and confirm the new adapter is absent.
- [x] Implement `review_schedule_record(record)` returning JSON-safe lines, K-1 totals, and diagnostics by delegating to existing schedule functions.
- [x] Run focused tests and refactor only after green.

### Task 2: Bridge the adapter into the desktop calculation path

**Files:** Modify `taxora/ui/app.py`; test `tests/test_startup_smoke.py`.

- [x] Write a failing test proving a Form 1065 draft with `reviews.form1065_schedules` returns reviewed schedule lines while retaining page-1 lines.
- [x] Implement the bridge and preserve the existing non-fileable diagnostic.
- [x] Verify focused app tests pass.

### Task 3: Persist and document the review contract

**Files:** Modify `tests/test_ui_session.py`, `COMPLETION_CHECKLIST.md`.

- [x] Test that the review record remains separate from `inputs` and survives a save ticket.
- [x] Update the checklist to identify the completed desktop bridge and remaining official-package gaps.
- [ ] Run the full regression suite, inspect the diff, commit, and push.
