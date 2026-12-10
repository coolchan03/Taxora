# Agent 3 queue: state and entity returns

Scope: business, fiduciary, nonprofit, estate/gift, state and local return
calculations. Work only in the assigned Agent 3 worktree; do not edit the shared
engine, federal Form 1040 wiring, official printing, UI, or package assembly.
Local commits are allowed; do not push.

## P0 — Mississippi 2025 resident married return

1. **Extend Form 80-105 status 1 to joint and combined resident returns.**
   - **Dependency:** Existing `taxora/state_ms_individual.py`, focused tests,
     and the official 2025 Form 80-105 and Form 80-100 instructions.
   - **Evidence/rules:** The official form uses spouse columns A/B. Joint returns
     normally place amounts in A; combined returns allocate both spouses' income,
     deductions, and exemptions. The tax schedule applies the first $10,000 at 0%
     to each positive taxable column when both columns are positive; a positive
     and negative column are netted first. Dollar amounts round to whole dollars.
   - **Acceptance:** Calculate supported joint and combined arithmetic from
     complete reviewed inputs; enforce column completeness, allocation totals,
     method-specific constraints, supported form/year/jurisdiction identity,
     and explicit blockers for unsupported filing paths. Verify the $10,000
     boundary, half-dollar tax rounding, two-positive-column tax, mixed-sign
     netting, and invalid allocations against the pinned official instructions.
     Focused tests pass; filing remains disabled.
   - **Blockers:** No external blocker. Desktop field mapping and UI are outside
     this slice and remain a downstream integration dependency.
   - **Live status:** Complete in the calculation module. Official Form 80-105
     and Form 80-100 instructions were checked online and downloaded in memory
     from the DOR URLs for independent SHA-256 comparison. Form digest
     `57fa91016bf72d1ad734b83528985d8ea0a85501e4a0dbf1f44db83c6827d4fa` and
     instructions digest
     `f0d2eb70d26f0934dba9d7dbceb21ee519d038061210f703c084cfcc85f85824`
     exactly match the code pins. Verified tests: Mississippi state suite 50
     passed; CLI path 1 passed; desktop bridge regression 1 passed; compile
     and diff checks passed. Desktop entry fields for the new married columns
     remain outside this worktree slice, so that live UI path is not covered.

## P1 — highest-impact existing 2025 slice

1. **Audit and select one existing incomplete 2025 state or business/fiduciary
   calculation slice in the candidate workspaces; do not mutate those sources.**
   - **Dependency:** P0 complete; inspect current Agent 3 worktree and the
     candidate workspaces read-only, including their status, commits, tests,
     official source evidence, and module ownership before selecting a slice.
   - **Audit candidates:**
     `D:\AI Projects\Taxora-Workspaces\taxora-biz-wt` (committed Form 5329
     slice) and `D:\AI Projects\Taxora-Workspaces\continuation-20261201-b`
     (large uncommitted individual/business/state changes).
   - **Acceptance:** Choose one bounded connected module with the best
     completeness, critical-path value, and test/source evidence; reproduce its
     focused tests in an isolated implementation; verify year-specific rules
     against official source hashes; update applicable coverage/checklist and
     this queue; commit locally without staging or editing either candidate.
   - **Blockers:** Candidate tests, hashes, and worktree contents have not yet
     been audited. Any overlapping Agent 1/2/4 file ownership must be resolved
     before integration.
   - **Live status:** Queued; audit begins only after P0 verification.

## P2 — corresponding 2026 and historical expansion

1. **Implement the 2026 counterpart of the P1-selected jurisdiction/form slice.**
   - **Dependency:** P0 and P1 complete; an official 2026 form/instructions and
     source pin must exist before rate or threshold implementation.
   - **Acceptance:** Separate year-specific calculations, coverage identity,
     official source URL/hash, and boundary-focused tests; unsupported paths
     remain diagnosed. Never infer 2026 values from 2025.
   - **Blockers:** P1 slice and official 2026 source availability are unknown.
   - **Live status:** Blocked by P1 dependency; no code started.
2. **Schedule historical versions in order: 2024, 2023, 2022, then 2021 through
   2010.**
   - **Dependency:** P2 item 1 and completed 2025/2026 target work.
   - **Acceptance:** Each year gets its own official source pin, rule package,
     jurisdiction/form/year coverage, and boundary/regression tests before it
     is marked supported.
   - **Blockers:** Sequential 2025/2026 target work remains incomplete.
   - **Live status:** Not started; sequenced after the 2026 counterpart.

## Work log

- 2026-12-09: Created queue before further code edits. Verified official
  Mississippi 2025 status, spouse-column allocation, tax schedule, whole-dollar
  rounding, and the exact hashes of both official PDFs. Implemented resident
  status 1 joint/combined arithmetic, per-column allocation and tax schedule,
  whole-dollar rounding, and fail-closed input checks. Tests: 50 state tests,
  1 CLI test, and 1 desktop bridge regression passed; compile/diff checks
  passed. P1 read-only audit candidates remain recorded above.
