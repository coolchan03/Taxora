# Taxora: everything left to do (as of version 0.8.0, 2026-12-18)

Version 0.8.0 is the work merged to `main` from the niche-backend branch. It is a draft for review, not filing-ready.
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
| Calculation wiring | Feed Form 8824 Part III and Form 4684 Section B results into `form1040_from_data` directly; Schedule A line 16 wiring. |
| K-1 Load button | Prompt for items J, K, N, D, G, H, M and boxes 16, 22, 23 (printing already supports them); 20Z statement entries. (B for 1065/1120-S.) |
| 1120-S K-1 | Boxes 8b, 8c, 10, 12, 13, 15, 17 from the allocation workpaper. (B) |
| Form 4562 | Passenger-auto limit when section 179 plus the special allowance already exceed it (instructions silent; needs a source); Section C employer exceptions; Part VI amortization. |
| Form 4797 / depreciation (9.4-9.6) | Remaining partial pieces listed in `COMPLETION_CHECKLIST.md`. |
| Caption checks | Re-check by render: Form 4562 pages, Schedule C p1, Schedule E p2, 8582 p2-3, 8962 p2, 2210 p2+. Form 3800 lower-table column names (generated, not hand-checked). Unknown boxes: 1040 line 7b `p1:w50`, 8824 p2 `w7`, 4684 line 46 decimal box. |
| Form 6765 | No PDF field map yet. |
| Diagnostics (2.1-2.3) | Every diagnostic should open the input screen that fixes it (backend target resolution done; UI jump partial). |
| Storage (13.1) | Autosave and revision history finishing touches. Encryption (13.2, 13.3) is v1.1. |
| Printing (15.1-15.4) | Older 1065/1120/1120-S print models are text previews; PDFs go through the new route. Assembly order check for every form set. |
| UI (14.1-14.6) | HOA editor and personal return screen moved to the UI section; finish once you give UI direction. |
| End-to-end test (12.4) | A full synthetic return per entity from entry to printed set. |
| Installer version | 0.8.0 now; set 1.0.0 when v1.0 ships (`taxora/__version__.py` and rename `packaging/taxora-<version>.spec`). |

### A3. Blocked on sources (I cannot reach them)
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
