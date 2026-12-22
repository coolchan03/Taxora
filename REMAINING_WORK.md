# Taxora: everything left to do (as of version 1.0.2, 2026-12-21)
> **Single source of truth:** `COMPLETION_CHECKLIST.md` holds the status of each item. This file is a summary; decisions are in `docs/DECISIONS_V1.md` and the work split is in `docs/PARALLEL_TRACKS.md`.
>
> Updated 2026-12-21: v1.0 is tax year 2025, federal only. State code stays in the repo but is inactive unless `TAXORA_STATES` is on (`taxora/release_scope.py`). The owner's missing-forms and missing-source list is `docs/MISSING_FORMS.md`. Plain-error totals and next modules are in `docs/REFUSAL_AUDIT.md`. Part-year/nonresident allocation helpers exist in `taxora/state_residency.py`; the first part-year/nonresident state schedule (Georgia Form 500 Schedule 3) is built and wired.
>
> **Pass 3 (2026-12-21) closed:** 2025 Form 4562 official PDF fill for Part VI and Section C, attached to the Form 1120 PDF set; `form1040_from_data` takes Schedule C and Schedule SE results (Schedule 1 lines 3 and 15, Schedule 2 line 4); Georgia Form 500 Schedule 3 part-year/nonresident (inactive); Form 1120-S Schedule K lines 14a/14b boxes; Form 1065 print header fields for dates, split address, item K initial/final and direct deposit (print-only keyword); 247 more plain refusals converted. Open after pass 3: ~~older `individual_workpapers.py` settlement route not joined to Schedule C~~ (DONE: `settlement-with-schedules` target, tests in `tests/test_individual_settlement_schedules.py`); Form 4562 page 1/2 fill and 2024 map; Form 1065 return input for the new header fields; Schedule B 4a/4b statement page; print set: duplex order and page numbers are built (2026-12-22, opt-in duplex; the pinned 2025 duplex build needs the IRS PDFs to run);  Form 1040 official page layout; other states' part-year/nonresident returns; 1,918 plain `ValueError` sites in 221 modules; real-window UI check (no Tk/display here).


Version 1.0.1 includes the 0.8.0 draft work, the 2026-12-19 pass, 2026 Schedule EIC and Form 6251 AMT, and a UI/UX and packaging audit. It is a draft for review, not filing-ready.
Each item says what is left and what is needed to finish it. "Needs you" means only the owner can do it.

## A. Before v1.0 can ship (2025, 1040/1065/1120/1120-S, federal, printing, storage, UI, installer)

### A1. Needs you
| Item | What is needed |
|---|---|
| Windows build and startup test (checklist 16.1, 16.2) | Run the "Build Windows exe" workflow (Actions tab), download the exe, open it on Windows, create a client, enter a return, print it. Report any error text. |
| Real-window UI review (14.1-14.6) | Click through every screen on Windows. Then give the UI instructions you said you would. |
| Code signing | A code-signing certificate, if you want Windows to stop warning about the exe. Optional for v1. |
| Missing source PDFs (`BLOCKED_SOURCES.md`) | Download and put in `references/`: Form 1125-A, 1125-E and 1120 Schedule C (2025 PDFs, for field maps); Forms 8867, 8379, 5472, 8858, 8938, 4972, 1045, 1139 (2025 revisions). |
| Judgment calls to confirm | Mississippi 84-401 carryover reading, Virginia 760 table vs schedule, Tennessee FAE 170 "major fraction", Form 6765 Dec 2024 revision, Form 8829 rounding, Form 4562 Tables 2-4 amounts (read from images). See `KNOWN_ISSUES.md`. |
| v1 scope decision | Confirm whether v1.0 is individual and federal only. If yes, items marked (B) below drop out of v1.0. |
| Southern-state list | Confirm the draft list in `ROADMAP.md` (AL, MS, AR, FL, GA, KY, NC, OK, SC, TN, VA, WV, LA, TX). |
| Two other open draft PRs | PR #6 (Form 1041 Schedule A charitable deduction) and PR #7 (Form 990/990-T/990-EZ and Form 709 work) are not in 0.8.0. Decide whether to merge them (they need rebasing onto `main`; that is v1.2 niche work). |

