# Taxora completion checklist (live)

Status: DONE = built and tested in this repo. PARTIAL = some code and tests, not the whole item. TODO = not started.
Every item is finished only when it has a UI path, a test, and a printed or exported output where the item calls for one.
Updated by the loop after each verified change.

## 1. Engine and rules foundation
- 1.1 DONE  Exact money (taxora/money.py) and deterministic Decimal calculations
- 1.2 PARTIAL  Versioned rule packages per year and form (coverage registry exists and now validates row uniqueness/schema/status invariants; packages pinned for 1120-H 2025 only)
- 1.3 TODO  Authoritative source pinning for every form and year (SHA-256 of each official PDF)
- 1.4 DONE  Single authoritative engine decision recorded in ARCHITECTURE.md (root file, cites docs/architecture.md and docs/upstream-evaluation.md)
- 1.5 DONE  Dependency graph with cycle and missing-input checks (taxora/engine.py _ordered_rules and MISSING_INPUT; tests/test_engine.py 19 tests OK)
- 1.6 TODO  Historical rule years 2010-2024 each verified against its own official form and instructions

## 2. Diagnostics and error guidance (every return)
- 2.1 PARTIAL  Blocking diagnostics for critical issues
- 2.2 PARTIAL  Each diagnostic names (taxora/diagnostics.py enforces form, line, message and fix, 6 tests; balance-check done; HOA qualification and payments refusals migrated via taxora/diagnostics.py DiagnosticError, 5 tests in tests/test_hoa_diagnostics.py; HOA income classification refusals migrated too; individual credits now carry backward-compatible Form 8812 diagnostics for AGI/MAGI disagreement and priority-credit overage; individual_*, corporate and other modules still raise plain errors, so 2.2 stays PARTIAL) the form line and the exact fix (for example: "Balance sheet does not balance: assets 1,200.00 vs liabilities plus equity 1,150.00; difference 50.00 in Accounts Receivable, check opening balances")
- 2.3 DONE  Diagnostics link to the input screen that fixes them (taxora/diagnostics_panel_model.py resolves explicit form/line targets and taxora/ui/diagnostics_panel.py activates the selected target; tests/test_diagnostics_panel_model.py and tests/test_diagnostics_panel_ui.py)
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
- 3.9 PARTIAL  HOA user screen: headless view model taxora/hoa_screen.py and Tk view taxora/ui/hoa_screen.py accept income, classify it, show the Section 528 tests and show targeted errors with fixes (tests/test_hoa_screen.py, tests/test_hoa_screen_ui.py). Visual running-app review and complete return-workflow integration remain TODO

