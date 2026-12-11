# Taxora progress

## 2026-12-11 business backend continuation

- Form 1065 page 1: added strict unknown-field rejection and source-registry enforcement to the existing lines 1a-23 computation; registered verified 2025 Form 1065 (`f1065--2025.pdf`, SHA-256 `0f19f556e12ef53c41ba27e5930b4373103f3abcf64693c4ea686451b2a8f56f`) and instructions (`i1065--2025.pdf`, SHA-256 `f4a35a24c7abac486908d3610754397a66b2130f0eb425dda897d78a9d91b786`). The registry entries cite the local canonical D: reference library. The full return remains partial; checklist 5.2 now documents exact supported lines and remaining leaf-workpaper scope.
- Verification: `python -m pytest tests/test_form1065_chain.py tests/test_form1065_chain_print.py tests/test_source_registry.py tests/test_return_entry_screen.py -q` — 59 passed, 73 subtests passed.
- Texas franchise tax: added Form 05-160 Part A-C credit-claim validation in `taxora/state_tx_franchise.py`. It computes the 50% limit from tax due before credits, checks entered category claims against the caller-supplied available amounts and the limit, rejects a combined claim above the limit, and returns Form 05-158-B line 32 total and remaining tax. It does not calculate credit-specific eligibility or carryforwards and does not choose allocation priority.
- Source pin: Texas Comptroller 2025 Form 05-160, `references/state-local/US-TX/2025/05-160-f-25.pdf`, SHA-256 `78ac715ae53504344fe6f76760df442f6b0bf5b0bdc172acf987a5a393d3b99b`; Part A items 1-2 and Part C items 14-23.
- Verification: `python -m pytest tests/test_state_tx_franchise.py -q` — 36 passed.
- Full suite: `python -m pytest -q` — 2,342 passed, 1,538 subtests passed, 2 failed. Failures are the pre-existing Tk screen test (local Python Tcl/Tk installation missing `ttk/clamTheme.tcl`) and return-evidence test whose Windows path policy requires P: while the authorized development checkout is on D:. Neither failure is in the Texas module.
- Checklist 11.1 remains PARTIAL. The active checklist in this worktree is `COMPLETION_CHECKLIST.md`; no competing copies are being edited here.

### Texas Item 28 continuation

- Added `compute_tx_item28` for Form 05-158-A Items 28-29: 10% of eligible solar and clean-coal amortized cost, eligible relocation costs only on the first annual report, deductions limited to apportioned margin, and no carryover for the disallowed excess. Connected the result to the standard-rate tax calculation; EZ rejects Item 28 inputs.
- Statutory criteria remain explicit caller attestations and cost amounts are prepared workpaper inputs. Source: Texas Comptroller 2025 Form 05-914 SHA-256 `d0066e19c5b180f22687737796209e80b51bd06c73c375f6f59c2c828a7a7f09`, Item 28; Texas Tax Code §§171.107, 171.108, 171.109. Solar eligibility includes in-state use and qualifying amortization; clean-coal and relocation requirements also need workpaper validation before this gate can be called complete.
- Verification: `python -m pytest tests/test_state_tx_franchise.py -q` — 42 passed, 2 subtests passed. Checklist 11.1 remains PARTIAL.
- Full suite after this change: `python -m pytest -q` — 2,347 passed, 3 skipped, 1 failed, 1,547 subtests passed. The only failure is the existing Windows P: drive restriction in `test_return_evidence`; the authorized checkout and synthetic temp DB are on D:. No Texas tests failed.

### Form 1065 Schedule L continuation

- Expanded `schedule_l_1065` to compute printed 2025 asset lines 1-14, contra-asset net rows 2/9/10/12, and liabilities/capital lines 15-22 from explicit line inputs, refusing missing/extra rows, negative amounts, and contra-assets greater than the associated asset. The output includes the existing line 14/22 balance diagnostic.
- Source: pinned 2025 printed Form 1065 Schedule L (PDF SHA-256 `0f19f556e12ef53c41ba27e5930b4373103f3abcf64693c4ea686451b2a8f56f`). Checklist 5.3 remains PARTIAL; this adds numeric Schedule L computations, not printed Schedule L output.
- Verification: `python -m pytest tests/test_form1065_schedules.py tests/test_source_registry.py -q` — 49 passed, 74 subtests passed.
- Full suite after Schedule L changes: `python -m pytest -q` — 2,352 passed, 1,548 subtests passed, 2 failed. The failures are environment-level Tk startup (missing Tcl `init.tcl`) and the existing P: drive return-database restriction while running from the authorized D: checkout; no Schedule L test failed.

### Texas tax and credit connection

- Connected the existing Form 05-160 claim validator to the 2025 long-form Texas franchise computation: line 31 tax feeds credit limit; line 32 total claims and line 33 after-credit tax are returned; line 34 discount is zero and line 35 total tax due equals line 33. EZ mode rejects credits, consistent with the 2025 Comptroller instructions.
- Verification: `python -m pytest tests/test_state_tx_franchise.py -q` — 44 passed, 2 subtests passed. Full suite after the credit wiring: `python -m pytest -q` — 2,351 passed, 3 skipped, 1,548 subtests passed, 2 failures. One Tk UI test fails because the local Tcl/Tk install is missing `ttk/notebook.tcl`; the other remains the Windows P: drive policy test while the authorized checkout is on D:. No Texas tests failed.

### Form 1065 source dependency audit

