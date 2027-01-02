# Missing forms and sources to send (working list)

Date: 2026-12-21. Scope: version 1.0 is **tax year 2025, federal only**. The state code stays in
the repo but is not active in 1.0. This list is built from repo evidence only (no form numbers from
memory). Where the repo does not name a missing state form, the line says so.

How to use this list: tick what you send, or just send the files. Files go in
`references/federal/irs/2025/` for federal PDFs and `references/state-local/US-XX/2025/` for state
PDFs (for example `references/state-local/US-AL/2025/25f40.pdf` is the layout already used). The
repo also keeps a small hash file per source in `data/` (for example
`data/irs-2025-pdf-sha256.json`); I can add the new file there once it arrives.

Words used here:
- **Source PDF** = the official form or instruction file from the IRS or a state.
- **Pin** = the saved SHA-256 hash of an official PDF, so the code can prove it used the right revision.
- **Field map** = the file in `data/pdf_field_maps/` that says which box on the official PDF takes each number.
- **Entry screen** = the form on the Forms tab that the preparer types into.
- **Built** = code and tests exist in this repo. It does not mean filing-ready.

Note: some sentences in `COMPLETION_CHECKLIST.md` and `REMAINING_WORK.md` are older than the code.
Items below were checked against the code files and data files named in each line.

Counts (check boxes): A 20, B 57, C 40, D 7, E 51, F 10, G 20. Total: 205.

## A. 2025 federal source PDFs and instructions to send

These are blocked now: the IRS serves a different revision, the file is missing, or the owner deferred it.
Evidence: `BLOCKED_SOURCES.md`, `docs/DECISIONS_V1.md`, `COMPLETION_CHECKLIST.md` 1.3, and the manifests in `data/`.

- [ ] **A1** `f8979.pdf` — Form 8979, 2025 revision at the pinned hash. The IRS now serves a different hash. Needed for the BBA partnership audit path. (`COMPLETION_CHECKLIST.md` 1.3)
- [ ] **A2** `i8979.pdf` — instructions for Form 8979, 2025 revision at the pinned hash. Same evidence.
- [ ] **A3** Form 8804 (2025) and its instructions. `taxora/form8804.py` currently cites a December 2026 draft and the December 2026 instructions; the 5.6 entry says these must be checked against the form used for 2025. (`BLOCKED_SOURCES.md`; `COMPLETION_CHECKLIST.md` 5.6)
- [ ] **A4** Form 8805, Rev. December 2025. Only the December 2026 revision is served. (`BLOCKED_SOURCES.md`; `taxora/form8805_print.py`)
- [ ] **A5** Form 8813, Rev. December 2025. Only the December 2026 revision is served; no module exists yet. (`BLOCKED_SOURCES.md`)
- [ ] **A6** Form 8867 (2025 revision). Only Rev. November 2026 is pinned (`f8867.pdf`, `usable_for_2025: False`); `i8867--2025.pdf` is pinned. (`data/irs-v1-sources-sha256.json`)
- [ ] **A7** Form 8379 (2025) and instructions. Only Rev. December 2026 is pinned (`f8379.pdf`, `i8379.pdf`). (`data/irs-v1-sources-sha256.json`)
- [ ] **A8** Form 5472 (2025) and instructions. Only Rev. December 2026 is pinned (`f5472.pdf`, `i5472.pdf`). (`data/irs-v1-sources-sha256.json`)
- [ ] **A9** Form 8858 (2025) and instructions. Only Rev. December 2026 is pinned (`f8858.pdf`, `i8858.pdf`). (`data/irs-v1-sources-sha256.json`)
- [ ] **A10** Form 8938 (2025) and instructions. Only Rev. December 2026 is pinned (`f8938.pdf`, `i8938.pdf`). (`data/irs-v1-sources-sha256.json`)
- [ ] **A11** Schedule R (Form 706), 2025 revision. Only a later revision is served. (`BLOCKED_SOURCES.md`; `ROADMAP.md`)
- [ ] **A12** Schedule J (Form 990), 2025 revision. The manifest pins Rev. December 2026 (`f990sj.pdf`) and says it is NOT used. (`data/irs-990-schedules-pdf-sha256.json`)
- [ ] **A13** Schedule L (Form 990), 2025 revision. Same: Rev. December 2026 only (`f990sl.pdf`). (`data/irs-990-schedules-pdf-sha256.json`)
- [ ] **A14** Form 8992 (2025) and instructions. Only the Rev. December 2026 form is served. (`BLOCKED_SOURCES.md` "Added 2026-12-18")
- [ ] **A15** Form 8991 with matching 2025 instructions. The pinned form is Rev. December 2024 and the instructions are Rev. December 2025; the pair conflicts. (`BLOCKED_SOURCES.md`)
- [ ] **A16** Instructions for Form 4972 (2025), including the Tax Rate Schedule. Every IRS path returned 404; `f4972--2025.pdf` is pinned but there is no module. (`BLOCKED_SOURCES.md`)
- [ ] **A17** Form 1045 and 2025 instructions with the prior-year data it needs. `f1045--2025.pdf` and `i1045--2025.pdf` are pinned; `BLOCKED_SOURCES.md` says it needs the prior-year engine and instructions.
- [ ] **A18** Form 1139 and 2025 instructions with the prior-year data it needs. `f1139--2025.pdf` and `i1139--2025.pdf` are pinned. (`BLOCKED_SOURCES.md`)
- [ ] **A19** Form 8980 and instructions. Owner deferred it. The pinned `f8980.pdf` is an XFA form with no text layer and `i8980` was not found. (`BLOCKED_SOURCES.md`; `data/irs-bba-pdf-sha256.json`)
- [ ] **A20** Form 706 Schedule P. Owner deferred it; no 2025 source. (`BLOCKED_SOURCES.md`; `COMPLETION_CHECKLIST.md` 8.3)

