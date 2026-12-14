# Taxora

Taxora is a professional tax-preparation application under active development. The current foundation provides a deterministic calculation core, a multi-year client-container design, explicit coverage diagnostics, and a draft Aera import-review boundary.

**Current development data is synthetic only. No complete return is ready for filing.**

## Project locations

- Canonical checkout: `P:\AI Projects\Taxora`
- Foundation worktree: `P:\AI Projects\Taxora-Workspaces\foundation`
- Upstream archives and build evidence: canonical `.artifacts\upstream`
- Official references and Excel1040 originals: canonical `references`

Project source, references, workspaces and retained build artifacts are stored on P:. Continuation runners explicitly bind temporary directories and package caches to P:; an earlier Cameron pip log records a temporary C: wheel-cache path, preserved and documented in PROGRESS.md. Acquisition uses pinned revisions and provenance records. Binaries, client files, downloaded references, and upstream workspaces are excluded from published source.

## Current calculation coverage

The implemented package is **2024 / US / 1120-H / version 0.1.0**, with partial arithmetic coverage. It calculates nonexempt income and directly connected deduction totals, the specific deduction, income tax using the selected association type, entered credits and recapture, payments, amount owed, and overpayment.

It does not establish section 528 eligibility, all deduction or credit limitations, supporting-form completion, state/local obligations, official government output, or filing authorization. Those gaps remain blocking diagnostics. Unsupported forms and years never reuse another year's rules.

`registry/coverage.json` records target coverage for 2010 onward. State/local family rows are development targets, not assertions that each tax exists or a complete inventory of all jurisdictional forms. Reference acquisition and tax-calculation coverage are separate.

## Run the calculation and review tools

Python 3.13 is the verified host runtime. Core calculation and import validation use the standard library.

From the foundation worktree:

```bat
python -B -m unittest discover -s tests -q
python -B -m taxora --coverage --year 2024 --form 1120-H
python -B -m taxora --calculate examples\1120h-2024-synthetic.json
```

A calculation prints JSON with monetary lines, diagnostics, dependency traces, input sources, required attachments, and package/input fingerprints. Exit code 2 means blocking diagnostics remain; it does not mean the arithmetic command failed. Exit code 1 reports invalid command input or an I/O error.

Every amount must be a decimal string, or an exact whole-dollar integer. Floats, booleans as money, scientific notation, duplicate JSON object keys, and nonfinite numbers are rejected. Missing monetary inputs remain missing; they are never silently treated as zero.

For an Aera export proposal:

```bat
python -B -m taxora --prepare-import examples\aera-synthetic.json --company-id synthetic-company-001 --year 2024
```

This prints a source-preserving review proposal and performs no posting. It checks selected company/year, supported schema/currency/basis, balanced exact amounts, account/split identities, and repeated content when the API is supplied accepted-import history. Book depreciation remains a book workpaper.

## Client container and professional UI

The storage module uses one SQLite-backed `.taxora` file for one permanent client/entity and its years. Annual drafts use transactions, optimistic revision checks, history, and consistent backups. Identity transfers preserve existing target information and do not automatically transfer financial amounts or carryforwards backward.

An opt-in schema-v2 provider now adds independently versioned return instances within that same permanent client identity, explicit period/filing relationships, immutable histories and lossless v1 migration into a separate review candidate. The native application continues to use v1. See [storage-v2.md](docs/storage-v2.md) for the API, migration command and point-in-time source reconciliation; [verification evidence](docs/storage-v2-verification.md) records exact results and limits.

The native client is integrated. Run `Launch_Taxora.cmd --demo` from the source directory to open a clearly synthetic preparation workspace. It includes client/year navigation, dense entry, live calculations, source details, diagnostics, coalesced autosave, revision history, identity transfer, and backups. The form display is a preparation worksheet, not an official government-form PDF.

The integrated core/session checks passed 42 and 36 tests respectively. The final native-window verification passed 131 visual-only checks in light, dark and compact views. Both historical real-file storage runs failed the old concurrency harness; the current run's other 23 cases passed, and the corrected concurrency case passed separately. No clean post-promotion full storage-suite rerun is claimed. See `docs/client-preparation-foundation.md`, `docs/storage-verification.md` and their machine-readable records for the exact scope.

Real-client use remains gated on reviewed encryption, access control, key recovery, encrypted backups, and sensitive temporary-file handling. There is no pretend password or encryption control in this foundation.

## UI UX Pro Max

The pinned skill is installed locally at `.claude/skills/ui-ux-pro-max`. Its original scripts and CSV data execute from a SHA-256-verified, read-only source ZIP. The local wrapper provides Windows/exFAT-compatible creation of new design files without overwriting existing ones.

The reviewed decisions are saved in:

- `design-system/taxora/MASTER.md`
- `design-system/taxora/pages/preparation.md`

The accounting profile is adapted to a dense native desktop workflow: one client/year context, restrained colors, Segoe UI/Consolas, keyboard access, clear focus, light/dark themes, and no animation or decorative dashboards.

## Architecture and release gates

- `docs/architecture.md`: runtime, package, storage, import, document, AI, and filing boundaries.
- `docs/milestone-gates.md`: evidence required for each production milestone.
- `docs/aera-import-boundary.md`: implemented proposal checks and unfinished exporter/posting contracts.
- `docs/storage-design.md`: implemented storage behavior, recovery, and security limits.
- `docs/decisions/return-instance-storage.md`: target return-instance architecture and explicitly deferred fact/dependency workflows.
- `docs/decisions/return-instance-storage-v2.md`: implemented synthetic v2 persistence and migration boundary.
- `docs/storage-v2.md`: opt-in API/CLI and source reconciliation; native UI remains v1.
- `docs/storage-v2-verification.md`: current v2 test evidence, review findings and remaining limitations.
- `docs/storage-verification.md`: failed historical harness runs, the separately passing correction, and exact evidence.
- `PROGRESS.md`: actual implementation, test evidence, changed files, pending jobs, and blockers.

Upstream engines are independent research and test references. They are not combined into Taxora's production calculation runtime. No passing test count or downloaded reference automatically upgrades a return to complete.

## Supplemental upstream execution

The unchanged Cameron OpenTaxEngine sample run exposed exact sample failures and a filing-status mismatch. See docs/cameron-smoke-20261201.md for the completed supplemental evidence; full candidate installation/build results remain separate.

## Reference library evidence

[Reference acquisition coverage](docs/reference-coverage.md) and the [artifact registry](registry/reference_sources.json) preserve the completed 2026-12-01T04:29:32.055573+00:00 snapshot: 22 Excel1040 files, 155 IRS documents and 114 selected Louisiana/Mississippi documents. Main workbooks cover 2010-2025; the 2026 forecast is separately labeled. All 22 workbooks were rehashed, within 56 retained-artifact checks. The complete PDF corpus was not independently rehashed.

This is acquisition evidence, not implemented tax coverage or a nationwide completed collection. The full originals remain outside Git on P:. The [export verification record](registry/reference-export-verification.json) distinguishes the completed data review from the separate export-helper safety-test workflow.

## License

Taxora is free and open-source software under the GNU General Public License, version 3 or (at your option) any later version. See [LICENSE](LICENSE). Each upstream project keeps its own license; the license notes in `docs/upstream-evaluation.md` and `third_party/` still decide what may be reused.
