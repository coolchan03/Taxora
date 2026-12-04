# Taxora progress

## Current milestone: initial platform foundation (2026-11-30)

Canonical project: `P:\AI Projects\Taxora`. Development uses isolated `P:\AI Projects\Taxora-Workspaces\*` Git worktrees. All acquired references, dependencies, environments, logs, and build artifacts remain on P:. No real taxpayer data is used.

### Repository and architecture

- Required project instructions were read. Initial requirements commit: `4d04200`.
- The GitHub repository `coolchan03/Taxora` was verified through the host's existing Git authentication as private, with main as its default branch. The connected GitHub app did not have access to the new repository; host Git is the working access route.
- Selected one original Python deterministic runtime and immutable year/jurisdiction/form packages. Upstream engines remain isolated evaluation references. No competing engines are merged into production.
- The client-file architecture uses one versioned SQLite-backed .taxora file for a permanent entity and all supported years. The initial backend is restricted to synthetic data until encryption/access/recovery controls are reviewed.

### Implemented and under verification

- Exact decimal input parsing, a validated declarative dependency graph, deterministic package/input fingerprints, and transitive input/legal source tracing.
- A partial 2024 federal Form 1120-H arithmetic package. Qualification, unsupported required attachments, incomplete coverage, and filing are blocking diagnostics. Other returns/years remain explicitly unsupported.
- A machine-readable federal/state/DC coverage-target registry for 2010 onward. Family targets are not claims that every listed tax exists in a jurisdiction or that all actual state/local forms have been inventoried.
- Client identity, annual drafts, transactional history, optimistic revision conflicts, safe identity-only backward transfer, and consistent backups are being verified in the client-storage worktree.
- Aera import proposal validation and explicit arithmetic-context isolation are in progress. Preparing an import does not post it to a return or to Aera.
- UI UX Pro Max is pinned at `8dcc92c1970fa40d204dcdcce42bda9862371501`. The actual original generator ran successfully from its acquired ZIP. The restrained finance design is being adapted to dense native professional preparation screens.

### Test evidence so far

- Root engine/coverage baseline: 21 tests passed, 0 failures, 0.152 seconds; log `.artifacts/engine-green.log`.
- A subsequent regression reproduced an inherited Decimal-trap failure; an Aera import test suite was added before implementation. The latest current suite was intentionally red pending those changes. The earlier green baseline does not imply the current expanded suite passes.
- Client-storage baseline tests were observed red before implementation. Green suite and locking/error-classification regression are pending review.

### Acquisition and baseline work

- Candidate upstream archives are pinned, hashed, and stored outside published source. Actual download/build/license results are being collected by the upstream worktree.
- Actual TelosTax, OpenTaxEngine, and Filed OpenTax build/test commands must finish or record reproducible failures before the baseline milestone can be called complete.
- Excel1040 original-author links for 2010 onward and official federal/state/local reference downloads run independently. A source-label conflict and a separate forecast edition are preserved rather than silently reassigned to tax years.
- Local references and workbooks are ignored by Git. Downloaded forms are not evidence of implemented tax coverage.
- REA is limited to authorized research evaluation; no proprietary software or client data is targeted.

### Current operational constraint

New Tunnel intermittently times out, and P: is heavily active because another project is working on the same host. Remote tool calls are sequenced and large source writes are staged through Python on P:. Existing unrelated processes are preserved.

### Remaining foundation gates

Complete the actual upstream builds/test reports and archive/license manifest; audit exact reference counts and source hashes; finish and review import/storage/UI work; visually verify the native preparation screen; run the integrated suite; update this record with exact changed files and results; commit verified changes and publish the private Git repository.

### Coverage and release gaps

No complete production return, professional-data encryption, OCR pipeline, AI/MCP tools, government form printing, signature workflow, or e-filing transport is implemented. Comprehensive federal business/individual/fiduciary/exempt/estate/gift schedules, state/local taxes, depreciation, basis, carryforwards, reconciliation, and multistate support remain explicitly planned coverage. Critical errors cannot be bypassed to file.

## Continuation: verified calculation and import additions

The user directed additive development to continue on P: and explicitly declined stopping any running work. No further termination, suspension, repair, dismount, or cleanup is part of this continuation.

### Verified root result

