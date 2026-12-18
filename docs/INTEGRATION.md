# Taxora integration overview (item 16.3)

This document describes how the Taxora modules fit together. It is drawn from `ARCHITECTURE.md`, `INTEGRATION_SPEC.md`, and the module names in `taxora/`. It does not describe interfaces beyond what those files state. Where a module's exact contract is not described in those files, this document says so. Snapshot taken while other sessions were still building; see `docs/RELEASE_NOTES.md` for status and evidence.

## 1. Engine

Source: `ARCHITECTURE.md`.

- One Taxora-owned calculation engine decides every tax result. There is no second engine and no upstream engine in the calculation path.
- `taxora/engine.py` is a declarative rule interpreter. `ARCHITECTURE.md` states it uses no dynamic code evaluation.
- `taxora/money.py` provides exact Decimal arithmetic with explicit cent rounding and no binary floats.
- Rule packages are immutable and versioned per year, jurisdiction and form (`taxora/rules.py`, `taxora/model.py`). Each source is pinned by SHA-256 in its metadata.
- `taxora/coverage.py` and `registry/` decide which year and form pairs may be calculated. Unsupported years and forms are refused, never routed to another year.
- Consequences stated in `ARCHITECTURE.md`:
  - Missing or invalid inputs suppress dependent results. A missing amount is not treated as zero.
  - Each calculated line keeps its input references and legal source IDs.
  - The rule graph is validated (unknown dependency, cycle, duplicate identifiers) before any calculation. Tests: `tests/test_engine.py`.
  - Any change to rule logic changes the package fingerprint.
- Upstream candidate engines are independent references only. They are not merged (`docs/upstream-evaluation.md`).

Per-form modules (for example `taxora/hoa_*.py`, `taxora/schedule_*.py`, `taxora/form8949.py`, `taxora/form1120_chain.py`) are workpapers that feed the engine's rule model. Their individual status is in `docs/RELEASE_NOTES.md`.

## 2. Print models

Sources: module names and `COMPLETION_CHECKLIST.md` items 3.6, 14.5 and 15.1-15.3.

- `taxora/hoa_print.py` produces a printable line summary with form captions for Form 1120-H. Official layout is TODO (item 3.6).
- `taxora/workpaper_viewer.py` and `taxora/return_evidence_viewer.py` exist as viewer modules. `ARCHITECTURE.md` and `INTEGRATION_SPEC.md` do not describe their interfaces.
- Government PDF printing, field mapping to official PDF names, and IRS attachment ordering are all TODO (items 15.1-15.3). Print preview and print for every form is TODO (item 14.5).
- There is no authorised output path to a filing. `PROGRESS.md` states no e-file transport or signature workflow is implemented.

## 3. UI model

Sources: module names and `PROGRESS.md`.

- `taxora/ui_session.py` holds session behaviour. `PROGRESS.md` records tests for coalesced edits, matched save acknowledgements, failed and stale saves, conflict rebasing, source override history, explicit zeros versus blanks, and navigation guards.
- `taxora/ui_theme.py` holds theme settings. Light and dark themes with optional accents are required by `AGENTS.md`.
- `taxora/ui.py` is the native window. `PROGRESS.md` records a 131-check real-window report that preserved saved financial inputs, metadata and revision.
- `scripts/verify_ui.py` is the verification helper named in `PROGRESS.md`.
- Required by `AGENTS.md`: UI UX Pro Max design system before UI work, single unified navigation, keyboard-first, compact accessible tables. `design-system/taxora/MASTER.md` is the generated design system per `PROGRESS.md`.
- The checklist marks the full UI (14.1-14.5) TODO. The native client preparation screen is the only UI recorded as verified.

## 4. Store

Sources: `ARCHITECTURE.md`, `INTEGRATION_SPEC.md`, `PROGRESS.md`, `docs/storage-design.md`, `docs/storage-v2.md`.

- Storage v1 (`taxora/storage.py`): one versioned SQLite-backed `.taxora` file per client or entity, covering all supported years. Autosave, revisions and optimistic conflict detection are recorded. Real-file concurrency suites have mixed results (see `docs/RELEASE_NOTES.md`).
- Audit history (`taxora/audit_history.py`) is a hash chain. It is not yet persisted to the `.taxora` store (item 13.4).
- Storage v2 is an opt-in schema under the same permanent client identity:
  - `taxora/return_identity.py`, `taxora/return_store.py`: separate return UUIDs, revision counters, immutable histories and heads.
  - `taxora/return_migration.py`: lossless v1 migration into an exclusive review-candidate file. It does not switch the active application.
  - `scripts/migrate_client.py` is the migration entry point named in `PROGRESS.md`.
- The v1 runtime remains the active application path. Automatic migration cutover has not been done.
- Encryption at rest is TODO (item 13.2). Data is synthetic only until it is complete.

## 5. How the parts connect

- The engine (section 1) computes results from pinned, versioned rule packages and validated inputs.
- Workpapers and schedule modules feed the engine's inputs and carry their source references.
- Diagnostics (`taxora/diagnostics.py`) are produced where inputs are missing or invalid. Their coverage across modules is partial (item 2.2).
- Print models (section 2) render engine output. They do not change it.
- The UI (section 3) edits inputs and displays results and diagnostics. It saves through the store (section 4).
- Aera import (`taxora/tb_mapping.py`, `taxora/tax_adjustments.py`, `docs/aera-import-boundary.md`): `INTEGRATION_SPEC.md` states that `prepare_import` produces review proposals only and does not post to Taxora or Aera. Tax-only adjustments return a new tax view and never change book data (item 12.3). Aera exporter contract, durable acceptance ledger, period semantics and approved adjusting-entry roundtrip are open integration gates.

## 6. Limits

- Coverage is partial: `PROGRESS.md` records 2024 federal Form 1120-H arithmetic as the only partial return, with filing blocked. The 2025 items are partial or done per form, as listed in `docs/RELEASE_NOTES.md`.
- No real client data, government PDF output, e-file path, or production Aera posting is claimed.
- Packaging and installer are not done (items 16.1 and 16.2).
