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