- Registered official 2025 Form 7205 and its December 2025 instructions (the 2025 form rules specify continued use of the December 2023 form revision), then made Form 7205 computation require both verified pins. Form 1065 now requires verified Form 1125-A, Form 4797, and Form 7205/instructions pins when those source workpapers are used. The `f1125a`, `f4797`, `f7205`, and `i7205` pins match the PDFs in the canonical IRS 2025 reference library.
- Verification: `python -m pytest tests/test_form7205.py tests/test_form1065_chain.py tests/test_form1065_chain_print.py tests/test_source_registry.py -q` — 57 passed, 82 subtests passed.

### Form 1065 Schedule B / M-3 routing

- Acquired the applicable IRS Schedule M-3 (Form 1065) form and instructions to the external canonical reference directory on D:. The IRS instructions state to use the December 2021 form until a new revision is available, and the 2023 instructions remain current for 2025. Added pinned registry entries for both.
- Implemented the four 2025 Schedule M-3 filing tests ($10M Schedule L assets, $10M adjusted total assets, $35M total receipts, reportable entity partner at 50%+) and Schedule B question 4 small-partnership exemption (total receipts under $250K, assets under $1M, timely K-1s, no required M-3). Total receipts are computed from the complete Form 1065 / Schedule K / Form 8825 line list; adjusted total assets remains a caller-prepared worksheet input.
- Verification: `python -m pytest tests/test_form1065_schedules.py tests/test_source_registry.py -q` — 54 passed, 94 subtests passed. Full suite: `python -m pytest -q` — 2,357 passed, 3 skipped, 1,568 subtests passed, 1 failure. The only failure remains the P: drive return-database policy test running from the authorized D: checkout. No Form 1065 schedule or source-registry tests failed.

### Form 1065 adjusted-total-assets worksheet

- Implemented the 8-line 2025 Schedule M-3 adjusted-total-assets worksheet, including distributions, losses, M-2 line 7 positive adjustments, M-2 line 4 negative adjustments, and the K-1 total-liabilities floor. Schedule B question 4 now derives the M-3 requirement from this calculated worksheet instead of accepting an opaque adjusted-assets total. M-2 line 4 now preserves valid negative adjustments.
- Sources: IRS 2023 Instructions for Schedule M-3 (Form 1065), adjusted-assets worksheet lines 1-8, SHA-256 `086c4b79384e4c350ee561b3fe55d7afc7f25535b376d28297b2c87d47345f10`; 2025 Instructions for Form 1065 Schedule M-2 lines 3, 4, and 7, SHA-256 `f4a35a24c7abac486908d3610754397a66b2130f0eb425dda897d78a9d91b786`.
- Verification: `python -m pytest tests/test_form1065_schedules.py tests/test_source_registry.py -q` — 57 passed, 94 subtests passed. Full suite: `python -m pytest -q` — 2,359 passed, 3 skipped, 1,568 subtests passed, 2 failures. One local Tk startup test fails because Python's Tcl installation lacks `init.tcl`; the other remains the P: drive return-database policy test while using the authorized D: checkout. No Schedule M-3 or Schedule M-2 tests failed.

### Form 1065 Schedule M-3 Part I income reconciliation

- Added `taxora/form1065_m3.py` for Part I lines 4a-11: removes nonincludible entity income, adds back nonincludible entity losses, includes signed disregarded-entity and consolidation/period/other adjustments, and ties calculated line 11 to the reported amount. Nonzero adjustments require an explicit confirmation that their supporting statements were reviewed. Added a blocker tie from Part I line 11 to Part II line 26(a) / Analysis line 1.
- Sources: December 2021 Schedule M-3 (Form 1065), lines 4a-11, SHA-256 `e4089c97675ba01eb02d53e8a549e6b41f83f4d72fe33e25ac45172470f858c9`; November 2023 instructions pages covering Part I lines 4-11, SHA-256 `086c4b79384e4c350ee561b3fe55d7afc7f25535b376d28297b2c87d47345f10`.
- Verification: `python -m pytest tests/test_form1065_m3.py tests/test_source_registry.py -q` — initially 19 passed, 90 subtests; after line 12 coverage, 21 passed, 90 subtests. Full suite at the Part I change: 2,368 passed, 3 skipped, 1,570 subtests, 2 failures (local Tcl/Tk missing `tk.tcl`; existing P: drive return-database restriction in D: checkout). Schedule M-3 remains partial; its Part I source-selection questions, Parts II/III, and print output are not implemented.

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

## 2026-12-11 - Form 8990 Schedule A partnership row integrity (partial)

- Source: `references/federal/irs/2025/f8990--2025.pdf`, Schedule A columns (c)-(i), Rev. 12-2025; pinned SHA-256 `60eb4a9747a67b859d3b286b21dc678e5a53ef481db38abca7de65f1cef7eaf5`.
- `taxora/business_interest_8990_schedules.py`: preserve optional partnership name/EIN on each Schedule A row, require both when either is supplied, reject duplicate identities, and compute remaining excess interest per partnership before column (i) aggregation.
- Tests cover per-partnership isolation, identity validation, and duplicate rows. Schedule A/B and Form 8990 remain partial; no checklist gate is marked complete.

## 2026-12-11 - Form 1065 Schedule M-1 printed detail (partial)

