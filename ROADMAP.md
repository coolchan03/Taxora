# Taxora version roadmap

Owner decisions (2026-12-17). Backend calculation is DONE for a form when it is complete for the tax year, cited to
pinned sources and passes hand-checked tests (see COMPLETION_CHECKLIST.md). Screens and printouts are UI work.

| Version | Scope |
|---|---|
| **1.0** | Tax year **2025** only. Forms 1040, 1065, 1120, 1120-S with **all their schedules and supporting forms**; printing (government, client and preparer copies, PDF field mapping to official field names, IRS assembly order); storage (single `.taxora` file per client, revisions, autosave, backup and restore); a good-looking UI (navigation, client list, entry screens, diagnostics that jump to the input, print preview); installer and release notes. **States: Mississippi, Alabama and other southern states.** Real client data is allowed without encryption. |
| 1.1 | Tax year **2026**; adds encryption at rest and encrypted backups. |
| 1.2 | The niche 2025 forms (990 family, 706/709, 1041, 1040-NR, K-2/K-3, BBA and foreign partner withholding). |
| 1.3 | The niche forms for 2026. |
| 1.4 | Tax years **2023 and 2024**, including the niche forms. |
| 1.5 | Tax years **2022, 2021, 2020, 2019 and 2018**, including the niche forms. Nothing earlier than 2018. |

Cancelled until far in the future: **e-filing** and **Aera integration**. (Checklist items 12.x are parked; printing is not
e-file.)

Status note (2026-12-19): version 1.0.1 adds 2026 Schedule EIC and Form 6251 AMT, plus the 1.0.0 audit fixes and
Windows build workflow. Partial 2024 support and a first-pass 2026 individual path are already in the tree ahead of
the roadmap; 2026 is not complete and fails closed on unbuilt items (see `YEAR_2026_STATUS.md`).

## Working rules
- Source batch: every form and instruction set is pinned by SHA-256 before it is used. `data/irs-2025-pdf-sha256.json`
  (272 files), `data/irs-bba-pdf-sha256.json`, `data/irs-990-schedules-pdf-sha256.json` and
  `data/irs-v1-sources-sha256.json` (71 files, with a `usable_for_2025` flag) are the pin lists.
- A file whose printed revision is after 2025 is for the 2026 return and must not be used for 2025 rules.
- Form 706 Schedule P is built from the pinned Rev. August 2025 `f706scp--2025.pdf` (2026-12-30).
- Form 8980: reviewed workpaper engine from pinned Pub. 5346 and `f8980.pdf`, with a labeled review copy; the official form is XFA-only, so no flat official print (2026-12-30).
- Form 8813: tax year 2026 is built from pinned Rev. December 2026 `f8813--2026.pdf`; tax year 2025 remains blocked (only the Rev. December 2026 form is served). Forms 8805 uses the pinned Rev. November
  2019 form in force for 2025; Forms 8867, 8379, 5472, 8858 and 8938 use labeled 2026-revision reference maps.

## v1.0 form inventory (to audit and fill)
Each line needs: a module and tests, a 2025 pin, an entry in the coverage registry, a print mapping, an entry screen.
- **1040:** Schedules 1, 2, 3, A, B, C, D, E, F, SE, 8812, EIC; Forms 8949, 4562, 4797, 6251, 8960, 8995/8995-A, 8889,
  8863, 2441, 8962, 5695, 1116, 8829, 8582, 6252, 4684, 8283, 2210, 8606, 8615, 8814, 8880, 8801, 8941, 5329, 4972, 8396,
  8839, 8859, 1040-X, 1040-ES, 4868, 4137, 8919, 8582-CR, 3800/general business credits, 6765, 6781, 3115 and
  8938 (needs a 2025 version).
- **1065 and K-1s:** Schedules B, B-1, C, D, K, K-1, K-2, K-3, L, M-1, M-2, M-3; Forms 4562, 4797, 8825, 8990, 8949, 1125-A
  is not used by 1065 (cost of goods sold goes on page 1), 7004, 8308, 8918, 8594, 3800, plus the common foreign
  information returns 5471/5472/8858 (5472, 8858 need 2025 versions).
- **1120:** Schedules C, E, G, H, J, K, L, M-1, M-2, M-3, N, O, PH; Forms 1125-A, 1125-E, 4562, 4797, 8990, 8992, 8993,
  8991, 3800, 1118, 5471, 5472, 851/1122 for consolidated returns, 1120-W, 7004, 1120-X, 8594, 3115.
- **1120-S and K-1s:** Schedules B, D, K, K-1, L, M-1, M-2, M-3; Forms 1125-A, 1125-E, 4562, 4797, 8825, 8990, 2553, 7004,
  8832, 8869, 3800, 1120-X.
- **States (v1):** Mississippi (partial), Alabama, Texas franchise (partial), Louisiana (partial), and the other southern
  states: Arkansas, Florida, Georgia, Kentucky, North Carolina, Oklahoma, South Carolina, Tennessee, Virginia, West
  Virginia. The owner will confirm the exact list.
- **Cross-cutting:** diagnostics with jump-to-input, coverage registry per year and form, prior-year carryforward entry,
  audit history persisted to the `.taxora` file, backup and restore, Windows startup test, installer, release notes.

## Parallel tracks
1. Source batch and coverage registry (this file, `data/*-sha256.json`).
2. Backend forms for 1040, 1065, 1120, 1120-S and their schedules.
3. States.
4. Printing and PDF field mapping (generated from the official PDFs' field names).
5. Storage.
6. UI.
Tracks 4-6 do not depend on tracks 2-3 finishing.

## Moved out of v1.0 (owner decision 2026-12-18)
State part-year and nonresident returns, state additions and subtractions schedules, state credits, and state pass-through and corporate returns
(except what is already built) move after v1.0. Kentucky, Oklahoma and Georgia 600S/600 stay waiting on source PDFs (BLOCKED_SOURCES.md).
v1.0 printing and the UI covering every screen a user needs are the focus.
