# CLAUDE_PROGRESS.md - Taxora cycle 13 recovery

Branch: claude/taxora-cycle13 (base b069e07, commit 52282d6)
Source: recovered from codex-recovered-candidate uncommitted working tree (196 files copied).

## Verified
- Full suite: python -B -m unittest discover -s tests -> Ran 1143 tests, OK (about 175 s, Windows, P: drive).
- Log: .artifacts/cycle13-tests.log (git-ignored, not committed).

## Implemented (per code and tests, not new this cycle)
- Linked K-1 review and loss limits: taxora/linked_k1*.py, taxora/loss_limitations.py.
- Form 6198 (at-risk) and Form 8582 (passive) are implemented in loss_limitations.py and registered in taxora/coverage.py as 2025 schedules. The earlier handoff list named them as next work; they were already done.

## Not verified or not implemented
- Native UI and storage acceptance: not verified.
- Partial coverage only: no complete return, no filing, no state returns, no depreciation/MACRS engine.
- Aera integration and electronic filing: not present.

## Next
- Choose the next uncovered area from registry/coverage.json and implement it with tests.
