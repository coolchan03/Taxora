# Taxora 1.0.10 release notes

## 1.0.10 (2026-12-24)
- Web: a "What did you have in 2025?" step, then only those screens, with Back and Next.
- Web and Android: filing status and yes/no choices are drop-downs; dependents are entered one row each; Form 1040 shows the usual personal details first and folds rarely used boxes away.
- Web: an address or bookmark ending in #clients now opens the Return screen instead of the old client screen.
- Web: an update can no longer keep the previous version's files from the browser cache.

## 1.0.9 (2026-12-24)
Tax year 2025 federal remains the supported scope.

- Web: made for one person. Choose the tax year and return type and start, with no client number or password. Save downloads your file, with a password only if you want one, and can make the PDF. Nothing is kept in the browser.
- Windows and Android: no change in behaviour.

## 1.0.8 (2026-12-24)
Tax year 2025 federal remains the supported scope.

- Web: spreadsheet entry and live preview of the draft form pages.
- Android: pages stay clear of camera cutouts.
- More state and local calculations and printing, including business, fiduciary, part-year and nonresident returns in several states. State returns stay switched off and unreviewed.
- State print: a ratio of exactly 1.000 keeps its decimals.

## 1.0.7 (2026-12-23)
Tax year 2025 federal remains the supported scope.

- Security (Android): the 1.0.6 APK was debuggable, so someone with the unlocked phone and a USB cable could read an open client. Fixed; replace 1.0.6.
- Windows entry: spreadsheet area for W-2, 1099-R, stock and asset sales, 1099-INT, 1099-DIV, 1099-NEC, K-1s, dependents, rentals and depreciation assets.
- Windows: live preview of the draft form pages beside the entry screen.
- Windows: Ctrl+O and Ctrl+F work; a client can be selected from the keyboard; captions are no longer cut off.
- Android: Back returns to the previous screen.
- 21 more supporting 2025 forms can be entered and printed (no calculation from those screens yet).
- More 2026 calculations. More state schedules, credits, nonresident returns and printing (states stay switched off).
- Each build is now started and driven on Windows and on an Android emulator before release.

What is missing and why: `docs/WHAT_IS_MISSING.md`.

## 1.0.6 (2026-12-23)
First web and Android builds. Tax year 2025 federal remains the supported scope.

- Web app: runs the same engine in your browser; client data stays on the device, password-encrypted.
- Android app: the web app packaged, with no network permission. Never yet run on a phone or emulator.
- Neither has every Windows feature: `docs/WEB_AND_ANDROID.md`.
- Corporate packages with balance-sheet schedules, password change and removal, Form 6765 Section G screen.
- State entry screens, printing for 19 states, some part-year and nonresident returns (switched off).
- More 2026 calculations, printing and screens (review copies only).

What is missing and why: `docs/WHAT_IS_MISSING.md`.

## 1.0.5 (2026-12-22)
**Fixes 1.0.4, which could not open:** it loaded a library the exe did not include. Do not use 1.0.4.

Tax year 2025 federal remains the supported scope. Everything below is partial or unverified unless `docs/WHAT_IS_MISSING.md` says otherwise.

- Scanned pages can be read by a local vision model; values are drafts you approve.
- 63 niche 2025 forms gained entry screens and official-PDF printing; many more calculate.
- 2026: Schedule D gains, Schedule 1-A, Schedule 3-A (from an IRS draft, unverified), more printing.
- 2024 schedules and capital path; 2018-2023 Form 1040 core (no screens or printing).
- State packages, switched off (`TAXORA_STATES=1`); MI, KY, VT, ME, RI, UT use unverified third-party copies.

What is missing and why: `docs/WHAT_IS_MISSING.md`.

Not verified: no screen-by-screen check on Windows; the exe is unsigned.

## 1.0.4 (2026-12-22)
Tax year 2025 federal remains the supported scope. State packages stay inactive unless `TAXORA_STATES=1`.

### Changes since 1.0.3
- Guided fix messages for workpaper errors.
- Encryption hardening, password screen, encrypted client backup and restore.
- Document intake with draft staging; approved values go into Form 1040 lines 1a, 25a, 2b, 3b and Schedule C lines.
- Local MCP server for an AI assistant: read and propose drafts only. Not tested with Atlas's own client.
- 2026 Form 1040 prints as a review copy, not for filing.
- More 2025 niche form calculations (many are not printed or assembled into a return).
- More state work, gated and unsupported.

### Verification
- Full test suite: 5,684 passed; one local reference-manifest check fails in the build container.

### Not verified
- No screen-by-screen check on Windows. The exe is unsigned.
- Real OCR, a local model and Atlas connection are untested.
- Preparer judgment calls in `KNOWN_ISSUES.md` remain open for review.
- Forms 8867, 5472, 8858 and 8938 use 2026 revision copies for 2025 and are marked unverified.

## 1.0.3 (2026-12-22)
Version 1.0.3 is the v1.0 release: tax year 2025, federal only. It is a patch on 1.0.2 and keeps the same scope. State packages stay inactive unless `TAXORA_STATES=1`.

