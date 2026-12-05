# Item 5.3: Form 1065 Schedules L, M-1, M-2, M-3 and Schedule K-1 print model (2025)

## Built
- `taxora/form1065_schedules.py`
  - Schedule L tie: line 14 total assets vs line 22 total liabilities and capital (reuses `balance_check.check_balance_sheet`).
  - Schedule M-1 lines 1-9 (line 5 = 1..4; line 8 = 6+7; line 9 = 5-8) and tie of line 9 to Analysis of Net Income (Loss) per Return line 1.
  - Schedule M-2 lines 1-9 (line 5 = 1+2a+2b+3+4; line 8 = 6a+6b+7; line 9 = 5-8); tie of line 3 to M-1 line 9, and of line 9 to the total of K-1 item L ending capital.
  - Schedule K-1 print model: printed Part III captions for all 2025 boxes; prints only built boxes (1, 2, 3, 4a, 4b, 4c, 5, 6a, 6b, 6c, 7, 8, 9a, 9b, 9c, 10, 12).
- `tests/test_form1065_schedules.py`: 18 tests, synthetic values. All pass.
- Existing `tests/test_schedule_[lm]*.py` (19 tests, 1120 modules) still pass.

## Sources (pinned)
- `f1065--2025.pdf` from irs-prior, sha256 `0f19f556e12ef53c41ba27e5930b4373103f3abcf64693c4ea686451b2a8f56f`. Schedule K, L, M-1, M-2 lines read via pdftotext.
- `f1065sk1--2025.pdf` from irs-prior, sha256 `66098d4d48537ce2dac1f093d6351567957896e5843d8c524823b380068f6547`. Part III box captions read via pdftotext.
- `i1065--2025.pdf` from irs-prior (instructions), used for the M-2 line 3 and line 9 tie rules.

## Deviations from the brief (decide before 5.5)
1. **1120 modules not reused for line logic.** The brief says reuse `schedule_l.py`, `schedule_m1.py`, `schedule_m2.py`. Their layouts are Form 1120 (Schedule L lines 15/28, M-1 lines 1-10 tied to page 1 line 28, M-2 retained earnings lines 1-8 tied to Schedule L line 25). The 2025 1065 layouts differ (L 14/22; M-1 1-9; M-2 partners' capital 1-9). Reusing them would mislabel lines. This item reuses the shared primitives only: `check_balance_sheet`, `diagnostics.make`, and `money`. The 1120 files are untouched.
2. **M-3 not built.** Schedule M-3 (Form 1065) is refused and not implemented. The 1120 `schedule_m3.py` is a different form.
3. **M-2 tie is to K-1 item L, not to Schedule L line 21.** The 1065 instructions say the M-2 line 9 balance should equal the total of partners' ending capital accounts on the K-1s. The instructions do not state a Schedule L tie, so none is coded.
4. **K-1 boxes refused:** 11, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23 (coded items, statements, or checkboxes). Box 4c is accepted as an input and is not checked against 4a + 4b.
5. **Schedule K itself is not printed here.** Only the analysis tie inputs are used. The Schedule K print is not built.

## Not done / not verified
- No printed output or UI path. Checklist 5.5 owns the printable set.
- Inputs for the ties come from callers. Schedule K line computation (5.2) and partner allocation (5.1) are not touched, as instructed.
- Did not edit COMPLETION_CHECKLIST.md or PROGRESS.md, and did not run git add/commit/stash.
- Note: `tests/test_form1065_print.py` imports `taxora.form1065_print`, which does not exist in this worktree. It is not part of this item and was not run.
- Note: a `python -B -c "import taxora.form1065_print"` probe hung for over 120 seconds in this worktree. Not investigated further.
