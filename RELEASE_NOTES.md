# Taxora v1.0.22

- **Education credits** on Form 1040 filing copies: Form 8863 (one student page each, up to four students) and Schedule 3. For 2026 only the nonrefundable credit can be printed, because the refundable part needs Schedule 3-A, which the IRS has not posted.

**Before you use it**
- The 2026 instructions for Forms 1040 and 8863 were not posted on 2027-01-02. Check 2026 copies against them before mailing.
- No tax professional has reviewed any rule or printout. Check every page before you approve, sign or mail it.
- The Android APK is debug-signed. It may not install over an earlier copy, and uninstalling deletes the clients stored on the phone: export them first.

# Taxora v1.0.21

- **Married filing separately** on Form 1040 filing copies, for tax years 2025 and 2026. No earned income credit, student loan deduction or senior deduction on a separate return; community property splitting is not figured.

**Before you use it**
- The 2026 Form 1040 instructions were not posted on 2027-01-02. Check 2026 copies against them before mailing.
- No tax professional has reviewed any rule or printout. Check every page before you approve, sign or mail it.
- The Android APK is debug-signed. It may not install over an earlier copy, and uninstalling deletes the clients stored on the phone: export them first.

# Taxora v1.0.20

- **Tax year 2026 self-employment:** Form 1040 copies now include one profitable business (Schedules C, SE and 2, Form 8995), with the 2026 social security wage base and the new $400 minimum business deduction.

**Before you use it**
- The 2026 Form 1040 instructions were not posted on 2027-01-02. Check 2026 copies against them before mailing.
- No tax professional has reviewed any rule or printout. Check every page before you approve, sign or mail it.
- The Android APK is debug-signed. It may not install over an earlier copy, and uninstalling deletes the clients stored on the phone: export them first.

# Taxora v1.0.19

- **Tax year 2026 Form 1040 copies** now cover filers 65 or older (standard deduction addition and the senior deduction on Schedule 1-A), educator expenses and student loan interest.

**Before you use it**
- The 2026 Form 1040 instructions were not posted on 2027-01-01. Check 2026 copies against them before mailing.
- No tax professional has reviewed any rule or printout. Check every page before you approve, sign or mail it.
- The Android APK is debug-signed. It may not install over an earlier copy, and uninstalling deletes the clients stored on the phone: export them first.

# Taxora v1.0.18

- **Tax year 2026 Form 1040 filing copies** on the official 2026 forms: single, joint and head of household; wages, interest, dividends, pensions, IRA, Social Security, unemployment and stock sales; standard deduction; up to four dependents.
- Not yet for 2026, and refused with the reason: earned income credit, refundable child credit and itemizing (the IRS has not posted Schedule 3-A or Schedule A), self-employment, adjustments and the age-65 deduction.

**Before you use it**
- The 2026 Form 1040 instructions were not posted on 2027-01-01. Check 2026 copies against them before mailing.
- No tax professional has reviewed any rule or printout. Check every page before you approve, sign or mail it.
- The Android APK is debug-signed. It may not install over an earlier copy, and uninstalling deletes the clients stored on the phone: export them first.

# Taxora v1.0.17

- **1040 filing copies** now cover one profitable self-employment business (Schedules C and SE, Form 8995), educator expenses and student loan interest.

**Before you use it**
- No tax professional has reviewed any rule or printout. Check every page before you approve, sign or mail it.
- The Android APK is debug-signed. It may not install over an earlier copy, and uninstalling deletes the clients stored on the phone: export them first.

# Taxora v1.0.16

- **Fixed:** the 1040 engine charged itemized 2025 returns a wildly overstated alternative minimum tax. If you prepared one with 1.0.15 or earlier, prepare it again.
- **1040 filing copies** now cover the earned income credit (Schedule EIC), unemployment, itemized deductions (Schedule A) and simple stock sales (Schedule D).

**Before you use it**
- No tax professional has reviewed any rule or printout. Check every page before you approve, sign or mail it.
- The Android APK is debug-signed. It may not install over an earlier copy, and uninstalling deletes the clients stored on the phone: export them first.

# Taxora v1.0.15

More of the app works without writing files by hand, and more returns can be mailed.

