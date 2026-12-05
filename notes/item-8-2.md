# Item 8.2 — Form 990 family (exempt organizations): status

Status: **UNVERIFIED — stopped before implementation.**

## What was attempted
- Required pinned source: printed 2025 Form 990 and its instructions (irs-prior).
- Local copies: none found. `references/federal/irs/2025/` does not exist. Federal_Tax_Library search for `*990*` (depth 4) returned nothing.
- Registry: `registry/reference_sources.json` lists form 990 revision years 2021–2025 but holds no local file path or pinned checksum for the 2025 Form 990 or its instructions.
- Remote: `https://www.irs.gov/pub/irs-prior/f990--2025.pdf` returned HTTP 200 (application/pdf, ~771 KB). Text extraction via the fetch tool produced only raw PDF binary. The saved copy could not be rendered or text-extracted in this environment (`pdftoppm` / poppler is not installed).

## Consequence
Part I line values (revenue, expenses, net assets) and Part IX functional expense column totals cannot be pinned to the printed form. Per the task rule (never fabricate values; if unreadable, mark unverified and stop), no `taxora/form990_core.py` and no tests were written. No line numbers, labels or amounts were assumed.

## Unblock options
1. Install poppler-utils (or an equivalent PDF text extractor) so the saved IRS PDF can be read, then resume: read Part I lines 8–19 and Part IX column totals, pin them in a registry entry, then write failing tests first (TDD).
2. Or place the printed 2025 Form 990 and instructions under `references/federal/irs/2025/` with a registry pin, and resume.

## Out of scope for this increment (unchanged)
Schedule A, Schedule B and Form 990-EZ / 990-PF must be refused by the core module when built.

No git operations were performed. COMPLETION_CHECKLIST.md and PROGRESS.md were not edited.