- Source: `references/federal/irs/2025/f1065--2025.pdf`, Schedule M-1; SHA-256 `0f19f556e12ef53c41ba27e5930b4373103f3abcf64693c4ea686451b2a8f56f`.
- `taxora/form1065_schedules.py` now preserves printed line 4a depreciation, 4b travel and entertainment, and 7a depreciation detail while retaining legacy aggregate input compatibility. Partial detail and aggregate-plus-detail double entry are refused.
- Hand-computed test verifies 5=124, 8=24, 9=100 from the explicit rows; all 86 Form 1065-related tests and source pins pass. Checklist 5.3 remains partial pending its other full gate requirements.

## 2026-12-11 - Form 1065 Schedule K-1 Item L capital roll-forward (partial)

- Sources: `references/federal/irs/2025/f1065sk1--2025.pdf` Item L captions, SHA-256 `66098d4d48537ce2dac1f093d6351567957896e5843d8c524823b380068f6547`; and `i1065--2025.pdf` tax-basis capital account instructions.
- Added `k1_item_l_capital` and a strict Item L print-builder path that preserves the six printed capital fields, computes ending capital, allows the negative ending balance described by the instructions, and refuses a conflicting reported ending balance.
- Hand-computed cases cover increases/decreases, negative ending capital, and print refusal on mismatch. 90 Form 1065-focused tests including source pins pass. Checklist 5.3 remains partial.

## 2026-12-11 - Form 1065 K-1 Item L preview and CLI integration (partial)

- `taxora/form1065_chain_print.py` now carries reviewed Item L capital analysis into the K-1 text preview; `taxora/__main__.py` accepts `item_l` only for K-1 print mode.
- CLI test supplies a hand-computed capital roll-forward ending at 1,350.00; mismatch is refused. 93 focused Form 1065 tests pass.

## 2026-12-11 - Form 1065 Schedule K supported totals and page-one ties (partial)

- Sources: `references/federal/irs/2025/f1065--2025.pdf` Schedule K lines 1 and 4a-4c, SHA-256 `0f19f556e12ef53c41ba27e5930b4373103f3abcf64693c4ea686451b2a8f56f`; `i1065--2025.pdf` guaranteed-payment capitalization/reporting instructions, SHA-256 `f4a35a24c7abac486908d3610754397a66b2130f0eb425dda897d78a9d91b786`.
- `schedule_k_1065` validates Form 1065 line 23 / Schedule K line 1, computes K line 4c from 4a+4b, requires reviewed line 10 and outside-line-10 guaranteed-payment amounts to reconcile to Schedule K, and ties each K-1 payment type to Schedule K. It accepts only supported printed plain-amount line keys.
- Tests include hand-calculated totals, capitalized/outside-line-10 payments, Schedule K/K-1 typed ties and mismatches/unbuilt-line refusals. Focused schedule/source tests: 59 passed, 114 subtests passed. Complete allocations, coded and statement lines remain open.

## 2026-12-11 - Form 1125-A to Form 1065 line 2 reconciliation (partial)

- Source: official Form 1125-A, November 2024 revision applicable to 2025, URL `https://www.irs.gov/pub/irs-pdf/f1125a.pdf`, SHA-256 `447270f7a058c5b8e3f3e31853bf2bf97470ccc0f5f07359fbcd5ec6a23be5c2`.
- Restored the Form 1125-A lines 1-8 arithmetic module and strict input validation; Form 1065 nonzero line 2 now requires a workpaper and reconciles exactly to Form 1125-A line 8.
- Source registry and byte-pin test updated. Inventory valuation and section 263A classifications remain reviewed inputs. Focused tests: 79 passed, 1 skipped (reference PDF absent from this lane checkout), 46 subtests passed.

## 2026-12-11 - Form 1065 line 6 Form 4797 reconciliation (partial)

- Source: `references/federal/irs/2025/f4797--2025.pdf`, SHA-256 `e8ab787f2caab6a5f22894e4d13585afafaefcbc59428b70e590a84ea8cf9b54` (registered verified source).
- Nonzero Form 1065 line 6 now requires reviewed Form 4797 inputs; Part II line 17 is recomputed and must match exactly. Tests cover positive, negative and mismatched results.
- Focused Form 4797/1065 and source-registry suite: 101 passed, 1 skipped because the pinned PDF is absent from this checkout, 46 subtests passed. Checklist 5.2 remains partial.



## 2026-12-11 - Verified Form 1120-S sources and four-column Schedule M-2 (partial)

- Registered and byte-pinned the 2025 Form 1120-S (`f1120s--2025.pdf`, SHA-256 `c4b7cae7f2283a2e3225523ea001a710109fee34aad909461421025b287cd18d`), its instructions (`i1120s--2025.pdf`, `eab655cff9226dbc6d80213350bac050009ba90daf621c182d31c541bc62c3f2`), printed Schedule K-1 (`f1120ssk--2025.pdf`, `104ac7b1137cb78c9051d4e3424630dca233887f17928b311fef6fd578baacd0`), and K-1 instructions (`i1120ssk--2025.pdf`, `fb6194da1d1f9e898385f4a5b3df1355f04c478f9422d969b182d4dc04f2a355`).
- Added a four-column Schedule M-2 workpaper (AAA, PTEP, accumulated E&P, OAA) that computes printed line 6/8 arithmetic from explicitly reviewed account-specific line 1-5 and 7 inputs. AAA can separately apply distributions before a supplied net negative adjustment, as the 2025 instructions direct.
- IRS worked worksheet is tested (AAA -6,000; OAA ending 0). Schedules/chain/print/source suite: 94 passed, 1 skipped due to lane-local PDF path, 59 source-registry subtests passed.
- Still partial: source-account classification, elections, PTEP/E&P allocation and shareholder tax effects are caller-reviewed/not inferred; checklist 6.3 remains open.