- **Fill in a simple 1040 on screen** in the Windows, web and Android app.
- **1040 filing copies** now cover head of household, up to four dependents (child tax credit and Schedule 8812), age 65 or blind (with the Schedule 1-A senior deduction), pensions, IRA distributions, Social Security and Schedule B.
- **1120-S filing copies**, including Schedules K-1 and Section 199A statements.
- **Web and Android:** read W-2 and 1099 PDFs that contain text and approve each value into a saved client; the HOA 60% and 90% tests; restore a desktop key-file backup.

**Before you use it**
- No tax professional has reviewed any rule or printout. Check every page before you approve, sign or mail it.
- The Android APK is debug-signed. It may not install over an earlier copy, and uninstalling deletes the clients stored on the phone: export them first.
- 2026 has no filing copies (the IRS had not posted the 2026 instructions on 2027-01-01). There is no e-filing. State business returns print amounts only; you add the header.

See `docs/release-notes.md`, `docs/FEATURES.md` and `docs/FILING_COPIES.md`.

# Taxora v1.0.14

Filing copies you can mail, for simple returns, after you check and approve them: federal 1040 (single or married filing jointly), 1065, 1120, 1120-H, Mississippi 80-105, Louisiana IT-540 and any 2025 state form with a print map. New "Filing copies" window in the Windows app and screens in the web and Android app; the return is still a JSON file (state forms can be typed in the web app). Fixes four crashes found by a code audit. The full Android app is now named "Taxora".

**Before you use it**
- No tax professional has reviewed any rule or printout. Check every page before you approve, sign or mail it.
- The Android APK is debug-signed. It may not install over an earlier copy, and uninstalling deletes the clients stored on the phone: export them first.
- 1120-S prints drafts only. 2026 has no filing copies. There is no e-filing.

See `docs/release-notes.md`, `docs/FEATURES.md` and `docs/AUDIT_2026-12-30.md`.

# Taxora v1.0.13

Form 8813 (tax year 2026), Form 8980 workpaper and review copy, Forms 8985/8986 official XFA fill, Schedule R-1 source reading, Pennsylvania 2025 fixed-asset workpaper, fail-closed Android release signing, and 2010-2017 Schedule D/Form 8615/credits. Also includes Form 706 Schedule P, Form 1120-L Schedule M-3, 1065 K-2/K-3 Parts V-XIII printing and audit/caption fixes. Release 1.0.13 includes a debug-signed web-wrapper APK because owner signing secrets are absent; it cannot update an owner-signed install in place. No return is filing-ready. See `docs/release-notes.md`.

# Taxora v1.0.12

More 2025 niche sources and printers (1065/1120-PC/1120-F M-3, 990 Schedule R official PDF, listed-property disposals), 1065 K-2/K-3 Parts V-VI pages, the 2010-2017 core Form 1040 engine and prior-year 2018-2024 additions. Browser draft/recovery fixes: autosave works with Live preview closed, pending autosaves cannot block revision restore, and automatic snapshots do not create saved revisions. Release assets include Windows exe, web zip and a debug-signed web-wrapper APK (owner signing secrets absent). No return is filing-ready. See `docs/release-notes.md`.

# Taxora v1.0.11

Resident state previews for 2025, more 2026 provisional calculations and stricter state draft checks. See `docs/release-notes.md`.

# Taxora v1.0.10

Reliability fixes from the 2026-12-24 audit for the web, Windows and Android apps: row-limit guard and undo/redo in the web grid, revision-aware saving and previews, dynamic year header, draft and not-for-filing status, desktop header and grid limit fixes, and Android 1.0.10. See `docs/release-notes.md`.

# Taxora v1.0.9

See `docs/release-notes.md`.

# Taxora v1.0.8

See `docs/release-notes.md`.

# Taxora v1.0.7

See `docs/release-notes.md`.

# Taxora v1.0.6

See `docs/release-notes.md`.

# Taxora v1.0.5

Fixes the 1.0.4 startup crash. See `docs/release-notes.md` and `docs/WHAT_IS_MISSING.md`.

# Taxora v1.0.4

See `docs/release-notes.md` for the list of changes since 1.0.3.

# Taxora v1.0.3 (tax year 2025 and work-in-progress 2026)

Version 1.0.3 is the v1.0 release: tax year 2025, federal only. It is a patch on 1.0.2. See `docs/release-notes.md` for the full list of changes and the verification and not-verified sections.

**Not filing-ready and not a signed installer.** Every figure must be reviewed by a preparer before use. Unsupported paths fail closed.

