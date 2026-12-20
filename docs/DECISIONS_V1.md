# v1.0 decisions and judgment calls

Status: decided by owner on 2026-12-20 (scope); judgment calls still open unless marked.

## Scope (decided 2026-12-20)
- **Federal first, as the test.** The first v1.0 milestone covers federal returns for tax year 2025 only.
- **All states after that.** Every state, not only the southern list. Each state is a separate track and is not
  started until its federal test milestone passes.
- **Merge everything.** PR #6 (Form 1041 Schedule A) and PR #7 (Forms 990, 990-T, 990-EZ, 709) are merged after rebasing
  onto `main`, each with its tests passing. Rebase is done on the PR's own branch, not on `main` history.

## Judgment calls to confirm (from KNOWN_ISSUES.md)
| # | Item | Where to read it | Owner answer |
|---|---|---|---|
| 1 | Mississippi 84-401 carryover reading | KNOWN_ISSUES.md, entry V1-MS84401 | open |
| 2 | Virginia 760: table vs schedule | KNOWN_ISSUES.md, entry V1-VA760 | open |
| 3 | Tennessee FAE 170 "major fraction" | KNOWN_ISSUES.md, entry V1-TNFAE170 | open |
| 4 | Form 6765 Dec 2024 revision | KNOWN_ISSUES.md, entry V1-6765 | open |
| 5 | Form 8829 rounding (line 3 to 0.01%, line 6 to three decimals) | KNOWN_ISSUES.md, entry V1-8829 | open |
| 6 | Form 4562 Tables 2-4 amounts read from images | KNOWN_ISSUES.md, Form 4562 entry (line ~828) | open |
| 7 | Cent rounding of the 40/60 split (mixed straddle elections) | KNOWN_ISSUES.md, line ~661 | open |

## Still needed from you (not judgment calls)
- Source PDFs that are not served at the pinned hash: f1120sm3-2025, f7205-2025 (i7205-2025), f1040es, f1045, f1116,
  f2441, f4972, f6252, f8396, f8582, f8859, f8908, f8979. See `BLOCKED_SOURCES.md`.
- The decision on each judgment call above, so the code can be marked final.