## 2026-12-11 - Form 1120-S Schedule K line 3c detail (partial)

- Source: pinned 2025 Form 1120-S, Schedule K lines 3a-3c (`f1120s--2025.pdf`, SHA-256 `c4b7cae7f2283a2e3225523ea001a710109fee34aad909461421025b287cd18d`).
- Schedule K no longer accepts an opaque line 3c amount: it requires gross other rents (3a) and expenses (3b), computes 3c = 3a - 3b, and uses that result in line 18. Tests hand-calculate 3c = 400 and line 18 = 98,350; direct 3c input is refused.
- 1120-S/source test batch: 95 passed, 1 skipped (reference PDF unavailable at the lane-local pin path), 59 registry subtests passed.

## 2026-12-11 - Form 1120-S Schedule K/M-1/K-1 reconciliation gate (partial)

- Source: 2025 Form 1120-S (`f1120s--2025.pdf`, SHA-256 `c4b7cae7f2283a2e3225523ea001a710109fee34aad909461421025b287cd18d`).
- Added a combined review gate that calculates Schedule K line 3c/18, Schedule M-1 lines 1-8/result, and requires M-1 result = Schedule K line 18 and total shareholder K-1 box 1 = page 1 line 22. Mismatch diagnostics identify each broken tie independently.
- Fixed Decimal acceptance in the existing M-1-to-K18 tie helper. S-corp/source batch: 97 passed, 1 skipped due to lane-local PDF reference path, 59 registry subtests passed.

## 2026-12-11 - Form 1120-S Schedule L printed row totals (partial)

- Source: printed 2025 Form 1120-S Schedule L lines 1-27, SHA-256 `c4b7cae7f2283a2e3225523ea001a710109fee34aad909461421025b287cd18d`.
- Added a beginning/end Schedule L workpaper requiring every printed asset and liability/equity row, computing lines 15 and 27, and preserving contra accounts as negative values (allowance, accumulated depreciation/depletion/amortization, treasury stock).
- Hand-checked both periods with contra balances; unbalanced beginning-period totals are surfaced, and balanced ending-period totals reconcile to 2,350. S-corp/source batch: 99 passed, 1 skipped (lane-local PDF pin path), 59 registry subtests passed.

## 2026-12-11 - Schedule K (Form 1120-S) line-by-line preview and CLI (partial)

- Source: 2025 printed Form 1120-S Schedule K lines 1-18, SHA-256 `c4b7cae7f2283a2e3225523ea001a710109fee34aad909461421025b287cd18d`.
- Added a strict Schedule K text preview that prints supported amount rows, computes lines 3c and 18, and marks unsupported/unprovided printed lines MISSING. Exposed via `--form1120s-print` JSON mode for a 2025 draft preview.
- CLI hand case computes line 3c = 15 and line 18 = 115. S-corp/source batch: 102 passed, 1 skipped (lane-local PDF source path), 59 source-registry subtests passed.

## 2026-12-11 - Form 1120-S Schedule M-1 and M-2 text previews (partial)

- Source: 2025 Form 1120-S page 5, Schedule M-1 lines 1-8 and Schedule M-2 lines 1-8/four account columns; SHA-256 `c4b7cae7f2283a2e3225523ea001a710109fee34aad909461421025b287cd18d`.
- M-1 now accepts separate printed line 3a/3b details, computes lines 4, 7 and 8, and renders the printed rows; print mode refuses aggregate-only line 3 inputs.
- M-2 prints computed lines 1-8 for all four account columns from explicit reviewed inputs. CLI `--form1120s-print` supports `schedule-k`, `schedule-m1`, and `schedule-m2` modes.
- S-corp/source batch: 107 passed, 1 skipped due to lane-local PDF path, 59 source-registry subtests passed.

## 2026-12-11 - Business backend continuation (partial)

