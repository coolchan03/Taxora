# Taxora completion checklist (live)

Status: DONE = built and tested in this repo. PARTIAL = some code and tests, not the whole item. TODO = not started.
Every item is finished only when it has a UI path, a test, and a printed or exported output where the item calls for one.
Updated by the loop after each verified change.

## 1. Engine and rules foundation
- 1.1 DONE  Exact money (taxora/money.py) and deterministic Decimal calculations
- 1.2 PARTIAL  Versioned rule packages per year and form (coverage registry exists; packages pinned for 1120-H 2025 only)
- 1.3 TODO  Authoritative source pinning for every form and year (SHA-256 of each official PDF)
- 1.4 TODO  Single authoritative engine decision recorded in ARCHITECTURE.md
- 1.5 PARTIAL  Dependency graph with cycle and missing-input checks
- 1.6 TODO  Historical rule years 2010-2024 each verified against its own official form and instructions

## 2. Diagnostics and error guidance (every return)
- 2.1 PARTIAL  Blocking diagnostics for critical issues
- 2.2 PARTIAL  Each diagnostic names (taxora/diagnostics.py enforces form, line, message and fix, 6 tests; balance-check and HOA messages not yet migrated to it) the form line and the exact fix (for example: "Balance sheet does not balance: assets 1,200.00 vs liabilities plus equity 1,150.00; difference 50.00 in Accounts Receivable, check opening balances")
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
- 4.1 PARTIAL  Form 1040 tax chain (income to AGI to deductions to tax to credits to payments)
- 4.2 PARTIAL  Schedule A, B, C, D, E, SE, 1 (verify each against 2025 form)
- 4.3 TODO  Form 8949 and Schedule D reconciliation
- 4.4 TODO  Schedules 2 and 3, Form 5329, Form 8960 (net investment income)
- 4.5 TODO  Form 6251 alternative minimum tax
- 4.6 TODO  Social Security taxation worksheet (Pub 915)
- 4.7 TODO  QBI deduction Form 8995 / 8995-A
- 4.8 TODO  Child tax credit and education credits (Form 8812, 8863)
- 4.9 TODO  Printable Form 1040 with captions and attachments list
- 4.10 TODO  Personal return user screen with error guidance

## 5. Partnership (Form 1065) and K-1s
- 5.1 PARTIAL  1065 allocation and outside basis workpapers
- 5.2 TODO  Form 1065 ordinary income and deductions chain
- 5.3 TODO  Schedules K, L, M-1, M-2, M-3 and Schedule K-1 printing
- 5.4 TODO  K-2 and K-3 (foreign and international items)
- 5.5 TODO  Printable Form 1065 and K-1 set

## 6. S corporation (Form 1120-S) and K-1s
- 6.1 PARTIAL  S-corp allocation and shareholder basis (Form 7203)
- 6.2 TODO  Form 1120-S income, deductions and tax chain
- 6.3 TODO  Schedules K, L, M-1, M-2 and Schedule K-1 printing
- 6.4 TODO  Printable Form 1120-S and K-1 set

## 7. Corporate (Form 1120)
- 7.1 PARTIAL  Corporate chain (Schedule J, Form 8990, NOL, charitable)
- 7.2 PARTIAL  Full 1120 income, deductions and tax computation (taxora/form1120_chain.py: page 1 lines 1c, 3, 11, 27, 28, 29c, 30, 31, 35, 36 at flat 21%, 8 tests; credits, AMT, Schedule J detail, NOL carryover, Schedule C special deductions TODO; 21% rate to verify against Schedule J instructions)
- 7.3 TODO  Schedules L, M-1, M-2, M-3 full tie-out
- 7.4 TODO  Printable Form 1120 set

## 8. Other federal returns
- 8.1 TODO  Form 1041 (estates and trusts)
- 8.2 TODO  Form 990 family (exempt organizations)
- 8.3 TODO  Forms 706 and 709 (estate and gift)
- 8.4 TODO  Form 1040-NR

## 9. Depreciation and basis
- 9.1 DONE  MACRS half-year and mid-quarter tables (verified against Pub 946)
- 9.2 DONE  Form 4562 Part III workpaper
- 9.3 DONE  Section 179 2025: $2,500,000 maximum, $4,000,000 phase-out threshold, $31,300 SUV cap (taxora/section179.py, 11 tests; source: 2025 Form 4562 instructions, What's New). Other years refused.
- 9.4 PARTIAL  Bonus depreciation by year: 2025 rates (100% after Jan 19 2025; 40%/60% transitional and pre-Jan 20 2025) implemented in taxora/bonus_depreciation.py with 11 tests. TODO: Form 4562 Part II Line 14 election-out text (unverified), other years.
- 9.5 TODO  Form 4797 gain and recapture
- 9.6 TODO  Form 4562 Part V listed property and vehicles

## 10. Carryforwards and limits
- 10.1 DONE  Form 6198 at-risk and Form 8582 passive (loss_limitations)
- 10.2 PARTIAL  Capital loss carryforward
- 10.3 TODO  NOL carryforward by year
- 10.4 TODO  Form 8990 business interest limitation
- 10.5 TODO  General business credit carryforward (Form 3800)

## 11. State and local
- 11.1 TODO  Texas franchise tax
- 11.2 TODO  Mississippi individual and corporate
- 11.3 TODO  Louisiana individual and corporate
- 11.4 TODO  Nationwide state registry with unsupported markers

## 12. Aera integration
- 12.1 PARTIAL  Import proposal validation
- 12.2 TODO  Trial balance mapping with stable account IDs
- 12.3 TODO  Tax-only adjustments never change books
- 12.4 TODO  End-to-end synthetic workflow test

## 13. Storage, backup and security
- 13.1 PARTIAL  Single .taxora file per client, revisions, autosave
- 13.2 TODO  Encryption at rest (decision with user; default on)
- 13.3 TODO  Encrypted backups and restore tested end to end
- 13.4 TODO  Audit history of changes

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
