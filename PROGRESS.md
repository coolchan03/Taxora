# Taxora progress

## Current milestone: initial platform foundation (2026-11-30)

Canonical project: `D:\AI Projects\Taxora`. Development uses isolated `D:\AI Projects\Taxora-Workspaces\*` Git worktrees. All acquired references, dependencies, environments, logs, and build artifacts remain on D:. No real taxpayer data is used.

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

## 2026-12-04 - Form 8949 box totals and Schedule D reconciliation (4.3 partial)

- New taxora/form8949.py: box A-L totals, column (g) code required when adjusted, routing to Schedule D lines 1b, 2, 3, 8b, 9, 10, lines 7/15/16.
- Box and line mapping read from printed 2025 Form 8949 (f8949.pdf, sha256 274513891e4e281d11e14286f14b9df724c24b6030fca0f0681da64fb2e7f525) and Schedule D (f1040sd.pdf, sha256 90564c8b7e49280363612639b804d113ebedb516c2e87c70649f29c844da1d2e), extracted with pdftotext.
- tests/test_form8949.py: 10 tests, all OK. Ties output to capital_amounts.
- Not done: printed Form 8949 layout, Schedule D lines 6/14 computation, Form 4797 inputs.

## 2026-12-04 - Code-only checklist batch

- 10.2 DONE: 2025 Schedule D Capital Loss Carryover Worksheet lines 6 and 14 (taxora/capital_loss_carryover.py, tests/test_capital_loss_carryover.py, 5 tests). Transcribed from https://www.irs.gov/pub/irs-pdf/i1040sd.pdf (sha256 650643a686378b7573e4f4476ee4e7c9f9bab1384314dca32dc336f7b2276002). Other years not built.
- 1.4 DONE: root ARCHITECTURE.md records the single-engine decision (taxora/engine.py, taxora/money.py).
- 1.5 DONE: cycle, unknown-dependency and missing-input checks verified by tests/test_engine.py (19 tests OK).
- 2.2 PARTIAL: diagnostics now carry form, line and fix for balance checks, HOA qualification, HOA payments and HOA income classification (taxora/diagnostics.py DiagnosticError; tests/test_hoa_diagnostics.py, 6 tests; all 64 HOA tests OK). Remaining individual_*, corporate and other modules still raise plain errors.
- 4.3 PARTIAL (unchanged): Form 8949 totals and Schedule D reconciliation, taxora/form8949.py, 10 tests.

## 2026-12-04 - Code-only batch 2

- 12.3 DONE tax-only adjustments: taxora/tax_adjustments.py (tests/test_tax_only_adjustments.py, 4).
- 12.2 DONE trial balance mapping: taxora/tb_mapping.py (tests/test_tb_mapping.py, 3).
- 11.4 DONE state registry: taxora/state_registry.py, 51 jurisdictions unsupported (tests/test_state_registry.py, 4).
- 13.4 DONE audit history: taxora/audit_history.py hash chain (tests/test_audit_history.py, 4). Not yet persisted.
- 4.6 DONE Pub 915 Worksheet 1: taxora/social_security_taxable.py (tests/test_social_security_taxable.py, 6). Source p915--2025.pdf sha256 44c4053d...; Worksheets 2-4 not built.
- 4.4 PARTIAL: Form 8960 lines 12-17 in taxora/niit_8960.py (tests/test_niit_8960.py, 7). Schedules 2/3 and 5329 TODO.

## 2026-12-04 - 4.2 schedule verification (2025 printed forms)

- f1040s1--2025.pdf sha256 8dafec719f6a4716c259a2bdaca546d9bb9e262d1eabef885fe116a7327458fa
- f1040sa--2025.pdf sha256 c14acf3478f4c33f27ac6e8ecd9f94b6fb25b16745b341728bd27847d2ef56bb
- f1040sse--2025.pdf sha256 05bc2b3e1dfca65d8c6fc6d652af4fa3736e953c6575d6e9f82590484677d347
- Checked against code: Schedule 1 8a/8p/15; Schedule SE 176,100 base, 92.35%, 12.4%, 2.9%, $400, skip rule; Schedule A 40k/500k SALT rules, lines 1-14 labels. 30% SALT phase-out rate not in form text (unverified). Schedules B, C, E not built.

## 2026-12-04 - Schedules B, C and E Part I built

- 2025 sources: f1040sb--2025.pdf sha256 dd1ec371...; f1040sc--2025.pdf sha256 ddf401db...; f1040se--2025.pdf sha256 c5e2c8fa...
- taxora/schedule_b.py (7 tests), taxora/schedule_c.py (8 tests), taxora/schedule_e.py Part I (7 tests). All pass.

## 2026-12-04 - Schedule E Part II and line 41; Schedule C Part IV and 8829 requirements

- taxora/schedule_e.py: royalties (line 4) and 23b, Part II partnerships/S corps (lines 29-32), line 41 total; Part III refused (11 tests OK).
- taxora/schedule_c.py: refuses line 9 without Part IV info and line 30 without Form 8829 (12 tests OK).
- Still open: Schedule E Part III, Part IV (Form 4835), Form 8582 computation.

## 2026-12-04 - Schedule E Part III/IV, Form 4835, Form 8582 core

- f4835--2025.pdf sha256 8ecc6172e79daf0224b596a4a3f7cc03f481203a71a764544ecd178a939b7b5c
- f8582--2025.pdf sha256 d929884fe07b58aca9561aefbfe9fe2196d9e8526b4726e49460589501080537
- taxora/farm_rental_4835.py (4 tests), taxora/form8582.py Parts I-III (7 tests), Schedule E Part III and line 40 added (13 tests). All pass.

## 2026-12-04 - Form 8582 Parts IV-VIII, Form 4835 full lines, Schedule A 30% verified

