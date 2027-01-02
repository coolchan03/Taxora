# What Taxora does (inventory taken from the code, version 1.0.14)

"Built" means the code runs and has tests. It does **not** mean a tax professional has reviewed it.

## Tax content
| Area | Count | Where the list lives |
|---|---|---|
| Entry screens (federal forms and schedules) | 190 | `taxora.form_screens.TITLES` |
| Federal calculators behind those screens | 140 | `taxora.form_calcs.CALCS` |
| State form entry screens | 458 | `taxora.entry_states.FORMS` |
| State form screens that print on the official form | 408 | `taxora.print_states.printable` |

Coverage by year and state, with what is partial, is in `docs/SCOREBOARD.md` and `COMPLETION_CHECKLIST.md`.
Every form is listed in `docs/COVERAGE_INVENTORY.md`.
Years 2010-2024 are basic or partial; 2026 is provisional and has no filing copies or state returns.

## Features by app
| Feature | Windows | Web and Android |
|---|---|---|
| Client files with password encryption, save, revisions, audit log | Yes | Yes |
| Entry screens, grids, calculations, diagnostics, form preview | Yes | Yes |
| Print on official IRS and state forms | Yes | Yes |
| Federal, state or local choice and split for each 2025 item | Yes | Yes |
| Approve and print filing copies to mail (`docs/FILING_COPIES.md`) | Yes (new in 1.0.14) | Yes |
| Prior-year opening, prior years 2018-2024, 2026 screens, state returns | Partly | Yes |
| Section G and K-1 loading | Yes | Yes |
| HOA (1120-H) 60% and 90% qualification tests | Yes | Yes |
| HOA workpaper and evidence viewer | Yes | No |
| Reading text PDFs and approving the values | Yes | Yes |
| Reading scans and photos (OCR) | Yes | No |
| Draft autosave and recovery copies | Recovery only | Yes |
| Local AI assistant and MCP server | Optional, separate software | No |
| Backup with a key file | Command line | No (save the encrypted client file) |
| Restore a key-file backup | Command line | Yes |
| E-filing | No | No |

## Command line
`python -m taxora --help` lists about 60 commands: client encryption and backup, reviewed workpapers (basis, K-1,
loss limits, NOL, employment tax), 1065 and 1120-S printing, imports, and coverage reports.
`python -m taxora.filing_approval` makes filing copies and `python -m taxora.approvals` handles imported values.

The side-by-side detail is in `docs/PARITY_MATRIX.md`.