`python -B -m unittest discover -s tests -v` in the foundation worktree completed with **35 tests passing in 0.149 seconds**, with no failures or errors. Full output: `.artifacts/foundation-green.log`.

This supersedes the earlier intentionally red root-suite checkpoint. The inherited Decimal-trap regression is fixed using a fresh explicit Context. Aera proposal validation now passes its balanced/unbalanced, identity/year, duplicate-content, changed-export, exact-input, source-split, and book-depreciation tests. CLI JSON parsing and explicit coverage queries also pass.

Verified root implementation files include `taxora/money.py`, `taxora/model.py`, `taxora/engine.py`, `taxora/rules.py`, `taxora/coverage.py`, `taxora/integration.py`, and `taxora/__main__.py`, with tests in `tests/test_engine.py`, `test_coverage.py`, `test_integration.py`, and `test_cli.py`. GUI integration, independent review, and the separate storage suite remain outstanding at this checkpoint.

### UI skill and baseline execution

The pinned UI UX Pro Max installation was confirmed, including archive SHA-256 `3290332295ff6734311751f1432c63df83f0c4c21bb438987776dd1eed1f7740`. The narrower tax-preparation product query found no exact profile; the reviewed adjacent finance profile is adapted in `design-system/taxora/pages/preparation.md`.

The upstream design generator's hard-link publication failed on exFAT. A wrapper compatibility addition uses Windows non-overwriting rename for the generator's own completed temporary design files. Original upstream archive contents are unchanged. Successful final design persistence must be checked separately.

An additive upstream runner, `test_upstreams_v3.py`, was launched. It records commands that exceed an observation threshold and waits for their natural exit; it does not terminate them. The older queued runner observed the active v3 job and skipped its launch, confirmed by `BASELINES_ALREADY_ACTIVE ['21884']`. No comparative engine build or accuracy result is inferred from launch status.

### Storage verification in progress

The existing storage run observed successful abrupt-exit recovery, consistent backups, and safe backward identity transfer. The added real-lock test reproduced an incorrect corruption classification. A narrow constructor fix and the expanded 24-test storage run were launched separately, leaving the earlier run in place. Their final results must be collected before claiming storage verification complete.

## Reviewed core additions: 41 tests passing

The expanded foundation suite completed with **41 tests passing in 0.223 seconds**, exit code 0. Evidence: `.artifacts/review-green.log`. The preceding regression run reproduced the review findings (41 tests, 5 failures and 7 errors) before the fixes. Tests cover controlled errors for malformed source references, exact fractional rates, official-source evidence, and retention of the full import envelope.

Independent review of the original source and the exact executed patch approved the explicitly partial, nonfilable core. The follow-up reviewer verified the patch behavior in memory; the revised remote source reread timed out, so the remote suite and retained-original hash verification are lead/reference evidence.

Changes resolving review findings:
- `taxora/engine.py` validates input/source container shapes and exposes a source catalog; absent/malformed source pins add a critical diagnostic.
- `taxora/rules.py` binds both 2024 IRS originals by their verified SHA-256 values.
- `taxora/model.py` adds the source-catalog evidence contract and states the normalized input-digest scope.
- `taxora/integration.py` retains an independent complete `source_envelope`; period validation still requires review.
- `taxora/money.py` has a separate exact fractional-rate parser. Its synthetic test adds arithmetic capability, not a production tax year or return.
- `tests/test_evidence.py`, the expanded integration tests, and the CLI regression reproduce and protect these behaviors.

Complete operand/parameter schema validation for externally supplied developer rule packages remains a nonblocking framework-hardening task. Only the installed reviewed package is selected by the public calculation entry point. The current `input_digest` describes accepted normalized values and source references, not the entire original request.

### Acquisition evidence now collected

All **19 candidate upstream repositories** have successful pinned archive records. Each record has a full revision, archive SHA-256, size, and license-file evidence. IRS Direct File is included at `e365f9f43446010af36cccf7edecc52953c00fe9`, archive SHA-256 `4db4c521337d97815e6faacda53518cf89430976354ba61af916a80a41d8e60b`. These are source archives, not Git history clones. Upstream build results remain separate and are not inferred from acquisition.