- Added `render_allocated_k1` and `--form1120s-print` mode `allocated-k1`. It connects the existing exact-cent S-corporation allocation result to the printed 2025 Schedule K-1 captions, preserves shareholder allocation diagnostics, and labels the preview not for filing. Source captions are from pinned 2025 `f1120ssk--2025.pdf` and `i1120ssk--2025.pdf`; hashes were independently matched to `D:\AI Projects\Taxora\references\federal\irs\2025`. Schedule K-1 boxes and shareholder limits outside supported allocation rows remain incomplete.
- Fixed Form 8990 annual roll-forward input validation and tested prior-year line 31 into the next-year line 2 across three years. Sources `f8990--2025.pdf` and `i8990--2025.pdf` hashes were checked against the 2025 reference directory. Partnership-specific Form 8990 schedules still do not form a complete carryforward calculation.
- Tightened the Form 3800 aggregate draft carryforward helper to reject missing/unknown fields and keep its unmodeled credit-specific expiration/ordering limits explicit. The 2025 Form 3800 PDF hash was checked against the 2025 reference directory.
- Registered the 2025 Schedule D (Form 1120-S), SHA-256 `8fdd83e437cd27eb1a7fe9095973304171d48c3d82dba130a15864333c76a078`, and connected its Part III line 23 calculation to Form 1120-S page 1 line 23b and settlement. The extracted Schedule D text confirms line 18's smallest-of-three rule, line 20 deduction, line 21's 21% rate, and line 23's credit subtraction. Lines 16, 17, Schedule B line 8, line 19, and line 22 remain explicit required inputs. Form 1120-S line 23a is still refused when nonzero.
- Focused recent changes: 76 passed, 1 skipped because the business lane source-pin helper resolves a different checkout path, 63 subtests passed. `git diff --check` clean before the backend changes were committed. Checklist gates remain partial; this entry does not mark any checklist item done.
- Pinned the 2025 Form 7203 (`f7203--2025.pdf`, SHA-256 `e138560a8c5d591f1619544cbf189658e6d4540e13e9b3726b6fcd653cb2ad1d`) in the source registry and made the shareholder-basis workpaper require that verified source. Result evidence includes the hash and states that IRS instructions currently available are the December 2022 revision; no 2025-instructions coverage is claimed. Basis/source tests: 36 passed, 1 lane-path skip, 82 subtests passed. Form 7203 remains partial.
- Implemented the 2025 Instructions for Form 1120-S Excess Net Passive Income Tax Worksheet lines 1-11 (`i1120s--2025.pdf`, SHA-256 `eab655cff9226dbc6d80213350bac050009ba90daf621c182d31c541bc62c3f2`). The helper requires explicit year-end accumulated E&P and the separate taxable-income amount defined under Reg. 1.1374-1A(d)(1), calculates the 25% gross-receipts threshold and the 21% tax, and routes the result into page 1 lines 23a/23c alongside Schedule D tax. LIFO recapture and other additional line 23c taxes remain refused when nonzero. Synthetic hand case: worksheet line 3 $250,000, line 8 $135,000, taxable-income cap $120,000, line 23a $25,200. Full 1120-S family/source-registry suite: 125 passed, 1 skipped because of the source-pin helper's checkout path, 70 subtests passed; Form 1120-S and instructions hashes both matched the 2025 reference directory. This does not complete checklist 6.2 because taxable-income support and other taxes remain incomplete.
- Added a recomputing Form 1120-S page-1 draft printer and `--form1120s-print` mode `page1`. It maps the 2025 chain outputs and required inputs to the verified printed captions, includes the computed 23a/23b/23c taxes and settlement, and keeps the draft banner. Synthetic CLI test verifies all page-1 rows are present without `MISSING`. Full 1120-S family/source-registry suite: 128 passed, 1 skipped due to checkout path, 70 subtests passed. Still partial: Form 1120-S lines 23a LIFO and other line 23c taxes refuse nonzero values, and the passive worksheet line-9 taxable income is a caller-provided input; no page-1 filing gate is claimed.
- Added the exact pinned `i1120s--2025.pdf` SHA-256 to the excess-net-passive worksheet result and asserted the citation in tests. Regression remains 128 passed, 1 skipped, 70 subtests.
- Hardened the Form 1120-S tax-chain input boundary: unexpected or misspelled amount keys now fail instead of being silently ignored. Full 1120-S/source regression: 129 passed, 1 lane-path skip, 70 subtests.
- Made the 2025 excess-net-passive worksheet payload mandatory for every Form 1120-S chain calculation; absent worksheet evidence can no longer silently set line 23a to zero. Regression: 130 passed, 1 lane-path skip, 70 subtests.

## 2026-12-11 - Form 8990 source enforcement and input integrity

- Form 8990 Part II/III and Schedules A/B now require the verified 2025 Form and instructions pins. Schedule A rejects unknown row fields; Schedule B requires exactly its printed columns. Negative amounts on Form 8990 Part II/III are rejected instead of silently floored or propagated.
- Sources: 2025 Form 8990 SHA-256 `60eb4a9747a67b859d3b286b21dc678e5a53ef481db38abca7de65f1cef7eaf5`; 2025 Instructions for Form 8990 SHA-256 `001d2a9c1f4ca0d74226bc763d73049f5088ab2d5c3f2553b2dfa107de19a2f3`.
- Verification: `python -m pytest tests/test_business_interest_8990_part2.py tests/test_business_interest_8990_schedules.py tests/test_business_interest_8990.py tests/test_source_registry.py -q` — 34 passed, 96 subtests. Form 8990 remains partial; partnership negative-expense/basis adjustment and entity-specific carryforward rules remain outside this work.
- Full-suite verification after this work: `python -m pytest -q` — 2,371 passed, 1 failed, 3 skipped, 1,576 subtests passed. The sole failure is the pre-existing P: drive return-database restriction when the authorized D: checkout runs `tests/test_return_evidence.py`; no Form 8990 failures.

## 2026-12-11 - Mississippi Form 83-122 corporate taxable income schedule

- Added `taxora/state_ms_income_schedule.py` for printed 2025 Form 83-122 lines 1-30. It computes federal/state additions and deductions, adjusted federal income, multistate nonbusiness subtraction and reviewed apportionment ratio, Mississippi-source allocations, NOL limitation, exemption and net taxable income. The all-Mississippi path follows the form's direct line 16-to-20 route; missing, unknown and conflicting inputs are refused. All amount lines round to whole dollars as instructed.
- Sources: Form 83-122 (2025), `references/state-local/US-MS/2025/83122258.pdf`, SHA-256 `aed8d98264c0acea35b6753e28af541350690f16b388cbc398da50346319e374`; 2025 Instructions for Form 83-100, pages 17-18, `references/state-local/US-MS/2025/2025%20CIT%20INSTRUCTIONS%2083-100%20-%20Final%20%2001.14.2026.pdf`, SHA-256 `319588af52ce61eb602d224ad9b1fb19ea7569e42149d3e86b03b19818b08a5b`.
- Verification: `python -m pytest tests/test_state_ms_income_schedule.py tests/test_state_ms_corporate.py tests/test_source_registry.py -q` — 32 passed, 96 source-registry subtests. Form 83-125 factor computation, supporting schedules 83-150/155/124, credits and Form 83-105 remain open; checklist 11.2 remains PARTIAL.
- Full-suite verification after this work: `python -m pytest -q` — 2,378 passed, 3 skipped, 1,576 subtests passed, 2 failures. The failures are the local Tcl/Tk installation missing `auto.tcl` and the return-evidence P: drive policy in the D: checkout; none is in the Mississippi tests.