## B. 2025 federal forms with no calculation module, or only partial

### B1. No calculation module found in `taxora/` (code search, 2026-12-21)

- [ ] **B1.1** Form 4972 — form pinned, instructions missing (A16), no module. (`ROADMAP.md` 1040 inventory)
- [ ] **B1.2** Form 8582-CR — `f8582cr.pdf` is pinned in `data/irs-v1-sources-sha256.json`; no module or test found. (`ROADMAP.md` 1040 inventory)
- [ ] **B1.3** Form 1040-ES — a 2025 entry screen and map exist (`data/pdf_field_maps/1040es-2025.json`, `form_screens.TITLES["1040es"]`); no calculation module was found.
- [ ] **B1.4** Form 8938 — source blocked (A10); no module.
- [ ] **B1.5** Form 8867 — source blocked (A6); no module.
- [ ] **B1.6** Form 8379 — source blocked (A7); no module.
- [ ] **B1.7** Form 5472 — source blocked (A8); no module.
- [ ] **B1.8** Form 8858 — source blocked (A9); no module.
- [ ] **B1.9** Form 5471 — 2025 form and instructions are pinned (`f5471--2025.pdf`, `i5471--2025.pdf` in `data/irs-2025-pdf-sha256.json`); no module found. Named in the Form 1065 family list in `ROADMAP.md`.
- [ ] **B1.10** Form 8865 — 2025 form and K-2/K-3 instructions are pinned (`f8865--2025.pdf`, `i8865--2025.pdf`, `i8865k23--2025.pdf`); no module found. Not in the v1.0 inventory in `ROADMAP.md`; confirm scope.
- [ ] **B1.11** Form 3468 — 2025 form and instructions are pinned (`f3468--2025.pdf`, `i3468--2025.pdf`); no module found. Mentioned only as a rejected HOA support form in `taxora/hoa_3800.py`.
- [ ] **B1.12** Form 8992 — source blocked (A14); no module.
- [ ] **B1.13** Form 8991 — source blocked (A15); no module.
- [ ] **B1.14** Form 1045 — sources pinned, blocked by the prior-year item (A17); no module.
- [ ] **B1.15** Form 1139 — sources pinned, blocked by the prior-year item (A18); no module.
- [ ] **B1.16** Form 2553 — election form. `BLOCKED_SOURCES.md` says data capture and PDF mapping only; `f2553.pdf` and `i2553.pdf` are pinned. No module.
- [ ] **B1.17** Form 8832 — election form, data capture and PDF mapping only; `f8832.pdf` pinned. No module.
- [ ] **B1.18** Form 851 — election form (affiliations), data capture and PDF mapping only; `f851.pdf` pinned. No module.
- [ ] **B1.19** Form 1122 — election form (consolidated return authorization), data capture and PDF mapping only; `f1122.pdf` pinned. No module.
- [ ] **B1.20** Form 1120-W — election form, data capture and PDF mapping only (`BLOCKED_SOURCES.md`); no module and no 2025 pin in `data/`.
- [ ] **B1.21** Form 8869 — information-only filing; `f8869.pdf` (Rev. December 2020) is pinned; no module.
- [ ] **B1.22** Form 8918 — material advisor disclosure; `f8918.cur.pdf` (Rev. November 2021) is pinned; no module.
- [ ] **B1.23** Form 8980 — owner deferred (A19); no module.

### B2. Form 1040 family: modules exist, open items recorded

