# Return instances and lossless migration implementation plan

> For agentic workers: execute this plan with superpowers:executing-plans. Root implements the storage slice; independent agents assess existing baseline artifacts and review the completed code.

**Goal:** Persist independently versioned returns within one synthetic client file and migrate v1 histories into an exclusive, lossless v2 archive.

**Architecture:** An opt-in ReturnStore uses indexed immutable versions and separate heads. Pure identity validation is separate from persistence. Migration reads a consistent v1 snapshot and preserves the original file and exact legacy rows.

**Tech Stack:** Python 3.13 standard library, SQLite, unittest, existing exact JSON codec.

**Spec:** docs/decisions/return-instance-storage-v2.md and docs/decisions/return-instance-storage.md.

## Global constraints

- Work only on P:\\AI Projects in the assigned repository.
- Use synthetic fixtures; never publish client databases, credentials or reference workbooks.
- Preserve every existing job and worktree. Do not stop, restart or duplicate existing baseline jobs.
- Tax years 2010 onward ONLY.
- Do not modify v1 storage.py or the native UI in this slice.
- Do not claim complete returns, additional calculation coverage, encryption or automatic cutover.
- Keep each source and evidence path explicit when committing.

## Review focus

- Unknown or conflicting historical scope remains unresolved; no dates or filing kinds invented.
- Failed/stale saves leave both the head and immutable history unchanged.
- Relationships are bound to retained revisions; cycles and cross-client/missing anchors are rejected.
- Legacy payload bytes, digest meaning, timestamps and metadata remain exact.
- An edited v1 source is detected before a caller considers migration; the check is explicitly point-in-time.

## Task 1: Explicit return identity

Files: taxora/return_identity.py; tests/test_return_identity.py.

Interfaces: normalize_identity(value: dict) -> dict; identity_issues(value: dict) -> list[str]; relationship_mismatches(identity: dict, target_identity: dict) -> list[str].

- [x] Write tests for unknown fields, explicit periods, 2010 boundary, exact types, invalid dates, confirmation completeness, original/amended anchors, detached returned values and conflicting scope.
- [x] Run the new tests and observe feature-missing failures.
- [x] Implement the strict schema and independent review issues without tax-law eligibility assumptions.
- [x] Run all identity tests and verify zero failures/errors/skips.

## Task 2: Independent transactional return storage

Files: taxora/return_store.py; tests/test_return_store.py.

Interfaces: ReturnStore.create(path, client_number, client_code, display_name, entity_type, synthetic=True); create_return(identity, data, provenance, correction_of=None); save_return(return_id, data, expected_revision, identity=None); get_return(return_id, revision=None); history(return_id); list_returns(tax_year=None); backup(destination). ReturnVersionConflict identifies return_id, expected_revision and actual_revision.

- [x] Write failing behavior tests against real SQLite for independent counters, stale revision rollback, immutable history, exact amounts, anchored relationships and cycles, confirmed-identity corrections, closed stores and tampering.
- [x] Implement the versioned schema, transactions and fail-closed validation.
- [x] Verify real-file create/reopen/backup and competing saved revisions.
- [x] Verify focused storage tests without replacing SQLite with mocks.

## Task 3: Lossless v1 migration and source-change detection

Files: taxora/return_migration.py; tests/test_return_migration.py; scripts/migrate_client.py.

Interfaces: migrate_v1(source, destination) -> ReturnStore; assert_source_unchanged(store, source) -> dict; CLI explicit source/destination arguments and synthetic-only confirmation.

- [x] Write failing tests using real v1 and v2 files: exact archive and metadata/history preservation, unknown scope, new native revision without archive rewrite, existing-target refusal, source metadata edit and source financial edit detection.
- [x] Implement consistent read-only source capture, exclusive target creation, archive validation and point-in-time source reconciliation guard.
- [x] Run the focused migration tests and CLI behavior checks.
- [x] Run the unchanged core/session regression set once; any broader run must resolve a concrete shared-runtime risk.

## Task 4: Review and publish verified source

Files: README.md; PROGRESS.md; docs/storage-v2-verification.md; registry/storage-v2-verification.json; bounded observation updates if collected.

- [x] Obtain independent fresh code review; fix important findings with focused regressions.
- [x] Record exact commands, results, source hashes and remaining limitations. Preserve prior failed storage evidence.
- [x] Verify staged paths, whitespace, committed hashes and private remote branch without force.
- [x] Commit verified changes and publish the isolated development branch. Leave all background jobs intact.

## Execution rulings

The existing foundation worktree is already isolated, clean and at 56c1fb7d9042cba167939ff68214fcfb22ca6501. Reuse it; do not create another checkout. Tool helpers available only in the cloud are not run against the Windows project: use a plan-specific P: ledger and bounded host commands. The user's direct implementation authorization supersedes additional plan-approval pauses. No UI changes are part of this plan, so the existing UI UX design system is retained.

## Final verification decision

All 42 new v2 cases and the unchanged 42 core/36 session checks passed on the final working source. The persisted insertion guards change schema enforcement during both native creation and migration, so the complete new v2 suite was rerun once after promotion. This closes the original fixture-cleanup failure on the corrected source. The old full v1 storage suite was not repeated. Details and exact byte identities are in docs/storage-v2-verification.md and registry/storage-v2-verification.json.

Publication uses an explicit path allowlist, exact tested/staged/committed byte binding and a non-force push of the existing private foundation branch. The existing worktree and background jobs are preserved; no menu or cleanup is added because the user already authorized implementation, verified commits and private publication.