## 2026-12-11 - Mississippi Form 83-105 corporate tax and settlement

- Added `taxora/state_ms_corporate_return.py` to compute Form 83-105 lines 1-22: franchise tax and credit, corporate income tax and credit, total tax, prior/estimated/PTE payments, underpayment and late-charge inputs, balance due, overpayment and its carryforward/refund split. Inputs from Forms 83-110, 83-401 and 83-305 remain caller-reviewed; strict required/nonnegative checks and whole-dollar rounding are applied.
- Corrected the Mississippi franchise minimum: the 2025 instructions say $25 minimum and the printed Form 83-105 labels line 2 “minimum tax $25”. The minimum now applies when taxable capital is at or below $100,000 as well; the former zero-tax behavior was inconsistent with these authorities.
- Sources: 2025 Form 83-105, `references/state-local/US-MS/2025/83105258.pdf`, SHA-256 `67930e5e06c9f4d82fbbf0be76b29d237cc0dcef9557120b9105f83067ba94bc`; 2025 Instructions for Form 83-100 pages 16-17, same source SHA-256 `319588af52ce61eb602d224ad9b1fb19ea7569e42149d3e86b03b19818b08a5b`.
- Verification: `python -m pytest tests/test_state_ms_corporate_return.py tests/test_state_ms_income_schedule.py tests/test_state_ms_corporate.py -q` — 28 passed. Checklist 11.2 remains PARTIAL pending Forms 83-110/125/150/155/124/401/305, individual return and print output.
- Focused source-integrity verification: `python -m pytest tests/test_state_ms_corporate_return.py tests/test_state_ms_income_schedule.py tests/test_state_ms_corporate.py tests/test_source_registry.py -q` — 41 passed, 96 subtests. Full suite: `python -m pytest -q` — 2,386 passed, 1 skipped, 1,576 subtests, 2 environment failures (Tk resource installation and P: drive database policy from the D: checkout); no Mississippi calculation failures.
- Corrected the business source-pin test to resolve local reference libraries first and the specified canonical D: Taxora reference folder otherwise. Restored the missing IRS Form 1125-A official PDF to that reference library; its SHA-256 matched the existing pin `447270f7a058c5b8e3f3e31853bf2bf97470ccc0f5f07359fbcd5ec6a23be5c2`. Business source-pin and source-registry tests now run without skips: 14 passed, 66 subtests.

## 2026-12-11 - Mississippi Form 83-110 taxable capital

- Added the 2025 Form 83-110 workpaper and connected it to Form 83-105 line 1. It computes capital base lines 1-8, the printed property/receipts ratio and apportioned capital, county assessed-property totals/floor, initial-return-aware short-year proration, exemption subtraction and round-up to the next $1,000.
- Sources: 2025 Form 83-110, `references/state-local/US-MS/2025/83110258.pdf`, SHA-256 `89e53e2a57d5c459d1069c413d2550dd8e7c70732aa158413516e4219b528664`; 2025 Instructions for Form 83-100, franchise tax and multistate capital provisions, page 7, SHA-256 `319588af52ce61eb602d224ad9b1fb19ea7569e42149d3e86b03b19818b08a5b`.
- Verification: `python -m pytest tests/test_state_ms_franchise_capital.py tests/test_state_ms_corporate_return.py tests/test_state_ms_income_schedule.py tests/test_state_ms_corporate.py -q` — 36 passed. Balance-sheet account sourcing, holding-company exclusion formula, capital-exemption eligibility/computation and supporting statements remain open.
- Full-suite verification after Form 83-110 integration: `python -m pytest -q` — 2,396 passed, 1 failed, 1,576 subtests. The failure is the return-evidence P: drive policy test in this authorized D: checkout; no Mississippi tests failed.

## 2026-12-11 - Mississippi Form 83-125 apportionment

- Added 2025 property/payroll/sales factor calculations with four-decimal percentage rounding and Form 83-125 Part II formulas for retail/wholesale sales-only, retail-focused manufacturers, financial institutions/pipelines/wholesale-focused manufacturers, and the documented 2:2:1 property/payroll/sales pharmaceutical-supplier method. Other special-industry formulas require a reviewed line 7 schedule and ratio.
- Connected Form 83-125 line 19 into Form 83-122; multistate Form 83-122 no longer accepts an opaque standalone ratio. Explicit zero/nonapplicable amounts, unknown methods, bad denominators and unsupported factor relationships fail closed.
- Sources: 2025 Form 83-125, `references/state-local/US-MS/2025/83125258.pdf`, SHA-256 `e6fb754041dddd056cda1f35fe0704d4df6ce55fefff91b73390a693bc465626`; Instructions for Form 83-100, page 17 pharmaceutical supplier formula, SHA-256 `319588af52ce61eb602d224ad9b1fb19ea7569e42149d3e86b03b19818b08a5b`.
- Verification: `python -m pytest tests/test_state_ms_apportionment.py tests/test_state_ms_income_schedule.py tests/test_state_ms_franchise_capital.py tests/test_state_ms_corporate_return.py tests/test_state_ms_corporate.py -q` — 43 passed. Checklist 11.2 remains PARTIAL; supporting book/source data, special-industry formulas, remaining Mississippi schedules/credits and filing output are open.
- Full-suite verification after Form 83-125 integration: `python -m pytest -q` — 2,403 passed, 1 failed, 1,576 subtests. The failure remains the return-evidence P: drive policy test in this authorized D: checkout; no Mississippi failures.

