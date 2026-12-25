# Taxora integration overview (item 16.3)

Updated 2026-12-25 for version 1.0.10. This document describes how the shipped modules fit together. `ARCHITECTURE.md` holds the long-form design; `PROGRESS.md` and `COMPLETION_CHECKLIST.md` hold the evidence.

## 1. Engine

- `taxora/engine.py` is the declarative rule interpreter. It uses no dynamic code evaluation.
- `taxora/money.py` provides exact Decimal arithmetic with explicit cent rounding; tax code does not use binary floats.
- Rule packages are immutable and versioned per year, jurisdiction and form (`taxora/rules.py`, `taxora/model.py`). Sources are pinned by SHA-256 in `data/*-sources-sha256.json`.
- `taxora/coverage.py` and `registry/` decide which year and form pairs may be calculated. Unsupported years and forms are refused, never routed to another year.
- Per-form modules (`taxora/form1040_from_data.py`, `form1065_return.py`, `form1120_return.py`, `form1120s_return.py`, state modules and the schedule modules) are workpapers that feed the engine and produce exact line results. Missing or invalid inputs suppress dependent results; a missing amount is not treated as zero.
- Upstream engines are independent references only. They are not in the calculation path (`docs/upstream-evaluation.md`).

## 2. Printing

- `taxora/form_library.py` finds, hash-verifies and if needed downloads the blank official PDFs. A template is used only when its SHA-256 matches the map.
- `taxora/field_map_generated.py` and `data/pdf_field_maps/` hold the generated field maps (67 maps, including 2024 maps and `1120sm3-2025.json`). Generated captions are merged with hand-checked overrides from `data/pdf_captions/`.
- `taxora/pdf_fill.py` fills text fields and check boxes on the official forms.
- Official set builders exist for Form 1040 (`form1040_pdf.py`), Form 1065 (`form1065_pdf.py`), Form 1120-S (`form1120s_pdf.py`) and Form 1120 (`form1120_pdf.py`, including Schedule C, Schedule J, Schedule K, Schedule L, M-1, M-2 and separate Schedule M-3 placement). Form 1125-A and 1125-E are attached where required.
- `taxora/print_set.py` orders attachments by IRS sequence (`data/pdf_print/attachment_sequences-2025.json`) and refuses missing required attachments when called with `require=True`. `taxora/copies.py` and `package_assembly.py` produce government, client and preparer copies.
- `taxora/print_preview.py` renders previews for mapped forms. Per-partner K-1 controls and the older 1065/1120/1120-S print models are not all routed through the preview yet.

## 3. UI

- `taxora/ui/workspace.py` is the Tk preparer workspace: client and year navigation, form search, dense entry, live calculation, autosave with close guard, revision restore, Light/Dark themes, keyboard shortcuts, diagnostics, print, backup and audit views.
- `taxora/ui/return_entry_screen.py` and `taxora/form_screens.py` build entry screens for every mapped form. Captions are advisory machine-read text with hand-checked overrides on listed pages.
- `taxora/ui/hoa_screen.py` is the Form 1120-H editor; `taxora/ui_personal_return_screen.py` is the personal return screen. `taxora/ui/diagnostics_panel.py` jumps to the input field for mapped targets.
- UI behaviour is tested under a Linux virtual display. A real-window click-through on Windows remains open (checklist 14.1-14.6 and 16.1).

## 4. Store

- `taxora/storage.py` stores one `.taxora` SQLite file per client or entity. It provides clients, drafts, autosave, revision history, restore, read-only open and an append-only SHA-256 audit chain (`taxora/audit_history.py`).
- `taxora/backup.py` creates and restores AES-GCM encrypted backups (`taxora/encrypted_storage.py` is the encryption adapter). Encryption at rest is available but not default-on; the owner moved default-on to v1.1.
- Storage v2 modules (`return_identity.py`, `return_store.py`, `return_migration.py`, `return_store_client.py`) are an opt-in synthetic-only schema. The desktop workspace can open one v2 return or save a separate v2 copy from the Audit screen (`Workspace.migrate_to_v2`); v1 remains the default and there is no automatic cutover or encryption (see `docs/storage-v2.md`).
- `taxora/firm_directory.py`, `firm_access.py`, `practice.py` and `practice_store.py` add firm/practice models; they are not encrypted and do not have full Tk screens.

## 5. How the parts connect

- Input screens edit values and write through `storage.py`; `autosave_draft` saves and creates revisions.
- Calculation modules compute exact line results. Results flow into entry screens, diagnostics and print-set builders.
- Diagnostics name the missing or invalid input and can resolve the screen and field to jump to.
- Import (`taxora/data_import.py`, `prior_year_rollover.py`) and Aera boundary modules (`tb_mapping.py`, `tax_adjustments.py`, `aera_line_mapping.py`) produce review proposals only. They never post to Taxora or Aera automatically.
- `taxora/book_to_tax_workpaper.py` ties one validated line-mapping proposal through tax-only adjustments to tax lines and prints a plain-text workpaper. It refuses mismatches, unknown or non-tax accounts and negative tax lines; it never posts.
- `taxora/fixed_asset_ledger.py` is the 2025 fixed-asset workpaper (Form 4562 lines 14/17, Form 4797 lines 6/13) for MACRS GDS 3-20 year property; unsupported cases are refused.
- `taxora/document_intake/` reads synthetic or text-layer documents into review proposals only; real OCR is not tested. Limits and backends are in `docs/DOCUMENT_INTAKE.md`.
- `taxora/filing_state.py` records append-only filing evidence (draft to filed, plus e-file statuses). `submit_efile` always refuses; e-filing is not available (`docs/EFILING.md`).
- `taxora/filing_readiness.py` and `return_review.py` provide review gates and include a `filing_state` section; they are not wired into every print set or screen.

## 6. Limits and release gates

- No complete return is filing-ready. Every figure needs preparer review. No e-file transport or signature workflow exists.
- Coverage is strongest for tax year 2025 federal forms 1040, 1065, 1120 and 1120-S. Partial 2024 and 2026 individual paths fail closed on unbuilt items. State returns cover resident individual returns and selected lines only.
- Missing sources are listed in `BLOCKED_SOURCES.md`. Open judgment calls are explained in `docs/DECISIONS_V1.md`.
- Release 1.0.2 is unsigned. The Windows workflow builds `Taxora-1.0.2.exe` on a Windows runner and attaches it to the GitHub release; code signing and a real-window Windows check remain open. Android is not built.
