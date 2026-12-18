# Taxora 0.8.0 release notes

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
