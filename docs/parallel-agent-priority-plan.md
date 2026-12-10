# Taxora parallel work plan

Integration owner: the main agent on `claude/individual-return-ui`. Agent changes are made in attached, isolated Codex worktrees under `C:\Users\Alex\.codex\worktrees\agentN\Taxora`; agents commit locally and do not push. The integration owner reviews source evidence and diffs, merges in dependency order, and runs focused plus full regression tests.

## Agent 1 — deterministic engine and rules

Worktree: `C:\Users\Alex\.codex\worktrees\agent1\Taxora`  
Branch: `codex/taxora-agent1-engine`  
Status: active

1. **P0 — engine/data-integrity audit and repair.** Dependency: current calculation APIs. Inspect `engine.py`, `rules.py`, `source_registry.py`, and diagnostics; fix the highest-impact proven 2025/2026 issue. Acceptance: add a regression that fails first; repeated calculation is deterministic; stale/unverified input or rule evidence cannot silently produce a usable result; focused tests pass. Blocker: any rule change lacking an authoritative year-specific source.
2. **P1 — verified provenance enforcement.** Depends on P0 contracts. Audit the uncommitted source-pin/coverage candidate in `D:\AI Projects\Taxora-Workspaces\codex-parallel-20261204`; port only nonduplicate behavior. Acceptance: valid 2025/2026 results include stable source evidence; bad digests fail; no source worktree is modified.
3. **P2 — year-package validation contract.** Depends on P0/P1. Acceptance: registry checks reject duplicate, missing, and inconsistent year/form rows; historical targets remain explicitly unsupported until independently sourced and calculated.

## Agent 2 — federal individual returns

Worktree: `C:\Users\Alex\.codex\worktrees\agent2\Taxora`  
Branch: `codex/taxora-agent2-federal`  
Status: active

1. **P0 — Form 461, Form 172, and Schedule 1 line 8.** Dependency: reviewed 2025 Form 461/172 schemas. Reconcile Form 461 lines 2, 3, 4, 5, 6, and 8 to return sources; route line 8p and Form 172 line 8a exactly once; bind NOL use to the same Form 461 digest, client/revision, Schedule D, AGI, and taxable-income controls. Acceptance: an end-to-end desktop return produces the expected line 8 and line 11a; every mismatch or unmapped source blocks; result remains non-fileable. Use the main checkout’s failing-first tests as acceptance guidance.
2. **P1 — next supported 2025 federal gap.** Depends on P0. Audit existing workpapers and examples in `D:\AI Projects\Taxora-Workspaces\continuation-20261201-b`; finish and connect a verified module instead of rewriting an existing slice. Acceptance: official source pinned, calculation connected to the return, boundary/refusal tests pass, checklist evidence updated.
3. **P2 — corresponding 2026 federal slice.** Depends on verified 2025 behavior and year-specific 2026 sources. Acceptance: 2026 calculations use 2026 rules only and explicit unsupported cases; historical work starts only after 2025/2026 targets are complete.

## Agent 3 — business, fiduciary, nonprofit, estate/gift, state/local

Worktree: `C:\Users\Alex\.codex\worktrees\agent3\Taxora`  
Branch: `codex/taxora-agent3-states`  
Status: active

1. **P0 — Mississippi Form 80-105 joint resident coverage.** Dependency: existing 2025 single-column implementation. Verify official 2025 form/instructions, add joint/combined resident calculations in the state module, and retain line-specific refusals elsewhere. Acceptance: exact boundary tests, source hashes, accurate coverage entry, focused tests pass; no app/UI edits.
2. **P1 — consolidate one existing 2025 state/business slice.** Depends on P0. Audit the uncommitted continuation worktree and committed business worktree; port only a complete, tested slice. Acceptance: calculation, authoritative source evidence, unsupported paths, coverage, and tests agree.
3. **P2 — matching 2026 jurisdiction slice, then historical years.** Depends on 2025/2026 priority coverage. Acceptance: year-specific law and forms verified; historical implementation begins sequentially with 2024 only after 2025/2026 state and federal targets are met.

## Agent 4 — records, UI, output, assembly, QA

Worktree: `C:\Users\Alex\.codex\worktrees\agent4\Taxora`  
Branch: `codex/taxora-agent4-assembly`  
Status: active

1. **P0 — assemble the reviewed 2025 Form 1040 draft package.** Dependency: existing reviewed-result schemas. Preserve official sequence, attach each supported schedule once, reconcile source lines and diagnostics, and block fileable output for incomplete coverage. Acceptance: synthetic mixed-schedule package has stable unique ordering, missing/stale/unreviewed evidence blocks, and fileable remains false.
2. **P1 — official Form 1040 output.** Depends on P0 and pinned official form. Audit the untracked `form1040_page1.py` candidate in `D:\AI Projects\Taxora-Workspaces\item-4-1`; retain verified layout work. Acceptance: supported lines match official captions/positions and source PDF hash; rendered/print-model inspection and tests pass; output remains a draft.
3. **P2 — client storage/import-export and end-to-end QA.** Depends on package and output contracts. Audit the untracked client-storage candidate in `D:\AI Projects\Taxora-Workspaces\client-storage`; acceptance: migration/backup/reopen and import/export tests preserve identity/revisions and sensitive-data limitations remain explicit. Release filing remains blocked until separately authorized and all gates pass.

