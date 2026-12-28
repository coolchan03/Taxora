# 2025 supplemental review

Use the examples as the input specification. Set reviewed_scope only after verifying the eligibility assumptions below. Supply dollar amounts as integers or quoted decimals. Verify all source amounts, classifications, conventions and allocations independently. These controls use the existing review command and never authorize filing.

~~~powershell
$env:TAXORA_STATES='1'
python -B -m taxora.review_return examples/v6/990-controls.json --supplement-pdf nonprofit.pdf
python -B -m taxora.review_return examples/v6/rental.json
python -B -m unittest discover -s tests -p test_supplements_v6.py
~~~

Select a new PDF filename each time. The eight form requests support an internal worksheet PDF. The rental example uses the normal individual JSON result. Review status, diagnostics and exclusions even on exit 0. A blocked review exits 1 and an input refusal exits 2.

| Example | Result and boundary |
|---|---|
| 1041-interest | Taxable interest only. Deduct reviewed expenses, calculate simplified Schedule B DNI and distribution deduction, reconcile beneficiary box 1 controls. Example line 23 is $4,900. No exempt income, gains, separate shares, other adjustments, ESBT or tax computation. Confirm distribution tiers and exemption externally. |
| 706-base | August 2025 revision. Enter Part V schedule totals and separately reviewed item 18, state death tax deduction and adjusted gifts. Reconciles through Part II line 5 ($1,030,000). Excludes valuation, portability, tentative tax and credit calculations. |
| 990-controls | Reconcile Part I with VIII revenue, IX functional totals and closing net assets. Other changes is a signed net adjustment. The example surplus is $50,500. Fundraising column D is informational and does not increase total expenses twice. No exemption, schedules or disclosure determinations. |
| 1065-K2-K3 | One country, passive interest only, Part II section 1 line 6. Recompute the embedded issuer allocation, match the owner roster, check each amount against box 5 and tie $300 plus $200 to $500. This is a subset of interest already reported. Never add it to income again. Verify country code, category and allocation independently. No exception determination, S corporation, multi-country, foreign tax allocation or direct credit posting. |
| 1116-limit | Single category Part III with externally established lines 14, 15, 18 and 20. No adjustments on 16 or 22, no loss, preferential rates or AMT. Uses full ratio precision and rounds the product to cents. Example line 24 is $560. No Part IV or automatic carryover or 1040 credit. |
| rental | Supply one asset ID per item across properties. Activity must match the property. Exclude land, sales, listed assets and section 179. Review business use, special allowance, basis and convention separately. Current MACRS plus allowance goes to Schedule E line 18. Example building expense is $9,583.75 and the Unit loss candidate is $40,583.75. |
| MO-STL-E1 | Full-year St. Louis resident with one to four wage entries, no other credits or adjustments. The existing E-1 engine returns $50 due in the example. |
| PA-reciprocal | Full-year Pennsylvania resident with ordinary covered employee compensation in IN, MD, NJ, OH, VA or WV. Exclude shareholder-employees, nonwage income, local taxes and special cases. Flag withholding for separate review. No automatic credit, return posting or refund claim. |
| state-packet | Recalculate named drafts independently via the existing state registry. This sample demonstrates two unrelated synthetic drafts. Columbus BR-25 uses a $10,000 federal starting input. Kansas City RD-109 is UNVERIFIED. Preserve that label until checked against the official source. Review every status and do not treat a packet as an agency PDF. |

## References

- [1041](https://www.irs.gov/pub/irs-prior/f1041--2025.pdf) and [beneficiary K-1](https://www.irs.gov/pub/irs-prior/f1041sk1--2025.pdf)
- [706](https://www.irs.gov/pub/irs-prior/f706--2025.pdf) and [990](https://www.irs.gov/pub/irs-prior/f990--2025.pdf)
- [1065 K-2](https://www.irs.gov/pub/irs-prior/f1065sk2--2025.pdf), [K-3](https://www.irs.gov/pub/irs-prior/f1065sk3--2025.pdf) and [1116](https://www.irs.gov/pub/irs-prior/f1116--2025.pdf)
- [Schedule E](https://www.irs.gov/pub/irs-prior/f1040se--2025.pdf) and [Publication 946](https://www.irs.gov/pub/irs-prior/p946--2025.pdf)
- [PA compensation guide](https://www.pa.gov/content/dam/copapwp-pagov/en/revenue/documents/formsandpublications/papersonalincometaxguide/documents/pitguide_grosscompensation.pdf) and [St. Louis E-1](https://www.stlouis-mo.gov/government/departments/collector/earnings-tax/documents/e-1-form.cfm)