- f8582--2025.pdf sha256 d929884f...; i8582--2025.pdf sha256 76787e11a385d1205faf70a07924cdec4efd5e66628e6f47e5316d29e6035f71; f4835--2025.pdf sha256 8ecc6172...
- i1040sca--2025.pdf sha256 b0999b12d9dc4b13868501a9c1879011c00d2fc035f13a1391251d355a6242c8: SALT worksheet line 7 = 30% confirmed.
- taxora/form8582_allocation.py: 6 tests OK. taxora/farm_rental_4835.py: lines 19a/19b, 21-30g admitted; 24 refused.
- Note: the i8582.pdf at irs.gov/pub/irs-pdf is the 2026 instructions; used the 2025 archive for allocation rules.

## 2026-12-04 - Open gaps closed where sources allow

- Schedule A SALT worksheet now uses AGI (1040 line 11b) per 2025 instructions; tests/test_schedule_a_salt_agi.py (2 tests).
- Schedule C Part III COGS computed (lines 35 to 42); tests added (14 total).
- Form 4835 line 24 (seeds and plants) admitted; printed line verified.
- Form 8582 prior-year CRD worksheet (2025 instructions); 3 tests. Part IX and CRD allocation refused, not built.

## 2026-12-04 - Step 1 started: 4.5 AMT (partial)

- f6251--2025.pdf sha256 6995bfd29c6fe1b80fdc396c9c4796c7cef58a966070db0346721eae815fea3f
- taxora/amt_6251.py, 8 tests OK. Capital-gain worksheet and phase-out refused.
- Not yet started: 4.7 QBI, 9.5 Form 4797, 9.6 Part V, 10.3 NOL, 10.4 Form 8990, 10.5 Form 3800; UI items 2.3, 3.9, 4.10, 14.1-14.5, 15.1-15.3 not started.

## 2026-12-04 - Step 1 batch: 10.4, 10.5, 4.7 status

- f8990--2025.pdf sha256 60eb4a97...; i8990--2025.pdf sha256 001d2a9c...; taxora/business_interest_8990.py (7 tests).
- f3800--2025.pdf sha256 cdfb169a...; taxora/form3800.py Section A (5 tests).
- 4.7: 8995-A not built; simplified already present.
- Not started in this pass: 9.5 Form 4797 (f4797--2025.pdf sha256 e8ab787f...), 9.6 Part V listed property, 10.3 NOL carryforward.

## Batch: Form 4797 Parts I-II (9.5 partial)
- Source: irs-prior/f4797--2025.pdf sha256 e8ab787f2caab6a5f22894e4d13585afafaefcbc59428b70e590a84ea8cf9b54, pdftotext.
- taxora/form4797.py + tests/test_form4797.py: 9 tests pass.

## Batch: Form 4562 Part V (9.6 partial)
- Source: irs-prior/f4562--2025.pdf sha256 c05f9d1f5e26b1b21e18b0a13adbbcd3d568bb9f3ca53bd7bba7c795c7799b4a.
- taxora/form4562_listed_property.py + tests/test_form4562_part_v.py: 7 tests pass.

## Batch: Form 8990 lines 7-22 (10.4 partial)
- Source: irs-prior/f8990--2025.pdf sha256 60eb4a9747a67b859d3b286b21dc678e5a53ef481db38abca7de65f1cef7eaf5.
- Lines 7-15 added, 17-20 reductions, 16/21/22 computed; 11 tests pass.

## Batch: Form 3800 Sections B-D (10.5 partial)
- Source: irs-prior/f3800--2025.pdf sha256 cdfb169a69206370955214883611058e5d31ec89542e14cb7dccebdb7feef555.
- form3800_bcd lines 18-38; 4 new tests; module 9 tests pass.

## Batch: Form 8995-A Parts II-IV (4.7 partial)
- Source: irs-prior/f8995a--2025.pdf sha256 3362db81b8ef60cfaa93354858c6c92bac16e63984be0805c6479d272a6ec9aa.
- taxora/form8995a.py + tests/test_form8995a.py: 11 tests pass.

## Batch: Form 6251 exemption phase-out (4.5 partial)
- Source: i6251--2025.pdf sha256 b130e87362006177794ac29affd2637652cc4c8c03e54227891e2d1b9c976753 Exemption Worksheet (line 5).
- amt_6251 phase-out worksheet; 10 tests pass.

## Batch: Form 4562 election-out statement (9.4 partial)
- Source: irs-prior/i4562--2025.pdf sha256 5c1c95b78d557130f2afa0bd192bef352ef65e42ae6210fbc457f1c7ff086020, "Election out" text.
- election_out_statement; 14 tests pass.

## Batch: Form 1120 NOL 80% limit and Schedule J income tax (7.2 partial)
- Sources: f1120--2025.pdf sha256 016c7fb4042a565c23a98014b17019af7ddc89e3260dd3f926b84d6688b7be6e; i1120--2025.pdf sha256 49476a6f69a38a0fdb96fea1d66ddc936404e9b2eebb249da8e20830b0743358 (line 1a 21% text; NOL 80% text).
- 15 tests pass.

## Batch: Form 1120 line 19 charitable limit (7.1 partial)
- Source: i1120--2025.pdf sha256 49476a6f69a38a0fdb96fea1d66ddc936404e9b2eebb249da8e20830b0743358 (Line 19 text).
- taxora/corporate_charitable.py, 5 tests pass.

## Batch: Corporate NOL roll-forward (7.1 partial)
- Source: i1120--2025.pdf sha256 49476a6f69a38a0fdb96fea1d66ddc936404e9b2eebb249da8e20830b0743358 (line 29a 80% text).
- taxora/corporate_nol_roll.py, 5 tests pass. Carryover period not in pinned text; expiry not modeled.

