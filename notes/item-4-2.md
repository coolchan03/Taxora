# Item 4.2 status: Schedules A, B, C, D, E, SE, 1

Branch: claude/item-4-2-schedule-se (cut from claude/taxora-cycle14 HEAD d4e2b06).

## Sources (2025, printed; downloaded from irs.gov/pub/irs-prior; pdftotext -layout)
- f1040sse--2025.pdf (printed 2025 Schedule SE), sha256 05bc2b3e1dfca65d8c6fc6d652af4fa3736e953c6575d6e9f82590484677d347
- i1040sse--2025.pdf (2025 Instructions for Schedule SE), sha256 ea9e3120706f9d5e21ce1c6cbec256b5e2e2bf02c44759773d9236462cf4d800

Not used: the current irs.gov/pub/irs-pdf/f1040sse.pdf (labeled 2026, sha256 a42f5a19c0e84a966a49b5f4ca021d3f49c4fda2e087da0b00bf2003525f8655) and i1040sse.pdf (2026, sha256 7054fa6c86d893018f69d15f461430a58a1ee3759e817de660ef6cdfe84dc2c0). Not coded from them.

## Built: Schedule SE Part I (taxora/schedule_se.py, 12 tests in tests/test_schedule_se.py)
- Lines 3, 4a (92.35%), 4c, 5a, 5b (church, $100 floor), 6, 7 ($176,100 wage base, printed 2025), 8a, 8b, 8c, 8d, 9, 10 (12.4%), 11 (2.9%), 12, 13 (50%).
- $400 stop on line 4c (no church income): all tax lines zero, `stop` true.
- Church income under $400 at 4c: line 4c enters -0- and continues.
- Line 8a at or above the wage base: lines 8b-10 skipped (line 10 zero).

## Refused (diagnostics.refuse-style blockers, each with fix)
- Line 1b (CRP payments): not built.
- Part II optional methods, lines 14-17 (eligibility depends on prior-year history; 5-use limit): not built.
- Any line 4b amount.
- Negative 5a, 8a, 8b, 8c.
- Lines 8b and 8c are caller-supplied; Form 4137 and Form 8919 are not modeled.

## Not done in this item
- Schedule 1 Parts I-II: not started in this session. Remaining gap for 4.2.
- Schedules A, B, C, D, E, 4835, 8582, 8949, 8995-A, 6251: already built per the checklist; not re-verified here.
- Full suite result: see the session report.
- COMPLETION_CHECKLIST.md and PROGRESS.md were not edited (per instructions).
