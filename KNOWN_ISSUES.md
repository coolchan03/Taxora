# Known issues

One running list of what is open, refused, entered by hand or untested, so it can be dealt
with later. Each entry says what it is, why it is open and what would close it. Add to it
whenever work leaves something open; take an entry out only when the fix is pushed with tests.
`CORE_GAPS.md` keeps the ordered core gap list; this file keeps everything.

Last updated 2026-12-22 (LA IT-540 Lines 23-47 added; Form 6765 Section G added, V1-6765-SG).

## Approving imported values into a return (2025 Form 1040 only)

`taxora/approved_inputs.py`, `python -m taxora approvals`, and the Approvals screen (Ctrl+8).

- **Lines that can be approved (`approved_inputs.LINES_BY_ENTITY`):** Form 1040 income, withholding and estimate entry lines, selected Schedule 1 and Schedule A lines, and Schedule C (documents still feed only 1040 lines 1a, 25a, 2b, 3b and Schedule C line 1; Aera feeds Schedule C); page 1 income and deduction entry lines of Forms 1065, 1120 and 1120-S (from the AI assistant only). Totals and computed lines are left out. Everything else is listed as not applied or skipped.
- **Not built:** 1065, 1120 and 1120-S Aera proposals (their field names are not verified printed lines); Schedule C line 24b meals (the books hold the full cost); more than one Schedule C per client; Aera import on the screen (command line only).
- **Nothing is totaled.** Lines such as 1z, 9 and Schedule C 7, 28 and 31 are not figured from the written values.
- **Double counting is only partly detected:** equal amounts on one line, and a line fed by both a document and the books, are refused. A corrected document with a different amount adds to the earlier one until that approval is withdrawn. A 1099-NEC and books receipts approved in separate runs are both listed but cannot be matched transaction by transaction.
- **Draft files** (`draft_entries/` in the client folder) are plain JSON, not encrypted and not part of client backup or restore. The values written to the return and their provenance are in the client file.
- Reviewer names are typed, not authenticated. The audit entry is written just after the save, not in the same transaction.
- No real documents or OCR have been tried; tests use synthetic data.
- Fixed here: a Schedule C Aera mapping always failed ("Mapped form must be a nonempty stable identifier"); the mapping's form is now `Schedule-C` inside account mappings and totals.

## Louisiana IT-540 Lines 23-47 (2025): partially built

LA-L23. **Built** (`taxora/state_la_it540_lines23_40.py`, 17 synthetic tests): Line 23A use tax worksheet (taxable purchases x 9 percent, half-up to the cent, pinned IT-540 instructions pages 2-3); Lines 24, 25, 31, 32, 34, 36, 38, 39 and 47 from reviewed entries, with the printed zero-out rules for Lines 32-38 and 39. Source: `IT540i-WEB-2025-Revised-7-26.pdf` (sha256 `b301af5b...`) and `IT540WEB-BC-2025-F.pdf` (sha256 `4a500da8...`). Hand-checked cases: overpayment with credit to 2026, amount owed with interest and road fee, penalty above overpayment (Line 39), equal payments and liability.

LA-L23B. **Open, entry only: Line 23B road usage fee.** Form R-19000A, Schedule A is named in the instructions but not in `references/state-local/la/2025/`. Closes when the official form is downloaded, hash-pinned and the proration rule is read from it.

LA-L33. **Open, entry only: Lines 33 and 46 underpayment penalty (Form R-210R, Line 19).** Not pinned. Official 2025 instructions located 2026-12-22 by a search: `https://dam.ldr.la.gov/taxforms/210Ri-1-26.pdf` (not downloaded, not hashed). A search summary said "12 percent annually"; that is a secondary-source statement and is **unverified**. It is not used anywhere in code. Closes when the R-210R-i PDF is downloaded, hash-pinned and its computation read.

LA-L35. **Open, entry only: Line 35 donations from Schedule D, Line 14.** Schedule D is not built. The code accepts the entered amount and refuses anything above Line 34.

LA-L43. **Open, entry only: Line 43 interest.** Needs the Interest Calculation Worksheet, which uses the daily rate from Form R-1111 (not pinned). Closes when R-1111 is pinned and the worksheet is built.

LA-L44. **Open, entry only: Lines 44 and 45 delinquent penalties.** Worksheet inputs (30-day periods late, LDR receipt date, the printed 25 percent cap) are not built. The printed worksheet line 1 value of .25 is shown as the cap only. Closes when the worksheets are built with tests for 30-day increments.

LA-L40. **Entry only: Lines 40-42 additional donations** (Military Family Assistance, Coastal Protection and Restoration, Louisiana Food Bank). Included in Line 47 as printed. No worksheet.

LA-L38. **Not built: Line 38 refund direct-deposit boxes** (Option 1 omitted on the printed form; boxes 2 and 3 need the bank-account question). Form R-5629 (alcoholic beverages and tobacco) and Form R-1035 (business use tax) are not built; the 23A entry must exclude R-1035 amounts as the instructions require.

## Louisiana 2025 IT-540 instruction pin is unverified

1. **RESOLVED 2026-12-22: IT-540 instruction pin.** The former pin `79a918...` matched no downloaded 2025 LDR file. The pin is now `IT540i-WEB-2025-Revised-7-26.pdf` (sha256 `b301af5b...`, printed title "General Information for Filing Your 2025 Louisiana Resident Individual Income Tax Return"). Its printed Line 13 and Lines 18-22 text matches the rules in `taxora/state_la.py` (`it540_credit_settlement`). The other downloaded 2025 booklet, `IT540i-WEB-2025-D11.pdf` (sha256 `bf57a3b4...`), prints the same text for those lines. Not checked against the booklet: printed Lines 14-17 beyond their one-line definitions, and the Line 12 and Line 21 schedule inputs, which are reviewed inputs. Pins updated in `taxora/state_la.py`, `taxora/state_la_credits.py`, `taxora/state_registry.py`, `tests/test_state_la.py` and `data/la-2025-sources-sha256.json`.

## Tax year 2026 is only started

1. **2026 is not a full year yet.** Only the individual core listed in `YEAR_2026_STATUS.md` is built: 2026 standard deduction and Schedule 1-A, generated 2026 tax table and EIC table from Publication 1040 (2026), regular tax/QDCGT/simplified QBI, Schedule SE, NIIT, Form 8863, Section 179, Schedule 8812/CTC, Schedule EIC filer/child tests, Form 6251 AMT and a limited `form1040_from_data(tax_year=2026)` path. *Why open:* the final 2026 Form 6251 instructions were not posted, so MFS Form 6251 line 4 above $640,200 is refused; Schedule 1-A, Schedule A, Schedule D/capital, Schedule D Tax Worksheet, Form 8889, Form 8995-A, 2026 bonus/listed-property limits, all business chains/PDFs, niche returns, states, 2026 field maps/printing and UI checks are not built. Form 1120, Form 4562, Form 4797, Form 8949 and i1040gi are still 2025 revisions on irs.gov. *Closes when:* each missing 2026 source is pinned as final and the matching calculator/PDF set is built and tested.

## Neither return can be filed yet

1. **No fileable Form 1065 or Form 1120-H.** The partnership return path
   (`taxora/form1065_return.py`, `--form1065-return`) and the HOA text return
   (`taxora/hoa_pdf.review_text`, `--hoa-return`) are review copies; `can_file` is always False.
   *Why:* the Form 1065 official-form output (`taxora/form1065_pdf.py`) is a review draft that
   leaves the signature and preparer block and some statements unfilled (see 2a);
   there is no electronic filing
   (MeF schemas, transmitter setup, IRS acceptance testing), no signature step, and the open
   items below. The HOA PDF (`review_pdf`) fills the official form but is a review draft with
   signatures left blank. *Closes when:* an official-form or e-file output exists, the open items
   that touch a return are closed, and a filing gate is designed and reviewed by Alex.

2a. **Form 1065 PDF pages not filled yet.** `taxora/form1065_pdf.py` fills every page of Form
   1065 (page 1, Schedule B with the partnership representative, Schedule K and the Analysis,
   Schedules L, M-1 and M-2) and the K-1s, then adds statement pages for page 1 line 21, Schedule
   B question 3a/3b rows past the fifth, and per-partner K-1 statements. Still not
   done: item G boxes other than those the header gives, the general partner's signature and date
   (left for the signer). The Paid Preparer Use Only block on page 1 is filled from the return's
   `preparer` input (name, PTIN, firm, EIN, address, phone, may-the-IRS-discuss box; `form1065_pdf.py`
   maps w23-w28 and cb14-cb16). The preparer's own signature and date are not filled. A return with no
   `preparer` answer is refused at print; a null `paid_preparer` is accepted for a self-prepared return
   (`tests/test_form1065_print_preparer.py`),
   fiscal-year dates, and other attachments the instructions call for (for example Form 4562
   itself, Schedule B-1/B-2 pages, and the 199A statement's aggregation and other details beyond
   QBI, W-2 wages and UBIA). Each partner's box 20 code Z statement and coded-box overflow now
   print right after that partner's K-1. Zero amounts and counts are left blank. *Closes when:*
   those are added with read-back tests.

## Rules left open because the IRS text was not readable here

Until 2026-12-14 the cloud copy could read only the first 120,000 characters of the 2025
Instructions for Form 1065. Alex then allowed www.irs.gov, so the full PDFs now download into the
gitignored `references/federal/irs/2025/` folder. Each item below closes when its rule is built
from that text with tests.

2. **Self-employment earnings (Schedule K line 14a worksheet, K-1 box 14).** PARTLY CLOSED
   2026-12-14: `taxora/partnership_self_employment.py` computes the 2025 worksheet (i1065 pages
   44-45) from `self_employment_worksheet`. Still open: (a) codes B and C (gross farming and
   nonfarm income) are entered per partner, not figured; (b) line 4a "other items" beyond
   guaranteed payments, the section 1402(i) dealer adjustment and group investment programs are
   not built; (c) the general partners' share of line 3a follows box 1 (the instruction says to
   allocate it like page 1 line 23), which differs only when box 1 carries special allocations.
3. **Form 1065 page 1 line 4 (ordinary income from other partnerships, estates and trusts).**
   CLOSED 2026-12-17: `taxora/form1065_other_pass_through.py` routes PTP ordinary income to
   Schedule K line 11 code ZZ, rental real estate to Form 8825 line 22a, other rental to Schedule K
   line 3a and portfolio amounts by Schedule K line (2025 i1065 p. 19). The return set can't tell
   which part of an entered Schedule K line came from a lower-tier entity, so it lists each route
   for review and flags a missing code ZZ or a Form 8825 pass-through row that doesn't match.
4. **K-1 box 19 code D on Schedule K.** CLOSED 2026-12-14: 2025 i1065 p. 50 says Schedule K line
   19a combines codes A, D and F, so line 19a now includes code D. The 2026 draft K-1 instructions
   rework box 19 into codes A-F, so the 2026 year still needs its own pass.
5. **Schedule K line 6c (dividend equivalents) in the Analysis of Net Income (Loss).** Text read
   2026-12-14: Form 1065 page 5 says analysis line 1 combines "Schedule K, lines 1 through 11",
   while Schedule M-1 line 2 lists lines 1, 2, 3c, 5, 6a, 7, 8, 9a, 10 and 11 (no 6c), and the
   line 6c instruction (i1065 p. 37) treats it as information for section 871(m). Leaving 6c out
   is the likely reading but no sentence says so, so a nonzero line 6c is still refused. Closes
   with a reviewed source (for example a later IRS e-file test return with line 6c).
6. **Schedule B question 10 netting.** The 743(b)/734(b) netting follows the printed words. The
   2025 i1065 was read on 2026-12-24: its definitions of the aggregate positive and negative
   amounts ("the increase in the partners' shares of basis", "the increase in the basis of
   partnership property") fit netting by partner and by property but don't say so outright, so it
   stays a review note. Question 10d is now shown "as a positive number", as the instructions say
   (it was signed before; test changed, noted in PROGRESS).
7. **K-1 codes without a read heading are refused, not guessed:** box 11 G, H, T-X; box 13 Q, T,
   U, AF-AJ; box 19 E; box 15 AN, BD-BG; box 20 BA-BD. On 2026-12-24 the instructions' "List of
   Codes for Schedule K-1 (Form 1065)" supplied captions for box 11 L and N, box 15 C, D and P, box
   17 D and E, box 19 F and G and box 20 F and G, which are now built; the list marks box 11 G and
   H, box 13 Q, box 15 AN and box 19 E "Reserved for future use", so those stay refused.
   CLOSED 2026-12-24: the same list marks every other refused code reserved too (box 11 T-X, box 13
   T-U and AF-AJ, box 15 BD-BG, box 20 BA-BD), so nothing on the list is left to build; they are
   refused because the IRS reserves them.

8. **Schedule K line 20a and 20b (investment income and expenses).** CLOSED 2026-12-14 for the
    return path, updated 2026-12-17: 2025 i1065 p. 51 says line 20a is the investment income
    included on Schedule K lines 5, 6a, 7 and 11, and line 20b is investment expenses other than
    interest. Code A is capped at each partner's share of lines 5, 6a and 7 plus their share of a
    positive line 11 code A; code B is each partner's share of the entered line 20b. Still a
    reviewed entry: which part of line 11 codes other than A, or of line 13e, is investment income
    or expense.
9. **Schedule K line 17a (post-1986 depreciation adjustment).** Since 2026-12-24
    `taxora/amt_depreciation.py` figures it from a reviewed asset list (`amt_depreciation_assets`
    on the Form 1065 and Form 1120-S returns; line 15a on the 1120-S): property placed in service
    after 1998 on 200% DB is refigured with 150% DB, same convention and recovery period, from
    Pub. 946 (2025) Tables A-14 to A-18 (3, 5, 7 and 10-year columns). The partners' shares are
    still entered (`amt_depreciation`) and must add up to the figured amount. Still open: property
    placed in service before 1999 (AMT class lives), section 1250 property not on straight line,
    short years and dispositions (Rev. Proc. 89-15), special allowance property elected out before
    2016 (the entity and Form 6251 instructions differ), depreciation capitalized to inventory,
    and the asset list isn't drawn from the Form 4562 workpaper itself. When page 1 line 16a is
    not zero and neither is given, the return stays open. Depreciation on Form 8825 or Form
    1125-A does not raise this flag yet.
10. **Schedule M-2 line 9 equals the partners' item L ending capital.** CLOSED 2026-12-14: the
    2025 i1065 p. 63 says line 9 "should equal the total of the amounts reported as the partners'
    ending capital accounts in item L" (tax-basis capital). It says "should", so a difference stays
    an open item rather than an error.

## Entered by hand or inferred, for review

11. **Self-employment amounts** (entry 2): codes B and C are preparer-entered; the older
   `self_employment` input (all codes entered by hand) is still accepted with a review note.
12. **Item F (total assets) tie.** The return flags item F when it differs from Schedule L line 14
   column (d). The item F instruction ("total assets at the end of the tax year, as determined by
   the accounting method regularly used in keeping the partnership's books") was read; treating
   that as Schedule L line 14 column (d) is an inference, so it is an open item, not an error.
13. **CLOSED: HOA text copy, lines 23a-23f.** The text copy now prints the captions from the
    2025 Form 1120-H (f1120h--2025.pdf), and the HOA lines were checked against IRS ATS scenario 10
    (`tests/test_form1120h_ats.py`): lines 8 through 25 match. That scenario leaves items B to D
    blank, so the review path refuses it on the 60% gross income test, as it should.
14. **Form 1065 line 21 (other deductions) statement.** Items are the preparer's reviewed
    list (`taxora/form1065_other_deductions.py`). The 2025 i1065 line 21 list was read on
    2026-12-24: an item may now carry an optional `kind`; the instruction's examples are accepted
    and the items it bars (government fines, expenses for tax-exempt income, NOLs, political and
    lobbying costs, section 162(q) settlements, entertainment) are refused with its direction. An
    item without `kind` is still only the preparer's answer, and the 50% meals limit isn't figured.
15. **"Form 4562 not required" for line 16a** is the preparer's reviewed answer. Since
    2026-12-24 it can be backed by the 2025 i4562 Who Must File items (`depreciation.who_must_file`,
    five yes/no answers; any yes refuses "not required"). The plain `{"form4562_required": false}`
    is still taken as a reviewed answer; the one figure the return checks it against is Schedule K
    line 12 (a section 179 deduction makes the form required).

## Refused instead of computed

16. **Partnership Form 4562 covers GDS equipment, listed property and amortization.** Section 179
    stays off line 22 and must equal Schedule K line 12 (2025 i4562, line 22). Listed property
    (Part V, through `form4562_listed_property.part_v_for_return`) and amortization (Part VI) were
    joined by 2026-12-24. Still not built: ADS for property other than listed property and more than
    two section 179 elections. *Closes when:* those are built with tests.
17. **Two or more curative section 704(c) properties in one workpaper.** Refused: each would
    draw on the full box 1 income, so a partner could give up more income than it has. *Closes
    when:* curative income is shared across properties under Treas. Reg. 1.704-3(c), with tests.
18. **Form 1065 page 1 lines 24-27 and 29** (look-back interest, BBA imputed underpayment, other
    taxes, elective payment) must be zero in the return path until their forms are joined.
    Line 26 is joined 2026-12-24: with `aar_imputed_underpayment` (the reviewed section 6225
    workpaper plus entered estimated interest and penalties) it must equal their total.
    Line 29 is joined the same day: with `form3800_part3` it must equal Form 3800 Part III line 6
    column (h). Line 24 is joined from Form 8697 Part II (SMIM, `taxora/form8697_smim.py`) for tax
    years beginning in 2018 or later, with each accrual period's Table 1 rate entered; line 25 from
    Form 8866 for a pass-through entity (`taxora/form8866_passthrough.py`) the same way; line 27
    from `other_taxes_statement` (each payment's purpose and amount). Item 18 is closed.
19. **Schedule K lines not built in the return path** must be zero there (everything except
    the lines the allocation carries, 3a/3b, 9b/9c from `capital_gain_detail`, 14a-14c from
    `self_employment`, 17a from `amt_depreciation`, 17b-17f from `amt_items`, 15a-15f from `coded_lines`
    (since 2026-12-24: 15a code C, 15b D, 15c E, 15d F and 15e G with each credit's type, 15f the
    other box 15 codes), and 20a/20b from lines 5, 6a and 7 or the entered `investment_income`); line 20c is also refused when a
    section 199A statement is given.
20. **Schedule K lines 9b and 9c (collectibles (28%) gain, unrecaptured section 1250 gain).**
    Not computed: neither the partner allocation nor Schedule D (Form 1065) carries them. The
    preparer can enter reviewed per-partner amounts (`capital_gain_detail`), and the return notes
    that they were entered by hand; nothing checks them against line 9a or Schedule D. Since
    2026-12-24 the return takes an optional reviewed Form 4797 Part III workpaper
    (`form4797_part3`, filer partnership): its lines 31 and 32 feed Form 4797 lines 13 and 6, and
    line 9c must be at least the unrecaptured section 1250 gain Part III figures for business
    assets (smaller of line 22 or 24 less line 26g, per property with a Part I entry). Since
    2026-12-24 Schedule D (Form 1065) and Schedule D (Form 1120-S) take an optional reviewed
    `collectibles` list (the collectible transactions inside the long-term Form 8949 totals, the
    collectibles parts of lines 8a, 13 and 14, and Regulations 1.1(h)-1 look-through gain), which
    figures line 9b (1065) or 8b (1120-S); the 1065 partners' entered 9b shares must add up to it
    and the 1120-S allocation's line 8b must equal it. Still open: the 9c amounts from installment
    sales, other partnerships, estates, trusts, REITs and RICs (entered), and collectibles from Forms
    4684, 6252, 6781 and 8824 (enter them in the line they reach). *Closes when:* those are carried
    from their own forms, with tests.
21. **K-1 item M Yes, item N not zero, and item K3 checked.** Since 2026-12-24 the return takes
    `k1_parts.item_m_statements` (each contributed property's date and built-in gain or loss, or a
    date's totals for more than 10 properties, not netted; 2025 i1065 Item M) and
    `k1_parts.box_20x_statements` (X* STMT with the aggregate ending balance of each partner's or
    related person's payment obligations; i1065 box 20 code X, Example 1 reproduced). Item N stays
    an entered amount; it is an open item only when the allocation lists no section 704(c)
    property. Still open: the X* STMT line on the printed K-1 (UI-LATER).
22. **CLOSED 2026-12-24: Schedules K-2 and K-3 (Form 1065) Parts I-XIII are built and join the
    return as `k2`** (see S-2, S-10 to S-12); printing them is UI work. Earlier note: Schedules K-2
    and K-3 were not built; when the domestic filing exception is not met, or not given, the return
    stays open.
23. **HOA attachments in the text copy are summaries.** The line 7 and line 15 statements print
    in full, but Schedule D, Form 4562 and Form 4797 print one line each (the amount that carries
    to Form 1120-H). Only the PDF fills those forms line by line, and it needs the IRS PDFs on
    Alex's D: drive. Closes when a fileable copy is built (entry 1).

## Tests

24. **6 tests fail in this Linux checkout, all for want of tkinter** (the desktop UI). Down
    from 40 on 2026-12-14: reference PDFs are now found through `taxora/reference_files.py`
    (TAXORA_REFERENCES, then Alex's D: drive copy, then the gitignored `references/` in the
    checkout), and the IRS PDFs the tests pin were downloaded from irs.gov into that folder; every
    one matches its SHA-256 pin. The `.artifacts` scratch folder must exist. Mississippi and
    Louisiana state PDFs still come only from the D: drive here. *Closes when:* run where tkinter
    is installed (Alex's computer, or `apt install python3-tk`).
25. **19 test modules are not collected here** (tkinter UI screens and integration tests that
    open the UI or the local library): `test_business_workpapers`, `test_client_list_ui`,
    `test_corporate_chain_viewer`, `test_corporate_viewer`, `test_form461_integration`,
    `test_hoa_screen_ui`, `test_linked_basis_integration`, `test_linked_income_integration`,
    `test_linked_k1_integration`, `test_linked_k1_loss_integration`,
    `test_linked_k1_nol_integration`, `test_linked_tax_and_return_binding_integration`,
    `test_loss_integration`, `test_nol_integration`, `test_partnership_integration`,
    `test_regular_tax_cli`, `test_reviewed_package`, `test_ui_personal_return_screen`,
    `test_workpaper_viewer`. *Closes when:* run on Alex's computer.
26. **Three hoa-2025 tests were changed in the merge with the codex branch** (merge commit
    dc54e80): where codex rewrote Form 8990 Schedule A and the carryforward rolls and the Form
    3800 vintage roll, the codex version was kept and three hoa-2025 tests now use its inputs (in
    `tests/test_business_interest_8990_part2.py`, `tests/test_business_interest_8990_schedules.py`
    and `tests/test_form3800_part3_carryforward.py`). *Why open:* Alex has not reviewed which
    version of those functions should stand. *Closes when:* Alex confirms, or the old cases are
    restored as extra tests against the kept code.
27. **IRS test returns: scenarios 2 and 3 checked, the others not yet.** IRS publishes 2025 Form
    1065 e-file test scenarios (ATS 1-4, A and B, irs.gov/pub/irs-wi); `tests/test_form1065_ats.py`
    runs scenarios 2 and 3 through the core path.
    - Scenario 2 (Jennings Boats LLC, three general partners, ordinary income and distributions):
      page 1, Schedule K lines 1 and 19a, the Analysis, Schedule M-1 and each K-1's box 1, 19A and
      item L ending match. Its own Schedule M-2 does not tie to Schedule L, item L or M-1; the test
      uses the item L totals and checks that the gates flag the rest.
    - Scenario 3 (Eastland Quarries): page 1 with Form 1125-A, Form 4797 and the line 7 and line
      21 statements, Schedule K lines 1, 5, 8, 9a, 10, 13a, 14a, 14c, 17a-17c, 17f, 18c, 19a, 20a,
      the Analysis,
      and the K-1 amounts match (whole dollars; on box 10 partners 2 and 3 tie at -12,712.50 and
      the scenario gives the extra dollar to the other partner). It found a bug, now fixed: line
      20a was forced to equal the partners' whole share of lines 5, 6a and 7, but the instructions
      allow less (6,401 of 14,225 here). Not covered: the mid-year sale of partner 2's interest to
      partner 3 is modeled as whole-year units 110/45/45, which gives the same shares here but not
      in general; Schedule K lines 17a-17f (AMT items) are entered as reviewed amounts
      (`amt_depreciation`, `amt_items`), not computed; partner 1's box 14A (739,523) is entered
      as given because the scenario doesn't show how it differs from box 1 (735,064); the K-1 box
      19A amounts in the scenario do not add up to Schedule K line 19a, so box 19A isn't checked;
      Schedules L and M-3 are not checked.
    - Scenario 1 (Sam Starling LLP, 27 K-1s): since 2026-12-24 `tests/test_form1065_ats_scenario1_m3.py`
      checks its Schedule M-3 Part I and Parts II-III totals (lines 23, 24, 26 and Part III line 31)
      through `form1065_m3_return.build`. The scenario leaves the line 21a reversal out (10,000 in line
      21a column (a) and line 21g column (d), nothing in (b) or (c)); the instructions say to reverse
      column (a) in column (b) or (c), so the test enters that reversal. Its Form 8825 (line 23 =
      Schedule K line 2 = 203,125) is reproduced too; it left line 1(c) blank on an M-3 return, which
      showed that `taxora/form8825.py` wrongly required a code (the instructions say "any applicable"
      code), now a review note. Page 1 (line 23 = 80,681,403) and Form 4797 Part III are reproduced;
      the scenario prints line 31 blank and line 32 10,000 for a 1245 gain that is all recapture,
      though it carries 10,000 to line 13 as the arithmetic gives (line 31 10,000, line 32 0). Scenario 4 (110 pages) was
      found at irs-pdf/irs-wi as ty25-f1065-ats-scenario04.pdf; A and B were not found.
    *Still open:* the rest of scenario 1 (Forms 4562 and 8882, Schedule L, the K-1s) and scenario 4.
    *Closes when:* each scenario has a test like scenario 2's.
28. **Whole dollars: printed return done, e-file and one statement open.** Setting
    `"whole_dollars": true` on the return input prints every amount on the Form 1065 PDF and K-1s
    in whole dollars, rounded half up from the cents total as i1065 "Rounding Off to Whole
    Dollars" says, and spreads each K-1 line's rounding so the partners still add up (scenario 2
    box 1 now prints 114,953,351 / 153,271,134 / 114,953,351 as the IRS copy does). Still open:
    the Section 199A statement text keeps cents in that mode, Schedules L, M-1 and M-2 can be a
    dollar off their own footing after rounding (the instructions accept this), and MeF amount
    fields are believed to be whole dollars only (to confirm against the MeF schema).
    *Closes when:* the 199A statement follows the flag and the e-file output is checked against
    the MeF schema.
29. **Self-employment worksheet: a partner that is itself a partnership.** The worksheet (i1065
    pp. 44-45) leaves only "limited partners, estates, trusts, corporations, exempt organizations,
    and IRAs" out of line 3c, and the K-1 note says not to complete box 14 for "an estate, a trust,
    a corporation, an exempt organization, or an IRA", but the box 14 sentence speaks of "each
    individual general partner". `taxora/partnership_self_employment.py` treats any non-individual
    partner, a partnership included, as outside lines 3c and 4c. *Why open:* the IRS text doesn't
    settle a general partner that is a partnership (found in the 2026-12-14 audit). *Closes when:*
    a reviewer decides from the instructions, Schedule SE guidance or the regulations whether a
    partnership partner gets box 14 code A, and the code follows. Since 2026-12-24 the preparer
    can choose it: `self_employment_worksheet.upper_tier_partnerships` lists partnership partners
    to count like individuals (neither exclusion list names a partnership); without it the old
    treatment stays.
30. **Schedule B question 13b was read from a draft.** The Schedule B wording came from the IRS
    ATS copy, which asks 13b for Form 8964 counts; the final 2025 form and instructions (page 28)
    reserve 13b. CLOSED 2026-12-14: 13b is no longer asked, the rest of the wording was compared
    with the final form and matches, and the source now names the final form.
31. **CLOSED 2026-12-24: Schedule K lines 17d and 17e are built.** `amt_items.oil_gas_geothermal`
    gives each partner's separate oil and gas and geothermal amounts, which must add up to codes D
    and E and make the partner's statement; the K-1 captions come from the 2025 i1065sk1 list of
    codes. The amounts passed through in other boxes are still the preparer's statement. Earlier
    note: **Schedule K lines 17d and 17e (oil, gas and geothermal AMT items) are refused.** i1065 lines
    17d-17e: each partner needs a statement with the amounts figured separately for oil and gas
    properties and for geothermal deposits, and items passed through in other boxes stay out of
    17d/17e. That statement isn't built, so nonzero 17d or 17e is refused. *Closes when:* the
    statement is built from separate oil-and-gas and geothermal inputs.
32. **Item L after whole-dollar rounding.** Each item L line is rounded across partners so the
    lines still add up, but within one partner beginning + changes can then differ from ending
    by a dollar. *Closes when:* ending is derived from the rounded lines or the difference is
    put on "other increase (decrease)", after checking which IRS expects.
33. **No e-file output, and it needs Alex.** MeF schemas and business rules are given only to
    registered software developers (IRS e-Services, an e-file application with an EFIN/ETIN),
    and filing also needs ATS testing with the IRS. *How Alex can fix it:* apply for e-Services
    and a software developer role (ETIN), then the schemas can be downloaded and the XML output
    built and tested against the ATS scenarios already in `tests/test_form1065_ats.py` and
    `tests/test_form1120h_ats.py`.
34. **Resolved 2026-12-24: every file named below is now in `data/irs-2025-pdf-sha256.json` or
    `data/irs-niche-2025-pdf-sha256.json` (checked by file name), along with the other pinned
    PDFs the code reads.** Earlier note: **IRS manifest leaves out five PDFs the code reads.** `data/irs-2025-pdf-sha256.json` lists
    272 files, but the Form 8810, 8993 and Publication 510 code reads `f8810--2025.pdf`,
    `i8810--2025.pdf`, `f8993--2025.pdf`, `i8993--2025.pdf` and `p510--2025.pdf` from the same
    folder, so `tests/test_irs_manifest.py` reports them as unmanifested once they are present
    (and the 8810/8993 tests fail when they are absent). Their pins are in
    `taxora/source_registry.py` and `tests/test_source_pins_business.py`. Some code also reads
    revision-named copies (`f1118sk--2018.pdf`, `i1118sk--2018.pdf`, `f8611--2021-12.pdf`) of
    files the registry pins under their irs-pdf names. *How Alex can fix it:* add those five
    entries to the manifest (or move them to their own pinned list), and pick one file name
    per source so a fresh checkout can fetch every PDF from one list.
35. **Desktop (tkinter) tests can't run on Linux CI without Tk.** Six tests import the desktop
    UI and fail with "No module named tkinter" where Tk isn't installed. *How Alex can fix
    it:* install python3-tk on CI, or skip those tests when tkinter is missing.
36. **IRS ATS 1120-S scenario 5 Schedule M-2 line 3 doesn't match its Schedule K.** Its line 3
    statement lists net rental real estate income of 3,625 while its own Schedule K line 2 (and
    the K-1 box 2 amounts) show 3,575, so its M-2 lines 3, 6 and 8 are 50 higher than the
    derivation from Schedule K. `tests/test_form1120s_m2_derive.py` checks the derived figures
    and the lines that do agree. Nothing for Alex to do unless the IRS reissues the scenario.
37. **Form 1120-S return set: what it doesn't do yet.** `taxora/form1120s_return.py` builds a
    review draft only. K-1 Parts I-II (items D, F2, F3, G, H, I), page 1 items F and I, Schedule B
    and the Schedules K-2/K-3 filing exceptions were built on 2026-12-17 (see S-1). Open: the
    statements some K-1 codes need (type of income or credit for ZZ*, property details for noncash
    contributions, box 12 code G, which is refused) and official PDF output (UI-LATER). Since
    2026-12-24 code ZZ on lines 10, 12e and 13g takes a list of {type, amount}: the K-1 shows ZZ*
    with the amount (one type) or STMT (several), and each shareholder's statement splits its ZZ
    amount by type; a plain ZZ amount leaves an open item asking for the type.
    Checked 2026-12-24 (`tests/test_form1120s_ats_scenarios_7_8.py`): scenario 7's Schedule M-3 Parts
    I-III reproduce, with line 26 column (d) equal to its Schedule K line 18 (-13,331,497); the scenario
    prints column (d) blank on Part II lines 6, 11 and 15, so those carry column (a). Scenario 8's Form
    8825 reproduces (line 23 3,535,000). Scenario 8 isn't usable as a whole-return check: its Schedule K
    line 18 is 378,384,000, but lines 1, 2 and 11 give 484,849,000 + 3,535,000 - 110,000 = 488,274,000,
    and its Schedule M-1 and balance sheet are in the thousands against page 1 income in the hundreds of
    millions.
    *Closes when:* each piece is built and checked against the IRS 1120-S ATS scenarios 5-8.

38. **IRS ATS 1120-S scenario 6 doesn't follow the 2025 K-1 code list, so it isn't used as a check.**
    Scenario 6 (WorkNAllDay, ty25-f1120s-ats-scenario06) puts "Expenses under Section 212" on
    Schedule K line 12d (the form's caption is "Section 59(e)(2) expenditures") and prints it in
    K-1 box 12 with code A (cash contributions 60%). The 2025 Instructions for Form 1120-S put
    section 212 expenses on line 12e with code Z. It also prints the Form 8941 credit in box 13 with
    code P, where the 2025 list has code BA for that credit, and its Schedule M-2 line 5 statement
    lists a section 179 deduction of 11,463 while Schedule K line 11 is 62,935. These are e-file
    test data, not worked examples. *How to fix:* nothing in Taxora; use scenario 6 only for
    e-file schema tests once e-file exists. Scenario 5 stays the end-to-end check.

39. **IRS ATS Form 1120 scenario 1's Schedule M-2 doesn't add up.** Line 1 is 1,300,720,012, line 2
    67,250,945, line 4 1,804,817,786, line 5a 1,204,763,902, line 6 882,718,261 and line 7
    2,087,482,163, but line 8 is printed as 1,085,306,580 (line 4 less line 7 would be
    -282,664,377). Line 8 does match Schedule L line 25, so the test keeps lines 1-4 and sets line 7
    to 719,511,206 to tie; the builder refuses the printed figures. Everything else checked
    (page 1, Schedule J, Schedule L, item D) matches. *How to fix:* nothing in Taxora.


40. **Consolidated Form 1120 returns aren't built.** The Form 1120 return set covers one
    non-consolidated corporation. Schedule M-3 Part I lines 5a-8 (nonincludible and other
    includible entities) are entered and combined but nothing checks their attached statements,
    and Part II lines 29b/29c (mixed 1120/L/PC groups) are refused. *How to fix:* decide whether
    Taxora should prepare consolidated returns (Form 851, consolidating schedules, M-3 Part II per
    member); if yes, that is its own checklist item.

41. **Form 1041 ESBT tax and ESBT NIIT aren't built.** PARTLY CLOSED 2026-12-17: the ESBT Tax
    2026-12-22 (1.2 pass): the S-portion Schedule I is built for ESBT Tax Worksheet line 14b (`s_portion_schedule_i`
    and `schedule_i(esbt=True)`; line 54 from lines 27/49/50/53 per i1041si 2025; no Part II for ESBTs). The item
    previously said "Schedule I line 14b"; the instructions put the S-portion AMT on Schedule I line 54 and
    ESBT Tax Worksheet line 14b. Hand-checked tests in `tests/test_form1041_esbt_s_portion.py` and
    `tests/test_form1041_schedule_i.py`.
    2026-12-22 (1.2 item 8.1, ESBT NIIT): the S-portion Form 8960 worksheet is built in
    `taxora/form1041_esbt_niit_s_portion.py` (lines 8, 11, 12 = line 7, S AGI item for 19a) and
    feeds the combined ESBT NIIT in `niit_esbt` via `schedule_g(form8960_esbt={..., "s_portion_entries": ...})`.
    i8960 2025 has no separate S-portion line 21: the S portion only feeds lines 7 and 19a of one
    combined NIIT on Schedule G line 5. Hand-checked in `tests/test_form1041_esbt_niit_s_portion.py`
    (combined NIIT $2,787.30). Still open, refused: S-portion passive, CFC/PFIC/QEF, S corporation
    stock disposition, deduction recoveries and grantor-portion NII (each needs its own worksheet);
    the line 18b charitable deduction for the S portion under section 170(b) is a reviewed combined
    input, not computed.
    Worksheet lines 1-17 for ordinary S-portion income are built (`taxora/form1041_esbt_s_portion.py`,
    37% of S-portion taxable income, 15 tests), feeding Schedule G line 4. 2026-12-22: S-portion
    qualified dividends (line 2b, with line 3 zero) now use the Qualified Dividends Tax Worksheet
    (line 23, 2025 $3,250/$15,900 bands, 37% for lines 20 and 22; 4 hand-checked tests in
    `tests/test_form1041_esbt_s_portion.py`). Still open: S-portion capital gain (line 3, maximum
    tax, refused), S-portion Part IV on Schedule I (qualified dividends or capital gain, refused),
    S-portion credit limits (refused above line 14c), and the ESBT NIIT rules (refused).
    Original note follows. Schedule G line 4 (ESBT Tax Worksheet,
    i1041 2025) and the ESBT Form 8960 rules (separate S and non-S portion NII, combined AGI,
    i8960 2025 "Special computational rules for ESBTs") are refused in
    `taxora/form1041_schedule_g.py`. Form 8960 line 19a (AGI) is entered, not worked out from
    page 1, and the Form 8978 "treat as positive on line 2e" entry isn't modeled. *How to fix:*
    build the ESBT Tax Worksheet from i1041 2025 with an ESBT hand case, then the ESBT NIIT
    worksheet; no data is missing, it's queued work.

42. **Schedule D (Form 1041) gaps.** PARTLY CLOSED 2026-12-17: the Unrecaptured Section 1250 worksheet (line 18b, 18 lines) and the 28% Rate Gain worksheet (line 18c, lines 1-7) are built in `taxora/form1041_rate_gain_worksheets.py` (11 tests), verified against i1041sd 2025. Still open: Form 6252 and partnership line 10 / K-1 line 11 amounts are entered, not recomputed; the section 1202 exclusion inputs are entered; the Schedule D Tax Worksheet exception case stays refused. Original note follows. `taxora/form1041_schedule_d.py` takes Part I/II rows as
    column totals; it doesn't build Form 8949 line by line, the Unrecaptured Section 1250 Gain
    Worksheet or the 28% Rate Gain Worksheet (lines 18b/18c are entered), the section 1202 QSB
    exclusion, or the section 691(c) reduction of Part V line 22 for income in respect of a
    decedent (built 2026-12-24: `compute_page1` and `tax_line_1a` take the part of line 19
    attributable to qualified dividends or capital gain and lower line 2b(2) and line 22 or
    Schedule D Tax Worksheet line 7 for the tax, per i1041sd 2025 Line 26; the split itself is
    entered; 3 tests). The Schedule D Tax Worksheet exception case (line 18b/18c gains with line 18a or
    19 column (2) zero or less) is refused. *How to fix:* build those worksheets from
    i1041sd 2025 next to Schedule D; no data is missing.

43. **Schedule K-1 (Form 1041) gaps.** PARTLY CLOSED 2026-12-17: boxes 9 (directly apportioned deductions, single amount per beneficiary), 10 (estate tax deduction) and 11 codes A-F (final year, item E) are allocated by beneficiary with exact ties in `taxora/form1041_k1_direct_boxes.py` (8 tests), verified against f1041sk1 and i1041sk1 2025. Still open: box 9 code detail, the separate share rule, box 11 carryover amounts per the instructions, boxes 12, 13 (other than A) and 14 (other than A), and the charitable deduction in DNI. Original note follows. `taxora/form1041_k1.py` shares DNI by class but doesn't
    build: box 9 directly apportioned depreciation, depletion and amortization; box 10; final-
    year box 11 items (excess deductions, capital loss and NOL carryovers); boxes 12, 13 (other
    than code A) and 14 (other than code A); the separate share rule; a charitable deduction in
    DNI (tier 1 figured without it); capital gains allocated to one beneficiary by the governing
    instrument instead of pro rata. Classes are entered net of deductions, as the preparer
    allocates them. *How to fix:* add these from i1041 2025 Schedule K-1 box instructions, one
    box at a time; no data is missing.

44. **Schedule I (Form 1041) gaps.** `taxora/form1041_schedule_i.py` takes the Part I
    adjustments (lines 2-21) as entered differences; it doesn't refigure them (AMT Form 4952,
    depreciation, depletion, ISO). Line 51 can come from AMT Forms 1116 (`amt_form1116`, 2026-12-24,
    i1041si 2025 Line 51 Steps 1-8 with the trust AMT Worksheet for Line 18; 2 tests) or be entered.
    Not built: ESBT S-portion Schedule I (and its AMT Form 1116); ATNOLs from disaster losses that escape the 90% limit; AMT
    refigured Schedule D amounts for Part IV (regular-tax Part V amounts are used). Line 28's
    "smaller of those losses" is read as the loss nearer zero. *How to fix:* confirm the line 28
    reading with Alex or an IRS example; the rest is queued work from i1041si 2025.

45. **Form 1041 return set and the IRS ATS scenarios.** (2026-12-22 note: Form 172 Part I lines 1-24 and Part II lines 1-10 for estates and trusts, plus the 80% limit, are in `taxora/form1041_nol.py`; 2026-12-22 line 15b pass: the Form 172 NOL deduction is wired into page 1 line 15b through `q['form172']` in `form1041_return.build` (2025 80% limit, `tests/test_form1041_line15b.py`); a hand-entered line 15b is refused with `q['form172']`. Farming and insurance carrybacks are refused (not built); the Form 172 Part I line 23 is not yet computed from the return; the 80% base uses page 1 line 17 before line 15b, less lines 18, 19 and 21 per the pinned i172 and i1041 2025 text.) `taxora/form1041_return.py` composes
    page 1, Schedules B, D, G and I, Form 8960 and K-1 shares, but three things are open.
    (a) Schedule B line 1's "smaller of those losses" is read as the loss nearer zero, as on
    Schedule I line 28. (b) Page 1 line 23 is floored at zero for tax (`loss_see_instructions`
    flags a loss); the form prints the loss itself, and the NOL that follows isn't carried.
    (c) The IRS Form 1041 ATS 2025 scenario 1 (Pearl Purple Trust) can't be used as a math
    check: it marks a simple trust but uses the $100 exemption and a charitable deduction,
    prints Schedule B line 1 as 20,199 against line 17 of 21,049 with no corpus-dividend
    statement, and its Form 8453-FE shows line 23 as -5,250 where page 1 shows -4,250. ATS
    scenarios test e-file schemas, not arithmetic. *How to fix:* confirm the line 1 reading
    with Alex or an IRS example; build the line 23 loss and NOL carryover from i1041 2025
    (line 23 and Schedule B instructions); use ATS scenarios only for field mapping once
    e-file work starts.
    (b) closed 2026-12-24: page 1 now returns `23_before_floor` and `23_printed` (the loss the
    form prints; line `23` stays floored for tax), and `form1041_return.build` figures Form 172
    Part I for this year's loss from `q["form172_part1"]` (the business and nonbusiness split and
    the section 1202 exclusion are entered; line 1, line 16 and line 23 come from the return).
    Without the split, a loss return reports `current_year_nol_needs_form172_part1`. 4 tests in
    `tests/test_form1041_return.py` (NOL 20,000 hand check). Still open: carrying a beneficiary
    share of an unused NOL in a final year (K-1 box 11 code E/F inputs stay entered).
    (d) Closed by 2026-12-22 (Schedule A wired with tests; Form 172 Parts I and II built).
    Original note: work in progress, saved when Alex paused work on Dec 17, 2026: `taxora/form1041_schedule_a.py`
    builds Schedule A (Form 1041) lines 1-7 and Schedule B lines 2, 4 and 5 from i1041 2025, but
    it has no tests yet and isn't wired into `form1041_return.build` (page 1 line 13 and
    Schedule B lines 2, 4, 5 are still entered there). Its line 2 reads "gross income" as all
    income items including tax-exempt income (Regulations section 1.642(c)-3(b)); confirm.
    `taxora/form1041_k1.py` now allows a charitable deduction when income required currently is
    within DNI. When tier 1 is more than DNI, `tier1_with_charity` (2026-12-24, 1 test, the 26 CFR
    1.662(b)-2 Example 1) figures tier 1 by section 662(a)(1) and 1.662(b)-2, with the charitable deduction
    allocated among the classes in proportion and tier 2 only when it is zero. It is wired into
    `form1041_return.build` (k1 `classes_before_charity` and `trust_income`, with Schedule A lines 1 and 4 as the
    charitable amount; 2 tests on the same example as a whole return). The K-1 taxable total is then more than
    Schedule B line 15, as the regulations give (1.661(a)-2(a) limits the deduction to DNI); box 13 code A on this
    path is refused. Also queued: Form 172 Part I
    for estates and trusts (line 1 = line 23 before the floor plus lines 13, 18 and 21). *How to
    fix:* add hand-checked tests, wire Schedule A into the return set, then build Form 172 Part I.

46. **Form 1040-NR gaps.** `taxora/form1040nr_return.py` covers Schedule NEC and lines
    11b-37 for individuals filing single, MFS or QSS. Schedule A (Form 1040-NR) lines 1a-8 are
    built in `taxora/form1040nr_schedule_a.py` (13 tests) and joined to line 12 of the return
    through `tax_lines(schedule_a=...)` (line 12 entered by hand is refused with it). The line 1b phase-down is built (2026-12-21): 30% of line 11b over $500,000 ($250,000 MFS), using the State and Local Tax Deduction Worksheet in i1040sca--2025.pdf for the rate and the 1040-NR instructions for the thresholds and floor; MFS halves the limit. Not built: Schedule OI (residency and
    treaty facts), Schedule P Part II lines 8, 9 and 17 reach 1040-NR lines 7a and 8; lines 10-16 and 18 are refused when nonzero (see N-1; Part I columns (a)-(f) and the Part I/II pairing are built in `taxora/form1040nr_schedule_p.py`; a partnership with no EIN is refused because the instructions do not say how to report one) (Part I columns (a)-(f) and the Part I/II pairing are built in `taxora/form1040nr_schedule_p.py`; a partnership with no EIN is refused because the instructions do not say how to report one), treaty claims (line 1k and
    reduced NEC rates are entered, not checked against a treaty), estates and trusts
    beyond lines 13b and 16 (built 2026-12-24: line 13b from the i1040nr exemption amounts,
    limited to line 11b, and Tax Rate Schedule W, with qualified dividends through the 2025
    Form 1041 Qualified Dividends Tax Worksheet thresholds; still refused or entered: net capital
    gain, the subchapter J distribution deduction and K-1s, which the instructions say to take
    from Form 1041; my reading: the line 13b limit uses line 11b), dual-status returns (started
    2026-12-24, see P5: the India student standard deduction is refused), Form 1040-C
    credits (line 29 is entered), and the Schedule NEC line 14 rounding (each column is
    rounded to cents; the form gives no rule). Lines 16-18 day count now comes from Schedule OI
    item H (2025) when a Schedule OI result is passed (2026-12-22). *How to fix:* queued work from i1040nr 2025;
    treaty rates need a reviewed treaty table before they can be checked.
    Queued when work paused on Dec 17, 2026 (not started in code): Schedule A (Form 1040-NR)
    lines 1a-8 (line 1b limited by the 2025 SALT limit, $40,000 or $20,000 MFS, reduced over
    $500,000 MAGI), the India Article 21(2) standard deduction, Schedule OI item L into line 1k
    (the i1040nr Andrea example is a ready hand case). Item H days into the Schedule NEC 183-day
    test: done 2026-12-22.

C-1. **Form 2220 (corporate estimated tax penalty) limits.** `taxora/form2220.py` figures
    Parts I-IV and Schedule A for a Form 1120 corporation with a 12-month tax year beginning
    in 2025 and feeds Form 1120 line 34 through `form_2220` in `taxora/form1120_return.py`.
    Not built: short and 52-53 week years, S corporations and other filers (Forms 1120-S,
    990-PF, 990-T), a Form 4466 quick refund (Schedule J line 15) with Form 2220, underpayment
    periods past March 15, 2027 (the form's last line), and disaster-relief due dates. The
    adjusted seasonal method's 70% base period test is a reviewed answer (it needs monthly
    figures the form doesn't carry); the large corporation test ($1 million of taxable income
    in a prior 3 years) is a reviewed input. Each 25% installment and each penalty
    computation is rounded to the cent; the form gives no rule. *How to fix:* short years from
    Regs. 1.6655-5; quick refund from i2220 line 11 and Form 4466 instructions.

C-2. **Form 1120 credit limits: what is still entered by hand.** `taxora/form1120_credits.py`
figures Schedule J line 5c (Form 3800 Part II) and line 5d (Form 8827). Form 3800 Part I lines 1-6
and the credit use (carryforwards earliest first, then the 2025 credit; 2025 credit left unused;
2026 carryforwards; a 2005 credit left after its 20th year as a 2026 section 196 deduction) are
figured in `taxora/form1120_gbc.py` when `form_3800` gives `credits` (nonpassive Part III lines
1a-1zz and 2005-2024 carryforwards). Form 8827 line 9 is zero when `applicable_corporation` is
false (i4626 2025 "Calculating CAMT"). Still reviewed or refused: Form 1118 foreign tax credit on
line 5a (checklist 7.1b; the Form 1118 Schedule A/B/H/K modules exist for the HOA review but aren't
wired to Form 1120); Form 3800 lines 25 and 30-35 (eligible small business and specified credits)
and passive credits (closely held and personal service corporations); the 1-year carryback of the
unused 2025 credit (amended 2024 return or Form 1139), carrybacks from 2026, changed or recaptured
carryforwards, transfer and elective payment elections, and marginal well or section 6417(b)
credits; Form 4626 Part II line 9 for an applicable corporation; and section 383/384 cases, which
both forms refuse because they need an attached computation. A controlled group member must enter
its reviewed share of the $25,000 (section 38(c)(6)(B)). Form 8827 line 4 uses Schedule J line 2
less lines 1c, 1e and 1f, the corporate regular tax that the Form 3800 instructions define; if a
section 26(b) item lands elsewhere (for example line 1g or 1z), check it by hand. Historical NOL
carryback review and multi-year carryover approval in the return file remain workflow items.
How to fix: wire the Form 1118 modules into Schedule J line 5a, take specified and passive credits
through `taxora/form1120_gbc.py` by class (as `taxora/hoa_3800.py` does), and add Form 4626 Part II.

C-3. **Form 1120 page 1 lines still entered by hand.** `taxora/form1120_sources.py` figures lines
2, 8, 9, 12, 19 and 20 from Form 1125-A, Schedule D, Form 4797, Form 1125-E, the charitable limit
and Form 4562; `taxora/form1120_interest.py` figures line 18 from Form 8990 (two page passes:
line 6 with all business interest allowed, then line 30 as the deduction); line 29a is figured
from the pre-2018 and post-2017 carryovers when it's left out. Still reviewed entries: Schedule J
line 3 CAMT (Form 4626, applicable corporations only) and Schedule J other taxes 9a and 9c-9z (9b
comes from Form 8611). Line 19 is refused with a line 29a NOL deduction, because the 80% NOL
limit and the 10% charitable limit depend on each other; enter line 19 reviewed then. Form 8990
here keeps all business interest on line 18 (no proportional split across farming or rental
lines), refuses pass-through and S corporation lines 12, 14, 15 and 19, and refuses a binding limit
with Schedule C or Form 8993 special deductions (their taxable income limits change with line 6;
on the line 6 page line 29b stays as entered); a figured line 29a is refused with a Schedule C or
Form 8993 workpaper (the NOL base leaves out the section 250 deduction that Form 8993 figures
later); the section 162(m), 280G and TARP pay limits are applied
before Form 1125-E column (f). Schedule D, Form 4797 and Form 4562 are the bounded versions the Form
1120-H path uses (direct sales, capital gain distributions, up to four equipment sales, GDS
equipment); capital loss carryovers and other supporting forms are refused.
*Changed test:* `tests/test_form1120_chain.py` test_special_deductions_reduce_nol_base now
expects 312,400 (was 320,400): i1120 2025 line 30 puts the 80% base after the line 29b special
deductions other than section 250, and line 29a can't exceed taxable income after special
deductions; the old test treated all of line 29b as section 250 with no Form 8993.
Form 2220 short and 52-53 week years and the Form 4466 quick refund (C-1), CAMT (Form 4626, which
applies only to corporations with over $1 billion of average financial statement income) and the
Schedule J other taxes 9a and 9c-9z (recapture and section 1291 items) are left as niche for now.
How to fix: build Form 4626, split Form 8990 interest across return lines, and widen the Schedule
D/4797/4562 inputs.

C-4. **2025 individual NOL (Schedule 1 line 8a) bounds.** `taxora/individual_nol_2025.py` and
`chain(..., nol=...)` in `taxora/form1040_chain.py` figure line 8a from pre-2018 and post-2017
carryovers (i172 Rev. 12-2024 "NOL deduction limitation"; base = line 11 before the NOL less lines
12e and 13b). Refused: deductions that change with AGI (`deductions_fixed` must be true), a line
13a QBI deduction and Schedule 1 lines 20-21 (they depend on income after the NOL), and pre-2018
NOLs larger than the base (they need the Form 172 Part II modified taxable income worksheet).
Farming and insurance rules, carrybacks and status changes are not built. How to fix: refigure
QBI after line 8a and add the Form 172 Part II worksheet.

C-5. **Form 1120-H general business credit (checklist 3.5 core).** `figure_credit_use` in
`taxora/hoa_3800.py` fills Form 3800 column (i) and line 21 for current credits after the
carryforwards (classes on Part II lines 17, 26 and 37; credits in the i3800 "Order in which credits
are used"). Section 48, 48C and 48E elections keep a reviewed column (i), because the net elective
payment depends on it. Left as niche: Form 1118 into line 21, the carryback of the unused 2025
credit, recapture amounts on line 22 (still reviewed entries tied to their forms), and transfer
elections.
47. **Form 7203 gaps (S corp and partnership track).** `taxora/form7203.py` builds Parts I-III
    from a K-1 with several loans. Not built: the Regulations 1.1367-1(g) election (refused),
    two forms for a partial sale or redemption of stock during the year. Why the election stays
    refused (read 2026-12-24): Regulations 1.1367-1(g) (eCFR, current as of 2025-12-01) has losses
    reduce basis before nondeductible expenses, and the excess over stock and debt basis carries
    to the next year; the Form 7203 instructions put the nondeductibles on line 13 (after the
    losses in column (c)) but still take line 28 ("the portion of line 13 that is attributable to
    the election") out of debt basis before the column (d) losses. Following the form would let
    nondeductibles use debt basis ahead of losses, which the regulation's order doesn't. A reviewer
    should say whether line 28 is the nondeductible amount left after the losses in column (d), or
    the IRS should clarify; then build it with the regulation's order. Open-account debt over
    $25,000 is now listed for formal-note tracking next year (2026-12-17); its repayment gain stays
    ordinary, as the instructions' line 34 says, though their line 17 caution reads the other way
    for gain, so a reviewer should confirm. My readings to
    check: boxes 7 and 8a go to line 3g or line 38 each on its own (not netted), and each box 10
    code is placed on its own; when the net increase can't fully restore several repaid loans, it
    is split by each loan's reduction (the regulation says only "in proportion" for the second
    step). Fix: confirm these readings against Regs. 1.1367-2(c)(2) and the next Form 7203
    revision.

48. **Form 1065 core (checklist 5.1-5.3): what the core run left out.** Alex asked on 2026-12-17
    for core code only, so 5.1-5.3 are DONE for the core and these stay open:
    (a) page 1 lines 24-27 and 29 (Form 8697/8866 look-back interest, BBA AAR imputed underpayment,
    other taxes, the AAR payment) are refused when nonzero until those forms are joined;
    (b) Schedule K line 15 credits (CLOSED 2026-12-24: entered by code on coded_lines; the credit
    forms themselves, such as Forms 3468, 6765 and 8586, are figured elsewhere and their amounts
    entered), line 16 and the K-2/K-3 international items beyond the domestic filing exception (both
    built since), line 20c statement codes other than Z, and the 704(c) statement;
    (c) the grouped K-1 codes in item 7 above;
    (d) 704(c) with varying interests together with extraordinary items, a sale under interim
    closing, or interim closing with special allocations or extraordinary items (built since
    2026-12-24: with special allocations under proration, book shares follow box 1's day-weighted
    special ratio, `VARYING_SPECIAL_704C_SCOPE`; under interim closing, with the property's book
    and tax depreciation split by segment from the closed books, `INTERIM_704C_SCOPE`), and 743(b) recovery for property the transferee has no interest in;
    (e) CLOSED 2026-12-24: under the interim closing method coded_lines is given by segment
    (`by_segment`), and each segment's amounts are shared by that segment's units (Regulations
    1.706-4); the allocation result now lists each segment's holdings;
    (f) CLOSED 2026-12-24: the 734(b) effect of a 732(d) election (the partnership's basis in the
    734(b) inputs includes the 732(d) adjustment, Regulations 1.734-1(b) and 1.734-2(a); the
    1.734-2(b) unused-adjustment rule for retained property is a review note);
    (g) partner-level limits (basis for lower-tier losses, at-risk, passive) are reviewed entries;
    (h) CLOSED 2026-12-24: a coded_lines amount can be given as a special allocation ({amount,
    units, agreement_source_id, reviewed}), shared by the agreement's units among partners holding
    an interest (in that segment under interim closing); section 704(b) substantial economic effect
    is the reviewed attestation. Still refused: a special coded allocation in a varying-interest year
    under the proration method.
    Printing, the official-form PDF and screens are UI-LATER (checklist sections 14-15).
    *Closes when:* each is built from its 2025 text with hand-checked tests.

S-1. **Form 1120-S core (checklist 6.1, 6.2, 6.3, 6.5): what the core run left out.** Alex asked
    on 2026-12-17 to finish the core code, so these items are DONE for the core and these stay open:
    (a) page 1 line 13 interest isn't limited by Form 8990 yet; Schedule B question 10 makes a Yes
    an open item, and the partnership 8990 engine isn't joined to Form 1120-S;
    (b) page 1 lines 8-12 and 15-19 are entered amounts (no payroll, Form 8825 or depletion
    workpaper joined); Form 8825 income isn't joined to the $500,000 Form 1125-E receipts test, so
    a nonzero Schedule K line 2 gives an open item instead;
    (c) Form 4562 listed property and its Part V aren't representable, so IRS ATS scenario 5's own
    Form 4562 can't be fed through `sources` (its line 14 is entered);
    (d) Schedule B-1 (question 3 Yes), Form 8990 (question 10 Yes) and Form 8996 (question 15) are
    open items, not built;
    (e) Schedules L and M-1 are still required input when Schedule B question 11 is Yes;
    (f) header items A, B, C, E, G, H and J are identification entries with nothing to figure; they
    wait for the form output (UI-LATER) and aren't taken in `header` yet;
    (g) Schedules K-2 and K-3 themselves aren't built; when neither filing exception holds, the
    return lists that as an open item;
    (h) PTEP/AE&P distribution order (M-2 columns (b) and (c)) and the Regulations 1.1367-1(g)
    election stay refused.
    *Fix:* build each from its 2025 text with hand-checked tests; for (a), join
    `taxora/business_interest_8990*.py` to page 1 line 13 the way the Form 1120 track joined it.

S-12. **Partnership and S corporation work of 2026-12-24 (KNOWN_ISSUES S-1 and S-2 follow-up).**
    Done: S-1(a) Form 8990 joined to Form 1120-S page 1 line 13 (`taxora/form1120s_interest.py`);
    S-1(b) Form 8825 joined to the Form 1120-S return (line 23 = Schedule K line 2; lines 2, 21, 22a
    in total receipts); S-1(e) Schedules L and M-1 may be left out when Schedule B question 11 is
    Yes (`total_assets_end` gives item F); S-1(g) Schedules K-2/K-3 (Form 1120-S) Part II and Part
    III Section 3; S-1(h) Schedule M-2 columns (b) and (c) with the distribution order through PTEP
    and AE&P and the elections to distribute AE&P first and to forego PTEP; S-2(b) K-3 shares default
    to the allocation's fractions. Readings to review:
    (a) Form 8990 line 6 for an S corporation is final Schedule K line 18 less final page 1 line 22
    plus page 1 line 22 with all business interest (i8990: "generally ... Schedule K, line 18");
    line 11 defaults to page 1 lines 14 and 15, so a section 179 deduction or line 20 amortization
    must be entered on line 11 by hand;
    (b) a binding Form 8990 limit changes page 1 line 22, so the allocation workpaper's line 1 must
    be prepared with the limited interest (the return refuses a mismatch and names the amount);
    (c) the deemed dividend election (Regulations 1.1368-1(f)(3)), AE&P adjustments other than
    dividends and an AE&P deficit stay refused; dividends from AE&P (Schedule K line 17c) go on
    Form 1099-DIV, not on Schedule K-1;
    (d) section 1446 base period percentages follow Form 2220 Schedule A Part I (each year's months
    over its whole year, averaged), the IRS's own method for section 6655(e)(3);
    (e) Schedule K-2 Part X column (a) is checked against columns (b)-(g) (Example 18) and only
    flagged, not refused, when it differs; the rental real estate ECI election moves Section 1
    line 2 and Section 2 line 3 for that partner;
    (f) for a batched Form 8985, each batch totals its own Forms 8986; whether the summary Form 8985
    totals all batches isn't stated in the instructions;
    (g) Form 8978 line 17 interest runs to the payment date the caller gives; a section 6603
    deposit isn't figured;
    (g2) Form 8978 lines 6 and 7 (added 2026-12-24, `taxora/form8978_tax.py`): line 6 is figured
    from line 5 only for an individual's 2016-2025 calendar year (the centralized audit regime reaches no earlier year) (Tax Table, Tax Computation
    Worksheet or QDCGT worksheet; 2016-2023 from `prior_years.engine`) and a corporation's 21% rate for years ending on or after
    December 31, 2018; line 7 only from Form 6251 (2024 or 2025). Fiscal-year
    individuals, Form 6251 for 2016-2023, the Schedule D Tax Worksheet, Forms 8615, 8814 and 4972, trusts and Form 4626 stay
    reviewed amounts with their statement. *How to fix:* add those years' tax tables and rules
    to `year_rules` and `individual_regular_tax`;
    (g3) Form 8978 line 14 on the 2025 Form 1040 (`form1040_from_data(form8978=...)`): the Schedule 2
    line 17z worksheet counts every Part II line except 4, 7, 9, 11-13, 17k-17m and 17z as a chapter 1
    tax, as the worksheet's footnote lists them; line 8 can hold chapter 43 excise taxes (Form 5329
    Parts III-IX), which the preparer must take out by hand. A chapter 1 tax on line 17z is entered as
    `chapter1_on_line17z`. Penalties and interest (Form 8978 lines 16 and 18) are paid with the return,
    not entered on it. 2025 only;
    (h) Schedule K-2/K-3 Parts VII-XI (added later on 2026-12-24): Part VII Section 2 only (the
    Section 1 identification and election entries are carried as given); Part VIII K-3 shares split
    column (ii) only and carry columns (iii) and (iv) by unit; Part IX Worksheet A isn't built, so
    line 18 must be entered (Part IX Worksheet A and Part XIII were added later the same day);
    (i) Schedule D (Form 1120-S): Form 8949 detail is entered as box totals; the non-portfolio part
    of lines 7 and 15 is the preparer's entry and must be Schedule K line 10 code S (the 2025 i1120s
    line 7 caution says code ZZ, its code list says code S; code S is used);
    (j) Schedule M-3 (Forms 1065 and 1120-S): the tests that make the schedule required (total assets
    of $10 million or more, and the 1065's adjusted total assets, $35 million receipts and reportable
    entity partner tests) are the preparer's answer; the 1120-S return lists an open item at $10
    million of total assets without schedule_m3. The 1120-S schedule (Rev. December 2019) and its
    instructions were downloaded from irs-pdf (current revision) and pinned in source_registry; since
    2026-12-24 they are in data/irs-niche-2025-pdf-sha256.json with the other current-revision files
    the code pins (i1065s23--2025.pdf was already in the main manifest), so Alex's archive needs those
    PDFs fetched with scripts/fetch_pinned_references.py.
    (k) Form 8996 Part IV line 7 reads "Round up to two decimal places" on the printed form, taken as
    rounding up to the cent; the underpayment rate for each month is entered; lines 9, 12 and 14
    round half up to two places (Example 6). Form 8996 is joined to the Form 1120-S return
    (Schedule B question 15) and the Form 1065 return (question 25); its sources (f8996 Rev.
    12-2021, i8996 Rev. 12-2024) are in the niche manifest;
    (p) Form 1120-S line 23c takes look-back interest from Forms 8697 and 8866 (`line23c_joined` in
    the page 1 chain); it isn't a section 1366(f) tax, so Schedule M-2 still sees only lines 23a and
    23b, and an open item asks for the interest in Schedule M-2 line 5 as a nondeductible expense
    (a reading: i8697 says the interest is deductible only for corporations other than S
    corporations). Form 2220 line 1 likewise leaves it out (i8697, Estimated Tax Penalty);
    (l) Schedule K-3 Part XIII lines 1-5 sum the asset-by-asset shares the preparer allocates
    (section 704(c) and the partnership agreement aren't applied here); Part IX Worksheet A is
    accepted only for a foreign corporation partner, the one foreign kind the Part IX module has.
    (m) Form 4562 Part V listed property reaches the Form 1120-S sources (line 28 to line 21, line 29
    to line 7 inside the line 8 and line 12 limits, `form1120s_sources._listed_property` and
    `corporate_4562._part_one(listed=...)`); line 2 counts the business-use cost (column (d) x
    column (c)) of 2025 listed property used more than 50% in a qualified business use;
    (n) checklist 5.7's other modifications: built 2026-12-24 after Alex allowed www.ecfr.gov
    (301.6225-2 read through the eCFR versioner API, current as of 2025-12-01): (d)(5), (d)(7),
    (d)(8) and (d)(9) as exclusions under (b)(2), and closing-agreement and treaty rates under
    (b)(3) at the approved rate. The regulation has no worked example for these, so the tests are
    synthetic; (d)(10) other modifications stay refused, and (d)(6) regrouping is entered as the
    grouping itself.
    (o) Form 2220 for an S corporation (`taxora/form2220.py`, optional s_corporation): with no 2024
    return, line 4 takes the 2024 excess net passive income tax as zero (the instructions name only
    the short-year case); Schedule A (adjusted seasonal and annualized) stays refused for S
    corporations. In the Form 1120-S return, line 25 must equal the Form 2220 penalty and line 1 is
    page 1 lines 23a and 23b plus the Form 4255 recapture on line 23c (look-back interest on line 23c is left out, item p); the recapture also counts in line 4, as i2220 says.
    Lines 24c (Form 4136) and 24d (Form 3800 Part III column (h)) are tied the same way;
    (s) Schedule K-2/K-3 (Form 1065) Part I boxes (`k2k3.part_i`) and Parts XI and XII
    (`k3_parts_11_12_13`) are now joined to the Form 1065 return as `k2.part1`, `part11` and
    `part12`; Part XII line 6 adds lines 5a-5g column (c). Form 8865's Schedules K-2/K-3 Parts
    II-VIII reuse the same modules (`form8865_schedules.k2_parts`; its Part VIII is the 1065 Part IX).
    (q) Schedule K-2 (Form 1120-S) Parts III Sections 1-2, IV, V, VI and VII use the Form 1065 modules
    (`k2.part3_factors`, `part4`, `part5`, `part6`, `part7`), since the 2025 printed forms have the
    same lines and columns under other part numbers (compared 2026-12-24); Part III Section 2 line 2
    is reserved on the 1120-S form and must be zero; Part VI is Section 2 (amounts) only, as for
    the 1065. Part I check boxes for the 1120-S (`k2k3.part_i_1120s`, `k2.part1`): box 12 is reserved
    on K-2 and is Form 8865 information on K-3; box 7 checked on K-2 must be checked on K-3 (the
    instructions' own sentence); box 11 names no attachment, so only the review is required.
    (r) Schedule B-1 (Form 1120-S) (Rev. 12-2020, pinned as f1120ssb) is filled from the shareholders'
    K-1 items F2 and F3 when Schedule B question 3 is Yes (`taxora/form1120s_schedule_b1.py`); a
    grantor trust or QSST with an EIN-shaped column (d) number is refused (the instructions call for
    the individual's SSN). f1120ssb.pdf is in the niche manifest.
    Still open from S-1: (f) header items A, B, C, E, G, H and J (UI-LATER).
    (t) Form 4255 (Rev. December 2025), `taxora/form4255.py`: Part II Sections B-D per property and
    lines 18-20, and Part III, checked against i4255 Examples 1-4. Not built: Worksheets 1 and 2
    (lines 8 and 13 are entered), Worksheet 3, Part I other than column (h), excessive payments and
    PWA penalties (so nothing reaches Form 1065 line 27 yet). Part II line 20 joins Form 1120-S line 23c (`form_4255`, only for credits allowed before the S election, i1120s line 23c) and Form 2220. The basis increase is
    left out because the instructions disagree: "Basis Adjustment on Recapture" says energy property
    basis goes up by 50% of the recapture and carryforward reduction, but Example 1 (an energy credit)
    raises basis by the full $60,000 ($21,600 + $38,400). A reviewer should say which governs.
    (u) Form 8916-A (Rev. November 2019), `taxora/form8916a.py`: Parts I-III with their totals, tied to
    Schedule M-3 Part II lines 11 and 15 and the interest expense line (Part III line 27 for Form 1065,
    line 26 for Form 1120-S; the 1120-S instructions' heading says line 26 and their sentence says line
    27, the 1065 number). Joined to both returns as `form_8916a`; with Parts II and III and total assets
    of $50 million or more and no Form 8916-A, an open item asks for it. IRS ATS 1120-S scenario 7's
    Parts II and III check; its Part I lines add to -1,859,214,992 but it prints -1,859,214,922 on line 8
    and -1,860,100,750 on Schedule M-3 line 15, so Part I isn't checked against it.
    (v) Tax year 2024 for Forms 1065 and 1120-S (status 2026-12-24): every return input built for 2025 was
    compared with its 2024 form and instructions, and all are open for 2024 except the Form 1065 header
    print (a print item). Where the 2024 text differs, the 2024 version follows it:
    - Schedules K-2/K-3 (Form 1065): Part IV line 3, Part X lines 15, 16 and 19 and Part III Section 5
      column (b) take no 2024 amounts (`_k2_2024_lines`); the 2024 domestic filing exception uses the 2024
      partner kinds and K-3 due date. Form 1120-S: no small S corporation exception in 2024, and a late
      requester gets Schedule K-3 by the later of the filing date and 1 month.
    - Same revision or same lines in 2024: Schedule M-3 (both), Forms 8916-A and 8996, Schedule D (Form
      8949 boxes A-F only), the self-employment worksheet, the AAR line 26, the AMT asset list, Form 3800
      Part III (2025 adds item B), Form 1065 line 27 and Form 4562 Part VI amortization.
    - Earlier revisions: Form 8825 Rev. November 2018 (`form8825._calculate_2018`), Forms 8697 and 8866
      Rev. November 2018, Form 4255 Part II Rev. December 2024 (`part_iii` stays 2025-only), Form 8804 Rev.
      November 2022 (refund on line 14), Form 8990 Rev. December 2022 (line 11 reserved; $30 million test).
    - Annual forms with 2024 figures: Form 4562 (2024 section 179 limits, 60% allowance; Part V with the
      Rev. Proc. 2024-13 limits), Form 2220 and Schedule A (Form 8804) (8% over 366 days for 2024
      quarters, 7% from 2025), and Form 4136 by its own module (`taxora/form4136_2024.py`; line 10d SAF
      mixtures and printing not built).
    - Page 1 supporting inputs (opened the same day): Form 1065 lines 4 and 7 statements (same i1065 text;
      line 4 rental real estate goes on Form 8825 line 20a for 2024), Schedule F, Form 4797 (both returns;
      the 2024 form has the 2025 lines), Form 7205 (2024 worksheet: add 0.57, $1.13; x 11, add 2.83, $5.65,
      from the Rev. December 2024 instructions, which replace the Rev. December 2023 pin for 2024) and
      Schedule D (Form 1120-S) Part III built-in gains tax (same lines 16-23).
    - Partnership allocations: varying interests (proration and interim closing), extraordinary items,
      special allocations, section 704(c) properties and property distributions (sections 704 and 706,
      Treas. Regs. 1.704-1, 1.704-3, 1.706-4; the date checks follow the workpaper's tax_year), and the
      Section 199A statement (the 2024 i1065 code Z text is the same).
    - Standalone partnership workpapers: section 743(b) (with its recovery and K-1 reporting), 734(b), 737,
      the distribution workpaper with Form 7217 (December 2024, its first revision) and section 732(d), and
      the section 1446 ECTI and Form 8804-C workpapers (Treas. Regs. 1.1446-2, -3, -6). The 2024 Partner's
      Instructions for Schedule K-1 use the same box 11 F, 13 V and 20 U codes; 2024 recovery bonus is 60%.
    (w) Form 2553 (`taxora/form2553.py`): the filing deadline (2 months and 15 days, as the
    instructions count it), the late-election window (3 years and 75 days), who must consent (item E),
    the natural business year 25-percent test and the ownership tax year (Rev. Proc. 2006-46, sections
    5.07 and 5.08). Not built: moving a deadline that falls on a weekend or holiday (section 7503), the
    QSST election deadline (Regulations 1.1361-1(j)(6)), the annual business cycle and seasonal tests,
    and Form 8716 itself. Form 8752 (Rev. December 2025, `taxora/form8752.py`) figures the section 7519
    required payment or refund (lines 1-12a, line 3 rounded to a tenth of a percent and the short-year ratio
    to 3 places, the least precision the instructions allow) and the Form 8716 filing deadline; line 1's net
    income is entered (the instructions tie it to the 2024 Analysis line 1 or Schedule K line 18).

S-2. **Partnership niche items (checklist 5.4, 5.6, 5.7): stopped partway on 2026-12-17.** Alex
    asked to merge the personal work and do the niche items, then asked to save everything and stop.
    Built and pushed: Schedule K-2/K-3 Part II (foreign tax credit limitation, lines 1-55 by line,
    country and column, with lines 24, 54 and 55) in `taxora/k2_part2.py`, and Part III Section 4
    (foreign taxes) in `taxora/k2_part3_taxes.py`, each with every partner's Schedule K-3 share,
    joined to the Form 1065 return as the optional `k2` input (2025 i1065s23 Examples 9, 10 and 12
    reproduced). Still open, so 5.4 stays PARTIAL:
    (a) K-2/K-3 Part III Sections 1-3 and 5 are now built (see S-3 and S-4; checked 2026-12-22) and
    Parts IV-XIII aren't built;
    (b) Schedule K-3 Part II takes the partners' shares from `k2.shares` (plus per-line special
    allocations); it isn't tied to the allocation engine's own fractions yet;
    (c) the Schedule K-2/K-3 printed output waits for the UI work.
    5.6 (adjusted seasonal method, extraordinary items and addition to tax for Form 8813, Form 8805
    December 2026 captions) and 5.7 (Form 8985 batching, pass-through partner payment, Form 8980,
    the partner's additional reporting year tax and interest, penalties) weren't started.
    *Fix:* resume from the checklist entries for 5.4, 5.6 and 5.7 when Alex says to.

## Form 1040 personal-return track (entries P1 onward, kept apart so parallel tracks merge cleanly)

P1. **EIC eligibility: the tests are built; a few facts stay entered.** `taxora/schedule_eic_2025.py`
    (16 tests) applies i1040gi 2025 Steps 1, 3 and 4 and the Definitions and Special Rules: the
    qualifying-child relationship, age, joint-return, residency (with the born/died/placed
    exception) and married-child tests, the qualifying-child-of-more-than-one-person tie-breakers,
    the separated-spouse rule, and the no-child age 25-64, main-home and dependent tests. It feeds
    `eic_2025.earned_income_credit` through `eic_with_schedule`. Still entered: the facts themselves
    (days lived together, SSN validity, whether someone else could claim the child or the filer),
    and Form 8862. A qualifying child without a valid SSN now gives the self-only EIC through the
    no-child tests (Pub 596 2025 Rule 2; built 2026-12-24, 2 tests); it is still refused for a
    married filer (MFS or married HOH), because Pub 596 doesn't say whether such a child carries
    the separated-spouse rule. Still open: Worksheet B line 4b's "SE tax not paid" reduction and the combat pay election; the
    child age cut-offs use the day-before-birthday convention (see P4 g). Line 27a now comes from
    `eic_with_schedule` in `taxora/form1040_from_data.py` (2026-12-17). From 2026-12-24 a 2025 return
    figures earned income by the i1040 Step 5 worksheet (line 1z less excluded Medicaid waiver payments,
    plus elected combat pay) when there is no self-employment, and investment income by Step 2 (lines
    2a + 2b + 3b + 7a) once the filer confirms no Pub. 596 Worksheet 1 case (2 tests), and Worksheet B
    earned income from the Schedule SE result (worksheet "B", 1 test); clergy and church employees
    (whose Step 5 line 1 changes) still enter earned income. *How to fix:* add the Pub 596 no-SSN rule and
    figure Step 5 earned income from line 1z, Schedule SE and the exclusions.

P2. **Capital gain leaf forms: Forms 6252 and 4797 now feed Schedule D.** `taxora/form6252.py`
    (Parts I-III from the 2025 form and its own instructions, line 19 to four places) and
    `taxora/capital_leaves_1040.py` route Form 6252 line 26/37 to Form 4797 line 4 or 10 or to
    Schedule D line 4 or 11, line 25 to Form 4797 line 15, Form 4797 line 9 to Schedule D line 11
    and line 18b to Schedule 1 line 4 (6 tests). Form 4797 gained its line 4 input. Forms 8824 and
    4684 Section B are routed through `capital_leaves` (built by another track), and from 2026-12-24
    Form 6781 (`capital.form6781`: lines 8, 11a, 13a to Schedule D line 4; 9, 11b, 13b to line 11)
    and Form 2439 (`capital.form2439`: box 1a to line 11, 1b and 1d to the 1250 and 28% worksheets,
    box 2 to Schedule 3 line 13a; box 1c refused) are added in `form1040_from_data` (2 tests).
    Still entered: a capital Form 8824 gain, Schedule K-1 and Form 1099-DIV amounts; the unrecaptured
    section 1250 part of a Form 6252 gain (worksheet line 4); recapture on Form 6252 lines 12, 25
    and 36 (from Form 4797 Part III). Form 8949 column (f) codes are checked only for the column (g)
    rule, not against the full 2025 code list. *How to fix:* build Forms 4684, 6781 and 8824 and the
    i8949 code table check; split the Form 6252 section 1250 gain per the Schedule D instructions.

P3. **Schedule 1, Schedule SE and Form 8582: what the core run left out.**
    (a) Schedule 1 Part I and Part II amounts from other forms (Schedules C, E and F, Forms 2555,
    6198 and the like) are reviewed entries. Form 8889 (HSA) is now built (`taxora/form8889.py`,
    13 tests; its line 13, 16, 17b, 20 and 21 amounts are returned for Schedule 1 lines 13 and 8f and
    Schedule 2 lines 17c and 17d) and Form 4797 line 18b comes from `capital_leaves_1040`; both are
    wired into Schedules 1 and 2 by `taxora/form1040_from_data.py` (2026-12-17).
    (b) Refused, with the reason given: IRA cases that send you to Pub 590-A for Forms 8815 or 8839
    (including joint earned income below the spousal minimums); student loan interest for MFS, a
    dependent, or Puerto Rico and American Samoa exclusions. Built 2026-12-24: Form 7206 for 2025
    (`form7206_2025`, the 2025 long-term care limits, 1 test) through `se_health['form7206']`, and the
    Form 2555 add-backs in the IRA (Pub. 590-A Worksheet 1-1) and student loan (Pub. 970 Worksheet
    4-1) worksheets.
    (c) Form 8582 prior-year CRD from rental real estate is now allocated in Parts VI-VIII
    (`allocate_8582`, an activity's `prior_crd`: the Line 9 Worksheet, a second Part VI for the CRD,
    separate "CRD" lines in Parts VII and VIII; 2 tests, 2026-12-24). Still refused: CRD of a Part V
    activity and CRD on an activity with Part IX forms.
    (d) Form 8582 Part IX puts the last-cent remainder on the last form with a loss. The 2025
    instructions give no rounding rule; this is my reading.
    (e) Done 2026-12-17: `taxora/form1040_from_data.py` builds Form 1040 from entered data
    (Forms 6252/4797, Schedule D, Form 8889, Schedule 1, Form 8995 or 8995-A, line 16 by the right
    worksheet, Form 6251 with Part III, Schedule 2, Form 8863, EIC, Schedule 8812, Schedule 3) and
    checks every step against `form1040_chain.chain` (12 tests, three hand-checked returns). The older
    `form1040_return.py` reviewed settlement route is left as it was and still takes the
    hand-entered workpaper figures; the new path keeps hand entry for lines 13a, 16, 19, 27a, 28 and
    29 as overrides that are reported next to the figured amount. Wired 2026-12-24: Form 8814
    (`child_income`: line 9 to lines 3a/3b, line 10 to Schedule D line 13 or line 7a, line 12 to
    Schedule 1 line 8z, line 15 to line 16), Form 8615 (`kiddie_tax`: the ordinary-tax route and, from 2026-12-24, the Qualified Dividends and Capital Gain Tax Worksheet route with Line 5 Worksheets #1 and #3, 3 tests; and an itemizing child, line 2 and Line 5 Worksheet #2, 2 tests; line 1 from the return: AGI with no earned income, the Child's Unearned Income Worksheet or the Alternate Worksheet with Form 2555, a Schedule C or F loss or an NOL deduction, 2 tests, with earned income read as line 1z plus Schedule 1 lines 3 and 6 unless `earned_income` is entered for the 30% allowance; the Schedule D Tax Worksheet and Schedule J routes stay refused) and Form 4972
    (`lump_sum`, line 30 to line 16) and the Form 4952 line 4g election (`form4952`, line 16 through
    the Schedule D Tax Worksheet; refused with capital gain distributions but no Schedule D);
    4 tests. Schedule J is wired too (`farm_averaging`, 2026-12-24, 2 tests: its line 23 replaces the line 16 tax; refused with the Schedule D Tax Worksheet, a Form 4952 election or Form 8615, whose Schedule J routes aren't built). Form 2555 is built and wired too (`taxora/form2555_2025.py`, 8 tests, and `foreign_earned`, 1 test, 2026-12-24): Parts IV and VI-IX with the line 29b and line 49 worksheets, Schedule 1 lines 8d and 24j, and the Foreign Earned Income Tax Worksheet on line 16. Entered: qualification facts, qualifying days, the Notice 2025-16 limit for a listed place, line 34 and line 44. Settled by the 2025 instructions and built with it: Schedule 8812 line 2b with no additional child tax credit and no Credit Limit Worksheet B; no EIC; Form 6251 line 7 by the i6251 Foreign Earned Income Tax Worksheet (Part III on its line 3, lines 20 and 27 from the regular worksheet); the capital gain excess modifications on the Qualified Dividends and Capital Gain Tax Worksheet (1-2) and the Schedule D Tax Worksheet (1-3, with Form 4952 elections); and the Form 2555 lines 45 and 50 add-backs in the Form 8863 MAGI (Pub. 970 Worksheet 2-1), the IRA deduction (Pub. 590-A Worksheet 1-1) and the student loan interest deduction (Pub. 970 Worksheet 4-1), 7 more tests. Still refused with it, because the instructions route them through worksheets not built here: a capital gain excess with unrecaptured section 1250 gain (modification 4 goes through that worksheet's lines 14-17, whose inputs Taxora takes as one figure), an AMT capital gain excess (its Part III modifications), Form 8615 and Schedule J. The IRA worksheet's compensation (line 8) is entered and leaves out excluded foreign earned income (Pub. 590-A). The NOL deduction is wired too (`nol`, 2026-12-24, 2 tests: Schedule 1 line 8a by `individual_nol_2025` on AGI before the NOL; refused with itemized deductions, the QBI deduction and the IRA and student loan worksheets). Not wired, refused: the AMT Form 1116 foreign tax credit, Schedule SE (enter
    Schedule 1 line 15 and Schedule 2 line 4), and QBI trade amounts (entered as Form 8995 line 1c).
    *How to fix:* give the allocation module a CRD input and spread it by the Part VII ratios;
    point `form1040_return.build` at `form1040_from_data` once the settlement route is retired.

P4. **Personal core finished on 2026-12-17: what it still leaves to review.**
    (a) Form 6251: line 8 (AMT foreign tax credit) is built only for a credit claimed without Form 1116 (`amt['ftc_without_form1116']`, 2026-12-24, 2 tests: line 8 is Schedule 3 line 1, at most $300/$600 of foreign taxes); the AMT Form 1116 route is not built and stays refused; Form 2555 filers use the
    i6251 Foreign Earned Income Tax Worksheet (2026-12-24); lines 2c-2t and 3 are entered differences, not figured from their own worksheets.
    (b) Schedule 8812 (`taxora/schedule8812_limits.py`): built 2026-12-24 (5 tests) from the 2025
    instructions and form: MAGI lines 2a (excluded Puerto Rico income), 2b (Form 2555) and 2c (Form 4563
    line 15); Part II-B for a bona fide resident of Puerto Rico with fewer than three children (form line
    20 "No" branch and Credit Limit Worksheet B line 6); and the Additional Medicare Tax and RRTA Tax
    Worksheet for line 21 and Worksheet B line 7 (`child_credits['amt_rrta_worksheet']`). Entered: the
    resident status, the excluded income, Form 4563 line 15 and the worksheet's lines (Form 8959 and CT-2
    amounts), since Form 4563 and Form 8959 are not wired into this chain.
    Credit Limit Worksheet A line 5 is floored at zero (my reading). Lines 1-27 are now figured by
    `schedule8812` with the worksheets and the dependent counts (`dependent_counts`, filer valid-SSN
    rule from the 2025 instructions), and `form1040_from_data` uses them. The older
    `individual_credits.calculate` (reviewed route) still takes Worksheet A line 2 as one total and
    refuses Worksheet B; it can be retired with that route.
    (c) Form 8863: adjusted qualified education expenses (lines 27 and 31) and the Part III
    eligibility answers are entered; MAGI other than Form 1040 line 11b is refused except Form 2555 lines 45 and 50 (Pub. 970 Worksheets 2-1 and 3-1, wired 2026-12-24); MFS
    is refused as the instructions require.
    (d) Form 8995-A: PTP SSTB income (Schedule A Part II) and aggregation (Schedule B) are refused;
    Schedule C puts the last-cent remainder of a netted loss on the last positive trade (my
    reading; the instructions give no rounding rule).
    (e) Form 8889: married filers 55 or older with both self-only and family months are refused
    (the $1,000 split is unclear in the 2025 instructions: the line 3 note moves the $1,000 to line 7,
    but the line 7 worksheet counts only family-coverage months). The line 6 Steps 1-4 refigure for
    spouses not family-covered every month is built (2026-12-24, 1 test), with Step 4's "other
    contribution limits" entered, since neither i8889 nor Pub. 969 gives an example of it. Part III lines 18 and 19 (testing-period failures from
    earlier years) are entered. A dependent gets no line 13 deduction and the whole line 2 shows as
    excess; confirm against Pub 969.
    (f) Form 6252: line 19 uses exactly four decimals (the form says "at least 4").
    (g) Schedule EIC: "under age 19 (24) at the end of 2025" is read with the day-before-birthday
    convention the instructions use for age 25 ("before January 2, 2001"), so a child born
    January 1, 2007 is not under 19. Confirm against Pub 596 (2025).
    *How to fix:* each item names its source; build or confirm in that order when the niche work
    starts.

P5. **Schedules H, J and R (Form 1040), started 2026-12-24.** Schedule R (credit for the elderly
    or the disabled) is built in `taxora/schedule_r_2025.py` (5 tests, the i1040sr 2025 Examples 1
    and 2) and feeds Schedule 3 line 6d through `form1040_from_data(elderly_disabled=...)`. The
    Part I box, the Part II physician's statement and the taxable disability income are entered
    facts. The i1040sr examples round line 20 to whole dollars; Taxora keeps cents. Fixed with it:
    `form1040_from_data` passed the itemized Schedule A line 7 add-back to Form 6251 in cents
    where dollars were expected, so an itemizing return showed a false AMT (regression test
    added). Schedule H (household employment taxes) is built in `taxora/schedule_h_2025.py`
    (7 tests: wage bases, Section A, Section B with a credit reduction state and with late
    contributions) and feeds Schedule 2 line 9 through `form1040_from_data(household=...)`.
    Entered, not figured: which employees are exempt from social security, Medicare or FUTA
    (Pub. 926 family and under-18 rules), the quarterly $1,000 test across 2024 and 2025, state
    experience rates and contributions, late contributions and each credit reduction state's
    FUTA wages. Not covered: fiscal year filers, Puerto Rico employers, Part IV, and Schedule H
    on Forms 1040-NR, 1040-SS and 1041. Schedule J (farm income averaging) is built in
    `taxora/schedule_j_2025.py` (4 tests): lines 1-23 with the 2022-2024 Tax Rate Schedules and
    each base year's Qualified Dividends and Capital Gain Tax Worksheet printed in i1040sj 2025.
    Refused: capital gain in the elected farm income (lines 2b and 2c and their allocation),
    Form
    2555 (base years with taxable income of zero or less now take the 2022-2024 Taxable Income Worksheets, 2026-12-24, 1 test from the i1040sj example; a worksheet line 4 above line 1 is refused because the instructions don't say how to enter it), and base years that needed the Schedule D Tax Worksheet. Line 6 is rounded to cents (no
    rule given). Not wired into `form1040_from_data`: Form 6251 has its own rules for Schedule J
    filers that aren't built, so pass Schedule J line 23 as the line 16 override for now.
    The 2026 Estimated Tax Worksheet (Form 1040-ES lines 1-15) is built in
    `taxora/estimated_tax_2026.py` (5 tests) with the 2026 Tax Rate Schedules printed in the 2026
    package and the line 12b 110% rule. Its inputs are estimates or come from other worksheets
    (self-employment tax, AMT, credits) and are entered. Refused: qualified dividends, net
    capital gain or foreign earned income (Pub. 505 worksheet). Form 1045 lines 10-32 built
    2026-12-24 (`taxora/form1045_2025.py`, 4 tests): carryback years 2022-2024; line 16 "after"
    figured on ordinary rates (Tax Table rebuilt from each year's rate schedule, which matches every
    2024 table row) or entered with its method; line 10 and the other refigured lines are entered
    from Form 172 and each year's worksheets. For an estate or trust, `form172_part2` ties each
    year's added line 10 to what Form 172 Part II absorbs there (1 more test).
    Dual-status returns (Pub. 519 2025 chapter 6), 2026-12-24: the deductions workpaper takes
    `dual_status_alien` (Form 1040 line 12c: standard deduction zero; joint and head of household
    refused); `form1040_from_data(dual_status=True)` refuses the standard deduction, a joint or
    head-of-household return, the EIC, education credits and Schedule R; `form1040nr_return.tax_lines
    (dual_status=True)` refuses the India student standard deduction. Not built: where the
    nonresident period's 30% tax goes on a Form 1040 dual-status return (no 2025 text found that
    places it), so that statement's tax isn't added; the 1040-NR side already takes Schedule NEC.

## Estate and gift track (2026-12-17)
E-1. **Form 709 Schedule A Part 4 (gifts to non-spouse donees) is built** in `taxora/form709_schedule_a_part4.py` (lines 1-3, 8-11; 7 tests), feeding Part II (`taxora/form709_tax.py`). Verified against f709--2025 and i709--2025 (annual exclusion $19,000; credit 5,541,800; exclusion 13,990,000; Table for Computing Gift Tax matches the printed table). Open: marital deduction (lines 4-6, unlimited spouse rules), charitable deduction (line 7), split gifts, QTIP, GST tax (Schedule D; line 10 must be 0), Schedule B prior periods, Schedule C/D, and the printed form.
E-2. **Form 706 is partly built and not yet connected.** Built: Part 2 tax lines 1-12 (`form706_tax.py`), Schedules J, K, L, O totals (`form706_schedules.py`), Part V items 11-24 and Part VI DSUE (`form706_part5_part6.py`). Not built: Part 3 gross estate (Schedules A-I), Schedule M (marital), Schedules P, Q, R, U, the Part 2 credit lines beyond line 12, the state death tax credit and GST tax (Schedule T), and any return assembly. Rate table and exclusion amounts were checked against the 2025 Table A.
F990-1. **Form 990 core tie-outs are built** in `taxora/form990_core.py` (11 tests): Part I lines 8-22 (line 12 and 18 must tie to Part VIII and IX), Part X balance sheet in both columns (10c, 16 = 33, 26, 32 on the ASC 958 or other path), Part XI lines 1-10 (10 must tie to Part X line 32 column B). Verified against f990--2025 line structure. Open: Parts II (signature), III (program service narrative), IV (checklist of required schedules, about 40 questions), V, VI (governance, about 30 questions), VII (officer and employee compensation), VIII and IX detail (revenue and functional expense lines are entered as totals), XII (financial statements), and all Schedules A through R that Part IV requires.
S-3. **K-2/K-3 Part III Sections 2 and 3 arithmetic is built** in `taxora/k2k3_part3_factors.py` (8 tests), verified against f1065sk3--2025: Section 2 line 6a = 1 + 2 - (3+4+5), with 6b-6d not above 6a, and column totals; Section 3 category entries with totals. Status check 2026-12-22: Section 1 (SIC-coded gross receipts and R&E, line 2 tied to Part II line 32) and Section 5 (743(b)) are also built in `taxora/k2k3_part3_sections_1_5.py` (S-4), and `taxora/k2_part3_factors.py` splits Sections 1, 2, 3 and 5 to each partner's Schedule K-3 (`tests/test_k2_part3_factors.py`, hand-checked, with refusals). Sections 1-3 and 5 are therefore complete for the arithmetic in the pinned 2025 Schedule K-2 and K-3. Not built, and not part of the partnership's Part III: SIC classification of receipts and R&E (a partner-side Form 1118 Schedule H input) and the partner's Schedule H allocation. Still open: Parts IV-XIII (Section 250 FDII, distributions from foreign corporations, 951/951A inclusions, PFIC, and the rest of Schedule K-3).
F990-2. **Form 990 Part IV checklist is built** in `taxora/form990_part4.py` (12 tests), verified against f990--2025 Part IV lines 1-38: schedule requirements from explicit answers, with lines 9, 11a-11e, 15-19, 21, 22 and 26 derived from Part VIII, IX and X amounts using the printed thresholds, sub-questions (20b, 24b-d, 35b) asked only when the parent is Yes, and Schedule O always listed. Open: the Schedule B test (line 2) is an answer, Parts V-VII, XII, and the schedules themselves.
F990-3. **Form 990 Part VII compensation is built** in `taxora/form990_part7.py` (12 tests), verified against f990--2025 Part VII: Section A subtotals 1b-1d, line 2 count, line 3 (former person listed), line 4 (D+E+F above $150,000), line 5 and the Part IV line 23 result; listing thresholds ($100,000 for current highest compensated and former officers, key employees and highest compensated; $10,000 for former directors and trustees; at most five highest compensated employees and five contractors); Section B contractors above $100,000. Open: the key employee and officer definitions, listing order, hours, Schedule J.
F990-4. **Form 990 Parts V and VI are built** in `taxora/form990_part5_part6.py` (14 tests), verified against f990--2025: required answers and printed sub-question dependencies, the derived Part V line 3a (unrelated business gross income of $1,000 or more), 1b not above 1a, Part I lines 3-5 values, and the Schedule O explanations triggered (Yes on Part VI lines 2-7b, No on 8a, 8b, 10b, Part V 3b and 14b, plus lines 11b and 19). Open: the organization-type-specific Part V lines 8-13 and 17, and Part VI line 18 and 20 content beyond presence checks.
F990-5. **Form 990 Part VIII is built** (`taxora/form990_part8.py`): net lines 6c/6d, 7c/7d, 8c, 9c, 10c, totals 1h/2g/11e/12 per column (A)-(D), Part I lines 8-11 derivation and line 7a (column C). Column (B)-(D) classification (related, unrelated, 512-514) is entered, not decided. Business codes and the line 8a memo are not built.
F990-6. **Form 990 Part IX is built** (`taxora/form990_part9.py`): line 25 per column, (A)=(B)+(C)+(D) tie for 501(c)(3)/(4), Part I lines 13-17 and 16b, Schedule O flags for lines 11g/24e over 10%. Part IV link checks and the line 26 joint-cost allocation are not built.
E-3. **Form 706 gross estate Schedules A-I totals are built** (`taxora/form706_gross_estate.py`, 5 tests): line 4 totals into Part V items 1-9 (Schedule E Part I at 50%, rounded half-up to the cent; Schedule G line 4 gift tax within 3 years), with the all-or-nothing alternate valuation columns. Not built: the section 2032(c) alternate-valuation eligibility test, Schedule A-1 special-use value, item-level description validation, Part V item 10.
E-4. **Form 706 Schedule M is built** (`taxora/form706_schedule_m.py`, 5 tests): lines 5-14 into Part V item 21. A non-citizen spouse is refused (QDOT, section 2056A, not built); terminable-interest tests are not built.
E-5. **Form 706 Part II lines 13-23a are built** (`taxora/form706_part2_credits.py`, 5 tests): total credits (17), net estate tax (18), total transfer taxes (20), tax due (22) and overpayment (23a). Lines 13 (Schedule P), 14 (Schedule Q), 19 (Schedule R) are entered because their schedules aren't built. Note: `estate_tax` returns line 12 with 4 decimals; the new module rounds to cents.
E-6. **Form 706 Schedule Q (credit for tax on prior transfers) is built** (`taxora/form706_schedule_q.py`, 4 tests): worksheet lines 1-35, Schedule Q Part II lines 1-6 into Part II line 14, percent allowed by dates of death. Refused: the section 2013(f) adjustment, negative reduced estate or net tax (instructions silent). Worksheet line 21 and the transferor's Form 706 tax lines are entered.
E-7. **Form 706 Schedule U (qualified conservation easement exclusion) is built** (`taxora/form706_schedule_u.py`, 5 tests): lines 4-20 into Part V item 12, $500,000 limit, line 12 rounded up to the next hundredth. Not built: the date-of-contribution worksheet and the recapture rules.
E-8. **Form 706 Schedule R (GST tax) is built** (`taxora/form706_schedule_r.py`, 4 tests): Part I lines 1-11, Part II (tax-inclusive, / 3.5) and Part III (40%), Part II line 11 into Form 706 Part II line 19. Not built: skip-person and trust classification, Schedule R-1, the inclusion ratio.
E-9. **Form 709 Schedule A Part 4 marital and charitable deductions are built** (`taxora/form709_schedule_a_deductions.py`, 5 tests): lines 1-11 for non-spouse, U.S. citizen spouse (nonterminable, QTIP, life estate with power of appointment) and charitable donees. Refused: noncitizen spouse, other terminable interests, mixed kinds per donee, split gifts, GST tax. Open: Schedule B/C/D, the line 12 annuity election, the special QTIP column.
E-10. **Form 709 Schedules B and C are built** (`taxora/form709_schedules_b_c.py`, 5 tests): Schedule B lines 1-3 into Part II line 2; Schedule C lines 1-5 into Part II line 7. Prior-period recalculation, the restored exclusion amount and the DSUE application order are entered. Open: Schedule D (GST), the line 12 annuity election.
E-11. **Form 709 Schedule D (GST tax) is built** (`taxora/form709_schedule_d.py`, 5 tests): Part 1 column (e), Part 2 lines 1-8, Part 3 columns (d)-(g) to three decimals (column d rounded half-up, an assumption: the form says only to carry three decimals), totals into Schedule A Part 4 line 10 and Part II line 16. Not built: ETIP rules, the Part 3 automatic allocation computation, the election-out statement.
E-12. **Form 706-GS(T) (Generation-Skipping Transfer Tax Return for Terminations), one Schedule A, is built** (`taxora/form706_gs_t.py`, 17 tests in `tests/test_form706_gs_t.py`): Part I line 8/10, Part II lines 12-16 (line 15 percentage, cent rounding half-up), Part III lines 18-21, Part IV lines 22-28 (inclusion ratio entered to three decimals; line 26 = 40% after 2012, `i706gst--2025` Line 26 table), and Part III lines 6a1, 7, 8, 9, 10a. Sources: `f706gst--2025.pdf` (sha256 02e2692b..., fetched from irs.gov/pub/irs-prior and hash-matched) and `i706gst--2025.pdf` (sha256 a1082c20...). Hand-checked: 1,500,000 less 20,000 at inclusion ratio 0.250 gives 148,000.00. Refused: every Yes answer in Part I lines 1-3 and 6 and Part II lines 3-5, more than one Schedule A, terminations before 2013, and an inclusion ratio not stated to three decimals. Open: the section 2632 inclusion-ratio computation (Part V line 29 is entered by the reviewer, not derived), multiple schedules and their line 9/13/19 totals, the Form 706-GS(T) Part I skip-person and trust Part IV narrative lines 11-13, the 706-GS(D) and 706-GS(D-1) distribution returns (not started), the PDF print map, and a return assembly that ties Schedule A to Part III line 7 across several schedules.
E-13. **Form 706-GS(D-1)** (`taxora/form706_gs_d1.py`): columns (d), (f) and Part III attachments built. Not built (refused): refigured fraction after additions, charitable lead annuity trusts, ETIP, the pre-1985-trust allocation fraction, non-2025 distributions, printing.
E-14. **Form 706-GS(D)** (`taxora/form706_gs_d.py`): lines 3-10a built. Line 4 proration is over Part III (ratio above zero) distributions only; rounded to cents unless whole_dollars. Not built: Part I identification, bank fields, printing, non-2025 distributions.
E-15. **Form 1041-QFT** (`taxora/form1041qft.py`): Part II built. Schedule D (Form 1041) tax and Form 8960 NIIT are reviewed entries; additional line 16 taxes and printing not built.
E-16. **Form 1041-N** (`taxora/form1041n.py`): page 1, Schedule D, carryover worksheet and Schedule K tiers built. Not built: Schedule D transaction rows, the 1250 and 28% worksheets (their sum is entered), Part III, printing. The instructions give no rule for sharing a tier among several beneficiaries, so a reviewed split is required there; the ANC's earnings and profits and prior undistributed tier I are reviewed inputs.
E-17. **Form 1041-T** (`taxora/form1041t.py`): allocation lines 1-4 built and fed into `form1041_return` (`q["form1041t"]`: Schedule G line 11, Schedule B line 10, K-1 other amounts and box 13A; a decedent's estate only in its final year). Not built: the 65-day filing deadline check in the return, printing.
E-18. **Form 8804 2025 pins** (2026-12-22): f8804--2025.pdf and f8804sa--2025.pdf are now served at irs-prior and pinned; this closes the draft-caption caveat for Form 8804 Part III. Still missing: i8804--2025, f8813--2025, f8805--2025 (all 404 at irs-prior on 2026-12-22), so the 1446 rules taken from the 12/2026 instructions stay unconfirmed for 2025. Update 2026-12-24: the Rev. November 2022 instructions (i8804--2022.pdf) and Form 8805 Rev. November 2019 (f8805--2019.pdf, the last revision before Rev. December 2026 in the irs-prior archive) were found and added to the niche manifest; the Form 8804 rules in `taxora/form8804.py` read the same in the 2022 and 2026 instructions, so only a 2025-only change could differ. Form 8805 printing (UI) still uses the 2026 revision. Line 3c is not counted.
F990-17. **Schedule J (Form 990)** (`taxora/form990_schedule_j.py`): Parts I, II and III built from Rev. December 2024, confirmed 2026-12-22 as the revision governing tax year 2025 (its Part IV line 23 reference matches f990--2025.pdf; the Rev. December 2026 files cite line 24). Not built: who must be listed, the judgment behind each Part I answer, printing.
F990-18. **Schedule L (Form 990)** (`taxora/form990_schedule_l.py`): Part I lines 2-3, Parts II, III and IV built from Rev. December 2024, confirmed 2026-12-22 as the revision governing tax year 2025. Not built: Part I line 1 rows, Part II columns (c), (g)-(i), who is an interested person, the exceptions that need judgment (charitable class, bank deposits, dues, publicly traded companies, Part VII compensation), section 4958 tax, Part V, printing.
F990-21. **Schedule R (Form 990)** (`taxora/form990_schedule_r.py`): Parts I-VI built from Rev. December 2024 (f990sr--2025.pdf is only a placeholder). Who is a related organization or controlled entity is a reviewed input. Not built: Part VII, printing.
F990-20. **Schedule F (Form 990)** (`taxora/form990_schedule_f.py`): Parts I-IV with required Part V items. Not built: the Form 990 Part IV filing tests, currency conversion, printing.
F990-19. **Schedule E (Form 990)** (`taxora/form990_schedule_e.py`): lines 1-7 and required Part II explanations. Answers are reviewed inputs; compliance with Rev. Proc. 75-50 is not tested. Printing not built.
E-12a. **Test environment blocker (not a code defect):** `tests/test_source_registry.py` (`test_hoa_form_pin_matches_manifest_and_local_pdf`, `test_seeded_hashes_match_existing_pins`) needs the pinned PDFs under `references/`, which this checkout does not have (gitignored, populated by `scripts/fetch_pinned_references.py`). Both fail here for that reason only; this change does not touch them. Unblock: run `python scripts/fetch_pinned_references.py data/irs-2025-pdf-sha256.json references/federal/irs/2025` and the 990/BBA manifests, then rerun.
S-4. **K-3 Part III Sections 1 and 5 are built** (`taxora/k2k3_part3_sections_1_5.py`, 4 tests): Section 1 by-SIC receipts and R&E with the Part II line 32 tie; Section 5 (743(b)) lines 1-2 with the (h) total, entered as magnitudes. SIC classification and the partner's Form 1118 Schedule H are not built. Still open: Parts IV-XIII.
S-7. **K-3 Part IV Section 2 (FDDEI, lines 9-12, column (d) = (a)+(b)+(c) on lines 9-11) is built** (`taxora/k3_part4_section2.py`, 10 tests), checked 2026-12-22 against f1065sk3--2025 and the 2025 i1065s23 Section 2 text. Correction 2026-12-22: line 12 has only the column (d) cell on the printed page 10 (rendered and checked), so line 12 is entered as (d) alone; the earlier build required (a)-(c) on line 12 and is fixed. Not built: the line 11 tie to Section 3 lines 13 and 16 (no formula in the instructions), the partner's share of Part IV, K-2 Part IV, and printing.
S-8. **K-3 Part IV Section 1 (lines 1-8, DEI and QBAI) is built as reviewed entries** (`taxora/k3_part4_section1.py`, 9 tests). Each line is entered and checked for sign only as the pinned i1065s23 states (lines 1, 3a, 3b, 5, 6, 7 are net amounts and may be losses; lines 2a, 2b, 2c, 4, 8 are not negative). Not built, fail-closed: the line 8 QBAI computation (ADS adjusted bases, quarter-end averages, partner-specific basis; Regulations 1.250(b)-2 are not pinned, so the amount is a caller entry), and the classification of income into lines 3a-7 (Regulations 1.250(b)-1 and -6, not pinned; the instructions' "after June 16, 2025" date limit on 3a/3b cannot be checked from amounts). Source: no secondary source used; all values come from the pinned 2025 f1065sk3 (sha256 6285dcb7...) and i1065s23 (sha256 7136d3cc...).
S-9. **K-3 Part IV Section 3 (lines 13-16, interest and R&E apportionment factors) is built** (`taxora/k3_part4_section3.py`, 14 tests). Layout from the rendered page 10: line 13A-B have columns (a) DEI, (b) FDDEI, (c) Total; 13C has column (c) only (columns (a) and (b) are grey on the form); line 14 has (a), (b), (c) and 14F = (14A+14B)-(14C+14D+14E) in each column; line 15 has (a)-(c) per three-digit SIC row; line 16 has one amount per SIC row. The (c) Total is entered, not summed (the instructions say so). Refused: negative entries except 14B (734(b)/743(b) adjustments), 14F below zero, a SIC code that is not three digits on a row with an amount. Not built: the apportionment itself (Regulations 1.861-8 to -14, 1.861-9T, 1.861-17, not pinned), the tax book versus alternative tax book choice, the partner's share on Schedule K-3, and any SIC match between line 15 and line 16 (the instructions state no rule). Overlap: `taxora/k3_parts_4_9_10.py` `part4_line14` computes 14F for (a) and (b) only; the (c) column and the three-column layout are in `k3_part4_section3.py`, so the older function should be retired or pointed at the new module in a later change.
S-10. **K-2 Part IV is built; Part IV gaps remain** (2026-12-22). `taxora/k2_part4.py` takes the partnership's reviewed lines through the K-3 section modules and figures each domestic corporate (or unknown-kind, presumed corporate) partner's K-3 from the result; `k2.part4` on the Form 1065 return; `taxora/k2k3_part4_print.py` fills K-2 page 9 and K-3 page 10 only (no other pages). Source: pinned f1065sk2, f1065sk3 and i1065s23 (2025); no secondary source. Refused, fail closed: (a) a nonzero partner-specific QBAI basis (the pinned text does not say whether K-2 line 8 includes it); (b) a partner that is a partnership with a corporate partner (no rule in the pinned text for its lines 8 and 14); (c) a corporate partner below 10% (line 14), which refuses the whole Part IV; (d) a share that is not an exact cent (S-11a). Not built: the partner's Form 8993, classification of DEI/FDDEI, QBAI and apportionment factors from the books, a tie of line 1 to Analysis of Net Income line 1 (the instructions say only that it may equal it), and a CLI/print-set command for the two pages. The line 11 tie to Section 3 lines 13 and 16 has no formula in the pinned instructions; it is not asserted. The K-2/K-3 form screens list every Part IV cell for manual entry like other mapped forms; those typed values are not checked by this engine.
S-11. **Partner's share of K-3 Part IV Sections 1-3 is built** (`taxora/k3_part4_partner_share.py`, 15 tests), checked 2026-12-22 against f1065sk3--2025 page 10 and the 2025 i1065s23 Part IV intro and Section 1-3 text (no secondary source used). Rules as the pinned text states them: the partner's amount is its distributive share of each partnership amount (pro rata, lines 1-7, 9-12, 13, 15, 16); line 8 = share x partnership line 8 + a partner-specific QBAI basis (Regulations 1.250(b)-2(g)(2)), which is a required caller entry; Section 2 column (d) = (a)+(b)+(c); line 14 is copied for a partner of 10% or more (the "uses the partnership's inside basis" rule) and refused below 10%, since the pinned text gives no rule for that case; 14F recomputed; SIC codes kept. Only domestic corporate partners (not REIT, RIC or S corporation) are in scope. Open, fail closed: (a) no rounding rule is pinned for a single partner's share, so any share that is not an exact cent amount is refused (a largest-remainder split across all partners exists in `taxora/k2_part2.py` but needs every partner's share and is not used here); the reviewer must choose amounts that divide cleanly or set them by another reviewed method; (b) the partner-specific QBAI basis is not computed on this pro rata path; since 2026-12-24 a corporate partner's line 8 can instead be figured by property (`taxora/partnership_qbai.py`, Regulations 1.250(b)-2(g) read from eCFR, Examples 1-3), which takes section 743(b) amounts inside each property, negative ones included (Example 3), and rounds the exact total to the cent with a review note (the regulation sets no rounding); (c) the partner's GILTI and section 951A exclusions and lines 3-7 classification are the partner's determinations, not reported here; (d) the 10%-or-more line 14 reading is the instructions' sentence "uses the partnership's inside basis", taken as the partnership's own values; a reviewer should confirm it against Regulations 1.861-9(e)(2)-(3) before relying on it for a multi-partner return; (e) printing of Part IV, and the partner's Form 8993 deduction, are not built.
S-5. **K-3 Part IV line 14F, Part IX line 19 (column c) and Part X lines 21, 24, 25 are built** (`taxora/k3_parts_4_9_10.py`, 6 tests). Part X column (a) is not tied to the other columns (the form doesn't say (b) is part of (a)). Not built: Parts V, VI, VII, VIII, XI, XII, XIII (information reporting; Part VII PFIC, Part VIII section 960 detail depend on foreign corporation data), Part IV Section 2 FDDEI (now built as S-7; the rest of Part IV is open).
S-6. **K-3 Part VI line 1 totals are built** (`taxora/k3_part6.py`, 2 tests): up to 11 CFCs, columns (d)-(n) summed; loss columns are entered as magnitudes. The inclusion amounts themselves aren't computed. Still open: Parts V, VII, VIII, XI, XII, XIII.
F990-7. **Schedule A (Form 990) Part II is built** (`taxora/form990_sched_a_part2.py`, 7 tests): Sections A-C, the 2% donor limit (checked against the instructions' $127,000 example), line 14 rounded to hundredths, the 33 1/3% / 10% tests in form order. Donors are entered already aggregated; Part III, Part I status and Parts IV-V are not built.
F990-8. **Schedule A (Form 990) Part III (509(a)(2)) is built** (`taxora/form990_sched_a_part3.py`, 6 tests): Sections A-D, line 7b from the payor list (greater of $5,000 or 1% of that year's line 13), line 15 to hundredths and line 17 to whole percent, the 33 1/3% tests. Line 7a (disqualified persons) is entered per year.
F990-9. **Form 990-T Parts I-III are built** (`taxora/form990t_core.py`, 6 tests): UBTI to line 11 ($1,000 specific deduction), corporation tax at 21% or the trust rate schedule printed in i990t, credits, payments, tax due or overpayment. The line 4 charitable limit and line 6 NOL limits are stated as applied, not computed. Not built: Schedules A-N, Schedule D trust rates, Form 8995 (199A), the proxy tax, AMT, Form 990-PF.
F990-10. **Form 990-PF Parts V, IX, X, XI are built** (`taxora/form990pf_core.py`, 10 tests): excise tax at 1.39% of Part I line 27b (4% for exempt foreign organizations), minimum investment return (1.5% cash, 5%), distributable amount, qualifying distributions. Not built: Part I (line 27b is entered), Part IV, VI, VII, VIII, XII, XIII, XIV, the section 4940(e) 1% rate and Form 4720.
N-1. **Schedule P (Form 1040-NR) Part II is built** (`taxora/form1040nr_schedule_p.py`, 7 tests): lines 1-18 per transferred interest (up to four), lines 8-9 "smaller of" by magnitude with zero on opposite signs, lines 10-17 look-through, line 18 for a K-3 Part XIII line 7 amount, and the Part I totals. A pair of losses enters the smaller magnitude (the instructions state no sign rule for two losses). Return wiring (2026-12-22): Part II lines 8, 9 and 17 reach Form 1040-NR lines 8 and 7a through Form 4797, Form 8949 and Schedule D; lines 10, 11, 13, 14, 16 and 18 are refused when nonzero (see "Schedule P return wiring" below). Tests in `tests/test_form1040nr_schedule_p.py` (`SchedulePReturnWiring`, `SchedulePWiredToReturn`). Not built: treaty exceptions.
N-2. **Schedule OI (Form 1040-NR) is built** (`taxora/form1040nr_schedule_oi.py`, 4 tests): all questions required, follow-up dependencies, entry and departure dates, days present, and the item L1(e) treaty total. The return still refuses treaty-exempt income on line 1k (no reviewed treaty table), so the total isn't passed on. Not built: the substantial presence test, closer connection, treaty article checks.
F990-11. **Schedule M (Form 990) is built** (`taxora/form990_schedule_m.py`, 4 tests): Part I rows, the column (c) total tie to Part VIII line 1g, and lines 29-33 with the Part II description rules. Part II narrative and Form 8283 matching are not built.


BBA-1. **Form 8985 pass-through partner payment is built** (`taxora/bba_pass_through_payment.py`): IU = adjustments x highest rate, penalty, and interest compounded daily at (short-term rate + 5 points audit / + 3 points AAR) / 365, reproducing the Form 8985 instructions' $11,408 example. Sources pinned in `data/irs-bba-pdf-sha256.json` (no 2025-named files exist; current IRS revisions are the ones in force). Rates and dates are reviewed inputs. Still open: Form 8980 (XFA form, no readable instructions found), Form 8985 batching, push-out, Form 8986 Part V penalties by type. Foreign partner withholding (5.6) Forms 8805/8813: only the Rev. Dec 2026 files are served, so the 2025 text is not verified.

E-12. **Form 706 Schedules T and W are built** (`taxora/form706_schedule_t.py`, 5 tests; `taxora/form706_schedule_w.py`, 2 tests). Schedule T: Part II column totals, the 2025 special-use ceiling of 1,420,000 (full value less qualified-use value on line 9), and the 50% and 25% adjusted-value tests; protective elections compute nothing, and ownership/material-participation tests and GST tax savings are not built. Schedule W: the Total line only. **Schedule P (credit for foreign death taxes) is NOT built**: no Schedule P form PDF is served by the IRS (f706sp returns 404 at irs-pdf and irs-prior), and the Instructions for Form 706 give lines 6-9 but not the limitation arithmetic on the later lines, so the credit is refused rather than reconstructed from memory.

K-4. **K-3 Part V and Parts XI-XIII are built** (`taxora/k3_part5.py`, 4 tests; `taxora/k3_parts_11_12_13.py`, 5 tests). Part V: columns (h) and (i) at the entered spot rate, with the qualified/ordinary dividend split (PFIC-as-to-partner overrides column (j)). Part XI line 3(e), Part XII column (c), and Part XIII section 864(c)(8) lower-of comparison (same-sign amounts only). Entered, not computed: spot rates, the partner's outside gain or loss, section 986(c) PTEP gain or loss. Still open: Parts VII and VIII (information columns only in the pinned form; the section 960 deemed-paid credit worksheet is in the partner instructions), and Part XIII mixed-sign cases.

K-5. **K-3 Part VIII deemed paid (section 960(a), subpart F groups) is built** (`taxora/k3_part8_deemed_paid.py`, 4 tests): column 9 = 8(a)/6, column 10 = column 7 x column 9, reproducing the K-3 Example 7 and Form 1118 Example 1 figures. The pinned instructions give no rounding rule for column 9, so a ratio that isn't exact at three decimals is refused unless the column 9 figure is entered. Not built: tested income group (section 960(d)), qualified deficit, PTEP, section 962.

F990-12. **Form 990 Part XII and Schedule C Part II-A are built** (`taxora/form990_part12.py`, 3 tests; `taxora/form990_schedule_c_part2a.py`, 5 tests). Part XII: answers, dependent sub-questions and the Schedule O explanations. Schedule C Part II-A: lines 1a-1i using the form's printed nontaxable-amount table (boundaries checked: 500,000 -> 100,000; 1,000,000 -> 175,000; 1,500,000 -> 225,000; 17,000,000 -> 1,000,000) and the 4-year averaging lines 2a-2f with the 150% ceilings. Still open on Schedule C: Parts I-A to I-C, II-B, III, IV; the affiliated-group limited-control apportionment; the exceptions that skip lines 2a-2f. Also still open: Schedules H, N, R and the other Part IV-triggered schedules.

F990-13. **Form 990 Schedule N and Schedule H Parts I-III are built** (`taxora/form990_schedule_n.py`, 4 tests; `taxora/form990_schedule_h_parts1_3.py`, 4 tests). Schedule N: answers, dependent sub-questions, Part III explanations and the Part X zero-balance tie-out when all assets were distributed. Schedule H: Part I line 7 columns (e) and (f) with the floor-at-zero rule and the 7d/7j/7k totals, Part II lines 1-10, and Part III line 7 surplus or shortfall. Column (f) decimals aren't stated in the pinned text, so the percent is returned to two decimals half-up (reporting only). Still open: Schedule H Parts III lines 1-4 and 8-9, IV, V (facility information), VI; Schedule R; Schedules D, F, G, I, J, K, L, O and the rest of the Part IV-triggered set.

W-1. **Section 1446 adjusted seasonal amount is built** (`taxora/form1446_adjusted_seasonal.py`, 4 tests) from 26 CFR 1.1446-3(b)(1) and 26 U.S.C. 6655(e)(3)(B)-(D) (Cornell LII, read 2026-12-17): the 70% six-month test, the four-step amount applied kind by kind, and the excess over prior installments. Base period percentages are entered (the statute text leaves the 3-year pooling open), and the choice against the annualized amount and the addition to tax are not built. Foreign partner withholding is otherwise unchanged: Forms 8805 and 8813 exist on irs.gov only as the Rev. December 2026 files, and the 2025 i8804/i8805/i8813 instructions return placeholder pages, so 2025 Form 8813 and extraordinary-item rules stay unbuilt.
F990-14. **Schedule R (Form 990) is not built**: the 2025-named files are IRS placeholder pages; the Rev. December 2024 form and instructions are served at irs-pdf/f990sr.pdf and i990sr.pdf, but whether that revision governs 2025 returns isn't confirmed, so it was not used.

N-3. **Section 7701(b) residency (substantial presence) is built** (`taxora/substantial_presence_test.py`, 5 tests) from 26 U.S.C. 7701(b)(1)(A), (3) (Cornell LII, read 2026-12-17): the 31-day minimum, the exact 6c + 2p1 + p2 >= 1,098 test, the closer-connection exception below 183 days (defeated by adjustment-of-status steps), green-card residents, and the first-year election as an input. Day counts net of exempt-individual and medical-condition days are entered. Not built: treaty tie-breakers, Form 8840/8833 contents, the first-year election's own conditions (7701(b)(4)), and wiring into the 1040-NR return. The dual-status starting and termination dates are built (`taxora/residency_dates.py`, 4 tests, 2026-12-24) from 7701(b)(2) and 26 CFR 301.7701(b)-4(a)-(c)(1): first day present or present as a lawful permanent resident (the earlier when both), the termination date with a closer connection (the later when both), and up to 10 de minimis days in whole periods; the 1.871-13 dual-status return itself stays entered.

E-13. **Form 709 split gifts are built** (`taxora/form709_split_gifts.py`, 5 tests) from i709--2025 (eligibility facts, column (g) full value, column (h) one-half, the "gifts made by spouse" rule): every third-party gift either spouse made is halved, then Schedule A Part 4 lines 1-3 and 8-11 are figured on the halves with the $19,000 per-donee exclusion. Not built: the Notice of Consent, the exceptions where only one spouse files, QTP five-year election with splitting, GST on split gifts, and gifts to the spouse.

DEFERRED-1. **Deferred by the owner to a later session (probably on Codex):** Form 8980 (BBA partner's reporting-year computation; needs a readable form and its instructions) and Form 706 Schedule P (credit for foreign death taxes; needs the Schedule P PDF). Do not build either from memory. Sources to obtain first: the Form 8980 instructions and a text-extractable Form 8980, and the 2025 Schedule P (Form 706) PDF with its limitation lines.

F990-15. **Schedule D (Form 990) Parts V, VI, XI, XII are built** (`taxora/form990_schedule_d.py`, 4 tests) from the Rev. 12-2024 form and instructions (no 2025-named file is posted for Schedule D, so this is the latest posting and must be confirmed against the 2025 revision; hashes in `data/irs-990-schedules-pdf-sha256.json`). Endowment roll-forward, Part VI column totals tied to Form 990 Part X lines 10a-10c, and the revenue and expense reconciliations tied to Part I lines 12 and 18. Parts I-IV, VII-X and XIII (information and listing parts) are not built.

F990-16. **Schedules G (Parts II, III), K (Parts II, III) and I (Parts II, III) are built** (`taxora/form990_schedule_g.py`, `form990_schedule_k.py`, `form990_schedule_i.py`; 4, 3 and 3 tests) from the Rev. 12-2024 forms and instructions (latest posting, to be confirmed against 2025 versions; hashes in `data/irs-990-schedules-pdf-sha256.json`). Schedule G: fundraising event and gaming net income. Schedule K: proceeds amounts (no forced tie, per the instructions) and the private business use line 6 total. Schedule I: the over-$5,000 recipient rule, lines 2-3 counts, and ties to Form 990 Part IX lines 1 and 2. Schedules J and L are served only as Rev. December 2026 and are not used. Not built: the narrative, Yes/No and listing parts of these schedules, Schedules E, F, O.

V1-8962. **Form 8962 (2025) built** (`taxora/form8962_ptc.py`, `taxora/ptc_table_2025.py`, generated by
`scripts/build_ptc_table_2025.py` from the pinned i8962). Lines 1-8b, Part II annual/monthly, lines 24-29. Part IV
allocations are built (2026-12-24, 2 tests): each Form 1095-A's columns A-C times the column (e)-(g) percentages for the
allocated months, added to the other policies on lines 12-23; a blank column (f) takes the correct applicable SLCSP
premium for the coverage family, which is entered. Allocated amounts are rounded to the cent (my reading; the form
takes whole dollars too). Wired into `form1040_from_data(premium_tax_credit=...)` (2026-12-24, 2 tests): line 2a by
Worksheet 1-1 (AGI, tax-exempt interest, Form 2555 lines 45 and 50, line 6a over 6b; 2a and 6a are entered with the
Form 8962 inputs because the 1040 path doesn't take them), line 26 to Schedule 3 line 9, line 29 to Schedule 2 line 1a.
Part V (alternative calculation for year of marriage) is built too (2026-12-24, 2 tests, matching the Pub. 974 (2025)
Paulette and Quentin example: line 24 7,021, line 29 1,402) by Pub. 974 Steps 1-8 and Worksheets I-V; entered are the
Table 4 answers, the marriage month, each spouse's alternative family size and the pre-marriage Form 1095-A amounts
for the people in it (the start month is the first month with a premium). Refused: Part V below 100% of the poverty
line, Pub. 974's not-lawfully-present case, MFS without the exception, and a not-applicable married
filer reconciling only allocated APTC (Allocation Situation 2). Line 2b (Worksheet 1-2) is entered.

V1-8941. **Form 8941 (2025) built** (`taxora/form8941_small_employer_health.py`): lines 1-16, 20, Worksheets 2, 3, 5, 6. The
instructions print $33,000 (form line 9 test) and $33,300 (Worksheet 6 lines 4-5); both are used as printed, to be confirmed
by the owner. Worksheet 4 average-premium lookup, line 17/18 allocations and the Form 3800 transfer are not built.

V1-8814. **Form 8814 (2025) built** (`taxora/form8814_child_income.py`), lines 1a-15. Line C (one form per child, lines 12
and 15 added across them, i8814 2025) is built too (2026-12-24, 2 tests; `child_income` takes a list). Refused: line 4 of
$13,500 or more, 2b above 2a. Not built: nominee adjustments, the Form 1040 line 16 box handling.

V1-8801. **Form 8801 (2025) Parts I-II built** (`taxora/form8801_prior_year_minimum_tax.py`). Part III (lines 27-55, the maximum
capital gains computation) is built too for 2025 and 2026 (2026-12-24, 2 tests): lines 28, 29, 30's Schedule D Tax Worksheet
line 10, 35 and 42 are entered from the prior-year worksheets (the i8801 rules for an estate or trust without the Schedule
D Tax Worksheet are applied by what is entered). Still refused: a prior-year Form 2555 (Foreign Earned Income Tax
Worksheet), the 1040-NR line 10 special rule and the MFS-above-$875,950 rule. Lines 1, 2, 3, 12, 14, 16,
19, 20, 22, 23 are entered from the 2024 Form 6251/8801 and the 2025 computation.

V1-5695. **Form 5695 (2025) built** (`taxora/form5695_residential_energy.py`): Part I lines 1-16 and Part II lines 17-32. The two
Credit Limit Worksheets (lines 14 and 31) are entered; special rules for joint occupants and condominiums are refused.

V1-4684A. **Form 4684 Section A (2025) built** (`taxora/form4684_section_a.py`): per-event lines 2-12 and cross-event lines 13-18 with
Worksheet 1-1 and the $500 qualified disaster rule. Sections B and C (business property, Ponzi-type losses), estates and trusts,
the later-year reimbursement rules and the Form 6251 interplay are not built.

V1-8615. **Form 8615 (2025) built** (`taxora/form8615_kiddie_tax.py`), lines 1-18, taxes taken from the reviewed 2025 tax table via
`individual_regular_tax.ordinary_tax`. The QDCGT route, itemizing children and the line 1 worksheets were built later (see P1).
The Schedule D Tax Worksheet route is built too (2026-12-24, 4 tests: `sdtw`; i8615 2025 "Using the Schedule D Tax Worksheet
for line 9 tax" and "for line 15 tax", Worksheets 1 and 2 for line 11, the child's own worksheet on line 17; wired through
`kiddie_tax['sdtw']` with the child's Schedule D amounts from the return). One case is refused: a child's unrecaptured
section 1250 gain, because the printed line 35 instruction (the smaller of line 9 or all Schedule D line 19 amounts) then
counts the part of the child's gain that isn't on line 8 at 25% as well (the worksheet's rate amounts add up to more than
line 1); *how to fix:* confirm the intended line 35 amount with the IRS or a preparer. Still refused: the Schedule J
routes, a Form 4952 election on the child's return, and Form 2555.

V1-2210. **Form 2210 (2025) built** (`taxora/form2210_underpayment.py`): Part I lines 1-9, Part III Section A lines 10-18 and the Section B
penalty worksheet at 7% (all four 2025 rate periods), reproducing the instructions' Example 3 underpayments. Added 2026-12-24 (4 tests): box B (the requested waiver
comes off the penalty), box C (Schedule AI Parts I and II for Form 1040 filers; the line 14 tax by the Tax Table, Tax Computation
Worksheet or Qualified Dividends and Capital Gain Tax Worksheet on annualized amounts, other routes entered as `line14_override`) and
box D (withholding on its actual dates, which must add up to line 6). Wired into `form1040_from_data(estimated_penalty=...)` (2 tests):
Part I lines 1-3 and 6 come from the return, line 38 is added to line 37 or taken from the line 34 overpayment. Still entered: line 8
(prior-year safe harbor), the household employment exception, the distribution part of Schedule 2 line 8, refundable credits beyond
lines 27a-29 and Schedule 3 lines 9 and 12, and the Schedule AI period figures (QBI, other taxes and credits for each period). Still
refused: fiscal-year filers and Form 1041. Form 2210-F (farmers and fishers) is built too (`taxora/form2210f_2025.py`, 2 tests, and `estimated_penalty['farmer_or_fisher']`, 1 test): the 66 2/3% (0.667) required payment, the single January 15 installment and the waiver; who qualifies (two-thirds of gross income from farming or fishing) is entered. Box E is carried as a flag only. Form 1040-NR filers without wages (`nr_without_wages`, 2 tests): column (a) skipped, column (b) one-half of line 9 with payments through June 15, withholding one-third on each later due date. Not wired into `form1040nr_return`: the i2210 Part I line 2 list names Schedule 2 lines only and doesn't say whether the 1040-NR line 23a tax on income not effectively connected belongs there, so the 1040-NR line 38 stays entered; their Schedule AI changes (effectively connected income only, the treaty-rate add-on) are refused.

V1-8283. **Form 8283 (Rev. 12-2025) routing built** (`taxora/form8283_noncash.py`): $500 attach threshold, Section A/B routing, appraisal and
vehicle checks. Section B donee/appraiser declarations, Part II partial interests, Section C and conservation relevant-basis detail
are not built. The Form 8832/2553 PDFs in the batch are older revisions (Dec 2013, Dec 2017); their 2025
applicability is unconfirmed and they are queued for owner confirmation. (Form 6765 is decided: see V1-6765.)

V1-8606P3. **Form 8606 Part III (2025) built** (`taxora/form8606_part3_roth.py`), lines 19-25c. The Form 5329 additional tax, multi-Roth
ordering worksheets and the Form 8915-F split are entered or not built.

V1-6781. **Form 6781 (2025) built** (`taxora/form6781_section1256.py`): Part I 60/40, Part II straddle losses and gains, Part III memo total.
Mixed straddle elections (boxes A-C) with straddle rows are refused. The cent-rounding of the 40/60 split is a judgment call (line 9 =
line 7 - line 8).

V1-2441. **Form 2441 (2025) built** (`taxora/form2441_dependent_care.py`): Part II credit lines 2-11 and Part III lines 12-31. Sources pinned in
`data/irs-v1b-sources-sha256.json` (26 more 2025-revision PDFs: 1040-ES, 4868, 1040-X, 1120-X, 7004, 1116, 2441, 8582, 6252, 8995, 8936,
and others). The Form 4972 Tax Rate Schedule (lines 24 and 27) is in the instructions, which the IRS no longer serves at either path, so
Form 4972 is blocked (BLOCKED-4972). MFS rules for lines 19-21, Part I provider data and Worksheet A are not built.

V1-4868-1040X. **Form 4868 (2025)** (`taxora/form4868_extension.py`: lines 4-9, extended due dates) and **Form 1040-X (Rev. 12-2025)**
(`taxora/form1040x_amended.py`: lines 1-23, columns A/B/C) built. 1040-X Part I dependents, Part II explanation, NOL/GBC carryback
boxes and a negative line 19 are not built or refused. Form 1040-ES is a 2025 estimated-payment voucher set and is not needed for 2025
returns (it matters for 2026, v1.1).

V1-1120X-7004. **Form 1120-X (Rev. 12-2025)** (`taxora/form1120x_amended.py`) and **Form 7004** (`taxora/form7004_extension.py`: due dates for
1065, 1120-S, 1120 and 1041 plus Part II lines 6-8) built. 7004 handles weekend roll-forward only (no federal holiday table); foreign
corporation and June 30 Form 1120 year-end rules are refused. 1120-X elections (A, B), Part II text and the carryback box are not built.

V1-1116. **Form 1116 (2025) Parts III-IV built** (`taxora/form1116_foreign_tax_credit.py`). Line 18 for individuals is built too
(2026-12-24, `line18_worksheet`: i1116 2025 Line 18 and the Worksheet for Line 18 from the Qualified Dividends and Capital Gain Tax
Worksheet or the Schedule D Tax Worksheet, with the adjustment exception election), and Form 1116 is wired into the 2025 Form 1040
(`foreign_tax_credit`, 2 tests: line 18 from the return, line 20 = line 16 + Schedule 2 line 1z less Form 4972 tax, line 35 to
Schedule 3 line 1). Part I/II source allocation (line 15, which also carries the line 1a 0.4054/0.5405 rate adjustments and
Worksheets A/B), Schedule B carryovers, the lump-sum category, sanctioned-country taxes, the de minimis exemption and the AMT Form 1116
are entered or refused.

V1-AL40. **Alabama Form 40 (2025), lines 10-17 built** (`taxora/state_al_form40.py`; tables generated by `scripts/build_al_tables_2025.py` from the pinned
booklet `data/al-2025-sources-sha256.json`). The generated tax table was verified against the statutory 2%/4%/5% computation at every row
midpoint (the first two rows print 0 and 1). Not built: credits (Schedules OC and CR), line 18 onward, part-year residents, NOL, Form 40NR,
Form 40A, Schedule A, Schedule B, Schedule W-2 and the other Alabama schedules, Forms 65, 20C, 20S. The booklet prints one joint standard
deduction row with a typo (25,500 for 26,500); the generator corrects it and tests record that. The list of "other southern states" is still
the owner's to confirm.

V1-AL20S. **Alabama Form 20S (2025) page 1 and Schedule A built** (`taxora/state_al_form20s.py`). Schedules B, C (apportionment), PC (credits), PAB, composite
and nonresident withholding, Form 2220AL are not built; the apportionment factor and the special taxes on line 32 are entered. Alabama
Form 65 (partnership) is pinned (25f65.pdf) but not yet built; Form 20C (corporate) and the Business Privilege Tax forms were not found at
the guessed URLs and need the owner's or a later session's help locating them.

V1-AL65. **Alabama Form 65 (2025) lines 1-32 built** (`taxora/state_al_form65.py`). Lines 33 onward, Schedules A, B, C, K-1, composite and nonresident
partner withholding are not built.

V1-8936. **Form 8936 (2025) main form built** (`taxora/form8936_clean_vehicle.py`): Part I MAGI test and Parts II-V. Schedule A (Form 8936), the per-vehicle credit
with VIN, MSRP, battery and acquisition-date rules, is not built; its credit totals are entered.

V1-8396. **Form 8396 built** (`form8396_mortgage_interest_credit`): lines 1-17. Refused: credit rate above 20%, reissued certificates (instructions not pinned). Line 8 (Credit Limit Worksheet) entered.
V1-8859. **Form 8859 built** (`form8859_dc_homebuyer`): carryforward lines 1-4 plus the Tax Liability Limit Worksheet; worksheet line 2 credit total entered.

V1-8911. **Form 8911 built** (`form8911_refueling_property`): Part I lines 1-3 and Part II lines 4-10 from the Rev. 12-2025 form. Refused when the line 9 limit binds (carryforward text not pinned). Schedule A (Form 8911) credit figuring not built.
V1-8908. **Form 8908 built** (`form8908_energy_efficient_home`): questions A-E and lines 1a-8 per-home amounts (Rev. 12-2025). Part II certifier table not built beyond the line E tie-out.

V1-8864. **Form 8864 built** (`form8864_biodiesel_credit`): lines 7-13 (Rev. 12-2025; lines 1-6 reserved). Registration/eligibility rules not built.
V1-6252-AUDIT. **Form 6252 already built** (`form6252`, audited against f6252--2025 this session): no change needed.
V1-8582-AUDIT. **Form 8582 already built** (`form8582`, `form8582_allocation`; sources cited are the 2025 form and i8582--2025): no change needed.
V1-1045. **Form 1045: lines 10-32 built 2026-12-24 (see P5); earlier note kept for history.** It recomputes prior-year tax before and after the carryback, which needs the prior-year engine (v1.4/v1.5 years) and the Form 1045 instructions (not pinned). Revisit with the NOL/carryback work.

V1-8594. **Form 8594 built** (`form8594_asset_acquisition`): Part II residual-method allocation by class (I-VI, VII residual) and Part III supplemental redetermination, from f8594/i8594 (Rev. 11-2021, latest posted). Per-asset allocation within a class not built.

V1-3115. **Form 3115 section 481(a) built** (`form3115_section_481a`): net adjustment and ratable spread (1 year negative, 4 years positive, 2 under exam). Rest of Form 3115 not built; exam special categories and section 985 refused.

V1-FIELDMAP. **Generated official-PDF field maps** (`scripts/build_field_maps.py`, `taxora/field_map_generated.py`, `data/pdf_field_maps/`). The mapper attaches a printed line to a field only when its box label sits immediately left of exactly one text field at least 40pt wide, in a label column with 3+ matches. Form 1040 (2025, 56 lines) reproduces the three hand-verified lines in `field_map.py` and was visually checked by filling every field with its label and rendering both pages. Maps default to refused unless the review status is "visually_checked". Header, address, dependent and check-box fields are not mapped (no line label, or not a text field).

V1-FIELDMAP-2. **27 more generated field maps for 2025** in `data/pdf_field_maps/`: 1040 Schedules 1, 2, 3, A, B, C, D, E, F, SE; Forms 1065, 1065 Sch D and K-1, 1120, 1120-S, 1120 Sch D and K-1 (1120-S), 3800, 4562, 4797, 6251, 8825, 8949, 8960, 8990, 8995, 8995-A. Schedules 1, 2, A and SE are visually checked (60 dpi render); the rest are geometry-only and refused by default. Coverage is partial by design: single-column forms map 80-95% of text fields; table forms (K-1, 8949, 3800, Schedules B and E, Schedule L) map little because their line labels are not adjacent to one field. Fields printed "Reserved for future use" are mapped like any other and must not be filled. Not yet downloadable at irs-prior: 1125-A, 1125-E, 1120 Schedule C.

V1-PDFFILL. **Generic official-PDF filler** (`taxora/pdf_fill.py`, 5 tests): fills reviewed lines of any form that has a generated map, refusing a template whose SHA-256 differs from the map pin, unmapped or unreviewed lines, non-text values and duplicates. Tests skip when the official PDF is not in the reference folder. Not yet wired into the per-form print models; the existing hand-mapped fillers (1065, 1120, 1120-S, 1040, 5329, 8805, 709, 1118, HOA) are unchanged.

V1-MS80105-21-22. **Mississippi Form 80-105 lines 21-22 built, the rest of lines 18-37 open.** `state_ms_use_catastrophe` computes line 21 consumer use tax (7% of reviewed untaxed out-of-state purchases) and line 22 catastrophe savings tax (2.5% of a reviewed non-qualified distribution, zero when no qualifying homestead or distribution on or after age 70; reading: the two exceptions are alternatives). Both flow into line 23 through `prepare_resident_2025`; 9 synthetic hand tests plus a gate test in `tests/test_state_ms_use_catastrophe.py`. Still open: line 18 and line 26 are built only as UNVERIFIED computations (see V1-MS80160-161 below), line 19 (Form 80-401 credits; see V1-MS84401), lines 30 and 36 (Form 80-320 interest and penalty, not pinned), the Form 80-108 Schedule N amounts that produce line 22, and the line 14 itemized deduction (Form 80-108). *Closes when:* the 80-160, 80-161 and 80-320 forms are pinned and built, and Schedule N and itemized deductions are built.

V1-MS80160-161. **Mississippi Form 80-105 lines 18 and 26: UNVERIFIED computations, not pinned.** `taxora/state_ms_individual_credits.py` computes line 18 (Form 80-160, credit for tax paid to up to three other states: 4.4% above $10,000 on the out-of-state taxable income, split by ratio, capped by tax paid per state and by line 17) and line 26 (Form 80-161 line 3D, tax paid by electing pass-through entities, up to 34 rows). Both feed `prepare_resident_2025` through `other_states` and `pass_through_entities` and are refused unless `allow_unverified_credits=True`; with the flag off the official refusal applies and lines 18 and 26 stay zero when no input is given. Every result and the return carry `unverified` and `unverified_lines`. **Source status:** Form 80-160 and 80-161 2025 are NOT pinned. Local official copies (found in a sibling worktree, `references/state-local/US-MS/2025/80160258.pdf` SHA-256 `33bfbc6f193a0ffd1c10237797b53ad52ec3768840d940841558217f5bbaf73f` and `80161258.pdf` SHA-256 `a8c534be4d3782004dca6f53f42bea11ef715c0836c7c3d7b450e0e5d2425fe3`) print "Rev. 09/25" with form codes 80-160-25 and 80-161-25 and no other 2025 text. The rules come from the pinned 2025 instructions (`80100251.pdf`, Rev. 12/25). No secondary source was used for any value or rule. **Unverified reading:** cents rounded per column (ROUND_HALF_UP) at line 7, and line 7 computed as the cent-rounded tax at MS rates times each column's ratio; line 26 is the total of column D. **Blocker:** no official 2025 copy of Form 80-160 or 80-161 is pinned in `data/ms-2025-sources-sha256.json`, and the copies do not print a 2025 year. **Unblock:** (1) re-download 80-160 and 80-161 from dor.ms.gov (the individual forms index) and confirm the printed year or a 2025 instruction reference; (2) pin them in the manifest and add a hash test; (3) compare the line 7 and line 26 wording with the 2025 instructions; (4) remove the unverified flag and `unverified` labels. Not built: Form 80-161 lines 4-6 (credit limit and excess credit), the MS K-1 matching, the carryover of excess credit, the Form 80-160 line 4 deduction and exemption allocation beyond the reviewed per-state entries, and any reciprocity rule. Tests: `tests/test_state_ms_individual_credits.py` (19 hand-checked synthetic tests, including the flag-off refusal, the states-off gate, and the Form 80-105 integration hand case: line 17 955, line 18 514.80, line 20 440.20, line 28 2,500.00, line 29 2,059.80). *Closes when:* the 80-160 and 80-161 2025 forms are pinned and the flag is removed.

V1-MS84105. **Mississippi Form 84-105 built** (`state_ms_pte_return`, lines 1-22; 5 tests): S corporation franchise tax (reuses the Form 83-105 bands), composite/electing income tax, payments, balance due/overpayment, all rounded to the nearest dollar. Sources pinned in `data/ms-2025-sources-sha256.json` (84-105 form, 84-110 form, 84-100 instructions Rev. 01/26). Refused: fee-in-lieu, fiscal years spanning rate years, late charges alongside an overpayment. Not built: Forms 84-110, 84-122, 84-401, 84-161, 83-305, 80-320, the K-1 and composite schedules, and Mississippi nonresident individual forms.

V1-MS84110-122. **Mississippi Form 84-110 and Form 84-122 built.** `state_ms_s_franchise_schedule` (84-110 lines 1-18; reuses `compute_83_110` because a caption comparison of the two 2025 PDFs showed identical line structure) feeds 84-105 line 1; `state_ms_pte_income_schedule` (84-122 lines 1-35, 6 tests) feeds 84-105 line 5 for composite and electing pass-through filers. Refused: multistate direct accounting (needs 84-124), NOL above the income it offsets. Pinned: 84-122, 84-401 and 84-161 forms in `data/ms-2025-sources-sha256.json`; 84-401 (credits) and 84-161 (credit for tax paid by an electing PTE) are pinned but not built.

V1-6765. **Form 6765 built** (`form6765_research_credit`, 9 tests). **Owner decision 2026-12-22: use the Rev. December 2024 form for 2025.** The only posted revision is Rev. December 2024 (`f6765.pdf`, pinned in `data/irs-v1-sources-sha256.json`). The module docstring and the field map (`data/pdf_field_maps/6765-2025.json`) cite that revision, and tests check the citation. Sections A, B, C, D and F (lines 1-48) are built from it. The Dec 2025 instructions (`i6765`) were not used for rule changes, so any 2025 rule change they carry is unverified; a re-check against them is open only if the owner asks. Refused: fixed-base percentage above 16%, payroll election above $500,000 or by a non-qualified entity, controlled groups. Not built: Section E, fixed-base percentage computation. Section G is built, see V1-6765-SG. **Entry screen (2026-12-22):** Forms screen, Form 6765, 'Section G components...' (`taxora/ui/section_g_screen.py`); only the entries are stored and lines 42-48 and pages 3-4 are computed at print time. The dialog has no amended, controlled-group or ASC 730 entry, takes one contract amount per payee class, and rows past 15 need the preparer's own attachment. Line 48 is not carried to line 5 or 20.
V1-6765-SG. **Form 6765 Section G computed, unverified against an official worked example** (`taxora/form6765_section_g.py`, `tests/test_form6765_section_g_compute.py`, 26 tests passed with the existing 6765 tests). Computes columns 53-56, the 80%/Top 50 split with an aggregate row, attachment totals past 15 rows, lines 42-48 and the print values for pages 2-4 (`data/pdf_field_maps/6765-2025.json`). `credit_with_section_g` feeds line 48 into the regular or alternative simplified credit. Rule source: the pinned `i6765--2025.pdf` (sha256 2d8bbacc...); form layout and line text: the pinned `f6765--2025.pdf` (Rev. December 2024, sha256 55cbe3ac...). **Revision mix:** the Section G rules come from the Rev. December 2025 instructions, which are the only Section G text pinned for 2025. They say Section G is optional for tax years beginning before 2026, so for 2025 it is a choice. Owner to confirm this use of the Dec 2025 instructions. Interpretation (not stated in the instructions): the 80% test runs against line 48, which includes basic research on line 46; ties in total QREs are ordered by name. Refused: controlled groups, amended returns (column 49(f)), the ASC 730 single entry (line 41), bad EIN or type, duplicate names, computers without the net-of-right-to-use confirmation, unknown contract payee classes, contract payments that are also basic research, more than 50 components needed to reach 80%, and no QREs. Not checked: PBA codes against the top-level return's list; whether a payee is an eligible small business, university or federal lab (the caller classifies it). Not built: Section G entry screen (still refused by `SECTION_G_REFUSAL` in `taxora/form_screens.py`), the box A answer ("required to complete Section G", left to the preparer), amended-return column 49(f), the controlled-group statement, the basic research netting for contract payments, and the Section G print smoke test in the e2e print set. Unblock: owner confirmation of the revision mix above; an IRS worked example or the Rev. December 2024 instructions to check the rules against; a UI change to route Section G entry to the new module.

V1-GA500. **Georgia Form 500 built** for full-year residents (`state_ga_form500`, lines 7c-31, 7 tests) from the 2025 IT-511 booklet (pinned in `data/ga-2025-sources-sha256.json`): 5.19% rate, $24,000/$12,000 standard deduction, $4,000 dependent exemption (including unborn), 80% NOL limit, Low Income Credit table (read from the rendered page 35), eligible itemizer credit cap. Refused: part-year and nonresident (Schedule 3), line 12b above 12a, credits above tax. Entered: federal AGI, Schedule 1 net adjustment, other-state credit (worksheet on page 34 not pinned), IND-CR and Schedule 2 credits, payments. Not built: Schedule 1 additions and subtractions, Schedule 3, Form 500 UET, Forms 600S, 700 and 600. Georgia has not adopted the federal OBBBA changes per the booklet, so Schedule 1 must carry the differences when built.

V1-GA-NWT. **Georgia net worth tax built** (`state_ga_net_worth_tax`, 7 tests; Forms 600 and 600S): full 2025 table (read from the rendered booklet page 16), domestic versus foreign (Georgia-employed) base, deficit net worth, short-period proration and the booklet's $500 x 3/12 = $125 example, initial return under six months at 50%, month-end normalization. Not built: Schedule 2 ratio, the income tax side of Forms 600 and 600S (5.19% entity-level rate is confirmed in the booklet, but Schedules 1, 5, 6, 7 and 8 line rules are not built), Form 600S-CA, composite and nonresident shareholder tax.

V1-FL1120. **Florida F-1120 built** (`state_fl_f1120`, lines 1-17, 6 tests) from the F-1120 instructions (R. 01/26, tax years beginning on or after Jan 1, 2025) and the current F-1120 form (prints "Tax due: 5.5% of Line 10"); sources pinned in `data/fl-2025-sources-sha256.json`. $50,000 exemption with short-year proration (days/365), whole-dollar rounding. Refused: controlled groups, credits above tax. Not built: Schedules I-V, NOL deduction (100%/80% limits), apportionment, F-1120X, F-2220, F-7004. Florida has no individual income tax.

V1-TNFAE170. **Tennessee FAE 170 built** (`state_tn_fae170`, 7 tests): Schedule F1 lines 3/5, Schedule A franchise tax ($0.25 per $100 or major fraction, $100 minimum; OWNER DECIDED, an inference: any partial $100 counts as a full $100, so the base is rounded UP to the next $100 before the rate; `franchise_units`. The owner accepted this reading, but it has not been confirmed against the printed form), Schedule B excise (6.5%), Schedule C lines 8-16, delinquent penalty (5% per 30 days, 25% cap, $15 minimum). Source pinned in `data/tn-2025-sources-sha256.json`. Refused: short-period proration, Schedule F2 consolidated net worth. Not built: Schedules D, E, G, J, T, industrial machinery credit. The "major fraction" reading and the 2025 FAE 170 form line numbers (only the instructions were read) need a check against the printed form.

V1-NCD400. **North Carolina D-400 built** (`state_nc_d400`, 7 tests, full-year residents, lines 6-19): rate 4.25% for 2025 (the booklet and printed form both say so; I had expected a lower rate from memory and the source overrode it), NC standard deduction chart, child deduction table, whole-dollar rounding. Sources pinned in `data/nc-2025-sources-sha256.json`. Refused: part-year/nonresident (Schedule PN). Not built: Schedules S, A, PN, AM, D-400TC credits, NC-478, penalties and interest, and the pass-through and corporate returns (CD-401S, D-403, CD-405).

V1-SC1040. **South Carolina SC1040 built** (`state_sc_sc1040`, 7 tests, full-year residents, lines 1-15): the tax comes from the SC1040TT. All 1,070 printed table rows (stored in `data/sc-2025-tax-table.json`) are tested against a 3% bracket above $3,560 to $17,830 and 6% minus $642 above, and the $100,000+ schedule. Child care credit (line 11) and two wage earner credit (line 12) built. Sources pinned in `data/sc-2025-sources-sha256.json`. Refused: part-year/nonresident (Schedule NR). Not built: the additions (a-e) and subtractions (f-w) worksheets, I-335 3% business rate, SC1040TC credits, payments and refund lines 16+, pass-through and corporate returns.
V1-KY-BLOCKED. **Kentucky not built**: every revenue.ky.gov PDF (Form 740 packet instructions, Schedule A, 740-NP) returned HTTP 403 from this environment. Search results report a flat 4% rate and a $3,270 standard deduction for 2025, but that is a search summary, not a pinned source, so nothing was built from it. Needs the 2025 740 packet placed in the reference folder.

V1-VA760. **Virginia Form 760 built** (`state_va_form760`, 7 tests, resident, lines 3-18): rate schedule (2%/3%/5%/5.75%, booklet example $90,000 -> $4,918 reproduced), standard deduction ($8,750 / $17,500 for 2025 and 2026), exemptions ($930 + $800 per 65/blind box). Sources pinned in `data/va-2025-sources-sha256.json`. Virginia 760 table vs schedule: OWNER DECIDED schedule. Where the 2025 Form 760 Tax Table and the line 16 rate schedule disagree, the code uses the schedule amounts at every income level (`tax_rate_schedule`); the Tax Table is not used. Tests hand-check the schedule inside table ranges ($2,500 -> $50; $4,000 -> $90; $10,000 -> $370; $20,000 -> $893). The printed Tax Table rows were not re-checked in this pass, so the size of any table-vs-schedule difference is still unmeasured. Not built: part-year (760PY), Schedules ADJ, A, CR, OSC, the STA worksheet, age deduction worksheet, lines 19+, pass-through and corporate returns.

V1-WVIT140. **West Virginia IT-140 built** (`state_wv_it140`, 7 tests, full-year residents, lines 1-10): Rate Schedules I and II and the Tax Table. All 1,702 printed table rows ($25 to $100,000, stored in `data/wv-2025-tax-table.json`) are tested, and each equals Schedule I at the row midpoint; both booklet examples reproduced. Sources pinned in `data/wv-2025-sources-sha256.json`. Refused: part-year/nonresident, taxable income $1-$24 (table silent). Not built: Schedule M, low-income exclusion worksheet, SCTC-A, Tax Credit Recap, penalties, lines 11+, pass-through and corporate returns.

V1-AR1000F. **Arkansas AR1000F built** (`state_ar_ar1000f`, 6 tests, full-year residents, lines 25-30): the Regular Income Tax Table is used as printed (950 rows, $0-$100,001, stored in `data/ar-2025-regular-tax-table.json`; contiguity and monotonicity tested, every row looked up). Above $100,001 the printed note applies: $3,809 + 3.9% of the excess. The table includes a recapture zone near $94,600-$100,000 that a flat formula would miss, so no formula is used. Standard deduction $2,470 / $4,940 (joint). Sources pinned in `data/ar-2025-sources-sha256.json`. Refused: Low Income Tax Table, statuses 4 and 5, AR1000NR, dependents. Not built: Low Income table, MFS proration, credits, lines 31+, AR1000NR, pass-through and corporate returns. Note: the table was parsed from the PDF text layer; row values near the recapture zone were spot-checked against the rendered page 30 and match.

V1-OK-BLOCKED. **Oklahoma Form 511 not built**: every oklahoma.gov URL for the 2025 resident packet (Dev511-Pkt-25.pdf, 511-Pkt, 511-Pkt-25, Dev511-25Grid, Dev511-NR-25NoGrid) returned HTTP 404 from this environment, and the only reachable developer index (DeveloperDraftsFinals.pdf) lists 2021-era drafts. Search summaries report a 4.75% top rate and standard deductions of $6,350 single/MFS, $12,700 joint, $9,350 head of household, but those are not pinned sources, so nothing was built. Needs the 2025 511 packet (with its income tax tables) placed in the reference folder.

V1-GASCH1. **Georgia Schedule 1 built** (`state_ga_schedule1`, 6 tests): additions and subtractions totals (lines 1-14), the page 2 retirement income exclusion ($35,000 / $65,000 maximum, $5,000 earned-income cap) and the page 3 military retirement exclusion ($17,500, plus the additional up to $35,000 with Georgia earned income above $17,500). Line 14 feeds Form 500 line 9 (tested end to end: AGI 90,000 with -45,650 gives tax $1,679). Refused: part-year/nonresident prorated exclusions. Not built: the disallowed-state-tax formula for donation credits, pass-through entity-tax adjustments (PTEADD/PTEDED), the other-state credit worksheet.

V1-GA600S-BLOCKED. **Georgia Form 600S (S corporation) not built**: the 2025 IT-611S booklet holds instructions only, not the printed form's line numbers, and the 2025 Form 600S is served only as an online fillable app (apps.dor.ga.gov FillableForms), with no downloadable PDF at any dor.georgia.gov URL I could find. The booklet describes the single gross-receipts apportionment factor and the 80% NOL limit but does not state ratio rounding, so I did not build a partial ratio calculator. Needs the printed 2025 Form 600S (and 600) PDF placed in the reference folder.

V1-MS84401. **Mississippi 84-401 Tax Credit Summary built** (`state_ms_credit_summary`, 3 tests): row arithmetic (G = B + C + D - E - F), Part I franchise credits (codes 16, 19, 50, 60) and Part II income credits, totals for lines 1-4 that feed Form 84-105 lines 3 and 7. Credit used above what is available is refused, as are repeated codes and more than three Part II rows. Judgment call: the form marks codes 11, 12, 41, 44 and 50 "carryover not available"; I read that as meaning column D must be zero and any unused balance must be shown as expired in column F (a non-zero column G is refused). That reading is not stated in so many words, so it needs a check against the Form 84-100 instructions before a client relies on it. Not built: the per-credit limits, percentages and expiry rules (about 40 credits, each described separately in the instructions); they are entered as the caller supplies them. **Owner confirmed 2026-12-22 that the current reading is correct; the calculation was not changed.** Code: `taxora/state_ms_credit_summary.py` (`compute_84_401`); tests: `tests/test_state_ms_credit_summary.py` (3 tests, which need `TAXORA_STATES=1` because the Mississippi workpaper is inactive in v1.0). Closes only if the Form 84-100 instructions are later re-read and disagree.

V1-MS84161. **Mississippi 84-161 built** (`state_ms_pte_credit`, 3 tests): entity rows (up to ten on page 1, more on additional pages), totals for lines 1-3, credit limited to net income tax due (line 5 = lesser of 3D and line 4), excess credit (line 6). Source pinned in `data/ms-2025-sources-sha256.json`. Not built: matching the Mississippi K-1s and the carryover of excess credit to a later year.

V1-8990-AUDIT. **Form 8990 audited against the pinned sources (2026-12-17), no change needed.** Re-downloaded `f8990--2025.pdf` and `i8990--122025.pdf`; both SHA-256 values match the pins cited in `business_interest_8990.py`. Checked: Part I lines 1-31 structure (5 = 1-4; 16 = 7-15; 21 = 17-20; 22 = 6 + 16 + 21; 26 = 30% of 22; 29 = 26 + 27 + 28; 30 = the smaller of 5 and 29; 31 = 5 - 29, floored at zero), floor plan financing interest included on line 20 and line 28, adjusted taxable income floored at zero (the CFC-group exception is outside the module), the $31 million small business gross receipts limit, and the 2025 depreciation/amortization/depletion add-back on line 11 (the instructions say ATI is computed with those deductions only through 2024). Not re-audited: Part II partnership pass-through lines 32-44 and Schedules A/B (covered by the existing `_part2` and `_schedules` modules and their tests); CFC group and applicable CFC rules remain out of scope.

V1-FIELDMAP-3. **Four more generated field maps visually checked (2026-12-17):** Schedule 3 (page 1), Schedule F (pages 1-2), Form 6251 (pages 1-2) and Form 8960 (page 1). Each map's labels were filled into the fields, rendered, and inspected by eye; every label landed in its own printed line box. Line 6e of Schedule 3 is printed "Reserved for future use" and is mapped but must not be filled. `tests/test_field_map_generated.py` now serves these forms and still refuses unreviewed pages; the two tests that used Schedule 3 as their "unreviewed" example now use Form 4797. Still geometry-only (refused by default): Forms 3800, 4562, 4797, 8825, 8949, 8990, 8995, 8995-A, 1065 Schedule D and K-1, 1120 Schedule D, 1120-S Schedule K, Schedules B, C (checked page list incomplete), D and E on the 1040 side where the page list does not yet cover every page. Table-style forms still need hand mapping.

V1-FIELDMAP-4. **Schedule C, Form 4562 and Form 8990 field maps visually checked (2026-12-17):** Schedule C pages 1-2 (lines 1-32b, 35-42, 48), Form 4562 pages 1-3 (only the single-amount lines: 1-5, 7-17, 21-23b, 25, 28, 29; its table rows and lines 43-44 are unmapped and refused), Form 8990 pages 1-2 (lines 1-42; page 3, Schedules A and B, was not inspected so it stays refused). Still geometry-only: Forms 3800, 4797, 8825, 8949, 8995, 8995-A, Schedules B, D and E (1040), 1065 Schedule D and K-1, 1120 Schedule D, 1120-S Schedule K.

V1-FIELDMAP-5. **Schedules B, D and E field maps visually checked (2026-12-17).** Schedule B: lines 2, 3, 4 and 6 only. Lines 1 and 5 are payer lists, and their mapped field was only the first row's amount, so I moved them to `refused` rather than serve a total in a row field. Schedule D pages 1-2: lines 4-7, 11-16, 18, 19, 21 (the table lines 1a-3 and 8a-10 are unmapped). Schedule E pages 1-2: total lines only; lines 3-20 map to the property A column, so a return with properties B or C cannot use this map for those columns yet. Still geometry-only: Forms 3800, 4797, 8825, 8949, 8995, 8995-A, 1065 Schedule D and K-1, 1120 Schedule D, 1120-S Schedule K.

V1-PDFFILL-BUG. **Fixed a real bug in the PDF filler (2026-12-17).** `taxora/pdf_fill.py` (and `scripts/fill_check.py`) addressed fields by leaf name (`f1_99[0]`). Some IRS PDFs repeat leaf names under different parents; Form 8825 has `Line14[0].f1_99[0]` and `Line19[0].f1_99[0]`, so a line 19 amount was also written into line 14's box. Found when a check render showed "19" in the line 14 row. Both now use the fully qualified name. Regression test: `test_duplicate_leaf_names_are_filled_independently` fills lines 14 and 19 of Form 8825 with different values; I confirmed it fails under the old leaf-name code (999 in both boxes, 111 missing) and passes now. A new test also asserts that no two mapped lines on a page share a field, and that Form 8825 is the only map with a repeated leaf name. Exposure before the fix: I scanned every generated map and every PDF field inventory; only Form 8825 had a collision, and it was geometry-only (refused by default), so no visually checked form could have printed a wrong box. Anything filled through the older hand-written fillers (`form1065_pdf`, `hoa_pdf`, `form1118_*_pdf`, `form709_field_map`) was not part of this scan and has not been checked for leaf-name collisions.
V1-FIELDMAP-6. **Forms 4797, 8995, 8995-A and 8825 field maps visually checked (2026-12-17).** 4797 pages 1-2 (page 2 lines 20-35 map to the first column only), 8995 page 1 (lines 2-17), 8995-A page 1 (lines 2-16, first column only; page 2 not inspected), 8825 page 1 (lines 2a-23, property A column only; lines 15 and 16 are printed "Reserved for future use" and must not be filled; page 2 not inspected). Still geometry-only: Forms 3800 and 8949, 1065 Schedule D and K-1, 1120 Schedule D, 1120-S Schedule K. Form 8949's render showed no mapped lines on page 1 (a table form), so it needs hand mapping.

V1-PDFFILL-BUG-SCAN. **Follow-up scan of repeated leaf field names in the official 2025 PDFs (2026-12-17).** Scanned all 31 PDFs I have. Repeats within a page exist only in: Form 8825 (`f1_99[0]`, mapped lines 14 and 19; fixed by full-name addressing), Form 1040 page 1 (checkbox leaf names `c1_8[0]` and `c1_8[1]`; not in the text-field map, but any future checkbox filling must use full names), and Form 1120-S Schedule K-2 page 7 (`f7_121[0]`; not mapped). Form 1065 has none, so `form1065_pdf` (which matches widgets by `/T`) is not exposed. NOT checked: the Form 1120-H template behind `hoa_pdf` and the Form 1118 templates behind `form1118_*_pdf` and `form709_field_map`; those PDFs are not in the working folder, and those fillers match by leaf name. Before relying on them, scan their templates for repeated leaf names or move them to full-name addressing.

V1-8829. **Form 8829 built and rounded to whole dollars** (`form8829_home_office`, 12 tests; f8829--2025 and i8829--2025 pinned in `data/irs-v1c-sources-sha256.json`). Lines 1-44 for one home and one business. **Owner decision 2026-12-22: round to the nearest dollar.** Every dollar amount (entered and computed) is rounded half up to the whole dollar with exact Decimal. The basis is the Form 1040 instructions' "Rounding off to whole dollars" rule (drop under 50 cents, raise 50 to 99 cents); the 8829 instructions print no rounding rule of their own. Percentages keep their precision: line 3 to 0.01%, line 6 to three decimals, line 7 to 0.01%, line 41 as printed. Tests check hand-computed half-dollar cases (line 13: 3,330 x 15% = 499.50 gives 500; 3,323 x 15% = 498.45 gives 498; line 24 gives 500; line 40: 10 x 15% = 1.50 gives 2) and entered cents (2,000.50 gives 2,001). Lines 8, 10, 11, 16, 17 are entered (Schedule C line 29 adjustments and the Line 11 Worksheet SALT iteration). Not built: daycare areas used only partly for business, the simplified method, Form 4562 line 19j additions, Form 4684 casualty math.

V1-8839. **Form 8839 built** (`form8839_adoption`, 8 tests; f8839--2025 and i8839--2025 pinned). Part II (refundable $5,000 per child, phase-out, Credit Limit Worksheet, carryforward worksheet with the 2020 bucket expiring) and Part III. Built 2026-12-24 (2 tests): more than three children (totals over all of them; `forms_8839` says how many forms to attach) and the Exclusion of Prior Year Benefits Worksheet for a foreign child final in 2025 with employer benefits (`benefits_before_year` entered; 2025 only). Refused: foreign child not final. MAGI worksheets are entered. Line 31's amount for Form 1040 line 1f is now floored at zero, as the form says ("if more than zero").

V1-4137-8919. **Forms 4137 and 8919 built** (`form4137_unreported_tips`, `form8919_uncollected`, 7 tests; 2025 PDFs pinned). Wage base $176,100, 6.2% and 1.45%. 4137 line 8 and line 5 are entered; 8919 line 8 takes Form 4137 line 10. Not built: the 50% unreported-tip penalty, Form SS-8, Form 8959 Additional Medicare Tax.

V1-1118-WIRE. **Form 1118 now feeds Form 1120 Schedule J line 5a** (`schedule_j(form_1118=...)`): line 5a = Part III line 10, double entry refused, U.S. tax above line 4 refused. VERIFIED 2026-12-22 with the pinned references/ present: 123 tests pass (Form 1118 suites, `tests.test_form1120_form1118_wiring`, Form 1120 return and PDF tests); the hand-check of PAS line 10 = 6,300 is in COMPLETION_CHECKLIST 7.1b. Form 1118 Schedule K still relies on the 2018 Schedule K and its instructions (pinned; the 2025 Form 1118 instructions still reference them).

V1-STORAGE2. **Storage schema v2** (`storage.py`): audit log persisted and chained inside the .taxora file; `create(synthetic=False, acknowledge_unencrypted=True)` now allowed because the owner decided v1 may hold real data without encryption (encryption is v1.1); v1 files migrate on first open (rename-copy-drop of the client table, audit_log added, one migrate_schema entry). A broken audit chain makes the file refuse to open. Full suite: 4,137 tests, 0 new failures vs the 161 baseline.

V1-BONUS-ELIG. **Bonus depreciation eligibility** (`bonus_depreciation.special_allowance_rate`, 3 tests): qualified kinds, recovery period over 20 years, ADS, same-year disposal/conversion, election out, listed property at 50% or less, reuse and recycling 50%, specified plants (100%, 40% by election). Qualified production property (section 168(n)) is NOT built - the instructions list it without a rate. The module is not yet called by the Form 4562 chain; wiring it into the asset input is open.

V1-SCREENS. **Entry screens for every checked form** (`form_screens`, 5 tests): one section per visually checked page, one field per mapped line in printed order, 641 captions read from the pinned PDFs (`scripts/build_captions.py`, `data/pdf_captions/*.captions.json`). Captions are a reading aid: about 60% of mapped lines have a clean caption; the rest show 'Line N'. Two-column schedules (Schedule C expenses) lose captions rather than show a neighbour's. `print_values` turns screen values into the print set input. **Print set** (`print_set`, 4 tests): primary form then attachments in printed Attachment Sequence order. Forms with no printed sequence number sort after the numbered ones; the IRS gives no order for them.

V1-WSVIEW. **Preparer workspace window** (`taxora/ui/workspace.py` over `taxora/workspace.py`; open with `python -m taxora --preparer-window`, set TAXORA_FORMS_DIR to the folder of official PDFs or use Settings). Screens: Clients, Forms (every checked form, scrolling entry screen, Ctrl+S), Problems (jump to the field), Print (forms, government/client/preparer copy, PDF), Backup (encrypted backup and restore with a key file), Audit, Settings. The controller is tested headless (7 tests) and the view is wiring-tested against it with Tk stubbed (3 tests). **NOT verified: how it looks or behaves in a real Tk window** - this container has no Tk, so there are no screenshots. Run it on Windows before judging the UI.

V1-K1MAP. **Schedule K-1 (Form 1065) field map built and visually checked** (`scripts/build_k1_map.py`, 88 fields). Boxes 1-10, 12 and 21 are single amounts (`p1:<box>`); boxes 11, 13-15 and 17-20 are code/amount rows (`p1:<box>.<row>.code|amount`); Part I/II header, J, K1, L and N fields use their printed letter. Not mapped: check boxes (text fields only). Form 1120-S K-1 (`1120ssk1`) and Form 8949 maps are still unbuilt.

V1-K1SMAP. **Schedule K-1 (Form 1120-S) field map built and visually checked** (`scripts/build_k1_1120s_map.py`, 104 fields): boxes 1-9 and 11 single amounts, boxes 10 and 12-17 code/amount rows, Part I/II header and G/H/I fields. Check boxes are not mapped. Form 8949 map is still unbuilt.

V1-8949MAP. **Form 8949 field map built and visually checked** (`scripts/build_8949_map.py`, 188 fields, both pages): eleven rows with columns (a)-(h) per page (`p<page>:r<row>.<col>`), line 2 totals for (d), (e), (g), (h), and name/SSN. Not mapped: check boxes A-I/J-L and the shaded column (f) total. All three K-1 and 8949 maps are now visually checked, so no geometry-only map remains. Entry screens gained a `text` field kind (names, dates, codes, percentages, share counts; one line, 120 characters) and `form_screens.is_text_line` decides which printed boxes are text. Note: entering more than 11 transactions needs more than one 8949 page; the print set does not yet repeat the page for overflow rows.

V1-CHECKBOX. **Check boxes print.** `pdf_fill.fill_form` now fills mapped check boxes: value "X" draws two crossing strokes inside the widget rectangle (no font), "" leaves it clear, anything else is refused. Mapped and rendered for Form 8949 (A-L), Schedule K-1 (1065: final, amended, D, G, H1, H2, I2, J, K2, K3, M, 16, 22, 23) and K-1 (1120-S: final, amended, 14, 18, 19). Check boxes on the other 25 forms (1040 filing status, Schedule C accounting method, Form 1065/1120/1120-S page 1 and Schedule B, and so on) are still unmapped; `scripts/add_checkbox_keys.py` shows the pattern.
V1-8949PRINT. **Form 8949 continuation sheets** (`form8949_print.sheets`): rows grouped by box, 11 per page, per-page line 2 totals, short-term page paired with long-term page; `print_set` takes a list of value dicts for a repeated form and records an `instance` number per copy. Not built: aggregate reporting (Schedule D 1a/8a), wash-sale code lookup, wiring the sheets into the workspace Print screen.

V1-CHECKBOX-ALL. **Every check box on the 28 visually checked pages is now mapped** (`scripts/add_all_checkboxes.py`, 313 boxes): key `p<page>:cb<n>` counts the unmapped buttons of the page in reading order; the caption ("Check box n: <printed words on the row>") is machine-read and advisory, and a bare Yes/No gets the question text from the left of the same row. Radio groups whose buttons share one field name are keyed `name#on-state`, so each button prints on its own (checked on the 1040 filing status). Visually confirmed: all boxes on 1040 page 1, Schedule C page 1 and Form 8949/K-1 renders. Not hand-verified: the meaning of each machine-read caption on the other pages (the box lands in its printed box by construction; the caption text may be a fragment). Review captions before relying on them.

V1-SCHL. **Schedule L, M-1 and M-2 field maps** for Forms 1065 (page 6), 1120 (page 6) and 1120-S (pages 4-5), plus the 1065 Analysis of Net Income line 2: Schedule L by grid key `L<line>.<a-d>` (`scripts/build_grid_map.py`), M-1/M-2 and the Analysis by reading-order keys `m1_<n>`, `m2_<n>`, `an2_<n>` with printed-word captions (`scripts/add_region_fields.py`). Every key was rendered into its printed box and inspected. Screens treat the positional keys as one-line text (a dashed line may hold an itemization or an amount), so the entry screen does not validate them as money. Shaded Schedule L cells are still fillable widgets (the IRS shades cells that normally stay blank, e.g. columns (a)/(c) on lines without sub-lines); callers should leave them empty. 1120 Schedule C, K and other pages of 1120/1065 are still unmapped.

V1-PAGEFIELDS. **All remaining pages of the 28 mapped forms now have a map**: 1065 pages 2-4 (Schedule B), 1120 pages 2, 4, 5 (Schedules C, K), 1120-S page 2 (Schedule B), Form 3800 pages 3-9, 8825 page 2, 8990 page 3. Text fields keyed `p<page>:w<n>` in reading order with printed-word captions (`scripts/add_page_fields.sh`); their check boxes (Yes/No answers, 163 added) use the `cb<n>` keys. The positional keys are text on screens. Visually inspected by rendering each key label; captions are advisory. Form 8995-A page 2 stays unreviewed on purpose (a test uses it as the unreviewed example). Pages of unmapped forms (everything outside the 28) have no map.

V1-NEWFORMS. **34 more forms mapped for printing and screens** (`scripts/onboard_form.sh`): Schedule 8812, 1116, 1120-H, 2210, 2441, 4137, 4684, 4868, 4952, 5695, 6252, 7004, 8283, 8396, 8582, 8606, 8615, 8801, 8814, 8824, 8829, 8839, 8863, 8864, 8880, 8888, 8908, 8911, 8919, 8933, 8936, 8941, 8959, 8962. Printed line numbers by geometry, every other text box `p<page>:w<n>`, every check box `p<page>:cb<n>`; every page rendered and inspected. 1040-ES stays geometry-only (its render fails on a button without an appearance stream; not inspected). Attachment sequence numbers read from each form's header and added to the print order.
V1-ALLWIDGETS. **Every text box on the checked pages of the 28 earlier forms is now keyed** (`scripts/add_missing_fields.py`): names, SSNs, addresses, dates and code boxes as `p<page>:w<n>` with a caption from the printed words beside or above the box. Line keys promoted from w keys only where one widget carried a bare line number (1040 line 11a, Schedule 1 line 8m, 4562 43/44, 4684 38a/38b/47/50/51, 8615 12a, 8933 3g, 6251 2m, 2210 19); table forms (3800, 8919, 8990 tables) and payer lists were left as w keys on purpose.
V1-CALCPRINT. **Calculation results print** (`print_from_calc.entry_values`, `Workspace.apply_calculation`): any module result with line keys ("line6a", "6a" or a nested "lines") lands on the matching printed line of a checked page; keys that did not print (memo amounts, flags, lines with no box such as 8829 lines 12a/12b/23a/23b) are returned, not dropped. Ratio lines (8829 3, 7, 41) print as given; any other value with more than two decimals is refused. `Workspace.set_print_instances` carries Form 8949 sheets and per-partner K-1s. Not wired: per-student/per-property tables, composite decimal boxes (a ratio split across two widgets), and Form 1065/1120/1120-S/990 returns that still use their own older print models (`form1065_print`, `form1120_print`, `form1120s_print`).

V1-4562-LATER. Form 4562 Part V for listed property placed in service before 2025 (later recovery years) is not built. It needs prior-year depreciation history as input (basis after earlier deductions, the MACRS year, and the Table 1-4 limit for the year placed in service); the Table 2 text in the 2025 instructions extracts as interleaved columns, so the limits must be read from a render before they are pinned. Section C (employer exceptions) is yes/no data capture only. Next loop item.

V1-FORMLIB. **Form library** (`taxora/form_library.py`, 7 tests + workspace test): blank official PDFs are found, verified and, if missing, fetched one way. Each field map pins the template SHA-256 and IRS URL; a template is used only if its hash matches. Sources: bundled (installer copies verified PDFs on first run, `scripts/fetch_form_library.py` builds the bundle and fails the build on any missing or mismatched form), import (Settings, any folder, files matched by hash and renamed), download (pinned IRS https URL, kept only on a hash match). The library folder defaults to `<workspace>/Form Library`; print refuses with a message naming the missing forms. A mismatch on download means the IRS posted a new revision at the same URL and the pin must be reviewed. 63 of 63 pinned templates verified against the pins here. State forms and the Dec 2024/2026 revisions that are not pinned are not in the library. The PDFs are not committed to Git (`/data/form_library/` is ignored); the installer build must run the fetch script first (not yet added to `packaging/build_windows.ps1`).

V1-UIDRIVE. The Tk workspace was run for the first time under a virtual display (Python 3.12 with python3-tk and Xvfb, scripted: create client, open via the client tree, forms screen, enter value, save, print, import library, all screens render). Found and fixed: switching screens wrote every widget back and overwrote values that arrived another way (a calculation result, an import) while the screen was open; it now writes back only fields the preparer changed (`tests/test_ui_entry_flush.py`, needs Tk). Fixed 2026-12-18: the entry boxes were laid out beyond the right edge of the window (x=1344 in a 1240-pixel window) so a preparer could not see where to type; the scroll area now follows the visible width and captions wrap, and a caption that already names its line is no longer repeated (`tests/test_ui_entry_flush.py::test_entry_boxes_stay_inside_the_window`). Still unreviewed by eye: overall layout and polish (many captions are plain `Line 1a` because they are machine-read; some start with a stray letter, e.g. `b Taxable interest`); the owner will give UI instructions. Not run on Windows.

V1-CHECKFIX. **Printing bug fixed:** on a page that had both text values and several check boxes, only the first X was drawn (the later check boxes were lost when the text fields were flattened after the X strokes were added). `pdf_fill.fill_form` now draws the check boxes first. Regression test `tests/test_pdf_fill_checks_with_text.py` renders Form 1040-ES page 8 and counts dark pixels in each box; it fails without the fix. Earlier visual checks filled check boxes without text on the same page, so they did not catch this; any printed set made before this fix may have missing check marks and should be reprinted. Form 1040-ES pages 8-11 are now visually checked (the pay-online LinkActivator buttons are deliberately not mapped); pages 1-7 and 12 are instructions with no fields.

V1-INSTALLER. The installer spec had `datas=[]` and entered through `taxora/__main__.py` as a script. A Linux PyInstaller build of the spec (Python 3.12 venv with Tk; the real build is Windows) showed two release blockers, both fixed: (1) the frozen app crashed with "attempted relative import with no known parent package", so `packaging/taxora_launcher.py` is now the entry point; (2) no run-time data was bundled, so printing and the entry screens would have had no field maps, captions or attachment sequences. The spec now bundles `data/pdf_field_maps`, `pdf_captions`, `pdf_print`, `form_library` and the three state tax tables, and lists the tkinter modules as hidden imports. `build_windows.ps1` runs `scripts/fetch_form_library.py` first and stops if any form is missing or its hash differs (run live against the IRS here: 63 of 63 downloaded and hash-verified). Verified on Linux: the frozen `--preparer-window` ran under Xvfb with no traceback and copied all 63 verified PDFs into the new workspace's Form Library on first run. NOT verified: the Windows build itself (D: drive rule, pyinstaller on Windows, the .exe), the P: workspace rule on Windows, antivirus or signing, and a real print from the frozen app. Also fixed: with no flags the app opened the older 1120-H window and kept client files in `.artifacts/clients` (a frozen app's temporary folder); it now opens the preparer workspace by default (`--demo` still opens the old window), and the default client folder is `P:\Taxora` on Windows or `~/Taxora` in an installed app (`tests/test_default_launch.py`).
V1-CHECKSCAN. `tests/test_pdf_fill_all_checkboxes.py` renders every page that has check boxes on all 63 mapped forms with text and X marks together and confirms every X appears (783 boxes, 35 s; 707 failed before the draw-order fix, 0 now).

V1-CAPTIONS1040. Form 1040 page 1 header lines (names, SSNs, address, filing status, digital assets, dependents 1-4 with their check boxes) now have hand-written captions from the rendered form (`data/pdf_captions/1040-2025.overrides.json`, merged over the machine-read captions by `form_screens._captions`; `build_captions.py` does not overwrite it). Before, a preparer saw "Page 1 field 14" and "Check box 8". Other forms and 1040 pages 2+ still use machine-read captions, and the dependent table's left-hand box (cb20) and the lower page 1 check boxes keep theirs. The Settings screen's PDF folder field is now labelled optional (the Form Library is the default).

V1-K1PRINT. **Per-partner Schedule K-1 printing built** (`k1_print`, `Workspace.set_k1_from_allocation`, Print screen button "Load partner K-1s"). Boxes come only from a reviewed partnership allocation workpaper; plain boxes and coded rows (11, 13-15, 17-20) print, with Item L reconciled. Not built: boxes 16, 22, 23 and Items D, G, H, J, K, M, N (enter on the K-1 screen); 20Z statement-only entries; the 1120-S K-1 has no loader yet. `Workspace.forms()` now counts print-instance lines, so Form 8949 sheets and K-1s appear on the Print screen's list (before this, a form with only instances was not listed). The older `form1065_print`/`form1120_print`/`form1120s_print` models stay as text previews; PDFs go through `print_from_calc` and the field maps. The Print screen loader has been driven only under Xvfb with the dialogs patched, not by a person in a real window.

V1-CAPFIX-1040DEP. Found while captioning the rest of Form 1040 page 1: the earlier hand-written captions for the dependents table labelled w35, w39 and w43 as "Dependent 2/3/4: first name". On the printed form those boxes are Dependent 1's last name, SSN and relationship (rows are first name, last name, SSN, relationship; columns are dependents 1-4). Corrected, and a regression test pins all four rows. Printed values were never affected (they go by the map key, not the caption), but a preparer reading the old labels would have typed into the wrong box. Other hand-written caption files were assigned from renders and box positions the same way; spot-check any table-style form against its render before client use. 1040 line 7b has one entry box at the end of the line whose purpose is not stated by the form text I read; its caption says so.

V1-CAP3800. Form 3800 pages 3-9 (1,872 table boxes) were captioned by a generator, not by hand: each box's row and column were read from its position against the printed row labels and column headings, and the "shaded on the form; leave blank" flag was read from the blank form's pixels. Checked visually: three test values (Part III line 1d column (e), line 1zz column (g), line 2 column (j)) landed in the matching printed cells, every "Reserved" row came out fully shaded, and the row counts match the printed rows on every page. Not checked cell by cell: Part V's lower table column names ((f)(2) through (k)) were read from the printed headings but not individually filled and viewed. Page 8 column names for the credit-transfer columns should be confirmed against the Form 3800 instructions before relying on them for a transfer election.

V1-SCORPK1. Schedule K-1 (Form 1120-S) printing (taxora/k1_print.py scorp_k1_instances, Workspace.set_scorp_k1_from_allocation, and the Print screen's "Load K-1s" button, which now takes either allocation type). Built from the reviewed S-corporation allocation workpaper: boxes 1-4, 5a, 5b, 6, 7, 8a, 9 and 11, and Schedule K lines 16a-16e as box 16 rows A-E (zero amounts skipped). Refused: a workpaper whose controls did not reconcile, one that lists unhandled Schedule K items, an unknown shareholder, or a header line that is not a mapped text, check or loan-amount line. Checked by filling a synthetic K-1 and viewing it: boxes 1, 4, 5a, 5b, 11, box 16 rows A/C/D, items A, B, E, F1, G and the Final box all landed in their printed boxes. Not built: boxes 8b, 8c, 10, 12, 13, 15 and 17 (the allocation workpaper does not allocate them, so enter those on the K-1 screen), items D, H and I are taken from the headers you pass (G too), and the Tk button has not been clicked in a real window. The box 16 code letters follow the Schedule K line letters as printed in the 2025 Form 1120-S and as already used in form1120s_print.py; the K-1 instructions PDF was not in this session's reference set, so the code list was not re-read from it.

V1-4562-LATER (updated). section_a_later() now figures Part V column (h) for listed property placed in service 2004-2024 (MACRS or ADS,
passenger automobile limits from Tables 2-4 of the 2025 instructions, read from the rendered pages 15-16). Still refused: changed business-use
percentage, MACRS property whose qualified use fell to 50% or less (recapture), property placed in service before 2004, and a limit that is
already used up by section 179 plus the special allowance. The Table 2-4 amounts were read from images; re-check them against the PDF before client use.

## 2026-12-19 update (remaining-work pass)
- K-2: added Part III Sections 1, 2, 3 and 5 (`taxora/k2_part3_factors.py`), Part V (`k2_part5.py`) and Part VI (`k2_part6.py`), with partner K-3 splits that tie to K-2 and Form 1065 return wiring. K-3 Part III column assumptions corrected to the printed 2025 form. Still open: K-2 Parts IV and VII-XIII, Part III Section 4 other detail, K-3 Parts VII/VIII remaining lines, tested-income/section 960(d), printed K-2/K-3.
- 1041: ESBT NIIT (Form 8960 lines 18a-21) in `form1041_schedule_g.niit_esbt`; K-1 coded boxes 9, 12, 13, 14 allocated and integrated into `form1041_k1_direct_boxes` and `form1041_return`. Still open: ESBT S-portion qualified dividends/capital gain maximum tax, Schedule I line 14b, separate-share rule, carryovers, PDF printing.
- 990: `form990_schedule_o.py` explanation builder added (not yet integrated into a return/PDF path). Schedules J and L and full return assembly remain open.
- 706/709: `form706_return.py` and `form709_return.py` assemblers added; Schedule P still has no 2025 source; printed PDF output remains open.
- 1040-NR / 8804: line 1k ties to Schedule OI item L; India student line 12 deduction; Form 8804 Schedule A Part IV adjusted seasonal method (`form8804_schedule_a_part4.py`). Form 8813 remains unbuilt because the 2025 form/instructions are not served (404); Schedule P Part II lines 8, 9 and 17 are wired to lines 7a and 8; other routed lines refused (N-1; 2026-12-22); Schedule A line 1b phase-down built 2026-12-21.
- 1120 foreign tax: reviewed Form 1118 result wired to Schedule J line 5a and print citation (`tests/test_form1120_form1118_wiring.py`). Full A/B/H/K workpaper path, Schedule C line 3 and other dividend classes, corporate 8611 recapture computation and Form 4626 Part II line 9 remain open.
- States: Virginia Form 760 lines 19-36 added. State PDFs locally cover AL, FL, GA, MS, NC and VA; KY 740, OK 511, GA 600/600S and AL 20C/BPT remain unobtainable.
- Printing: `form1120s_pdf.py` and `form1120_pdf.py` official PDF sets plus `print_set.build_return_set` required-attachment checks. 1120-S/1120 M-1/M-2 placement is done; 1120 Schedule C, K and M-3 are placed in the 1120 official PDF set as of 2026-12-21. Remaining: 1040 visual render review and other unmapped forms.
- Autosave/revisions: storage API added; Tk UI wiring not verified. Version is 1.0.2 and the installer spec is `packaging/taxora-1.0.2.spec`.
- Diagnostics/captions: headless error-to-screen target resolution is complete for mapped forms; rendered caption checks are in `tests/test_render_caption_checks.py`; visual readability and HOA screen remain open.

## 2026-12-19 state and local update
- Alabama Form 40 lines 18-35, North Carolina D-400 lines 20-34, West Virginia IT-140 lines 11-28, South Carolina SC1040 lines 16-34, Mississippi Form 80-105 page 2 lines 38-66, Georgia Form 500 lines 32-46 and Florida F-1120 lines 14(a)-(d)/16(a)-(b)/18-19 are built with focused tests.
- Still open: Alabama Form 40 income lines 1-9 and schedule calculations; NC schedules and credits; WV Schedule M/IT-210/Schedule UT; SC Schedule NR/credits; Mississippi source schedules; GA Schedule 1/3, UET and corporate 600; FL Schedules I-V/R/apportionment. Kentucky 740, Oklahoma 511, Georgia 600/600S and Alabama 20C/BPT sources remain unobtainable (HTTP 403/404 or no printed PDF).

## 2026-12-19 UI/UX, printing, import, review, security, distribution and practice update
- UI/UX Pro Max: pinned MIT skill is in `.claude/skills/ui-ux-pro-max`; the existing project design system is `design-system/taxora/MASTER.md` with `pages/preparation.md`. The review workspace (`return_review.review_workspace_model`) and practice view model follow it. The skill's archive wrapper could not be rerun because the pinned ZIP is not in this workspace.
- Printing: `form1040_pdf.py` official PDF set added; 1065 official PDF exists but cross-form assembly into `build_return_set` remains open; 1120-S/1120 M-1/M-2 placement and 1040 visual render review remain open.
- Import: `prior_year_rollover.py` and `data_import.py` added (W-2, 1099-INT, 1099-DIV, trial balance; review proposal boundary). No Tk wiring, no `.taxora` direct read, no PDF/XLSX extraction.
- Review gate: `filing_readiness.py` and `return_review.py` added; not yet wired into package assembly, print sets or Tk.
- Security/firm use: `firm_access.py` and `autosave.py` added; no persistent user database or Tk wiring; encryption remains v1.1 and not default-on.
- Distribution: support bundle, update manifest verifier and release check added; Windows build/signing and installed update flow not run here.
- Practice management: `practice.py` headless model added; no persistence or Tk wiring.


## 2026-12-19 missing-feature research pass
- Closed: Form 1125-A/1125-E maps and PDF fill attached to the 1120 and 1120-S sets (`data/pdf_field_maps/1125a-2025.json`, `1125e-2025.json`, `form1125a_pdf.py`, `form1125e_pdf.py`); Form 1120-S page-5 Schedule M-1/M-2 verified map keys and printing (`form1120s_pdf.py`); Form 1120 Schedule M-1/M-2 printing (`form1120_pdf.py`); Form 1065 official PDF set assembly (`form1065_pdf.build_1065_pdf`); Alabama Form 40 income lines 5a-10; Georgia other-state tax credit worksheet (`state_ga_other_state_credit.py`, not yet wired to Form 500 line 18); `.taxora` read-only open plus prior-year extraction (`ClientStore.open_readonly`, `data_import`); Form 1040-NR Schedule A validation into line 12; persistent firm directory (`firm_directory.py`) and practice desk store (`practice_store.py`).
- Closed 2026-12-21: 1120 Schedule C/K/M-3 PDF maps and placement; Form 1065 statement pages and attachment value builders; no document table in `.taxora` (PDF/XLSX extraction remains out); filing readiness not wired into print sets or Tk; no authentication/password hashing; firm/practice files not encrypted and no Tk screens; Georgia other-state worksheet wired into Form 500 line 18 through `other_state_credit_inputs` (2026-12-21); all items listed in `docs/missing-features-research.md`.
- Verification: new and updated focused suites passed (print/map/screen 95 OK, 2 skipped; state 320 OK, 1 skipped; import/NR/storage 54+58 OK; firm/practice 64 OK). Full-suite result: see PROGRESS.md 2026-12-19 third pass entry.


## 2026-12-19 tax year 2024 update
- Added: official 2024 source pins (198 PDFs, `data/irs-2024-pdf-sha256.json`), 2024 year rules and generated 2024 tax table/EIC table, 2024 paths in regular tax, AMT, standard deduction, Schedule SE, NIIT, Form 8863, Schedule 8812, EIC, Section 179, bonus depreciation, listed property, Form 4562 Part VI/Section C, Form 4797 Part III/IV, `form1040_from_data(tax_year=2024)`, 26 2024 field maps, and 2024 Form 1040 / 1120 / 1120-S / 1065 chains, return sets and official PDF sets.
- Still open for 2024: every state return; niche federal returns (1041, 990 family, 706/709, 1040-NR, 8804/8805, BBA, K-2/K-3, 1118); 1040 Schedule A and Schedule D/capital paths, Form 8889, Form 8995-A above threshold, 2024 Schedule D Tax Worksheet, Schedule EIC 2024 filer/child tests; 2024 varying-interest and interim-closing partnership allocations, special allocations, section 704(c), property distributions, Form 8825, Schedule D for 1065 and Form 4562 for 1120-S; 1065 Schedule B pages 2-4 and 1120-S page 2 maps; review (text) PDFs for 1065/1120-S (still 2025); 2024 check boxes/headers incomplete on several maps; historical years before 2024. Full list: `YEAR_2024_STATUS.md`.

## 2026-12-21 future-work pass
- Georgia Form 500 line 18 can now be computed from the reviewed page 34 other-state credit worksheet (`other_state_credit_inputs`); giving both the worksheet and a direct line 18 amount is refused.
- Form 1041 return set accepts `q["schedule_a"]` and sets page 1 line 13 from Schedule A line 7; Schedule B lines 4 and 5 still come from the caller's Schedule B inputs.
- Form 1040-NR Schedule A line 1b phase-down is built using Form 1040-NR line 11b ($500,000 / $250,000 MFS; 30% over the threshold; $10,000 / $5,000 floor; MFS halves the worksheet limit).

## 2026-12-21 future-work pass (batch 2)
- Form 1120 Schedule C (page 2) and Schedule K (pages 4-5) are mapped and filled in the official PDF set from the calculated Schedule C and reviewed Schedule K answers/question 13. Questions 32 and unused boxes stay blank; over three 5a/5b rows raises a print error.
- Georgia Form 500 line 9 accepts `schedule1_inputs` and computes Schedule 1 line 14; giving both a direct line 9 amount and Schedule 1 inputs is refused.
- Form 1041 Schedule A/B: `q["schedule_b_from_schedule_a"]` derives Schedule B lines 2, 4 and 5 from the Schedule A result; direct/derived conflicts and incomplete inputs are refused. Direct tests added for `taxora/form1041_schedule_a.py`.

## 2026-12-21 release 1.0.2
- Version 1.0.2 adds the Track 2-6 reference and print fixes, PR #6 and PR #7 content, Form 1040-NR Schedule A phase-down, Georgia other-state and Schedule 1 wiring, Form 1041 Schedule B derivation, and Form 1120 Schedule C/K printing. Full suite: 4,988 passed, 0 failed, 19 skipped, 2,173 subtests.
- Android debug app (2026-12-21): a separate Jetpack Compose app in `android/` has a 2025 federal estimate (standard deduction only), local client list, form reference and light/dark themes. It does not file returns, fill PDFs, include credits/AMT/NIIT/state tax, or encrypt client data. The APK is an unsigned debug build; release signing and Play Store publishing remain open. The desktop app is still Tkinter; Android does not run the Python engine. JVM UI tests (Robolectric and Roborazzi) drive the app and saved 16 screens on a Pixel 7 profile at SDK 35; all were viewed in light and dark themes. A real phone or emulator check is still open.

## 2026-12-21 v1.0 scope and work tracks
- v1.0 scope: tax year 2025 federal only. State code stays in the repository but is not active unless `TAXORA_STATES` is set to a truthy value (`1`, `true`, `on`, `yes`). Default runs keep states off (`taxora/release_scope.py`). Updated 2026-12-21 (pass 2): the gate is enforced by `require_state_package(code)` at the top of 72 public functions in the 30 state compute modules and in the CLI `--la-credits` path; `start` tests switch states on only for tests that use state modules. The UI has no state screens, so there is no screen to gate.
- Missing forms and sources: the owner's working list is `docs/MISSING_FORMS.md` (205 items: 20 source PDFs, 57 federal calculation gaps, 40 forms without entry screens or maps, 7 print gaps, 51 state/DC entries, 10 part-year/nonresident gaps, 20 send-first items). State form numbers were not invented where the repo has no evidence.
- Source labels: 57 reviewed entries for Form 1040, Schedule 1, Schedule A and Schedule C (`data/field_sources-2025.json`). Some entries have no box number because the pinned source does not name it (1099-INT box for line 2b, Schedule A 8a Form 1098 boxes, and others listed in the test notes). Other forms and K-1 boxes do not have plain labels yet. The Android app does not use this map.
- Refusals: `docs/REFUSAL_AUDIT.md` now lists 4,852 refusal sites: 474 structured diagnostics, 2,130 plain `ValueError` and 2,248 other custom error raises; 227 modules still have plain refusals only. Pass 2 converted 287 sites in `hoa_passive_8810.py`, `form4136.py`, `form3800_part3_carryforward.py`, `form1120_chain.py` and `form1120_schedule_c.py`. The next largest plain modules are `__main__.py` (51), `hoa_pdf.py` (38), `form1041_return.py` (37), `form1065_chain.py` (36), `form1065_schedules.py` (32). Plain errors still show as text only unless they pass through `diagnostic_adapter`.
- Printing: Form 1120/1120-S page 1 now prints name and EIN, and Form 1120-S prints Schedule B. Still open: 1120-S K-2/K-3 check boxes on page 3; more than 4 rows on Schedule B questions 4a/4b is refused (no statement page); 1120-S and 1120 other identity fields need input-schema fields first; 2024 1120/1120-S header and Schedule B stay blank; Form 1120 PDF set does not yet attach Form 4562 when Part VI is given; Form 1040 official page layout; state printing. Updated 2026-12-21 (pass 2): Form 1065 page 1 item H(3) Other now prints from `head["H_other"]` (map key `p1:w17`). 2024 Form 1125-A/1125-E printing stays refused because the template files `f1125a--2024.pdf` and `f1125e--2024.pdf` are missing from `references/federal/irs/2024` (the 2024 maps are installed and pin the same PDF as the 2025 templates; the error message now says this). Form 1065 item K, fiscal-year dates, split address fields, direct deposit and signature/date have no reviewed inputs; Schedule B-1/B-2 have no 2025 template or map; `4562-2025.json` maps pages 1-3 only, so no Form 4562 official PDF fill exists.
- Calculation: Form 4562 Part VI amortization is now wired into the Form 1120 return (line 26) and into Schedule C (Form 1040). Schedule C adds a Part V row 'Amortization from Form 4562, line 44' that flows to line 27b/28/31 (9-row limit, double count and 2024 refused; Section C recorded). Still open: `taxora/individual_workpapers.py` (Form 1040 line candidates) does not call Schedule C, so the 1040 route is not joined; Form 4562 PDF fill of Part VI/Section C needs a verified map for those pages; Form 1040 route does not yet accept Form 4562 Section C answers.
- States: `taxora/state_residency.py` is an allocation framework only (periods, day proration, direct allocation, nonresident source income). No state return calls it yet and no part-year/nonresident state form is built. States with code: AL, AR, FL, GA, LA, MS, NC, SC, TN, TX, VA, WV (partial).
- Save icons: icons are drawn with Tk canvas items; checked with pure and mocked-Tk tests only. No visible-window check was done in this workspace (no display or Xvfb).

V1-4562PDF. **Form 4562 official PDF fill built for 2025 Part VI and Section C** (`taxora/form4562_pdf.py`; page 3 keys `p3:w1`-`p3:w12`, `p3:43`, `p3:44`, `p3:cb1`-`p3:cb10`, filled and viewed). The Form 1120 PDF set attaches it and requires it when `form4562_amortization` is in the input (`taxora/form1120_pdf.py`). Still open: page 1 and page 2 amounts can only be passed as reviewed `extra` values (no module maps `corporate_4562` or listed-property results to keys yet); Form 4562 line 43 detail rows have no printed row and no statement page; 2024 Form 4562 Part VI/Section C has no page 3 map and is refused; the Form 1065 and 1120-S PDF sets do not build Form 4562 from Part VI/Section C automatically (1120-S takes an explicit attachment). *Closes when:* those builders exist from the modules' results with tests.
V1-1040SC. **Form 1040 data path calls Schedule C and Schedule SE** (`form1040_from_data`: optional `schedule_c` supplies Schedule 1 line 3; optional `schedule_se` supplies Schedule 1 line 15 and Schedule 2 line 4; double entries refused; 7 new wiring tests plus one in `tests/test_form1040_from_data.py`). Still open: the older digest-bound `individual_workpapers.py` (`income-tax-settlement`) route is untouched and still takes reviewed line totals; QBI trade amounts and Schedule 8812 `business_profit` are entered by the preparer, not derived from the Schedule C result; Schedule SE is built by the caller from the same Schedule C line 31 (its result carries no inputs to cross-check); Schedule C's own PDF print of Part V rows is not built.
V1-GASCH3. **Georgia Schedule 3 (Form 500) part-year/nonresident built** (`taxora/state_ga_schedule3.py`, wired into `taxora/state_ga_form500.py`; inactive in v1.0 behind `TAXORA_STATES`). Judgment calls (added to `docs/DECISIONS_V1.md` item 8): line 13 is rounded to the whole dollar because the page 27 example shows 16,000 x 78.98% = 12,636.80 -> 12,637; a line 9 ratio above 100% is capped at 100% per the printed "cannot exceed 100%" words; Form 500 line 15a is floored at zero when Schedule 3 line 14 is negative (matching the full-year path). Still open: the Schedule 1 part-year/nonresident prorated exclusion is still refused; no state PDF printing; no other state has a part-year/nonresident return (F1-F5, F7-F9 in `docs/MISSING_FORMS.md`).
V1-PRINT3. **Print gaps closed in pass 3:** Form 1120-S page 3 Schedule K lines 14a/14b boxes print from the computed K-2/K-3 exception result; Form 1065 page 1 header takes an optional print-only `header_print` keyword (2025: tax-year dates, split address, item K initial/final boxes, direct deposit). Still open: the Form 1065 return input dict `q` and the CLI do not carry `header_print`, so the reviewed return path cannot set those fields yet; general partner/preparer signatures and dates stay blank; the other item K boxes have no mapped key; Schedule B-1/B-2 templates; Schedule B 4a/4b rows past four have no statement page; print set duplex ordering and page numbers (D5); Form 1040 official page layout (D6).
V1-REFUSE3. **Refusal pass 3** converted 247 plain `ValueError` sites in `__main__.py`, `hoa_pdf.py`, `form1041_return.py`, `form1065_chain.py`, `form1065_schedules.py`, `hoa_3800.py` and `form1120s_chain.py` to `diagnostics.refuse`. Audit: 4,930 sites, 721 structured, 1,918 plain ValueError, 2,291 other custom errors; 221 modules with plain refusals only. Next top plain modules: `state_ga_form500.py` 34, `hoa_form8611.py` 25, `k1_print.py` 25, `storage.py` 24, `ui_session.py` 24, `form1065_other_pass_through.py` 22, `form4136_vendor.py` 22, `state_al_form40.py` 22. The 2,291 custom `*Error` raises are a separate list, not yet converted.

## Forms 8867, 5472, 8858, 8938 for tax year 2025 (resolved 2026-12-24)

Earlier owner decision: while no 2025 revision was known, tax year 2025 used the 2026 revision copies
with a "2026 form revision used for tax year 2025 - unverified" warning. Checked 2026-12-24 against
irs.gov/pub/irs-prior: each form has an earlier continuous-use revision that the IRS used for 2025 returns
(the next revision of each is dated November or December 2026), pinned in
`data/irs-continuous-use-2025-pdf-sha256.json`:

- **Form 8867** (Rev. November 2024) with its instructions (Rev. November 2025), which cover 2025 returns;
  no November 2025 form was issued.
- **Form 5472** (Rev. December 2023) with its instructions (Rev. December 2024): "Use with December 2023
  revision of Form 5472".
- **Form 8858** (Rev. December 2024) with its instructions (Rev. December 2024): "Use with the December
  2024 revision of Form 8858".
- **Form 8938** (Rev. November 2021) with its instructions (Rev. November 2021).

Taxora computes nothing inside these forms; the 2025 returns only count or flag them (Form 1040 EIC, Form
1120 Schedule K question 7, Form 1065 Schedule B lines 13a and 20), so the warning is no longer shown and
the coverage registry names the 2025 revision. Still open: no PDF of any of the four is printed and no
field map exists (a print item); the Form 1040 path has no foreign-asset input for Form 8938. *How to fix
if the owner prefers the old behavior:* put the forms back in `unsupported_forms.UNVERIFIED_2025`.

## 2026-12-22 Schedule 1 line 15 single-source guard
- **Income chain Schedule SE join (new guard).** `taxora/individual_income.py` takes a reviewed Schedule SE result (`schedule_se`, `se_owner`) and makes its line 13 the only source of Schedule 1 line 15. Refused: a hand-entered line 15 (any route) and self-employment activity rows for the same person (double entry). Still open: the `individual_workpapers.py` dispatcher and `form1040_from_data` do not pass the SE result to the income chain, so a return built through them still uses payroll-derived line 15 until the caller joins it. Close by passing `schedule_se` and `se_owner` through those paths with a dispatcher digest pin and tests.
- **Two joined routes, one return.** `individual_settlement.py` (`joined_schedules`) and `individual_income.py` each take the SE result separately. Nothing yet proves that one return run through both gives one line 15. Close by a combined-return test that checks both routes produce the same Schedule 1 line 15 and that the 1040 line 8/11a chain and settlement line 23 agree.

## Document intake (2026-12-22)
- DI-1: Scanned pages are meant to be read by a local vision model (owner decision; no further Tesseract work). The tesseract and PaddleOCR command adapters remain in `text_source.py`, untested, and take a scanned page only when no vision model is configured and one is installed; their text is not confidence-checked. With neither, the page is refused.
- DI-2: The LLM hook is an interface only. Ollama is not installed. The pipeline never calls `propose`, and nothing from a model reaches a proposal.
- DI-3: The extractor works on synthetic text layouts only. Real W-2, 1099-INT, 1099-DIV and 1099-NEC layouts (including labels split across lines, multi-column boxes and scanned copies) are not validated.
- DI-4: 1099-INT box 1 maps to 1040 line 2b, but the reviewed map names no box for 2b. Schedule B aggregation is not handled, and 1099-NEC box 1 maps to Schedule C line 1 without a business-context choice.
- DI-5: Identity and year checks rely on a labeled tax year and TIN lines. Masked identifiers (for example XXX-XX-1234) and unlabeled years are reported as missing, not verified.
- DI-6: Duplicate detection compares file bytes only. Re-scans of the same document are not detected.
- DI-7: Intake is read-only by design. No entry screen or return write path is connected, so an operator must enter any approved value by hand.
- DI-8: Drafts are staged in a JSON file per return (`taxora/draft_entries.py`). No return engine reads them and finalized values are not written into any return yet, so an operator must still enter approved values by hand. The write path into a return is not built.
- DI-9: Re-importing a document whose value was already finalized creates a new draft for it. Nothing warns about the duplicate yet.
- DI-10: The vision adapter (`taxora/document_intake/vision.py`) has only been run against a fake server. No real model has read a page, so reading accuracy is unmeasured. The confidence it reports is the model's own claim; the 0.90 floor is not calibrated. The check that a value appears in the model's `source_text` catches inconsistent replies, not a misread digit. Compare every value with the page before approving.
- DI-11: To turn it on, run a vision-capable model behind an OpenAI-compatible server on this computer (for example Ollama), then set `TAXORA_VISION_URL` (such as `http://127.0.0.1:11434/v1`) and `TAXORA_VISION_MODEL` before starting Taxora, or pass `--vision-url` and `--vision-model` to `approvals import`. There is no settings screen. Only `http://127.0.0.1:PORT` is accepted. Loopback cannot guarantee that the server behind the port does not forward the image (a proxy, tunnel or cloud-backed model would).
- DI-12: The window freezes while the model reads (up to 180 seconds per page). A PDF page with any text layer is read from that text and not sent to the model, including a scan that carries another program's OCR layer.

## 2026 Schedule D: what is still refused (2026-12-22)
- Built from the pinned f1040sd--2026 text: lines 1a-16 and 21 from reviewed Form 8949 totals; gains flow to the 2026 Qualified Dividends and Capital Gain Tax Worksheet (line 20 "Yes" needs the reviewer's `part3` statement that lines 18-19 are zero and Form 4952 is not filed). A loss above the line 21 limit is limited and noted; the 2027 carryover is not computed.
- Refused: Form 8949 rows, the prior-year Capital Loss Carryover Worksheet, any 28% or unrecaptured 1250 amount, Form 4952, and the Schedule D Tax Worksheet.
- Source state: i1040sd, f8949 and i8949 are still 2025 revisions at irs-pdf. IRS early-release drafts exist at irs-dft (i1040sd--dft, f8949--dft, i8949--dft; downloaded 2026-12-22, printed 2026, "DRAFT - NOT FOR FILING"). They are not pinned and not used.
- Unblock: IRS posts the final 2026 revisions; pin the verified hashes and add the worksheets with hand-checked tests.

## Tax assistant: no official reference files in this checkout

- Blocker: `references/` is absent, so `taxora/tax_assistant` indexes 0 passages. Source attempted: manifests in `data/*sha256*.json` (pins present, files not). Unblock: place the pinned official files under `references/` with matching SHA-256 (`python -m taxora.tax_assistant --status` reports each one).
- Not verified: no real local model (Ollama) has been run against the assistant; behavior is covered only by synthetic tests.

## Mississippi Form 80-320 (2026-12-22)

- **What it is:** `taxora/state_ms_form80_320.py` computes the resident line set. Open items: the Form 80-108 Schedule N
  amount for line 12 is entered, not computed. The farming or fishing and after-due-date exceptions are refused.
  Nonresident Form 80-205 lines are not built.
- **Why open:** Form 80-108 is not pinned. Two readings are flagged in the module docstring for reviewer decision:
  (a) line 14 minimum $100 versus the 25% cap, refused when they conflict; (b) penalty lines computed even when the
  2025 liability is $200 or less.
- **Closes when:** Form 80-108 is pinned and its Schedule N line 2 is built, the two readings are confirmed by a
  reviewer, and the exceptions are built or the owner keeps them refused.

## State template gate test fails on `taxora/state_template.py` (2026-12-22)

- **What it is:** `tests/test_v1_state_activation.py::test_every_public_state_function_checks_the_switch` fails because
  `taxora/state_template.py` calls `require_state_package(STATE_CODE)` with a name, not a string literal. This was
  already true on commit 258a48b.
- **Why open:** outside this unit. The template is intentionally non-operative.
- **Closes when:** the template passes a literal state code (for example `"XX"`) or the test skips the template.
## 2026 print: what is still refused or missing (2026-12-22, replaces the field-map blocker)

2026 Form 1040 and Schedules 1, 2, 3 and 8812 now print as a review copy (see YEAR_2026_STATUS.md). Still open:

- **2026 Schedule 3-A (UNVERIFIED).** No final form or instructions are posted (`irs-pdf/f1040s3a.pdf` 404, `i1040s3a` 404, 2026-12-22). `taxora/schedule_3a_2026.py` figures lines 1a-8 from the IRS early-release draft `https://www.irs.gov/pub/irs-dft/f1040s3a--dft.pdf` (created 6/24/26, not pinned, not verified). The result is marked unverified and line 32b prints on the review copy only, named on the cover as unverified. Without `schedule3a` answers the return says Schedule 3-A was not figured and print is refused. "Qualified alien" is the reviewer's judgment. Unblock: pin the final form and instructions and re-check every line.
- **Not printed, listed on the cover page:** Schedule B, C, D, SE, Forms 8949, 6251, 8863, 8889, 8995. Unblock: map and visually check each pinned 2026 PDF (f8949 and f8995 have no pinned 2026 revision).
- **Not computed:** 2026 lines 12f and 24b (Form 1062) stay blank; a return that is entitled to them is not complete. Schedule 1-A is computed (from the form face; 2026 instructions not posted) but its own pages are not printed. MAGI add-backs (lines 2a-2d), more than two vehicle VINs and more than five tip employers or businesses are refused.
- **Not verified:** the 2026 Form 1040 instructions are not posted. The visual check covers field placement only, not tax content. The print is not for filing.
- **Not wired:** no Tk screen calls the 2026 print. Header boxes (name, SSN, filing status check boxes and so on) are only filled when the caller passes them.
- **Data numbering:** `form1040_from_data(tax_year=2026)` still returns 2025 line numbers (`13a` is QBI, `24`, `32`). `taxora/form1040_print_2026.py` translates them for print; other readers of the result must not treat those keys as 2026 printed line numbers.

## Schedule P return wiring (2026-12-22): lines 8, 9, 17 wired; rest refused

- Blocker: the pinned 2025 i1040nr routes Schedule P amounts to Form 4797 (line 8, via Schedule 1 line 4), Form 8949 and Schedule D (lines 9, 17, 18, to line 7a), and the Schedule 1 line 4 and Schedule D rules are not in the pinned instruction text. Refused rather than wired.
- Source tried: pinned `i1040nr--2025.pdf` (sha256 f2602b83..., matches pin) and `f1040nrp--2025.pdf` (e25f67a7..., matches pin), plus `f1040nr--2025.pdf` (aa1c0523..., matches pin). No secondary source was used for any value or rule.
- Unblock: build Form 8949, Form 4797 and Schedule D netting from their pinned 2025 instructions (i8949, i4797, i1040sd are pinned but not present under `references/federal/irs/2025/`), then replace the refusal in `return_lines` with the computed line 7a and line 8 amounts.

## Oklahoma Form 511 (2026-12-22)

- **What it is:** `taxora/state_ok_form511.py` computes resident lines 9-14a with the standard deduction only. Line 9 and the
  exemption count are entered. Itemized deductions, out-of-state income, Form 573, lines 1-8 and 15-42, all 511 schedules and
  511-NR are not built. No registry entry, entry screen or print mapping.
- **Why open:** first unit; schedules are unbuilt.
- **Closes when:** the schedules and remaining lines are built from the pinned packet, tested, mapped for print and reviewed.

## Georgia Form 600S (2026-12-22)

- **What it is:** `taxora/state_ga_form600s_income.py` computes Schedules 5-8 only. Every Schedule 6, 7 and 8 line, Schedule 5
  lines 2 and 6 and the Schedule 9 ratio are entered. Schedules 1-4 and 9-12, the entity-level income tax, the net worth tax
  and Form 600S-CA are not built. Forms 600 and 700 are pinned but not built. No entry screen or print mapping. Line 5
  half-dollar losses round away from zero (the form only says to round to the nearest dollar).
- **Why open:** first unit.
- **Closes when:** the remaining schedules are built from the pinned form and IT-611S, tested, mapped and reviewed.

## Alabama Form 20C (2026-12-22)

- **What it is:** `taxora/state_al_form20c.py` computes page 1 lines 1-19 and the Schedule A totals. Lines 1, 2, 5, 7, 9, 11a,
  11b, 13, 16, 18 and each Schedule A line are entered. Lines 20-22, Schedules AB, B, B-1, C, D, E, BC, Business Privilege
  Tax, entry screen and print mapping are not built. Readings: cents rounding (no rule printed); a loss carries no tax.
- **Why open:** first unit; schedules unbuilt.
- **Closes when:** Schedules D-1 and E and payments are built from the pinned files, tested, mapped and reviewed.
## Encryption at rest and encrypted backups (v1.1, 2026-12-22)

- **A lost password means lost data.** There is no recovery key, reset or back door. The same applies to password-encrypted backups.
- Not default-on. New clients are still unencrypted unless a caller uses `taxora/encrypted_storage.py` or `python -m taxora --encrypt-client`.
- Wired (2026-12-22): the preparer window opens and saves encrypted clients with a masked password prompt, "Encrypt selected..." converts a plain client, and `python -m taxora --backup-client` / `--restore-client` make and restore encrypted backups. Passwords come from prompts only and are not stored or logged.
- Changing and removing a password (2026-12-22): the Clients screen buttons, `--change-password` and `--remove-password`. Earlier backups keep the old password.
- Not built: prompts in the older `--demo` window, the firm-access and practice files, and CLI/window support for raw-key (not password) containers.
- An encrypted client appears on the list by file name only (number, name, entity and years are inside the encrypted data). A new client is written unencrypted first, then offered encryption; the plain copy is removed by ordinary delete.
- The password of an open encrypted client stays in program memory until the client is closed. Each save in the window pauses briefly while the key is derived and the whole file is rewritten.
- Workspace and firm-access backups still use a 32-byte key file (`taxora/backup.py`), not a password. That key file must be protected and kept; without it those archives cannot be restored.
- While an encrypted client is open, a plaintext copy sits in the system temp folder. A crash or power loss can leave it there. Python cannot reliably wipe passwords from memory.
- `--remove-original` is an ordinary delete. The plaintext may remain recoverable on disk, and other copies (backups, sync folders) are not found or removed.
- The preparer window writes the encrypted file on every save, autosave, print and backup. Other callers of `EncryptedClientStore` write only on `close()` or `persist()`.
- No lock: two sessions on one encrypted file overwrite each other, last close wins.
- No password strength rule. Not tested on Windows or in the PyInstaller build; no independent security review.
- Wired (`form1040nr_schedule_p.return_lines(result, inputs)`, `compute_income(schedule_p=..., schedule_p_inputs=...)`): line 8 to Form 4797 line 10(g), line 18b, Schedule 1 line 4, Form 1040-NR line 8; line 9 (or 17 when lines 10-17 are completed) to Form 8949 box C/F, Schedule D, line 7a. The earlier blocker was wrong: the pinned 2025 i1040nr states the form targets, and i1040gi (Schedule 1 line 4), f1040sd (lines 16, 21, 1040-NR line 7a), f1040s1 (line 10) and i8949 (holding period) state the rest. All were fetched with `scripts/fetch_pinned_references.py` and matched their pins. No secondary source used.
- Still refused: nonzero Part II lines 10, 11, 13, 14, 16 (the line 16 text says to include the collectibles and unrecaptured 1250 gain in income but names no line) and line 18 ("Form 8949, Form 4797, and Schedule D, as appropriate" does not say which); installment sales (Form 6252); applicable partnership interests (3-year period); Schedule D lines 18/19 (no 1040-NR Schedule D Tax Worksheet); treaty exceptions and Form 8833.
- Not applied (reviewer's job): basis, at-risk, passive and excess business loss limits on a Schedule P loss. PDF output of Schedule P amounts on Forms 4797, 8949 and Schedule D for Form 1040-NR is not built.
- Unblock: an official statement naming the line or box for the line 16 income and for line 18 (Pub. 519/541 not yet checked for this).

## State units, second pass (2025)

VA-W. **Virginia Form 760 worksheets.** Built: the age deduction worksheet (line 4) and Spouse Tax Adjustment Worksheet (line 17) in `taxora/state_va_form760.py`, not yet wired into `compute_760` (both lines stay entries). *Open:* the separate-VAGI worksheet, the age deduction with a disability income subtraction (refused), Schedules ADJ, A, CR, OSC. *Closes when:* each is built from the pinned 2025 booklet or its schedule.

AL-20C. **Alabama Form 20C schedules.** Built: Schedules B, C, D-1 and E (`taxora/state_al_form20c_schedules.py`), not yet wired into `compute_20c`. Ratio precision is not stated in the instructions (full precision kept). *Open:* page 1 lines 20-22, Schedules A detail, AB, B-1, BC, D-2, F, nonbusiness expense proration. *Closes when:* built from the pinned 2025 files (Schedule BC needs its own pinned source).

GA-600. **Georgia Form 600.** Built: Schedules 1-9 except consolidated and credit schedules (`taxora/state_ga_form600.py`). Column C of Schedule 3 is read as A plus B, and a balance due in one column with an overpayment in the other is refused. *Open:* Schedules 10, 10B, 11, 12, short-period net worth proration in this module, farm and insurance NOLs, print mapping. *Closes when:* each is built from the pinned 600 and IT-611.

FL-S. **Florida F-1120 Schedules I-IV.** Built in `taxora/state_fl_f1120_schedules.py` (standard apportionment and Schedule IV), not wired into `compute_f1120`. *Open:* Schedules III-D, V, R, F-1120 special industry fractions, NOL and carryover expiry tracking. *Closes when:* each is built from the pinned R. 01/26 files.

SC-W. **South Carolina SC1040 subtraction worksheets.** Built: lines p-1 to p-6, q-1, q-2, t and w (`taxora/state_sc_sc1040_worksheets.py`), not wired into `compute_sc1040` (subtractions stay one entry). *Open:* lines f-o, r, s, u, v, Schedule NR, I-335, SC1040TC. *Closes when:* each is built from the pinned instructions or its pinned form.

WV-W. **West Virginia IT-140 worksheets.** Built: line 5 low-income exclusion and Schedule FTC-1 (`taxora/state_wv_it140_worksheets.py`), not wired into `compute_it140`. *Open:* Schedule M, the other recap credits (SCTC-A, HEPTC, PVA-2), IT-210, Schedule UT. *Closes when:* each is built from the pinned booklet.

NC-A. **North Carolina D-400 Schedule A.** Built (`taxora/state_nc_d400_schedule_a.py`), not wired into `compute_d400` (line 11 stays an entry). The separate-filer proration is on each spouse's line 3 amount. *Open:* Schedules S, PN, AM, D-400TC. *Closes when:* each is built from a pinned 2025 source.

AR-1000F. **Arkansas AR1000F lines.** Built: line 7 personal credits and lines 33-51 (`taxora/state_ar_ar1000f.py`). *Open:* Low Income Tax Table (a printed grid not yet transcribed), statuses 4 and 5, the AR1000F form PDF is still not pinned (line numbers come from the pinned instructions), AR2441, AR1000TC, AR-OI, penalty lines 52A-52B, AR1000NR. *Closes when:* the form PDF is pinned and each is built.

IL-1040. **Illinois 2025 IL-1040.** New package `taxora/state_il_il1040.py` (resident lines 1-41), pinned in `data/il-2025-sources-sha256.json`; the registry still reports IL unsupported until review. *Open:* Schedules M, IL-E/EITC, CR, ICR, 1299-C, NR, UT worksheet, print mapping and entry screen. *Closes when:* each source is pinned, built and reviewed.

PA-40. **Pennsylvania 2025 PA-40.** New package `taxora/state_pa_pa40.py` (resident lines 1a-36), pinned in `data/pa-2025-sources-sha256.json`; the registry still reports PA unsupported until review. *Open:* PA Schedules A, B, C, D, E, J, O, SP, G-L, OC, DC, the per-spouse line 10 limit, print mapping and entry screen. *Closes when:* each source is pinned, built and reviewed.

STATE-BLOCK-2. **Sources refused or unusable on 2026-12-22 (no access control was evaded).** Tennessee `fae170instructions2025.pdf` (pinned URL) now returns 403, and the FAE 170 form is still not pinned. Michigan `MI-1040.pdf` (michigan.gov) 403. Kentucky revenue.ky.gov 403. Indiana forms.in.gov returned an HTML page, Arizona and Ohio 404 at the guessed URLs. New Jersey `taxation/pdf/current/1040.pdf` serves tax year 2026, so it is not used for 2025. *Served and not yet pinned:* none of California, New York, Massachusetts or Colorado (pinned 2026-12-22, STATE-3A); Utah, see STATE-UT-1. *Closes when:* the 2025 file is downloaded from the agency and pinned. *Retried 2026-12-24 after the owner widened Network access:* www.nj.gov now opens (New Jersey business returns finished, see STATE-R8-MERGE). Still refused by the sites themselves (HTTP 403 from the agency, not evaded): michigan.gov, revenue.ky.gov, tax.utah.gov, tax.vermont.gov, www.maine.gov/revenue, tax.ri.gov, www.revenue.nh.gov, and the Tennessee FAE 170 form (www.tn.gov serves the pinned instructions, whose hash still matches, but 403s the form and its forms page). Still refused by this environment's network settings (retried again later on 2026-12-24): forms.in.gov (Indiana, including the IT-41 fiduciary return), dam.assets.ohio.gov (Ohio IT NRC and IT 1041), realfile.tax.newmexico.gov (New Mexico FID-1 and its instructions) and revenuefiles.delaware.gov (Delaware Form 400). Also refused later on 2026-12-24, though they served files on 2026-12-22 (the Network access list seems to have been replaced): www.marylandcomptroller.gov (Maryland Form 504), www.revenue.alabama.gov (Alabama Form 41), dam.ldr.la.gov (Louisiana IT-541), revenuefiles.mt.gov (Montana FID-3) and files.hawaii.gov (Hawaii N-40); www.pa.gov (Pennsylvania PA-41 Schedule DD and the other PA-41 schedules) was refused the same way. www.dfa.arkansas.gov opened, so the Arkansas fiduciary returns were built. *How to fix:* allow www.pa.gov, forms.in.gov, dam.assets.ohio.gov, realfile.tax.newmexico.gov, revenuefiles.delaware.gov, www.marylandcomptroller.gov, www.revenue.alabama.gov, dam.ldr.la.gov, revenuefiles.mt.gov and files.hawaii.gov in Network access (and www.dor.ms.gov, which answers 403 itself, for the Mississippi fiduciary return); for the agency 403s, download the 2025 files by hand and add them to the repository for pinning.

MCP-1. **Atlas connection (`taxora/mcp_server/`, docs/ATLAS_CONNECTION.md).** Untested against Atlas's MCP client (its client code is not in the public checkout) and on Windows. A cloud model in Atlas would send client data off the computer; the server cannot detect or prevent that. JSON responses only (no server-sent events, sessions or JSON-RPC batches). Identifier redaction is pattern based (SSN/EIN shapes) plus withholding of text boxes; client names are returned, and an identifier typed in an unusual shape (for example with slashes) would not be caught. Drafts are plaintext JSON, including for encrypted clients (same as document intake). `--unlock` keeps passwords in the server's memory until it stops, and each read of an encrypted client writes a temporary plaintext copy that is then deleted (not securely wiped). Proposals are limited to the 2025 Form 1040 lines the approval path accepts; `get_return` shows saved 2025 entry values only and its diagnostics cover entry problems only. No packaged-exe launcher. *Closes when:* a person has run it with Atlas on Windows and the limits above are accepted or removed.

STATE-3A. **Fourteen more 2025 resident returns (2026-12-22): AZ, CA, CO, CT, IA, ID, KS, MA, MT, ND, NE, NJ, NY, OR.** Each is `taxora/state_<code>_*.py` with official PDFs pinned in `data/<code>-2025-sources-sha256.json`; each module docstring lists what is refused, what is entered and what is not built. All stay gated: no registry status change, no entry screen, no print mapping, no export, and no second-person review of any line rule. Full-year residents only. No secondary source was used. *Readings to confirm:* AZ excise credit eligibility is entered; CO refuses lines 44-46 with an overpayment; ID grocery credit assumes full-year residency; IA alternate-tax worksheet line 2 prints "12/31/2024" (2025 used) and line 1g is limited to the smaller of line 1d and line 1c floored at zero; MT instructions state no rounding rule (50 cents up used); NE uses the Tax Calculation Schedule, not the paper tax table; KS refuses a claimed dependent and special-cases table row 26-50; MA instructions are the copy marked "Revised August 4, 2026", the optional 5.85% rate and Schedule HC are not built and excess exemptions against other income are refused; NJ property tax with an other-jurisdiction credit is refused; OR brackets below the printed rate charts are derived from the chart amounts and checked against the table rows; CT uses the Tax Calculation Schedule for all incomes (the DRS web tax tables can differ by a few dollars); NY rows under $65,000 were checked against the tax.ny.gov table web page (not pinned), the joint State column following unrounded bracket bases. *Closes when:* a preparer reviews each state against its form and the entry, print and schedule work is built.

STATE-UT-1. **Utah 2025 TC-40 is not built.** `https://tax.utah.gov/forms/current/tc-40.pdf` and `tc-40inst.pdf` returned 403 on 2026-12-22; the refusal was not evaded and no third-party copy was used. *Closes when:* the official 2025 TC-40 and instructions can be downloaded from the agency or are supplied by the owner.
OH-1040. **Ohio 2025 IT 1040.** New gated package `taxora/state_oh_it1040.py` (resident, nonbusiness income), pinned; registry still unsupported. The booklet's bracket table prints a $2,394.32 base over $100,000 although $342 + 2.75% x 73,950 is $2,375.63; the printed figure is used. *Open:* business income schedule, Schedule of Adjustments detail, other credits, SD 100, print mapping. *Closes when:* built and reviewed, and the bracket base is confirmed against ORC 5747.02.

IN-IT40. **Indiana 2025 IT-40.** New gated package `taxora/state_in_it40.py`, pinned; registry still unsupported. The current forms page serves 2026 forms; 2025 files come from the prior-year page. *Open:* Schedules 1, 2, 4, 5, 6, IT-2210, Perry County Kentucky adjustment, print mapping. *Closes when:* built and reviewed.

WI-F1. **Wisconsin 2025 Form 1.** New gated package `taxora/state_wi_form1.py` with the printed standard deduction table as data; registry still unsupported. *Open:* dependent standard deduction, Schedules I, AD, SB, CR, H, school property tax credit tables, earned income credit percent, Form 1NPR, print mapping. *Closes when:* built and reviewed.

MN-M1. **Minnesota 2025 Form M1.** New gated package `taxora/state_mn_m1.py`; registry still unsupported. *Open:* dependent standard deduction, Schedules M1M, M1MB, M1SA, M1MT, M1C, M1REF, M1NR, print mapping. *Closes when:* built and reviewed.

MO-1040. **Missouri 2025 MO-1040.** New gated package `taxora/state_mo_1040.py`; registry still unsupported. *Open:* MO-A, MO-CR, MO-NRI, MO-PTS, MO-TC, MO-WFTC, dependent returns, print mapping. *Closes when:* built and reviewed.

DE-RES. **Delaware 2025 PIT-RES.** New gated package `taxora/state_de_pitres.py`; registry still unsupported. *Open:* filing status 4, PIT-RSA, PIT-STC, PIT-CRS, PIT-NON, print mapping. *Closes when:* built and reviewed.

MD-502. **Maryland 2025 Form 502.** New gated package `taxora/state_md_502.py` with county rates; registry still unsupported. The booklet's two itemized phaseout worksheets ($100,000 and $200,000 thresholds) are read as married-separate and all others; the text extraction does not fix which column is which. *Open:* earned income, poverty level, two-income and pension worksheets, 502CR/CG/SU, Form 505, print mapping. *Closes when:* built, and the worksheet columns are checked on the printed page.

DC-D40. **District of Columbia 2025 D-40.** New gated package `taxora/state_dc_d40.py`; registry still unsupported. The printed tax table rows over $60,000 use $3,499, not the schedule's $3,500; the table is followed below $100,000. *Open:* Schedules S, I, U, H, HSR, EITC without children, itemized limitation, print mapping. *Closes when:* built and reviewed, and the $1 table difference is confirmed with OTR.

HI-N11. **Hawaii 2025 N-11.** New gated package `taxora/state_hi_n11.py`; registry still unsupported. *Open:* capital gains alternative tax, disability exemption, dependent standard deduction, itemized deduction limit, Schedules X and CR, N-15, print mapping. *Closes when:* built and reviewed.

NM-PIT1. **New Mexico 2025 PIT-1.** New gated package `taxora/state_nm_pit1.py`; registry still unsupported. The official files are served from the file-widget host (klvg4oyd4j.execute-api.us-west-2.amazonaws.com) embedded on tax.newmexico.gov, not from the state domain itself. *Open:* PIT-ADJ, PIT-RC, PIT-CR, PIT-B (part-year and nonresident), dependent filers, print mapping. *Closes when:* built and reviewed.

STATE-403. **States with no package because the official site refuses automated access (HTTP 403, not evaded), tried 2026-12-22.** MI (michigan.gov), KY (revenue.ky.gov), VT (tax.vermont.gov), ME (www.maine.gov/revenue), RI (tax.ri.gov). No third-party copy was used. *Closes when:* the owner downloads the 2025 resident form and instructions from those sites (MI-1040; KY 740; VT IN-111; ME 1040ME; RI-1040) and supplies them for pinning. Update 2026-12-22: the owner allowed third-party copies; MI, KY, VT, ME, RI and UT (tax.utah.gov also 403) now have bounded UNVERIFIED packages (see the *-UNVERIFIED entries). The official-source blocker stays open. No web archive or cache of the blocked sites was used.

STATE-NONE. **AK, NV, SD, WA, WY, NH: no resident income tax return built.** The registry carries a note labeled unverified. NH: revenue.nh.gov answers 403; web search results from that domain say the Interest and Dividends Tax is repealed for periods beginning after 2024, and mention a 2025 bill (HB 503) to reinstate it whose outcome was not checked. WA capital gains excise tax is not built. *Closes when:* each is confirmed against an official source.
## Tax year 2024 core pass (2026-12-22)

S23-2025. **Fixed 2026-12-22.** `individual_schedules_2_3` refuses the reserved 2025 Schedule 2 line 10 and Schedule 3 line 6e.
NICHE-3. **Niche batch 3 modules (2026-12-22).** Forms 4952, 1120-POL, 1120-SF, 1120-ND, 706-A, 706-QDT, 706-NA, 709-NA, 1041-ES, Schedule B (Form 990), 8868, 8892, 4768, 8840, 8854 (covered test) and 8282 are calculations from reviewed entries only: no PDF printing, entry screens or coverage-registry rows, and no run by a person. Judgment calls to confirm: Schedule B applies the "$1,000 may be disregarded" option in the General Rule; 706-A keeps percentages exact and rounds only dollar products; 706-NA rounds the line 6 apportionment half-up to the cent; 706-QDT lines 10-11 are entered, not recomputed. *Closes when:* a person has checked these against a filed or worked example and printing is built.

NICHE-3B. **Sources for niche forms (2026-12-22).** Not pinned because irs.gov serves only a post-2025 revision: Form 8805 (Rev. December 2026; Form 8813 was found as Rev. December 2008 on 2026-12-24), 8804 instructions (same), 8288 and instructions (Rev. January 2026), Form 56 (Rev. June 2026). Not found on irs.gov (tried irs-prior `--2025` and irs-pdf names): Form 4972 instructions, Form 8871, i8813. No third-party copy was used. *Closes when:* the owner supplies the 2025 revisions.

MI-UNVERIFIED. **Michigan 2025 MI-1040 (`state_mi_1040`) is UNVERIFIED.** *What it is:* bounded full-year resident lines 9-39. michigan.gov answers 403 (not evaded); taxformfinder.org also answered 403. Built from third-party copies that print 2025: https://www.incometaxpro.com/forms/2025/mi/mi-1040-form.pdf and https://www.incometaxpro.com/forms/2025/mi/mi-1040-instructions.pdf. Not pinned, not counted verified, never final. Not built: Schedules 1, W, NR, MI-1040CR, other-state credit computation, interest and penalty, amended returns, print mapping. *Closes when:* the official 2025 form and instructions are placed in the reference folder, checked line by line and pinned.

KY-UNVERIFIED. **Kentucky 2025 Form 740 (`state_ky_740`) is UNVERIFIED.** *What it is:* bounded full-year resident lines 5-41 (one column). revenue.ky.gov answers 403 (not evaded); taxformfinder.org also answered 403. Built from third-party copies that print 2025: https://www.incometaxpro.com/forms/2025/ky/740-form.pdf and https://www.incometaxpro.com/forms/2025/ky/740-instructions.pdf. Not pinned, not counted verified, never final. The whole-dollar half-up rounding rule was not located in the copy. Not built: Schedules A, M, ITC, J, 2210-K, filing status 2, 740-NP, print mapping. Supersedes the 'not built' part of V1-KY-BLOCKED; the official-source blocker stays. *Closes when:* the official 2025 packet is placed in the reference folder, checked line by line and pinned.

VT-UNVERIFIED. **Vermont 2025 IN-111 (`state_vt_in111`) is UNVERIFIED.** *What it is:* bounded full-year resident lines 1-32. tax.vermont.gov answers 403 (not evaded); taxformfinder.org also answered 403. Built from third-party copies that print 2025: https://www.incometaxpro.com/forms/2025/vt/in-111-form.pdf and https://www.incometaxpro.com/forms/2025/vt/in-111-instructions.pdf. Not pinned, not counted verified, never final. Not built: Schedules IN-112, IN-113, IN-117, IN-119, worksheets, print mapping. *Closes when:* the official 2025 form and booklet are placed in the reference folder, checked line by line and pinned.

ME-UNVERIFIED. **Maine 2025 1040ME (`state_me_1040me`) is UNVERIFIED.** *What it is:* bounded full-year resident lines 14-35. www.maine.gov/revenue answers 403 (not evaded); taxformfinder.org and freetaxusa.com also answered 403. Built from third-party copies that print 2025: https://www.incometaxpro.com/forms/2025/me/1040me-form.pdf and https://www.incometaxpro.com/forms/2025/me/1040me-instructions.pdf. Not pinned, not counted verified, never final. The copy's tax table ends at $52,000; above that the printed rate schedule is used. Not built: Schedules 1A, 1S, 2, A, CP, PTFC/STFC, Form 2210ME, dependent filers, print mapping. *Closes when:* the official 2025 form and instructions are placed in the reference folder, checked line by line and pinned.

RI-UNVERIFIED. **Rhode Island 2025 RI-1040 (`state_ri_1040`) is UNVERIFIED.** *What it is:* bounded full-year resident lines 1-18. tax.ri.gov answers 403 (not evaded); taxformfinder.org also answered 403. Built from third-party copies that print 2025: https://www.incometaxpro.com/forms/2025/ri/ri-1040-form.pdf, https://www.incometaxpro.com/forms/2025/ri/ri-1040-instructions.pdf and https://ftp.zillionforms.com/2025/I2556001050.PDF. Not pinned, not counted verified, never final. The whole-dollar rounding rule was not located. Not built: Schedules M, E, II, CR, EIC, U, RI-1040H, RI-6238, RI-2210, print mapping. *Closes when:* the official 2025 form and instructions are placed in the reference folder, checked line by line and pinned.

UT-UNVERIFIED. **Utah 2025 TC-40 (`state_ut_tc40`) is UNVERIFIED.** *What it is:* bounded full-year resident lines 4-43. tax.utah.gov answers 403 (not evaded). Built from third-party copies that print 2025: https://www.incometaxpro.com/forms/2025/ut/tc-40-form.pdf and https://www.incometaxpro.com/forms/2025/ut/tc-40-instructions.pdf. Not pinned, not counted verified, never final. STATE-BLOCK-2 earlier listed the official TC-40 as served; it was not pinned and is not used here. Not built: TC-40A, TC-40B, TC-40W, print mapping. *Closes when:* the official 2025 form and instructions are placed in the reference folder, checked line by line and pinned.
## Tax year 2026 calculators and pin correction (2026-12-23)

Y26-PINS. **Four files were wrongly pinned as 2026 and are now removed from the 2026 pins.** `i1040s8`, `i8863`, `i8995` and `i4562` on irs.gov/pub/irs-pdf print "2025". The acquisition script forced their year; it now reads it. The 2026 Schedule 8812, Form 8863 and Form 8995 calculations use the 2026 form faces, but their worksheet rules (credit limit worksheets, qualified business income definitions) are not confirmed by 2026 instructions. *Closes when:* the IRS posts them and `scripts/acquire_2026_references.py` pins them.

Y26-CALC. **Built from pinned 2026 forms and instructions:** Forms 2441, 461, 4835, 4970, 5329 (with the Trump account Parts X and XI), 8582, 8801, 8829, 8839, 8941, and Schedules B, C, E (Part I) and F. Schedule C also feeds the 2026 return. Forms 4835, 4970 and 5329 have no separate 2026 instructions pinned; the form face was used. *Open:* no screens or print maps, no 2026 Schedule 2 or 3 entries, no second review. *Next:* write a 2026 Schedule 2 and 3 total (new Schedule 2 line numbers: 5 and 18 for Form 5329, 6 for Form 8960, 11 and 17b for Form 8959, 16a and 16b for Forms 4137 and 8919, 17a for Schedule H, 17c for uncollected tax on tips; Schedule 3 line 5b is reserved and 13e is new), then replace the two refusals in `form1040_from_data.py` step 6 and give Schedule 8812 line 22 its 2026 sources (Schedule 1 line 15, Schedule 2 lines 16c and 17c).

## Tax years 2010-2023: Form 1040 core only (2026-12-22; 2010-2017 added 2026-12-24)

2010-2017 (added 2026-12-24, `y2010.py` to `taxora/prior_years/y2017.py`, `table_2010.py` to `table_2017.py`, pins in `data/irs-2010-2017-pdf-sha256.json`): these years have no numbered schedules, so every line is on Form 1040; line 42 exemptions use the Deduction for Exemptions Worksheet (`form1040(2017, ..., exemptions=N)`); a 2017 itemized deduction is Schedule A line 29 after the overall limitation, entered by the caller (the limitation worksheet is not built). Each Tax Table was read with pdftotext and every row checked against the same PDF's Tax Rate Schedules at the row midpoint (`scripts/build_early_tax_tables.py`). 2011-2013 have their own lines 46-76 (no premium tax credit lines); 2011 and 2012 have no exemption phase-out, no 20% capital gain rate and the 10.4% self-employment social security rate (Schedule SE line 13 = 59.6% of line 10 plus half of line 11), and 2011 Schedule C has lines 1a-1d. 2010 has the same rules as 2012 except the 12.4% self-employment rate, its own lines 46-76 (making work pay credit, first-time homebuyer credit, line 59 additional taxes) and Schedule C line 27; its standard deduction amounts come from the i1040gi worksheet (the 2010 Form 1040 margin prints none), and a return that must use Schedule L (net disaster loss) is not covered. Not built for 2010-2017 either: everything listed below for 2018-2023, and Forms 1040A/1040EZ. Years before 2010 are out of scope (checklist 1.6 runs from 2010).


`taxora/prior_years/` calculates Form 1040, Schedules 1-3 (1-5 for 2018), B, C, SE, the standard deduction and the tax (Tax Table, computation worksheet, qualified dividend worksheet) from each year's own IRS PDFs (`data/irs-2018-2023-pdf-sha256.json`). Added 2026-12-24 for 2018-2023 only: Schedule A (`engine.schedule_a`, with the line 8d Mortgage Insurance Premiums Deduction Worksheet for 2018-2021) and Schedule D with its Schedule D Tax Worksheet (`engine.schedule_d`, `schedule_d_tax_worksheet`, also used when Form 4952 line 4g has an amount), fed into Form 1040 with `schedule_a_result` and `schedule_d_result`; Schedule A lines 8-16 are entered already limited (mortgage debt limit, the Pub. 526 charity limits; gifts over 20% of AGI stop until `gift_limits_reviewed`), and the 28% Rate Gain, Unrecaptured Section 1250 Gain and Capital Loss Carryover Worksheets and Form 8949 are entered results. Form 6251 for 2018-2023 added 2026-12-24 (`form1040(..., form6251=...)`, through `amt_6251.amt_tcja` with each year's own amounts): lines 2b-2t and 3 are entered differences; Part III takes the regular-tax worksheet figures unless `part3_inputs` gives AMT-refigured ones; line 8 (AMT foreign tax credit), Form 2555, Schedule J and the 2018-2019 child exemption limit are not built (the child case stops). Schedule E for 2018-2023 added 2026-12-24 (`engine.schedule_e`, `schedule_e_result`): line 22 (rental loss after Form 8582), the Part II and III passive columns, Form 6198 at-risk limits and line 40 (Form 4835) are entered results. Not built for these years: coverage-registry rows (lookup still says unsupported), print maps, screens, `form1040_from_data`, Schedules A, D, E and Form 6251 for 2010-2017, Forms 8582, 6198, 4835, 8615, 8960, 8995, EIC, child and other credits, Schedule 8812, Schedule 1 worksheets (IRA, student loan, self-employment retirement and health), Schedule SE Part III (2020 deferral), farm and business forms beyond Schedule C, amended returns, and all business, niche and state returns. Those amounts are caller-reviewed entries. Law changes made after a year's instructions were printed are not applied: the 2020 unemployment exclusion (the engine stops until it is confirmed) and any retroactive change needs review. The figures have not been checked by a second person. *Closes when:* the missing forms are built and a person has compared worked returns.
### Paused 2026-12-24 16:35Z (Alex asked to pause and save)

- Next for checklist 1.6: Schedules A, D, E and Form 6251 for 2010-2017 (newest first, each from its own year's PDFs; Schedule A then had the overall limitation and the 2% miscellaneous deductions, and Form 6251 had different lines and no TCJA amounts), then the main credits (child tax credit and Schedule 8812, education credits, EIC, child care) for 2010-2023. Build each the way 2018-2023 Schedules A, D, E and Form 6251 were built in `taxora/prior_years/engine.py`, and add each year's values to `scripts/verify_prior_years_pdftotext.py`.
- The last merge of the personal track (Schedule I for Form 1041) is pushed without a full test run after it; run the full suite first when work resumes.
- The phone app check ("device") on PR #1 still fails about half the time on the client number typed through the emulator keyboard. The retry pushed 2026-12-24 logs where focus was; read that log line in the next failed run to see the cause.

## Niche corporate and entity forms (2025, 2026-12-22)

NC-4626. **Form 4626** (`taxora/form4626.py`): calculation from reviewed entries. *Open:* safe harbor worksheet, Part IV Sections II and III (CFC tax list, carryover), Part V, the Part VI CFC list, Schedule A, printing; the Part I line 2d parenthesized box is taken as a signed entry. *Closes when:* built and checked by a person.

NC-1120C. **Form 1120-C** (`taxora/form1120c.py`): page 1 and Schedules G, H, J from reviewed entries. *Open:* Schedules K, L, M-1, M-2, M-3, printing, Merchant Marine fund and inversion-gain floor; Schedule G ties line 5 to page 1 line 10, so column line 1 is receipts net of returns. *Closes when:* built and checked by a person.

NC-REIT. **Form 1120-REIT** (`taxora/form1120reit.py`): Parts I-IV, Schedules A and J from reviewed entries. *Open:* with net income from foreclosure property, Schedule A line 7 is entered (the instructions' fraction cites line numbers that do not match the 2025 form); REIT status tests, Schedules K, L, M, printing. *Closes when:* built and checked by a person.

NC-RIC. **Form 1120-RIC** (`taxora/form1120ric.py`): Parts I-II, Schedules A, B, J from reviewed entries. *Open:* RIC status tests (90% income and distribution, diversification), section 4982 excise, Schedules K, L, M, printing. *Closes when:* built and checked by a person.

NC-1120L. **Form 1120-L** (`taxora/form1120l.py`): page 1, Schedules A, B, F, G, K from reviewed entries. *Open:* net premium percentages are entered (not printed in the 2025 instructions); the section 246(b) worksheet, section 807 reserve computations, Schedules L and M, printing. *Closes when:* built and checked by a person.

NC-1120PC. **Form 1120-PC** (`taxora/form1120pc.py`): page 1, Schedules A, B, C, E, F, H from reviewed entries. *Open:* the section 246(b) worksheet (limited amount entered), Schedule G detail, Schedules I, L, M, section 831(b) eligibility tests, loss discounting, printing. The section 833 limit is read as taxable income after the dividend deduction and NOL. *Closes when:* built and checked by a person.

NC-4720. **Form 4720** (`taxora/form4720.py`): Schedules A-O and Parts I-III, initial taxes. *Open:* second-tier taxes, abatement, proration among liable persons, Schedule J net income computation (entered), Schedule O organization rows (line 6f entered), printing. Manager caps are applied per row, one row per act. *Closes when:* built and checked by a person.

NC-5227. **Form 5227** (`taxora/form5227.py`): Parts I-VI and Schedule A Part I from reviewed entries. *Open:* the section 664(b) character ordering of distributions is not applied or checked (distributions by category are entered); capital gain class netting, the SNIIC election, Schedule A Parts II-V, Parts VII-IX, payout and remainder tests, printing. *Closes when:* built and checked by a person.

NC-1120F. **Form 1120-F** (`taxora/form1120f.py`): page 1, Sections I-III, Schedules C, J, W from reviewed entries. *Open:* Schedules H, I, L, M, P, S, V, protective returns, treaty eligibility, the 246(b) worksheet (limited amount entered), printing. The 80% NOL limit is read from the 1120-C instructions' statement of the section 172 rule. *Closes when:* built and checked by a person.
NICHE-4. **Niche international and remaining modules (2026-12-22).** `form1040ss`, `form1042`, `form8865`, `form5471`, `form8621`, `form8582cr`, `form3468`, `form4972`, `form1120fsc`, `form1120icdisc`, `form5884c`, `form1041a`, `form1065x`, `form8872`, `form5768`, `form8971`, `form8843`, `form8288` and the record checks in `disclosure_forms` work from reviewed entries only: no PDF printing, entry screens or coverage-registry rows, and no run by a person. Each is partial; the module docstring lists what is not built (notably: Forms 8865 and 5471 cover filer categories and a few schedules only; 8621 line 16f interest is entered; Schedule E and G style supporting schedules are entered). Judgment calls to confirm: 4972 line 20 is rounded to four places; 8582-CR takes the caller's tax function for lines 6, 15, 27 and 35; 8288, 56 and 8979 use the revisions in force during 2025 (Rev. 1-2023, 11-2022, 9-2025) rather than the later ones now served; weekend dates roll forward but legal holidays do not. *Closes when:* a person has checked these against worked examples, the instructions not read for the record-only forms are applied, and printing is built.

NICHE-4B. **Niche rows still not built (2026-12-22).** Form 8813: built 2026-12-24 from Rev. December 2008 (irs-prior f8813--2008.pdf, the last revision before Rev. December 2026; `taxora/form8813.py`). Form 706 Schedule P (not pinned) and Form 8980: deferred by owner. *Closes when:* a 2025-era Form 8813 is supplied, and the owner lifts the deferrals.
ASM-1. **Corporate return packages (`taxora/corporate_books.py`, `python -m taxora --corporate-package FILE.json`, 2026-12-22).** Forms 1120-C, F, PC, REIT and RIC are assembled with Schedules L, M-1 and M-2, and 1120-L with its own Schedule L (that form prints no M-1 or M-2). Unbalanced or untied schedules are refused. *Judgment calls:* 1120-F M-1 line 10 is tied to Section II line 29 (the Rev. 12-2025 schedule does not name the line). The M-3 threshold is enforced only for 1120-C and 1120-PC, whose instructions were checked for it; confirm M-3 for REIT, RIC and F. *Open:* attached statements, Schedule M-3, official-form printing and screens, coverage-registry rows. 5227, 8865, 5471, the 990 family and 4626 are still not assembled. *Closes when:* a person has compared a worked return and the open items are built.

## Niche 2025 forms: entry screens and official-PDF printing
- The screens for the niche forms (docs/NICHE_FORMS_INVENTORY.md) collect and print what the preparer types. Only the forms in `taxora/form_calcs.py` (4952, 1120-POL, 1120-SF, 1120-ND, 706-A, 706-QDT, 4835, 8868, 4768) have a Calculate button; for the rest, results must be copied to the screen. A calculation replaces the computed lines; after a refused recalculation the earlier figures stay on screen.
- Entry captions come from the accessible descriptions inside the pinned IRS PDFs (`scripts/build_xfa_captions.py`). Some IRS descriptions keep an earlier year's numbering (Form 8839 page 2, overridden by hand). The script skips a description that cites a line number or dollar amount not printed on its page; other wording is not checked.
- Maps added for 1040-SS, 1042, 1120-C, 4972 (page 1 only), 8582-CR, 8621 and 8843 were checked at 100 dpi. Table boxes are keyed by position with no totals.
- Only printed line numbers carry a line key. Other boxes are keyed by position (w<n>, cb<n>) with a machine-read caption that can be wrong or partial; the official page governs.
- Table rows are one box per field with no totals and no continuation sheets.
- A niche return (1041, 706, 709, 990, 8840 ...) prints without a client return only when every chosen form is a niche form. The workspace has no estate, trust or exempt-organization client type.
- 990-R (no fillable fields), 8986 (no fields), 8985 (XFA), 706-P (not pinned), 8805 and 8288 (only a 2026 revision is served) have no screen.

## 2026 schedule printing

- Schedule D prints column (h) only; columns (d), (e), (g), the fund question and the name boxes stay blank, and Form 8949 has no pinned 2026 revision.
- Form 8863 prints Parts I and II, and the line 27-31 amounts only for a single student. Student and institution information is not in the result.
- Form 8889 line 1 (coverage type) and the line 17a box are left blank. The 2026 data path does not compute Form 8889, so it prints only from `form8889_results=`.
- There are no 2026 entry screens: the Workspace and `taxora.form_screens` are 2025-only.

## 2026 batch 4 (2026-12-22)

- **2026 Form 8824 (UNVERIFIED).** i8824--2026 is not pinned; the line 15, 18 and 21 ordering follows the 2025 instructions and the result says so. Line 22 has no Form 4797 line number.
- **2026 Form 4797 is not final.** Form 6252 and 8824 business routes use keys without 4797 line numbers, except where the 2026 form face prints one (8824 line 17; 4684 lines 15, 3 and 34).
- **2026 Form 4684 Section A** refuses gains offset by losses from no declared disaster (Worksheet 1-1 is in the unpinned instructions).
- **2026 business page 1** (`taxora/business_2026.py`): supporting amounts are not recomputed or reconciled; the 1120-H 60%/90% tests are the reviewer's statement; no Schedules B, K, K-1, L or M.
- **2026 entry screens** do not save client data and cover one property / employer / firm on Forms 4684, 4137 and 8919. No person has run the window; no Windows check.
- **2026 calculator printing** fills computed amounts only (names, numbers, check boxes and descriptions stay blank). Unblock for all of the above: final 2026 instructions on irs.gov.

## State depth pass (2025, 2026-12-22, branch work/state-depth)

STATE-CA-NR. **California 540NR (`state_ca_540nr`, part-year and nonresident) built.** Official 540NR and booklet pinned. Schedule CA (540NR) Parts I-III are not built (California AGI is entered from Part II column E). Also not built: Schedule P (540NR), FTB 3506 and 3514. Readings to confirm: line 36 rate and line 38 and 39 percentages are rounded to four places; lines 51/52 use line 31 less line 11 after the AGI limitation; renter's credit is $5 (joint, HOH, surviving spouse $10) per full month from 6 to 12. *Closes when:* a preparer reviews it against the form and Schedule CA is built.

STATE-NY-203. **New York IT-203 (`state_ny_it203`), IT-213 and the State part of IT-215 (`state_ny_credits`) built** from pinned official files. The New York State amount column is entered as a total; IT-203-B, IT-360.1, IT-203-ATT, IT-196, IT-216, the New York City earned income credit and New York City part-year tax are not built. Reading to confirm: IT-213 line 8 is rounded to whole dollars. *Closes when:* a preparer reviews and the allocation schedules are built.

STATE-PA-SP. **Pennsylvania PA-40 part-year and nonresident path and Schedule SP built** from the pinned 2025 booklet. Class amounts must already be PA-taxable (Schedule NRH apportionment is not built). Schedule SP dependent-child exception and more than nine dependents are refused; deceased-taxpayer annualization is not computed. *Closes when:* a preparer reviews and NRH is built.

STATE-IL-SCH. **Illinois Schedules NR (Step 5), ICR and IL-E/EITC (Steps 4 and 5) built** from pinned official files. Schedule NR Column B totals are entered; the Expanded EITC Worksheet and Publications 108 and 112 eligibility rules are not built. *Closes when:* a preparer reviews and Column B is built line by line.

STATE-OH-CR. **Ohio Schedule of Credits lines 6-8 and 13-16 built** from the pinned booklet. Credit eligibility is the preparer's. **Nonresident and part-year (IT NRC) not built:** the booklet carries instructions but not the form's computation; `.../2025/it-nrc.pdf` on dam.assets.ohio.gov returned 404 on 2026-12-22. *Closes when:* the official 2025 IT NRC form is downloaded and pinned.

STATE-NC-PN. **North Carolina Schedule PN taxable percentage and the other-state tax credit worksheet built** from the pinned D-401. Schedule PN Part B lines 1-20 are entered as totals; D-400TC other credits are not built. *Closes when:* a preparer reviews and Part B is built line by line.

STATE-VA-763. **Virginia Form 763 nonresident return built** from the pinned official form and instructions. Line 18 uses the rate schedule, not the Tax Table (same decision as Form 760). Form 760PY (part-year residents) and Schedule 763 ADJ are not built. *Closes when:* a preparer reviews and 760PY is pinned and built.

STATE-NJ-NR. **New Jersey NJ-1040NR (nonresident and part-year nonresident) built** from pinned official files. The line 41 ratio is kept to four places (reading). Line 22 is used for the pension exclusion; allocation worksheets (Parts II, III, NJ-NR-A), NJ-BUS schedules and NJ-2210NR are not built. Part-year deductions and credits other than exemptions must be entered prorated. *Closes when:* a preparer reviews it.
## State entry screens and official-PDF printing (2025, 2026-12-22)

STATE-UI. **Built:** `taxora/entry_states.py` and `taxora/ui/entry_states.py` (one screen generated from each state function's parameters), `taxora/print_states.py` with `data/state_print_maps/` (built by `scripts/build_state_print_maps.py`, each map checked on a rendered page with a marker value per line). Active only with `TAXORA_STATES`; KY, ME, MI, RI, UT, VT screens are labeled unverified.
*Open:* no person has compared the print maps or screens on Windows; maps cover only lines a sample resident calculation returned, so conditional lines may be listed as "copy by hand"; lines with two candidate boxes are left unmapped; identity fields, check boxes, loss ovals and schedules are not filled; screen entries are not saved with the client. States without printing and why are listed in `docs/WHAT_IS_MISSING.md` section 6. LA has no screen. *Closes when:* a person checks each printed copy against a worked return and the remaining boxes are mapped.

STATE-R8-MERGE. **Dec 23 state branches merged (2026-12-24).** `work/r8-states-a` (Montana CIT and PTE, North Dakota 40, 58 and 60, the 1.000 ratio print fix) and `work/r8-states-b` (Iowa IA 1041, New Jersey NJ-1041, Connecticut CT-1041, plus two commits marked unfinished and untested) are merged into `claude/project-thread-g5b3yi` (PR #19); the state branches are kept. With `TAXORA_STATES=1` their 54 tests pass (MT, ND, CT, IA and NJ test files). **Still unfinished:** `taxora/state_nj_1065.py` (NJ-1065 with Schedules A, B, L, O, NJ-NR-A and NJK-1, NJ-CBT-1065 with Schedule T) and `taxora/state_nj_schedules.py` (NJ-BUS-1, NJ-BUS-2, NJ-DOP, NJ-WWC) have no tests, and their sources (1065part-2025, 1065i-2025, cbt1065-2025, cbt1065i-2025, schedl-2025, resbus1/2, nonresbus1/2, schedulenjcoj, schedulenjdop-wcc) are not pinned in `data/nj-2025-sources-sha256.json` and are not in the repository. www.nj.gov is refused by this environment's network settings (2026-12-24), so the rules could not be checked against the forms. *Update 2026-12-24 (later):* www.nj.gov is now allowed. The 2025 NJ-1065, its instructions, NJ-CBT-1065, Schedule L, NJ-BUS-1/NJ-BUS-2 (resident and nonresident), NJ-COJ and NJ-DOP/WWC are pinned in `data/nj-2025-sources-sha256.json`; `state_nj_1065.py` was checked line by line against them (lines 1-26, Partners Directory columns H-K at 6.37% and 9%, filing fee $150 per owner up to $250,000 with more than two owners, 50% installment, Schedules A, B, L, O, NJ-NR-A, NJK-1, NJ-CBT-1065 lines 1-14 and Schedule T) and has 7 hand-checked tests (`tests/test_state_nj_1065.py`); `state_nj_schedules.py` has 3 (`tests/test_state_nj_schedules.py`), and NJ-DOP line 4 is now floored at zero as the form says. Still entered or refused: Schedule B with more than five employees (the form allows an attached list), substitute allocation, amended-return floors, PTE-100, CBT-160-P (entered), and nothing calls NJ-1065 from a screen yet (UI).

## Estate, gift and exempt track (2026-12-24, entries G-1 onward)

G-1. **Form 709 split gifts with GST (built 2026-12-24).** `build_form709` takes split gifts marked `direct_skip` together with Schedule D: the Schedule D items for each donee must add up to the one-half shares, and their nontaxable portions stay within the annual exclusion Schedule A gave that donee. Not built: the spouse's own Schedule D allocations of GST exemption (the caller enters each item's column (c)) and the ETIP rules.
G-2. **Form 709 gifts to a spouse who isn't a U.S. citizen:** the $190,000 exclusion applies when every gift to that spouse is stated as nonterminable or a life estate with power of appointment (i709--2025 says the extra $171,000 must "otherwise qualify for the gift tax marital deduction"). Whether a gift qualifies is the caller's reviewed statement; QTIP is refused for that spouse.
G-3. **Form 706 Schedule M item checks rely on the caller's classification.** An item's interest (outright, life estate with power, insurance with power, charitable remainder trust, QTIP, joint and survivor annuity) and QDOT status are reviewed inputs; the five-condition tests, survivorship (section 2056(b)(3)), partial-interest fractions and the section 2056A tax on QDOT distributions are not built. For a spouse who isn't a citizen, Schedule W totals are refused so every QDOT item is listed and checked.
G-4. **Test environment (not code defects), full suite 2026-12-24 on the merged branch:** about 142 failures and 25 collection errors, all from pinned PDFs missing under `references/` (the canonical folder is on the owner's computer), `tkinter` and `pymupdf` not installed in this container. 5,971 tests passed. *How to fix:* run the suite where the `references/` folder is present (or fetch it with `python scripts/fetch_pinned_references.py`), install PyMuPDF (`pip install pymupdf`) and Tk (`python3-tk` on Linux; it ships with the Windows Python installer). The Form 1118 wiring tests marked NEEDS_REFS and the 2220 print tests then run too. With the 2025 federal folder fetched (2026-12-24): 6,168 passed, 14 failed and 25 collection errors, all from `tkinter`, `pymupdf` or `test_irs_manifest` wanting the other reference folders (state and niche manifests).
G-5. **Form 990 whole-return assembly** (`taxora/form990_return.py`) ties Parts I, III-XII and Schedule O (Part III line 4e to Part IX line 25 column (B) for 501(c)(3)/(4) organizations, added 2026-12-24). Part II is the signature block (nothing to compute); the schedules Part IV lists are not assembled into the return, and Part IV line 2 (Schedule B) still needs the caller's answer.
G-6. **Schedule J line 3 from Form 4626 (C-3 follow-up).** Line 3 is now figured from Form 4626 Part II when its entries are given, with lines 10 and 11 taken from Schedule J. Still entered: every AFSI amount and adjustment on Form 4626, the Part I applicable-corporation test years, and the Form 4626 safe harbor and Part IV Sections II-III and Part V, which `taxora/form4626.py` doesn't build. Form 8827 line 9 still takes the tentative minimum tax as entered for an applicable corporation.
G-7. **Form 1118 line 10 (7.1b follow-up).** Line 10 is taken as Schedule J line 2 less lines 1c, 1e and 1f, the same section 26(b) regular tax Form 8827 line 4 uses here; the American Samoa economic development credit the form also subtracts isn't built, so a corporation with that credit must check line 10 by hand. Schedules C-G, I, J and L of Form 1118 are still not built (their amounts are entered on Schedules A and B). The Form 1118 wiring tests need the pinned references, so in this container only the tests that mock the Form 1118 calculation run.
G-8. **Form 2220 for Form 990-T and 990-PF filers (C-1 follow-up).** `filer="990-T"` or `"990-PF"` uses the 5th-month first installment (990-PF), the 5th-month end of the penalty period (both) and the prior-year and large-organization rules; line 1 is the caller's total tax for estimated tax purposes. Not built: Schedule A for these filers (their tax isn't the 21% corporate rate), the penalty for any section 511 tax of a private foundation (Form 990-T Part III line 8 and Form 990-PF Part V line 8 are now figured from Form 2220 through `form_2220=...`), short and 52-53 week years (Regulations 1.6655-5), other filers (1120-S, 1120-L, 1120-PC and the like) and the Form 4466 quick refund.
G-9. **Form 1120 specified credits (C-2 follow-up).** Specified credits on Part III lines 4a-4z and their carryforwards now give Form 3800 lines 30 and 34 and are used under line 37. The empowerment zone employment credit (Part III line 3) now gives lines 22, 25 and 26 through `empowerment_zone` (2026-12-24). Still entered or refused for Form 1120: passive credits for closely held and personal service corporations (lines 23-24 and 32-33), carrybacks from 2026 (line 35), the 1-year carryback of unused 2025 credits, transfer and elective payment elections, and recapture.
G-10. **Form 990-PF Part XII (built 2026-12-24)** in `taxora/form990pf_core.py` `part12`, checked against both i990pf examples. The elections on lines 4b and 4c and the line 7 sources are reviewed inputs; Part XIII is now figured by `part13` (income test and the assets, endowment or support test, by 3 of 4 years or the 4-year aggregate); section 4942(j)(5) elderly care facilities, the new-foundation aggregation rule, Part I and the section 4942 tax on Form 4720 are not built.
G-11. **Form 2220 short tax years (built 2026-12-24 from Regulations section 1.6655-5 on eCFR).** `short_year` "initial" or "termination" gives the due dates, the under-4-months exemption, line 10 as line 5 over the number of installments and the prorated 2024 tax, checked against the regulation's examples 1-7 and 9-13 moved to 2025 dates. Not built, each refused with a message: Schedule A in a short year (1.6655-5(g), annualization over the short year's months), an initial year that also ends early, an S corporation's short year, a large corporation's short year using the 2024 tax for the first installment, the 1.6655-5(c)(1)(ii)(B) calendar-year payments election, the 1.6655-5(d)(4) unexpected-termination percentages (Schedule A only), and 52-53 week years (1.6655-5(f) deems them 12 months, but the month mapping for due dates needs section 441(f) rules that aren't built). The form has four columns; a short year with fewer installments fills only as many columns (a reading: the instructions don't say).
G-12. **Form 990-PF Part I (built 2026-12-24)** in `part1`: column totals and lines 27a-27c. Line 5a (gross rents) is in the columns and line 5b (net rental income) on its entry line, as i990pf says. Which other amounts go in columns (b) and (c) (net investment income and adjusted net income) is the caller's reviewed classification; the printed PDF has a field in every cell, so the form's shading can't be checked from it, and only revenue in column (d) is refused. Part IV (capital gains) and a whole 990-PF return assembly are not built.
G-13. **Form 990-PF Parts II-IV and the whole-return ties (built 2026-12-24).** `form990pf_core.part2` (balance sheets, line 30 must equal line 16 in both columns, the under-$5,000 rule for column (c)), `part3` (ties Part I line 27a to Part II line 29) and `part4` (capital gains, the 12/31/69 columns (i)-(l)); `form990pf_return.build_form990pf` ties Part I line 7 to Part IV line 2, line 8 column (c) to Part IV line 3 for operating foundations (0 for others), Part V to Part I, Part X to Parts IX and V, Part XI line 1a to Part I line 26 column (d), and Part XII to Parts X and XI, and leaves Parts X and XII out for operating foundations. Exempt foreign foundations (Heading items D1 and D2) were added the same day: no Part IV or Part I line 7, and the 85%-test (section 4948(b)) foundation leaves Parts IX-XII out unless it claims operating status. Not built: taxable foreign foundations (they file Form 1040-NR or 1120-F and skip Part V), the 85% test's own computation (attached, not figured), Parts VI-A, VI-B, VII, VIII, XIV-XVI (questions and lists, no figures to tie), Part XII for an operating foundation in a year it didn't claim the status, and Part IV line 3 figured from dates (it is entered, since lump-sum publicly traded rows carry no dates). Part I lines 7 and 8 take only columns (b) and (c); Part I line 8 column (c) nets a Part IV short-term loss against the debt-financed short-term gain (a reading of i990pf line 8).
G-14. **Form 706 Part VI portability (built 2026-12-24)** in `form706_return.build_form706(part6=...)`: Section D (DSUE received from predeceased spouses) gives Part II line 9b, so line 9b can no longer be entered directly; Section C (DSUE portable to the surviving spouse) is figured from Part II lines 5, 9a, 9d and 10 and the entered lifetime gifts on which gift tax was paid or payable (the i706 Line 7 Worksheet Part B line 6, not built), and is marked preliminary when Schedule M holds a QDOT. Section D needs the decedent's date of death (spouses must have died before it) and caps each column D at the basic exclusion amount for the year that spouse died (i706 table); it doesn't check the predeceased spouse's own Form 706 figure. Section A and B questions and the section 2010(c)(5)(A) election statement are answers, not figures. The Restored Exclusion Amount on line 9c stays entered.
G-15. **Form 706 Part II lines 4 and 7 from lifetime gifts (built 2026-12-24)** in `taxora/form706_prior_gifts.py` (Worksheet TG, the Line 4 Worksheet and the Line 7 Worksheet Parts A and B, i706 Rev. 9-2025) and `build_form706(prior_gifts=...)`, which also takes Part VI Section C line 2 from Part B line 6. The worksheet's Row (h) (DSUE and Restored Exclusion Amount applied through each period, from each year's Form 709 Schedule C) is entered, and Row (m) is kept at zero or more (a reading). The rows are per period as the caller gives them; gathering them from the decedent's earlier Forms 709 isn't built.
G-16. **Form 1120 Schedule C line 3, dividends on debt-financed portfolio stock (built 2026-12-24)** in `taxora/form1120_schedule_c.py`: section 246A(a) percentage and the 246A(e) cap at the allocable interest, per dividend, with the result in `line3_statement` (the statement i1120 says to attach) and the line 3 parts carried into the section 246(b) worksheet by ownership. Entered, not figured: the average indebtedness percentage (section 246A(d), which needs the base-period averages of debt and basis), the allocable interest, and the amount eligible under section 245(a) (U.S.-source portion) or section 854(b) (a RIC's notice). Each line 3 row names its payer (domestic, a section 245(a) foreign corporation owned at least 10%, or a RIC); line 14 now takes foreign dividends with no deduction, with the provision named, so a foreign payer's foreign-source remainder ties to page 1 line 4. The line 3 and line 14 statements travel with the calculated print set as `statements`; they aren't laid out as pages yet.
G-17. **Form 706 alternate valuation test (built 2026-12-24).** `build_form706` figures an electing estate's return again at date-of-death values and refuses the election unless both the gross estate and Part II line 20 (estate tax plus GST tax) go down (section 2032(c)). Inputs that change with the valuation (Schedule M, U, Q or R, deductions, Part V entries, Part II entries) are passed as `date_of_death_comparison`; without them the same inputs are reused for both runs. The six-month rule for property sold or distributed (section 2032(a)(1)) stays in the alternate values the caller enters.
G-18. **Schedule C (Form 990) Part III-B and the Form 990-T proxy tax (built 2026-12-24)** in `taxora/form990_schedule_c_part3b.py`, checked against the i990sc 2025 workpapers for Organizations A, B and C; `form990t(schedule_c_part3b=...)` fills Part II line 3 with 21% of Part III-B line 5. The Part III-A exemption questions (whether Part III-B applies at all) and the section 162(e) cost allocation behind line 2a stay the caller's reviewed answers; the proxy tax statement to attach to Form 990-T isn't laid out.
G-19. **Form 709 Schedule D line 5 and the trust direct-skip rule (built 2026-12-24)** in `taxora/form709_schedule_d.py`: `indirect_skips` gives the section 2632(c) automatic allocation (chronological, GST trusts or election 3, none for elections 1 and 2, up to each value and the unused exemption after lines 4 and 6, line 6 being taken first); a direct skip to a trust keeps a nontaxable portion only when section 2642(c)(2) is met. Whether a trust is a GST trust (section 2632(c)(3)(B)) is the caller's answer; the ETIP rules and the election statements stay open.
G-20. **Schedule PH (Form 1120), personal holding company tax (built 2026-12-24)** in `taxora/form1120_schedule_ph.py`, wired into `form1120_chain.compute(schedule_ph_inputs=...)` so Part I lines 1 and 2 come from page 1 lines 28 and 19 and line 26 fills Schedule J line 8. Uses the Rev. 11-2015 schedule and Dec. 2016 instructions (still current); they aren't in `data/irs-2025-pdf-sha256.json` because that manifest holds 2025 revisions only. To pin them, add f1120sph.pdf (sha256 17a441d7...f075) and i1120sph.pdf (sha256 91db6912...4ff8) to the source registry the way the Rev. 2019 Schedule M-3 (Form 1120-S) was pinned. Entered, not figured: the section 545(b)(2) contribution limit (line 6), the prior-year NOL under section 545(b)(4) (line 7), the tax on net capital gain (line 8b), the dividend carryover (Part VI line 4), the copyright, software and film exclusions, line 23, and the Part IV value percentages. The section 563 / 547 deficiency dividend rules aren't built.
G-21. **Form 1139 (Rev. December 2025), corporate tentative refund (built 2026-12-24)** in `taxora/form1139.py`: farming and non-life insurance NOLs (2 years, the 80% limit for years beginning after 2020 except insurance), net capital losses (3 years, within capital gain net income and without producing an NOL), and unused general business credits (1 year, within the Form 3800 limit), lines 11-28 with released credits reported. Entered: lines 17, 18, 21, 24 and 25 after carryback, each year's capital gain net income, the pre-2018 part of line 14, the section 250 deduction, any other line 16 tax (section 1291) and the credit available. Audit fixes the same day: the credit limit is the corporate Form 3800 one (25% of net income tax over $25,000; no tentative minimum tax), an NOL and a capital loss carried back together need all 3 columns with the NOL only in the last 2, and line 16 and line 20 before carryback are checked. Not built: carryback years before 2018, consolidated groups (line 5), section 1341(b)(1) (line 29), section 965 years, and the 2018-2020 five-year NOL carrybacks (closed for 2025 losses).
G-22. **Form 4466 (Rev. December 2025), quick refund of estimated tax (built 2026-12-24)** in `taxora/form4466.py`: lines 1-8a with the 10%-and-$500 test, and the section 6655(h) excessive amount once the return is filed. The PDFs are not pinned yet: to pin them, add f4466 (sha256 e29b8cfd5f6ff7dec7baddfccde28d761455abb5a3bdba65ad8cf538706ffe1a) and i4466 (sha256 07a7af354716cb6f88b3967883a3658278cc671c9ab177e0b63afefe445094d1), both from irs.gov/pub/irs-pdf, to the pinned reference list. Form 2220 inside the Form 1120 return now accepts a quick refund on Schedule J line 15: Regulations section 1.6655-7(f) (eCFR) treats it as not made for the underpayment and its period, so line 14 stays the gross estimated payments. Not built: the section 6655(h) addition to tax itself (the IRS figures and bills it; interest from the refund date to the 15th day of the 4th month after year end), direct deposit lines 8b-8d and the deposit record (entry, no math).
G-23. **Form 2220 52-53 week years (built 2026-12-24 from Regulations section 1.441-2(c)(1) on eCFR).** `week_52_53` True takes the actual first and last days; due dates and the Part IV end come from the year deemed to begin on the first day of the nearest month and to end on the last day of the nearest month, while the penalty days run on actual dates. A short 52-53 week year is refused. Disaster relief: `postponed_due_dates` (one entry per installment, a date or None) replaces line 9 dates with the IRS-announced ones (i2220 line 9 note); the dates are entered, since each relief notice sets its own. Still not built in C-1: underpayment periods past March 15, 2027, and a due date postponed past the penalty period.
G-24. **Form 8810 (2025) Part II for Form 1120 closely held and personal service corporations (built 2026-12-24)** in `taxora/form1120_8810.py`, from the 2025 instructions (served at irs.gov/pub/irs-prior/i8810--2025.pdf, sha256 f96c40cfc833011eff70802e9caa7917f648221ecdbd4a04aa97584794d7d8f1; not pinned yet, add it to the pinned list): Computation for Line 7 lines A-Q at 21%, the line 7 zero cases, lines 5a-9 and Worksheet 6. `form3800_corporate(..., passive_8810=...)` puts the allowed credits on Form 3800 lines 3, 24 and 33 (this year's passive credits on 2, 23 and 32) and uses them with the 2025 credit. Assumption: line P isn't taken below zero. Not built: PTP credits, Part III basis election for Form 1120 (the Form 1120-H module has one), Part I loss worksheets (line 1d and line 2 are entered).
G-25. **Form 1120 Schedule C lines 16a-21 (built 2026-12-24)** in `taxora/form1120_schedule_c.py`, from f1120--2025 and i1120--2025 lines 16a-21: 16a (section 964(e)(4) subpart F inclusion eligible for section 245A, 100%), 16b, 16c, 17 (GILTI), 18 (section 78 gross-up), 19 (IC-DISC/former DISC dividends without a deduction) and 20 (other dividends) in column (a) from reviewed amounts on their own forms (5471, 8992), and line 21 (section 247: 40% of the smaller of a public utility's preferred dividends paid or taxable income without it; no limit in an NOL year). Printed on page 2 (rows checked against the generated field map) and in the text print. The inclusion amounts themselves (Forms 5471 and 8992) are entered, not figured here. Also: Schedule C no longer refuses an NOL carryover deduction on line 29a; the worksheet starts from line 28 (before line 29a) and the section 246(b)(2) NOL-year exception looks only at this year's own loss.
G-26. **Form 706 Schedule R-1 and the inclusion ratio (built 2026-12-24)** in `taxora/form706_schedule_r.py`: `schedule_r1` (f706sr1--2025 Part II lines 2-9, tax-inclusive / 3.5, or 40% when the property won't bear the tax per i706), whose line 7 total gives Schedule R Part I line 6 (`schedule_r1_list`), and `inclusion_ratio` (the i706 worksheet for Part I line 9 column E, applicable fraction rounded to the nearest one-thousandth, Regs. 26.2642-1(a)). Still not built from E-8: skip-person, direct skip and trust classification, and the special QTIP election text.
G-27. **Form 706 Schedule U date-of-contribution worksheet (built 2026-12-24)** in `taxora/form706_schedule_u.py` (`contribution_date_values`): per the i706 Schedule U Caution, lines 4, 5, 7 and 10 at the date of contribution give worksheet lines 6-14, whose line 14 goes on Schedule U line 14, while lines 4, 7 and 15-20 keep the estate tax values. Still not built from E-7: the section 2031(c)(5) recapture and the qualified-organization and perpetuity tests (attestations).
G-28. **Form 990-PF Part XV-A (built 2026-12-24)** in `taxora/form990pf_core.part15a`, optional `part15a` input of `build_form990pf`: columns (b), (d), (e) by line, line 12 and 13, each line tied to Part I column (a) by the i990pf comparison table (special-event expenses taken out of the line 11 tie), and the line 13 worksheet back to Part I line 12. Business and exclusion codes and the Part XV-B explanations are entered with the screen (not math).
G-29. **Audit of the 2026-12-24 round (Forms 8810, 1120 Schedule C, 706 Schedules R/R-1/U, 990-PF Part XV-A): 3 findings fixed.** Form 8810 Worksheet 6 now gives the rounding remainder to the largest credit and never lets a row's allowed credit go negative, and the 2026 carryforward is listed row by row (two credits from one activity stay apart). Schedule C line 21 keeps the taxable-income limit unless this year itself has an NOL (an NOL carryover that offsets income isn't one). Also: Schedule C worksheet line 2 now subtracts line 16a's section 245A deduction like line 13's, because section 246(b)(1) leaves only 243(a)(1), 245(a)/(b) and 250 out of its base; the printed worksheet line 2 names only lines 10-13, so this follows the statute where the worksheet is silent.
G-30. **Form 990-T trust tax at capital gain rates (built 2026-12-24)** in `taxora/form990t.py`: `trust_schedule_d_tax` given as the Schedule D (Form 1041) line 18a/19 column (2) gains and qualified dividends figures Part II line 2 through Schedule D (Form 1041) Part V (`form1041_schedule_d.part_v`) on the Part I line 11 UBTI. Per the i990t Caution, a trust with more than one unrelated trade or business enters only the gain included in Part I. A number is still accepted as a reviewed entry.
G-31. **Form 1118 Schedules C and D (built 2026-12-24)** in `taxora/form1118_deemed_paid.py`: Schedule C columns 9-10 (checked against i1118 Example 1: 40,000, 160,000 and 192,000) and Schedule D Parts I-II (inclusion percentage, 80% of column 3). A category's optional `schedule_c` rows in `form1118.compute` must total its taxes deemed paid. The forms print no rounding for the ratios; products use the unrounded ratio, rounded to the cent. Schedule E Parts I-II (columns 10-11 and 13-14; columns 12-16 entered) and Schedule G (lines A-I, with Schedule E columns 12+15 added to line F and 13+16 to line H) were added the same day; a category's optional `schedule_e` adds column 11 to the taxes-deemed-paid tie and `schedule_g` must total Schedule B Part II line 3. Not built: Schedule E column 14 into Schedule B column 2(b)(1) (taxes paid stay entered), Schedule I, Schedule J, and a 951A category in the Form 1118 path (PAS, GEN and FB only), so Schedule D's column 4 is reported but not yet carried into Schedule B.
G-32. **Schedule J (Form 1118) (built 2026-12-24)** in `taxora/form1118_schedule_j.py`, from the current Rev. December 2020 form and instructions (irs.gov/pub/irs-pdf/f1118sj.pdf sha256 a83c124a8834491443d1fbd29484026453f308232c6b2b83788bb1199c17c096 and i1118sj.pdf sha256 e1bb5b0214827003ed7b0597b412cd4858c470a578fe7951607938a8c0956219; not pinned yet, add them to the pinned list): Part I lines 1-11 (loss allocation, OFL and ODL creation, OFL recapture at 50%, recharacterization from Part II balances, ODL recapture at 50%), Parts II-IV balances, reproducing the instructions' Examples 1-3. `form1118.compute(..., schedule_j=...)` takes line 1 from Schedule A and uses line 11 as each category's Schedule B Part II line 7. Not built (refused): the elections to recapture more than 50% of an OFL or up to 100% of a pre-2018 ODL, and disposition recapture (section 904(f)(3)).
G-33. **Audit of the Form 1118 Schedules C-J and Form 990-T round (2026-12-24): 5 findings fixed.** Schedule J line 2 now spreads the smaller side (so the fully absorbed categories end at exactly zero, with no stray cents booked as an OFL), the ODL recapture limit is 50% of line 6 column (vi) (not line 8), and OFL and ODL recapture never take an account below zero after the year's other reductions (the instructions name the line 1 balance as the cap; capping at what is left is our reading so a valid case isn't refused). Form 990-T's trust tax takes Schedule D (Form 1041) lines 18b and 18c and Form 4952 line 4e and routes to the Schedule D Tax Worksheet as Form 1041 does.
G-34. **Form 1118 section 951A category (built 2026-12-24).** Schedule A and Schedule B take the 951A category; its taxes deemed paid tie to Schedule D Part II column 4 (`schedule_d`), and it has no Schedule K and no line 5 (section 904(c): no carryback or carryover). Schedule I (Form 1118, foreign oil and gas taxes) isn't served by irs.gov at irs-pdf or irs-prior, so Schedule G line B stays entered; if Alex has a copy, add it to the references to build it.
G-35. **GST generation assignment and skip persons (built 2026-12-24)** in `taxora/form706_gst_generation.py`, from the i706 (Rev. 9-2025) direct-skip rules: family lines through the transferor's or spouse's grandparent, marriage, birth-date bands (12 1/2 years, then 25), the youngest-generation rule, the predeceased-parent rule (with the 90-day rule and the living-descendant exception, the facts entered), charities, and when a trust is a skip person. It is a helper for deciding which transfers go on Schedule R/R-1 (Form 706) and Schedule D (Form 709); those schedules still take the amounts the preparer lists. Whether a person holds an interest in a trust is entered.
G-36. **Form 709 Schedule D ETIP transfers (built 2026-12-24)** in `taxora/form709_schedule_d.py`: an item still in its estate tax inclusion period is refused (the GST comes when the ETIP closes); an item with `etip_close` takes the value at the close on a timely return, or at filing on a late one, with no annual exclusion, and names the year and Schedule A item of the gift (i709 2025 "Transfers Subject to an ETIP" and "How to report GSTs after the close of an ETIP"). The "ETIP" heading and the short-form completion of Parts I and II are for the screen and print.
G-37. **Audit of the GST generation, ETIP and 951A round (2026-12-24): 5 findings fixed.** The birth-date rule now applies only to transferees not placed by family or marriage (section 2651(d)); the predeceased-parent rule also covers descendants of the spouse's line (section 2651(e)(1)); the Form 709 ETIP value at filing is used only when exemption is allocated on the late return; and the HOA preview no longer fails on a 951A category without Schedule K.
G-38. **Form 706-GS(D-1) refigured inclusion ratio (built 2026-12-24)** in `taxora/form706_gs_d1.py` (`redetermined_ratio`, item key `redetermined` with line 5 Yes): Regs. 26.2642-4(a) and (a)(1) on eCFR, the nontax portion before each addition or allocation plus the exemption allocated, over the value after, rounded to the nearest one-thousandth. A charitable lead annuity trust's ratio is figured too (`clat_ratio`, Regs. 26.2642-3: exemption grown at the charitable deduction rate, compounded annually over the whole-year lead period, over the value after the lead annuity). Consolidated trusts are figured too (`consolidated_ratio`, Regs. 26.2642-4(a)(2)). Still refused from E-13: part-year lead periods, ETIPs, the pre-1985 trust allocation fraction and non-2025 distributions. Audit 2026-12-24: the death tax and charitable reductions apply only to the property added; a late allocation with no property added no longer needs line 5 Yes; a lead annuity trust with later contributions is refused; a zero denominator gives a ratio of 0.000 (26.2642-1(c)(2)); consolidated trusts go in as an entered inclusion_ratio.
G-39. **Form 1120 line 29a figured with Schedule C and Form 8993 (built 2026-12-24)** in `taxora/form1120_chain.compute`: with the carryover vintages and no line 29a, the 80% base is line 28 less the special deductions other than section 250 (section 172(a)(2)(B)(ii)(I)), taken from a Schedule C pass without section 250; Form 8993 then limits section 250 by taxable income after the NOL. Still refused: a Schedule C line 21 (section 247) deduction, whose limit comes after the NOL while the 80% base comes after it, and a section 246(b) worksheet that splits its limit between dividends and section 250 (the final section 250 regulations give no order; enter line 29a reviewed).
G-40. **Form 706-GS(T) whole return (built 2026-12-24)** in `taxora/form706_gs_t.form706gst_return`: any number of Schedules A (lines 6a1-6a6, line 6b for the rest), lines 7-10a, Part II lines 3-5 with their Part IV statements, and the Schedule A Part I answers on lines 1-3 and 6. Alternate valuation needs each item's termination-date value and is refused unless it lowers both the total value and the total GST tax (i706gst--2025, Line 6). The inclusion ratio stays an entered figure (use `form706_gs_d1.redetermined_ratio` or `clat_ratio` to figure it). Still refused: terminations before 2013 and the continuation-page lines 9, 13 and 19 (put every item in the one list instead).
G-41. **Form 1120-X tied to a corrected Form 1120 (built 2026-12-24)** in `taxora/form1120x_amended.amend(corrected_return=...)`: column (c) lines 1, 2 and 4 come from a corrected `form1120_chain.compute` (line 11; lines 27 + 29c; line 31), per i1120x Column (c). Questions A and B take the election named, Part II takes one explanation per changed line, and the carryback box lists the Copy Only attachments. Column (c) payment lines 5a-5g stay entered, since the chain takes payments as one total.
G-42. **Audit of the 1120 line 29a, 706-GS(T) and 1120-X round (2026-12-24): 5 findings fixed.** Line 29a is now refused when either tier of the section 246(b) worksheet (lines 8 or 21) splits its limit with section 250, ahead of the Form 8993 ties; the 706-GS(T) alternate valuation test runs per termination date and needs every same-date Schedule A to elect; bad 706-GS(T) items and missing Schedule A inputs raise a plain refusal; Form 1120-X questions A and B take only text; line 5d now has all three columns.
G-43. **Form 709 partial marital shares and the line 12 annuity election (built 2026-12-24)** in `taxora/form709_schedule_a_deductions.py`: `deductible_fraction` for a fractional QTIP election or a spouse's income right or power over only a share (i709--2025 Line 4), treatment `joint_survivor_annuity` as the automatic section 2523(f)(6) QTIP with `elect_out` for line 12, and `special_qtip` (column (m)) carried for Schedule D. Refused: a partial share for a donee who also has an annual exclusion (the instructions don't say how line 5 then works; enter lines 4 and 5 by hand).
G-44. **Form 706 Schedule Q section 2013(f) box (built 2026-12-24)** in `taxora/form706_schedule_q.py`: per i706--2025 "Section 2032A additional tax", worksheet lines 1 and 9 take the property at FMV and line 10 takes the additional estate tax paid, only when the tax was imposed no later than 2 years after the decedent's death. The instructions name only line 10 for the tax; line 16 takes it too since the G-46 audit. Still not built: the foreign-situs section 2014 computation and the community-property reduced adjusted gross estate.
G-45. **Form 990 schedules wired into the return (built 2026-12-24)** in `taxora/form990_return.build_form990(schedules=...)`: Schedule D Parts VI, XI and XII, Schedule G Parts II and III, Schedule I Parts II and III and Schedule M are figured from the return's own Part X, Part I, Part IX and Part VIII figures. Schedule G Part III must equal Part VIII lines 9a-9c (i990sg Rev. 12-2024 TIP); Part II, which lists only events over $5,000, can't exceed lines 8a and 1c. Schedule G and I are still the Rev. 12-2024 postings (no 2025-named copy at irs.gov). Required parts not given are listed in `required_not_figured`; the other schedules stay separate calls. Updated 2026-12-24: Schedule D Part V, Schedule L Parts I-IV (Part X lines 5, 6 and 22; Part VIII line 12), Schedule N (Part IV lines 31 and 32; Part X lines 16 and 26) and Schedule R Part VI (Part X line 16; Part VIII line 12) are wired the same way. Schedule F Parts I-IV (Parts II and III must total the Part IX line 3 split between foreign organizations and foreign individuals; this assumes every foreign grant, including those of $5,000 or less, is entered) and Schedule H Part I line 7 and Part II (against Part IX line 25 column (A)) are wired too. Schedule J Parts I-III are wired too, with each Part II person's columns (B) tied to that person's own Part VII Section A columns (D) and (E), matched by name. Still separate calls: Schedules A, B, C, E, H Parts III-VI, K and R Parts I-V.
G-46. **Audit of the Form 709 shares, Schedule Q 2013(f) and Form 990 wiring round (2026-12-24): 4 findings fixed.** Form 709 line 12 now lists the annuity's own Schedule A `item` (required with elect_out) instead of a list position, and column (m) is refused on an elected-out annuity; Schedule Q takes separate FMV increases for lines 1 and 9 (line 1 no more than line 9) and adds the additional tax to line 16 as well, under section 2013(f)(2) (the instructions name only line 10, so a reviewer should confirm); Form 990 `required_not_figured` now works by Part IV line, with the other required parts in `required_outside_this_return`.
G-47. **Schedule I (Form 1118), foreign oil and gas taxes (built 2026-12-24)** in `taxora/form1118_schedule_i.py`, wired into `form1118.compute` as a category's `schedule_i`: the Rev. December 2021 schedule (still current per i1118 Rev. 12-2025) is served at irs.gov/pub/irs-pdf/f1118s1.pdf (sha256 336da539...), which G-34 had missed. Part II line 4 must equal Schedule G line B, and Part III line 3 is added to the Schedule K carryover on Schedule B line 5. A combined oil and gas loss leaves Part II line 2 at zero (the schedule doesn't say; a negative limit would reduce more than the taxes). The carryover on Part III line 2 and the section 907(c)(4) recapture stay entered with their attached computations. To pin the PDF on your computer, save f1118s1.pdf as references/federal/irs/2025/f1118si--2021.pdf.
G-48. **Form 8611 line 11 interest for a calendar-year recapture (fixed 2026-12-24)** in `taxora/hoa_form8611.py`: the recapture year's unextended due date had to fall in the recapture year itself, which refused every calendar-year return (a 2025 return is due April 15, 2026). It now takes that year or the next, like the prior-year date. The C corporation Schedule J line 9b path uses the same computed interest (test in tests/test_form1120_chain.py), so checklist 7.1a's open C corporation recapture computation is covered.
G-49. **Audit of the Form 1118 Schedule I, Form 8611 and Form 990 wiring round (2026-12-24): 6 findings fixed.** Form 1118: the Schedule I oil and gas carryover now takes the room under line 11 first (section 907(f) before 904(c)) and Schedule K uses what is left; Schedule B line 5 is now Schedule K line 3 column (xiv) plus Schedule I Part III line 3, as i1118 line 5 says (it was the Schedule K amount used; line 14 is unchanged). Form 990: Part IV lines 15 and 21 test each recipient, so a total over $5,000 now needs the reviewer's answer; Schedule H's total expense leaves out bad debt and adds the joint venture share (i990sh Worksheets 1 and 3); Schedule L Part II is tied to Part X only when Part IV line 26 is Yes. Form 8611 due dates may fall up to two years after a fiscal year's start.
G-50. **Schedule A (Form 990-T) Parts VI-IX (built 2026-12-24)** in `taxora/form990t.py` (`controlled_organizations`, `investment_income`, `exploited_activity`, `advertising_income`, and `schedule_a(controlled=, investment=, exploited=, advertising=)`): they fill Part I lines 8-11 and Part II lines 12 (excess exempt expenses, not more than the line 4 gain) and 13 (excess readership costs, the lesser of the line 4 gain and line 7) per f990tsa--2025 and i990t 2025. Part X (officers' compensation attributable to the unrelated business, `officers=`) now fills Part II line 1. Still entered: the section 512(b)(13) amount of each specified payment included in gross income (columns 5 and 10, including the excess qualifying specified payments rule), and the section 512(a)(3)(E) set-aside limit for 501(c)(9) and (17) organizations (column 4).
G-51. **Audit of the Form 990-T Parts VI-IX and Schedule J wiring (2026-12-24): 4 findings fixed.** Schedule A refuses Part V debt-financed income together with Part VII (a 501(c)(7), (9) or (17) organization reports it all on Part VII); a Part VII set-aside can't be more than that row's net investment income (an inference: a set-aside takes otherwise taxable income, so it can't make a loss); bad Part VI and Schedule J inputs raise a plain refusal; and a return completing all Part IX columns must answer Schedule J as a section 501(c)(3) or (c)(4) organization.
G-52. **Form 990-PF Part IX line 4 larger cash amount and line 6 short period (built 2026-12-24)** in `taxora/form990pf_core.part9`: per i990pf 2025 Line 4, a cash amount larger than 1.5% of line 3 is taken with its attached explanation (`greater_cash_statement`; never smaller, never above line 3), and per Line 6 a short tax period uses 5% times the days over 365 (366 in a leap year).
G-53. **Form 990-EZ Parts IV-VI (built 2026-12-24)** in `taxora/form990ez_parts4_6.py`, wired into `form990ez(other_information=...)`: Part IV officer rows and totals; Part V answers with the schedules they call for (C Parts I and III, L Parts I and II, N, Form 8886-T), the Schedule O explanations for lines 33, 34, 35b and 44d, line 38b tied to the Schedule L Part II total, line 39 (501(c)(7) only, within line 9), line 40 by type of organization, and a refusal when line 44a or 44b sends the filer to Form 990; Part VI for 501(c)(3) organizations with lines 50 and 51 (more than $100,000, columns (c)-(e) combined for employees per i990ez Line 50, at most five listed) and line 52 Schedule A. Lines 41-43 are carried as given.
G-54. **Audit of the Form 990-EZ Parts IV-VI and 990-PF Part IX round (2026-12-24): 3 findings fixed.** A negative Part I line 9 no longer stops Part V (line 39 is checked only when filled in); a section 4947(a)(1) nonexempt charitable trust completes Part VI, Schedule A and lines 40a-40d like a 501(c)(3) (i990ez Part VI and line 43); line 35c Yes is refused unless the organization is a 501(c)(4), (c)(5) or (c)(6).


STATE-FID. **State fiduciary returns added 2026-12-24 (personal/trust track).** Arizona Form 141AZ (`taxora/state_az_141.py`, 4 tests, the instructions' Judy Jones example reproduced: fiduciary share -1,672, Arizona taxable income 10,285): lines 7-31, Schedules A, B and C and the line 15d worksheet, from the pinned 2025 form and instructions. Not built: Schedule D, Schedules K-1 and K-1(NR), printing and a screen. Reading: Schedule C percentages, when left out, are each DNI share over the total to two decimals.
Colorado DR 0105 (`taxora/state_co_105.py`, 4 hand-checked tests): lines 1-49, Schedule B (DNI shares), Schedule E (part-year and nonresident apportionment) and Schedule F (3.47% AMT), from the pinned DR0105_2025.pdf. Schedules C and D (nonresident beneficiaries' Colorado income and 4.4% withholding) added later the same day. Not built: Schedule G detail. Readings: Schedule E and F ratios kept to four decimals of a percent; a negative line 11 gives no normal tax.
Kansas K-41 (`taxora/state_ks_k41.py`, 4 hand-checked tests): lines 1-24, Parts I-IV (5.2% / $1,196 + 5.58% schedule, Part II shares, the nonresident fiduciary exemption formula, 2.5% nonresident beneficiary withholding paid when $5 or more) from the pinned k-4125.pdf and k-41inst25.pdf. Entered: Part III columns B-D up to line 46, line 49 column C, credits. Reading: whole-dollar rounding (the booklet states none).
Oregon OR-41 (`taxora/state_or_41.py`, 4 hand-checked tests): lines 1-27, Schedules 1 and 2, the federal tax subtraction table ($8,500 down to $0 from $125,000 to $145,000) and the nonresident apportionment, rate schedule 4.75%-9.9%. Refused: part-year (Schedule OR-SCH-P not built). Entered: the line 5a limit, reduced-rate tax (line 9), OR-ASC-FID credits, kicker. Reading: a nonresident's line 8 limit uses the federal taxable income it reported.
West Virginia IT-141 (`taxora/state_wv_it141.py`, 4 hand-checked tests): page 1 lines 1-20, Schedule B, Schedule NR (column II apportionment, line 18 allocation percentage, line 26 income percentage to four decimals) and Schedule SB (4.82% nonresident beneficiary withholding), rate schedule 2.22%-4.82%, from the pinned it141.2025.pdf and instructions. Entered: the Tax Credit Recap total (line 6), Schedule B column II shares. Readings: whole-dollar rounding (as on IT-140); Schedule B column II defaults to column I; the line 18 percentage is not rounded before it is applied.
Arkansas AR1002F and AR1002NR (`taxora/state_ar_1002.py`, 4 hand-checked tests): page 1 lines 1-38C in columns A and B, Schedule A (capital gains: 50% of the net long-term gain up to $10,000,000, the $3,000 loss limit), the printed $2,470 standard deduction and $29 personal credit, the Regular Tax Table (the fiduciary table is the same; 212 rows read matched), and the AR1002NR apportionment (26C to six decimals, not over 100%), from the pinned 2025 forms, instructions and tax tables. Entered: lines 1-3 and 5-15, 18, AR1002-TC credits, the ESBT S-portion tax, payments, the AR2210 penalty. Readings: lines 21 and 26 not below zero; 26C is zero when line 19 column B is not positive. Refused: a nonresident with line 19 column A not positive while column B is. Not built: AR1002-TC, AR4-FID, the ESBT schedule, AR K-1FE, AR2210.
Arkansas AR2210 (`taxora/state_ar_2210.py`, 4 hand-checked tests): Parts II and III (10% a year on each quarter's underpayment), filling AR1000F/AR1000NR line 52B and AR1002F/AR1002NR line 38B when given as `ar2210`, from the pinned 2025 form and instructions; the instructions' worked example comes to its $67 total. Readings: line 8 adds the estimated tax paid for each period to a quarter of the withholding (the line's title and the example's "Payments"); a column A-C underpayment counts as paid on the next due date unless other dates are given, because the uncovered part is carried into the next column. Refused: an exception number together with the computation. Not built: AR2210A (annualized, exception 6).
Oklahoma Form 513-NR (`taxora/state_ok_513nr.py`, 3 hand-checked tests): pages 1-3 in columns A and B, the Oklahoma income percentage and the prorated tax, with the Trusts and Estates Income Tax Table (all 1,612 printed rows read matched `state_ok_fiduciary.fiduciary_tax`), from the pinned 513-NR-Pkt-2025.pdf. Reading: line 20 kept to two decimals of a percent, as for Form 511-NR (the form does not say). Refused: an ESBT or charitable trust's own tax computation. Entered: Form 511-CR credits, Form 561-NR-F (line 16), payments, OW-8-P interest. Not built: Part 2 (Oklahoma Schedule K-1).
Missouri Form MO-NRF Parts 1-5 (`taxora/state_mo_monrf.py`, 3 hand-checked tests): federal and Missouri distributable net income, the Missouri source fiduciary adjustment, the Missouri income percentage (whole percent), the Part 4 shares and Part 5 Missouri taxable income, which fills Form MO-1041 line 10 when given there as `monrf`, from the pinned MO-NRF_2025.pdf. Readings: the Part 4 rounding difference goes to the estate or trust; Part 5 line 9 not below zero. Entered: the Part 1 amounts, the Part 2 modifications, Form 5802 Part 2 line 5b. Not built: Part 6 (nonresident beneficiaries of a resident estate or trust).
California Form 541 (`taxora/state_ca_541.py`, 6 hand-checked tests, the booklet's Schedule G example reproduced: $60,000 taxable of $90,000): Side 1 lines 1-44, Schedules A, B and G, the 2025 rate schedule, exemption credits ($10, $1, $153), the S-portion ESBT tax at 12.3% and the 1% Behavioral Health Services Tax, from the pinned 2025-541.pdf and 2025 booklet. Refused: bankruptcy estates (Form 540), qualified settlement funds, REMICs. Schedule D (541) added later the same day (net gain or the $3,000 loss limit to Side 1 line 4). Not built: Schedules D-1, J, K-1 and P (541), the credit limitation worksheet, printing and a screen. Readings: whole dollars; Schedule G columns C and E rounded per line; Schedule B line 15 not below zero; the booklet's line 37-44 text uses older line numbers, so the form's own wording for lines 36-44 is followed.
Illinois IL-1041 (`taxora/state_il_1041.py`, 4 hand-checked tests): Steps 2-7 for resident and nonresident trusts and estates, the $1,000 standard exemption (none over $250,000 of IRC 67(e) AGI), the 1.5% trust replacement tax and the 4.95% income tax, from the pinned 2025 form and instructions. Refused: a short tax year that is not a first or final return (the exemption is prorated by days). Schedule NR (Steps 3-6: columns A to C, the sales factor to six decimals, the prorated $1,000 exemption) added later the same day with a hand-checked nonresident trust. Entered: Schedule NR column C amounts allocated to Illinois and lines 23c and 28b-49b, Schedules NLD, CR, 1299-D, 4255, Form IL-477, surcharges, Schedule D withholding. Not built: Schedules D, K-1-T and F, the business expense recapture worksheet, printing and a screen. Refused: Schedule NR when Form IL-1041 line 26 is zero or less.
North Carolina D-407 (`taxora/state_nc_d407.py`, 4 hand-checked tests): lines 1-17, Schedule A (additions and deductions shared by each beneficiary's total income over adjusted total income, or given by class) and Schedule B, the 4.25% rate, from the pinned 2025 D-407 and D-407A. Entered: Form NC-PE totals, Schedule B lines 1-4, D-407TC credits, payments. Not built: NC K-1, printing and a screen. Reading: beneficiary shares rounded to the dollar, the fiduciary taking the remainder.
Minnesota M2 (`taxora/state_mn_m2.py`, 4 hand-checked tests): lines 1-42 and 44-78 with the allocation of adjustments by share of federal DNI; the 2025 tax table, figured from the rate schedule at each row's midpoint (all 895 rows read from the instructions match; six rows could not be read from the layout) and the schedule from $90,000. Entered: Schedules M2NM, M2SB, NIIT, M1LS, M2MT, KF composite tax, credits, penalty, interest, Schedule EST. Not built: Schedule KF, printing and a screen. Readings: beneficiary column E shares rounded, the fiduciary taking the remainder; line 39 figured as line 26 plus lines 36-38 less line 34, so a penalty is not lost when line 35 is zero.
Massachusetts Form 2 (`taxora/state_ma_form2.py`, 4 hand-checked tests): lines 1-61 with the Form 1 tax table, the line 30 worksheet (12% collectibles), Part C 5% gains and the 4% surtax, from the pinned 2025 Form 2, instructions and Schedule 4% Surtax. Schedule B (Part A income, short-term losses, lines 39 and 40 to Form 2 lines 14 and 23) added later the same day. Refused: the optional 5.85% rate. Entered: Schedule B lines 24, 27, 29 and 34 (Schedule D and the worksheets), Schedule H, Schedules D, D-IS, E, IDD, the nonresident/charitable deductions, Schedules CRS, OJC, CMS. Not built: Schedule 2K-1, printing and a screen. Reading: line 47 not below zero.
North Dakota Form 38 (`taxora/state_nd_38.py`, 4 hand-checked tests): page 1, the Tax Computation Schedule Parts 1 and 2 (nonresident ratio to four decimals), the line 4b worksheet and line 4c (40% exclusions), Schedule BI (2.50% withholding or composite tax) and Schedule CR, from the pinned 2025 Form 38 and instructions. Entered: additions, U.S. interest, other subtractions, Schedule 38-TC credits, Schedule 38-UT. Not built: Schedule K-1 (Form 38), printing and a screen. Readings: line 4 not below zero; line 7c zero when 7b is zero or less.
Idaho Form 66 (`taxora/state_id_66.py`, 5 hand-checked tests): lines 4-35, Schedule A (Idaho percentage to four decimals, 0-100%, 100% for a negative federal and positive Idaho line 15), the exemption share, 5.3% over $4,811, the composite tax on line 16, the $10 building fund tax per unit, Schedule B line 2, from the pinned 2025 Form 66 with instructions. Refused: QFT and ESBT returns. Entered: Schedule A items, distribution and estate tax deductions, QBI deduction, line 15, Form 44 credits, recaptures, use tax. Not built: Form ID K-1, PTE-12, printing and a screen. Reading: the building fund tax counts the estate or trust when line 7 is above zero unless told otherwise.
STATE-PERSONAL-12-24. **State personal schedules added 2026-12-24 (personal track).** Minnesota Schedule M1MT (`taxora/state_mn_m1mt.py`, 3 hand-checked tests): lines 1-29 with the line 5 worksheet, the 2025 exemptions and phase-outs and the 6.75% rate, from the pinned m1mt-25.pdf. Entered: the lines from Form M1, Form 6251 and Schedules M1NC, M1MB, M1SA, M1M; Form M1 fills line 11 from it when given as `m1mt` (1 more test). Schedule M1MTC (the credit and its carryover, 2 hand-checked tests) added the same day; Form M1 fills Schedule M1C line 18 from it when given as `m1mtc` with `m1mt` (1 more test).
Minnesota Schedule M15 (`taxora/state_mn_m15.py`, 3 hand-checked tests): the required annual payment, the optional short method and the regular method (columns A-D, 7% for the days late), filling Form M1 line 27 when given as `m15`, from the pinned m15-25.pdf. Readings: lines 19 and 20 not rounded; an overpayment first makes up earlier underpayments still open. Refused: the annualized income installment worksheet (its line 13 amounts are entered). Entered: 2024 tax, the line 14 credits per period, the line 17 dates. Note: the annualized worksheet's single exemption reads $74,470 where Schedule M1MT reads $71,470; the worksheet is not built, so nothing here uses it.
California Schedule P (540NR) Parts I and II (`taxora/state_ca_540nr_p.py`, 3 hand-checked tests): AMTI, the exemption phase-out, the California AMT AGI, the prorated AMT itemized deductions and the California AMT rate (lines 38 and 42 to four decimals), from the pinned 2025 schedule and instructions. Refused: the exemption limit for children under 24. Not built: Part III credits. Form 540NR fills line 71 from it when given as `amt_schedule` (1 more test).
California FTB 5805 (`taxora/state_ca_5805.py`, 3 hand-checked tests): Part II, the short method and Worksheet II (installments 30%, 40%, 0 and 30%; 8% to June 30, 2025 and 7% after), filling Form 540 line 113 when given as `ftb5805`, from the pinned 2025 form and instructions. Readings: rate period 2 days for the first two installments count from June 30, which gives the instructions' maximum days; every payment pays the earliest open underpayment on its date; lines 11 and 13 rounded per column. Refused: the annualized schedule (Worksheet II line 1 entered instead). Entered: the 2024 tax, payments by date. Not wired: Forms 540NR and 541; the section 453A interest in line 63 is left out of line 1 when wired from Form 540.
Connecticut CT-6251 (`taxora/state_ct_6251.py`, 3 hand-checked tests): Parts 1 and 2 and Schedule A, from the pinned ct-6251_1225.pdf. Refused: the under-24 exemption and the Form 2555 worksheet. Forms CT-1040 (line 9) and CT-1040NR/PY (line 13) fill from it when given as `amt_schedule` (2 more tests).
Connecticut CT-2210 (`taxora/state_ct_2210.py`, 4 hand-checked tests): Parts 2 and 3 and the Schedule B interest worksheets (1% a month, a fraction counting as a whole month), with the farmer or fisherman rule and the January 31 filing rule, filling Form CT-1040 line 29 and CT-1040NR/PY line 31 when given as `ct2210`, from the pinned ct-2210_1225.pdf. Readings: Schedule B interest to the cent and the total to whole dollars. Refused: Boxes F and G (no interest). Entered: the 2024 tax, timely payments (line 15), late payments by month, Schedule A (annualized) lines 22-25, Box C actual withholding. Not wired: Form CT-1041.
New York IT-209 (`taxora/state_ny_it209.py`, 4 hand-checked tests): the noncustodial parent EIC (Parts 1-4) and Schedule B's comparison with the NYS EIC; the IT-209-I EIC table matched the federal 2025 table on all 1,004 rows read. Entered: earned income (Worksheets A and B), federal EIC, lines 38a-38c and 40. Not built: Schedule C (New York City EIC). Form IT-201 fills line 65 or 66 from it when given as `it209` (2 more tests).
New York IT-2105.9 (`taxora/state_ny_it2105_9.py`, 5 hand-checked tests): Part 1, the short method and the regular method (Schedules A and B at 9.5%, each underpayment to the next due date, payments within a period with their own factors), filling Form IT-201 line 81 when given as `it2105_9`, from the pinned 2025 form and instructions; the instructions' Schedule B Examples 1-3 give $79, $27 and $40. Readings: part-period factors truncate days / 365 to four decimals and the factor to five, as the instructions say; each column's parts are summed before rounding (Example 3). Refused: the annualized worksheets (line 25 entered). Not wired: Forms IT-203 and IT-205.
Massachusetts M-2210 (`taxora/state_ma_m2210.py`, 7 hand-checked tests): Parts 1 and 2 (8% a year, days / 365, each underpayment split into the four day periods of lines 16-19), the $400 exception, an overpayment paying an earlier underpayment first, filling `m2210_penalty` (the amount entered under Form 1 line 55 and Form 1-NR/PY line 59) when given as `m2210` on either return, with named boxes on both entry screens. Readings: lines 20-23 to the cent, line 24 in whole dollars; the day periods count through the line 14 date so lines 16-19 add up to line 15 (the form's "before 4/15/26" would leave out the last day). Refused: a farmer or fisherman without the installments entered (the form does not say how many installments a farmer owes), a waiver, fiscal years. Not built: Part 3 (its line 31 amounts are entered), Form M-2210F for fiduciaries, and the penalty's place in the Form 1 balance due (the form's own boxes under line 55 are not modeled yet).
Illinois IL-2210 (`taxora/state_il_2210.py`, 7 hand-checked tests): Steps 2-6 (required installments with the $1,000 and line 34a/b/d exceptions, withholding carried between quarters, Penalty Worksheets 1 and 2 at 2% for 1-30 days late and 10% after, the late-filing penalty capped at $250, and the Step 6 annualization), filling IL-1040 line 34 when given as `il2210`, with named boxes on the IL-1040 screen; the instructions' page 5 example gives $121.20 and $11.60 row for row. Readings: whole dollars outside column I, with line 8's and 10a's cents put in quarter 4; an unused payment made by April 15, 2026 is not applied in Worksheet 2 (it already counts on line 18). Refused: pass-through withholding without its quarters, a missing prior year without a line 34 box. Not built: the separate-return split of a prior joint return (line 3B is entered), Form IL-1040-X amounts.
North Carolina D-422 (`taxora/state_nc_d422.py`, 7 hand-checked tests): Parts I-III (the $1,000, no-2024-liability and farmer exceptions, the short method, and the regular method at 7% with payments applied in order to the earliest underpayment), filling D-400 line 26e when given as `d422`, with named boxes on the D-400 screen; unpaid installments give the instructions' 365, 304, 212 and 90 days. Readings: line 26 to the cent per column and line 27 in whole dollars; a payment made after its due date counts on line 17 of the first column due on or after it. Refused: the short method with unequal estimated payments. Not built: Form D-422A (its line 16 amounts are entered), the D-400 late-filing and late-payment penalties.
Colorado DR 0204 (`taxora/state_co_dr0204.py`, 7 hand-checked tests): Parts 1-4 (both exceptions, the 70% and 100%/110% required payment, the farmer box, 12% interest through December 31, 2025 and 11% to April 15, 2026, no fourth-column penalty when filed and paid by January 31, and the annualized schedule at 4.4%), filling DR 0104 line 46 when given as `dr0204`, with named boxes on the DR 0104 screen. Readings: DR 0204 line 1 is DR 0104 line 23 less lines 29-32; withholding (2b) is lines 24 and 28 (wage, nonresident real estate and beneficiary withholding, as the guide treats them) and the TABOR sales tax refund (line 38) is spread 25% a quarter with it, also in exception 2; the June installment is due June 16, 2025 (June 15 is a Sunday). Refused: a negative Part 4 line 26; fiscal years. Not built: line 45 delinquent payment interest.
Virginia 760C (`taxora/state_va_760c.py`, 8 hand-checked tests): Parts I-III (the $150 tests, the number of installments required, each column's overpayment and late payments applied earliest first to earlier underpayments, the four exceptions with their worksheets taxed by the Form 760 rate schedule, and the addition to tax at .00025 a day), adding to Form 760 line 32 when given as `form760c`, with named boxes on the Form 760 screen; the instructions' line 13 example (500 late in column A, 500 timely in B) comes out as described. Readings: a payment counts on line 10 for its own period unless it is marked as made late for an earlier installment; an amount still unpaid after the late payment table runs out is charged to May 1, 2026; whole dollars outside line 24. Not wired: Forms 760PY, 763 and 770. Not built: Form 760F (farmers, fishermen and merchant seamen).
Georgia 500 UET (`taxora/state_ga_500uet.py`, 8 hand-checked tests): lines 1-21 (the lesser of 100% of the 2024 tax and 70% of the 2025 tax over the installments required, withholding a quarter each, instruction E's carried excess, exceptions 1-4, 9% a year, the January 31 rule) and instruction G's farmer schedule, filling Form 500 line 42 when given as `form500uet`, with named boxes on the Form 500 screen. Readings: exceptions 1 and 2 are spread over the required installments cumulatively (the instructions show 70% x 25% for the first period only); the June installment is due June 16, 2025. Entered: the taxes that exceptions 1-3 compare against. Not wired: Form 501 (fiduciaries).
Arizona Form 221 (`taxora/state_az_221.py`, 7 hand-checked tests): Parts A and B and the annualized worksheet (the $1,000 and federal-relief exceptions, the four rate periods with the period 1-3 penalty compounded into period 4, the 10% limit, the waiver box, the January 31 rule), kept as Form 140 line 76 when given as `form221`, with named boxes on the Form 140 screen. Readings: period 4 uses 7%, the Department's rate for January-March 2026 (the form leaves it blank, and its table shows 6% from April 1, 2026; `rate_period_4` takes another rate); the June column counts from the printed June 16 start (14 days in period 1, where the instructions' chart says 15); the 10% limit is taken on each column's underpayment as the payments are applied, because the form's lines 13-15 would let one payment count for two columns. Not built: Form 140 lines 64-80 (so line 76 is not yet added to an amount owed), the wiring into Forms 140PY (line 85) and 140NR (line 83), Form 221-SBI.
Oregon OR-10 (`taxora/state_or_or10.py`, 6 hand-checked tests): the five exceptions, the required annual payment worksheet, regular or entered installments, and the running-balance underpayment interest worksheet (the withholding-date and rate-change day rules, .000247 and .000219 daily, each line rounded to the dollar), filling OR-40 line 44 (and box 44a with an exception) when given as `or10`, with named boxes on the OR-40 screen; the instructions' Catelyn examples give $19, $3 and $11. Readings: on a day with several events the order is withholding, the installment, then payments. Not built: the annualized income worksheet (its line 31 amounts are entered as required installments) and the wiring into OR-40-N (line 69) and OR-40-P (line 68).
Nebraska 2210N (`taxora/state_ne_2210n.py`, 6 hand-checked tests): lines 1-33 (the $500 and other exceptions, the 110% rule, payments applied to the earliest underpayment, 8% a year, the January 31 rule and the farmers and ranchers schedule), filling Form 1040N line 56 when given as `form2210n`, with named boxes on the 1040N screen. Readings: each installment's penalty is shown in its own column (same days as the form's carried line 19); line 22b is reserved, so 2026 days use the 8% the instructions give. Not built: the annualized income schedule (its installments are entered).
New Jersey NJ-2210 (`taxora/state_nj_2210.py`, 9 hand-checked tests): Parts I and II (the $400 test, 80% or two-thirds for farmers against the 2024 tax, the federal-style carry lines 7-13, exceptions 1-4) and Option 1 (quarterly balances x .018, .027, .036 and .025), filling NJ-1040 line 52 when given as `nj2210`, with named boxes on the NJ-1040 screen. Option 2 is built too: payments made after their due dates, entered with their dates, go to the earliest underpayment, and interest runs for each month or fraction at 10.75% (months starting before January 15, 2026) and 10.00% after. Entered: the exception worksheets' taxes. Also fills NJ-1040NR line 48 as Form NJ-2210NR (`nj2210nr`; the same arithmetic with the NJ-1040NR lines, pinned nj-2210nr-2025.pdf). Both 2025 forms give June 16, 2025 as the second due date (June 15 was a Sunday), which Option 2 uses. Also fills NJ-1041 line 32 (`nj2210`). Reading: the form names only NJ-1040 lines, so on the NJ-1041 line 1 is line 31, line 2 is lines 35c, 36c and 37, and estimates are those on line 34; an estate's or trust's exception 3 tax is entered from its own periods and factors.
Kansas K-210 for the K-40 (`taxora/state_ks_k210.py`, 5 hand-checked tests): Parts I and II with late payments counted to their dates (the instructions' June 28 example gives 13 days), the January 31 rule, farmers and fishers and exception 2, filling K-40 line 31 when given as `k210`, with named boxes on the K-40 screen. The Dec 23 standalone sheet (`state_ks_homestead.compute_k210`, the 'KS Schedule K-210' screen) now runs on the same schedule, so the two cannot disagree; it also figures line 10b for farmers and fishers, which it used to refuse.
Missouri MO-2210 (`taxora/state_mo_2210.py`, 7 hand-checked tests): Parts I-III with the short method, exceptions 1-4, farmers, the January 31 rule and 8% (2025 days) and 7% (2026 days), every payment paying the earliest open underpayment on its own date, filling MO-1040 line 55 when given as `mo2210`, with named boxes on the MO-1040 screen. The MO-1040 lumps lines 39-44, so the credits on lines 42-44 that line 1 subtracts are entered as `credits_42_44`. Entered: the 2024 tax, payments by period and the taxes the exceptions compare against. Not modeled: combat-zone extensions.
South Carolina SC2210 (`taxora/state_sc_2210.py`, 7 hand-checked tests): Parts I-III with the four 7% rate periods, boxes B (partial waiver), C (Schedule AI installments entered) and D (withholding by date), the $0 prior-year and farmer exceptions and the January 31 rule, filling SC1040 line 33 when given as `sc2210`, with named boxes on the SC1040 screen. Reading: a farmer or fisherman who did not file and pay by March 1 is figured as on federal Form 2210-F for South Carolina purposes (one installment of the lesser of 66 2/3% of line 3 and the 2024 tax, due January 15, 2026). Also fills SC1041 line 19 (as `sc2210`).
Iowa IA 2210 (`taxora/state_ia_2210.py`, 7 hand-checked tests): the $200 tests, 90% or 100%/110% of the 2024 tax, the short method with the full-payment reduction, and the regular method (fewer installments, Schedule AI installments entered, withholding by date, payments to the earliest unpaid installment) at .00027397 a day, filling IA 1040 line 35 when given as `ia2210`, with named boxes on the IA 1040 screen. Reading: the day counts include both ends, which is what the short method's .0667122 gives (the regular and short methods agree to the dollar). Farmers and fishers who are not exempt get IA 2210F (`compute_ia2210f`, pinned m4398.pdf): 66.7% or the 2024 tax, one payment due January 15, 2026, at .00027397 a day; its line 9 counts from January 15 without that day, as its wording says.
District of Columbia D-2210 (`taxora/state_dc_d2210.py`, 5 hand-checked tests): lines 1-12 with the running-total periods, the four printed factors, the annualized income method (running totals entered) and the four exceptions, filling D-40 line 40 when given as `d2210`, with named boxes on the D-40 screen. Reading: line 11 to the cent and line 12 to the dollar like the D-40's other lines; withholding counts in equal parts unless given by period.
Oklahoma OW-8-P (`taxora/state_ok_ow8p.py`, 6 hand-checked tests): Parts 1-3 with the $1,000 and $500 tests, 70% or the 2024 tax, dated payments applied earliest first, later payments as prepayments, the filed-early end date and SUP-I installments entered, at 20% a year, filling Form 511 line 40 when given as `ow8p`, with named boxes on the 511 screen. Form 511 now also takes line 40 off a line 34 overpayment before lines 35-38, as the line 40 instructions say (the excess goes to line 42). Also fills Form 511-NR line 40 (tax from line 18) and Form 513 line 39.
West Virginia IT-210 (`taxora/state_wv_it210.py`, 4 hand-checked tests): Part I with the $600 test and the prior-year and farmer exceptions, the Part III short method and the Part IV regular method (payments to the oldest underpayment, .000336 a day for 2025 days and .000315 for 2026 days, the February 1 rule), filling IT-140 line 12 when given as `it210`, with named boxes on the IT-140 screen. Reading: days are counted by calendar; the booklet's chart gives 303 days for column (b) and its line 10 example says 364 for column (a), while the dates give 304 and 365. Entered: the Part II annualized line 19 amounts (the worksheet itself is not built).
North Dakota Schedule ND-1UT (`taxora/state_nd_nd1ut.py`, 4 hand-checked tests): Parts 1-3 with exceptions A-D, the $1,000 tests and the federal-requirement gate, each quarter's own payments applied to it first and any excess to the earliest underpayment, the 16c and 16d factors rounded to three places, at 12%, filling ND-1 line 37 when given as `nd1ut`, with named boxes on the ND-1 screen. Reading: a part of an underpayment that ends on its own date gets its own 16a-16e line (the instructions' separate worksheet), rounded the same way. With an ND-1 overpayment, line 37 now reduces the refund as the schedule's line 17 instructions say (any part above the refund is due on line 36); lines 34 and 35 with an overpayment stay refused. The 2025 Idaho Form 40 booklet lists no underpayment-of-estimated-tax penalty for individuals (line 52 covers late filing, late payment and extension prepayment, with interest on tax due), so nothing is built there.
State trust and estate returns and the underpayment forms (`tests/test_state_fiduciary_underpayment.py`, 6 hand-checked tests): CT-1041 line 22 from CT-2210 (`ct2210`; line 1 = line 9, 3 = line 10, 3a = line 12a), Wisconsin Form 2 line 24 from Schedule U (`schedule_u`; line 1 = line 10, 2 = lines 14a, 14b and 15, 5 = line 12; the 2024 tax refused for an estate or trust with 2025 taxable income of $20,000 or more, as Schedule U line 7 says) Oklahoma Form 513 line 39 from OW-8-P (`ow8p`), California Form 541 line 45 from FTB 5805 (`ftb5805`; line 1 = line 28, 3 = lines 29 and 31; line 45 is shown and not added to lines 43 and 44, as the booklet says) New York IT-205 line 42 from IT-2105.9 (`it2105_9`; line 1 = line 29 - 28, 10 = line 33, 14 = lines 34-36) and Georgia Form 501 line 18 from Form 500 UET (`form500uet`; line 1 = line 8, 2 = lines 9c and 11c, withholding line 11b; exception 4 for a decedent's estate or testamentary trust in its first two years is a box), with the same named boxes as the individual screens. Still entered on the other fiduciary returns, whose states have separate fiduciary underpayment forms or none built here.
Oklahoma Form 511-TX (`taxora/state_ok_511tx.py`, 2 hand-checked tests): one form for each other state (lines 1-7, the line 6 share of the other state's tax), filling Form 511 line 16 and Form 511-NR line 19 (part-year residents only) when the states are given as `other_states`, with a row for each state on both screens. Both line 6 examples in its instructions come out exactly. Entered: the other state's income and tax from its return.
Fiduciary underpayment forms not built (2026-12-24): Minnesota Schedule EST (Form M2 line 38, for trusts): the 2025 links the search gives (revenue.state.mn.us .../est-25.pdf) answer 404; Massachusetts Form M-2210F (Form 2): only a draft 2025 form is published. Both lines stay entered. *How to fix:* rerun when the final 2025 forms are posted. Oregon trusts and estates make no estimated payments (OR-41 instructions), and the Iowa IA 1041 and North Carolina D-407 instructions give no estimated-tax charge, so nothing is needed there.
State entry screens for the schedules above (2026-12-24): each new schedule parameter (CA ftb5805 and amt_schedule, CT amt_schedule and ct2210, MN m1mt, m1mtc and m15, NY it209 and it2105_9, WI schedule_u and Form 2 schedule_nr_lines, AR ar2210, MO monrf) has named boxes in its module's ENTRY_TABLES; four-column amounts are boxes a-d and dated payments are rows of date and amount (`tests/test_state_entry_new_schedules.py`). The two window tests in test_entry_states need tkinter, which this environment lacks.
Wisconsin Form 2 Schedule NR (`taxora/state_wi_form2.py`, `figure_schedule_nr`, 2 hand-checked tests): Part I in columns a-c (lines 11 and 21 not deductible for Wisconsin) and Part II, filling Form 2 lines 2 and 4 when given as `schedule_nr_lines`, from the pinned 2025-ScheduleNR.pdf (I-052). Reading: Part II uses signed differences, which give the instructions' results for every negative case. Entered: the Part I amounts. Not built: Schedule C (basis differences) and Schedule 2K-1.
Wisconsin Schedule U (`taxora/state_wi_schedule_u.py`, 4 hand-checked tests): Part I, the short method and the regular method with the instructions' order for carrying overpayments back and forward and late payments after January 15, 2026 (12% a year), filling Form 1 line 44 when given as `schedule_u`, from the pinned 2025 form and instructions; the instructions' carryforward and carryback examples give their line 22 and 23 amounts. Readings: a carried-back overpayment counts as paid on the due date of its column; interest to the cent, total in whole dollars. Refused: the annualized worksheet (its line 16 amounts are entered). Not wired: Forms 1NPR, 2 and 3.
New York IT-112-R resident credit (`taxora/state_ny_it112r.py`, 5 hand-checked tests, 2026-12-24): Parts 1-3 from the pinned 2025 form and instructions (it112ri_2025.pdf pinned today): the column totals, line 26 rounded to four decimals (over 1.0000 allowed, as the instructions show), line 24a negative with 24b (the instructions' PTET example), the dual residency line 24 proration, one form per authority with the others' line 28 on line 29, and IT-201 line 41 filled when given as `it112r` (line 25 = line 39 plus any IT-230 tax less the household credit; line 32 = the household credit plus earlier credits). Reading to confirm: the line 28 floor ("may not decrease the New York tax below what it would be with that income left out") is figured, by my reading, as line 39 recomputed on New York AGI and taxable income each less line 22 column B; give `tax_if_excluded` to use another figure. IT-203-ATT line 1 (line 25 = IT-203 line 40 given as `it203_line_40`, line 31 = IT-203 line 46 plus IT-203-ATT line 20) and IT-205 line 10 (line 25 and 31 = line 8 or 9, added to the other credits entered there) are filled the same way when given as `it112r`; on those two the line 28 floor must be entered as `tax_if_excluded`, since the part-year and fiduciary refigure is not built. Entered: the column amounts, the other authority's tax, Part 4. Not built: IT-112-C (its line 44 can be added to another form's line 28 only by entry).
New York IT-214 real property tax credit (`taxora/state_ny_it214.py`, 4 hand-checked tests, 2026-12-24): lines 1-20 from the pinned 2025 form (it214_2025_fill_in_2d.pdf) and instructions (both pinned today), filling Form IT-201 line 67 when given as `it214` (federal AGI, full-year residency and the dependent answer come from IT-201). Reading to confirm: the 2025 form puts the Table A or B amount itself on line 20 once line 18 is more than line 19 (earlier years limited the credit to the excess); the department's credit page says years before 2025 follow their own instructions, and the statute (Tax Law 606(e) on www.nysenate.gov) could not be read because this environment refuses that host. *How to fix:* allow www.nysenate.gov in Network access so the statute can be checked. Refused: a nursing home resident (line 6 needs a statement). Not wired: a claim filed without a return (refund choice and direct deposit are screen items).
New York IT-272 college tuition credit (`taxora/state_ny_it272.py`, 3 hand-checked tests, 2026-12-24): questions 1-2, Part 1 for any number of students (undergraduate only, $10,000 each), Parts 2 and 3, and Worksheet 1 lines 1-5 for the itemized deduction election, from the pinned 2025 form and instructions (pinned today), filling Form IT-201 line 68 when given as `it272`. Reading to confirm: the Worksheet 1 filing status marks print as symbols, so the $100,000 / $150,000 / $200,000 limits are matched to single and separate, head of household, and joint and surviving spouse by the IT-196 line 47 limits. Entered or not built: Worksheet 2 (which choice gives more benefit; the election is entered), the Worksheet 1 note path when IT-196 line 47 is zero above the limits (refused), and carrying the deduction onto IT-196 line 48 (entered there).
DC Schedule ELC, Keep Child Care Affordable Tax Credit (`taxora/state_dc_elc.py`, 2 hand-checked tests, 2026-12-24): each child's line 12 (the lesser of the amount paid and $1,200) with the eligibility conditions and the DC taxable income limits ($180,100; $90,000 married filing separately), from the pinned 2025 D-40 booklet, filling Schedule U Part 1b line 2 of Form D-40 when given as `schedule_elc`. The booklet's text layer for these pages is in a private font encoding, so the rules were read from the rendered pages. Refused: surviving spouse and dependent filers (the instructions list no limit for them). Entered: the amount paid net of Pre-K months, reimbursements and non-care costs. Schedule N (noncustodial parent EITC) and Schedule HSR stay entered.
DC Schedule N, Non-Custodial Parent EITC (`taxora/state_dc_schedule_n.py`, 2 hand-checked tests, 2026-12-24): the eight-question checklist (with the 2025 federal AGI limits by children and joint status) and line 14 from the 2025 federal EIC Table for D-40 line 4, from the pinned 2025 D-40 booklet read from the rendered pages, filling Schedule U Part 1b line 1 when given as `schedule_n`. Reading to confirm: a part-year resident's credit is prorated by the D-40 days ratio, from the booklet's general rule for part-year credits (Schedule N line 14 points to "part-year resident instructions"). Entered: the checklist answers. Still entered: Schedule HSR.
DC Schedule HSR, Health Care Shared Responsibility (`taxora/state_dc_hsr.py`, 3 hand-checked tests, 2026-12-24): Parts I, II and IV with Worksheets A-1, A-2, B-1, B-2, C-1 and C-2 from the pinned 2025 D-40 booklet (read from the rendered pages; the text layer is in a private font encoding), filling Form D-40 line 25 when given as `schedule_hsr` (one row per family member, with the months without coverage or an exemption). Readings: the D-40 filing thresholds on B-1 line 2 are the booklet's table ($15,000 single and separate, $22,500 head of household, $30,000 joint, separate on the same return and qualifying widow(er)); a dependent filer is taken at the single amount, though Part II line 2 makes the payment zero for them anyway; every line is rounded to the dollar, as the worksheets' "round cents to nearest dollar" says. Entered: which months a member had coverage or an exemption (the Part III exemption codes are not checked).
Colorado DR 0104CN, Colorado Child Tax Credit (`taxora/state_co_dr0104cn.py`, 2 hand-checked tests, 2026-12-24): Sections A-D (the regular child tax credit and the family affordability tax credit tables, the part-year percentage) from the 2025 form, pinned today, filling DR 0104CR line 1 when given as `dr0104cn` (residency and the DR 0104PN percentage come from DR 0104CR). Entered: the counts of qualifying children by birth year (the DR 0104 Dependents table is not read).
Colorado DR 0347, Child and Dependent Care Expenses Credit (`taxora/state_co_dr0347.py`, 2 hand-checked tests, 2026-12-24): Parts II-V (50% of the federal credit, or the low-income credit at 25% limited by Table A, with the part-year percentage) from the 2025 form, pinned today, filling DR 0104CR line 2 when given as `dr0347`. Entered: federal Form 2441 lines 9a and 11 and Form 1040 line 18 (not taken from the federal return here). Reading to confirm: Part III is used when a federal credit was claimed and line 6 is over zero; Part IV when line 6 is zero, AGI is $25,000 or less and no federal credit was claimed, as the form's two conditions say. Refused: more than four qualifying persons (the form says to file electronically).
Colorado DR 0104TN, Colorado EITC for ITIN filers or certain filers under 25 (`taxora/state_co_dr0104tn.py`, 2 hand-checked tests, 2026-12-24): checklist Part 5 and lines 1-19 (earned income from Form 1040 and Schedules SE, C and F; the 2025 federal EIC Table for earned income and AGI; 50%; the part-year percentage) from the 2025 form, pinned today, filling DR 0104CR line 9 when given as `dr0104tn`. Entered: checklist Parts 1-4 as one answer (`checklist_met`), the Section D basis (recorded), and the federal amounts on lines 1-11.
New York IT-209 Schedule C, NYC EIC for a noncustodial parent (`state_ny_it209.compute_schedule_c`, 3 hand-checked tests, 2026-12-24): Worksheet C and the NYC EIC rate worksheet from the pinned IT-209-I 2025, filling Form IT-201 line 70 for a New York City resident when IT-209 is given with a federal EIC. Entered: the separate filer's share (line 4) and, for part-year residents, the IT-360.1 line 20 amounts (the IT-203 path is not wired).
North Dakota Schedule ND-1FA, farm income averaging (`taxora/state_nd_nd1fa.py`, 3 hand-checked tests, 2026-12-24): lines 1-23 with the 2022, 2023 and 2024 rate schedules on its page 4, from the 2025 schedule, pinned today, replacing Form ND-1 line 20 when given as `nd1fa` (so Schedule ND-1NR line 22 takes it too). Entered: elected farm income (net of any line 6 capital gain exclusion in it), base-year taxable income and tax (from the earlier returns or schedules), and each base year's filing status when it differs. Readings: line 6 rounded to the dollar; line 7 floored at zero, lines 11 and 15 may stay negative and then give no tax, as the form says. The schedule is elective and can give a higher tax; Taxora does not compare the two.

P-8824-2026-12-24. **Form 8824 Part III line 15 fixed and lines 25a-25c built** (`taxora/form8824_part3.py`, 2 tests).
*What changed:* line 15's net liabilities assumed by the other party now subtract the cash you paid and the FMV of other
property you gave up, as well as the liabilities you assumed (i8824 2025, Lines 15 and 15a); before, only the liabilities
you assumed were subtracted, which overstated line 15 when you paid cash (the Finley example now gives line 15 30,000 and
line 25 175,000). Lines 25a-25c allocate line 25 by the entered FMVs of the classes received, and match the Finley
example (131,250 and 43,750). *Check:* returns figured with cash paid and liabilities assumed by the other party before
this change.

P-PUB974-2026-12-24. **Self-employed health insurance deduction with the premium tax credit built**
(`taxora/ptc_se_health_2025.py`, 3 tests): Pub. 974 (2025) Worksheets W and X and the Iterative Calculation Method,
falling back to the Simplified Calculation Method when the iterative one swings between two values (the Table 2
percentage steps can do that; Pub. 974's Step 6 caution allows for it). It drives `form1040_from_data` with Schedule 1
line 17 and Form 8962 settled together. Entered: Worksheet W lines 1, 2 and 4, the business's Schedule 1 line 16
amount and the months with specified premiums. *Still refused:* more than one trade or business, nonspecified
premiums (Worksheet P / Form 7206), an S corporation, Form 2555, Form 8962 Parts IV and V or the annual calculation, and
the special instructions (passive rental losses, an IRA deduction while covered by a plan, Form 8815, student loan
interest), which need Worksheets Y and Z. *Source:* irs.gov/pub/irs-pdf/p974.pdf (2025), pinned in data/irs-v1-sources-sha256.json (sha256 e17265a7...).

P-1041ES-2026-12-24. **Form 1041-ES capital gain worksheet built** (`taxora/form1041es.capital_gain_worksheet`, 3 tests):
the 2025 Tax Computation Worksheet Using Maximum Capital Gains Rates, lines 1-40, as printed on f1041es--2025.pdf, feeds
the Estimated Tax Worksheet line 7 from the expected lines 2-4 (`capital_gains`); entering its line 40 still works.
*Check:* line 14 of the printed worksheet reads "Enter the amount from line 7" (not line 9); it is followed as printed,
which gives the 0% amount as the $3,250 band less the ordinary income.

P-1040NR-SDTW-2026-12-24. **Form 1040-NR line 16 through the Schedule D Tax Worksheet** (`form1040nr_return.tax_lines`,
`schedule_d_lines`, 1 test): with Schedule D line 18 or 19 amounts (from Schedule P's Schedule D or entered) line 16 uses
the 2025 Schedule D Tax Worksheet, as i1040nr Line 16 says; Schedule P no longer refuses those lines. Estates and trusts
filing Form 1040-NR still use their own path.

P-1116-LSD-2026-12-24. **Form 1116 category g (lump-sum distributions)** (`form1116_foreign_tax_credit.lump_sum_credit`,
wired as a `lump_sum` category in `form1040_from_data(foreign_tax_credit=...)` from the return's Form 4972, 2 tests): the
i1116 2025 Worksheet for Lump-Sum Distributions; Part IV stays on another category's Form 1116 and its line 33 uses that
form's line 20. Not built: carryovers or line 12/13 entries for category g (the worksheet takes only line 8), and a
summary for categories g and e alone (the Part IV Exception).

P-AMTFTC-2026-12-24. **AMT foreign tax credit with Form 1116** (`form1116_foreign_tax_credit.amt_line18_worksheet`,
`form1040_from_data(foreign_tax_credit={"amt": ...})`, 2 tests): i6251 2025 Line 8 Steps 1-6. Line 18 is Form 6251 line 4
or the AMT Worksheet for Line 18 (0.1071 / 0.2857 / 0.4643 factors on Part III lines 36, 33, 30, plus line 23); line 20 is
Form 6251 line 7; line 35 goes on Form 6251 line 8. AMT Part I income (line 15, with the 0.5357 / 0.7143 line 1a
adjustments) is entered per category, or the simplified limitation election uses the regular line 17. Not built: an AMT
Form 1116 for lump-sum distributions, the AMT Form 1116 for 2026, and AMT carryback/carryforward tracking.

P-8615-2555-2026-12-24. **Form 8615 with Form 2555** (`form8615_kiddie_tax.kiddie_tax(form_2555=...)`, wired in
`form1040_from_data` with `foreign_earned` and `kiddie_tax`, 3 tests): i8615 2025 Lines 4, 6, 10 and 18 with no qualified
dividends or net capital gain. Line 4 is the child's Foreign Earned Income Tax Worksheet line 3, line 18 goes on that
worksheet's line 4, and the parent's worksheet lines 3 and 4 are entered as lines 6 and 10. Not built: the modified
Qualified Dividends and Capital Gain Tax Worksheet and Schedule D Tax Worksheet steps for Form 2555 (line 9 steps 5 and 9,
line 15 steps 10-13, line 17 footnote), and the Schedule J routes.

P-8615-SJ-2026-12-24. **Form 8615 line 9 by Schedule J** (`kiddie_tax(worksheet_route=True, parent_schedule_j=...)`, 1 test):
the i8615 2025 worksheet Schedule J (line 1 = Form 8615 line 8, the parent's lines 2a, 5-16 and 19-22, lines 3, 4, 17, 18
and 23 figured). Not built: lines 2b/2c, the Schedule D Tax Worksheet with it, Schedule J for line 15 (the child's own
farm income), and taking the parent's Schedule J from a figured parent return.

P-1041SJ-PAGES-2026-12-24. **Schedule J (Form 1041) with more than 5 throwback years** (`form1041_schedule_j.schedule_j`, 1 test):
the f1041sj 2025 notes say to attach additional schedules, so the columns continue in order and line 5 keeps
allocating earliest first; the result lists the years on each 5-column page ("pages").

P-PUB974-SPECIAL-2026-12-24. **Pub. 974 special instructions, IRA deduction and student loan interest**
(`ptc_se_health_2025.iterative` with `special_deductions` "ira", "student_loan" or both, and the matching schedule1
options, 2 tests): the method once without them, each deduction in the list's order figured with the latest self-employed
health insurance deduction, Worksheet Y and then Worksheet Z when Worksheet X was completed, and the method again each
time with the figured deductions kept in AGI. Not built: passive rental losses (Form 8582), Form 8815, and an interim
Form 8962 line 5 of 400 or more (the "400" entry).

P-8815-2026-12-24. **Form 8815, savings bond interest exclusion** (`taxora/form8815_2025.py`, wired as
`form1040_from_data(savings_bond_exclusion=...)`, 4 tests; f8815--2025.pdf pinned in data/irs-v1-sources-sha256.json):
lines 2-14, the Line 6 Worksheet and the Line 9 Worksheet (the return figured once with all interest on line 2b, then
again with line 2b less line 14). Form 4563 line 15, the employer adoption benefit exclusion and the Puerto Rico
exclusion are entered as magi_additions. Not built: the royalty interest "dummy" Form 4952 (Line 9 step 6), and Form 8815
with the Pub. 974 self-employed health insurance method (refused).