- [ ] **B2.1** Schedule A and Schedule 1 — open points in `KNOWN_ISSUES.md` P1-P3: Schedule EIC facts are reviewed entries, Schedule 1 leaf forms are entered by hand, and Pub. 590-A/970 and Form 7206 cases are refused. (`COMPLETION_CHECKLIST.md` 4.1)
- [ ] **B2.2** Schedule D and Form 8949 — capital-gain leaf forms are entered by hand and Form 8949 codes are open; further points are in `KNOWN_ISSUES.md` P2-P3. (`COMPLETION_CHECKLIST.md` 4.2-4.3)
- [ ] **B2.3** Schedule EIC (Form 1040) — open points in `KNOWN_ISSUES.md` P1 and P4. (`COMPLETION_CHECKLIST.md` 4.11)
- [ ] **B2.4** Form 4562 — Part V listed-property columns (c)-(i) and lines 25-29 are open (9.6). Part VI/Section C are wired into Form 1065 (line 21), Form 1120-S (line 20) and Form 1120 (line 26) paths, and now into Schedule C (Form 1040): Part V row 'Amortization from Form 4562, line 44' flows to line 27b/28/31, with a 9-row limit, double-count and 2024 refusals, and Section C recorded (`tests/test_schedule_c_4562.py`). Updated 2026-12-21 (pass 3): the main Form 1040 data builder `form1040_from_data` now takes Schedule C and Schedule SE results (Schedule 1 lines 3 and 15, Schedule 2 line 4); 2025 Form 4562 official PDF fill exists for Part VI lines 42-44 and Section C check boxes (`taxora/form4562_pdf.py`) and the Form 1120 PDF set attaches it when `form4562_amortization` is given. Open: the older `individual_workpapers.py` settlement route does not call Schedule C yet; Form 4562 page 1/2 amounts have no builder (only reviewed `extra` values); line 43 detail has no statement page; 2024 Form 4562 has no page 3 map; the Form 1065 and 1120-S print sets do not build Form 4562 from Part VI/Section C automatically. Check the Form 1120 path in `taxora/corporate_4562.py`.
- [ ] **B2.5** Form 4797 — Part III/IV pieces recorded in `COMPLETION_CHECKLIST.md` 9.5 are partial (for example section 291 at 20% for corporations, the reviewed 26b percentage, lines 26d/26e skipped in some cases).
- [ ] **B2.6** Form 6251 — line 8 AMT foreign tax credit, the Form 2555 worksheet, and the leaf figures behind lines 2c-2t are open. (`COMPLETION_CHECKLIST.md` 4.5)
- [ ] **B2.7** Form 8995-A — PTP SSTB income (Schedule A Part II), Schedule B aggregation, and the Part II-netting last-cent reading are open. (`COMPLETION_CHECKLIST.md` 4.7)
- [ ] **B2.8** Schedule 8812 — MAGI lines 2a-2c, the Additional Medicare/RRTA worksheet for Worksheet B line 7, and Puerto Rico residents are open. (`COMPLETION_CHECKLIST.md` 4.8)
- [ ] **B2.9** Form 8960 — lines 4b, 5b, 5c, 6, 7, 9b and 10 are caller inputs from the instructions' worksheets. (`COMPLETION_CHECKLIST.md` 4.4)
- [ ] **B2.10** Form 2441 — married filing separately on lines 19-21, Part I provider identification, and the over-three-persons statement are not built. (`taxora/form2441_dependent_care.py`)
- [ ] **B2.11** Form 8962 — Part IV, Part V, Pub. 974 repayment special cases, and Worksheets 1-1/1-2 are not built. (`taxora/form8962_ptc.py`)
- [ ] **B2.12** Form 5695 — the two Credit Limit Worksheets, QMID checking, and the multiple-home rules are not built. (`taxora/form5695_residential_energy.py`)
- [ ] **B2.13** Form 1116 — Part I/II source allocation, Schedule B carryover tracking, the QDCGT adjustments for lines 18 and 20, and the de minimis test are not built. (`taxora/form1116_foreign_tax_credit.py`)
- [ ] **B2.14** Form 8829 — daycare for areas used only partly for business is not built. The simplified method is built for 2025 Form 1040 filing copies only. (`taxora/form8829_home_office.py`)
- [ ] **B2.15** Form 8582 — CRD is not allocated in Parts VI-VIII and the Part IX last-cent reading is open. (`COMPLETION_CHECKLIST.md` 4.2)
- [ ] **B2.16** Form 4684 — Section C (Ponzi-type), later-year reimbursements, and the 6251 interplay are not built. (`taxora/form4684_section_a.py`, `taxora/form4684_section_b.py`)
- [ ] **B2.17** Form 8283 — Part II partial interests, Section B Parts III/IV declarations, Section C (over $500,000), and qualified appraisal details are not built. (`taxora/form8283_noncash.py`)
- [ ] **B2.18** Form 2210 — Schedule AI, the waiver amount, 1040-NR rules, farmers and fishermen rules, and the 2024-return exception worksheet are not built. (`taxora/form2210_underpayment.py`)
- [ ] **B2.19** Form 8606 — Part III is built; the ordering worksheets for several Roth IRAs and the Form 5329 additional tax are not built. Confirm Part I/Part II coverage in `taxora/individual_retirement.py`. (`taxora/form8606_part3_roth.py`)
- [ ] **B2.20** Form 8615 — the line 1 unearned income worksheet, the QDCGT/Schedule D Tax Worksheet route, and the child itemized rules are not built. (`taxora/form8615_kiddie_tax.py`)
- [ ] **B2.21** Form 6765 — pages 3-4 (Section G business component tables) are not mapped; the build uses the Rev. December 2024 form (judgment call V1-6765 in `docs/DECISIONS_V1.md`).
- [ ] **B2.22** Form 6781 — the 40/60 cent rounding is an open judgment call (item 7 in `docs/DECISIONS_V1.md`).
- [ ] **B2.23** Form 7203 — the Regs. 1.1367-1(g) election is refused and separate forms for a partial sale or redemption are open. (`COMPLETION_CHECKLIST.md` 6.1)

### B3. Form 1065 family (and K-2/K-3)

- [ ] **B3.1** Schedules K-2 and K-3 (Form 1065) — open parts: K-2 Parts IV and VII-XIII; K-2/K-3 Part III Section 4 other detail; K-3 Parts VII/VIII remaining lines; tested-income/960(d); printed K-2/K-3. (`COMPLETION_CHECKLIST.md` 5.4; `KNOWN_ISSUES.md` S-2)
- [ ] **B3.2** Section 1446 withholding — Form 8813 is unbuilt (A5); Form 8804/8805 captions need the 2025 revision check (A3, A4); the December 2026 Form 8805 revision also still needs its own captions once final. (`COMPLETION_CHECKLIST.md` 5.6)
- [ ] **B3.3** BBA audit regime — Form 8980 is deferred (A19); Form 8985 arithmetic exists in `taxora/form8986.py` (`form8985`) and its source `f8985.pdf` is an XFA form with no text layer (`data/irs-bba-pdf-sha256.json`); batching over 500 partners, pass-through partner payment, the partner's additional reporting year tax and interest, and penalties are not built; Form 8979 source blocked (A1). (`COMPLETION_CHECKLIST.md` 5.7)

### B4. Form 1120 family

