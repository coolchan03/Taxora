# v1.0 decisions and judgment calls

Status: decided by owner on 2026-12-20 (scope); judgment calls still open unless marked.

## Scope (decided 2026-12-20)
- **Federal first, as the test.** The first v1.0 milestone covers federal returns for tax year 2025 only.
  - Activation (2026-12-21): state code stays in the repository but is not active in v1.0. The `TAXORA_STATES` environment variable turns reviewed state packages on for testing (`1`, `true`, `on`, `yes`); any other value keeps states off. Implemented in `taxora/release_scope.py` and `taxora/state_registry.py`.
- **All states after that.** Every state, not only the southern list. Each state is a separate track and is not
  started until its federal test milestone passes.
- **Merge everything.** PR #6 (Form 1041 Schedule A) and PR #7 (Forms 990, 990-T, 990-EZ, 709) are merged after rebasing
  onto `main`, each with its tests passing. Rebase is done on the PR's own branch, not on `main` history.

## Judgment calls to confirm (from KNOWN_ISSUES.md)
| # | Item | Where to read it | Owner answer |
|---|---|---|---|
| 1 | Mississippi 84-401 carryover reading | KNOWN_ISSUES.md, entry V1-MS84401 | decided 2026-12-22: current reading confirmed |
| 2 | Virginia 760: table vs schedule | KNOWN_ISSUES.md, entry V1-VA760 | open |
| 3 | Tennessee FAE 170 "major fraction" | KNOWN_ISSUES.md, entry V1-TNFAE170 | open |
| 4 | Form 6765 Dec 2024 revision | KNOWN_ISSUES.md, entry V1-6765 | decided 2026-12-22: use Rev. December 2024 |
| 5 | Form 8829 rounding | KNOWN_ISSUES.md, entry V1-8829 | decided 2026-12-22: round dollar amounts to the nearest dollar |
| 6 | Form 4562 Tables 2-4 amounts read from images | KNOWN_ISSUES.md, Form 4562 entry (line ~828) | open |
| 7 | Cent rounding of the 40/60 split (mixed straddle elections) | KNOWN_ISSUES.md, line ~661 | open |
| 8 | Georgia Schedule 3 line 13 rounded to the whole dollar; line 9 ratio capped at 100% | KNOWN_ISSUES.md, entry V1-GASCH3 | open |

## Still needed from you (not judgment calls)
- Source PDFs still not served at the pinned hash as of 2026-12-21: `f8979.pdf` and `i8979.pdf` (Rev. 9-2025; irs.gov now serves a different hash). State pins still unresolved: AR (`2025_TaxTables.pdf`, `2025_AR1000F_and_AR1000NR_Instructions.pdf`), SC (`SC1040Instr_2025.pdf`, `SC1040TT_2025.pdf`, `IITPacket_2025.pdf`), TN (`fae170i.pdf`), WV (`it140.*` 2025 three files). See `BLOCKED_SOURCES.md`.
- A Windows check for checklist 16.1, 16.2 and 14.1-14.6 (owner on Windows, or the GitHub Actions workflow "Build Windows exe").
- The decision on each judgment call above, so the code can be marked final.

## What the judgment calls mean in plain language

These are places where the printed IRS or state form does not state the rule clearly enough. The code already has a working reading. You decide whether to keep each reading.

1. **Mississippi Form 84-401, credits with "carryover not available" (codes 11, 12, 41, 44, 50).**
   - What the form says: these credits have no carryover.
   - What the code does now: it refuses a prior-year carryover in column D and refuses an unused balance left in column G. The unused part must go in column F as expired.
   - What you decide: keep this reading, or allow an unused balance to stay in column G.
   - Recommendation: keep the current reading, because the form says no carryover. Confirm it with the 84-100 instructions if you have them.

2. **Virginia Form 760, Tax Table or rate schedule.**
   - What the form says: use the Tax Table below its top income, and the rate schedule above it.
   - What the code does now: it uses the rate schedule for every income. That can differ from the printed table by a few dollars in the table range.
   - What you decide: (a) use the printed Tax Table below its top income (the exact method), or (b) accept the rate schedule everywhere as an estimate.
   - Recommendation: choose (a) when the 760 Tax Table file is available. Until then, keep the warning and do not rely on table-range results for a client.

3. **Tennessee FAE 170, "major fraction" for franchise tax.**
   - What the form says: $0.25 per $100 or major fraction of net worth, minimum $100.
   - What the code does now: a remainder above $50 counts as another $100; $50 or less does not.
   - What you decide: confirm that "major fraction" means "more than half of $100", or give the rule you use. Also confirm the 2025 printed form line numbers; only the instructions were read.
   - Recommendation: keep the current reading unless the printed form or Tennessee guidance says otherwise.

4. **Form 6765 research credit, December 2024 form.**
   - What the form says: the only posted form used for the build is the Rev. December 2024 form.
   - What the code does now: Sections A-D and F follow that form. The December 2025 instructions were not used for rule changes.
   - What you decide: accept the December 2024 revision for 2025, or ask for a re-check against the December 2025 instructions if a rule changed.
   - Recommendation: accept it for v1.0, and list it as unverified in the release notes until the 2025 instructions are checked.

5. **Form 8829 home office rounding.**
   - What the form says: it prints no rounding rule for the business-use percentage or the business-use fraction.
   - What the code does now: line 3 is rounded to 0.01% and line 6 to three decimals, then line 7 is rounded to the cent.
   - What you decide: keep these roundings, or tell me another precision.
   - Recommendation: keep them; they are small and documented.

6. **Form 4562 Tables 2-4 passenger automobile limits.**
   - What the form says: the 2025 limits for second and later years are printed in Tables 2-4 of the instructions.
   - What the code does now: the numbers were read from the rendered instruction pages (images), not from a text layer.
   - What you decide: confirm the numbers against the printed 2025 Instructions for Form 4562 pages 15-16, or tell me the correct numbers.
   - Recommendation: check them once against the PDF before client use; the code refuses when no limit is available.

7. **Form 6781 40/60 split cent rounding.**
   - What the form says: 40% of the section 1256 gain or loss is short-term (line 8) and 60% is long-term (line 9).
   - What the code does now: line 8 is 40% rounded half up to the cent, and line 9 is line 7 minus line 8, so the two parts always add back to line 7.
   - What you decide: keep this, or round the 60% part instead.
   - Recommendation: keep it; the printed form has line 9 = line 7 - line 8.

8. **Georgia Schedule 3 (Form 500) part-year/nonresident, line 13 rounding.**
   - What the form says: line 13 is line 12 times the line 9 ratio; the booklet's page 27 worked example prints 16,000 x 78.98% = 12,636.80 as 12,637, and the line 9 instructions say the ratio cannot exceed 100%.
   - What the code does now: line 13 is rounded half up to the whole dollar; lines 1-12 and 14 keep cents; a line 9 ratio above 100% is capped at 100%.
   - What you decide: keep this reading, or tell me another rounding.
   - Recommendation: keep it; it matches the booklet example.

You can answer in one line per number, for example: "1 keep, 2 use table, 3 keep, 4 accept, 5 keep, 6 checked, 7 keep, 8 keep."
