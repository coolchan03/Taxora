# Agent 2 — Federal Individual Returns (2025–2026)

Owner: Agent 2. Worktree: `C:\Users\Alex\.codex\worktrees\agent2\Taxora`, branch `codex/taxora-agent2-federal`. Local commits only; do not push. Status is updated after each implementation slice.

## P0 — Complete the 2025 Schedule 1 loss/NOL chain

1. **Reconcile Form 461 lines 2, 3, 4, 5, 6, and 8 to return sources.**
   - **Dependencies:** Current reviewed Form 1040 inputs, Form 461 questionnaire/result, reviewed Schedule C/E/Form 4797 and individual-income workpaper interfaces.
   - **Blockers:** No reviewed Schedule F route is wired; unsupported nonzero Form 461 line 6/8 values remain blocked. Form 172 is required alongside Form 461, including an explicit zero prior-NOL result. Unclassified nonzero Form 1040 line 8 income blocks because the existing income aggregate cannot distinguish it from line 8a/8p and prove absence of duplication.
   - **Acceptance:** Recompute Form 461 from its exact reviewed questionnaire/digest; reconcile line 2 to Schedule C line 31, line 3 to reviewed Form 1040 line 7a, line 4 to supported Schedule 1 line 4 sources (Form 4797), line 5 to Schedule E line 41, line 6 to a supported farming source or refuse nonzero, and line 8 to explicitly linked other business sources or refuse nonzero. Recompute Form 172 from its exact questionnaire/digest; bind to the same Form 461 digest and return identity; reconcile positive Form 172 line 23 to negative Schedule 1 line 8a; reconcile its 8p to Form 461 and post that addback once. Keep every result non-fileable.
   - **Evidence:** IRS 2025 Form 461 instructions confirm lines 2–8 use return income/loss items, line 16 excess is a positive Schedule 1 line 8p amount, and the disallowed amount becomes an NOL carryover; 2025 Schedule 1 line 10 carries to Form 1040 line 8; Form 172 line 23 prior-year deduction is represented as a negative Schedule 1 line 8a amount. Focused command `python -m pytest tests/test_form1040_schedule1_wiring.py tests/test_startup_smoke.py -q`: **41 passed, 4 subtests passed**. `python -m compileall -q taxora tests` and `git diff --check` passed.
   - **Failure-path evidence:** Initial integration-owner desktop run exposed a line 9 mismatch: Form 1040 line 8 included Schedule 1 while the reviewed income workpaper’s line 9/AGI was still upstream-only. Desktop composition now applies the validated bridge delta to final income lines 9, 11a, and 11b; the combined focused run passes, including the synthetic case with line 8a = -$80,000, line 8p = $147,000 exactly once, and Form 1040 line 8 = -$398,000. Initial bridge tests also caught acceptance of mismatched components and altered digests; the bridge now recomputes each source from the raw reviewed questionnaire and refuses missing/unlinked or unsupported sources, including unclassified additional line 8 income.
   - **Status:** Implemented and verified; local P0 commit pending. No calculation becomes fileable.

2. **Route Form 461 line 8p and Form 172 prior NOL line 8a exactly once.**
   - **Dependencies:** P0.1 and existing reviewed Form 172 continuity schema/result.
   - **Blockers:** Form 172 is currently displayed as review-only and is not passed to the Schedule 1 bridge. Line 8a sign, digest/identity binding, and overlap with income inventory need explicit checks.
   - **Acceptance:** Form 172 must recompute against the exact same Form 461 digest/return identity; line 8a equals the negative reviewed prior-NOL deduction, line 8p equals Form 461, and each is added once to Schedule 1 line 10/Form 1040 line 8. Missing, stale, mismatched, or unreconciled Form 172 blocks a nonzero line 8a posting. All results remain non-fileable.
   - **Evidence:** Tests cover line 8a, same Form 461 digest, exact line 7a tie, all Form 461 supported-source ties, and line 8p once; include an end-to-end synthetic desktop return.
   - **Status:** In progress. Existing integration-owner acceptance expectations have been received and are recorded here; desktop coverage still needs implementation.

## P1 — Finish the next highest-impact supported 2025 federal individual gap

1. **Choose one gap after P0 by dependency reach and existing-module readiness; audit source and return integration before extending it.**
   - **Dependencies:** P0 verified; inventory of existing 2025 federal individual modules/examples, including the continuation worktree.
   - **Blockers:** Candidate gap not selected. Must inspect `D:\AI Projects\Taxora-Workspaces\continuation-20261201-b` read-only for existing reviewed individual workpapers/examples before choosing; preserve existing verified modules and avoid duplicate implementations.
   - **Acceptance:** A written candidate and reason in this queue; IRS year-specific source recorded; module routed into return assembly; focused arithmetic, mismatch/fail-closed, and desktop synthetic tests pass; evidence added to project completion checklist where available.
   - **Status:** Queued; do not start until P0 is verified and continuation-worktree audit is complete.

## P2 — Implement the corresponding 2026 federal individual slice

1. **Port/rebuild only the verified P1 slice with 2026 rules and sources.**
   - **Dependencies:** P1 implementation and source audit; official 2026 form/instructions and enacted rule verification.
   - **Blockers:** P1 candidate not selected; 2026 source availability and applicable law/forms must be verified before implementation. No 2025 rate/form reuse without evidence.
   - **Acceptance:** 2026-specific source catalog and calculations; tests prove year-specific boundaries and reject wrong-year rules; return bridge and synthetic desktop case pass; outputs remain non-fileable unless the broader system explicitly admits filing.
   - **Status:** Queued pending verified 2025 slice.