### A2. Code I can do (no new sources needed)
| Item | What is left |
|---|---|
| Calculation wiring | DONE 2026-12-18: `form1040_from_data` accepts `capital.form8824` and `capital.form4684_b` directly, returns `schedule_a_line16`, and accepts an itemized `schedule_a` result whose line 16 casualty loss must match Form 4684. `individual_schedule_a.calculate` (and `calculate_with_deductions`) takes the reviewed Form 4684 Section B Part II result as `casualty_loss` and adds it to Schedule A line 16 and line 17. |
| K-1 Load button | DONE for items J, K, N, D, G, H, M and boxes 16, 22, 23: the Print screen prompts once per partner with `key=value` pairs and validates through `taxora/k1_prompt.py` and `k1_print`. S-corporation explicit header fields are also accepted. DONE 2026-12-19: box 20 code Z statement entries (`20Z=yes` in the prompt, `STMT` marker in the K-1 box 20 rows, numeric 20Z refused). Still open: appending the Section 199A statement pages to the PDF print set. |
| 1120-S K-1 | DONE 2026-12-18 for boxes 8b, 8c, 10, 12a-12e, 13a-13g, 15a-15f, 16f, 17a and 17b: `taxora/scorp_allocation.py` now carries those Schedule K lines in the reviewed per-share-per-day allocation workpaper, and `form1120s_return` takes every K-1 box from the allocation result (lines 3a, 3b and 17c stay manual entries; 17c is refused when nonzero). Coded boxes 10/12/13 still split by `coded_items`. |
| Form 4562 | DONE 2026-12-18: Part VI amortization lines 42-44 and Part V Section C employer exceptions lines 37-41 are in `taxora/form4562_amortization.py` with tests. Also DONE 2026-12-18: passenger-auto limit order from Publication 946 (2025) chapter 5 worksheet (`taxora/form4562_listed_property.py` `section_a`): section 179 is capped at line 9 and refused if claimed above it; the special allowance is limited to line 9 minus section 179; regular depreciation gets what is left. Still open: wiring Part VI/Section C into the form-level return paths. |
| Form 4797 / depreciation (9.4-9.6) | S corporation section 291 amount (line 26f) now computed when the optional reviewed flag `s_corp_c_corp_3_years` is true. Remaining partial pieces listed in `COMPLETION_CHECKLIST.md`. |
| Caption checks | DONE 2026-12-19: rendered checks in `tests/test_render_caption_checks.py` for Form 4562 pages, Schedule C p1, Schedule E p2, 8582 p2-3, 8962 p2, 2210 p2+, Form 3800 lower-table names, and the unknown boxes 1040 line 7b, 8824 p2 w7, 4684 line 46 decimal box (all checked against rendered pinned PDFs; fixed Schedule C `p1:w5` caption). DONE 2026-12-22 (printing gap): 491 more numbered 2025 fields now carry the printed caption read from the pinned PDF (`data/pdf_captions/*-2025.captions.json`, `scripts/build_captions.py` method); `tests/test_printed_captions_2025.py` fails if a printed caption exists for a numbered field still showing "Line N" (skipped without the PDFs). Still open: 673 numbered 2025 fields show "Line N" (21 of them on forms whose PDF is not in `references/`, not checked); some machine-read captions are partial or wrap a row above, and visual readability is not reviewed. |
| Form 6765 | DONE 2026-12-18: `data/pdf_field_maps/6765-2025.json` maps Form 6765 (Rev. December 2024) pages 1-2 lines 1-48 (except checkbox-only 33a/33b and 39/40) and all check boxes, rendered and checked; entry screen in `form_screens`, attachment sequence 676. Pages 3-4 (Section G business component tables) are not mapped. |
| Diagnostics (2.1-2.3) | DONE 2026-12-19 at headless level: `form_screens.screen_key/resolve_target` and `diagnostics_panel_model.resolve_target` map form/line targets to real screen keys and fields for every mapped form; `ui/workspace.jump()` reports a missing screen instead of crashing. Updated 2026-12-22: HOA (Form 1120-H, 2025) lines a diagnostic can name resolve to the 1120-H entry screen. The screen already existed (`1120h` map, visually checked page 1); the gap was lines 26a, 26c, 26d and 26e, which had no line name. `form_screens.hoa_field_name` now routes them to their printed widgets (26a=w18, 26c=w19, 26d.checking/savings=cb8/cb9, 26e=w20), refuses a line that is not printed on 1120-H with a structured diagnostic, and treats 18, 23 and 26 as headings with no field. Tests: `tests/test_hoa_entry_screen.py`. The 26a/26c/26d/26e routing was checked against captions and the pinned field inventory, not by eye on a render. Still open: Tk UI cannot be run here; the HOA editor (`hoa_1120h` target) is a separate screen and was not changed. |
| Form 6765 | DONE 2026-12-18: `data/pdf_field_maps/6765-2025.json` maps Form 6765 (Rev. December 2024) pages 1-2 lines 1-48 (except checkbox-only 33a/33b and 39/40) and all check boxes, rendered and checked; entry screen in `form_screens`, attachment sequence 676. Updated 2026-12-22: Section G pages 3-4 (lines 49(a)-56, business component tables) mapped: 209 cells from the pinned widget table positions by `scripts/build_6765_section_g_map.py`, rendered and checked; `tests/test_form6765_section_g.py`. Section G inputs are not entered in Taxora: a Section G value is refused with a guided message in `form_screens.print_values`, pages 3-4 have no entry screen and print blank, and the Section G computation is not built. |
| Diagnostics (2.1-2.3) | DONE 2026-12-19 at headless level: `form_screens.screen_key/resolve_target` and `diagnostics_panel_model.resolve_target` map form/line targets to real screen keys and fields for every mapped form; `ui/workspace.jump()` reports a missing screen instead of crashing. Still open: no HOA entry screen for HOA targets, and Tk UI cannot be run here. |
| Storage (13.1) | DONE 2026-12-19 at API level: `autosave_draft`, `get_revision`, `restore_revision`, `revision_history` in `taxora/storage.py` (stale autosave refused, restore creates a new revision, rollback on failure; 5 tests in `tests/test_autosave_revisions.py`). Still open: Tk UI autosave wiring not verified. Encryption (13.2, 13.3) is v1.1. |
| Printing (15.1-15.4) | UPDATED 2026-12-22: page numbers across the set (manifest, not stamped) and opt-in duplex order with blank filler pages counted in the manifest (`taxora/print_set.py`, `tests/test_print_set.py`). DONE 2026-12-19: `build_return_set` in `taxora/print_set.py` refuses missing required attachments; `form1120s_pdf.py` fills page 1, Schedule K, Schedule L and K-1s; `form1120_pdf.py` fills page 1, Schedule J and Schedule L; tests in `test_form1120s_pdf.py` (7) and `test_form1120_pdf.py` (4). Updated 2026-12-19: 1125-A/1125-E maps and fill attached; 1120-S and 1120 Schedule M-1/M-2 printed; Form 1065 official PDF set assembled with `build_1065_pdf`. Still open: 1120 Schedule C/K/M-3 PDF placement (M-3 has no map) and Form 1065 statement pages. |
| UI (14.1-14.6) | HOA editor and personal return screen moved to the UI section; finish once you give UI direction. |
| End-to-end test (12.4) | DONE 2026-12-18 for one entity: `tests/test_e2e_print_set.py` builds a synthetic 1120-S return and a Form 6765 credit from entered data and fills one client PDF set with both pinned forms (skipped when the pinned templates are not present). The earlier 1040 chain remains in `tests/test_e2e_synthetic_workflow.py`. |
| Installer version | DONE 2026-12-19: `taxora/__version__.py` is 1.0.2 and `packaging/taxora-1.0.2.spec` is the spec; build script and workflow read the version. Windows build is run by GitHub Actions. |