- [ ] **B4.1** Schedule C dividend classes — no section 250 source-system computation for Form 8992/5471, no QBAI determination, no section 861 allocation; line 3 debt-financed dividends, other dividend classes, complete Schedule C/NOL limitation details, and combined PDF assembly remain open. (`COMPLETION_CHECKLIST.md` 7.2a)
- [ ] **B4.2** Form 1118 and Form 8611 into Form 1120 — the full Form 1118 A/B/H/K workpaper path for Form 1120 is open (7.1b); Form 1118 Schedules A/C-I/J/K/L preparation, tax carryover accounting and attaching the completed Form 1118 are open (3.5); the C corporation Schedule J recapture computation and partnership flows are open (7.1a).

### B5. Form 1120-S family

- [ ] **B5.1** Schedule K-1 (Form 1120-S) — box 14 (Schedule K-3) is not built; the boxes 18 and 19 attached statements are not built. (`COMPLETION_CHECKLIST.md` 6.4; `taxora/form1120s_print.py` docstring)
- [ ] **B5.2** Form 1120-S — PTEP or AE&P (M-2 columns b/c), distribution elections, property distributions, oil and gas depletion, C-corporation-year taxes, and page 1 line 23c taxes are refused or open. (`COMPLETION_CHECKLIST.md` 6.3)

### B6. Niche federal returns (built in part; not required for the v1.0 federal test)

- [ ] **B6.1** Form 1041 — open: ESBT S-portion dividends/capital gain maximum tax and Schedule I line 14b, separate-share rule, carryover detail, PDF printing; special entity types, NOL, AMT foreign tax credit, Form 8949 detail, the line 18b/18c worksheets, credits, and the line 23 loss and NOL carryover. (`COMPLETION_CHECKLIST.md` 8.1)
- [ ] **B6.2** Form 990 family — full Form 990 assembly/PDF is open; Parts II, IV-VII, XII, the Part VIII/IX detail and Schedules A-R are open; Schedule O is not integrated and has no field map; 990-EZ, 990-PF and 990-T are partial core only. (`COMPLETION_CHECKLIST.md` 8.2; `taxora/form990_*.py` docstrings)
- [ ] **B6.3** Forms 706 and 709 — Form 706 Part 3 gross estate, marital, GST and credits are open; Schedule P is unbuilt (A20); Form 709 split gifts with GST is refused. (`COMPLETION_CHECKLIST.md` 8.3)
- [ ] **B6.4** Form 1040-NR — Schedule A itemized deductions, Schedule OI and P, treaty claims (line 1k, Form 8833), estates and trusts (Schedule W, line 13b), dual-status returns, and the NR credit limits are open. (`COMPLETION_CHECKLIST.md` 8.4)

## C. 2025 forms with no entry screen or no visually checked field map

Facts checked: `taxora/form_screens.TITLES` has 67 keys, all 67 have a visually checked map in
`data/pdf_field_maps/*-2025.json`, and none of the 67 maps is a state form. A form not listed in
`TITLES` has no entry screen. A file `taxora/form709_field_map.py` exists, but it is a positional
draft and there is no `data/pdf_field_maps/709-2025.json`.

- [ ] **C1** Schedule EIC (Form 1040) — module `taxora/schedule_eic_2025.py`; no map or screen.
- [ ] **C2** Form 5329 — modules `form5329.py`, `form5329_print.py`; no map or screen.
- [ ] **C3** Form 3115 — module `form3115_section_481a.py`; no map or screen.
- [ ] **C4** Form 7203 — modules `form7203.py`, `form7203_stock_basis.py`; no map or screen.
- [ ] **C5** Form 7205 — module `form7205.py`; no map or screen.
- [ ] **C6** Form 2220 — module `form2220.py`; no map or screen.
- [ ] **C7** Form 8889 — module `form8889.py`; no map or screen.
- [ ] **C8** Form 8859 — module `form8859_dc_homebuyer.py`; no map or screen.
- [ ] **C9** Schedule K-2 (Form 1065) — modules `k2_*`; no map or screen.
- [ ] **C10** Schedule K-3 (Form 1065) — modules `k3_*`; no map or screen.
- [ ] **C11** Schedule K-2 (Form 1120-S) — only the filing-exception module exists; no map or screen.
- [ ] **C12** Schedule K-3 (Form 1120-S) — same; no map or screen.
- [ ] **C13** Schedule M-3 (Form 1065) — modules `form1065_m3.py`, `form1065_m3_part23.py`; no map or screen. (The Form 1120 Schedule M-3 map exists.)
- [ ] **C14** Schedule B-1 and B-2 (Form 1065) — modules exist; no 2025 form PDF is pinned in `data/irs-2025-pdf-sha256.json` and no map exists.
- [ ] **C15** Form 1118 — module exists; the A/H/K PDF builders exist, but there is no map or entry screen for Form 1118 itself.
- [ ] **C16** Form 8611 — module exists; no map or screen.
- [ ] **C17** Form 8804 — modules exist; no map or screen.
- [ ] **C18** Form 8805 — `form8805_print.py` exists; no map or screen.
- [ ] **C19** Form 8813 — no module, map or screen (A5).
- [ ] **C20** Form 8978 — module exists; no map or screen.
- [ ] **C21** Form 8986 — module exists; no map or screen.
- [ ] **C22** Form 8082 — module exists; no map or screen.
- [ ] **C23** Form 8985 — arithmetic exists in `taxora/form8986.py` (`form8985`); no map or screen.
- [ ] **C24** Form 1041 — 12 modules exist; no map or screen.
- [ ] **C25** Schedule K-1 (Form 1041) — module exists; no map or screen.
- [ ] **C26** Form 1041 Schedules A, B, D, G, I and J — modules exist; no maps or screens.
- [ ] **C27** Form 990 — modules exist; no map or screen.
- [ ] **C28** Form 990-EZ — modules exist; no map or screen.
- [ ] **C29** Form 990-PF — modules exist; no map or screen.
- [ ] **C30** Form 990-T — modules exist; no map or screen.
- [ ] **C31** Form 990 Schedules A, C, D, G, H and I — modules exist; no maps or screens.
- [ ] **C32** Form 990 Schedules K, M, N and O — modules exist; no maps or screens.
- [ ] **C33** Form 706 — modules exist; no map or screen.
- [ ] **C34** Form 706 schedules pinned in `data/irs-2025-pdf-sha256.json` (`f706sa` through `f706sw`, `f706gsd`, `f706gst` and the rest) — modules cover only part; no maps or screens.
- [ ] **C35** Form 709 — modules exist; no map or screen.
- [ ] **C36** Form 709 Schedules A-D — modules exist; no maps or screens.
- [ ] **C37** Form 1040-NR — modules exist; no map or screen.
- [ ] **C38** Form 1040-NR Schedules OI, P and A — modules exist; no maps or screens.
- [ ] **C39** Election and information forms 2553, 8832, 851, 1122, 1120-W, 8869, 8918 — no maps or screens.
- [ ] **C40** State forms — zero state field maps exist in `data/pdf_field_maps/` (`ls data/pdf_field_maps/*-2025.json` gives 67 federal map keys only). Each state needs its own official PDFs before any map can be made.

