# Taxora completion checklist (live)

Status: DONE = built and tested in this repo. PARTIAL = some code and tests, not the whole item. TODO = not started.
Every item is finished only when it has a UI path, a test, and a printed or exported output where the item calls for one.
Updated by the loop after each verified change.

## 1. Engine and rules foundation
- 1.1 DONE  Exact money (taxora/money.py) and deterministic Decimal calculations
- 1.2 PARTIAL  Versioned rule packages per year and form (coverage registry exists; packages pinned for 1120-H 2025 only)
- 1.3 TODO  Authoritative source pinning for every form and year (SHA-256 of each official PDF)
- 1.4 DONE  Single authoritative engine decision recorded in ARCHITECTURE.md (root file, cites docs/architecture.md and docs/upstream-evaluation.md)
- 1.5 DONE  Dependency graph with cycle and missing-input checks (taxora/engine.py _ordered_rules and MISSING_INPUT; tests/test_engine.py 19 tests OK)
- 1.6 TODO  Historical rule years 2010-2024 each verified against its own official form and instructions

## 2. Diagnostics and error guidance (every return)
- 2.1 PARTIAL  Blocking diagnostics for critical issues
- 2.2 PARTIAL  Each diagnostic names (taxora/diagnostics.py enforces form, line, message and fix, 6 tests; balance-check done; HOA qualification and payments refusals migrated via taxora/diagnostics.py DiagnosticError, 5 tests in tests/test_hoa_diagnostics.py; HOA income classification refusals migrated too; individual_*, corporate and other modules still raise plain errors, so 2.2 stays PARTIAL) the form line and the exact fix (for example: "Balance sheet does not balance: assets 1,200.00 vs liabilities plus equity 1,150.00; difference 50.00 in Accounts Receivable, check opening balances")
- 2.3 TODO  Diagnostics link to the input screen that fixes them
- 2.4 DONE  Balance-sheet and trial-balance balancing checks with a difference report (taxora/balance_check.py, 8 tests)
- 2.5 DONE  Schedule L, M-1, M-2 and M-3 tie-out diagnostics (taxora/schedule_m3.py: Part I line 11 vs Part II 30(a), Part II 30(d) vs page 1 line 28, 6 tests; Part II reconciliation line items themselves TODO under 5.x/7.x) (taxora/schedule_l.py: Schedule L line 15 total assets vs line 28 total liabilities and equity, lines verified against printed Form 1120 PDF, 2 tests; M-1 lines 1-10 and tie to page 1 line 28 in taxora/schedule_m1.py, 4 tests; M-2 lines 1-8 and tie to Schedule L line 25 in taxora/schedule_m2.py, 7 tests; M-3 TODO)

## 3. Form 1120-H (homeowners association), 2025
- 3.1 DONE  Lines 8-25 arithmetic (2025 pinned)
- 3.2 DONE  Section 528 60% gross-income and 90% expenditure tests (taxora/hoa_qualification.py)
- 3.3 DONE  Exempt-function income classification with citations (taxora/hoa_income_classification.py)
- 3.4 DONE  Required attachments check, lines 5, 6, 7, 14, 15, 21 (taxora/hoa_attachments.py)
- 3.5 DONE  Lines 21-25 support, 23g, 24, 25 (taxora/hoa_payments.py)
- 3.6 PARTIAL  Printable line summary with form captions (taxora/hoa_print.py); official layout TODO
- 3.7 DONE  Association types: condominium and residential 30%, timeshare 32% (tests/test_hoa_association_types.py)
- 3.8 DONE  Multi-year: 2024 and 2025 pinned; other years report unsupported (tests: test_engine unsupported-year cases, test_coverage)
- 3.9 TODO  HOA user screen: enter income, classify, see tests, see errors with fixes

