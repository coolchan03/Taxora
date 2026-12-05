# Item 7.3 — Schedules L, M-1, M-2, M-3 full tie-out (Form 1120)

Status: BLOCKED — no code or test changes made. Not marked DONE in COMPLETION_CHECKLIST.md (not edited, per rules).

## What exists (verified by reading the code)
- taxora/schedule_l.py: tie_out() checks line 15 (total assets) = line 28 (total liabilities and equity).
- taxora/schedule_m1.py: reconcile() lines 1–10; tie_to_page1_line28() ties M-1 line 10 to page 1 line 28. Tests: tests/test_schedule_m1.py (4 tests, including the tie match and mismatch).
- taxora/schedule_m2.py: roll_forward() lines 1–8; tie_to_schedule_l_line25() ties M-2 line 8 to Schedule L line 25. Tests: tests/test_schedule_m2.py (7 tests).
- taxora/schedule_m3.py: part1_line11() (Part I lines 4–10 combined), tie to Part II 30(a), tie of Part II 30(d) to page 1 line 28. Tests: tests/test_schedule_m3.py (6 tests).

## Why nothing was implemented
1. **Pinned source not reachable.** The pinned printed PDF `irs-prior/f1120--2025.pdf` (sha256 016c7fb4…) is not in the repo (no 1120 PDF under docs/, third_party/, scripts/) and was not found under `P:\AI Projects\` in a bounded search. Line numbers for Schedule M-3 Part II cannot be pinned without it, and the task rules forbid guessing values or line numbers.
2. **Schedule L "line 27" tie conflicts with the existing code.** The request asks to tie Schedule L line 27 to M-2. The existing M-2 module (and its tests) tie M-2 line 8 to Schedule L **line 25** (retained earnings, unappropriated). From memory of the form, line 27 is "Less cost of treasury stock", which would not be the M-2 tie. This needs confirmation against the printed PDF before anything is written; I did not change the existing tie.
3. **M-3 Part II line items.** The full list of Part II reconciliation lines (and which ones the current code lacks) is not in the repo's notes or code. Adding them now would mean inventing line labels and numbers.

## What would settle it
- Place `irs-prior/f1120--2025.pdf` in the repo (or give its path) and confirm its sha256 is 016c7fb4042a565c23a98014b17019af7ddc89e3260dd3f926b84d6688b7be6e.
- Extract Schedule L lines 22–28, Schedule M-2 lines 1–8, Schedule M-3 Part II lines 1–30 with pdftotext.
- Confirm: M-2 line 8 ties to Schedule L line 25 (current code) or line 27 (request). Then add the Part II diagnostics with TDD.

## Test run
- `python -B -m unittest discover -s tests -p "test_schedule_*.py"` exited 0 with no changes made (existing tests only).
