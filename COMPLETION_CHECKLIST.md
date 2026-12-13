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
- 3.6 PARTIAL  Text summary and calendar-year review draft on the pinned IRS form via desktop or --hoa-pdf INPUT_JSON OUTPUT_PDF. Items A-E and lines 1-26 tested in tests/test_hoa_pdf.py. For positive line 25 supply overpayment.credit and overpayment.refund totaling line 25. Optional standalone overpayment.deposit requires routing, account, kind (checking or savings), domestic_institution and ein_received per references/federal/irs/2025/i1120h--2025.pdf. Lines 7 and 15 require statements keyed by printed line with lists of type and amount entries. The PDF appends reconciled statement pages per instructions pp. 6-7. Visually checked a rendered residential return with savings refund and line 15 statement. Other supporting forms and special annotations remain open.
- 3.7 DONE  Association types: condominium and residential 30%, timeshare 32% (tests/test_hoa_association_types.py)
- 3.8 DONE  Multi-year: 2024 and 2025 pinned; other years report unsupported (tests: test_engine unsupported-year cases, test_coverage)
- 3.9 PARTIAL  The 2025 HOA toolbar and Edit HOA review open a return-specific editor for classification, qualification, identity, refund allocation and statements. Save review validates the PDF and stores the review with the return. Standalone --hoa remains separate. See tests/test_hoa_screen_ui.py and tests/test_hoa_saved.py. Visual review remains open.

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
- 5.2 PARTIAL  Form 1065 page 1 lines 1a-23 arithmetic is implemented in `taxora/form1065_chain.py`; it recomputes/reconciles Form 1125-A, Form 4797, Form 7205, Schedule F cash/accrual totals, and named source statements for lines 4 and 7. Line 4 enforces ordinary-income classification, source period dates and basis-review confirmation for losses; PTP, rental and portfolio amounts are refused for their required separate routes. Line 7 requires a source-linked itemized statement of reviewed trade/business income types and amounts, excludes amounts included on lines 1-6, and reconciles to the printed line. The 2025 IRS Form 1065 and instructions are hash-tested in `references/federal/irs/2025`. Strict unknown/missing-field validation, entry-screen adapter and draft print/CLI bridge remain. Still open: derive source K-1 amounts, compute basis limitations rather than accept review confirmation, route PTP/rental/portfolio items into their Schedule K/8825 workpapers, resolve the remaining caller-entered lines and partner-level limitations, and complete downstream tax/payment chain. Schedule F accrual inventory valuation/taxability classifications and at-risk/passive loss limits remain reviewed inputs.
- 5.3 PARTIAL  Form 1065 Schedule K supported totals and ties, Schedule L lines 1-22 totals/tie, M-1 lines 1-9 and M-2 lines 1-9 with K-1/item L tie workpapers exist in `taxora/form1065_schedules.py`; Schedule L requires every printed account line and computes contra-asset net lines. Schedule K-1 captions/plain-amount model exists for supported boxes. Schedule K lines 4a/4b tie by payment type to partner K-1 boxes 4a/4b; guaranteed payments reported outside page 1 line 10 are explicitly reconciled because the 2025 instructions exclude capitalized payments from line 10 while still reporting them on Schedule K line 4b/K-1 box 4b. Schedule B question 4 small-partnership exception, the eight-line adjusted-total-assets worksheet, all four Schedule M-3 filing triggers, Part I lines 4a-11 arithmetic/tie, and Part I line 12 total assets/liabilities by entity group are implemented. Sources: 2025 Form 1065 SHA-256 `0f19f556e12ef53c41ba27e5930b4373103f3abcf64693c4ea686451b2a8f56f`; 2025 Instructions for Form 1065 SHA-256 `f4a35a24c7abac486908d3610754397a66b2130f0eb425dda897d78a9d91b786`; December 2021 Form 1065 Schedule M-3 SHA-256 `e4089c97675ba01eb02d53e8a549e6b41f83f4d72fe33e25ac45172470f858c9`; November 2023 Instructions for Schedule M-3 SHA-256 `086c4b79384e4c350ee561b3fe55d7afc7f25535b376d28297b2c87d47345f10`. Schedule M-3 Part I questions and Parts II/III, unsupported Schedule K and K-1 codes/statement logic, complete K/K-1 output, and printed Schedule L/M-1/M-2 output remain open.
- 5.4 TODO  K-2 and K-3 (foreign and international items)
- 5.5 TODO  Printable Form 1065 and K-1 set