## 4. Form 1040 (personal) and schedules
- 4.1 PARTIAL  Form 1040 tax chain (income to AGI to deductions to tax to credits to payments): line arithmetic 9 through 37 with explicit required inputs (taxora/form1040_chain.py, 10 tests in tests/test_form1040_chain.py). Source inputs (1z, 2b, 12e, 16, 19, 20, 23, 25d, 27a-31) still come from the existing workpapers and are not yet wired into this chain; that wiring and the Form 1040 printable check are TODO
- 4.2 PARTIAL  Schedule A, B, C, D, E, SE, 1 (verified 2025 against printed PDFs and 2025 instructions; sha256 in PROGRESS.md). Built: Schedule A SALT worksheet now starts from AGI (taxora/individual_schedule_a.py, 2 tests, 30% verified); Schedule B Parts I-III (7 tests); Schedule C Parts I-V, Part III COGS computed from lines 35-41, Part IV and 8829 requirements (taxora/schedule_c.py, 14 tests); Schedule E Parts I-IV and line 41 (13 tests); Form 4835 lines 1-32 including 24 (taxora/farm_rental_4835.py, 6 tests); Form 8582 Parts I-III with prior-year CRD worksheet (taxora/form8582.py, 10 tests); Parts IV-VIII allocation with reconciliation (taxora/form8582_allocation.py, 7 tests). Gaps: Form 8582 Part IX (activity losses on two forms) refused; CRD amounts are not allocated in Parts VI-VIII (refused in allocation path); MFS 8582 rules refused; Schedule A foreign and territorial exclusions refused.
- 4.3 PARTIAL  Form 8949 and Schedule D reconciliation (taxora/form8949.py: box A-L totals with column (g) code rule, routing to Schedule D lines 1b, 2, 3, 8b, 9, 10, lines 7/15/16 with inputs 1a, 4-6, 8a, 11-14; ties to capital_amounts; 10 tests. Form 8949 printed output TODO; box/line mapping verified against 2025 f8949.pdf and f1040sd.pdf text with pdftotext, sha256 90564c8b... and 274513891... ; carryover and Form 4797 inputs are not computed here)
- 4.4 PARTIAL  Schedules 2 and 3, Form 5329, Form 8960 (net investment income): Form 8960 lines 12-17 done (taxora/niit_8960.py, 7 tests; thresholds from i8960.pdf; line 12-17 structure checked against f8960--2025.pdf, sequence 72); Schedule 2 and Schedule 3 line totals done (taxora/individual_schedules_2_3.py, 13 tests; line structure from f1040s2--2025.pdf and f1040s3--2025.pdf; leaf values from other forms are caller inputs); Form 5329 Parts I-IX line arithmetic (taxora/form5329.py, 15 tests in tests/test_form5329.py; lines from f5329--2025.pdf; year-end account values and other-form inputs are caller inputs). Not built: Schedule 2 line 8 wiring and the printed form
- 4.5 PARTIAL  Form 6251 alternative minimum tax: no-capital-gain path for 2025 (taxora/amt_6251.py, 10 tests; f6251--2025.pdf sha256 6995bfd2...; line 5 exemption phase-out from the Exemption Worksheet in i6251--2025.pdf sha256 b130e873...). Refused: MFS line 4 above $900,350, capital-gain/qualified-dividend AMT worksheet (Part III), Part I line 2c-2t and line 3 adjustments beyond those allowed
- 4.6 DONE  Social Security taxation worksheet (Pub 915) for Worksheet 1 (taxora/social_security_taxable.py, 6 tests; source p915--2025.pdf sha256 44c4053d...; Worksheets 2-4 for lump sums and MFS-with-spouse not built and refused)
- 4.7 PARTIAL  QBI deduction: Form 8995 simplified computation (taxora/individual_regular_tax.py, source f8995--2025.pdf sha256 55380ad2...). Form 8995-A Parts II-IV (taxora/form8995a.py, 11 tests; f8995a--2025.pdf sha256 3362db81...): W-2/UBIA limit, Part III phase-in, REIT/PTP component, income limitation. Refused: SSTB, patron reduction (line 14), DPAD (line 38), negative trade QBI (carryforward)
- 4.8 PARTIAL  Lines 1-20 checked against f1040s8--2025.pdf (taxora/individual_credits.py, tests via discover). Credit Limit Worksheet A (line 13) is not in the form text and stays unverified. Source was blocked; now present. Child tax credit and education credits (Form 8812, 8863). f8812.pdf from irs.gov/pub/irs-pdf is the 2011 revision (Form 8812 (2011), sha256 b455b070...); irs-prior/f8812--2025.pdf returns 404. No 2025 amounts coded until a 2025 revision is read.
- 4.9 PARTIAL  Printable Form 1040 with captions and attachments list (taxora/form1040_print.py; 2025 captions and Schedule sequence numbers checked against the PDFs, 18 tests in tests/test_form1040_print.py; Form 8960 back in the catalog at sequence 72 from f8960--2025.pdf; official page layout TODO)
- 4.10 PARTIAL  Personal return user screen with error guidance: headless model taxora/personal_return_screen.py and Tk view taxora/ui_personal_return_screen.py; guidance rows coloured by severity from the reviewed ui_theme palette; 44 tests pass (tests/test_personal_return_screen.py, tests/test_ui_personal_return_screen.py). Not yet done: visual check in the running app; design review against design-system/taxora/MASTER.md (generated for an invoice category); printed or exported output

