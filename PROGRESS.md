# Taxora progress

## Coding update (2026-12-09, Form 461 to Form 1040 line 8)

- The desktop Form 1040 bridge now includes the reviewed Form 461 Schedule 1 line 8p excess-business-loss adjustment in Form 1040 line 8. It requires Form 461 Part I line 2 and line 5 to match the separately reviewed Schedule C line 31 and Schedule E line 41; unreconciled results, mismatched schedules, and losses without Form 461 remain blocked.
- Updated the desktop partial diagnostic and completion checklist. Focused Schedule 1 wiring, Form 461 and desktop checks: 59 passed, 36 subtests. The bridge is covered using a real reviewed Form 461 result and through the complete desktop Form 1040 calculation. Full regression: `python -m pytest tests -q` — 2,852 passed, 5 skipped, 1,595 subtests; `compileall` and `git diff --check` passed.

## Coding update (2026-12-09, 2026 federal tax table and bounded Louisiana slices)

- Added the complete 2026 federal Tax Table through $100,000, verified its 2,062-row continuity and SHA-256 against IRS Publication 1040, and integrated exact band lookup with the existing $100,000+ computation worksheet through both `--tax-rates-2026` and the standard engine/`--calculate` route. The standard result includes line trace, source catalog, input/package digests, and non-filing blockers; invalid values produce standard field diagnostics without a traceback.
- Added bounded Louisiana 2026 individual tax on reviewed taxable income, C corporation income tax, franchise-repeal status, and S corporation treatment facts; exposed `--la-tax-2026`, partial coverage registry entries, and a state-registry status that does not claim a complete return.
- Extended the readable 2025 Form 1040-NR draft summary through supported tax/settlement lines. It now refuses incomplete calculation chains and cannot be marked fileable because it is not an official government layout.
- Verified IRS table examples and worksheet figures plus Louisiana rate/tax-change facts against official publications. Full suite after 2026 engine integration and invalid-input diagnostics: 2,847 passed, 5 skipped, 1,595 subtests; compileall and diff-check passed.

## Coding update (2026-12-09, Mississippi Form 83-105 corporate settlement)

- Added Form 83-105 lines 2-22 settlement calculation: separate franchise and income credits are capped at their respective taxes; total tax, prior overpayment, estimated/extension payments, pass-through entity credits, estimated-tax penalty, interest, late-payment/filing penalties, balance due, overpayment, carryforward, and refund reconcile from explicit inputs.
- Exposed a `return` mode through `--ms-corporate` while preserving the existing tax-only mode. All settlement amounts are required explicitly, including zero, and invalid carryforward elections return a line-specific diagnostic. The reviewed result includes the pinned 2025 Mississippi source evidence and remains non-fileable.
- Verified against the official 2025 Form 83-100 instructions for Form 83-105 lines 2-22. Focused Mississippi corporate and CLI checks: 90 passed, 9 subtests. Full suite: 2,796 passed, 5 skipped, 1,592 subtests; `compileall` and `git diff --check` passed.

## Coding update (2026-12-09, Form 1120 Schedule M-3 Part II-III rollups)

- Added reviewed Part II line 26 aggregation across columns (a)-(d) and lines 1-25, plus Part III line 39 aggregation from lines 1-38. Part II line 27 is the negative of Part III line 39. The standalone, non-mixed Form 1120 path calculates lines 29a/30 from lines 26-28, enforces line 28's no-difference rule, and reconciles book income and taxable income to Part I and Form 1120 page 1.
- Exposed line 26 and line 39 calculations through the corporate-schedule CLI and the combined calculation through the reviewed Form 1120 schedule-record adapter. Tax classification and supporting detail for each source item, mixed/consolidated group calculations, and official printing remain outside this bounded calculation.
- Verified against the 2025 Instructions for Schedule M-3 (Form 1120), Part II lines 1-30 and Part III lines 1-39. Focused checks: 87 passed, 9 subtests; full suite: 2,788 passed, 8 skipped, 1,592 subtests; `compileall` and `git diff --check` passed.

## Coding update (2026-12-09, Form 709 indirect-skip GST allocations)

- Schedule D Part 2 line 5 now calculates reviewed automatic GST exemption allocation for 2025 indirect-skip transfers into new trusts, in gift-date order and limited to remaining exemption after direct-skip allocations. Trust transfer amounts are reconciled to the donee's taxable gifts; the draft renderer checks and displays trust-level allocation and uncovered value.
- The calculation requires complete trust coverage, confirmed automatic-allocation applicability, zero prior trust assets, and no ETIP. Existing-trust inclusion-ratio history and ETIP close-of-period calculations still require a separate reviewed workpaper. The prior reviewer-supplied line 5 contract remains supported.
- Focused Form 709, print, CLI, entry, and startup checks: 130 passed, 13 subtests. Full main suite: 2,778 passed, 5 skipped, 1,592 subtests; `compileall` and `git diff --check` passed.

## Coding update (2026-12-09, Form 709 future-interest gift treatment)

- Implemented the reviewed 2025 future-interest path: the annual exclusion is zero, each reported gift remains taxable at its full value, and the draft identifies the gift-interest type. Present-interest entries retain the $19,000 per-donee exclusion.
- Schedule D direct-skip nontaxable portions now reconcile to the exclusion allowed for that donee, preventing a future-interest transfer from using the annual exclusion in the GST calculation. The desktop reviewed-result bridge carries the zero exclusion, interest status, and taxable gift totals.
- Verified against the 2025 Instructions for Form 709, which require filing for future-interest gifts even below the annual-exclusion threshold. Focused Form 709, print, CLI, entry, and desktop checks: 127 passed, 13 subtests passed.
- Limitation: each reviewed amount set uses a single interest-type status; mixed present/future interests for one return, trust-specific present-interest qualification, and complete Schedule A trust detail are not built.

## Coding update (2026-12-09, Form 706 historical Line 7 gift-tax worksheet)