## 2026-12-11 - Mississippi Form 83-150 nonbusiness schedule

- Added the 2025 Form 83-150 lines 1a-1i and line 2 arithmetic. Each line supplies signed everywhere/Mississippi income or loss and nonnegative directly related expenses; columns E/F net and total separately. Form 83-122 now consumes those computed line 2 amounts on lines 17 and 21 and exposes the source-backed schedule in its result. Multistate 83-122 requires both 83-125 and 83-150 workpapers.
- Sources: Form 83-150 (2025), `references/state-local/US-MS/2025/83150258.pdf`, SHA-256 `36a3c2ff344dc19e2a8c7e2376f5b2f94f2a50c1ad56da6025173af003503657`; 2025 Instructions for Form 83-100, page 19, SHA-256 `319588af52ce61eb602d224ad9b1fb19ea7569e42149d3e86b03b19818b08a5b`.
- Verification: `python -m pytest tests/test_state_ms_nonbusiness.py tests/test_state_ms_income_schedule.py tests/test_state_ms_apportionment.py -q` — 19 passed. The nonbusiness item remains PARTIAL until classification, sourcing evidence and attachments are built.
- Full-suite verification after Form 83-150 integration: `python -m pytest -q` — 2,404 passed, 3 skipped, 1,576 subtests, 1 failure. The failure is the return-evidence P: drive restriction under the D: checkout; no Mississippi tests failed.
# 2026-12-11 - Mississippi Form 83-155 loss carryforward worksheet

- Added `taxora/state_ms_loss_schedule.py` for 2025 Form 83-155 prior-vintage arithmetic. It validates explicit reviewed remaining balances, applies oldest eligible vintage first, limits NOL use to Form 83-122 income before NOL, limits capital loss to available Mississippi capital gains, reports remaining and expired balances, and rejects current-year losses in vintage rows.
- Connected calculated Form 83-155 deductions and source-backed supporting schedule output to Form 83-122 lines 25 and 28. Direct handwritten loss deduction fields were removed.
- Carryback-year computations, amended-return processing and combined-group loss allocation remain open; the 83-155 interface requires those determinations be reflected in the reviewed balances provided to the worksheet.
- Sources: Mississippi Form 83-155 (2025), `references/state-local/US-MS/2025/83155258.pdf`, SHA-256 `fc0ff6b05e101e0560ef8fe524bef8efbb1314d580fe5033374a656b801ee515`; 2025 Instructions for Form 83-100, pages 9 and 19, SHA-256 `319588af52ce61eb602d224ad9b1fb19ea7569e42149d3e86b03b19818b08a5b`.
- Focused tests: `python -m pytest tests/test_state_ms_loss_schedule.py tests/test_state_ms_income_schedule.py -q` → 12 passed.
# 2026-12-11 - Schedule F source workpaper for Form 1065 line 5

- Added `taxora/schedule_f.py` with 2025 cash-method gross income (lines 1c and 9), accrual-method income/inventory arithmetic (lines 44, 47, 49 and 50), expenses (lines 10-32f), and net farm profit/loss (lines 33-34). Explicit taxable amounts are reconciled to their gross receipt lines; negative line 32f is supported for capitalized preproductive expenses.
- Form 1065 line 5 now requires an explicit Schedule F accounting method and workpaper whenever the line is nonzero, and reconciles to Schedule F line 34. Partner-level at-risk, passive, and excess-business-loss limitations remain separate and open.
- Registered and pinned official 2025 Schedule F (Form 1040), SHA-256 `c6f7f19e1a4f5729515b2ac4604a06e0c2215043fdf94ad0f914f76396d7ec09`, and instructions, SHA-256 `857bfefc9895a944b2f0094f229a59ab49e8a7395b9fad18ce85387a2e65ece2`, in the source registry. Source-pin tests hash the PDFs in the canonical external federal reference library.
- Verification: `python -m pytest tests/test_schedule_f.py tests/test_form1065_chain.py tests/test_source_registry.py -q` — 50 passed, 102 subtests. Hand calculations cover cash income/expenses and accrual inventory income/expense totals.
- Full-suite verification after Schedule F integration: `python -m pytest -q` — 2,422 passed, 1,582 subtests, 1 environment failure. The return-evidence test enforces P: while this checkout is on D:. No Schedule F, Form 1065, or source-registry tests failed.
# 2026-12-11 - Pin IRS Publication 946 for Form 4562 MACRS