The reference snapshot captured 2026-12-01 04:09:18 UTC and completed 04:12:52 UTC recorded:
- Excel1040: 22 downloaded records, one failed optional 2014 Lite link. Main workbooks for every year 2010â€“2025 are represented; the two 2023 files are distinct revisions and match their labels. The 2026 forecast remains separately labeled.
- Federal IRS: 108 downloaded records out of 3,369 planned.
- Selected state/local collection: 68 downloaded records out of 821 planned, then comprising 61 Louisiana and 7 Mississippi records. Local and additional state acquisitions remain pending.
- Tax-authority directory: 51 of 51 state/DC jurisdiction records with taxation links.

Counts are timestamped acquisition-ledger evidence, not complete tax-form or calculation coverage. Long-running collection jobs continue naturally.

### UI and storage evidence

UI UX Pro Max's generated `design-system/taxora/MASTER.md` now exists (234 lines), with the reviewed native preparation override. Original quick/pro guidance and the MIT license are installed. The wrapper compatibility addition publishes new design files on Windows/exFAT without overwriting an existing master.

All **25 UI-session behavior tests passed in 0.031 seconds**, exit code 0. They cover coalesced edits, matched save acknowledgements, failed/stale saves, conflict rebasing, source override history, explicit zeros versus blanks, and navigation guards.

The real SQLite locking regression now passes after the constructor error-classification fix. The full 24-test storage suite remains in progress. The native widget implementation and actual-window verification have been staged/launched separately; their success must be collected before being claimed.

## JSON export and storage integration correction
The actual native UI save reproduced a strict-JSON rejection because dataclasses.asdict retained diagnostic field tuples. The failed first UI fixture was preserved. Core CalculationResult.to_dict now exports diagnostic fields as JSON lists while leaving the immutable internal Diagnostic tuples unchanged.
The targeted regression first failed for both the partial installed return and an unsupported return. After correction, the full core suite passed **42 tests in 0.186 seconds**, exit code 0. Evidence: .artifacts/json-contract-green.log. Source changes: taxora/model.py and tests/test_evidence.py.
Native window verification will rerun in a fresh synthetic workspace against this corrected exporter; no success is claimed until that result is collected. Additional UI session identity/type guards are being verified in the separate client-storage branch. The full SQLite and upstream build jobs continue naturally.

## Upstream source and license milestone
All 19 requested candidate repositories are acquired as immutable full-commit source archives on P:, with full commit SHAs, archive SHA-256 values, byte counts and pinned license-file evidence. The independently reviewed source-only payload is now integrated: UPSTREAM_MANIFEST.json; docs/upstream-evaluation.md; scripts/acquire_upstreams.py; scripts/test_upstreams.py; registry/upstream_baselines.json; third_party/license-evidence.json; third_party/README.md.
Both reproduction scripts passed syntax and no-process-termination AST checks. The three priority baseline records retain known target pins and explicitly pending results. Unperformed source-integrity comparisons are labeled not yet verified, not mismatches. Normal import bytecode suppression does not imply pip/ensurepip cannot generate bytecode inside the P: environment.
No competing engine implementation was copied into Taxora. TelosTax is a permissive candidate subject to independent rule/dependency validation; Cameron's missing actual license grant remains unresolved; Filed's AGPL/commercial and reserved MeF notices require a deliberate rights strategy. Bundled OpenTaxSolver obligations, model licenses and third-party dependencies remain separate admission reviews. REA is evaluated for authorized interoperability only; no proprietary target was analyzed.
The active original baseline job continues naturally. At the last collected output, Cameron source extraction was complete and P: virtual-environment creation was running; no completed upstream calculation-test result had yet been observed. Host-only execution was also considered, but Cameron's authored compute module requires unavailable yaml, and the CLI also requires click/rich/pypdf. No stubbed substitute or duplicate environment was launched.

## Reference tooling and timestamped acquisition milestone
Integrated four hash-verified, syntax-checked workflow sources (scripts/acquire_references.py, scripts/acquire_state_local.py, scripts/build_agency_registry.py, scripts/audit_references.py), the 51-jurisdiction authority directory (registry/tax_authorities.json), and the source-only reference milestone Markdown/JSON named reference-milestone-20261201T041252Z.
The snapshot covers 22 successful Excel1040 downloads, 108 IRS documents, and 68 Louisiana/Mississippi documents at its stated interval. Main workbook years 2010-2025 are all present; the optional 2014 Lite author's link redirects to account sign-in and remains blocked. It contains no sign-in response/session data. The separately classified 2026 forecast is not a completed tax-year workbook or a calculation package.
The original independent audit had rehashed 56 artifacts, including all 22 workbooks and both 2024 Form 1120-H source bindings, at the last observed checkpoint. Its bulk audit/export process continues naturally in its own worktree and has not been represented as complete. No duplicate acquisition or audit job was started for this integration.
Original references, workbooks, PDFs, ledgers and build outputs remain outside published source. No workbook macros/formulas were run. Acquisition counts and agency links do not establish nationwide forms or calculation coverage. A punctuation encoding correction was applied only to the new foundation Markdown copy and verified against the reviewed corrected SHA-256; original source files and jobs were left intact.


