# Agent 1 queue — engine and calculation integrity

## P0 — Type-check dependency graph edges

- **Dependencies:** Rule parameter schema validation.
- **Blockers:** None known; scoped to `taxora/engine.py` and engine tests.
- **Acceptance criteria:** Package validation proves every arithmetic dependency is monetary and every tax selector is a declared choice input; malformed graphs raise a structured package diagnostic before any arithmetic. Valid existing 2024/2025 rules and the 2026 ordinary-tax route stay stable.
- **Status:** Implemented in `taxora/engine.py`.
- **Evidence:** Package validation checks choice schema shape and uniqueness, requires arithmetic operands to be monetary, and requires a `tax` selector to be a declared choice input before graph execution.
- **Tests:** Agent-reported: 68 passed, 153 subtests; integration-owner focused suite: 59 passed, 136 subtests. Compile and diff checks passed.

## P0 — Validate package schema before graph indexing

- **Dependencies:** Rule operation and dependency validation.
- **Blockers:** None known.
- **Acceptance criteria:** Malformed package identity and input/rule/source records raise a structured `RulePackageError` before dictionary indexing, graph evaluation, or raw Python exceptions.
- **Status:** Implemented in `taxora/engine.py`.
- **Evidence:** Validates package type, year, jurisdiction/form/version identity, immutable source/input/rule collections, record types, and nonempty identifiers before constructing graph indexes. Added malformed identity regressions.
- **Integration finding:** A tax rule with a monetary second dependency is explicitly rejected as an invalid selector; selector choices must exactly match declared rates.
- **Tests:** Integration-owner focused suite: 65 passed, 140 subtests; compileall and diff checks passed.

## P0 — Refuse calculations backed by incomplete source evidence

- **Dependencies:** None.
- **Blockers:** None known.
- **Acceptance criteria:** Before arithmetic, every declared source must have a nonempty identity/title/locator, a tax year matching its package, an HTTPS URL, and a lowercase 64-character SHA-256 pin. Invalid evidence raises the structured `RulePackageError`; no calculation lines are emitted. Valid calculations remain deterministic and trace each output to source ids and input evidence.
- **Status:** Implemented in `taxora/engine.py` with regression tests in `tests/test_engine.py`.
- **Evidence:** `python -m pytest tests/test_engine.py tests/test_source_registry.py tests/test_tax_rates_2026.py -q` — 46 passed, 124 subtests passed. Pre-change regression run failed both new refusal tests as expected. `git diff --check` passed before queue update.

## P1 — Verify result evidence against the active request and package

- **Dependencies:** P0 source contract.
- **Blockers:** None known.
- **Acceptance criteria:** A reusable verifier recomputes the expected package and normalized-input digests and checks the result's trace/source catalog against the active package. It rejects stale or modified digests, absent trace citations, source metadata drift, and mismatched result identity. Valid 2025 and 2026 ordinary calculation results pass with reproducible evidence. Local artifact pins report VERIFIED only when the retained artifact's byte count and SHA-256 match; missing/mismatched sources stay UNVERIFIED.
- **Status:** Implemented. `taxora.result_evidence` compares the complete serialized result with a fresh calculation; `taxora.engine.verify_result` and `taxora.tax_rates_2026.verify_result` expose recalculation-based checks. The 2026 package digest now includes its source URLs and complete hash bundle. Ported `taxora.source_pins` provides safe local-file verification with verification-root confinement.
- **External workspace review:** Inspected `D:\AI Projects\Taxora-Workspaces\codex-parallel-20261204` read-only. Ported its distinct local source-file hash verification concept, with path-escape and expected-byte-count checks. Did not port its `coverage.py` `status` field: the candidate did not update the strict registry row schema or checked-in coverage snapshot, and the proposed status duplicates the current supported/unsupported calculation field.
- **Evidence:** `python -m pytest tests/test_engine.py tests/test_source_pins.py tests/test_source_registry.py tests/test_tax_rates_2026.py -q` — 52 passed, 126 subtests passed. `python -m compileall -q taxora tests` and `git diff --check` passed. New evidence refusal checks were observed failing before implementation and passing after.

## P2 — Define year-package validation contract

- **Dependencies:** P0/P1 evidence contracts.
- **Blockers:** Historical rule packages are not yet installed; do not imply tax-law coverage.
- **Acceptance criteria:** A reusable registry/schema validates uniqueness, required identity, source-year alignment, graph completeness, and explicit supported/unsupported year-form paths. Tests reject duplicate, missing, or inconsistent entries. 2025/2026 entries are explicitly enumerated only where installed; years 2024 backward remain unsupported until validated packages are added sequentially.
- **Status:** Implemented in `taxora/coverage.py`.
- **Evidence:** The validator now requires the full year/form/jurisdiction grid for the declared bounds, exact match to installed package ids and calculation status, package identifiers for validated calculations, and validated calculation coverage before any row claims `return_complete`. Historical year/form paths continue to be explicit unsupported rows. Red tests showed the validator previously accepted a deleted row and contradictory completeness claims.
- **Tests:** `python -m pytest tests/test_coverage.py tests/test_engine.py tests/test_source_pins.py tests/test_source_registry.py tests/test_tax_rates_2026.py -q` — 61 passed, 128 subtests passed. `python -m compileall -q taxora tests` and `git diff --check` passed.