## Batch: Form 8990 digest-bound carryforward review
- Added a reviewed multi-year workpaper path to `taxora/business_interest_8990_reviewed.py`, reusing the existing 2025 carryforward rules. Consecutive-year nonpartnership disallowance rolls to next-year line 2; partnership line 31 routes to same-year Part II line 32 and never carries to line 2.
- The review request is bound by the existing canonical digest and requires explicit reviewed Form 8990 lines 1, 3, 4 and 29 per consecutive year. It emits pinned IRS source hashes and remains non-fileable. The calculator does not infer future-year limits or historical applicability.
- Sources: `references/federal/irs/2025/f8990--2025.pdf` SHA-256 `60eb4a9747a67b859d3b286b21dc678e5a53ef481db38abca7de65f1cef7eaf5`; `i8990--122025.pdf` SHA-256 `001d2a9c1f4ca0d74226bc763d73049f5088ab2d5c3f2553b2dfa107de19a2f3`.
- Focused suite: 45 Form 8990 tests passed. `git diff --check` clean.
- Checklist 10.4 remains PARTIAL: source-linked entity and line 29 data, historical applicability, exceptional schedule cases, ratio precision validation, and print/export remain open.
- Full branch suite `python -m pytest tests -q`: 2,317 passed, 1 skipped, 1,519 subtests passed; 2 environment failures remain (Tk test cannot load `icons.tcl`; evidence-storage test requires P: drive). Form 8990 focused suite: 45 passed.

## Batch: Form 3800 vintage-input validation
- Confirmed 2025 IRS Form 3800 and instructions hashes match the local primary-source PDFs: `f3800--2025.pdf` SHA-256 `cdfb169a69206370955214883611058e5d31ec89542e14cb7dccebdb7feef555`; `i3800--2025.pdf` SHA-256 `97e4570dab8ffdfad85f43c1582f4167d05fce5a86033f60570d0a39a49a146e`.
- Hardened `carryforward_roll` to reject duplicate opening vintages for an origin year, opening vintages that originate in the first roll year or later, and sub-cent current/limit/opening balances; source-defined 20-year life and oldest-first roll remain unchanged.
- Focused verification: `python -m pytest tests/test_form3800_part3_carryforward.py tests/test_form3800.py -q`: 20 passed, 3 subtests passed; `git diff --check` clean.
- 10.5 remains PARTIAL for missing source-form credit calculations, cross-class ordering/composition, carryback computation, Part V/VI detail, and review/print workflow.

## Batch: Form 8990 Part II/III ratio precision
- IRS Form 8990 (`references/federal/irs/2025/f8990--2025.pdf`, SHA-256 `60eb4a9747a67b859d3b286b21dc678e5a53ef481db38abca7de65f1cef7eaf5`) labels lines 35 and 40 as decimal ratios and gives no 4-place ratio rounding instruction. Both computations now preserve the fixed arithmetic-context quotient through line 36/41 cents rounding.
- Hand trace: line 34/39 = $1; line 26 = $3; line 22 = $10,000. The ratio 1/3 times $10,000 rounds to $3,333.33; rounding the ratio to four places first would incorrectly yield $3,333.00.
- Focused suite: 49 tests passed. (Part II, Part III and reviewed multi-year Form 8990 tests.)
- Checklist 10.4 stays PARTIAL: entity/source integration, historical carryforward limitations, exceptional Schedule A cases, CFC/K-1 integration, and print/export remain open.

## Batch: Form 1120-S Schedule K-1 box 13 details
- Added optional box 13 credit detail rows to the Schedule K-1 draft renderer. The printed box 13 total is required when detail is supplied; details appear as a separate attached statement so amounts are not added twice to the printed total. Reserved and unknown codes and blank values are refused.
- Source: `references/federal/irs/2025/i1120ssk--2025.pdf`, SHA-256 `fb6194da1d1f9e898385f4a5b3df1355f04c478f9422d969b182d4dc04f2a355`; code captions and reserved ranges checked against the Box 13 List of Codes.
- Hand case: box 13 total $120.00; details C=$100, H=$20 appear in printed order; ZZ=$5 separate synthetic case. No aggregation or double counting performed by renderer.
- Focused verification: `python -m pytest tests/test_form1120s_box13_codes.py tests/test_form1120s_print.py -q`: 34 passed, 3 subtests passed.
- Checklist 6.4 remains PARTIAL for other K-1 boxes/statements, full K-1 packet, and schedule printing.

## Batch: Form 1065 calculated print reconciliation
- Reviewed pending commit `42224e1` against the current branch. Its manual-line renderer duplicates the exposed chain-to-print path and validates caller-supplied total lines. The active bridge recomputes totals from required source amounts and emits unsupported lines 24-32a as `MISSING`; this path is retained and tested via the CLI.
- Added an independent tie-out test on the bridge's actual PrintSet output for 2025 page 1 lines 1c = 1a - 1b; 3 = 1c - 2; 8 = lines 3-7; 16c = 16a - 16b; 22 = deductions 9-21; and 23 = 8 - 22.
- Source: `references/federal/irs/2025/f1065--2025.pdf`, SHA-256 `0f19f556e12ef53c41ba27e5930b4373103f3abcf64693c4ea686451b2a8f56f`; rendered source hash agrees with the pinned 2025 form.
- Verification: Form 1065 bridge/chain/print suite 38 passed; CLI suite 4 passed with 9 subtests. Full suite pending this batch.
- Form 1065 remains partial: tax/payment chain, K-1 code boxes, full schedules, PDF output and full review path remain open.
- Corrected malformed Form 8990 instructions hash in checklist 10.4 after independently matching it against the pinned-source digest already recorded above.

## Batch: Form 1065 guaranteed-payment total reconciliation
- Schedule K-1 box 4c is now derived as boxes 4a plus 4b; a caller-provided 4c is checked against that derived total and requires both components. The reviewed partnership allocation retains reviewed Schedule K box 4c as a provenance and reconciliation control, checks it against 4a+4b, derives each partner's 4c from actual reviewed payment records, and reconciles those allocations and page 1 line 10.
- Sources: `references/federal/irs/2025/f1065sk1--2025.pdf`, SHA-256 `66098d4d48537ce2dac1f093d6351567957896e5843d8c524823b380068f6547`, printed Part III lines 4a-4c; 2025 Form 1065 page 1 line 10 verified in `f1065--2025.pdf` SHA-256 `0f19f556e12ef53c41ba27e5930b4373103f3abcf64693c4ea686451b2a8f56f`.
- Hand case: partner A service payments $18,000 + capital payments $0 = box 4c $18,000; partner B service payments $0 + capital payments $2,000 = box 4c $2,000; total $20,000 ties to Schedule K boxes 4a+4b and page 1 line 10. Mismatches remain blockers.
- Focused verification: 141 partnership/K-1/linking tests passed, 60 subtests passed. Full suite: 2,334 passed, 1 skipped, 1 environment failure (evidence database path must be P: while this worktree is C:). Tk test behavior varied between runs because the local Tcl/Tk installation is incomplete.
- Checklist 5.1 remains PARTIAL: fixed-rights allocation and limited basis scope do not satisfy complete 1065 allocation/basis gate.