- Implemented 2025 Form 706 Line 7 Worksheet Part A by reviewed period (1977 half-years, 1978-1981 quarters, and 1982-2025 years): cumulative gift tax at death-year rates including pre-1977 taxable gifts, period exclusion and reviewed DSUE/restored exclusion, available credit adjusted for the pre-1977 specific exemption, gift tax payable, inverse Taxable Gift Amount Table, and cumulative gifts on which tax was payable.
- The post-1976 period total must reconcile to adjusted taxable gifts on Part II line 4. Special split-gift/spouse-paid tax adjustments require an explicit confirmation that they do not apply; otherwise the workpaper refuses. Calculated tax routes to line 7 and the cumulative gifts-taxed total reconciles to portability Section C line 2. Unsupported/malformed periods fail with line-specific diagnostics.
- The draft renderer prints the worksheet rows and Part B totals. The reviewed desktop result carries the calculation as JSON-safe row detail and Part II line values. Historical Form 709 inputs for each period remain reviewed inputs; complete Worksheet TG details, special split-gift adjustments, valuation alternatives, GST, official layouts, and package assembly remain outstanding.
- Verified against the pinned 2025 Instructions for Form 706, pp. 6-9. Focused Form 706, draft-print, CLI, and desktop checks: 122 passed, 13 subtests passed.

## Coding update (2026-12-09, Mississippi corporate minimum franchise tax)

- Verified against the official 2025 Form 83-100 instructions and Mississippi Department of Revenue FAQ that the franchise minimum is $25. Updated the 2025 calculation so the minimum is charged even when the supplied capital base does not exceed $100,000; the base must still be reviewed/apportioned before use.
- Pinned the official instruction PDF by URL and SHA-256 (`319588af52ce61eb602d224ad9b1fb19ea7569e42149d3e86b03b19818b08a5b`) and added boundary/source tests.

## Coding update (2026-12-09, Mississippi resident return backend)

- Added a source-pinned 2025 Mississippi Form 80-105 resident single-column calculation for filing statuses 3, 4, and 5. It computes exemption, income, adjustment, taxable-income, tax, credit, payment, overpayment, and amount-due lines; required zero values are explicit and unsupported joint/combined/nonresident paths fail closed.
- Added official form and instructions SHA-256 evidence, `--ms-individual`, a desktop 2025 MS-80-105 adapter, and a state-specific coverage row.
- Mississippi calculation, CLI, desktop, coverage, and source-pinning checks pass. Credit workpaper eligibility, Form 80-320 excess penalty routing, nonresident/joint cases, official print and filing remain unsupported.

## Coding update (2026-12-09, Louisiana IT-540 backend and desktop bridge)

