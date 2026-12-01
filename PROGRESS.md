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

## Verified source checkpoint using packed Git objects
This additional isolated branch records the verified calculation/import core together with all 19 pinned upstream source/license records, both reproduction scripts, four reference workflow scripts, the 51-jurisdiction authority directory, and the timestamped reference milestone Markdown/JSON. Existing worktrees, their indexes, background Git operations, acquisition jobs and tests were left intact.
A fresh full core test run passed immediately before this snapshot. Every included Python file parsed and every JSON file decoded. The source snapshot excludes client databases, workbooks, PDFs, upstream archives, runtime dependencies and build outputs. License screening is source-level admission review; upstream build/calculation results remain explicitly pending in the recorded baseline snapshot.
The source snapshot explicitly sets fastimport.unpackLimit=0 for this invocation so Git retains the pack instead of expanding this small import into loose objects. Existing earlier Git operations continue naturally. It preserves the initial requirements commit as its parent, keeps the existing author/committer identity, and does not bypass existing commit hooks: this path refuses to proceed if active commit hooks are found.
Native UI/storage implementation remains in its separate worktree while its final guards, focus/visual checks and extended storage tests finish. Observed native checks already covered the expected arithmetic, strict-JSON save/readback, source invalidation and override history, duplicate client numbers, and reopening without resetting edited data. This checkpoint does not claim full UI/storage or upstream baseline completion.

Core verification output:

~~~text
----------------------------------------------------------------------
Ran 42 tests in 0.163s

OK
~~~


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