## Batch: Form 1120-S Schedule M-2 four-column arithmetic
- Implemented line 6 and line 8 arithmetic for columns (a)-(d), requiring explicit cent-exact inputs for lines 1-5 and 7 in each column. Line 4 loss, line 5 other reductions, and line 7 distributions are entered as nonnegative magnitudes and subtracted. No account classification is inferred.
- Sources: `references/federal/irs/2025/f1120s--2025.pdf`, SHA-256 `c4b7cae7f2283a2e3225523ea001a710109fee34aad909461421025b287cd18d`; `i1120s--2025.pdf`, SHA-256 `eab655cff9226dbc6d80213350bac050009ba90daf621c182d31c541bc62c3f2`. Printed form specifies lines 6 and 8; instructions explain account-specific columns. Synthetic trace follows the IRS worksheet: AAA line 2 $10,000 + line 3 $20,000 - line 5 $36,000 = line 6 ($6,000), distributions $0, line 8 ($6,000); column (d) line 3 $5,000 and distributions $5,000 yields ending $0.
- Focused verification: full Form 1120-S calculation/print/K-1 modules plus partnership workpapers: 114 passed, 37 subtests passed. Full suite: 2,336 passed, 1 skipped, 2 environment failures (incomplete local Tcl/Tk files; evidence database path requires P: while this worktree is C:).
- Checklist 6.3 remains PARTIAL for column-specific tax-account rules, Schedule K/K-1 print outputs and remaining schedule coverage.

## Batch: Louisiana individual refundable and nonrefundable credits
- Added reviewed 2025 Louisiana Schedule F EIC calculation and Schedule J child-care/school-readiness worksheet calculation. The CLI accepts only explicit 2025 modes, rejects unknown fields and returns non-fileable results with pinned source hashes.
- Sources: official LDR `references/state-local/US-LA/2025/IT540i-WEB-2025.pdf`, SHA-256 `79a918a73b8f2f0eff7f57d32a0b8699e2d2b15d2c0dfa7ac51b8ef78a099643`; `IT540WEB-BC-2025-F.pdf`, SHA-256 `4a500da8ec82f6cad99a059d7cf25eccafb82962a53499f260baf29238ad8627`. Manually inspected schedule and worksheet text; EIC is 5% rounded to nearest dollar; nonrefundable child-care percentages are 30% through $35,000, then 10%, capped at $25 above $60,000; school readiness multiplies the available current child-care credit by star weights and rounds to dollars. Worksheet carryforward order and 2020-2024 vintage window are represented; underlying vintage qualification remains caller-reviewed.
- Hand traces: federal childcare credit $2,000 × 30% = $600; prior childcare credit $200 used first; with $1,000 tax available, child-care current $600 and prior $200 apply, then prior readiness $200 applies; $400 current readiness remains carried. EIC $3,121 × 5% = $156.05, rounded to $156. A second trace confirms available $100 childcare credit yields $200 readiness at 5-star weighting even when only $50 tax is available; all unused amounts carry.
- Focused verification: `python -m pytest tests/test_state_la_credits.py tests/test_state_la_credits_cli.py tests/test_state_la.py -q`: 34 passed, 10 subtests passed. Full suite: 2,348 passed, 1 skipped, 1 environment failure; `tests/test_return_evidence.py::EvidenceFileTests::test_actual_file_inventory_preview_attach_and_replay` requires a P: drive database but this isolated worktree is on C:.
- Checklist 11.3 is PARTIAL; full Louisiana Schedule C-J, adjustment worksheets, corporate return, full return composition, and full gate remain open.

### 2025 refundable child-care and school-readiness worksheet
- Implemented Louisiana refundable child-care worksheet Lines 3-11 and refundable school-readiness worksheet Lines 1-4 for federal AGI through $25,000. The workpaper applies the $3,000 one-dependent/$6,000 two-or-more expense cap, earned-income limitation, 35%-30% AGI bands, 50% factor, star weights, and whole-dollar readiness rounding.
- Required evidence includes one-five per-dependent amounts already limited under 2025 IRC §21/Form 2441, taxpayer/spouse earned income, reviewed dependent qualification, and R-10614 facility star counts. Form 2441 itself and qualification determination are upstream reviewed inputs. Louisiana CLI requests now require a source revision and matching review digest, return pinned sources, and remain non-fileable.
- Official LDR references and SHA-256 were rechecked from `D:\AI Projects\Taxora\references\state-local\US-LA\2025`: IT-540 `4a500da8ec82f6cad99a059d7cf25eccafb82962a53499f260baf29238ad8627`; instructions `79a918a73b8f2f0eff7f57d32a0b8699e2d2b15d2c0dfa7ac51b8ef78a099643`.
- Hand cases cover one/two dependents, shared cap, lower spouse earned income, star weighting, nearest-dollar rounding, all AGI percentage bands and boundary/refusal conditions. Focused verification: `python -m pytest tests/test_state_la_credits.py tests/test_state_la_credits_cli.py tests/test_state_la.py tests/test_source_pins_business.py -q`: 42 passed, 23 subtests passed. Checklist 11.3 remains PARTIAL.

