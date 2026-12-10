# Agent 4 work queue — client, UI, packages, QA

Scope: client management, UI, official form output, imports/exports, return assembly, and end-to-end QA. Work only in the Agent 4 worktree; do not modify shared engine, Form 1040 calculation bridge, or state modules.

## P0 — 2025 Form 1040 reviewed draft package

- **Dependencies:** current calculation result, reviewed-schedule result shapes, 2025 Form 1040 attachment catalog.
- **Blockers:** desktop calculations do not expose a uniform reviewed-source inventory, digest linkage, or complete-coverage assertion; current schedule summaries are not all printable complete schedule pages. This slice must remain draft-only and disclose/block absent or partial source coverage.
- **Acceptance:** deterministic unique page/attachment IDs and official catalog ordering; required attachment presence follows reviewed schedules and Form 1040 line triggers; validate 2025 identity, current result, source linkage/reconciliation; stale, missing, unreviewed, or partial schedule sources create blockers; every incomplete/unsupported case remains `fileable=False` and `return_complete=False`; no generic envelope can assert a complete/fileable return without a separately verified complete-coverage contract.
- **Evidence:** `tests/test_agent4_return_package.py`, focused package tests, full relevant suite, compile/diff checks. Stable handoff interface: `assemble_2025_1040_draft_package(result, current_input_digest=..., reviewed_source_digests=...)`; the caller must bind each reviewed schedule result digest to the currently rendered input digest. Desktop bridge hookup requires coordination with Agent 2 before editing `taxora/ui/app.py`.

## P1 — 2025 Form 1040 printable output

- **Dependencies:** P0’s deterministic draft package and reviewed source inventory; pinned official Form 1040 layout/captions.
- **Blockers:** current output is a readable line-summary draft, not official page layout; schedule attachment renderers and official form field mappings are incomplete.
- **Acceptance:** printable draft preserves official 2025 Form 1040 line order and verified captions/source hash; attachments are ordered deterministically; incomplete and unsupported records remain visibly marked non-fileable; rendered PDF or exact print-model regression evidence covers line placement, captions, required attachments, and diagnostics.
- **Evidence:** pending P0.

## P1 audit candidates — isolated workspace discoveries

- **Candidate A:** `D:\AI Projects\Taxora-Workspaces\item-4-1\taxora\form1040_page1.py` and its tests. Inspect read-only for pinned-source evidence, API compatibility, coverage gaps, and overlap with current `form1040_print.py` / `form1040_page1` inventory; port only into this Agent 4 checkout after those checks pass. Acceptance: focused tests pass here, source worktree remains untouched, and no duplicate form renderer is introduced.
- **Candidate B:** `D:\AI Projects\Taxora-Workspaces\client-storage` untracked client-storage implementation. Inventory files/APIs and compare with current `taxora/storage.py`, `encrypted_storage.py`, `backup.py`, and import/export flows; inspect read-only and port only non-duplicative verified improvements. Acceptance: existing storage contract remains compatible, focused migration/backup/import/export regressions pass, and source worktree remains untouched.
- **Dependencies:** candidate discovery and existing API/test comparison; candidate B may depend on P2 import/export needs.
- **Blockers:** source workspaces are external to this isolated branch; do not alter them. Porting is conditional on evidence and non-overlap.
- **Audit outcome (2026-12-09):** Candidate A's `form1040_page1.py` and tests perform line arithmetic (11a-15 and selected tax/payment subtotals), not page rendering. This Agent 4 checkout lacks that exact file, but its functionality overlaps `form1040_chain.py`, `form1040_schedule1_wiring.py`, `form1040_niit_wiring.py`, and the existing Form 1040 print captions/model; the source module is not an official renderer and was not ported. Candidate B is a schema-1 synthetic SQLite store without encryption; this checkout already has schema-2 audit history and separate encrypted storage/backup adapters. Its API is substantially duplicative and older, so it was not ported. Both source trees were inspected read-only and left untouched.

## P2 — client-container import/export/backup and native UI QA

- **Dependencies:** stable package format from P0/P1 and existing client storage/backup APIs.
- **Blockers:** end-to-end security and recovery policies are incomplete; do not imply production safety.
- **Acceptance:** synthetic-only round-trip import/export/backup/restore tests preserve client identity, revision/history, package diagnostics, and checksums; malformed, stale, oversized, or tampered packages fail closed; native UI smoke covers review → package → print/export and makes security/fileability boundaries visible.
- **Evidence:** pending P0/P1.

## P3 — historical years, sequentially

- **Dependencies:** 2025/2026 package boundaries and official annual sources.
- **Blockers:** prior years are not in scope until current-year core paths are complete; each year needs its own official forms, source hashes, and regressions.
- **Acceptance:** proceed in order 2024, 2023, 2022, … through 2010; each year adds year-pinned layout/catalog/source evidence and synthetic end-to-end output tests before advancing.
- **Evidence:** pending P0–P2.

## Development evidence

- Initial audit: branch `codex/taxora-agent4-assembly`, base commit `e1c69ab72`; checkout was clean. `taxora/package_assembly.py` only validated generic envelope structure and could return `fileable=True` while hard-coding `return_complete=False`. The UI `_draft_package_model` currently converts calculation lines and diagnostics only; it does not attach reviewed schedules.
- Current cycle: package-only implementation and tests verified: `python -m pytest tests/test_agent4_return_package.py tests/test_package_assembly.py tests/test_package_assembly_cli.py -q` → 20 passed, 4 subtests; `python -m pytest tests -q -k "not test_actual_file_inventory_preview_attach_and_replay"` → 2,858 passed, 5 skipped, 1 deselected, 1,599 subtests. Unfiltered suite has 2,857 passed, 6 skipped, 1,599 subtests and one unrelated `test_return_evidence.py` failure: its existing D:-only path guard rejects this mandated C: worktree. `python -m compileall -q taxora tests` and `git diff --check` passed. P0 package-builder acceptance is met at module level; desktop bridge handoff is pending Agent 2 coordination. P1 printable-output audit is next. Candidate audits: see P1 outcome above.