#### A4. Tool gaps found in this session (2026-12-18)
- The `references/` folder is gitignored and was empty here. Downloaded 375+ IRS/state PDFs from the IRS and state sites into `references/` and checked every one against its SHA-256 pin from `data/*-sources-sha256.json` and the tests; several files had newer URLs (`f8993--2025.pdf` is under irs-prior; Mississippi 80-105/80-100 have ` 1`/` 2` in their names). These downloads do not go into Git.
- No `pdftotext`/poppler and no root to install it; built the 6765 map with PyMuPDF word boxes instead. `scripts/build_field_maps.py` itself still calls `pdftotext`.
- No `tkinter` in this container: the Tk UI tests cannot run. No display.
- Not installed in the repo environment: `pypdf`, `cryptography`, `pytest`, `pymupdf`. Installed them locally with pip; they are not part of the project.
- Cannot build or run the Windows exe, sign it, or test on Windows here (see A1).
- 2026-12-19: 2025 Form 8813 and Form 8804/8805 instructions are not served on IRS.gov (404); the current `f8813.pdf` is Rev. December 2026. Form 8813 stays unbuilt.
- 2026-12-19: state PDFs available locally covered AL, FL, GA, MS, NC and VA; Kentucky 740, Oklahoma 511, Georgia 600/600S and Alabama 20C/BPT PDFs remain unobtainable (HTTP 403/404 or no printed PDF).