## Native client preparation and supplemental engine checkpoint

The reviewed client implementation is integrated with the existing deterministic core. The source checkpoint includes four runtime modules, two behavioral/storage test modules, the UI verification helper and storage design. Client identity, transactional multi-year drafts, history, consistent backups, conservative identity transfer, threaded/coalesced saving, conflict review, source overrides, dense entry, source navigation, diagnostics and light/dark/accent presentation are implemented for synthetic development.

Final source changes fixed established-form deletion during rebase, exact JSON-type acknowledgement checks, unrelated metadata overwrites, mapped-pane initialization, worksheet reading order/labels and selected-tab F 6 focus. Independent review closed the identified issues. The three actual own-window screenshots were visually inspected and approved.

Fresh integrated verification passed 42 core tests and 36 pure session/worksheet tests with no failures/errors/skips. The final real-window report passed 131 checks and preserved existing saved financial inputs, metadata and revision. The native Windows launcher reported Taxora 0.1.0 foundation through the verified Python 3.13 runtime. Exact evidence and hashes are in registry/client-foundation-verification.json; the user-facing development workflow and limits are in docs/client-preparation-foundation.md.

The existing 23-test and 24-test real-file storage suites were still running at last observation; full completion is not claimed. They were not stopped or duplicated for integration. The original ordinary Git/acquisition/baseline jobs also continue independently. This isolated source checkpoint preserves their worktrees and indexes.

The Cameron OpenTaxEngine supplemental run executed two unchanged synthetic examples with a genuinely pinned PyYAML dependency. It found two exact family-example expectation failures and a single-filer/joint-bracket mismatch, plus recorded approximate refund differences without inventing a tolerance. All 19 authored source files matched the pinned archive before/after. The process exited 1; this is a limited/failing evaluation, separate from the pending full installation/CLI/build baseline. See docs/cameron-smoke-20261201.md and registry/cameron-smoke-20261201.json. Its original local result/log/wheel remain preserved.

The reference export audit separately reached its commit formatting gate and reported one excess blank line at EOF in an owned helper. Read-only diagnosis found only the seven intended staged additions and no staged deletions. A source-only repair and index-preservation improvement are being prepared; the already-published reference milestone remains available.

Coverage remains partial 2024 federal 1120-H only. No complete return, government PDF, e-file pathway or real-client security release is claimed. All other registered coverage rows remain explicit targets/unsupported combinations. The architecture now explicitly describes migration to independently versioned return instances for jurisdiction, period and amendment relationships, preserving permanent client identity and provenance.

Source text is normalized to LF with a single trailing newline in Git; original executed evidence and exact source-disk hashes are retained separately. This commit uses command-scoped fastimport.unpackLimit=0, preserves existing author/committer identity, refuses active commit hooks rather than bypassing them, and touches only an explicit source whitelist. No client databases, downloaded workbooks/PDFs, upstream archives, dependency files or captures enter published source control.

## Storage concurrency observation - 2026-12-01T06:17:45.055466+00:00

The client source checkpoint 1c374f56dbeccb3d11a9dcd1ca8497082523a849 was published and its private remote branch SHA verified. Its 42 integrated core tests, 36 integrated session tests and 131 final visual-only native-window checks remain distinct from the full storage suites.

The original 23-case storage run has now emitted FAIL and ERROR for test_simultaneous_writers_do_not_lose_updates, then passed the tampered-history test and continued to the final transfer-error case. The final traceback and process exit are still pending. The current 24-case run has passed path-extension validation and is running reordered JSON keys, with no failure observed at the last read. Neither full suite is claimed to pass.