## 5. Partnership (Form 1065) and K-1s
- 5.1 PARTIAL  1065 allocation and outside basis workpapers
- 5.2 TODO  Form 1065 ordinary income and deductions chain
- 5.3 TODO  Schedules K, L, M-1, M-2, M-3 and Schedule K-1 printing
- 5.4 TODO  K-2 and K-3 (foreign and international items)
- 5.5 TODO  Printable Form 1065 and K-1 set

## 6. S corporation (Form 1120-S) and K-1s
- 6.1 PARTIAL  S-corp allocation and shareholder basis (Form 7203)
- 6.2 TODO  Form 1120-S income, deductions and tax chain
- 6.3 PARTIAL  Schedules K line 18, L line 15/27 tie, M-1 (lines 1-8 and result = K line 18), M-2 one-column roll-forward (taxora/form1120s_schedules.py, 12 tests; captions from 2025 f1120s). TODO: Schedule K line-by-line printing, M-2 all four columns, Schedule K-1 printing (captions not verified)
- 6.4 PARTIAL  Printable Form 1120-S page 1 (existing) and Schedule K-1 amount boxes 1-13 and box 15 codes A-F and box 16 codes A-F and box 17 codes (A-R, U, V, AA-AC, AJ, AN, AP, AS-AW, BA, ZZ; reserved letters omitted) with printed captions from f1120ssk--2025.pdf and the box 17 code headings in i1120ssk--2025.pdf (taxora/form1120s_print.py, K1_LINES; tests/test_form1120s_print.py, 61 K-1 captions). Boxes 14, 18, 19 printed as checkboxes ([X]/[ ]) with printed captions (K1_CHECKBOXES, tests pass). PARTIAL: box 14 Schedule K-3 not built; 18/19 attached statements not built. TODO: box 13 codes (about 45), box 10 codes, K-1 page and attachments set, Schedules K/L/M-1/M-2 printing

