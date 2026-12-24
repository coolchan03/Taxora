# Parallel tracks for v1.0

Each track is one branch, one session, and one reviewer. A track changes only the files listed for it, so tracks
merge without conflicts. Every track must pass the full suite (see "How to test") before its PR leaves draft.

## How to test
```
uv venv -p 3.13 .venv && uv pip install -p .venv -e . pytest
xvfb-run -a .venv/bin/python -m pytest -q --continue-on-collection-errors -p no:cacheprovider
```
Reference PDFs go in `references/` (gitignored). Fetch them with
`python scripts/fetch_pinned_references.py data/<pin-file>.json references/<dest>`.

## Track 1: Reference sources
- **Owns:** `data/*sha256*.json`, `scripts/fetch_pinned_references.py`, `BLOCKED_SOURCES.md`.
- **Work:** pin the missing federal revisions; download and verify the rest of the state PDFs.
- **Done when:** every pin in `data/` has a file or a named blocker.
- **Blocked on:** you, for the 17 federal PDFs listed in `docs/DECISIONS_V1.md`.

## Track 2: Form 4562 wiring
- **Owns:** `taxora/form4562_amortization.py`, `taxora/form4562_listed_property.py`, `taxora/form1040*.py`,
  `taxora/form1065_return.py`, `taxora/form1120s_return.py`.
- **Work:** connect Part VI and Section C into the form-level return paths; Section 291 for S corporations.
- **Done when:** the return paths tie to Form 4562 and the existing tests in `tests/test_form4562_*.py` pass.

## Track 3: Print gaps
- **Owns:** `taxora/form1065_pdf.py`, `taxora/form1120_pdf.py`, `taxora/form1120s_pdf.py`, `taxora/print_set.py`,
  `data/pdf_field_maps/`.
- **Work:** 1120 Schedule M-3 placement (needs an M-3 map); 1065 Schedule B fill; 1065 statement pages; the 1125-A
  print error shown in the test run.
- **Done when:** the print tests pass with the pinned PDFs present, and each new map is rendered and checked.

## Track 4: Captions and field labels
- **Owns:** `taxora/form_captions*`, `data/pdf_field_maps/*.json`, caption tests.
- **Work:** the 117 numbered fields that still show fallback "Line N" captions.
- **Done when:** no field prints a fallback caption on a federal form for 2025.

## Track 5: Storage and UI
- **Owns:** `taxora/storage.py`, `taxora/ui/`, `taxora/form_screens.py`, `tests/test_ui_*`.
- **Work:** Tk autosave wiring; HOA entry screen for HOA diagnostics targets; the personal return screen (14.6).
- **Done when:** the Tk tests pass under xvfb. Visual review still needs you on Windows (checklist 14.1-14.6).

## Track 6: Federal return fixes
- **Owns:** `taxora/hoa_*.py`, `taxora/form1118*.py`, `taxora/form8993*.py`, `taxora/return_migration*.py`.
- **Work:** clear the federal test failures that are code, not missing PDFs (for example the Form 1118 and HOA pieces
  in the last test run).
- **Done when:** each failing test in those files either passes or has a named missing PDF.

## Track 7: Scope-merge PRs
- **Owns:** PR #6 and PR #7 branches only.
- **Work:** rebase each onto `main`, resolve conflicts, run the suite, merge when green.
- **Done when:** both PRs are merged or closed with a reason.

## Order
Track 1 and Track 7 start first (they unblock the others). Tracks 2, 3, 4, 5 and 6 run in parallel after that.
States start only after the federal milestone passes.

## Status 2026-12-21
- Track 1: reference fetch improved and verified; federal 2025 manifest 327 PDFs. Blocked on f8979/i8979 and AR/SC/TN/WV state pins.
- Track 2: Part VI/Section C wired into 1065 and 1120-S return paths; S corporation section 291 flag wired to Form 4797 Part III; focused tests pass.
- Track 3: Form 1120 Schedule M-3 map and print placement; 2025 Form 1065 statement pages; 1125-A/1125-E print error resolved; focused tests pass.
- Track 4: 118 fallback captions on the listed form pages replaced with captions verified against rendered PDFs; other 2025 forms remain open.
- Track 5: Tk autosave uses autosave_draft; HOA diagnostics targets open the HOA screen; personal return screen tests pass; Windows visual review remains open.
- Track 6: no federal code failures remain in the full suite; f8979/i8979 remain named PDF blockers.
- Track 7: PR #6 and PR #7 rebased onto main and merged 2026-12-21 (old Form 709 WIP in PR #7 dropped in favour of main versions).