Read-only source review established a test-lifetime weakness: its per-thread join(timeout=20) is followed immediately by an assertion, which can skip joining remaining workers before TemporaryDirectory cleanup. The method is unchanged between the two suites; the newer constructor fix only changes busy-error classification. The observed failure's exact cause and any production data-loss defect are not yet established. Existing tests continue naturally, and no speculative source correction or duplicate suite was launched.

This evidence-only update changes registry/client-foundation-verification.json, docs/client-preparation-foundation.md and this progress record. No runtime, test, client database, source reference or calculation coverage changed. The original source checkpoint and failure evidence remain preserved.

## Client worktree integration - 2026-12-01T06:45:58.487236+00:00

The published client source snapshot 3368a8536270cd81c55963db049d78d0db1270e4 is now materialized into the foundation worktree after the ordinary source/provenance commit 646d14025a29a1c6739f37abca2fe6edef3a4ae1. This preserves that branch's existing progress history and adds the client checkpoint sections above. Existing runtime files retain their exact previously verified bytes. The two client test files are copied from the frozen source; no test was launched by this materialization.

Since the earlier storage observation, the original 23-case suite finished naturally with one failure and one cleanup error in 10943.858 seconds. The traceback identifies the timed thread-liveness assertion and subsequent WinError32 cleanup of a still-open fixture. The current 24-case run has also emitted FAIL and ERROR for the unchanged concurrency method and continues at its last observed stage. No full passing storage suite or production data-loss defect is claimed. The independent reviewed candidate under client-storage/.artifacts/storage-concurrency-candidate has entered one focused test against unchanged storage.py; its result remains pending observation.

The accepted return-instance storage direction is documented in docs/decisions/return-instance-storage.md. It selects separately indexed return versions and a lossless legacy archive while retaining permanent client identity. No v2 schema or migration is implemented. Tax coverage and the synthetic-only security boundary are unchanged.

## Client integration and verified concurrency correction

The ordinary foundation branch now integrates the native preparation client and client container on top of source/provenance checkpoint 646d14025a29a1c6739f37abca2fe6edef3a4ae1. The accepted return-instance direction is documented in docs/decisions/return-instance-storage.md: distinct return identities and indexed versions, per-return optimistic checks, dated facts and a lossless legacy archive. This is a design decision; schema v2 and migration are not implemented.

Fresh verification completed at 2026-12-01T07:02:22.346342+00:00. The integrated source passed 42 calculation/import/core tests in 0.173013 seconds and 36 pure session/worksheet tests in 0.041365 seconds. All failure, error, skip, expected-failure and unexpected-success counts were zero. Every imported runtime path resolved into this worktree; its hash was unchanged before and after execution. The final source preflight removed no bytes. The separate 131-check native-window report and actual launcher verification remain pinned in registry/client-foundation-verification.json.

Both original real-file storage suites finished naturally. The original 23-case run exited 1 with one failure and one cleanup error in 10943.858 seconds. The current 24-case run exited 1 with the same harness failure and cleanup error in 9834.926 seconds; its other 23 cases passed. Both tracebacks identify the old 20-second thread-liveness assertion and subsequent WinError32 temporary-file cleanup while a worker still held the database. Those failed harness runs never reached their winner/conflict/history assertions and do not establish production data loss.

The reviewed replacement owns all worker lifetime through completion and closure. Its focused test passed separately against unchanged storage.py: one test, 529.131 seconds, exit 0. The observed path was retried_after_busy: one actual save, one genuine SQLITE_BUSY, both worker connections closed, then the identical stale payload/revision raised actual VersionConflict. The current snapshot exactly matched the winner and history was exactly the initial and winning revisions. No direct simultaneous-conflict path or clean full-suite rerun after promotion is claimed.

Promotion at 2026-12-01T06:50:41.155267+00:00 preserved the original raw test, verified candidate SHA c7e1f58b43273a8a94a1e2fd695469be13002b7f96b6e785b488ec1dd74415c7 in both worktrees, and established AST equality of the other 23 test methods. Independent review was code review, not a separate execution. Detailed observed results and fingerprints are in docs/storage-verification.md and registry/storage-verification.json. Raw database fixtures, tracebacks, screenshots and test outputs remain excluded from Git.