## Batch: Form 1120-S Schedule K line 18 source correction
- Re-extracted the IRS 2025 Form 1120-S printed Schedule K. Line 18 expressly combines lines 1-10 and subtracts lines 11-12e and 16f; credit items and other separately reported lines are not added to line 18. The official local source hash matches the documented pin (`f1120s--2025.pdf`, `c4b7cae7f2283a2e3225523ea001a710109fee34aad909461421025b287cd18d`).
- Renamed the primary calculation API to `k_income_loss_reconciliation`, retained the old name as a compatibility alias, and corrected the checklist/module description. The hand trace remains $98,210 with synthetic inputs.
- Focused verification: `python -m pytest tests/test_form1120s_schedules.py tests/test_form1120s_chain.py tests/test_form1120s_print.py tests/test_source_pins_business.py -q`: 65 passed, 18 subtests passed.

## Batch: Louisiana Schedule E adjustment reconciliation
- Implemented 2025 Schedule E lines 1-5: signed federal AGI/negative checkbox, mandatory lines 2A-2E, up to seven source-code-validated exemptions from the printed 2025 code table, line 3 addition, line 4H total, and line 5 zero floor to IT-540 line 7.
- Add-back/exemption statutory qualification and source amounts remain review inputs; CLI is digest-bound and non-fileable. Source pins: official LDR IT-540 form `4a500da8ec82f6cad99a059d7cf25eccafb82962a53499f260baf29238ad8627`; instructions `79a918a73b8f2f0eff7f57d32a0b8699e2d2b15d2c0dfa7ac51b8ef78a099643`.
- Hand case: $100,000 federal AGI + $1,620 reviewed add-backs − $2,300 exemptions = $99,320 Louisiana AGI; negative $1,000 federal AGI with no add-backs/exemptions floors to zero and sets the negative checkbox.
- Focused verification: `python -m pytest tests/test_state_la_credits.py tests/test_state_la_credits_cli.py tests/test_state_la.py -q`: 46 passed, 30 subtests passed. Checklist 11.3 remains PARTIAL.

### Louisiana school-expense deduction worksheet
- Added reviewed per-dependent calculation of 2025 tuition (100%, capped $6,000), home-school expenses (50%, capped $6,000), and quality-public expenses (50%, capped $6,000), outputting Schedule E codes 17E, 18E and 19E. Each row requires qualification review and confirmation START K12-funded amounts were excluded. More than six dependents is refused pending the required attachment path.
- Hand cases verify each percentage, caps applied per dependent, and aggregated same-code deduction. Focused Louisiana suite: `python -m pytest tests/test_state_la_credits.py tests/test_state_la_credits_cli.py tests/test_state_la.py -q`: 50 passed, 34 subtests. Checklist 11.3 remains PARTIAL.

### Louisiana Schedule C additional priority-1 credits
- Added source-computed Form/Schedule C codes 150, 155 and 190: playground donations ×36% up to $720; qualified State Bond Commission filing fee ×72%; eligible maternal-wellness donations ×50% limited to 50% of reviewed Louisiana income tax liability. Eligibility and receipts remain reviewed facts; unsupported codes are refused.
- Hand cases exercise rates/caps and unsupported/unreviewed input refusal. Focused Louisiana suite with source-pin checks: `python -m pytest tests/test_state_la_credits.py tests/test_state_la_credits_cli.py tests/test_state_la.py tests/test_source_pins_business.py -q`: 55 passed, 38 subtests. Checklist 11.3 remains PARTIAL.
- Full suite after the Louisiana Schedule C/E changes: 2,408 passed, 1,595 subtests passed, 1 environment failure. `tests/test_return_evidence.py::EvidenceFileTests::test_actual_file_inventory_preview_attach_and_replay` requires a P: drive database, while this isolated checkout is on C:.

### Louisiana Schedule F stillborn-child refundable credit
- Added 2025 Schedule F code 76F fixed $2,000 refundable credit with fail-closed evidence for event year, claimant named as mother, and reviewed fetal-death certificate.
- Focused Louisiana suite with source-pin checks: 58 passed, 41 subtests. The official IT-540 source pins are verified by `tests/test_state_la_credits_cli.py`; checklist 11.3 remains PARTIAL.
- Full suite after this change: 2,410 passed, 1,598 subtests passed, 2 environment failures: Tcl/Tk UI initialization and the return-evidence P: drive requirement while this worktree is on C:.

### Louisiana Schedule C credit for taxes paid to another state
- Implemented the 2025 instructions' lesser-of formula per state: actual net income tax paid, or Louisiana income tax liability multiplied by the fraction of Louisiana taxable income attributable to that state. Inputs require explicit review for filed return, withholding excluded, qualifying-state reciprocity, and supporting payment/income records; unknown/duplicate jurisdictions and unsupported cases fail closed. Output is a Schedule C line 1B candidate, not a complete R-10606 attachment.
- Hand case: $2,000 Louisiana liability × $25,000/$100,000 = $500 limit; with $1,000 paid, credit is $500; with $100 paid, credit is $100. Zero attributable income gives zero credit.
- Focused Louisiana suite with source-pin tests: 61 passed, 50 subtests. Form R-10606 completion and full return integration remain open; Checklist 11.3 stays PARTIAL.
- Full suite after this addition: 2,413 passed, 1,607 subtests passed, 2 environment failures (missing Tcl/Tk files and P: drive database policy in a C: worktree).

## Batch: Correct Form 1120 reconciliation checklist status
- Verified the official 2025 Form 1120 hash and inspected printed Schedule M-1/M-2 lines. Existing code computes M-1 lines 1-10 and ties line 10 to page 1 line 28; M-2 computes lines 1-8 and ties to Schedule L line 25. Existing tests cover arithmetic, missing/negative inputs, and tie diagnostics.
- Changed checklist item 7.3 from TODO to PARTIAL, recording existing source-pinned work and explicitly retaining full M-3 and complete Schedule L account preparation as open.
- Schedule M-3 Parts I-III are not represented as fully implemented; only the recorded line 11 / line 30 tie-outs and draft Part II/III arithmetic are present.