## A3. Blocked on sources (I cannot reach them)
- Form 8992 (2025 revision), Form 8991 (rule conflict between form and instructions).
- Election forms 2553, 8832, 851, 1122, 1120-W: data capture and PDF mapping only.

## B. After v1.0 (owner's roadmap)
- **v1.1:** tax year 2026; encryption at rest and encrypted backups (13.2, 13.3 are partial already).
- **v1.2:** niche 2025 forms. Open items:
  - 5.4 K-2/K-3 Part III Sections 1-3, 5 and Parts IV-XIII.
  - 5.6 Foreign partner withholding: Form 8813, seasonal method, extraordinary items (needs the Dec 2025 Forms 8805/8813).
  - 5.7 BBA audit: Form 8985, reporting-year tax. Form 8980 is deferred (no text layer; Codex later).
  - 8.1 Form 1041 remainder (and PR #6).
  - 8.2 Form 990 family (PR #7; Schedules J and L need 2025 revisions).
  - 8.3 Forms 706/709 (PR #7; 706 Schedule P deferred; Schedule R needs the 2025 revision).
  - 8.4 Form 1040-NR remainder.
  - 7.1a, 7.1b, 7.2a corporate foreign items (Form 1118 wiring, 8611, Schedule C dividend classes).
- **v1.3:** niche forms for 2026.
- **v1.4:** 2023 and 2024. **v1.5:** 2018-2022 (including niche forms). Nothing before 2018.
- **States (moved after v1 by the owner):** part-year and nonresident returns, additions and subtractions, credits, pass-through and corporate returns for most states; Kentucky 740, Oklahoma 511, Georgia 600S/600, Alabama 20C need PDFs; Louisiana and Texas partial (11.1, 11.3); Mississippi partial (11.2).
- **Far future:** e-filing, Aera integration.

## C. Housekeeping
- Source pinning for every form (1.3) and versioned rule packages (1.2) are partial.
- `PROGRESS.md`, `KNOWN_ISSUES.md`, `BLOCKED_SOURCES.md` and `COMPLETION_CHECKLIST.md` hold the detail behind each line above.

## Tax year 2024 (2026-12-19)
- See `YEAR_2024_STATUS.md` for what 2024 now supports and what remains open. The 2024 pass adds sources, year rules, generated tables, core 1040/business calculations, 26 field maps and 2024 PDF sets; state returns, niche federal returns and several 1040/partnership workpapers remain open for 2024.

## Tax year 2026 (2026-12-19)
- See `YEAR_2026_STATUS.md`. The first 2026 pass adds 101 pinned 2026 IRS documents, 2026 year rules, generated 2026 tax/EIC tables from Publication 1040 (2026), core individual paths (regular tax/QDCGT/QBI, standard deduction only, Schedule SE, NIIT, 8863, Section 179, Schedule 8812/CTC) and a limited `form1040_from_data(tax_year=2026)` path.
- Form 8889 2026 workpaper DONE (full-year self/family, `form8889_2026`; 2026 Schedule 2 lines 13c/13d). Still open for 2026: Form 8889 on the 1040 and the partial-year/age 55+ cases (need i8889--2026), AMT/Form 6251, Schedule 1-A, Schedule A, Schedule D/capital, Schedule D Tax Worksheet, Form 8995-A, Schedule EIC tests, 2026 bonus and listed-property limits, all 2026 business chains/PDFs, niche federal returns, all states, 2026 field maps/captions/print sets, and UI checks. Form 1120, Form 4562, Form 4797, Form 8949 and the 2026 Form 1040 instructions are not yet 2026 revisions on irs.gov.
