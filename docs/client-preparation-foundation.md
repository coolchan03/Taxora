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

The long-running 23-test original and 24-test current real-file storage suites remain separate evidence. The original run has now emitted both FAIL and ERROR for test_simultaneous_writers_do_not_lose_updates and continued to its last test; its final traceback and exit were not yet observed. The current run has passed path-extension validation and is running the reordered-JSON-keys case, with no failure observed so far. Neither is a completed passing suite.

Read-only review found that a 20-second join assertion can leave another worker active when registered temporary-directory cleanup begins. The concurrency method is the same in both source versions. This is a concrete test-lifetime weakness, but its responsibility for the observed failure/error and any production storage defect remain unestablished until the traceback is available. Neither job was stopped or duplicated, and no speculative source fix was applied. The latest scoped observation is in registry/client-foundation-verification.json.

## Use

From the foundation runtime directory:

~~~text
P:\AI Projects\Taxora-Workspaces\foundation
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

Client metadata has no same-field compare-and-swap policy yet. Current storage holds one working draft per client/year; future jurisdictions, short periods and amended or superseding returns need the explicit return-instance migration described in docs/storage-design.md and docs/architecture.md. Draft revisions are edit history, not amendment identities.

Source hashes and scoped verification are recorded in registry/client-foundation-verification.json. Test fixtures, client files, captures and raw evidence remain outside published source control.