## D. 2025 federal PDF printing gaps confirmed from code

- [ ] **D1** State returns have no official PDF print path. No `taxora/state_*pdf*.py` or state print module exists and there are no state field maps (C40).
- [ ] **D2** Official PDF printing for the Section C forms cannot be built until their field maps exist. Today the generic filler is `taxora/print_set.py` plus `taxora/pdf_fill.py`, and special builders exist only for 1040, 1065, 1120, 1120-S, 1120-H, 1125-A, 1125-E, Form 4562 (2025 Part VI and Section C, `taxora/form4562_pdf.py`), the Form 1118 Schedules A/H/K, and Form 8949 sheets.
- [ ] **D3** Form 1065 official PDF — still blank: the general partner's signature and date, the preparer's signature and date, fiscal-year dates, the remaining address parts (room/suite, city, state, country, ZIP are one combined input today), item K (no reviewed input), direct deposit (no reviewed input), attachments the instructions call for (Form 4562 itself, Schedule B-1/B-2 pages with no 2025 template or map, and the 199A statement's aggregation and other details beyond QBI, W-2 wages and UBIA). Updated 2026-12-21: page 1 item H(3) 'Other (specify)' now prints from the reviewed header input (map key `p1:w17`). Updated 2026-12-21 (pass 3): the official PDF accepts an optional print-only reviewed `header_print` keyword (2025) for tax-year beginning/ending dates, the split address parts, item K initial/final boxes and direct deposit routing/account/type; general partner and preparer signatures and dates stay blank for the signer, the return input `q` and CLI do not pass the keyword yet, and the other item K boxes have no mapped key. (`KNOWN_ISSUES.md` section "Neither return can be filed yet", entry 2a; entry V1-PRINT3)
- [ ] **D4** Form 1125-E official PDF — officer rows beyond the printed rows need an attached statement, which is not built. (`taxora/form1125e_pdf.py`)
- [ ] **D5** Print set — duplex ordering and page numbering across the set are not built. (`taxora/print_set.py` docstring)
- [ ] **D6** Form 1040 text summary — the official page layout is still listed as TODO. (`COMPLETION_CHECKLIST.md` 4.9)
- [ ] **D7** 2024 Form 1125-A and 1125-E official PDF printing is refused in `taxora/form1120s_pdf.py`. Updated 2026-12-21: the 2024 maps `1125a-2024.json` and `1125e-2024.json` are installed and pin the same PDF SHA-256 as the 2025 templates, but the template files `f1125a--2024.pdf` and `f1125e--2024.pdf` are missing from `references/federal/irs/2024`. Send those two templates (same PDF as the 2025 ones) to enable 2024 printing; the refusal message now says this. 2024 printing also has no state path.

## E. State forms needed (all 50 states and DC)

Scope note: v1.0 is federal only, and the state code stays in the repo but is not active. These items
are for the state work that comes after the federal test. Status comes from `taxora/state_*.py`,
`data/*-sources-sha256.json`, `BLOCKED_SOURCES.md` and `COMPLETION_CHECKLIST.md` section 11.
"State packet not in repo" means the repo does not name any form for that state; send the state's
current-year all-forms packet and instructions and I will list the forms from it.

- [ ] **E1 AL** Partial. Built: Form 40 (residents), Form 20S, Form 65; sources 25f40.pdf, 25f40bk.pdf, 25f20s.pdf, 25f65.pdf are in `references/state-local/US-AL/2025/`. Missing: Form 20C and Business Privilege Tax files (`BLOCKED_SOURCES.md`); Form 40NR, Form 40A, Form 40V, part-year Form 40, Schedule OC/CR credits, Schedules B/C/PC/PAB, the Form 2220AL penalty, composite returns and nonresident withholding (`taxora/state_al_form40.py`, `state_al_form20s.py`, `state_al_form65.py`).
- [ ] **E2 AK** No module or source pin in repo. State packet not in repo.
- [ ] **E3 AZ** No module or source pin in repo. State packet not in repo.
- [ ] **E4 AR** Partial. Built: AR1000F (full-year resident, lines 25-30). Pinned files are not on disk here: `2025_TaxTables.pdf`, `2025_AR1000F_and_AR1000NR_Instructions.pdf` (`BLOCKED_SOURCES.md`; `data/ar-2025-sources-sha256.json`). Missing: AR1000NR, AR schedules (including AR-OI), credits, lines 31+, Low Income Tax Table, pass-through and corporate returns (`taxora/state_ar_ar1000f.py`).
- [ ] **E5 CA** No module or source pin in repo. State packet not in repo.
- [ ] **E6 CO** No module or source pin in repo. State packet not in repo.
- [ ] **E7 CT** No module or source pin in repo. State packet not in repo.
- [ ] **E8 DE** No module or source pin in repo. State packet not in repo.
- [ ] **E9 DC** No module or source pin in repo. State packet not in repo.
- [ ] **E10 FL** Partial. Built: F-1120 corporate (Schedule I and II result lines 1-17); sources f1120.pdf, f1120n.pdf in `references/state-local/US-FL/2025/`. Missing: Schedules I-V, Schedule R, apportionment, F-1120X, F-2220, F-7004 (`taxora/state_fl_f1120.py`).
- [ ] **E11 GA** Partial. Built: Form 500 (full-year residents, lines 7c-31), Schedule 1, net worth tax Forms 600/600S, the other-state credit worksheet; sources it511.pdf, it611.pdf, it611s.pdf in `references/state-local/US-GA/2025/`. Missing PDFs: printed 2025 Forms 600 and 600S (`BLOCKED_SOURCES.md`). Missing code: Form 500 Schedule 3, the UET penalty calculation on line 42, the income tax side of Form 600, Schedule 2 apportionment, Schedule 4 penalties and interest, and parts of Schedule 1 (`taxora/state_ga_form500.py`, `state_ga_schedule1.py`, `state_ga_net_worth_tax.py`).
- [ ] **E12 HI** No module or source pin in repo. State packet not in repo.
- [ ] **E13 ID** No module or source pin in repo. State packet not in repo.
- [ ] **E14 IL** No module or source pin in repo. State packet not in repo.
- [ ] **E15 IN** No module or source pin in repo. State packet not in repo.
- [ ] **E16 IA** No module or source pin in repo. State packet not in repo.
- [ ] **E17 KS** No module or source pin in repo. State packet not in repo.
- [ ] **E18 KY** No module. Blocked: 2025 Form 740 packet, Schedule A, and 740-NP (every revenue.ky.gov PDF returned HTTP 403). (`BLOCKED_SOURCES.md`, `REMAINING_WORK.md`)
- [ ] **E19 LA** Partial. Built: IT-540 workpaper and CIT-620 Schedule H workpapers; child-care and school-readiness credits (`taxora/state_la.py`, `state_la_credits.py`). The module cites IT540i-WEB-2025-Revised-7-26.pdf, IT540WEB-BC-2025-F.pdf, Cit620i-2025-revised 4-10-2026 FINAL.pdf and Cit620WEB-BC-2025-revised 4-10-26-F FINAL.pdf; these files are not in `references/state-local/` here and there is no LA pin manifest in `data/`. More LA forms are not named in the repo.
- [ ] **E20 ME** No module or source pin in repo. State packet not in repo.
- [ ] **E21 MD** No module or source pin in repo. State packet not in repo.
- [ ] **E22 MA** No module or source pin in repo. State packet not in repo.
- [ ] **E23 MI** No module or source pin in repo. State packet not in repo.
- [ ] **E24 MN** No module or source pin in repo. State packet not in repo.
- [ ] **E25 MS** Partial. Built in 13 `state_ms*.py` modules: Form 80-105 resident individual (`state_ms.py`, `state_ms_income_schedule.py`, `state_ms_nonbusiness.py`, `state_ms_loss_schedule.py`), corporate 83-105/83-100 (`state_ms_corporate.py`, `state_ms_corporate_return.py`), 83-125, 83-110, 84-401, 84-161, 84-122, 84-105, 84-110; sources in `references/state-local/US-MS/2025/`. Missing: nonresident/part-year returns, itemized deductions, credits (per-credit limits on 84-401), use tax, catastrophe tax, interest/penalties; Forms 84-124, 84-125 (PTE), 84-131, 84-132, 84-150, 84-155, 83-305, K-1 matching and composite agreements (`taxora/state_ms*.py` docstrings). Open judgment call V1-MS84401 (`docs/DECISIONS_V1.md`).
- [ ] **E26 MO** No module or source pin in repo. State packet not in repo.
- [ ] **E27 MT** No module or source pin in repo. State packet not in repo.
- [ ] **E28 NE** No module or source pin in repo. State packet not in repo.
- [ ] **E29 NV** No module or source pin in repo. State packet not in repo.
- [ ] **E30 NH** No module or source pin in repo. State packet not in repo.
- [ ] **E31 NJ** No module or source pin in repo. State packet not in repo.
- [ ] **E32 NM** No module or source pin in repo. State packet not in repo.
- [ ] **E33 NY** No module or source pin in repo. State packet not in repo.
- [ ] **E34 NC** Partial. Built: Form D-400 (full-year resident, lines 6-34); sources d400f.pdf, d401i.pdf in `references/state-local/US-NC/2025/`. Missing: Schedules S, A, PN, AM, Form D-400TC credits, part-year/nonresident returns, penalty/interest calculation, direct deposit (`taxora/state_nc_d400.py`).
- [ ] **E35 ND** No module or source pin in repo. State packet not in repo.
- [ ] **E36 OH** No module or source pin in repo. State packet not in repo.
- [ ] **E37 OK** No module. Blocked: 2025 Form 511 packet with its tax tables (every oklahoma.gov 2025 Form 511 URL returned 404). (`BLOCKED_SOURCES.md`, `REMAINING_WORK.md`)
- [ ] **E38 OR** No module or source pin in repo. State packet not in repo.
- [ ] **E39 PA** No module or source pin in repo. State packet not in repo.
- [ ] **E40 RI** No module or source pin in repo. State packet not in repo.
- [ ] **E41 SC** Partial. Built: SC1040 (full-year resident, lines 1-34); pinned files missing on disk here: SC1040Instr_2025.pdf, SC1040TT_2025.pdf, IITPacket_2025.pdf (`BLOCKED_SOURCES.md`; `data/sc-2025-sources-sha256.json`). Missing: Schedule NR, I-335, SC1040TC credits, pass-through and corporate returns (`taxora/state_sc_sc1040.py`).
- [ ] **E42 SD** No module or source pin in repo. State packet not in repo.
- [ ] **E43 TN** Partial. Built: FAE 170 franchise and excise tax (`taxora/state_tn_fae170.py`); pinned file missing on disk here: fae170i.pdf (`data/tn-2025-sources-sha256.json`). Missing: Schedules D, E, G, J, N-R, T, short-period worksheets, Schedule F2, Industrial Machinery Credit. Open judgment call V1-TNFAE170 (`docs/DECISIONS_V1.md`).
- [ ] **E44 TX** Partial. Built: franchise tax report year 2025 (`taxora/state_tx_franchise.py`); the module cites `references/state-local/US-TX/2025/05-914.pdf`, which is not in `references/` here, and there is no TX pin manifest in `data/`. Missing: COGS and compensation detail rules, Form 05-158-B credits, combined group, tiered partnership, nexus determinations.
- [ ] **E45 UT** No module or source pin in repo. State packet not in repo.
- [ ] **E46 VT** No module or source pin in repo. State packet not in repo.
- [ ] **E47 VA** Partial. Built: Form 760 (resident, lines 3-36); sources 760-2025.pdf, 2025-760-instructions.pdf in `references/state-local/US-VA/2025/`. Missing: 760PY/763, Schedules ADJ, A, CR, OSC, STA, VAC, the age deduction worksheet, the spouse tax adjustment worksheet, the Tax Table lookup, direct deposit (`taxora/state_va_form760.py`). Open judgment call V1-VA760 (`docs/DECISIONS_V1.md`).
- [ ] **E48 WA** No module or source pin in repo. State packet not in repo.
- [ ] **E49 WV** Partial. Built: IT-140 (full-year resident, lines 1-28); pinned files missing on disk here: it140.PersonalIncomeTaxFormsAndInstructions.2025.pdf, it140.TaxRateSchedules.2025.pdf, it140.TaxTable.2025.pdf (`data/wv-2025-sources-sha256.json`). Missing: Schedule M, the exclusion worksheet, Schedule SCTC-A, credits, IT-210, Schedule UT, part-year/nonresident schedule, direct deposit (`taxora/state_wv_it140.py`).
- [ ] **E50 WI** No module or source pin in repo. State packet not in repo.
- [ ] **E51 WY** No module or source pin in repo. State packet not in repo.

Summary table (states with code in the repo):

| State | Built | Modules | What the repo names as missing |
|---|---|---|---|
| AL | Partial | `state_al_form40.py`, `state_al_form20s.py`, `state_al_form65.py`, `state_al_tables_2025.py` | 20C/BPT PDFs, 40NR, 40A, 40V, Schedule OC/CR credits, Schedules B/C/PC/PAB, composite and nonresident withholding |
| AR | Partial | `state_ar_ar1000f.py` | AR1000NR, schedules, credits, pass-through and corporate; two pinned PDFs not on disk |
| FL | Partial | `state_fl_f1120.py` | Schedules I-V, R, apportionment, F-1120X, F-2220, F-7004 |
| GA | Partial | `state_ga_form500.py`, `state_ga_schedule1.py`, `state_ga_net_worth_tax.py`, `state_ga_other_state_credit.py` | 600/600S printed forms; Schedule 3, UET penalty, Schedule 2 ratio, Schedule 4, parts of Schedule 1 |
| LA | Partial | `state_la.py`, `state_la_credits.py` | Sources not in `references/`; more forms not named in repo |
| MS | Partial | 16 `state_ms*.py` modules | Nonresident/part-year, itemized deductions, credit limits, use tax, catastrophe tax, interest/penalties, Forms 84-124, 84-125, 84-131, 84-132, 84-150, 84-155, 83-305, K-1 matching, composite agreements |
| NC | Partial | `state_nc_d400.py` | Schedules S, A, PN, AM, D-400TC, part-year/nonresident, penalty/interest, direct deposit |
| SC | Partial | `state_sc_sc1040.py` | Schedule NR, I-335, SC1040TC, pass-through and corporate; three pinned PDFs not on disk |
| TN | Partial | `state_tn_fae170.py` | Schedules D, E, G, J, N-R, T, short-period worksheets, Schedule F2, Industrial Machinery Credit; one pinned PDF not on disk |
| TX | Partial | `state_tx_franchise.py` | COGS/compensation detail, Form 05-158-B credits, combined group, tiered partnership, nexus; cited source not in `references/` |
| VA | Partial | `state_va_form760.py` | 760PY/763, Schedules ADJ/A/CR/OSC/STA/VAC, age and spouse worksheets, Tax Table lookup, direct deposit |
| WV | Partial | `state_wv_it140.py` | Schedule M, exclusion worksheet, SCTC-A, credits, IT-210, Schedule UT, nonresident schedule, direct deposit; three pinned PDFs not on disk |

## F. Part-year and nonresident gaps named in the repo

- [ ] **F1** North Carolina — Schedule PN (taxable percentage) is refused by `taxora/state_nc_d400.py`.
- [ ] **F2** South Carolina — Schedule NR is refused by `taxora/state_sc_sc1040.py`.
- [ ] **F3** Virginia — Form 760PY and Form 763 are refused by `taxora/state_va_form760.py`.
- [ ] **F4** Arkansas — AR1000NR is refused by `taxora/state_ar_ar1000f.py`.
- [ ] **F5** Alabama — part-year Form 40 deduction rule and Form 40NR are not built (`taxora/state_al_form40.py`).
- [ ] **F6** Georgia — Form 500 Schedule 3 proration is built (2026-12-21, pass 3): `taxora/state_ga_schedule3.py` computes lines 1-14 from the pinned IT-511 booklet pages 26-28 (reproduces the page 27 example) and `taxora/state_ga_form500.py` uses line 14 for line 15a when `part_year_or_nonresident=True` (inactive in v1.0; states need `TAXORA_STATES`). Still refused: the part-year/nonresident prorated exclusion on Georgia Schedule 1 (`taxora/state_ga_schedule1.py`).
- [ ] **F7** West Virginia — the nonresident calculation schedule is refused by `taxora/state_wv_it140.py`.
- [ ] **F8** Mississippi — nonresident and part-year returns, itemized deductions, credits, use tax, catastrophe tax, interest and penalties fail closed (`taxora/state_ms.py`).
- [ ] **F9** Pass-through nonresident withholding and composite returns — not built for Alabama Forms 20S and 65 (`taxora/state_al_form20s.py`, `taxora/state_al_form65.py`).
- [ ] **F10** Confirm the part-year/nonresident forms to send for the states above. `ROADMAP.md` (line 60) and `REMAINING_WORK.md` moved "state part-year and nonresident returns, state additions and subtractions schedules, state credits, and state pass-through and corporate returns for most states" after v1.0; `docs/missing-features-research.md` lists part-year and nonresident returns as open. If the state packet contains those forms, send them with the packet.

## G. Send these first (top 20, ordered by what unblocks the most work)

- [ ] **G1** `f8979.pdf` and `i8979.pdf` (2025 Form 8979 and instructions at the pinned hash) — unblocks the BBA path (A1, A2).
- [ ] **G2** Form 8804 and Form 8805, Rev. December 2025, with instructions — unblocks Section 1446 withholding (A3, A4).
- [ ] **G3** Form 8813, Rev. December 2025 — the only missing 1446 form module (A5).
- [ ] **G4** Form 8992 (2025) and instructions — corporate GILTI/NCTI (A14).
- [ ] **G5** Form 8991 with matching 2025 instructions — corporate BEAT (A15).
- [ ] **G6** Schedule R (Form 706), 2025 revision (A11).
- [ ] **G7** Schedules J and L (Form 990), 2025 revision (A12, A13).
- [ ] **G8** Form 8867 (2025 revision) (A6).
- [ ] **G9** Form 8379 (2025) and instructions (A7).
- [ ] **G10** Form 5472 (2025) and instructions (A8).
- [ ] **G11** Form 8858 (2025) and instructions (A9).
- [ ] **G12** Form 8938 (2025) and instructions (A10).
- [ ] **G13** Instructions for Form 4972 (2025) with the Tax Rate Schedule (A16).
- [ ] **G14** Arkansas pinned files: `2025_TaxTables.pdf`, `2025_AR1000F_and_AR1000NR_Instructions.pdf` (E4).
- [ ] **G15** South Carolina pinned files: `SC1040Instr_2025.pdf`, `SC1040TT_2025.pdf`, `IITPacket_2025.pdf` (E41).
- [ ] **G16** Tennessee pinned file: `fae170i.pdf` (E43).
- [ ] **G17** West Virginia pinned files: `it140.PersonalIncomeTaxFormsAndInstructions.2025.pdf`, `it140.TaxRateSchedules.2025.pdf`, `it140.TaxTable.2025.pdf` (E49).
- [ ] **G18** Kentucky 2025 Form 740 packet, Schedule A, and 740-NP (E18).
- [ ] **G19** Oklahoma 2025 Form 511 packet with tax tables (E37).
- [ ] **G20** Other state source PDFs not in `references/`: Georgia printed 600 and 600S, Alabama 20C and BPT, Louisiana IT-540/CIT-620 files, Texas 05-914.pdf (E11, E1, E19, E44).

## Other years (not counted above)

- **2024:** 77 files in `data/irs-2024-pdf-sha256.json` failed to download (404) and are not pinned; the open
  items are listed in `YEAR_2024_STATUS.md` (states, niche returns, parts of the 1040 capital path, 1065
  Schedule B pages 2-4 and 1120-S page 2 maps, and more).
- **2026:** 122 files in `data/irs-2026-pdf-sha256.json` were still 2025 revisions (`not_2026`), and 38 more
  could not be classified (`failed`). Open items are in `YEAR_2026_STATUS.md`.
