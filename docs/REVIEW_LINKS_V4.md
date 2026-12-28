# Federal review links v4

These commands run from a patched checkout with Taxora's Python dependencies. The examples are synthetic. Review is never approval to file.

~~~powershell
python -B -m taxora.reference_check
python -B -m taxora.review_return examples/1120-books-2025.json --review-digest 58fc05ddedea60407124240580e7d02efb779dc27015b079dfb715381093ad7c
python -B -m taxora.review_return examples/capital-roll-2026.json
python -B -m unittest tests.test_linked_returns_v4 tests.test_reference_check_v4
~~~

The capital example deliberately exits 1 with a provisional calculation blocker. Exit 0 indicates a review result and exit 2 indicates a refused request. A corporate review may reconcile while retaining the incomplete-return diagnostic. Keep source documents, output amounts and independent review records outside Git.

## Corporate review

Use the example's exact keys. The digest covers the entire request in Taxora's canonical JSON representation. The books have their own digest. Record both independently at review time and never regenerate them merely to make a changed file pass. The example value applies only to the example. Digests detect changes relative to trusted records and do not prove approval or identity.

The allocation list accepts reviewed tax-basis amounts by page-one line with unique allocation IDs and source references. Explicit zeros are required. Multiple allocations may share a line. Independently entered line amounts must agree. This is a mapping for prepared data, not automatic Aera account classification. A direct page with all named amounts can substitute for allocations. The existing book engine computes L, M-1 and M-2. Compare line 28 with both the book control and M-1 line 10. The sample has 100,000 before NOL, 85,000 deducted, 15,000 taxable, 3,150 tax, 30 penalty, 5,000 payments, 1,820 overpayment, 1,000 credit and 820 refund.

Supply reviewed ordinary calendar-year remaining loss balances after prior use. Exclude special carrybacks, restricted losses, insurance, farming, short or noncalendar years, reorganizations and groups. No special deductions on the vintage path. Expired amounts stay in the ledger. The 2005 vintage can be used in 2025 but its remainder expires. Schedule K question 12 uses eligible opening amounts. Confirm the generated loss separately before carrying any amounts forward. The 2026 opening list is a review candidate. It is not automatically posted.

The complete return builder accepts credit_to_next_year at the request root alongside either estimated_tax_penalty or form_2220. For a standalone book review the manual penalty and credit are in page, with optional form_2220 at the root instead of a manual penalty. The direct page calculator accepts both manual fields as keywords. Explicit zero credit allocates the full overpayment to refund. Omission leaves the allocation undecided. Schedule J payment details must tie to Form 2220.

## Individual carryover

Provide the reviewed previous year's federal calculation inputs inside prior_capital.inputs, including tax_year and Schedule D. Confirm same_filer and ordinary_loss. Do not use the path when spouses separate, ownership changes, canceled debt affects losses, or a special adjustment applies. Recalculate using the prior AGI minus deductions even when printed taxable income is zero. The sample carries 2,000 short term and 4,000 long term to lines 6 and 14. The 2026 review PDF adds a separate worksheet. Final verification remains required. No automated posting into another client or year.

## Reference files

The offline check covers selected files. Add --all to audit all manifest entries or --fetch to retrieve missing PDFs. Existing files remain untouched. Only matching SHA-256 bytes are installed. The reference root follows TAXORA_REFERENCES or Taxora's configured defaults. A mismatch or missing file returns exit 1. A hash match alone does not certify an interpretation.

## Sources

- https://www.irs.gov/pub/irs-prior/f1120--2025.pdf pages 1, 4 and 6
- https://www.irs.gov/pub/irs-prior/i1120--2025.pdf line 29a and Schedule K
- https://www.law.cornell.edu/uscode/text/26/172
- https://www.irs.gov/pub/irs-prior/i1040sd--2025.pdf
- https://www.irs.gov/pub/irs-dft/i1040sd--dft.pdf 2026 draft page 11