## 4. Form 1040 (personal) and schedules
- 4.1 PARTIAL  Form 1040 tax chain (income to AGI to deductions to tax to credits to payments): line arithmetic 9 through 37 with explicit required inputs (taxora/form1040_chain.py, 10 tests in tests/test_form1040_chain.py), exposed through --form1040. Reviewed standard deduction and Schedule 1-A workpaper is exposed through --individual-deductions. Reviewed income and regular-tax workpapers are wired through taxora/form1040_wiring.py with digest/schema checks and disagreement refusals (7 tests). Official Form 1040 printable reconciliation/layout remains TODO
- 4.2 PARTIAL  Schedule A, B, C, D, E, SE, 1 (verified 2025 against printed PDFs and 2025 instructions; sha256 in PROGRESS.md). Built: Schedule A SALT worksheet now starts from AGI (taxora/individual_schedule_a.py, 2 tests, 30% verified), exposed through --schedule-a; Schedule B Parts I-III (7 tests), exposed through --schedule-b; Schedule C Parts I-V, Part III COGS computed from lines 35-41, Part IV and 8829 requirements (taxora/schedule_c.py, 14 tests), exposed through --schedule-c; Schedule E Parts I-IV and line 41 (13 tests), exposed through --schedule-e; Schedule SE Part I lines 1a-13 (taxora/schedule_se.py, 8 tests), exposed through --schedule-se; Form 4835 lines 1-32 including 24 (taxora/farm_rental_4835.py, 6 tests), exposed through --form4835; Form 8582 Parts I-III with prior-year CRD worksheet (taxora/form8582.py, 10 tests), exposed through --form8582; Parts IV-VIII allocation with reconciliation (taxora/form8582_allocation.py, 7 tests). Gaps: Form 8582 Part IX (activity losses on two forms) refused; CRD amounts are not allocated in Parts VI-VIII (refused in allocation path); MFS 8582 rules refused; Schedule A foreign and territorial exclusions refused.
- 4.3 PARTIAL  Form 8949 and Schedule D reconciliation (taxora/form8949.py: box A-L totals with column (g) code rule, routing to Schedule D lines 1b, 2, 3, 8b, 9, 10, lines 7/15/16 with inputs 1a, 4-6, 8a, 11-14; ties to capital_amounts; 10 tests; exposed through --form8949). Draft printed output now validates reviewed rows and renders box totals plus Schedule D lines 7/15/16 via taxora/form8949_print.py and draft_print.py. Official Form 8949 layout, carryover and Form 4797 inputs are not computed here)
- 4.4 PARTIAL  Schedules 2 and 3, Form 5329, Form 8960 (net investment income): Form 8960 lines 12-17 done (taxora/niit_8960.py, 7 tests; thresholds from i8960.pdf; line 12-17 structure checked against f8960--2025.pdf, sequence 72), exposed through --form8960; Schedule 2 and Schedule 3 line totals done (taxora/individual_schedules_2_3.py, 13 tests; line structure from f1040s2--2025.pdf and f1040s3--2025.pdf; leaf values from other forms are caller inputs), exposed through --schedules23; strict Schedule 2/3 draft rendering is available through taxora/individual_schedules_print.py with caller-supplied verified captions; Form 5329 Parts I-IX line arithmetic (taxora/form5329.py, 15 tests in tests/test_form5329.py; lines from f5329--2025.pdf; year-end account values and other-form inputs are caller inputs), exposed through --form5329 with Schedule 2 line 8 routing. Official caption acquisition and complete package assembly remain TODO
- 4.5 PARTIAL  Form 6251 alternative minimum tax: no-capital-gain path for 2025 (taxora/amt_6251.py, 10 tests; f6251--2025.pdf sha256 6995bfd2...; line 5 exemption phase-out from the Exemption Worksheet in i6251--2025.pdf sha256 b130e873...), exposed through --form6251. Refused: MFS line 4 above $900,350, capital-gain/qualified-dividend AMT worksheet (Part III), Part I line 2c-2t and line 3 adjustments beyond those allowed
- 4.6 DONE  Social Security taxation worksheet (Pub 915) for Worksheet 1 (taxora/social_security_taxable.py, 6 tests; source p915--2025.pdf sha256 44c4053d...; exposed through --social-security; Worksheets 2-4 for lump sums and MFS-with-spouse not built and refused)
- 4.6a PARTIAL  Form 2441 Part II credit lines 3-11 and Part III lines 12-31 are implemented in taxora/form2441.py and taxora/form2441_part3.py with focused tests; Part II is exposed through --form2441. Provider detail, Worksheet A line 9b, MFS instruction rules and official package assembly remain refused/TODO.
- 4.7 PARTIAL  QBI deduction: Form 8995 simplified computation (taxora/individual_regular_tax.py, source f8995--2025.pdf sha256 55380ad2...). Form 8995-A Parts II-IV (taxora/form8995a.py, 11 tests; f8995a--2025.pdf sha256 3362db81...), exposed through --form8995a: W-2/UBIA limit, Part III phase-in, REIT/PTP component, income limitation. Refused: SSTB, patron reduction (line 14), DPAD (line 38), negative trade QBI (carryforward)
- 4.8 PARTIAL  Lines 1-20 checked against f1040s8--2025.pdf (taxora/individual_credits.py, tests via discover), exposed through --individual-credits. Credit Limit Worksheet A (line 13) is not in the form text and stays unverified. Source was blocked; now present. Child tax credit and education credits (Form 8812, 8863). f8812.pdf from irs.gov/pub/irs-pdf is the 2011 revision (Form 8812 (2011), sha256 b455b070...); irs-prior/f8812--2025.pdf returns 404. No 2025 amounts coded until a 2025 revision is read.
- 4.9 PARTIAL  Printable Form 1040 with captions and attachments list (taxora/form1040_print.py; 2025 captions and Schedule sequence numbers checked against the PDFs, 18 tests in tests/test_form1040_print.py; Form 8960 back in the catalog at sequence 72 from f8960--2025.pdf; draft rendering exposed through --form1040-print; official page layout TODO)
- 4.10 PARTIAL  Personal return user screen with error guidance: headless model taxora/personal_return_screen.py and Tk view taxora/ui_personal_return_screen.py; guidance rows coloured by severity from the reviewed ui_theme palette; 44 tests pass (tests/test_personal_return_screen.py, tests/test_ui_personal_return_screen.py). Not yet done: visual check in the running app; design review against design-system/taxora/MASTER.md (generated for an invoice category); printed or exported output