## Batch: Form 3800 Part III/IV detail reconciliation
- Added Part III detail aggregation across current-year source-credit rows, including the distinction between passive credit before and after its limitation, nonpassive credit, passive/nonpassive transfer amounts, EPE, amount applied, and computed columns (g)/(j). Registration numbers, credit-entity EINs, and item counts are retained; multiple identifiers flag the need for Part V detail.
- Added Part IV vintage aggregation across printed rows, with columns (a)-(i), latest origin year, optional Part VI item counts and pass-through EINs, and reconciliation of Part I lines 2, 4 and 5 inputs. A 2026 carryback to 2025 requires an explicit carryback flag. Inputs for passive limitations, applied credit, and adjustments/recapture remain reviewed facts. Added digest-bound, non-fileable CLI mode `--form3800-detail`.
- Sources verified against local official IRS files: `references/federal/irs/2025/f3800--2025.pdf`, SHA-256 `cdfb169a69206370955214883611058e5d31ec89542e14cb7dccebdb7feef555`; `i3800--2025.pdf`, SHA-256 `97e4570dab8ffdfad85f43c1582f4167d05fce5a86033f60570d0a39a49a146e`.
- Hand traces: Part III line 1c combines passive $125 + nonpassive $200 − transfer-out $20 = column (g) $305; EPE $75 and amount applied $175 produce column (j) $75. Part IV line 1c includes passive carryover $100 before limitation/$80 after, plus $60 nonpassive; applied $60 and adjusted $10 leave $70 for 2026. Explicit $75 nonpassive 2026 carryback reports in 2025 Part IV and Part I line 5.
- Focused verification: `python -m pytest tests/test_form3800_part3_carryforward.py tests/test_form3800_detail_cli.py tests/test_form3800.py tests/test_form3800_sections_bcd.py -q`: 32 passed, 3 subtests passed. Latest full suite: 2,356 passed, 1 skipped, 2 environment failures: `tests/test_hoa_screen_ui.py::HoaScreenWidgetTests::test_empty_screen_is_blocked_and_shows_the_missing_items_error` could not initialize the incomplete local Tcl/Tk installation, and `tests/test_return_evidence.py::EvidenceFileTests::test_actual_file_inventory_preview_attach_and_replay` requires a P: drive database while this worktree is on C:.
- Checklist 10.5 remains PARTIAL for complete Part I/II cross-part ordering, source-credit calculations, Parts V/VI, carryback calculations, output and review path.

### Follow-up source reconciliation
- Rechecked the exact 2025 IRS Form 3800 and Instructions PDFs against their recorded SHA-256 pins. The Instructions state that Part I line 2 includes allowed passive carryovers from Part IV column (e), while lines 4/5 take nonpassive amounts from column (f); Part IV still displays passive pre-limit in (d) and post-limit in (e).
- Corrected `part_iv_detail` to route column (e), not column (d), to Part I line 2. Added hand-computed $100 pre-limit/$80 allowed passive case and mixed passive/nonpassive plus 2026 carryback routing case.
- Focused verification: `python -m pytest tests/test_form3800_part3_carryforward.py tests/test_form3800_detail_cli.py -q`: 25 passed, 3 subtests passed. Full suite: 2,384 passed, 3 skipped, 1,567 subtests passed; two environment-only failures remain: Tcl/Tk initialization for `test_client_list_ui.py::ClientListViewTests::test_header_click_sorts_then_reverses`, and the P: drive requirement in `test_return_evidence.py::EvidenceFileTests::test_actual_file_inventory_preview_attach_and_replay`.

## Batch: Form 8990 partnership-specific EBIE carryforward
- Added a multi-year Schedule A roll keyed to a stable partnership ID. Each partnership's prior-year column (i) becomes its own next-year column (d); balances remain tracked if a partnership has no new current-year row. Current EBIE, ETI, EBII, treated-as-paid additions and basis reductions are explicit reviewed inputs. The roll is exposed as an optional subworkpaper through the existing digest-bound `--form8990` carryforward mode.
- Source: `references/federal/irs/2025/i8990--122025.pdf`, SHA-256 `001d2a9c1f4ca0d74226bc763d73049f5088ab2d5c3f2553b2dfa107de19a2f3`; Schedule A instructions state column (d) carries prior-year column (i), column (h) is limited by partnership-specific ETI plus EBII with specified reviewed additions, and column (i) is remaining EBIE less qualifying basis reduction.
- Hand trace: 2024 current EBIE $1,000 with ETI/EBII $250 gives column (h) $250 and (i) $750. In 2025 the same partnership reports $300 current EBIE and $300 ETI/EBII; column (e) $1,050, (h) $300, less a reviewed $25 basis adjustment gives (i) $725.
- Focused verification: `python -m pytest tests/test_business_interest_8990_reviewed.py tests/test_business_interest_8990_carryforward.py tests/test_business_interest_8990_schedules.py tests/test_business_interest_8990_part2.py tests/test_business_interest_8990.py -q`: 52 passed. Latest full suite: 2,360 passed, 1 skipped, 1 environment failure; `tests/test_return_evidence.py::EvidenceFileTests::test_actual_file_inventory_preview_attach_and_replay` requires P: while this isolated worktree is on C:.
- Checklist 10.4 remains PARTIAL for source/entity integration, exceptional cases, cross-return K-1/basis linkage, other CFC/business rules, and final print/review gates.

