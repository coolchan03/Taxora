# Taxora v7 review guide

All new examples use synthetic tax year 2025 inputs. Start with the examples and substitute only independently reviewed source amounts. A successful review cannot approve a return for filing. Dollar amounts must be strings or whole integers. Check each eligibility assumption before setting reviewed_scope.

## Run from a patched checkout

~~~powershell
$env:TAXORA_STATES = '1'
python -B -m taxora.review_return examples/v7/portfolio-1120S.json --supplement-pdf owners.pdf
python -B -m taxora.review_return examples/v7/1116-combined.json --supplement-pdf credit.pdf
python -B -m taxora.review_return examples/v7/rental-election.json --schedule-e-draft schedule-e.pdf
python -B -m unittest discover -s tests -p test_expanded_review_v7.py
~~~

For Windows, scripts/Review-Taxora.ps1 runs the existing command and saves a UTF-8 result.json plus the requested PDF in a new folder. It requires Python with project dependencies. Omit the PDF mode for JSON only. It does not handle separate issuer approval digests. The launcher has not been run on Windows. Keep working files outside version control.

~~~powershell
.\scripts\Review-Taxora.ps1 -InputFile .\examples\v7\1041-ordinary.json -OutputFolder "$HOME\TaxoraDemo7" -Mode Supplement
~~~

Workspace.state_review_packet(keys) recalculates selected state drafts and returns status and PDF bytes without saving or modifying the open client. This is an application method. No new desktop menu is installed.

## Inputs, expected results and remaining boundaries

| Example | Verification | Excluded or manual |
|---|---|---|
| 1041-ordinary | The v6 taxable interest case results in $4,900 of taxable income and $735 on Schedule G line 1a. The bracket tests include all three breakpoints. | Ordinary estates and trusts only. Confirm exemptions, allowable deductions, tiers and beneficiary amounts. No bankruptcy, ESBT, special trusts, preferential rates, AMT, NIIT, credits or final tax. |
| 706-tax | Part II line 5 of $1,030,000 gives $357,800 tentative tax. Subtract the separately established line 7 to arrive at line 8. | Use the August 2025 form. Review the death date, gift tax worksheet, deductions and valuations. No exemption, portability, generation-skipping tax or net tax due. |
| portfolio-1065 and portfolio-1120S | Recompute each issuer with its reviewed allocation digest. By country and owner, tie K-2 to K-3 Part II section 1 lines 6, 7 and 8. Check against K-1 boxes 5, 6a less 6b, 6b for partnerships and 4, 5a less 5b, 5b for S corporations. | Passive category only. Verify country codes, foreign sourcing and allocation method. Residual K-1 balances are unassigned. Never add these amounts to K-1 income again. The PDF includes all owners and is internal only. |
| 1116-combined | Use reviewed USD sources, assigned deductions and creditable tax. Group by country and category. Combine the $560 passive and $500 general limits for a $1,060 credit candidate. | Branch, passive and general only. Supply adjusted lines 18 and 20, carry amounts and reductions externally. No foreign losses, currency conversion, preferential rates, reclassification, boycott, section 960 increase, AMT or automatic posting. Review full-precision ratios against agency rounding. |
| rental-election | $10,000 equipment with transition election gives $4,000 bonus and $1,200 MACRS. With building depreciation, Schedule E line 18 is $14,783.75. | Reviewed full-business-use first-year GDS personal property only. Review acquisition and binding contract dates, useful life, convention, qualified status, all assets of the class and return-wide elections. No 179, listed property, disposal, long production, aircraft or 168(n) via this link. Election text is a draft. |
| wage-agreements | The IL example groups IA and WI jobs and returns $55,000 resident compensation. Sixty directions are recognized across 30 state pairs. | Only wage-only full-year employees with confirmed home taxation, reviewed eligibility and at most 183 days in each work state in this implementation. Require daily commuting for VA with KY or DC. These conservative filters can exclude eligible workers. Exclude special owners, dual residence, local taxes and self-employment. No automatic credits, exemptions, refund claims, withholding forms or resident return postings. |

The agreement list is implemented in taxora/expanded_review.py. A missing pair is unsupported and makes no determination about taxability. Use total annual days per state on each job in that state. Verify other employment, residency, special exceptions and local obligations with both agencies.

## Printing

The Schedule E draft uses the project's reviewed form map, reference path and hash check. Put the pinned f1040se--2025.pdf under references/federal/irs/2025 or configure TAXORA_REFERENCES. One direct rental is supported. Additional properties and nonzero line 19 are refused. The marked draft fills property A amounts and selected totals only. It omits taxpayer identification, check marks, descriptive fields, pass-through detail and other attachments. Confirm all figures against the JSON workpaper. All other new PDFs are internal worksheets.

## Primary sources consulted

- [1041 rate schedule](https://www.irs.gov/irm/part3/irm_03-012-014r), [706](https://www.irs.gov/pub/irs-prior/f706--2025.pdf) and [706 instructions](https://www.irs.gov/pub/irs-prior/i706--2025.pdf)
- [1065 K-2](https://www.irs.gov/pub/irs-prior/f1065sk2--2025.pdf), [1065 K-3](https://www.irs.gov/pub/irs-prior/f1065sk3--2025.pdf), [1120-S K-2](https://www.irs.gov/pub/irs-prior/f1120sk2--2025.pdf) and [1120-S K-3](https://www.irs.gov/pub/irs-prior/f1120sk3--2025.pdf)
- [1116](https://www.irs.gov/pub/irs-prior/f1116--2025.pdf), [4562 instructions](https://www.irs.gov/pub/irs-prior/i4562--2025.pdf) and [Schedule E](https://www.irs.gov/pub/irs-prior/f1040se--2025.pdf)
- [PA](https://www.pa.gov/content/dam/copapwp-pagov/en/revenue/documents/formsandpublications/papersonalincometaxguide/documents/pitguide_grosscompensation.pdf)
- [WV](https://tax.wv.gov/Documents/PIT/2025/it140.PersonalIncomeTaxFormsAndInstructions.2025.pdf#page=32)
- [MI](https://www.michigan.gov/taxes/questions/iit/accordion/covid19-tele/are-wages-earned-by-a-michigan-nonresident-while-temporarily-telecommuting-from-a-location-in-michi)
- [VA](https://www.tax.virginia.gov/reciprocity)
- [NJ](https://www.nj.gov/www.nj.gov/treasury/taxation/njit25.shtml)
- [ND](https://www.tax.nd.gov/income-tax-withholding)
- [KY](https://revenue.ky.gov/Forms/740-NP-R%20%282025%29.pdf#page=1)
- [MD](https://services.marylandcomptroller.gov/taxes/en/income-tax-faqs?id=kb_article_view&sysparm_article=KB0010059)
- [MN](https://www.revenue.state.mn.us/reciprocity-income-tax-fact-sheet-4)
- [IL](https://tax.illinois.gov/individuals/filingrequirements.html)
- [OH](https://tax.ohio.gov/help-center/faqs/employer-withholding-new-employers/)
- [WI](https://www.revenue.wi.gov/DOR%20Publications/pb121.pdf#page=4)
- [IN](https://www.in.gov/dor/files/audit-manual.pdf#page=21)
