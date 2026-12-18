# Taxora v1.0.0-rc.1 (pre-release, tax year 2025)

Release candidate for v1.0. **Not filing-ready and not a signed installer.** Every figure must be reviewed by a preparer before use. Unsupported paths fail closed.

## Scope (tax year 2025 only)

- Forms 1040, 1065, 1120 and 1120-S with their schedules and supporting forms (exact-decimal calculations, hand-checked synthetic tests).
- Printing: government/client/preparer copies, a print set ordered by IRS attachment sequence, and PDF field maps for 63 official forms. Form 8949 sheets and per-partner K-1s print as repeated forms; calculation results flow onto entry screens and into the print set.
- Storage: single `.taxora` SQLite file per client with hash-chained audit history, backup and restore. Real client data is allowed without encryption in this version (explicit acknowledgement required).
- Diagnostics panel, entry screens for every mapped form, and a Windows Tk workspace.
- State returns: Alabama, Mississippi, Georgia, Florida, Tennessee, North Carolina, South Carolina, Virginia, West Virginia, Arkansas. Resident individual returns and selected entity lines only (see `KNOWN_ISSUES.md`).
- Also included from earlier work: 1040-NR, 1041, 990-family, 706/709 and partnership withholding/audit modules (partial; see below).

## Verification

`python -B -m unittest discover -s tests` runs 4,194 tests. In the build container 1 failure and 160 errors remain, all environmental: the gitignored `references/` PDFs are not present and Tk is not installed. The same set fails on the baseline; no new failures were introduced.

## Not verified

- **The Tk UI has never been run in a real window.** It was built and tested headlessly only.
- **No installer was built.** The Windows build and startup test (checklist 16.1, 16.2) have not been done. The package version string is still 0.1.0.
- Field-map captions on entry screens are machine-read from printed words and are advisory. Pages not visually inspected are refused for printing; Form 1040-ES could not be rendered.
- Several judgment calls need a check before client use: Mississippi 84-401 carryover reading, Virginia 760 table-versus-schedule, Tennessee FAE 170, Form 6765 (built from the Dec 2024 revision), Form 8829 rounding.

## Not included

- E-filing and Aera integration (deferred indefinitely). Encryption (v1.1). Tax year 2026 (v1.1) and earlier years (v1.4/v1.5). Niche forms for 2025 are partly present (v1.2).
- Sources that could not be obtained are listed in `BLOCKED_SOURCES.md`: Forms 8805, 8813, 4972, 1045, 1139, 8867, 8379, 5472, 8858, 8938, Schedule R, 990 Schedules J/L, Kentucky 740, Oklahoma 511, Georgia 600S/600, Alabama 20C. Form 8980 and 706 Schedule P are deferred.
- State part-year/nonresident returns, additions and subtractions, credits, and most state pass-through and corporate returns (after v1).