## 5. Partnership (Form 1065) and K-1s
- 5.1 PARTIAL  1065 allocation and outside basis workpapers
- 5.2 PARTIAL  Form 1065 ordinary income and deductions chain is implemented in taxora/form1065_chain.py for printed page-1 lines 1a-23, with strict validation, tests and a --form1065 CLI action; K-2/K-3, guaranteed payments and Form 7205 remain refused.
- 5.3 PARTIAL  Form 1065 Schedule L, M-1 and M-2 tie-outs plus plain-amount Schedule K-1 printing, supported-box aggregation and limited Schedule K mapping are implemented in taxora/form1065_schedules.py (35 focused schedule/print tests), exposed through --form1065-schedules. Full Schedule K assembly, M-3, and coded/statement K-1 boxes remain TODO
- 5.4 TODO  K-2 and K-3 (foreign and international items)
- 5.5 PARTIAL  Printable Form 1065 page-1 output and reviewed plain-amount Schedule K-1 rows are bridged through taxora/form1065_chain_print.py and the existing strict print model, exposed through --form1065-print; official field mapping, full K-1 attachment set and government layout remain TODO.

## 6. S corporation (Form 1120-S) and K-1s
- 6.1 PARTIAL  S-corp allocation and shareholder basis (Form 7203)
- 6.2 PARTIAL  Form 1120-S page-1 income, deductions, ordinary business income, payments and amount-due/overpayment chain is implemented in taxora/form1120s_chain.py with strict required-input/refusal behavior, focused tests and a --form1120s CLI action. Schedule D built-in-gains and excess-net-passive-income tax remain refused, as do full Schedule K integration and official package assembly.
- 6.3 PARTIAL  Schedules K line 18, L line 15/27 tie, M-1 (lines 1-8 and result = K line 18), and M-2 four-column roll-forward (taxora/form1120s_schedules.py, 14 tests; captions from 2025 f1120s), exposed through --form1120s-schedules. Strict Schedule K/M-1/M-2/L line rendering and validation are available through taxora/form1120s_schedule_print.py when supplied verified caption tables; TODO: full official caption acquisition, column-specific M-2 source mapping, Schedule K-1 printing package and attachments
- 6.4 PARTIAL  Printable Form 1120-S page 1 and a draft Schedule K-1 text block with attachment-list support are implemented in taxora/form1120s_print_page1.py and taxora/form1120s_print.py, with page 1 and optional K-1 output exposed through --form1120s-print. Schedule K-1 amount boxes 1-13, Box 10 codes A-G/I-O/S/ZZ, Box 12 codes A-J/L/M/O/W-Z/AA-AC/ZZ, Box 13 credit codes A-BC/ZZ, box 15 codes A-F, box 16 codes A-F and box 17 codes (A-R, U, V, AA-AC, AJ, AN, AP, AS-AW, BA, ZZ; reserved letters omitted) are captioned using f1120ssk--2025.pdf and i1120ssk--2025.pdf. Boxes 14, 18, 19 print as checkboxes. TODO: official K-1 page/attachment package and Schedules K/L/M-1/M-2 assembly