## Batch: Form 4970 accumulation-distribution tax arithmetic
- Added `taxora/form4970.py` for Form 4970 lines 1-28 using explicit reviewed beneficiary prior-year taxable incomes, tax-on-recomputed-income values, baseline pre-credit taxes, credit changes, AMT changes, Schedule J allocations, and trust tax. The engine does not approximate historical tax tables or recompute prior credits/AMT; those values must come from reviewed prior-year records. It selects the middle three of 2020-2024, refuses tied extreme incomes needing human review, computes lines 1-28 and retains review-only status.
- Corrected the Schedule J bridge: Form 4970 line 28, not the sum of Schedule J Part III trust-level line 25 values, is the relevant Schedule G line 8 candidate for a trust/estate beneficiary. Schedule G line 8 is now accepted in the Form 1041 chain and included in line 9 total tax.
- Sources: `references/federal/irs/2025/f4970--2025.pdf`, SHA-256 `ca60bf19f34733d0e9e899c2c04e60f87f6fbe3f0415293ab203de9f1044de65`; `i1041--2025.pdf`, SHA-256 `46b0412208e267bc26c3fd1542983a9a376c2685279286f5e285773b3196ffbb`; `f1041sj--2025.pdf`, SHA-256 `a00364036815a65c05f1ed8d934ce918c6536a3a10c3885d09c83288c5e41ef3`. Pinned source test covers Form 4970.
- Hand case: distribution $12,000, pre-age exclusion $0, allocated trust tax $300, exempt interest $600, 3 throwback years; Form 4970 line 3 $12,000; line 7 $11,700; line 10 $1,000; line 11 3; line 12 $3,900. For middle years 2021-2023, line 19 each $2,000, line 20 credit adjustment $100 in 2021, line 22 AMT adjustment $50 in 2022; lines 23 sum $5,950; line 25 $1,983.33; line 26 $5,949.99; line 28 $5,649.99.
- Verification: `python -m pytest tests/test_form4970.py tests/test_form1041_chain.py tests/test_form1041_schedule_j.py tests/test_source_pins_business.py -q`: 49 passed, 7 subtests. Checklist 8.1 remains PARTIAL due historical tax sourcing, approvals, other tax forms and complete return/print gates.

## Batch: Form 1120-S Schedule K income/deduction subtotal boundary
- Expanded the existing Schedule K income/deduction subtotal to require every printed income subline for lines 1-10, including lines 3a/3b, 5b, 8b and 8c. Renamed the helper from `k_line18` to `k_income_deduction_subtotal`: the printed line 18 also requires credit lines 13a-13g/13z, tax-exempt income 16a and nondeductible expense 16c, which this subtotal does not compute. It rejects unknown and missing inputs rather than implying the full line 18 is supported.
- Source: 2025 Form 1120-S, Schedule K, lines 1-18, `references/federal/irs/2025/f1120s--2025.pdf`, SHA-256 `c4b7cae7f2283a2e3225523ea001a710109fee34aad909461421025b287cd18d`. Source PDFs are ignored local files in this checkout; expected hash is covered by the source pin test.
- Hand calculation of the subtotal: $100,000 + $100 + $50 + $500 + $200 + $75 + $1,000 + $25 + $10 − $3,000 − $700 − $50 = $98,210. Omission tests cover each newly required split line.
- Focused verification before the accurate naming correction: Schedule K/M-1/M-2/L tests 19 passed, 11 subtests; source-pin test passed. Item 6.3 remains PARTIAL; Schedule K line 18 and Schedule K/K-1 source/output/review support are not complete.

## Batch: Mississippi 2025 resident Form 80-105 tax workpaper
- Replaced the synthetic-only Mississippi individual rate prototype with a bounded 2025 resident 80-105 workpaper. It calculates line 10 age/blindness/dependent exemptions, status-specific line 11 exemption, line 12 total, line 14 standard deduction, line 16 taxable income, progressive line 17 tax (0% through $10,000, 4.4% excess, whole-dollar half-up), line 20, and basic payment/refund/balance lines from independently reviewed line 13 AGI.
- It does not compute line 49 income or line 65 adjustments and does not accept any credit amounts. Nonresident/part-year returns, combined/separate spouse allocation, itemized deductions, Form 80-160, other credits, consumer use tax, catastrophe savings tax, penalties/interest, print/review and filing remain unsupported. The state registry remains unsupported for MS 2025; corporate is incomplete.
- Inspected official MDoR 2025 resident Form 80-105 `80105258.pdf` (Rev. 09/25), SHA-256 `57fa91016bf72d1ad734b83528985d8ea0a85501e4a0dbf1f44db83c6827d4fa`; instructions `80100251.pdf` (Rev. 12/25), SHA-256 `f0d2eb70d26f0934dba9d7dbceb21ee519d038061210f703c084cfcc85f85824`. Form/instructions specify status exemptions and standard deductions, $1,500 per dependent/age/blindness exemption, 0% first $10,000 and 4.4% excess, whole-dollar rounding, and three other-state-credit limits.
- Hand check: single AGI $50,000 − $2,300 standard deduction − $6,000 exemption = taxable $41,700; ($41,700 − $10,000) × 4.4% = $1,394.80 → $1,395. With $1,300 payments, balance due is $95. Another check: head-of-family with one dependent, AGI $20,000 − $3,400 − ($8,000+$1,500) = $7,100 taxable, $0 income tax. Source review corrected the printed line mapping: line 9 is the exemption count, line 10 its $1,500 amount, line 11 filing-status exemption, line 12 total.
- Checklist 11.2 remains PARTIAL; source schedule integration, remaining 80-105 paths, complete output/review, and corporate return work remain open.

## Batch: Form 1120 vintage-aware NOL deduction
- Corrected Form 1120 Schedule J line 29a validation to apply the 2025 pre-2018/post-2017 split from Instructions line 29a. The 80% base is Form 1120 line 28 before line 29a NOL and line 29b special deductions (including section 250), and post-2017 NOLs are limited to 80% of the excess over pre-2018 NOLs. The pre-2018 deduction is capped at current taxable income. The caller may supply both vintage balances; they must reconcile exactly to reported line 29a. If omitted, the reported amount is treated as post-2017 and still checked against the limit.
- Hand cases: line 28 $398,000; $10,000 pre-2018 plus $500,000 post-2017 carryover; 80% × ($398,000 - $10,000) = $310,400 post-2017 allowed, total line 29a $320,400. A separate $10,000 line 29b special deduction then yields line 30 $67,600. Mismatching declared line 29a is refused.
- Sources: `references/federal/irs/2025/i1120--2025.pdf`, SHA-256 `49476a6f69a38a0fdb96fea1d66ddc936404e9b2eebb249da8e20830b0743358`; `f1120--2025.pdf`, SHA-256 `016c7fb4042a565c23a98014b17019af7ddc89e3260dd3f926b84d6688b7be6e`. Added the printed 2025 Form 1120 PDF to the source-pin suite.
- Verification: `python -m pytest tests/test_form1120_chain.py tests/test_corporate_nol_2025.py tests/test_corporate_nol_roll.py tests/test_form1120_print.py tests/test_corporate_nodes_limits.py tests/test_source_pins_business.py tests/test_source_registry.py -q`: 163 passed, 59 subtests; `git diff --check` clean. Checklist items 7.1 and 7.2 remain PARTIAL for missing source-form computations, AMT/credits, other tax and full output/review coverage.