This checkpoint integrates taxora/storage.py, taxora/ui_session.py, taxora/ui_theme.py, taxora/ui.py, tests/test_storage.py, tests/test_ui_session.py, scripts/verify_ui.py, docs/storage-design.md and the client/storage verification records; updates README.md and docs/architecture.md; adds the return-instance decision; and retains the supplemental Cameron harness/results and upstream evaluation already published in the separate client source checkpoint. Only explicit reviewed source paths enter the commit.

Coverage remains partial 2024 federal 1120-H arithmetic with filing blocked. Real-client encryption/access control, same-field client-metadata conflict policy, multi-return migration, document intake, official packages, production Aera posting and authorized e-filing remain unfinished. The Telos and Filed build jobs and reference acquisition/export work continue separately; a launch, extraction progress or validator regression pass is not an upstream calculation/build pass. The initial master assignment is not represented as fully complete.

## Completed reference data and scoped upstream observation

The source checkpoint now includes the completed reference audit snapshot at 2026-12-01T04:29:32.055573+00:00. Root independently verified the exact raw hashes of registry/reference_sources.json, docs/reference-coverage.md and registry/tax_authorities.json, parsed their data and checked the recorded counts. The source export contains 291 successful artifact records: 22 Excel1040 files, 155 IRS documents and 114 selected Louisiana/Mississippi documents. All main workbook years 2010-2025 are present; the separate 2026 forecast is not a released filing package. The optional 2014 Lite public link remains blocked while the main 2014 workbook is present.

The completed audit rehashed 56 retained artifacts, including all 22 workbooks and representative official PDFs. Every successful record retains an acquisition hash, but the entire PDF corpus was not independently rehashed. IRS revision-year records in this snapshot cover 2020-2026, with applicability unassigned where it could not be established. The remaining 3214 IRS and 707 selected state/local planned downloads are explicit pending counts at that snapshot, not current live counters or completed historical packages. No workbook macros or formulas were executed.

The 51-jurisdiction authority directory changed only its Louisiana and Mississippi acquisition counts and incomplete collection status. Root's recursive export scan found no flagged authentication/session fields or URLs. Original PDFs, workbooks, catalogs, append-only ledgers and raw audit evidence remain on P: outside Git. The older 04:12 reference milestone remains separate historical evidence. Exact raw and normalized source fingerprints are in registry/reference-export-verification.json.

This data review is independent of the existing source-fix job for the export helper. That job had reproduced the original EOF formatting failure; no new safety-test PASS, completed source freeze or own-branch commit was claimed by this checkpoint. The original workflow script syntax checks do not stand in for those new index-preservation tests.

The scoped upstream observation at 2026-12-01T07:20:04.381113+00:00 records Telos still extracting its pinned source and Filed v2 with a verified, hash-pinned Bun runtime but no observed completed upstream build/calculation-test result. The first Filed attempt failed our license-format validator before runtime execution or upstream commands. Its corrected classifier passed exact-notice and negative-notice checks without changing approved commands or process-lifetime constraints. Bun's own MIT designation and mixed bundled-component licenses are recorded separately; redistribution compliance is not asserted. The original failed attempt and all existing jobs were preserved.

Changed source paths: registry/reference_sources.json, docs/reference-coverage.md, registry/tax_authorities.json, registry/reference-export-verification.json, registry/upstream_baselines.json, docs/upstream-evaluation.md, README.md and PROGRESS.md. This checkpoint changes metadata/documentation only. Runtime, calculation rules, test source and tax coverage are unchanged. No new full calculation/storage suite, nationwide form coverage, completed candidate baseline or filing readiness is claimed.

## 2026-12-01 â€” independently versioned return storage (synthetic development)

Added an opt-in SQLite schema-v2 provider under the same permanent client identity. Returns have separate UUIDs, revision counters, immutable histories and heads. Identity records explicit jurisdiction/form/catalog references, tax-year label, period, filing kind and pinned relationships; unknown scope stays unresolved. Confirmed identity corrections create separate instances with immutable reasons and anchors.

Added lossless v1 migration into an exclusive review-candidate file. Read-only capture preserves all original raw JSON strings, hashes, timestamps, revisions and client metadata in sealed archive tables. A fresh full-snapshot comparison detects later source metadata or financial edits at its observation time. Migration does not switch the active application or infer form/period scope.