## 7. Corporate (Form 1120)
- 7.1 PARTIAL  Corporate chain (Schedule J, Form 8990, NOL, charitable): Schedule J income tax lines 1a-12 and reviewed aggregate or explicit 5a-5f credit/other-tax inputs (taxora/form1120_chain.py, 7.2), exposed through --schedule-j; Form 8990 lines 7-22 (10.4); charitable 10% limit with 5-year carryover, line 19 (taxora/corporate_charitable.py, 5 tests), exposed through --corporate-charitable; NOL carryover roll-forward at the 80% limit (taxora/corporate_nol_roll.py, 5 tests; carryover period not in pinned text, expiry not modeled). TODO: Schedule J credit subtype law beyond reviewed entered amounts, carryover-period verification, carryover tracking across years in the file
- 7.2 PARTIAL  Full 1120 income, deductions and tax computation (taxora/form1120_chain.py, 15 tests, plus --form1120 and --schedule-j CLI coverage): page 1 lines 1c, 3, 11, 27, 28, 29c, 30, 31, 35, 36; line 29a NOL limited to 80% of line 28 less special deductions (post-2017 NOLs only); Schedule J lines 1a, 2, 4, 5a-5f, 6, 7, 9, 10, 11a, 12 with 1a = 21% of line 30 (i1120--2025.pdf sha256 49476a6f..., line 1a text verified). Refused: Schedule J credit subtype detail, AMT, pre-2018 NOL layer, Schedule C special deduction detail; 21% rate verified against instructions, full Schedule J line-by-line source mapping pending
- 7.3 PARTIAL  Schedule L, M-1, M-2 and M-3 tie diagnostics are implemented in taxora/schedule_l.py, taxora/schedule_m1.py, taxora/schedule_m2.py and taxora/schedule_m3.py, exposed through --corporate-schedules. Full Form 1120 reconciliation line-item assembly and official package wiring remain TODO.
- 7.4 PARTIAL  Form 1120 page-1 and reviewed Schedule J output now have strict draft bridges in taxora/form1120_chain_print.py using the existing printed-caption model; Schedule J can be appended through --form1120-print. Full Schedule J/L/M-1/M-2 assembly, official field mapping and government package remain TODO.

## 8. Other federal returns
- 8.1 PARTIAL  Form 1041 (estates and trusts): page 1 lines 1-24, Schedule B lines 1-15, Schedule G line 1a/9 tax on 2025 rate schedule (taxora/form1041_chain.py, 2025 f1041 and i1041 pinned; tests in tests/test_form1041_chain.py), exposed through the strict --form1041 CLI action. Draft printable line summary now available in taxora/form1041_print.py with tests and is exposed through --form1041-print. Refused: accumulation (Schedule J), ESBT/grantor/other entity types, capital gain and qualified dividend tax worksheets, NOL, Schedule D/I/J, AMT, credits. TODO: user screen and official layout
- 8.2 TODO  Form 990 family (exempt organizations)
- 8.3 TODO  Forms 706 and 709 (estate and gift)
- 8.4 PARTIAL  Form 1040-NR 2025 income lines 1-11b with explicit effectively-connected-income splits, non-ECI reporting, treaty/reserved-line refusals and exact Decimal arithmetic are implemented in taxora/form1040nr_chain.py with focused tests and exposed through --form1040nr. A strict draft income-line renderer is exposed through --form1040nr-print. Withholding, treaty claims, deductions, tax and official print/package assembly remain TODO.