## Batch: Form 7203 basis increases on lines 3j, 3l and 3m
- Extended the bounded shareholder-basis workpaper to accept reviewed amounts for every printed Form 7203 Part I increase line 3a-3m. Lines 3j (excess non-oil/gas depletion), 3l (business-credit recapture) and 3m (other basis increases) now enter line 4 and the existing stock/debt basis roll-forward; independent income-total control includes all three. Linked K-1 basis reviews carry these inputs but do not infer them from unsupported K-1 boxes.
- Hand check: reviewed line 3j $100 + 3l $200 + 3m $300 produces line 4 $600 and line 5 $1,600 from $1,000 opening basis; distributions $200 and nondeductibles $100 produce line 7 $1,400 and stock basis before loss reduction $1,300; $600 income permits $200 debt-basis restoration after distribution/nondeductible adjustments under current bounded model; ending stock basis $1,100.
- Source: 2025 Form 7203 `references/federal/irs/2025/f7203--2025.pdf`, SHA-256 `e138560a8c5d591f1619544cbf189658e6d4540e13e9b3726b6fcd653cb2ad1d`; instructions [Instructions for Form 7203](https://www.irs.gov/instructions/i7203) describe line 3j as excess non-oil/gas depletion and lines 3a-3m as increases included in line 4. Lines 3l and 3m remain explicit reviewed inputs because their supporting source documents and category eligibility require reviewer classification.
- Focused verification: `python -m pytest tests/test_shareholder_basis.py tests/test_business_workpapers.py tests/test_workpaper_viewer.py tests/test_linked_k1.py tests/test_linked_k1_integration.py tests/test_linked_k1_loss.py tests/test_linked_k1_loss_integration.py tests/test_linked_k1_nol.py tests/test_linked_k1_nol_integration.py tests/test_linked_k1_income.py tests/test_linked_k1_tax.py tests/test_source_pins_business.py -q`: 137 passed, 76 subtests. Full suite: 2,412 passed, 3 skipped, 1 failed, 1,607 subtests passed; the sole failure is `tests/test_return_evidence.py::EvidenceFileTests::test_actual_file_inventory_preview_attach_and_replay`, which requires the project P: drive and cannot pass from this C: worktree. `git -c core.whitespace=cr-at-eol diff --check` is clean. Item 6.1 remains PARTIAL; exact scope and remaining gaps are in `BACKEND_CHECKLIST.md`.

## Batch: Form 4562 MACRS source trace clarification
- Corrected the Form 4562 Part III docstring and checklist 9.2: `taxora/macrs.py` table values are tested against Publication 946 (2025), Appendix A Tables A-1 to A-5, and the official IRS URL is cited. The PDF is absent from the local 2025 reference folder, so this does not close the required local source hash pin. No MACRS rates or tax calculations changed.
- Source: [IRS Publication 946 (2025)](https://www.irs.gov/pub/irs-pdf/p946.pdf); exact Table A-1 rates and representative mid-quarter rates are checked in `tests/test_macrs.py`. Source-cache hash and verification against the acquired local PDF remain open.

## Batch: Form 1120-S page-one validation and source pins
- Hardened the 2025 S-corporation page-one chain: gross receipts, returns/allowances, COGS, all deduction lines, payments/credits and estimated penalty must be nonnegative. Signed loss-capable lines 4 and 5 remain supported. Existing excess net passive income and built-in-gains calculations still require their dedicated worksheet inputs; unsupported LIFO recapture and Form 4255 remain refused.
- Corrected the stale Schedule D (Form 1120-S) source hash after checking the canonical PDF: `f1120ssd--2025.pdf` SHA-256 `8fdd83e437cd27eb1a7fe9095973304171d48c3d82dba130a15864333c76a078`. Also pinned the 2025 Form 1120-S and instructions hashes in the business source-pin test.
- Sources: `f1120s--2025.pdf` `c4b7cae7f2283a2e3225523ea001a710109fee34aad909461421025b287cd18d`; `i1120s--2025.pdf` `eab655cff9226dbc6d80213350bac050009ba90daf621c182d31c541bc62c3f2`; `f1120ssd--2025.pdf` `8fdd83e437cd27eb1a7fe9095973304171d48c3d82dba130a15864333c76a078`.
- Verification: `python -m pytest tests/test_form1120s_chain.py tests/test_form1120s_enpi.py tests/test_form1120s_builtin_gains.py tests/test_form1120s_schedules.py tests/test_form1120s_print.py tests/test_form7203_stock_basis.py tests/test_source_pins_business.py -q`: 81 passed, 13 subtests; diff check clean. Checklist 6.2 remains PARTIAL for source-form integrations, other corporate taxes and complete review/print gates.

## Batch: Form 1065 ordinary income chain validation and source pins
- Form 1065 page 1 line 10 guaranteed payments now reject negative amounts. Existing line 1c-23 calculations, net depreciation line 16c, Form 7205 building aggregation and independent line 20 reconciliation are documented as a PARTIAL backend scope in checklist 5.2.
- Added source hash checks for the 2025 Form 1065 and instructions: `f1065--2025.pdf` SHA-256 `0f19f556e12ef53c41ba27e5930b4373103f3abcf64693c4ea686451b2a8f56f`; `i1065--2025.pdf` SHA-256 `f4a35a24c7abac486908d3610754397a66b2130f0eb425dda897d78a9d91b786`.
- Verification: `python -m pytest tests/test_form1065_chain.py tests/test_form1065_chain_print.py tests/test_form1065_schedules.py tests/test_partnership_workpapers.py tests/test_form7205.py tests/test_source_pins_business.py -q`: 98 passed, 37 subtests; `git diff --check` clean. Item 5.2 remains PARTIAL for upstream form calculations, full schedules/allocations, and final return gates.
