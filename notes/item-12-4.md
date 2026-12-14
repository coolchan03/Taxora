# Item 12.4 — End-to-end synthetic workflow test

Status: test built and passing. Not committed (git index untouched per task rules). COMPLETION_CHECKLIST.md and PROGRESS.md intentionally not edited.

## Built

- `tests/test_e2e_synthetic_workflow.py`: one test method, `test_full_chain_with_fixed_numbers`, for one synthetic client (`synthetic-client-e2e-001`, tax year 2025, single filer). It runs the chain:
  1. `ReturnStore.create` (synthetic=True) in a temp folder, then reopens the file to confirm the posted revision survives a round trip.
  2. `prepare_import` on a synthetic aera-taxora/1.0 payload (cash basis, two TB rows).
  3. `validate_import_proposal` with split-level evidence and an approval digest equal to the proposal's `content_digest`. Asserts zero blockers, `postable` True, `posted` False.
  4. "Post" = `store.create_return(...)` writes the validated proposal as revision 1. `prepare_import` and the validator never post on their own, so this step is the test's own choice of posting.
  5. `schedule_d_totals` on Form 8949 rows (box A and box D, both losses).
  6. `individual_schedule_a.calculate` on a reviewed itemized fixture with pinned digests.
  7. `amt_2025` no-gain path: Schedule D net is a loss, so net capital gain is 0.
  8. Diagnostics list assembled from the import, Schedule A, and a 6251 info diagnostic, asserted as (code/form-line, severity) pairs.

## Fixed expected numbers (hand-computed, then matched by the run)

| Step | Value |
|---|---|
| 8949 box A gain (10000 − 11000) | -1000.00 |
| 8949 box D gain (4000 − 6000) | -2000.00 |
| Schedule D line 7 / 15 / 16 | -1000.00 / -2000.00 / -3000.00 |
| Sched A line 1 (15000 − 2000 − 1000) | 12000.00 |
| Sched A line 3 (7.5% × 100000) | 7500.00 |
| Sched A line 4 | 4500.00 |
| Sched A line 5e (state 3000 + realty 2000) | 5000.00 |
| Sched A line 8e (300000 post-2017 debt, 12000 interest) | 12000.00 |
| Sched A line 14 (cash charity 60%) | 1000.00 |
| Sched A line 17 | 22500.00 |
| 6251 line 4 (100000 − 22500 + 5000) | 82500.00 |
| 6251 line 5 (single exemption, no phase-out) | 88100.00 |
| 6251 line 6 / 9 / 11 | 0.00 / 0.00 / 0.00 |

## Verification

- `python -B -m unittest discover -s tests -p "test_e2e_synthetic_workflow.py"`: 1 test, OK.
- Related regression files run: `test_import_validation.py` OK. Others were still running when this note was written; see the final report for their results.

## Notes and refusals

- Test first failed on a bad severity string (`"review"` is not a valid `make()` severity); fixed to `"info"`. Import and Schedule A diagnostics are plain dicts and keep their own severities (`review`, `error`).
- Schedule A fixture is built inside the test rather than imported from `tests/test_individual_schedule_a.py`, because importing a sibling test module is fragile.
- No commit, no git index changes, no edits to other sessions' modules.

## Remaining gaps

- "Post" is a store write of the proposal data, not a real posting workflow. No posting, approval recording, or accepted-import ledger exists yet (already noted in item 12.1).
- Schedule A and 6251 are exercised on single-filer synthetic data only; MFJ and phase-out ranges are not covered by this test.
- No 1040 assembly: the chain stops at the pieces listed above.