## 7. Corporate (Form 1120)
- 7.1 PARTIAL  Corporate chain (Schedule J, Form 8990, NOL, charitable): Schedule J income tax lines 1a-12 and NOL 80% limit (taxora/form1120_chain.py, 7.2); Form 8990 lines 7-22 (10.4); charitable 10% limit with 5-year carryover, line 19 (taxora/corporate_charitable.py, 5 tests); NOL carryover roll-forward at the 80% limit (taxora/corporate_nol_roll.py, 5 tests; carryover period not in pinned text, expiry not modeled). TODO: Schedule J credits (5a-5f) and other taxes, carryover-period verification, carryover tracking across years in the file
- 7.2 PARTIAL  Full 1120 income, deductions and tax computation (taxora/form1120_chain.py, 15 tests): page 1 lines 1c, 3, 11, 27, 28, 29c, 30, 31, 35, 36; line 29a NOL limited to 80% of line 28 less special deductions (post-2017 NOLs only); Schedule J lines 1a, 2, 4, 6, 7, 10, 11a, 12 with 1a = 21% of line 30 (i1120--2025.pdf sha256 49476a6f..., line 1a text verified). Refused: Schedule J credits 5a-5f, AMT, other taxes, pre-2018 NOL layer, Schedule C special deduction detail; 21% rate verified against instructions, Schedule J line-by-line tie pending
- 7.3 TODO  Schedules L, M-1, M-2, M-3 full tie-out
- 7.4 PARTIAL  Printable Form 1120 set: page 1 captions (42 lines) checked against f1120--2025.pdf text, all match; Schedule J, L, M-1, M-2 printed (taxora/form1120_print.py, 23 tests). TODO: Schedule K, M-3 printing (see 7.5), attachments set
- 7.6 PARTIAL  Form 1120 page 1 lines 1a-30 arithmetic with every printed input entered and blanks never treated as zero (taxora/form1120_page1.py, 8 tests). Not applied here: line 19 limit, line 29a 80% NOL limit (form1120_chain.py). NOTE: form1120_chain.compute sums only some income and deduction lines (omits 6-9 and 12, 14-16, 18, 19, 21, 23-25); reconcile before use
- 7.7 PARTIAL  Schedule J lines 1a-12 with the 21% rate under IRC 11(b) on page 1 line 30, all printed entry lines required, line 12 tie to page 1 line 31 (taxora/form1120_schedule_j.py, 11 tests). Credits on 5a-5f are summed, not checked against their forms. Duplicate older logic in taxora/form1120_chain.py schedule_j (refuses credits) to be reconciled. Lines 13-23 payments not built
- 8.5 PARTIAL  Form 1065 page 1 lines 1a-23 arithmetic: 1c, 3, 8, 16c, 22, 23 with every printed input entered and blanks never zero (taxora/form1065_page1.py, 9 tests). Line 16c has no caption in the 2025 PDF text (marked unverified). Not computed: guaranteed payment, deduction limits and Schedules K and K-1
- 8.6 PARTIAL  Form 1065 Schedule K: lines 1-13e captions, line 1 tie to page 1 line 23, 3c and 4c arithmetic; lines 14a-21 captions from the 2025 PDF and completeness check with checkboxes 16a and 16b (taxora/form1065_schedule_k.py, 11 tests). Not built: the Analysis of Net Income block (Schedule K line 1 analysis) and the right-hand total column; Schedule K-2 and K-3 items
- 7.5 PARTIAL  Schedule M-3 (Form 1120, Rev. 12-2019, the 2025 revision per i1120sm3--rev.pdf): Part I (taxora/form1120_m3_part1.py, 10 tests), Part II (taxora/form1120_m3_part2.py, 11 tests), Part III with line 27 sign check (taxora/form1120_m3_part3.py, 10 tests), and the tie-out to Part I line 11, Part II line 30 and Schedule M-1 line 1 (taxora/form1120_m3_tieout.py, 7 tests). Source: IRS 2025 PDFs; OpenTaxSolver has no M-3 code. TODO: line 26 and line 27 totals, line 23g caption continuation not verified in the PDF text