# Taxora v1.0.2 (tax year 2025 and work-in-progress 2026)

Version 1.0.2 of Taxora. **Not filing-ready and not a signed installer.** Every figure must be reviewed by a preparer before use. Unsupported paths fail closed.

## Changes in 1.0.2

- Track 1-6 work from PR #11: pinned 2025 federal references and Mississippi sources, Form 4562 Part VI and Section C wiring, S corporation section 291 wiring, Form 1120 Schedule M-3 map and placement, Form 1065 statement pages, 118 checked PDF captions, Tk autosave wiring and HOA diagnostics jump.
- PR #6: Form 1041 Schedule A charitable deduction, K-1 charitable deduction, and Schedule B lines 2, 4 and 5 derivable from the Schedule A result.
- PR #7: Form 990 core Parts I and VIII-XI, Schedule A (Form 990) Parts II-III, Form 990-EZ core, and Form 990-T with Schedule A.
- Form 1040-NR Schedule A line 1b phase-down: 30% of line 11b over $500,000 ($250,000 married filing separately), floor $10,000 ($5,000 married filing separately), with the married-filing-separately limit halved.
- Georgia Form 500 line 9 can use Schedule 1 inputs, and line 18 can use the other-state credit worksheet.
- Form 1120 Schedule C (page 2) and Schedule K (pages 4-5) now print in the official PDF set from the calculated Schedule C and reviewed Schedule K values.
- Version and installer spec are 1.0.2 (`packaging/taxora-1.0.2.spec`). GitHub Actions builds the unsigned Windows exe on tag `v1.0.2` and attaches it to the release.

## Verification

- Full suite on `main` before the release bump: **4,988 passed, 0 failed, 19 skipped, 2,173 subtests passed**.
- `scripts/release_check.py` passed after the version bump.
- Windows workflow: builds `Taxora-1.0.2.exe` on a Windows runner, smoke-tests `--version`, and uploads or creates the GitHub release.

## Not verified

- **No real-window click-through on Windows has been done.** The Windows workflow smoke-tests startup only. Code signing is deferred.
- **Seven judgment calls remain open for preparer review** (plain-language explanations in `docs/DECISIONS_V1.md`): Mississippi 84-401 carryover reading, Virginia 760 table versus rate schedule, Tennessee FAE 170 "major fraction", Form 6765 Dec 2024 revision, Form 8829 rounding, Form 4562 Tables 2-4 image-read amounts, and Form 6781 40/60 split cent rounding.
- Field-map captions on entry screens are machine-read and advisory. Some pages are geometry-only and refused for printing by default.
- Missing pinned PDFs remain as named blockers in `BLOCKED_SOURCES.md` (`f8979.pdf`, `i8979.pdf`, and AR/SC/TN/WV state pins). Those forms stay refused or partial.
- Android is not built or published. The app is a Tkinter desktop application; there is no Android UI, SDK setup or signing/publishing key in this repository.

## Scope

- Tax year 2025 federal forms 1040, 1065, 1120 and 1120-S with their schedules and supporting forms (exact-decimal calculations, hand-checked synthetic tests). Partial 2024 support and a first-pass 2026 individual path are included and fail closed on unbuilt items.
- Printing: government/client/preparer copies, a print set ordered by IRS attachment sequence, and PDF field maps for official forms. Form 8949 sheets and per-partner/per-shareholder K-1s print as repeated forms.
- Storage: one `.taxora` SQLite file per client with hash-chained audit history, backup and restore, autosave and revisions. Real client data is allowed without encryption in this version (explicit acknowledgement required); encryption is v1.1 work.
- Tk preparer workspace with client/year navigation, form search, dense entry, live calculations, autosave with a close guard, revision restore, Light/Dark themes, keyboard shortcuts, diagnostics, print, backup and audit views.
- State returns: resident individual returns and selected entity lines for Alabama, Mississippi, Georgia, Florida, Tennessee, North Carolina, South Carolina, Virginia, West Virginia and Arkansas; see `KNOWN_ISSUES.md`.
- Also included: partial 1040-NR, 1041, 990-family, 706/709 and partnership withholding/audit modules.

## Not included

- E-filing, Aera integration, Android, encryption default-on, a full tax year 2026, and older years.
- Niche 2025 forms and state part-year/nonresident returns described in `REMAINING_WORK.md`.