- Added the official IRS Publication 946 (2025) PDF to the canonical reference library at `D:\AI Projects\Taxora\references\federal\irs\2025\p946--2025.pdf`, SHA-256 `07fadfb2a6ee34767d77b9a2d3a28413c4afa2d0bd2f0488fd6a4b1b9b5904c4`. Confirmed the document is for preparing 2025 returns and extracted Table A-1 (PDF page 71).
- Registered the publication as a verified 2025 source. MACRS rate lookup now requires the pinned entry. Tests assert the published table values and exact source-file hash; 2025 Form 4562 Part III workpaper uses the verified GDS half-year tables.
- Corrected the stale source-status note in `taxora/form4562_depreciation.py`; checklist 9.2 now states the validated supported scope and explicit exclusions.
- Verification: `python -m pytest tests/test_macrs.py tests/test_form4562_depreciation.py tests/test_source_registry.py -q` — 39 passed, 190 subtests.
- Full-suite verification after source enforcement: `python -m pytest -q` — 2,421 passed, 1 skipped, 1,586 subtests, 1 environment failure. The return-evidence test still requires P: while running from D:; no depreciation or source-registry tests failed.
# 2026-12-11 - Form 1065 line 4 other pass-through statement

- Added `taxora/form1065_other_pass_through.py` to validate and sum line 4 ordinary income/loss from partnership, estate, trust, and foreign-source entries; produce the entity name/address/identifier statement; ensure each source period ends inside the return period; require loss-basis review; and refuse PTP, rental, or portfolio amounts on line 4.
- Form 1065 line 4 now requires and reconciles to this reviewed statement whenever nonzero. The source file and source registry cite and hash-check the official 2025 Form 1065 and instructions in the canonical federal IRS reference directory.
- Loss basis is a reviewed condition only; the outside-basis amount is not computed here. PTP/rental/portfolio routes remain open in the relevant Schedule K and Form 8825 workpapers; checklist 5.2 remains PARTIAL.
- Verification: `python -m pytest tests/test_form1065_other_pass_through.py tests/test_form1065_chain.py tests/test_form1065_chain_print.py tests/test_source_registry.py -q` — 56 passed, 111 subtests. Tests cover hand-summed ordinary income/loss, source year ends, line 4 exclusions and pinned source PDFs.
- Full-suite verification: `python -m pytest -q` — 2,430 passed, 2 failures, 1,591 subtests. Environment failures: local Tcl/Tk files are broken; the return-evidence test requires P: while this checkout is on D:. No Form 1065 line 4 or supporting calculation tests failed.
## 2026-12-11 - Form 1065 line 7 other-income statement (partial)

- Source: 2025 Instructions for Form 1065, line 7 (`references/federal/irs/2025/i1065--2025.pdf`, SHA-256 `f4a35a24c7abac486908d3610754397a66b2130f0eb425dda897d78a9d91b786`); Form 1065 page 1 (`f1065--2025.pdf`, SHA-256 `0f19f556e12ef53c41ba27e5930b4373103f3abcf64693c4ea686451b2a8f56f`).
- Added source-linked line 7 statement rows with type/amount, explicit trade/business and non-duplication reviews, strict inputs, exact sum, and mandatory reconciliation for nonzero line 7.
- Focused source/chain tests: 50 passed, 111 subtests. Full suite: 2,439 passed, 3 skipped, 1,594 subtests, 1 known P: drive policy failure in `test_return_evidence` under this D: checkout. Checklist 5.2 remains partial.
## 2026-12-11 - Form 1120-S line 4 Form 4797 reconciliation (partial)

- Source: 2025 Form 4797, SHA-256 `e8ab787f2caab6a5f22894e4d13585afafaefcbc59428b70e590a84ea8cf9b54`.
- Nonzero Form 1120-S line 4 now requires reviewed Form 4797 inputs and recomputes/reconciles line 17; naked line 4 values and mismatches are refused. Source registry requires the pinned 2025 Form 4797.
- Focused chain/Form 4797/source suite: 50 passed, 110 subtests. Full suite: 2,441 passed, 3 skipped, 1,594 subtests, 1 known P: drive policy failure in `test_return_evidence` from this D: checkout. Checklist 6.2 remains partial.
## 2026-12-11 - Form 1120-S line 5 other-income statement (partial)

- Sources: pinned 2025 Form 1120-S SHA-256 `c4b7cae7f2283a2e3225523ea001a710109fee34aad909461421025b287cd18d` and Instructions SHA-256 `eab655cff9226dbc6d80213350bac050009ba90daf621c182d31c541bc62c3f2`.
- Added source-linked line 5 statement rows and strict checks for reviewed business-income scope, type/amount detail, no duplication from lines 1-4, and exact reconciliation to the page 1 amount.
- Focused statement/chain/source suite: 48 passed, 110 subtests. Full suite: 2,451 passed, 1,594 subtests, 1 known P: drive policy failure in `test_return_evidence` on D:. Checklist 6.2 remains partial.
## 2026-12-11 - Form 1120-S line 20 other-deduction statement (partial)

- Sources: pinned 2025 Form 1120-S and Instructions (`f1120s--2025.pdf`, SHA-256 `c4b7cae7f2283a2e3225523ea001a710109fee34aad909461421025b287cd18d`; `i1120s--2025.pdf`, SHA-256 `eab655cff9226dbc6d80213350bac050009ba90daf621c182d31c541bc62c3f2`).
- Added line 20 itemized statement rows, reviewed allowable trade/business and not-reported-elsewhere checks, source references, signed arithmetic for negative section 481(a) adjustments, exact total and chain reconciliation.
- Focused statement/chain/source tests: 50 passed, 110 subtests. Full suite: 2,456 passed, 1,594 subtests, 3 environment failures: two Tk tests cannot load the installed Tcl/Tk files and the return-evidence test requires P: but this checkout is on D:. Checklist 6.2 remains partial.