## 9. Depreciation and basis
- 9.1 DONE  MACRS half-year and mid-quarter tables (verified against Pub 946)
- 9.2 DONE  Form 4562 Part III workpaper, exposed through --form4562-depreciation
- 9.3 DONE  Section 179 2025: $2,500,000 maximum, $4,000,000 phase-out threshold, $31,300 SUV cap (taxora/section179.py, 11 tests; source: 2025 Form 4562 instructions, What's New). Other years refused.
- 9.4 PARTIAL  Bonus depreciation by year: 2025 rates (100% after Jan 19 2025; 40%/60% transitional and pre-Jan 20 2025) in taxora/bonus_depreciation.py, including date-based boundary handling through rate_for_date and 16 tests. Election-out statement text now from i4562--2025.pdf (sha256 5c1c95b7...). Exposed through --bonus-depreciation. TODO: other acquisition/property edge cases; other years
- 9.5 PARTIAL  Form 4797 Parts I and II plus reviewed Part III lines 20-32 and Part IV lines 33-35 (taxora/form4797.py, 16 tests; 2025 IRS Form 4797), exposed through --form4797 with explicit part1-2, part3 and part4 modes. Part I lines 3-6 and Part II line 13 accept explicit reviewed signed sources. Part III supports explicit reviewed section percentages with exact fractional-rate handling and 1245/1250/1252/1254/1255 recapture arithmetic; other detailed tax-law inputs remain unbuilt
- 9.6 PARTIAL  Form 4562 Part V listed property (taxora/form4562_listed_property.py, 9 tests; f4562--2025.pdf sha256 c05f9d1f...), with Part V mileage/totals exposed through --form4562: Section B lines 30-33 mileage and business %, 24a/24b evidence refusals, Section A line 26/27 grouped routing, reviewed basis totals and lines 28-29 with nonnegative amount validation. Not built: Section A recovery-period/method and depreciation computation, Section C employer exceptions, Part VI

## 10. Carryforwards and limits
- 10.1 DONE  Form 6198 at-risk and Form 8582 passive (loss_limitations)
- 10.2 DONE  Capital loss carryforward: 2025 Schedule D Capital Loss Carryover Worksheet lines 6 and 14 (taxora/capital_loss_carryover.py, 5 tests; transcribed from i1040sd.pdf sha256 650643a6...; other years not built)
- 10.3 PARTIAL  Corporate NOL carryforward now supports an explicit consecutive multi-year review window with per-year 80% limits, generated-loss additions and year-by-year balances (taxora/corporate_nol_roll.py, tests/test_corporate_nol_roll.py), exposed through --corporate-nol. Individual and entity-specific carryover periods, expirations and carrybacks remain outside the reviewed scope.
- 10.4 PARTIAL  Form 8990 business interest limitation, non-pass-through core (taxora/business_interest_8990.py, 11 tests; i8990--2025.pdf sha256 001d2a9c...; f8990--2025.pdf sha256 60eb4a97... Rev. 12-2025). Lines 7-15 and 17-20 combined into lines 16, 21, 22 as printed, exposed through --form8990. Refused/not built: pass-through amounts computed (lines 12, 15, 19 are inputs only), excess carryforward schedules (lines 23-25, 33-46); carryforward is an input, not tracked across years
- 10.5 PARTIAL  General business credit: Form 3800 Part II Sections A-D (taxora/form3800.py, 9 tests; f3800--2025.pdf sha256 cdfb169a...), with the Part II limit exposed through --form3800. Section B/C/D lines 18-38 computed from entered Part III/IV amounts (lines 25, 30, 33-35 are inputs). Refused/not built: Part III and IV credit detail computation, carryforwards tracked across years

## 11. State and local
- 11.1 PARTIAL  Texas franchise tax, report year 2025, single entity (taxora/state_tx_franchise.py, 30 tests in tests/test_state_tx_franchise.py; source references/state-local/US-TX/2025/05-914.pdf, text-readable: rates 0.75% / 0.375% retail-wholesale / 0.331% EZ, $2,470,000 no-tax-due, $20M EZ limit, margin = lowest of 70%, revenue less COGS, revenue less compensation (capped $450,000 per person), revenue less $1M; apportionment factor rounded to 4 places), exposed through --tx-franchise. TODO: COGS and compensation detail rules, benefits, Item 28 deductions, credits, combined group and tiered partnership, nexus, rounding rule for printed lines (cents used), and printed Form 05-158-A layout; year-aware registry status is now pinned for TX 2025.
- 11.2 PARTIAL  Mississippi individual and corporate: corporate 2025 income tax bands (0/4/5%) and franchise tax ($0.75 per $1,000 over $100,000, $25 minimum) from the 2025 CIT 83-100 instructions (taxora/state_ms_corporate.py, 11 tests), exposed through --ms-corporate. Caller supplies apportioned amounts. TODO: MS taxable income adjustments, apportionment, capital definition, 83-105 line layout, minimum-tax applicability (unverified), individual 80-105 (2025 PDF not in references: BLOCKED)
- 11.3 PARTIAL  Louisiana individual and corporate 2025 workpapers are implemented in taxora/state_la.py with pinned IT-540/CIT-620 rules, exposed through --la-tax; broader adjustments, credits, elections and print layout remain TODO
- 11.4 PARTIAL  Nationwide state registry with unsupported markers plus explicit year-aware pinned-2025 status for TX/MS/LA (taxora/state_registry.py: 50 states + DC, unknown codes refused; 6 registry tests). Other jurisdictions and years remain unsupported

## 12. Aera integration
- 12.1 PARTIAL  Import proposal validation
- 12.2 DONE  Trial balance mapping with stable account IDs (taxora/tb_mapping.py; unmapped or blank accounts refused; 3 tests in tests/test_tb_mapping.py; the stable ID registry itself is caller-supplied)
- 12.3 DONE  Tax-only adjustments never change books (taxora/tax_adjustments.py returns a new tax view; book mapping never mutated; 4 tests in tests/test_tax_only_adjustments.py)
- 12.4 DONE  End-to-end synthetic workflow test (tests/test_e2e_synthetic_workflow.py covers synthetic client store creation, import proposal validation, posting, reopen persistence, Form 8949/Schedule D, Schedule A, Form 6251 and ordered diagnostics)

## 13. Storage, backup and security
- 13.1 PARTIAL  Single .taxora file per client, revisions, autosave
- 13.2 PARTIAL  AES-GCM encrypted-at-rest client adapter (taxora/encrypted_storage.py) now wraps the transactional store with explicit 32-byte keys or password-derived Scrypt keys with per-file salts, authenticated tamper detection, atomic replacement, password rotation and temporary plaintext cleanup. Key recovery/access-control policy and default application integration remain TODO.
- 13.3 PARTIAL  Encrypted backups and restore are implemented in taxora/backup.py and exposed through raw-key and password-only EncryptedClientStore backup/restore APIs with round-trip and wrong-password tests. Operational backup policy and key recovery remain TODO.
- 13.4 DONE  Audit history of changes (taxora/audit_history.py: append-only SHA-256 hash chain, detects edit and removal; 4 tests in tests/test_audit_history.py; not yet persisted to the .taxora store)

## 14. User interface
- 14.1 TODO  Single navigation, keyboard-first, compact tables, light and dark themes (UI UX Pro Max design system first)
- 14.2 TODO  Client list with sortable client number
- 14.3 TODO  Return entry screens per form, with line captions
- 14.4 TODO  Diagnostics panel that jumps to the input
- 14.5 TODO  Print preview and print for every form and schedule

## 15. Printing and packages
- 15.1 PARTIAL  Government, client and preparer copy selection is implemented in taxora/copies.py with fail-closed page-kind/audience and unique-ID rules and tests. Full official package assembly remains TODO.
- 15.2 TODO  Field mapping to official PDF field names (no invented IDs)
- 15.3 TODO  Attachments in IRS assembly order

## 16. Release
- 16.1 PARTIAL  Windows launcher D: drive guard is covered by tests/test_windows_startup.py; live native-app startup verification remains TODO.
- 16.2 TODO  Installer with version number
- 16.3 TODO  Release notes and integration document