## 8. Other federal returns
- 8.1 PARTIAL  Form 1041 (estates and trusts): page 1 lines 1-24, Schedule B lines 1-15, Schedule G line 1a/9 tax on 2025 rate schedule (taxora/form1041_chain.py, 2025 f1041 and i1041 pinned; tests in tests/test_form1041_chain.py). Refused: accumulation (Schedule J), ESBT/grantor/other entity types, capital gain and qualified dividend tax worksheets, NOL, Schedule D/I/J, AMT, credits. TODO: printable 1041 layout, user screen
- 8.7 PARTIAL  Form 1041 page 1 lines 1-24 printed captions checked against the 2025 PDF text, with a print model that shows MISSING for blanks (taxora/form1041_page1_print.py, 5 tests). Arithmetic remains in taxora/form1041_chain.py. Lines 25 onward (payments and tax) not built
- 8.8 PARTIAL  Form 1120-PC page 1 lines 1-20 arithmetic (4, 7, 9, 10, 14, 15a, 17, 19, 20) with printed inputs required and blanks never zero (taxora/form1120pc_page1.py, 7 tests). Not built: taxable income from Schedule A (line 1 entered), the 21% income tax on line 3a (entered), Schedules A/B/C/F/G/H/PH, Schedule M-3 for 1120-PC, and line 21 refund routing
- 8.9 PARTIAL  Form 1041 Schedule B lines 1-15: printed captions from the 2025 PDF and print model (taxora/form1041_schedule_b_print.py, 9 tests). Arithmetic is the existing schedule_b in taxora/form1041_chain.py, tested against the printed notes for lines 7, 11, 14 and 15. Not built: accumulation distributions (Schedule J), refused in the chain
- 8.10 PARTIAL  Form 1120-PC Schedule I (Other Information; the form has no Schedule K): captions for lines 1-20 from the 2025 PDF, with 5pct and 16amt fill-ins and 7a/7b/13a/13b amounts (taxora/form1120pc_schedule_i.py, 10 tests). Print model only; no arithmetic. Not built: Schedule I line 6b/6c detail, line 13c computation, and Schedules A/B/C/F/G/H/PH, M-3 for 1120-PC
- 8.11 PARTIAL  Form 1041 Schedule G Parts I-II and Other Information 1-15: printed captions from the 2025 PDF, print model with MISSING for blanks (taxora/form1041_schedule_g_print.py, 11 tests). Other Information uses an oi prefix; fill-ins oi1amt and oi3country. Arithmetic stays in taxora/form1041_chain.py. Not built: Schedule G line 1a/9 user screen, ESBT worksheet line 4, Form 4972, Form 8611, Form 1041-T, Form 965-A, Form 1062 inputs
- 8.12 PARTIAL  Form 1041 Schedule I (AMT, estates and trusts) lines 1-83 and Parts I-IV: printed captions from the 2025 PDF, long captions wrapped not truncated, print model with MISSING for blanks (taxora/form1041_schedule_i_print.py, 9 tests). No arithmetic. Not built: the computation itself, the fixed threshold amounts printed on lines 45, 62 and 68 (caller inputs), ESBT detail, Schedule I Part II lines 36-37 sourcing from Schedule B
- 8.2 TODO  Form 990 family (exempt organizations)
- 8.3 TODO  Forms 706 and 709 (estate and gift)
- 8.4 TODO  Form 1040-NR

