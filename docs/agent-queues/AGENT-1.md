# Agent 1 queue — engine and calculation integrity

## P0 — Refuse calculations backed by incomplete source evidence

- **Dependencies:** None.
- **Blockers:** None known.
- **Acceptance criteria:** Before arithmetic, every declared source must have a nonempty identity/title/locator, a tax year matching its package, an HTTPS URL, and a lowercase 64-character SHA-256 pin. Invalid evidence raises the structured `RulePackageError`; no calculation lines are emitted. Valid calculations remain deterministic and trace each output to source ids and input evidence.
- **Status:** Implemented in `taxora/engine.py` with regression tests in `tests/test_engine.py`.
- **Evidence:** `python -m pytest tests/test_engine.py tests/test_source_registry.py tests/test_tax_rates_2026.py -q` — 46 passed, 124 subtests passed. Pre-change regression run failed both new refusal tests as expected. `git diff --check` passed before queue update.

## P1 — Verify result evidence against the active request and package

- **Dependencies:** P0 source contract.
- **Blockers:** None known.
- **Acceptance criteria:** A reusable verifier recomputes the expected package and normalized-input digests and checks the result's trace/source catalog against the active package. It rejects stale or modified digests, absent trace citations, source metadata drift, and mismatched result identity. Valid 2025 and 2026 ordinary calculation results pass with reproducible evidence.
- **Status:** Queued; audit indicates calculation results are mutable and no shared API verifies persisted result digests before reuse.

## P2 — Define year-package validation contract

- **Dependencies:** P0/P1 evidence contracts.
- **Blockers:** Historical rule packages are not yet installed; do not imply tax-law coverage.
- **Acceptance criteria:** A reusable registry/schema validates uniqueness, required identity, source-year alignment, graph completeness, and explicit supported/unsupported year-form paths. Tests reject duplicate, missing, or inconsistent entries. 2025/2026 entries are explicitly enumerated only where installed; years 2024 backward remain unsupported until validated packages are added sequentially.
- **Status:** Queued.
