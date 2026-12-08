# Unfinished work — Taxora

This checkpoint is an active, partial development snapshot. It is not ready for real-client preparation, filing, or production release.

## Highest-priority unfinished work

- Consolidate and review the many feature branches/worktrees into one verified release candidate; recent commits are parallel partial slices, not one complete product.
- Complete federal individual, business, fiduciary, exempt-organization, estate/gift, payroll, information-return, state, and local coverage with versioned authoritative sources.
- Finish official-form rendering, print reconciliation, diagnostics, import validation, e-file/export boundaries, signatures, engagement workflow, and filing safeguards.
- Finish the native UI beyond the current partial individual-return entry workflow.
- Complete deterministic dependency graphs, carryforwards, amendments, multi-year migration, and reviewed book-to-tax/Aera exchange workflows.
- Complete client-container security: encryption, access control, key recovery, encrypted backups, sensitive temporary-file handling, and restore tests.
- Integrate partial modules and synthetic examples only after focused and full-suite regression testing.
- Resolve remaining plain-error diagnostics and incomplete forms/workpapers identified in COMPLETION_CHECKLIST.md and PROGRESS.md.
- Add release-grade accessibility, performance, packaging, migration/rollback, signed builds, and installation testing.

## Known limits and cautions

- No complete return is authorized for filing; current work uses synthetic data only.
- Passing component tests do not establish full form, jurisdiction, calculation, or filing coverage.
- Numerous items are explicitly PARTIAL, including recent individual, fiduciary, insurance, credit, AMT, QBI, depreciation, loss, and business-form slices.
- The OpenTaxSolver ZIP in the canonical checkout is an external reference artifact and was intentionally excluded from Git.
- Parallel worktrees contain additional uncommitted or partially integrated work and must not be treated as automatically merged.
- P: currently remains the historical source while D: is the verified migration target; update stale path documentation deliberately.

See COMPLETION_CHECKLIST.md, PROGRESS.md, README.md, registry/coverage.json, and docs/milestone-gates.md for detailed evidence and gaps.