Independent source review identified a SQLite replacement-insertion guard gap, reproduced by two focused failures. Persisted duplicate-key insertion triggers close that gap; retained-history relationship and confirmed-identity checks are also exercised. The original 35-test run completed with 0 assertion failures and 1 test-cleanup error from an unclosed fixture connection; that evidence is preserved. The fixture now explicitly closes its SQLite connection. Final working-source verification completed at 2026-12-01T16:12:03.423788+00:00: 42 new v2, 42 core and 36 session tests passed, with zero failures/errors/skips/expected failures/unexpected successes. All recorded source hashes were unchanged and imported runtime paths resolved to this worktree. This final run includes the corrected malformed-source fixture and the promoted insertion guards; it does not replace the separate old v1 storage evidence.

Exact final verification outcomes and source hashes are recorded in docs/storage-v2-verification.md and registry/storage-v2-verification.json.

The native interface and v1 runtime remain unchanged. This milestone adds no complete tax return, government PDF, encryption, real-client admission, e-filing authorization, dated ownership/classification fact ledger, cross-client combined-return relationship or automatic migration cutover. See docs/storage-v2.md for API/CLI use and limits.

The engine continuations launched at 2026-12-01 15:34 UTC preserve the incomplete historical baselines. Current process inspection did not find their earlier matching runners; their exits were not observed. New continuation scripts verify retained source/archive/runtime hashes, reuse completed environments and caches, create missing Filed archive members exclusively, and preserve mismatches or existing compiled outputs as blockers. They do not terminate processes. All new temporary-directory settings and package caches are bound to P:, with a child temporary-directory probe before Cameron package operations. Existing historical logs, including an older pip temporary path on C:, remain intact.

Changed files: the three new taxora/return_*.py modules, scripts/migrate_client.py, five tests/test_return_*.py modules, return-instance decisions/plan, docs/storage-v2.md, docs/storage-v2-verification.md, registry/storage-v2-verification.json, README.md, docs/architecture.md and this progress record. Background engine/reference results remain separately observed.

## 2026-12-01 - Individual workpaper development

- Saved ordinary 2025 Schedule SE, Form 8959, excess Social Security withholding workpapers and application CLI/coverage integration; 64 tests pass (includes existing regressions).
- Saved reviewed Form 1040 page-two payment, tax, overpayment, estimated penalty and refund allocation workpaper; 33 additional tests pass.
- Saved standard deduction and Schedule 1-A tips, overtime, car interest and senior deduction candidates; 51 additional tests pass.
- The combined candidate CLI dispatcher regression passed 161 tests (148 previous plus 13 dispatcher tests). Verify the dispatcher and updated CLI file readback before using its new route.
- Verified source writeback and test counts are component evidence, not full return support, real-client admission, e-file authorization, GUI validation, or a Git commit. Scope is ordinary reviewed 2025 domestic individual cases only.
- Separately verified offline development bundle Taxora_Development_Cycles7_8_20261201.zip, SHA-256 b6c092e61cd5dfac6abc99c942f6fe3d79265dbb34142dc0e4d4b710bc4b1c58: 743 passing tests. Corporate, Form 2210, Form 8960, Form 4952 and their reviewed composition remain separate from this worktree until integrated. Do not overwrite the active main project.

## 2026-12-01 - Schedule A and optional sales-tax worksheets

- Implemented and verified reviewed 2025 Schedule A: medical, SALT, mortgage interest and points, ordinary cash charity, same-category prior carryovers and itemization election binding. 57 new tests.
- Added 2025 optional sales-tax tables for TX/MS/LA and local A/B/C (684 cells), reviewed annual locality rates and major purchases, bound Schedule A amounts. 36 new tests.
- Expanded individual-workpaper dispatcher to eight targets, added 12 CLI/coverage/guard tests; 266 passing individual and CLI regression tests.
- Saved and verified synthetic full-flow request and result in examples. No full return or e-file authorization. Coverage: ten partial targets; no complete returns.
- All ten recovered overnight patches applied to integration_candidates (30 files); they are not production-admitted. Separate verification is required.

## 2026-12-04 - Bonus depreciation 2025 and Aera full suite

- Aera full suite (claude-prod-fixes): 13949 passed, 488 skipped, 0 failed.
- Taxora bonus depreciation 2025: 100% after Jan 19 2025, 40%/60% transitional and pre-Jan 20 2025. Quoted from Form 4562 (2025) What's New. 11 tests pass. Line 14 election-out text not verified; checklist 9.4 PARTIAL.
