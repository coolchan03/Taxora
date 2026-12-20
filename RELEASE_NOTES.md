# Taxora v1.0.1 (tax year 2025 and work-in-progress 2026)

Version 1.0.1 of Taxora. **Not filing-ready and not a signed installer.** Every figure must be reviewed by a preparer before use. Unsupported paths fail closed.

## Changes in 1.0.1

- Added 2026 Schedule EIC qualifying-child tests and EIC Steps 1, 3 and 4 (`taxora/schedule_eic_2026.py`), wired into `form1040_from_data(tax_year=2026)`.
- Added 2026 Form 6251 AMT (`taxora/amt_6251.py` and `taxora/year_rules.py`): exemptions $90,100 / $140,200 / $70,100, 50% phase-out over $500,000 / $1,000,000 / $500,000, 26/28% bracket $244,500 / $122,250 with $4,890 / $2,445 subtraction, Schedule 1-A line 43 in line 1a, and 2026 Part III line 19/25 amounts. AMT feeds Schedule 2 line 2, and with AMT and Schedule 2 line 17 and line 18. MFS line 4 above $640,200 is refused because the final 2026 instructions are not posted.
- The version and installer spec are now 1.0.1 (`packaging/taxora-1.0.1.spec`). GitHub Actions builds the unsigned Windows exe and attaches it to the release.

## Scope

- Tax year 2025 federal forms 1040, 1065, 1120 and 1120-S with their schedules and supporting forms (exact-decimal calculations, hand-checked synthetic tests). Partial 2024 support and a first-pass 2026 individual path are included and fail closed on unbuilt items.
- Printing: government/client/preparer copies, a print set ordered by IRS attachment sequence, and PDF field maps for official forms. Form 8949 sheets and per-partner/per-shareholder K-1s print as repeated forms; calculation results flow onto entry screens and into the print set.
- Storage: single `.taxora` SQLite file per client with hash-chained audit history, backup and restore. Real client data is allowed without encryption in this version (explicit acknowledgement required).
- Diagnostics panel, entry screens for every mapped form, and a Windows Tk workspace with client/year navigation, form search, dense entry, live calculations, autosave with a close guard, revision restore, Light/Dark themes, keyboard shortcuts, diagnostics, print, backup and audit views.
- State returns: Alabama, Mississippi, Georgia, Florida, Tennessee, North Carolina, South Carolina, Virginia, West Virginia, Arkansas. Resident individual returns and selected entity lines only (see `KNOWN_ISSUES.md`).
- Also included from earlier work: 1040-NR, 1041, 990-family, 706/709 and partnership withholding/audit modules (partial; see below).

## Fixes carried from 1.0.0

- Fixed the 2024/2025 QSS QBI simplified threshold in `form1040_from_data.py`.
- Added the five missing 2026 partial coverage-registry entries and updated coverage tests.
- Refreshed the workspace and entry-screen UI: branded header/status/sidebar, active navigation, themed controls, form search filter, selected-form title, keyboard shortcuts (Ctrl+N/O/F/S, F6/Shift+F6, Ctrl+1..7), autosave, close guard, restore overwrite prompt, and styled error handling.
- Fixed the Form 709 donee screen enable/disable logic and removed dead return-entry code.
- Added the missing Schedule K lines to the synthetic S-corporation allocation and linked K-1 example chains, with recomputed digests.
- Windows packaging: windowed PyInstaller build with icon, bundled corporate rule packages, a safe launcher for windowless streams, and a workflow that checks the release tag, runs focused tests, smoke-tests the exe and attaches it to the release.

## Verification

- 2026 focused suites (`test_schedule_eic_2026`, `test_schedule_eic_2025`, `test_year_2026_from_data`, `test_year_2026_individual`, `test_amt_6251`, `test_form1040_from_data`, `test_version`, `test_release_check`, `test_regular_tax_cli`): see `PROGRESS.md` for the recorded pass counts.
- `python -B scripts/release_check.py`, `python -B -m compileall -q taxora packaging scripts tests` and `git diff --check` passed locally.
- 1.0.0 full suite (with Tk under Xvfb): 4,906 tests, 0 failures, 0 errors, 15 skipped. The 1.0.1 changes were checked with the focused suites, not a full rerun.

## Not verified

- **The Windows exe is built by GitHub Actions, not in this environment.** The workflow runs on `windows-latest` and smoke-tests startup with `--version`. A real-window click-through on Windows and optional code signing still need the owner.
- Field-map captions on entry screens are machine-read from printed words and are advisory. Pages not visually inspected are refused for printing.
- Several judgment calls need a check before client use: Mississippi 84-401 carryover reading, Virginia 760 table-versus-schedule, Tennessee FAE 170, Form 6765 (built from the Dec 2024 revision), Form 8829 rounding. See `KNOWN_ISSUES.md`.

## Not included

- E-filing and Aera integration (deferred indefinitely). Encryption (v1.1). A full tax year 2026 (v1.1) and earlier years (v1.4/v1.5). Niche forms for 2025 are partly present (v1.2).
- Sources that could not be obtained are listed in `BLOCKED_SOURCES.md`: Forms 8805, 8813, 4972, 1045, 1139, 8867, 8379, 5472, 8858, 8938, Schedule R, 990 Schedules J/L, Kentucky 740, Oklahoma 511, Georgia 600S/600, Alabama 20C. Form 8980 and 706 Schedule P are deferred.
- State part-year/nonresident returns, additions and subtractions, credits, and most state pass-through and corporate returns (after v1).
