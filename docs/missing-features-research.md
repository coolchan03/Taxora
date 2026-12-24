# Missing-feature research pass (2026-12-19)

Scope: every open item named in `COMPLETION_CHECKLIST.md`, `KNOWN_ISSUES.md`,
`REMAINING_WORK.md` and `BLOCKED_SOURCES.md` was reviewed against the pinned 2025
sources in `references/` and the environment limits. Items marked **closed below**
were fixed with tests in this pass; the rest stay open for the reason given.

## Closed in this pass

| Gap | What changed | Tests |
|---|---|---|
| Form 1125-A / 1125-E had no official PDF maps | New maps `data/pdf_field_maps/1125a-2025.json` (25 fields), `1125e-2025.json` (125 fields) from the pinned IRS PDFs; `taxora/form1125a_pdf.py`, `taxora/form1125e_pdf.py` validate totals and fill the forms; attached by `form1120_pdf.py` and `form1120s_pdf.py` when the return sources include them | `tests/test_form1125_pdf.py` (12) |
| Form 1120-S Schedule M-1/M-2 not printed | Positional page-5 keys replaced by verified semantic keys (`M1.*`, `M2.<col>.<line>`); `form1120s_pdf.py` prints M-1 lines 1-8 and M-2 lines 1-8 columns (a)-(d); rendered page inspected | `tests/test_form1120s_pdf.py`, `test_field_map_generated`, `test_form_screens` |
| Form 1120 Schedule M-1/M-2 not printed | `form1120_pdf.py` prints M-1 lines 1-10 and M-2 lines 1-4, 6-8 from the built return; rendered page 6 inspected | `tests/test_form1120_pdf.py` |
| Form 1065 official PDF not in the assembled set | `form1065_pdf.build_1065_pdf` fills pages 1-6, one K-1 per partner, derived required attachments, sequence ordering and manifest of unprinted statements | `tests/test_form1065_pdf_set.py` (11) |
| Alabama Form 40 income lines 1-9 missing | Lines 5a-10 added from the pinned 2025 form, page 2 Part I/II wired, line 5a withholding feeds line 22 | `tests/test_state_al_form40.py` |
| Georgia other-state credit missing | New `taxora/state_ga_other_state_credit.py` (IT-511 p. 34 worksheet, full-year and part-year); not yet wired to Form 500 line 18 | `tests/test_state_ga_other_state_credit.py` (3) |
| `.taxora` files could not be read directly by the import layer | `ClientStore.open_readonly` (read-only SQLite open with full validation, no migration or write); `data_import` reads client summary and strict prior-year drafts, and refuses document import with a clear reason | `tests/test_data_import.py` (+6) |
| Form 1040-NR Schedule A not tied to line 12 | Schedule A result now carries filing status and line 11b; `form1040nr_return` validates ties and completeness before line 12 | `tests/test_form1040nr_return.py` (+5) |
| Firm users had no persistent store | New `taxora/firm_directory.py` (SQLite `*.taxora-firm`, role-gated user changes, audit chain, last-owner protection, no credentials) | `tests/test_firm_directory_practice_store.py` (13) |
| Practice desk had no persistent store | New `taxora/practice_store.py` (SQLite `*.taxora-practice`, digest-verified snapshot, audit chain, transactional save) | same file |

## Open: can be built later without new external sources

- Printing: Form 1120 Schedule C (page 2), Schedule K (pages 4-5) and Schedule M-3
  (separate `f1120sm3`) maps; Form 1065 statement pages and attachment value
  builders; K-1 page-2 / box-14/18/19 statements; `--form1065-pdf` CLI wiring.
- Import: schema has no W-2/1099 document table, so PDF/XLSX extraction and stored
  import proposals stay open; v1 `.taxora` files are refused for read-only open.
- Review gate: `filing_readiness` and `return_review` are not wired into package
  assembly, print sets or Tk.
- Security: no authentication/credential hashing, no user edit/reactivation
  methods, no optimistic version check on firm writes, firm/practice files are not
  encrypted; Tk autosave wiring unverified.
- Federal: K-2/K-3 parts IV and VII-XIII; BBA Form 8985 and reporting-year tax;
  Form 1041 remainder (ESBT dividends/capital gain, Schedule I 14b, carryover);
  Form 990 assembly and Schedules J/L; Form 706 Schedule P (no 2025 source),
  Schedule R; Form 1040-NR Schedule OI/P, treaty claims, NR credit limits;
  corporate foreign items (Form 1118 full path, Schedule C line 3, Form 4626
  Part II line 9); Form 4562 Part VI/Section C not wired into return paths;
  historical rule years 2010-2024 and versioned rule packages.
- State: NC/WV/SC/GA/FL/MS/Virginia schedules and credit forms, part-year and
  nonresident returns, corporate returns; Georgia other-state worksheet not yet
  wired to Form 500 line 18.
- UI: Tk screens cannot run here (no `tkinter`/display); HOA editor, practice
  screens, diagnostics jumps in a real window remain unverified.
- Release: Windows build, startup test, signing and installed update cannot run
  in this environment.

## Blocked by missing or unobtainable sources

- 2025 Form 8813 and Form 8804/8805 instructions (404 on IRS.gov; current
  `f8813.pdf` is Rev. December 2026).
- 706 Schedule P has no 2025 source.
- Kentucky 740, Oklahoma 511, Georgia 600/600S, Alabama 20C/BPT state PDFs
  (HTTP 403/404 or no printed PDF).
- Form 8992 (2025 revision), Form 8991 (form vs instructions conflict).
- E-filing is deferred by owner decision (IRS approval needed); `can_efile` stays
  false everywhere.