## 9. Depreciation and basis
- 9.1 DONE  MACRS half-year and mid-quarter tables (verified against Pub 946)
- 9.2 DONE  Form 4562 Part III workpaper
- 9.3 DONE  Section 179 2025: $2,500,000 maximum, $4,000,000 phase-out threshold, $31,300 SUV cap (taxora/section179.py, 11 tests; source: 2025 Form 4562 instructions, What's New). Other years refused.
- 9.4 PARTIAL  Bonus depreciation by year: 2025 rates (100% after Jan 19 2025; 40%/60% transitional and pre-Jan 20 2025) in taxora/bonus_depreciation.py, 14 tests. Election-out statement text now from i4562--2025.pdf (sha256 5c1c95b7...), election_out_statement. TODO: acquisition-date edge cases; other years
- 9.5 PARTIAL  Form 4797 Parts I and II (taxora/form4797.py, 9 tests; f4797--2025.pdf sha256 e8ab787f...; line 9 to Schedule D, line 18b split). Not built: Part III lines 19-32 (sections 1245/1250 etc.), Part IV recapture lines 33-35, line 6 and 13 sourcing
- 9.6 PARTIAL  Form 4562 Part V listed property (taxora/form4562_listed_property.py, 7 tests; f4562--2025.pdf sha256 c05f9d1f...): Section B lines 30-33 mileage and business %, 24a/24b evidence refusals, Section A line 26/27 routing and lines 28-29. Not built: Section A cost and depreciation columns, Section C employer exceptions, Part VI

## 10. Carryforwards and limits
- 10.1 DONE  Form 6198 at-risk and Form 8582 passive (loss_limitations)
- 10.2 DONE  Capital loss carryforward: 2025 Schedule D Capital Loss Carryover Worksheet lines 6 and 14 (taxora/capital_loss_carryover.py, 5 tests; transcribed from i1040sd.pdf sha256 650643a6...; other years not built)
- 10.3 TODO  NOL carryforward by year
- 10.4 PARTIAL  Form 8990 business interest limitation, non-pass-through core (taxora/business_interest_8990.py, 11 tests; i8990--2025.pdf sha256 001d2a9c...; f8990--2025.pdf sha256 60eb4a97... Rev. 12-2025). Lines 7-15 and 17-20 combined into lines 16, 21, 22 as printed. Refused/not built: pass-through amounts computed (lines 12, 15, 19 are inputs only), excess carryforward schedules (lines 23-25, 33-46); carryforward is an input, not tracked across years
- 10.5 PARTIAL  General business credit: Form 3800 Part II Sections A-D (taxora/form3800.py, 9 tests; f3800--2025.pdf sha256 cdfb169a...). Section B/C/D lines 18-38 computed from entered Part III/IV amounts (lines 25, 30, 33-35 are inputs). Refused/not built: Part III and IV credit detail computation, carryforwards tracked across years

## 11. State and local
- 11.1 PARTIAL  Texas franchise tax, report year 2025, single entity (taxora/state_tx_franchise.py, 30 tests in tests/test_state_tx_franchise.py; source references/state-local/US-TX/2025/05-914.pdf, text-readable: rates 0.75% / 0.375% retail-wholesale / 0.331% EZ, $2,470,000 no-tax-due, $20M EZ limit, margin = lowest of 70%, revenue less COGS, revenue less compensation (capped $450,000 per person), revenue less $1M; apportionment factor rounded to 4 places). TODO: COGS and compensation detail rules, benefits, Item 28 deductions, credits, combined group and tiered partnership, nexus, rounding rule for printed lines (cents used), printed Form 05-158-A layout, and the TX state_registry status (still unsupported)
- 11.2 PARTIAL  Mississippi individual and corporate: corporate 2025 income tax bands (0/4/5%) and franchise tax ($0.75 per $1,000 over $100,000, $25 minimum) from the 2025 CIT 83-100 instructions (taxora/state_ms_corporate.py, 11 tests). Caller supplies apportioned amounts. TODO: MS taxable income adjustments, apportionment, capital definition, 83-105 line layout, minimum-tax applicability (unverified), individual 80-105 (2025 PDF not in references: BLOCKED)
- 11.3 TODO  Louisiana individual and corporate
- 11.4 DONE  Nationwide state registry with unsupported markers (taxora/state_registry.py: 50 states + DC, all unsupported with reason, unknown codes refused; 4 tests in tests/test_state_registry.py)

## 12. Aera integration
- 12.1 PARTIAL  Import proposal validation
- 12.2 DONE  Trial balance mapping with stable account IDs (taxora/tb_mapping.py; unmapped or blank accounts refused; 3 tests in tests/test_tb_mapping.py; the stable ID registry itself is caller-supplied)
- 12.3 DONE  Tax-only adjustments never change books (taxora/tax_adjustments.py returns a new tax view; book mapping never mutated; 4 tests in tests/test_tax_only_adjustments.py)
- 12.4 TODO  End-to-end synthetic workflow test

## 13. Storage, backup and security
- 13.1 PARTIAL  Single .taxora file per client, revisions, autosave
- 13.2 TODO  Encryption at rest (decision with user; default on)
- 13.3 TODO  Encrypted backups and restore tested end to end
- 13.4 DONE  Audit history of changes (taxora/audit_history.py: append-only SHA-256 hash chain, detects edit and removal; 4 tests in tests/test_audit_history.py; not yet persisted to the .taxora store)

## 14. User interface
- 14.1 TODO  Single navigation, keyboard-first, compact tables, light and dark themes (UI UX Pro Max design system first)
- 14.2 TODO  Client list with sortable client number
- 14.3 TODO  Return entry screens per form, with line captions
- 14.4 TODO  Diagnostics panel that jumps to the input
- 14.5 TODO  Print preview and print for every form and schedule

## 15. Printing and packages
- 15.1 TODO  Government copy, client copy and preparer copy
- 15.2 TODO  Field mapping to official PDF field names (no invented IDs)
- 15.3 TODO  Attachments in IRS assembly order

## 16. Release
- 16.1 TODO  Windows desktop startup test
- 16.2 TODO  Installer with version number
- 16.3 TODO  Release notes and integration document
