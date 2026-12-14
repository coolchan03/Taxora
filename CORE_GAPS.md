# Core gaps for a simple return, start to finish

Checked 2026-12-14: can a simple two-partner partnership and a simple HOA go from entered
data to a finished printed return with the filing gates applied? Ordered by what blocks most.
Everything left open, refused or entered by hand is also in `KNOWN_ISSUES.md`.

## Partnership (Form 1065)
1. DONE 2026-12-14. No single path joined page 1, the partner allocation, Schedule K, the
   K-1s, Schedules B, L, M-1, M-2 and the package; Schedule K could not take the
   allocation's box keys; page 1 lines 24-32a always printed MISSING; empty coded K-1 boxes
   could only print MISSING. Now `taxora/form1065_return.py` (`build`) and page 1
   `tax_and_payment`.
2. DONE 2026-12-14. Section 199A information for the K-1s: the box 20 code Z statement
   (`taxora/partnership_199a_statement.py`) is now optional `section_199a` in the return
   path; box 20 prints STMT and each partner's statement follows.
3. PARTLY DONE 2026-12-14. Self-employment earnings (Schedule K 14a-14c, K-1 box 14) are
   still not computed: the Schedule K line 14a worksheet in the 2025 Instructions for Form
   1065 is past what this cloud copy can read (the PDF on Alex's computer has it). The
   preparer can now enter the reviewed box 14 codes A-C per partner (`self_employment`);
   Schedule K 14a-14c are their totals, the K-1s print them, and the return carries a review
   note that they were entered, not computed. Without it the path leaves it open when the
   analysis shows individual general partners or Schedule K line 4c is not zero.
4. DONE 2026-12-14. K-1 Parts I and II were built (`taxora/k1_parts_1_2.py`) but not in
   the path; now optional `k1_parts` with items M and N, tied to the header EIN, the
   allocation's liability shares and item L. Without it the return stays open.
5. DONE 2026-12-14. `python -m taxora --form1065-return FILE --review-digest DIGEST`
   prints the set and its gates; synthetic example `examples/1065-return-2025-synthetic.json`.
   The Schedules K-2/K-3 domestic filing exception is also in the path (line 16b, K-1 box 16).
6. Schedule K placement of K-1 box 19 code D is not confirmed from the instructions.
7. DONE 2026-12-14. A partnership with rental real estate (Schedule K line 2), capital gains
   (lines 8, 9a) or a Schedule B answer that calls for Schedule B-1 or B-2 could not finish:
   the return path had no way to attach Form 8825, Schedule D (Form 1065) or Schedules B-1/B-2.
   They are now optional inputs, tied by the package.
8. DONE 2026-12-14. Page 1 line 21 (other deductions) and line 16a (depreciation) took any
   amount with no statement or Form 4562 behind it. The return path now takes a reviewed
   line 21 statement and a Form 4562 workpaper (or the reviewed answer that it isn't required),
   ties each to page 1 and leaves the line open without it.
9. DONE 2026-12-14 (entered, not computed). A partnership with interest, dividends or royalties
   (Schedule K lines 5, 6a, 7) printed Schedule K line 20a and K-1 box 20 code A as zero with no
   flag, and lines 20a/20b could not be entered. The return now stays open until the preparer
   enters the reviewed box 20 codes A and B (`investment_income`); see KNOWN_ISSUES.md, "Schedule K line 20a and 20b".
10. DONE 2026-12-14 (entered, not computed). A partnership with depreciation printed Schedule K
    line 17a (post-1986 depreciation adjustment) and K-1 box 17 as zero/none with no flag. The
    return now stays open when page 1 line 16a is not zero until the preparer enters the reviewed
    box 17 code A per partner, zero if none (`amt_depreciation`).
11. DONE 2026-12-14 (bug fix). Form 4797 for a partnership or S corporation ran the individual
    path: a Part I section 1231 gain or loss went through lines 11/12 into line 17 and so onto
    Form 1065 page 1 line 6 (Form 1120-S line 4). The 2025 Form 4797 line 7 says partnerships and
    S corporations report line 7 on Schedule K and skip lines 8, 9, 11 and 12. Fixed, and the
    return path now ties Schedule K line 10 to Form 4797 line 7 (open without a Form 4797).

## HOA (Form 1120-H)
1. DONE 2026-12-14. Data to the official PDF already worked (`taxora/hoa_pdf.py`), but only
   where the pinned IRS form PDF is on disk (Alex's computer), so none of its checks could run
   without it. The checks are now `prepare`; `review_text` runs them and prints lines 1-25
   with the gates, and `python -m taxora --hoa-return FILE` prints it. Synthetic example
   `examples/1120h-return-2025-synthetic.json`; tests in `tests/test_hoa_return.py`.
2. DONE 2026-12-14. The text copy now prints lines 23a-23f, backup withholding and the line 26
   credit and refund split (bank details are checked but not printed); an overpayment with
   no line 26 split is an open item.
3. DONE 2026-12-14. The text copy prints the line 7 and line 15 statements and one summary line
   each for an attached Form 4562 (line 22), Form 4797 (Part II line 17) and Schedule D
   (line 18). Full line-by-line attachments are still PDF only (KNOWN_ISSUES.md, "HOA attachments in the text copy").