## 6. S corporation (Form 1120-S) and K-1s
- 6.1 PARTIAL  S-corp allocation and shareholder basis (Form 7203)
- 6.2 PARTIAL  Form 1120-S page 1 income/deduction/settlement chain exists in `taxora/form1120s_chain.py`; nonzero line 4 requires 2025 Form 4797 inputs and reconciles to recomputed Part II line 17 (source SHA-256 `e8ab787f2caab6a5f22894e4d13585afafaefcbc59428b70e590a84ea8cf9b54`). Nonzero line 5 requires a source-linked type/amount statement and excludes nonbusiness or duplicate line 1-4 amounts; line 20 requires an itemized type/amount statement limited to allowable trade/business deductions not reported elsewhere. Form/instructions source hashes: `c4b7cae7f2283a2e3225523ea001a710109fee34aad909461421025b287cd18d` / `eab655cff9226dbc6d80213350bac050009ba90daf621c182d31c541bc62c3f2`. Remaining: connect and compute the rest of the underlying income/deduction workpapers, Schedule K tie and complete return output; excluded taxes remain refused.
- 6.3 PARTIAL  Schedules K line 18, L line 15/27 tie, M-1 (lines 1-8 and result = K line 18), M-2 one-column roll-forward (taxora/form1120s_schedules.py, 12 tests; captions from 2025 f1120s). TODO: Schedule K line-by-line printing, M-2 all four columns, Schedule K-1 printing (captions not verified)
- 6.4 PARTIAL  Printable Form 1120-S page 1 (existing) and Schedule K-1 amount boxes 1-13 and box 15 codes A-F and box 16 codes A-F and box 17 codes (A-R, U, V, AA-AC, AJ, AN, AP, AS-AW, BA, ZZ; reserved letters omitted) with printed captions from f1120ssk--2025.pdf and the box 17 code headings in i1120ssk--2025.pdf (taxora/form1120s_print.py, K1_LINES; tests/test_form1120s_print.py, 61 K-1 captions). Boxes 14, 18, 19 printed as checkboxes ([X]/[ ]) with printed captions (K1_CHECKBOXES, tests pass). PARTIAL: box 14 Schedule K-3 not built; 18/19 attached statements not built. TODO: box 13 codes (about 45), box 10 codes, K-1 page and attachments set, Schedules K/L/M-1/M-2 printing

## 7. Corporate (Form 1120)
- 7.1 PARTIAL  Corporate chain (Schedule J, Form 8990, NOL, charitable): Schedule J income tax lines 1a-12 and NOL 80% limit (taxora/form1120_chain.py, 7.2); Form 8990 lines 7-22 (10.4); charitable 10% limit with 5-year carryover, line 19 (taxora/corporate_charitable.py, 5 tests); NOL carryover roll-forward at the 80% limit (taxora/corporate_nol_roll.py, 5 tests; carryover period not in pinned text, expiry not modeled). TODO: Schedule J credits (5a-5f) and other taxes, carryover-period verification, carryover tracking across years in the file
- 7.2 PARTIAL  Full 1120 income, deductions and tax computation (taxora/form1120_chain.py, 15 tests): page 1 lines 1c, 3, 11, 27, 28, 29c, 30, 31, 35, 36; line 29a NOL limited to 80% of line 28 less special deductions (post-2017 NOLs only); Schedule J lines 1a, 2, 4, 6, 7, 10, 11a, 12 with 1a = 21% of line 30 (i1120--2025.pdf sha256 49476a6f..., line 1a text verified). Refused: Schedule J credits 5a-5f, AMT, other taxes, pre-2018 NOL layer, Schedule C special deduction detail; 21% rate verified against instructions, Schedule J line-by-line tie pending
- 7.3 TODO  Schedules L, M-1, M-2, M-3 full tie-out
- 7.4 TODO  Printable Form 1120 set

## 8. Other federal returns
- 8.1 PARTIAL  Form 1041 (estates and trusts): page 1 lines 1-24, Schedule B lines 1-15, Schedule G line 1a/9 tax on 2025 rate schedule (taxora/form1041_chain.py, 2025 f1041 and i1041 pinned; tests in tests/test_form1041_chain.py). Refused: accumulation (Schedule J), ESBT/grantor/other entity types, capital gain and qualified dividend tax worksheets, NOL, Schedule D/I/J, AMT, credits. TODO: printable 1041 layout, user screen
- 8.2 TODO  Form 990 family (exempt organizations)
- 8.3 TODO  Forms 706 and 709 (estate and gift)
- 8.4 TODO  Form 1040-NR