- Extended the 2025 Louisiana IT-540 workpaper through the basic credit, payment, refund, and balance-due arithmetic (lines 7-13 and 18-47). Each reviewed credit, payment, and penalty amount must be supplied, federal filing status is explicit, credit caps and overpayment allocations are enforced, and filing remains blocked.
- Added the 2025 LA-IT-540 desktop return type, explicit entry fields, calculation bridge, jurisdiction-specific coverage entry, and structured failure behavior for unsupported years/inputs.
- Verified the official Louisiana Department of Revenue IT-540 form and instructions from the [official form page](https://revenue.louisiana.gov/tax-forms/individuals/it-540-1-1-25/); the result includes source URLs and SHA-256 hashes (form `e6b029c3a113b55f308c4b58fc1d67b5f4eb26079b2247290483fa9673a0cd09`, instructions `b301af5be15b42c50f92c8849f36ab251ed84ca509858927775857f84967fbe2`).
- Focused Louisiana calculation, desktop bridge, and coverage checks pass. This does not implement credit eligibility worksheets, Louisiana Schedule E adjustments, federal-return linkage, official print layout, or filing.

## Coding update (2026-12-09)

- Implemented 2025 Schedule 8812 Credit Limit Worksheet B in `taxora/individual_credits.py` with applicability rules, the $5,100 child-credit threshold branch, line 14 available-tax cap, line 15 special-credit total, and Worksheet A reconciliation. The reviewed record schema is now `/3`. Form 8959 Additional Medicare tax is calculated into Worksheet B line 7 and ACTC line 21, and linked returns reconcile those reviewed values to recomputed payroll results. RRTA remains excluded and requires review.
- Added focused arithmetic, threshold, applicability, refusal, Form 8959 binding and Schedule 3 reconciliation coverage. Updated CLI and linked-return synthetic records and generated results; the coverage snapshot matches its generator.
- IRS basis: 2025 Schedule 8812 and instructions, Form 8959 and instructions, and the Earned Income Chart; official source URLs and SHA-256 hashes are pinned in `taxora/source_registry.py` and included in result evidence.
- Employment-tax results now include registry-backed SHA-256 evidence for 2025 Schedule SE, its instructions, Form 8959, its instructions, and the Form 1040 instructions used for excess Social Security withholding. The registry marks each pinned document as backing `taxora/individual_payroll.py`.
- Form 8960 now calculates individual line candidates 1–17 from reviewed upstream line amounts, includes pinned form/instruction evidence, and applies the $250,000 threshold to qualifying surviving spouse. Detailed source classification and eligibility remain upstream responsibilities. The desktop reconciles Form 8960 MAGI to Form 1040 AGI, routes NIIT to Schedule 2 line 12, and recomputes Form 1040 lines 23–24. Form 5329 tax now flows through Schedule 2 line 8 into the same total; line disagreements are refused.
- Form 6251 line 11 now routes to Schedule 2 line 2, then Schedule 2 lines 3/21 flow to Form 1040 lines 17–18/23–24. The bridge reconciles Form 6251 AGI, line 14 deductions and regular tax to Form 1040, and refuses conflicting reviewed Schedule 2 or Form 1040 amounts.
- Form 2441 Part II line 11 now routes to Schedule 3 line 2, and Schedule 3 line 8 flows to Form 1040 line 20. The desktop bridge reconciles Form 2441 AGI, existing Schedule 3 line 2, and Form 1040 line 20; when Part III is present, line 31 must match Part II line 3.
- Reviewed taxable Social Security benefits now populate Form 1040 line 6b and recalculate lines 9 and 11a; conflicting nonzero direct line 6b entries are refused.
- Reviewed Schedule D line 16 gains now route to Form 1040 line 7a. Net losses require filing status and use the Schedule D line 21 $3,000/$1,500 limit; Form 1040 chain validation now permits negative lines 7a and 8.
- Reviewed deduction workpapers now reconcile AGI and post the selected standard/itemized deduction and Schedule 1-A line 38 to Form 1040 lines 12e/13b before recalculating total deductions and taxable income.
- Digest-bound individual income workpapers now populate Form 1040 income lines 1z, 2b-8, and 10; line 9 and AGI line 11a are recomputed and reconciled before dependent calculations run.
- Reviewed employment-tax workpapers route Schedule SE tax and Form 8959 Additional Medicare tax to Schedule 2 lines 4/11, and excess Social Security withholding to Schedule 3 line 11 and Form 1040 line 31. Schedule 3 line 15 totals flow to line 31 with reconciliation.
- Reviewed regular-tax/QBI workpapers now reconcile Form 1040 AGI, deductions and taxable income, and populate lines 12e, 13a, 13b and 16 before total tax is recomputed.
- Form 8863 nonrefundable education credit now routes to Schedule 3 line 3, while its refundable AOTC routes to Form 1040 line 29; the combined Schedule 3 line 8 total reconciles to Form 1040 line 20 alongside Form 2441 and payroll credits.
- Focused Schedule 8812 tests: 58 passed. Payroll/provenance, credits, linked-return, registry, and end-to-end focused checks are recorded in prior batches; Form 5329/NIIT, Form 6251, Form 2441 and 8863/Schedule 3, Social Security line 6b, Form 8949/Schedule D, deduction and income posting, Schedule SE/Form 8959, and regular-tax/QBI wiring checks passed. Desktop startup smoke checks: 11 passed. Full regression: `python -B -m unittest discover -s tests -q` — 2,618 tests passed, 5 skipped. Taxora remains a partial review-only application and is not filing-ready.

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

New Tunnel intermittently times out, and D: is heavily active because another project is working on the same host. Remote tool calls are sequenced and large source writes are staged through Python on D:. Existing unrelated processes are preserved.

### Remaining foundation gates

Complete the actual upstream builds/test reports and archive/license manifest; audit exact reference counts and source hashes; finish and review import/storage/UI work; visually verify the native preparation screen; run the integrated suite; update this record with exact changed files and results; commit verified changes and publish the private Git repository.

### Coverage and release gaps

No complete production return, professional-data encryption, OCR pipeline, AI/MCP tools, government form printing, signature workflow, or e-filing transport is implemented. Comprehensive federal business/individual/fiduciary/exempt/estate/gift schedules, state/local taxes, depreciation, basis, carryforwards, reconciliation, and multistate support remain explicitly planned coverage. Critical errors cannot be bypassed to file.

## Continuation: verified calculation and import additions

### Schedule 1 / Schedule SE integration continuation

- Positive reviewed Schedule C/E activity totals now route to Form 1040 line 8 only when the full reviewed line 8 total reconciles. Loss and additional-income categories remain explicitly unsupported.
- The desktop Form 1040 bridge checks that all Schedule 1 adjustment candidates sum to line 10. Reviewed Schedule SE lines 12 and 13 now reconcile to the digest-bound employment-tax tax and Schedule 1 line 15 before Schedule 2 posting; the half-tax deduction is not accepted without a reviewed income workpaper so AGI is recomputed consistently. If Schedule C is also supplied, its line 31 must match Schedule SE line 2, and unsupported additional SE source lines are refused.
- This does not yet tie each Schedule C activity to the payroll activity inventory or cover all Schedule 1 income/adjustment lines; Schedule SE remains review-only and filing is unavailable.
- Form 4797 ordinary line 18b now flows to Schedule 1 line 4/Form 1040 line 8. A nonzero line 9 must match the reviewed Schedule D line 11 carry-in; Schedule D then carries the long-term gain into Form 1040 line 7a.
- Separately reviewed Form 4835 line 32 now reconciles exactly to Schedule E line 40 before Schedule E line 41 flows through Schedule 1; conflicting farm-rental values are blocked.
- Verified the official 2025 Form 1040 PDF directly from IRS (HTTP 200, 220,237 bytes); the downloaded bytes match SHA-256 `3d31c226df0d189ced80e039d01cf0f8820c1019681a0f0ca6264de277b7e982`. The source registry now marks it verified and the printable caption module requires that pin.
- The regular-tax workpaper now requires the verified 2025 Form 1040 instructions registry entry and includes its SHA-256 in result provenance; a workpaper regression checks the exact pin.
- Louisiana IT-540/CIT-620 unsupported-year and invalid-input refusals now use structured line-specific diagnostics while preserving their prior ValueError-compatible exception types. Focused Louisiana tests: 18 passed.
- Mississippi corporate tax exact-money and negative-input refusals now expose line-specific Form 83-105 diagnostics without breaking ValueError-compatible callers. Focused Mississippi tests: 11 passed.
- Verification: full regression `python -B -m unittest discover -s tests -q` — 2,636 passed, 5 skipped after Schedule SE wiring. Following the Schedule C to Schedule SE source tie, focused `test_form1040_niit_wiring.py` (43) and `test_startup_smoke.py` (16) pass; final full regression passed: 2,644 tests, 5 skipped.

The user directed additive development to continue on D: and explicitly declined stopping any running work. No further termination, suspension, repair, dismount, or cleanup is part of this continuation.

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

## 2026-12-07 migration checkpoint

Added UNFINISHED_WORK.md to make the incomplete, parallel, non-production status explicit after the verified P:-to-D: migration. No calculation or filing coverage changed in this checkpoint.

## 2026-12-08 - Windows integrity and Form 8949 draft output

Made reviewed JSON digest checks portable across Windows CRLF checkouts by hashing canonical LF bytes; added repository LF attributes for tracked JSON. Updated the migrated client/database drive guard from the historical P: path to the current D: path and ensured fresh-checkout artifact tests run. Added reviewed-row Form 8949 draft rendering with box totals and Schedule D 7/15/16 reconciliation, integrated into the Form 1040 draft package. Full suite: 2,114 tests passed, 4 skipped.

## 2026-12-08 - Form 1041 draft output

Added a strict draft renderer for the reviewed 2025 Form 1041 page 1 and Schedule B outputs, with missing-line and incomplete-schedule refusals. Focused Form 1041 tests pass; full-suite verification follows before push.

## 2026-12-08 - Form 1120-S page 1 draft output

Added a strict draft renderer for the reviewed Form 1120-S 2025 page-1 chain, including entity/EIN identity, printed line captions, missing-line refusals and DRAFT/fileable modes. Focused tests pass; full-suite verification follows before push.

## 2026-12-08 - Encrypted client container

Added taxora/encrypted_storage.py, an AES-256-GCM encrypted-at-rest adapter around the existing transactional ClientStore. Durable .taxora files now contain authenticated ciphertext, writes use atomic replacement, temporary plaintext databases use 0600 permissions and are cleaned up, and wrong-key/tamper/round-trip behavior is tested. This is a partial security milestone: key recovery, access control and default app integration remain open.

Extended the adapter with encrypted backup and restore methods that use the existing authenticated archive format and preserve the no-plaintext-durable-file boundary. End-to-end archive round-trip is covered by tests.

Added password-based encrypted client containers using Scrypt with a per-file salt while retaining the raw 32-byte key API. Password containers preserve their format across reopen/save, reject wrong passwords, and are covered by round-trip tests.

Verified and closed checklist item 12.4: the end-to-end synthetic workflow test exercises proposal validation, persisted posting/reopen, capital-gain routing, itemized deductions, AMT no-gain handling and diagnostic ordering.

Added rate_for_date to bonus depreciation so the statutory January 19/20, 2025 boundary is represented explicitly and dates outside the tax year are refused; focused and full regression tests pass.

Verified the existing Form 1040 source-input wiring adapter: reviewed income and regular-tax workpapers feed the line 9-37 chain with schema/digest validation, required-line checks and disagreement refusals. The checklist now separates this completed wiring from the remaining official print reconciliation/layout work.

Added reviewed Form 4797 Part III arithmetic for 2025 lines 20-32 across sections 1245, 1250, 1252, 1254 and 1255. Section-specific percentages are explicit inputs, with strict validation and tests for adjusted basis, total gain, recapture and summary totals; Part IV remains refused.

Extended Form 4797 coverage through Part IV lines 33-35 for Section 179 and Section 280F(b)(2) recapture columns, with nonnegative and recomputed-depreciation validation. Full regression now passes 2,142 tests.

Hardened Form 4562 Part V Section A routing so depreciation and Section 179 amounts reject malformed or negative values with line-specific diagnostics; focused and full regression tests pass.

Integrated reviewed 2025 TX, MS and LA workpaper packages into a year-aware state registry. Calls without an explicit year retain the conservative unsupported status; 2025 returns expose pinned sources, while other years and jurisdictions remain unsupported.

Extended Form 4562 Part V routing output with grouped Section A depreciation totals for lines 26 and 27 and the line 26 Section 179 total, preserving the existing line 28/29 totals and refusal boundaries.

Verified and corrected the partnership checklist boundary: Form 1065 Schedule L, M-1, M-2 tie-outs and plain-amount Schedule K-1 print rows are implemented and pass 32 focused tests; Schedule K assembly, M-3 and coded/statement K-1 boxes remain open.

Added aggregate_k1_amounts for the supported plain-amount Form 1065 K-1 boxes, summing partner rows with the same strict allow-list and refusing coded/statement boxes or empty input. Full regression now passes 2,147 tests.

Added schedule_k_from_k1 to map the supported plain-amount K-1 aggregate into corresponding Schedule K lines, with unsupported K-1 classifications still refused. Full regression now passes 2,148 tests.

Fixed the Texas franchise workpaper to pass its pinned report year into the state registry; 2025 TX results now correctly report pinned_2025 instead of the legacy no-year unsupported status.

Added the verified 2025 Form 1120-S Schedule K-1 Box 13 credit-code caption table (A through BC, excluding reserved codes, plus ZZ) to the draft renderer with tests for single- and multi-letter codes.

Added the verified 2025 Form 1120-S Schedule K-1 Box 10 code captions (A-G, I-O, S and ZZ; reserved codes omitted) with rendering tests. Full regression now passes 2,150 tests.

Added the verified 2025 Form 1120-S Schedule K-1 Box 12 deduction-code captions (A-J, L/M/O, W-Z, AA-AC and ZZ; reserved codes omitted) with rendering tests. Full regression now passes 2,151 tests.

Verified the existing draft Schedule K-1 attachment-list path for Form 1120-S with a focused test; official government page layout and complete attachment package remain separate open work.

Extended password-only workflows through encrypted backup and restore APIs. Password backups carry the source KDF salt in an authenticated backup wrapper, and wrong-password failures are normalized at the encrypted-storage boundary.

Added a strict Form 1065 page-1 print bridge from the existing 2025 calculation chain to the reviewed printable model, including all lines 1c-23, exact Decimal normalization, printed captions, and DRAFT/fileable output behavior.

Added the corresponding strict Form 1120 page-1 chain print bridge using the existing 2025 printed-caption model, with exact Decimal normalization and DRAFT/fileable output.

Added strict Schedule K print ordering and validation for Form 1120-S. The renderer deliberately requires a caller-supplied verified caption table so no unsupported labels are invented; full official Schedule K caption acquisition remains open.

Generalized the strict S-corporation schedule renderer for Schedule M-1 and M-2 line sets, preserving caller-supplied verified captions and explicit line order.

Added strict Schedule L beginning/end-column rendering with caller-supplied verified captions and explicit validation of column shape.

Added a generic strict draft renderer for reviewed individual Schedule 2 and Schedule 3 line sets, requiring verified captions and explicit line order.

Implemented Form 8582 Part IX multi-form loss allocation using the 2025 IRS instructions (i8582--2025.pdf, SHA-256 76787e11a385d1205faf70a07924cdec4efd5e66628e6f47e5316d29e6035f71). Form-level current income, losses, and prior unallowed losses reconcile to each activity; Part IX columns (a)-(e) allocate the activity's Part VII unallowed loss by its form-level net losses. The 2025 Form 8949 example reproduces $3,130 total disallowed, $782.50/$2,347.50 allocated, and $217.50/$652.50 allowed. Cent-rounding remainders reconcile across Part VI and Part VII activities and Part IX rows; duplicate activity names preserve separate allocation bases with or without the rental special allowance. Added 16 allocation tests and a CLI integration test; focused Form 8582 and CLI checks pass (84 tests, 9 subtests). The main repository suite passes: 2,530 passed, 8 skipped, 1,537 subtests. CRD allocation and MFS rules remain explicitly refused.

Pinned the 2025 Schedule 8812 and instructions in the authoritative source registry after fresh IRS downloads (f1040s8 SHA-256 6936462d67e2309d14a795aa0b88ef613cc6d79617431cfda3a2edf44aea52db; i1040s8 SHA-256 bb9788cdf068f9d3a666b2fc351b6bd963e1e848f295d0d01df63848628e1794). Child-credit workpaper results now carry both source hashes, and the stale checklist statement that no 2025 form was available has been corrected. Focused source/credit/coverage checks pass (73 tests, 67 subtests); full main suite passes (2,531 passed, 8 skipped, 1,543 subtests).

## Schedule 8812 Credit Limit Worksheet A refinement (backend)

Split Schedule 3 line 8 settlement from Credit Limit Worksheet A's specified priority lines (1, 2, 3, 4, 5b, 6d, 6f, 6l and 6m), with exact-shape/nonnegative validation, actionable Form 8812 diagnostics, schema version 2, CLI/linked K-1 consumers and refreshed synthetic examples. Wired reviewed Schedule 8812 lines 19/28 into the desktop Form 1040 calculation after strict AGI, line 18 and Schedule 3 line 8 reconciliation; mismatches block calculation. Form 1040 result line output now retains reviewed input-line values alongside computed lines. Focused backend/desktop/CLI/viewer regressions: 155 passed, 46 subtests. Full canonical suite: 2,540 passed, 5 skipped, 1,546 subtests (21.42s).

## Form 8863 education credits (backend)

Implemented a review-only 2025 Form 8863 calculation for American Opportunity and Lifetime Learning credits. It adjusts per-student expenses for reviewed tax-free assistance/refunds, validates reviewed claimant and student TIN timing plus AOTC/refundability requirements, computes phaseouts and the Credit Limit Worksheet, and produces Form 1040 line 29 and Schedule 3 line 8 candidates. The exact worksheet priority lines (Schedule 3 lines 1, 2, 6d, and 6l) were checked against the official form/instructions. Official IRS sources are pinned in source_registry.py: Form 8863 SHA-256 `a251a1cfbd613d5dd81646b276b1cc3562d7efb8bed969491eada7c8eb0d8e00`; instructions SHA-256 `195cfd5e93892f0db4162c5b8882236c4d27b26e2934ed99493743ceccf9ea29`. CLI: `--form8863`. Desktop calculation wiring refuses MAGI, filing-status, line-18-tax, Schedule 3 line-8, and Form 8812 Worksheet A line-3 disagreements. This remains a partial, non-fileable workpaper; nonresident/excluded-income cases, broader eligibility evidence and credit interactions, and official package assembly remain unsupported. Focused checks: 106 passed, 86 subtests. Full canonical suite: 2,565 passed, 5 skipped.

## Form 1040 settlement desktop wiring (backend)

Connected the reviewed 2025 settlement workpaper to the desktop Form 1040 result. Payment lines 25d/26/27a-31, totals 32/33, overpayment 34, refund 35a, carryforward 36, amount due 37, and estimated-tax penalty 38 now populate after core tax/credit/schedule reconciliation. Direct-input conflicts and mismatched/tampered settlement arithmetic are refused with located Form 1040 diagnostics; focused adapter and desktop integration regressions pass. The result remains non-fileable, with official print/package work still open. Full canonical suite: 2,623 passed, 5 skipped.

## Schedule A itemized deduction desktop wiring (backend)

Connected the digest-bound itemized-and-standard composition workpapers to the desktop Form 1040 calculation. Their computed Schedule A line 17 and explicit standard/itemized selection now feed lines 12e/13b, then recalculate total deductions and taxable income; income-composition variants also reuse their reviewed income candidates. When corresponding Schedule A or deduction reviews are supplied separately, their AGI, line candidates, and selected amounts must reconcile. Focused workpaper/Schedule A/desktop tests pass; full canonical suite: 2,624 passed, 5 skipped.

## Composed individual income, tax and settlement desktop wiring (backend)

Connected the digest-bound `income-regular-tax` and `income-tax-settlement` workpapers to the desktop Form 1040 calculation. The desktop reuses their nested validated income, deduction, regular-tax and settlement results; separately submitted versions of the same workpapers must agree on the relevant line candidates. End-to-end synthetic desktop coverage confirms withholding/refund candidates and Form 1040 income/tax lines are applied together. Full canonical suite: 2,625 passed, 5 skipped.

## Schedule B desktop income wiring (backend)

Reviewed Schedule B taxable interest and ordinary dividends now populate Form 1040 lines 2b/3b through the desktop adapter, preserve the Schedule B result in the reviewed schedule output, and reconcile to any digest-bound income workpaper. Qualified dividends on line 3a cannot exceed ordinary dividends. Focused checks pass; full canonical suite: 2,628 passed, 5 skipped.

## Schedule C/E positive income routing (backend)

Added a strict Schedule C/E income bridge: positive Schedule C line 31 and Schedule E line 41 totals must reconcile to the complete Schedule 1 line 10/Form 1040 line 8 amount and then update the desktop return. Loss cases are refused until Form 461 and passive/at-risk limitations are integrated; other Schedule 1 income and Schedule C self-employment tax remain separate. Focused bridge/desktop checks pass; full canonical suite: 2,633 passed, 5 skipped.
## Coding update (2026-12-09, Mississippi corporate assessed-property franchise base)

- Implemented 2025 Form 83-110 lines 15-18 in the Mississippi corporate franchise tax path: larger of reviewed apportioned capital or assessed Mississippi property, short-year proration (except initial returns), capital exemption, and round-up to the next $1,000 before Form 83-105 franchise tax.
- The `--ms-corporate` contract now requires `assessed_property_value` and accepts optional `months`, `initial_return`, and `capital_exemption`; missing assessed property fails closed.
- Added direct calculation and CLI coverage for property-driven base, proration, exemption, initial returns, and invalid input. Official Form 83-110/instructions pin the behavior.

## Coding update (2026-12-09, Form 1041 qualified-dividend tax)

- Added the 2025 Form 1041 Qualified Dividends Tax Worksheet lines 1-23 for retained qualified dividends, including the $3,250 0% threshold, $15,900 15% threshold, 20% band, and Form 4952 line 4g adjustment.
- Requires explicit confirmation that Schedule D is not required and a reviewed Form 4952 line 4g amount; capital gains and missing inputs remain structured refusals.
- Added tax-line/worksheet boundary tests and `--form1041` CLI integration. The shared Form 1041 desktop entry now collects these review facts and passes them to the calculation bridge.

## Coding update (2026-12-09, Form 1041 desktop tax-review linkage)

- Added explicit Schedule D status and Form 4952 line 4g fields to the shared Form 1041 desktop entry path; the calculation bridge converts the reviewed status and passes both required worksheet facts into Form 1041 tax calculation.
- Verified the desktop bridge calculates qualified-dividend tax end to end and still emits a non-fileable partial result.

## Coding update (2026-12-09, Form 1041 Schedule D tax worksheets)

- Pinned and verified official 2025 Form 1041, instructions, Schedule D and Schedule D instructions in the source registry.
- Added standard-rate Schedule D Part V lines 21-45 and the full Schedule D Tax Worksheet lines 1-44 using reviewed estate/trust Schedule D inputs and Form 4952 lines 4e/4g. Line 19 total must reconcile to Form 1041 line 4; Form 4952 worksheet line-4e amount and IRS worksheet exception cases are handled explicitly. Capital losses remain refused pending loss limitation/carryover work.
- Routed reviewed Schedule D inputs and beneficiary qualified dividends through the page-one calculation path. Added calculation, source-pin, reconciliation, refusal and page-one routing coverage.
- Desktop Schedule D data entry remains a follow-on integration task; no UI behavior changed in this calculation batch.

## Coding update (2026-12-09, Form 1041 capital-loss limitation)

- Added Schedule D Part IV line 20 calculation as the smaller of the reviewed line 19 net loss or $3,000, with reconciliation to Form 1041 line 4.
- Current-year loss tax uses the estate/trust rate schedule; line 19 losses and unsupported mismatches remain guarded by structured diagnostics.
- Added the 2025 Capital Loss Carryover Worksheet lines 1-14 using reviewed Schedule D lines 7/16 and Form 1041 lines 21/23; focused tests cover the line 20 limit and short/long carryover allocation.

## Coding update (2026-12-09, bounded Form 706 tax computation)

- Added the 2025 Form 706 Part II unified-rate calculation, $13,990,000 basic exclusion and $5,541,800 credit from verified IRS sources.
- The reviewed tax inputs cover state death tax deduction, DSUE/restored exclusion, the applicable-credit adjustment, Part II lines 13-16 credits and prior payments. Outputs include Part II lines 1-23a.
- Lifetime taxable gifts fail closed pending the Form 706 Line 4/Line 7 gift-tax workpapers. Portability election output and GST tax remain outside scope; this does not complete Form 706.

## Coding update (2026-12-09, Form 706 reviewed Line 7 worksheet amount)
- Form 706 Part II now accepts a reviewed Line 7 gift-tax worksheet amount, includes it in line 8, and computes lines 5-6 with adjusted taxable gifts. Values above line 6 are rejected.
- Added the reviewed input to the shared Form 706 entry adapter and returned Part II line values from the desktop reviewed-record bridge. Draft text output now includes Part II lines when tax review is present.
- The Line 7 history worksheet itself remains reviewer-supplied; this feature does not claim historic Forms 709/Schedule B calculation. Focused verification: 57 Form 706, CLI, print, draft, and entry-adapter tests passed.

## Coding update (2026-12-09, Form 706 portability)
- Added 2025 Form 706 Part VI Section C lines 1-10, calculating the portable DSUE amount from reviewed cumulative taxable gifts and the calculated Part II lines 5, 9a, 9d, and 10.
- The election requires explicit reviewed QDOT status, filing eligibility, and decedent eligibility; QDOT results are marked preliminary. The desktop reviewed-record bridge exposes Part VI lines and preserves the non-fileable partial status.
- Part VI Section D prior-spouse history, GST tax, late-election relief determination, Line 7 history workpapers, and official package output remain outside this calculation.
- Verified against the pinned 2025 Form 706 and instructions. Focused Form 706, desktop, CLI, and source checks: 116 tests passed, 125 subtests. Full main suite: 2,741 passed, 5 skipped, 1,592 subtests.

## Coding update (2026-12-09, Form 4562 Part V listed-property depreciation)
- Form 4562 Part V now computes column (h) using the existing 2025 MACRS GDS half-year tables and five-year ADS straight-line treatment where the IRS rule permits it for listed property.
- Reviewer-supplied bonus and Section 179 amounts reduce business-use basis and route to lines 25 and 29. The computation checks business-use and qualified-business-use percentages separately, requires reviewed half-year-convention and no-recapture determinations, refuses passenger-automobile limitation cases, and includes verified Form 4562/instructions evidence.
- Added a verified 2025 Publication 946 source-registry pin and included it in the MACRS/Part V result evidence.
- Legacy reviewer-supplied Part V totals remain accepted for compatibility. Computed allowance eligibility/amounts, auto limits, other ADS classes, recapture calculation, Section C and official print remain incomplete. Focused verification: 105 tests passed, 200 subtests.

## Coding update (2026-12-09, Form 4562 Part VI amortization)
- Added a source-pinned Part VI calculation for lines 42-44. It computes current-year months and amortization deductions for reviewed new and prior cost schedules across sections 167(h), 169, 174A, foreign 174, 178, 194, 195, 197, 248, 709, selected section 59(e) categories, and creative property.
- Added the --form4562 CLI route and the main Form 1040 reviewed-record bridge. Basis, start date, statutory treatment, and no-disposition confirmation are explicit inputs; midpoint costs use the reviewed July start, and all calculations carry the verified 2025 Form 4562/instructions pins.
- Unsupported: Section 171 bond premium, domestic section 174 transition adjustments from prior years, category eligibility/election statements, disposals, official print, and other tax years. Focused verification: 108 tests passed, 125 subtests. Full main suite: 2,735 passed, 6 skipped, 1,592 subtests passed.

## Coding update (2026-12-09, bounded Form 709 gift-tax computation)

- Extended the verified 2025 Form 709 annual-exclusion workpaper with Part II lines 1-20a for taxable gifts, using the shared Form 706 unified rate schedule and the $13,990,000 basic exclusion.
- Reviewed tax inputs explicitly cover prior taxable gifts and Schedule B credit used in prior periods, DSUE/restored exclusion, foreign gift-tax credit, and extension payments. The computation reconciles cumulative current-rate tax and refuses prior credits above the applicable credit; the detailed historic Form 709/Schedule B source records remain reviewer supplied.
- `--form709` accepts the optional reviewed tax inputs, `review_record` validates them, and `--form709-print` renders the tax due/overpayment summary. Targeted Form 709, entry, print, CLI and source-registry checks passed (38 tests, 107 subtests).
- Main-app integration still exposes only the annual-exclusion calculation; its tax-review entry/routing is deferred to the desktop-integration phase. Form 709 remains a non-fileable partial workpaper.

## Coding update (2026-12-09, cumulative Form 709 gift tax)

- Extended Part II lines 1-20a to include the reviewed prior-period taxable gift total and Schedule B credit used in prior periods. Current-period tax is computed as the difference between the unified tax on cumulative gifts and the tax on prior gifts.
- Added the reviewed pre-1977 specific-exemption credit adjustment for Part II line 10, with the $6,000 maximum. Verified line treatment against the pinned 2025 instructions.
- Focused checks cover cumulative tax, applied credit, credit cap refusals, CLI output, and draft summary.

## Coding update (2026-12-09, Form 709 gift splitting)
- Implemented reviewed 2025 gift splitting using both spouses' per-donee gift totals. The return computes this donor's one-half share, applies the $19,000 exclusion per donee, and routes the resulting taxable-gift amount into the existing cumulative gift-tax workpaper.
- Requires reviewer confirmation of statutory eligibility, spouse consent/Notice of Consent, and inclusion of all calendar-year gifts. The draft summary validates and displays donor, spouse, combined, split, exclusion, and taxable amounts; the CLI accepts the same reviewed contract.
- Main-app spouse gift entry and full Schedule A/Part III forms remain outside this backend slice; results remain non-fileable.
- Focused Form 709, print, entry, CLI, and source checks: 104 passed, 121 subtests. Full main suite: 2,743 passed, 9 skipped, 1,592 subtests.

## Coding update (2026-12-09, Form 990-EZ balance-sheet lines)

- Corrected draft output to the official 2025 Form 990-EZ line numbers: Part I ending net assets line 21 and Part II cash/land/other assets lines 22-24, total assets line 25, liabilities line 26, and net assets line 27.
- Added a two-column beginning/end balance-sheet input mode with per-period accounting equation checks and ties to Part I lines 19 and 21. Kept the prior end-only calculation input supported for existing callers.
- Added the Form 990-EZ Part III program-service rows 28-31 and line 32 total, validating row amounts and requiring the total allocation not to exceed Part I line 17. Draft output validates and prints the program services.
- Enforced verified Form 990-EZ and instructions source pins and included their URL/hash evidence in calculation results.
- Form 990-EZ Part III is enforced when the reviewed exempt status is 501(c)(3) or 501(c)(4); missing service reporting now returns a structured refusal.
- Added the remaining Part I revenue components as explicit reviewed inputs: asset-sale gain/loss (lines 5a-5c), gaming/fundraising net (lines 6a-6d), and inventory gross profit/loss (lines 7a-7c). These feed line 9; draft rendering now prints the official revenue-line numbers and checks line 9 reconciliation.
- Added a fully detailed expense input path for Form 990-EZ lines 10-16 (including member benefits and printing/postage) and line 17 total. The prior aggregated expense input remains supported.
- Focused Form 990-EZ computation, print, CLI, and source-registry checks pass (49 tests, 107 subtests). Main-app beginning/end balance-sheet, detailed Part I, and Part III entry remain later desktop integration tasks.
- Full main suite: 2,711 passed, 6 skipped, and 1,587 subtests passed.

## Coding update (2026-12-09, Form 990-EZ eligibility threshold)

- Added a reviewed eligibility check for Form 990-EZ's $200,000 gross-receipts and $500,000 year-end asset limits. At or above either limit the result recommends Form 990; otherwise it recommends Form 990-EZ.
- The reviewed computation and draft summary carry and validate this choice. Threshold-boundary and incomplete-input checks are included.
- Full main suite: 2,715 passed, 5 skipped, and 1,587 subtests passed.

## Coding update (2026-12-09, Form 709 direct-skip GST)

- Implemented reviewed inter vivos direct-skip calculations for Form 709 Schedule D Parts 1-3. The 2025 lifetime exemption balance and reviewer-confirmed prior use are reconciled with current direct-skip and other allocation totals; each transfer computes the exemption ratio rounded to three decimal places, inclusion ratio, 40% maximum rate, and GST tax.
- GST tax routes to Form 709 Part II line 16 and is included in the Schedule A taxable-gift base. Draft output validates and displays the transfer calculations and totals. The CLI accepts the reviewed Schedule D record.
- Automatic indirect allocations and other Part 2 allocations remain explicit reviewer-supplied amounts. Indirect-skip transfer calculations, ETIP, prior-year allocation history, and desktop entry/bridge remain TODO; this workpaper is not fileable.
- Full main suite: 2,753 passed, 6 skipped, and 1,592 subtests; `compileall` and `git diff --check` passed.

## Coding update (2026-12-09, Form 706 prior-spouse DSUE)

- Implemented Form 706 Part VI Section D lines 1-4 from reviewed prior-spouse records. It orders post-2010 spouse deaths, reports each spouse's portability election and DSUE, totals DSUE applied to lifetime gifts by year, and excludes unused amounts from spouses who died before the last deceased spouse.
- Validates gift-use dates against each spouse's death, the later-spouse cutoff, the current decedent's death, and amounts received. Part II line 9b must reconcile to Section D line 4; draft output prints the reviewed spouse schedule.
- The CLI `--form706` route accepts the reviewed history. Section D desktop entry/bridge and attachment of the prior spouse's Form 706 remain TODO. Verified against the pinned 2025 Form 706 and instructions.
- Focused Form 706, print, CLI, and source checks: 105 passed, 121 subtests. Full main suite: 2,761 passed, 5 skipped, and 1,592 subtests. `compileall` and `git diff --check` passed.

## Coding update (2026-12-09, Form 706 Section D desktop bridge)

- The desktop reviewed-return calculation now carries Part VI Section D lines 3-4 and the spouse detail rows in a JSON-safe reviewed-result field. Part II line 9b and Section C continue to use the reconciled DSUE value.
- Updated the partial-result diagnostic and completion notes to distinguish supported Section D calculation/bridge from the still-missing spouse-history entry screen and prior-return document validation.
- Focused desktop/Form 706 checks: 50 passed, 4 subtests. Full main suite: 2,761 passed, 5 skipped, and 1,592 subtests; `compileall` and `git diff --check` passed.

## Coding update (2026-12-09, Form 709 reviewed-result desktop bridge)

- The desktop reviewed-return path now accepts the full reviewed Form 709 record and carries Part II gift-tax lines, gift-splitting totals, Schedule D Part 2 totals, direct-skip GST, and the complete JSON-safe reviewed result.
- The existing simple donee-entry path remains available. Desktop inputs for tax history, spouse gifts/consent, and GST review are not yet provided; these records can currently be supplied through the reviewed-workpaper contract.
- Focused desktop/Form 709 checks: 119 passed, 13 subtests. Full main suite: 2,762 passed, 5 skipped, and 1,592 subtests; `compileall` and `git diff --check` passed.

## Coding update (2026-12-09, Mississippi corporate taxable income)

- Implemented the ordinary 2025 Form 83-122 line 1-30 arithmetic: federal taxable income, state additions/deductions, nonbusiness adjustment, reviewed multistate apportionment, Mississippi allocations/adjustments, NOL and income exemption.
- Requires the complete reviewed input contract, exact Decimal amounts, an explicit wholly-Mississippi decision or reviewed 0-to-1 apportionment fraction, and a supported NOL deduction. It refuses missing or excess NOL inputs and preserves negative line 30 income.
- Exposed through `--ms-corporate` mode `income`, retaining the existing tax and settlement modes. Source evidence includes the official 2025 Form 83-122 and pinned 83-100 instructions.
- Direct-accounting and construction/mineral Form 83-124 calculations, mixed/combined groups, desktop entry/bridge, and filing remain unsupported.
- Focused Mississippi and CLI checks: 96 passed, 9 subtests. Full main suite: 2,801 passed, 6 skipped, and 1,592 subtests; `compileall` and `git diff --check` passed.

## Coding update (2026-12-09, Form 1040-NR core and settlement)

- Composed the existing Form 1040-NR income/ECI calculation with reviewed lines 12-13c and calculated lines 14-15.
- Supports reviewed itemized deductions or limited India treaty standard-deduction eligibility, reviewed QBI and Schedule 1-A amounts, and estate/trust exemption inputs; refuses unsupported individual exemptions and unconfirmed standard-deduction eligibility.
- Added line 16 tax using the pinned 2025 IRS tax table and qualified-dividend worksheet for Single, MFS, and QSS. Estates/trusts and cases requiring specialized child, parent-election, investment-interest, Schedule D, or income-averaging worksheets are refused.
- Added Form 1040-NR lines 17-38 settlement arithmetic from reviewed Schedule 2/3, Schedule NEC, withholding, payment, refundable-credit, refund/carryforward and penalty amounts. Checks reserved line 27, the nonrefundable-credit cap, and complete allocation of the line 34 overpayment.
- Exposed through `--form1040nr` modes `taxable_income` and `return`; income-only mode remains supported. Results cite the official 2025 form/instructions and include pinned tax-table hashes. All results remain explicitly non-fileable.
- Focused Form 1040-NR chain and CLI checks: 99 passed, 9 subtests. Full main suite: 2,816 passed, 5 skipped, and 1,592 subtests; `compileall` and `git diff --check` passed.
- Deduction/tax/settlement entry screens, detailed credits/Schedule NEC workpapers, payment-source adapters, treaty claims, official print/package assembly and filing remain TODO.