### Changes in 1.0.3
- Judgment calls applied: Virginia 760 uses the rate schedule; Tennessee FAE 170 counts a partial $100 unit as a full unit; Form 6765 uses the December 2024 revision; Form 8829 rounds to whole dollars; Mississippi 84-401 is unchanged.
- Forms 8867, 5472, 8858 and 8938 have no published 2025 revision. They compute from the 2026 reference copies, and every result that uses them is marked unverified (text previews, unverified keys, and a warning cover page in the printed set).
- Print set: page numbers in the manifest; opt-in duplex order with blank filler pages.
- Printed captions for 491 more numbered 2025 fields; 673 numbered fields still show generic "Line N" captions.
- Form 1041: Schedule A wiring, Form 172 Parts I and II (80% limit), Form 172 line 15b on page 1, ESBT S-portion qualified dividends, Schedule I line 14b, and ESBT S-portion NIIT.
- Form 1040 income path: Schedule 1 line 15 comes from the Schedule SE result when supplied; hand-entered line 15 is refused.
- Form 1040-NR: Schedule NEC 183-day count from Schedule OI; Schedule P Part I and pairing.
- Form 1065: preparer block filled from the return's preparer input; a missing preparer refuses; Schedule B 4a/4b answers refuse (the 2025 form has no 4a/4b statement).
- Form 6765: Section G map for pages 3-4 (computation not built; Section G values refuse).
- Form 1120-H: diagnostic lines 26a-26e route to entry-screen fields.
- Form 1120 Schedule M-3: the pinned 2025 revision is December 2019 (confirmed against the 2025 instructions).
- 2026: Form 8889 computed; Form 8995-A and Schedule A fail closed until the 2026 forms are pinned.
- Guided refusals converted for the v1.0 return paths; refusal audit regenerated.

### Verification
- Full suite on the release commit: failures are environmental only (state gate off in v1.0, tkinter missing in the build container, and gitignored PDFs absent from the test worktrees). Run with `TAXORA_STATES=1` the state tests pass.
- `scripts/release_check.py` and `tests/test_version.py` must pass before tagging.
- Windows workflow: builds the unsigned `Taxora-1.0.3.exe`, smoke-tests `--version`, and attaches it to the release.

### Not verified
- No real-window click-through on Windows. The Windows startup test and screen review are owner steps (`docs/WINDOWS_TEST_CHECKLIST.md`).
- Code signing is not configured; the exe is unsigned.
- Judgment calls remain open for preparer review (`docs/DECISIONS_V1.md`).
- Forms 8867, 5472, 8858 and 8938 use 2026 revision copies for 2025 and must not be relied on until the IRS publishes 2025 versions.
- Form 6765 Section G is not computed.

# Taxora 1.0.2 release notes

## 1.0.2 (2026-12-21)
Version 1.0.2 adds the Track 2-6 reference and print fixes, PR #6 (Form 1041 Schedule A and K-1 charitable deductions) and PR #7 (Form 990, 990-EZ and 990-T core) content, Form 1040-NR Schedule A line 1b phase-down, Georgia Form 500 other-state credit and Schedule 1 wiring, Form 1041 Schedule B derivation, and Form 1120 Schedule C/K printing. It bumps the version and installer spec to 1.0.2. Full suite: 4,988 passed, 0 failed, 19 skipped, 2,173 subtests. Judgment calls listed in `docs/DECISIONS_V1.md` remain unverified. The Windows exe is built by GitHub Actions; Android is not built or published.


## 1.0.1 (2026-12-19)
Version 1.0.1 adds 2026 Schedule EIC filer/child tests (`taxora/schedule_eic_2026.py`) and 2026 Form 6251 AMT (`amt_2026`, with 50% exemption phase-out, 2026 thresholds and Part III amounts) to `form1040_from_data(tax_year=2026)`, with the AMT routed to Schedule 2 line 2. MFS Form 6251 line 4 above $640,200 is refused until the 2026 instructions are posted. It also bumps the Windows build and installer spec to 1.0.1. The Windows installer build is run by GitHub Actions; it is not built or run in this environment.

## 1.0.0 (2026-12-19)
Version 1.0.0 carries the 0.8.0 draft work plus the 2026-12-19 remaining-work pass (Form 6765 map, Form 4562 Part VI and Section C, full 1120-S K-1 allocation, Form 4797 section 291, autosave and revision restore, and print/state updates). It also includes the UI/UX and release audit fixes: QSS QBI thresholds for 2024/2025, the 2026 coverage registry entries, the workspace theme/shortcut/search/autosave/close-guard polish, and refreshed synthetic K-1 fixtures. The Windows installer build is run by GitHub Actions; it is not built or run in this environment.

## 0.8.0 (2026-12-18)
Draft for review, not filing-ready. Merges the 2025 v1 work to `main`: 1040, 1065, 1120 and 1120-S calculation chains and
schedules, hand-captioned entry screens for every mapped form, PDF printing on the official forms (government, client and
preparer copies), per-partner and per-shareholder K-1 printing, Form 4562 later recovery years, the blank-form library,
and a GitHub Actions build of the Windows exe. The app no longer requires the D: or P: drive. What is left is listed in
`REMAINING_WORK.md`.

## 0.1.0

Foundation release. Version is defined once in `taxora/__version__.py`.

- Deterministic tax calculation foundation with exact decimal money.
- Import validation, audit history, and diagnostics modules.
- Windows launcher `Launch_Taxora.cmd` reads the version from `taxora/__version__.py`.
- Installer spec `packaging/taxora-0.1.0.spec` (PyInstaller). Not built or run in this release.
