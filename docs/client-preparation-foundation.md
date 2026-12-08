# Native client preparation foundation

## Implemented

The native Windows client now uses the same deterministic calculation runtime as the command-line tools. One client and tax-year context connects navigation, dense data entry, the live preparation worksheet, diagnostics, source details, revision history and backups. The selected UI UX Pro Max design is retained under design-system/taxora.

The client workspace provides permanent client identity and numbers, editable client codes and assignments, explicitly synthetic demonstration clients, new annual drafts, and safe identity transfer between existing years. Draft saving runs in a worker, coalesces edits, uses expected revisions, preserves edits after failures, and requires review for conflicting fields. Calculation evidence is produced from the saved batch's own inputs.

The storage implementation uses a SQLite-backed .taxora file with transactional draft/history updates, exact JSON validation, hashes, consistency-checked exclusive backups, and protected identity. Return-session acknowledgement comparison distinguishes JSON types. Rebase cannot remove or silently change an established form. Metadata submission changes only edited fields, so an unrelated external change is preserved.

The window has light/dark themes and selectable accents. The worksheet follows the installed form's reading order and retains line identities and calculation evidence. Enter navigates from a result to an input; focus reveals scrolled inputs. F6 targets the visible Worksheet, Source detail or Diagnostics tab. Navigation and entry panes wait for mapped geometry and remain usable at the tested compact size.

## Verification

| Check | Observed result |
|---|---|
| Integrated calculation/import/core suite | 42 passed, no failures, errors or skips |
| Integrated pure client-session and worksheet suite | 36 passed, no failures, errors or skips |
| Final real-window verification | 131 checks passed; no error dialogs |
| Window sizes | 1280 x 820 in light/dark; 1000 x 680 compact |
| Visual review | All three own-window captures inspected and approved |
| Final visual-run data preservation | Saved input values, client metadata and revision unchanged |
| Native launcher | Launch_Taxora.cmd --version returned Taxora 0.1.0 foundation with exit 0 |

The final report finished at 2026-12-01T05:42:20.521589+00:00. Its SHA-256 is 525c37c97210727835bd9c78c09559ba7b1ea93a2ec80e5a8f97cfd0110459cf. It records the exact four runtime source hashes, measured bounds, screenshots and check names. Screenshots capture only the verification process's own HWND using PrintWindow.

The earlier functional run separately verified actual entry edits, recalculation, background autosave, read-back from the real .taxora file, JSON persistence of calculation results, duplicate client-number rejection, preservation of existing demonstration edits, and source-inspector refresh. That run subsequently exposed a focus/layout defect. Its failed report was retained; focused v3/v4 checks verified the corrected layout and navigation. The final visual run reused the existing synthetic data without financial edits.

The 36-test numeric-label case first reproduced one failure, then passed after correction. Independent review closed the form-identity and unrelated-metadata-overwrite findings.

Fresh integrated verification on the materialized foundation source completed at 2026-12-01T07:02:22.346342+00:00: 42 core tests in 0.173013 seconds and 36 session tests in 0.041365 seconds, with no failures, errors, skips, expected failures or unexpected successes. Imported runtime paths and source hashes were checked before and after execution. The final preflight required no source changes.

Both long-running storage suites finished naturally. The original 23-case run exited 1 after 10,943.858 seconds; the current 24-case run exited 1 after 9,834.926 seconds. Each reported one failure and one cleanup error in the old concurrency test. The current run's other 23 cases passed. Both tracebacks identified the same 20-second worker-liveness assertion followed by WinError32 cleanup while a worker still held the synthetic database.

The corrected concurrency case passed separately against the unchanged runtime: one test in 529.131 seconds, exit 0. It owns worker lifetime through connection closure. The observed path was `retried_after_busy`: a genuine SQLite busy result was followed, after both connections closed, by an actual `VersionConflict` for the same stale payload and expected revision. The persisted winner and complete two-revision history matched exactly. This result does not claim to exercise the direct simultaneous-conflict path.

Independent code review accepted the correction. Exact promoted bytes and AST equality of the other 23 test methods were verified in both worktrees; the original raw test source and failure evidence remain retained. **No clean full storage-suite rerun after promotion is claimed.** See [storage verification](storage-verification.md) and the [machine-readable record](../registry/storage-verification.json) for the three run scopes, hashes and promotion details.

## Use

From the foundation runtime directory:

~~~text
D:\AI Projects\Taxora-Workspaces\foundation
~~~

Run the native preparation workspace:

~~~bat
Launch_Taxora.cmd --demo
~~~

The default workspace is .artifacts/clients under the source directory. The demonstration is clearly synthetic and preserves edits when reopened. An explicit --workspace must remain on P: for this project.

Calculation and proposal tools remain available:

~~~bat
python -B -m taxora --calculate examples\1120h-2024-synthetic.json
python -B -m taxora --prepare-import examples\aera-synthetic.json --company-id synthetic-company-001 --year 2024
~~~

The first command returns exit 2 while filing-blocking diagnostics remain. The import command creates a review proposal and does not post financial entries.

## Boundaries

Only partial 2024 federal 1120-H arithmetic is implemented. The displayed worksheet is not a government PDF. Qualification, limitations, required supporting forms, complete return status and filing authorization remain blocking. No unsupported year or return is treated as complete.

This foundation is for synthetic development data. Encryption, access control, password/key recovery, encrypted backups, real-client release, document intake, official return packages and electronic filing remain separate implementation gates.

Client metadata has no same-field compare-and-swap policy yet. Current storage holds one working draft per client/year; future jurisdictions, short periods and amended or superseding returns need the explicit return-instance migration specified by the accepted [return-instance storage decision](decisions/return-instance-storage.md). That decision selects separately indexed return versions, per-return revision checks and a lossless legacy archive; its v2 schema and migration are not implemented. Draft revisions are edit history, not amendment identities.

Source hashes and scoped verification are recorded in registry/client-foundation-verification.json. Test fixtures, client files, captures and raw evidence remain outside published source control.