## Existing-workspace audit snapshot

Inspected the worktree list and read-only status/logs on 2026-12-09. Several substantial local changes are not committed and are not integrated: `codex-parallel-20261204` has source-pin/coverage edits; `continuation-20261201-b` has wide coverage/CLI changes plus many untracked individual/business workpapers and examples; `client-storage` has untracked storage/docs/tests; `item-4-1` has regular-tax changes and an untracked Form 1040 page-one printer; `claude-cycle13` has an untracked Form 1041 Schedule I printer; `taxora-indiv-wt` has an untracked cross-check test. These are audit candidates, not approved merges. Source worktrees remain untouched; each assigned agent is validating and porting into its own branch.

## Development cycle 1 — live status (2026-12-09)

- **Agent 1:** P0 committed locally as `2bc201355` (`Reject incomplete tax rule source evidence`). Agent-reported focused verification: 46 passed, 124 subtests; pre-change tests failed as expected. P1 `taxora/result_evidence.py` and tests are in progress. Not yet integrated or independently rerun by the integration owner.
- **Agent 2:** P0 edits are underway in the isolated federal branch across Form 461, Form 172, Schedule 1 wiring, desktop bridge, and tests. The main checkout holds failing-first reconciliation expectations; no completion evidence yet.
- **Agent 3:** P0 Mississippi joint filing support and tests are underway. No source/test completion evidence yet.
- **Agent 4:** P0 package acceptance tests and assembler changes are underway. Initial focused run exposed missing Form 1040 line fixtures and an outdated diagnostic expectation; agent reports these are corrected, verification is pending. Candidate storage and page-one printer worktrees were inspected; existing contracts appear to overlap, so porting is conditional on proving non-duplicative behavior.
- **Integration owner:** four worktrees are attached and isolated. The aggregate full suite last passed 2,852 tests, 5 skipped, 1,595 subtests before this development cycle. New Form 172/expanded Form 461 acceptance tests are intentionally red until Agent 2 completes its isolated implementation. No agent commit has been merged yet.

## Integration gates

- Integrate only reviewed commits from the four assigned branches, one at a time, in dependency order.
- Run each slice’s focused tests, then the full suite and `compileall`/`git diff --check` after integration.
- Update `COMPLETION_CHECKLIST.md` with evidence, not optimistic status changes.
- Finish complete 2025 and 2026 federal/state/local targets before starting historical years; then proceed 2024, 2023, 2022, …, 2010.
- No unfinished, partial, or unverified return may be marked fileable.

## Development cycle 2 — integration update (2026-12-09)

- **Agent 1:** P0 source-evidence refusal, P1 result-provenance revalidation, P2 year-package grid validation, P0 dependency-graph type checking, and P0 pre-index package identity/schema validation are integrated as `3eb3ebfe3`, `97f43e0f5`, `1d5807703`, `c36f1c7`, and `2f5cb45`. Integration-owner focused runs passed 64 tests, 135 subtests for the engine/source/coverage group; compileall and diff checks passed. An additional 20 package tests and 4 subtests passed after Agent 4's package commit. The remote currently ends at `c36f1c7`; the newest package and schema commits await the next push.
- **Agent 2:** Form 461/Form 172/Schedule 1 P0 is committed in its isolated branch as `244c2e3`; the desktop line 9/11 propagation fix is included. Integration-owner combined run passes `tests/test_form1040_schedule1_wiring.py` and `tests/test_startup_smoke.py`: 41 passed, 4 subtests; compileall and diff checks pass. Agent 2 is updating the queue and has begun its selected 2025 linked K-1/NOL routing P1. Federal source mapping was checked against 2025 IRS Form 461 and its instructions; exact line refs align with the official form/instructions ([IRS Form 461](https://www.irs.gov/pub/irs-pdf/f461.pdf), [Instructions](https://www.irs.gov/instructions/i461)).
- **Agent 3:** Verified and integrated 2025 Mississippi Form 80-105 joint/combined calculations, spouse-column allocation, tax schedule, rounding, and refusals as `4da7ea208`; exact official PDF hashes were independently checked. Integration-owner focused run: 116 passed, 13 subtests; compile/diff clean. Agent 3 selected a bounded 2025 Form 1065 K-1 box 18 A/B/C mapping extension for P1; official form/source verification and focused tests are underway. The candidate worktrees remain untouched.
- **Agent 4:** P0 2025 Form 1040 draft package builder was integrated as `036c5c2`; integration-owner package tests passed 20, with 4 subtests. The package remains explicitly incomplete and non-fileable. Agent 4's uncommitted P1 Form 1040 page-one print model and desktop hookup are still under source/layout verification; UI changes in `app.py` are kept separate from Agent 2's federal bridge changes.
- **Integration owner:** Main is at `2f5cb45`, two commits ahead of remote (`036c5c2` and `2f5cb45`); an uncommitted synthetic source fixture in `tests/test_evidence.py` was updated to satisfy the new HTTPS source contract, and its focused test passes. A full D: suite before that fixture repair reported 2,877 passed, 5 skipped, 1,610 subtests, and five failures: four known unintegrated federal acceptance cases plus the stale synthetic source fixture. `.test-tmp/` is a pre-existing untracked directory and untouched. Agent branches remain isolated.