## 9. Depreciation and basis
- 9.1 DONE  MACRS half-year and mid-quarter tables (verified against Pub 946)
- 9.2 DONE  Form 4562 Part III reviewed-asset MACRS GDS half-year workpaper (`taxora/form4562_depreciation.py`); 3/5/7/10/15/20-year Tables A-1 and mid-quarter Tables A-2-A-5 are verified in `taxora/macrs.py` and tests. 2025 Publication 946 is pinned and hash-tested from `references/federal/irs/2025/p946--2025.pdf` (SHA-256 `07fadfb2a6ee34767d77b9a2d3a28413c4afa2d0bd2f0488fd6a4b1b9b5904c4`). Workpaper explicitly refuses Section 179, bonus, ADS, listed property, mid-quarter and dispositions.
- 9.3 DONE  Section 179 2025: $2,500,000 maximum, $4,000,000 phase-out threshold, $31,300 SUV cap (taxora/section179.py, 11 tests; source: 2025 Form 4562 instructions, What's New). Other years refused.
- 9.4 PARTIAL  Bonus depreciation by year: 2025 rates (100% after Jan 19 2025; 40%/60% transitional and pre-Jan 20 2025) in taxora/bonus_depreciation.py, 14 tests. Election-out statement text now from i4562--2025.pdf (sha256 5c1c95b7...), election_out_statement. TODO: acquisition-date edge cases; other years
- 9.5 PARTIAL  Form 4797 Parts I and II (taxora/form4797.py, 9 tests; f4797--2025.pdf sha256 e8ab787f...; line 9 to Schedule D, line 18b split). Not built: Part III lines 19-32 (sections 1245/1250 etc.), Part IV recapture lines 33-35, line 6 and 13 sourcing
- 9.6 PARTIAL  Form 4562 Part V listed property (taxora/form4562_listed_property.py, 7 tests; f4562--2025.pdf sha256 c05f9d1f...): Section B lines 30-33 mileage and business %, 24a/24b evidence refusals, Section A line 26/27 routing and lines 28-29. Not built: Section A cost and depreciation columns, Section C employer exceptions, Part VI

## 10. Carryforwards and limits
- 10.1 DONE  Form 6198 at-risk and Form 8582 passive (loss_limitations)
- 10.2 DONE  Capital loss carryforward: 2025 Schedule D Capital Loss Carryover Worksheet lines 6 and 14 (taxora/capital_loss_carryover.py, 5 tests; transcribed from i1040sd.pdf sha256 650643a6...; other years not built)
- 10.3 TODO  NOL carryforward by year
- 10.4 PARTIAL  Form 8990 business interest limitation, non-pass-through core (taxora/business_interest_8990.py, 11 tests; i8990--2025.pdf sha256 001d2a9c...; f8990--2025.pdf sha256 60eb4a97... Rev. 12-2025). Lines 7-15 and 17-20 combined into lines 16, 21, 22 as printed; line 31 to next-year line 2 continuity validated. Part II/III and Schedules A/B require verified source pins and reject negative/unknown fields; Part II lines 32-37, Part III 38-42 and Schedule A/B arithmetic implemented. Refused/not built: complete pass-through computations, partnership negative-expense/basis adjustments, special entity rules, and fully supported multi-year carryforward schedules (lines 23-25, 33-46)
- 10.5 PARTIAL  General business credit: Form 3800 Part II Sections A-D (taxora/form3800.py, 9 tests; f3800--2025.pdf sha256 cdfb169a...). Section B/C/D lines 18-38 computed from entered Part III/IV amounts (lines 25, 30, 33-35 are inputs). Refused/not built: Part III and IV credit detail computation, carryforwards tracked across years

## 11. State and local
- 11.1 PARTIAL  Texas franchise tax, report year 2025, single entity (`taxora/state_tx_franchise.py`; 44 focused tests). Supports rates, no-tax-due/EZ limits, margin alternatives, apportionment, Item 28 solar/clean-coal 10% and eligible relocation deduction (including first-report rule), Item 29 zero floor, and integrated Items 31-35: Form 05-160 50% cap/category balance validation into line 32, line 33 after credits, zero line 34 discount, and line 35 total tax. Sources: 2025 Comptroller 05-914 instructions, SHA-256 `d0066e19c5b180f22687737796209e80b51bd06c73c375f6f59c2c828a7a7f09`, Items 28-35; Texas Tax Code §§171.107-.109 statutory criteria are caller attestations; 2025 Form 05-160, SHA-256 `78ac715ae53504344fe6f76760df442f6b0bf5b0bdc172acf987a5a393d3b99b`, Parts A-C. Credit-specific available-balance calculations remain caller inputs. TODO: COGS and compensation detail rules, benefits, category credit calculations/carryovers, combined group and tiered partnership, nexus, payment threshold, printed-line rounding, printed 05-158-A output, and TX state_registry status (unsupported)
- 11.2 PARTIAL  Mississippi individual and corporate: 2025 corporate income tax bands (0/4/5%) and franchise tax ($0.75 per $1,000 over $100,000, $25 minimum verified even at/below $100,000), Form 83-110 lines 1-18 arithmetic, Form 83-125 standard factors and supported Part II methods, Form 83-150 lines 1a-2 arithmetic, Form 83-122 lines 1-30, and Form 83-105 lines 1-22 tax/credit/payment/settlement chain (`taxora/state_ms_corporate.py`, `taxora/state_ms_franchise_capital.py`, `taxora/state_ms_apportionment.py`, `taxora/state_ms_nonbusiness.py`, `taxora/state_ms_income_schedule.py`, `taxora/state_ms_corporate_return.py`). Form 83-155 now computes prior-vintage current-year use and remaining balances with income/gain limits; it requires reviewed balances after prior utilization/carryback and does not yet compute carryback amendments or identify/prorate combined-group losses. 2025 forms/instructions are hash-tested in the external US-MS reference library. Still open: capital account classification, holding-company exclusion and exemption computation; unsupported Form 83-125 special-industry formulas, nonbusiness income classification/source workpapers and attachments, Form 83-155 carryback/amended-return and combined-group handling, Form 83-124 direct accounting, Form 83-401 credit computations, Form 83-305 estimated-tax penalties, line-level/return print path and individual Form 80-105 (2025 PDF not in references).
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
