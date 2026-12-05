# Item 11.1 Texas franchise tax (report year 2025)

Status: PARTIAL. Threshold check, EZ eligibility and taxable-entity status are built. Tax rate computation is refused (unverified).

## Module
- taxora/state_tx_franchise.py: total_revenue, no_tax_due_check, tx_franchise_status, compute_tx_franchise_tax.
- Status comes from taxora/state_registry.py jurisdiction_status("TX") (currently "unsupported"; the module does not change the registry).
- All amounts are Decimal; floats and negatives are refused.

## Pinned official figures (2025 report year)
- No tax due threshold: $2.47 million. Source: https://comptroller.texas.gov/taxes/franchise/forms/2025-franchise.php (HTTP 200, read in full, 2026-12-04). Quote: "an entity that has annualized total revenue less than or equal to the no tax due threshold of $2.47 million is not required to file a No Tax Due Report."
- EZ Computation eligibility: annualized total revenue of $20 million or less. Same page.
- The page states no publication or revision date.

## Not pinned (refused)
- Tax rates (0.75%, 0.375% retail/wholesale, 0.331% EZ). Not verified:
  - https://comptroller.texas.gov/taxes/franchise/tax-rates.php: HTTP 404.
  - https://comptroller.texas.gov/taxes/franchise/rates.php: HTTP 404.
  - https://comptroller.texas.gov/forms/05-914.pdf (2025 Information and Instructions): HTTP 200 but the bytes were not text-readable (PDF binary; no figure extractable).
- Because of this, compute_tx_franchise_tax raises TxFranchiseError for any entity above the threshold. Entities at or below the threshold return tax 0 with reason "no_tax_due".
- The web search result listing 0.331% and 2026 figures was secondary and was not used.

## Tests
- tests/test_state_tx_franchise.py: 13 tests, synthetic values, all passing (`python -B -m unittest discover -s tests -p "test_state_tx_franchise.py"`).
- tests/test_state_registry.py: 4 tests, passing.

## To finish
- Pin the 2025 rates from a readable official source (text export of 05-914, or an HTML rates page), then add rate tests and the EZ computation. Until then the rate stays refused.
- Owner decision: whether annualization for short report periods should live here or in the caller (currently caller supplies annualized revenue).
- Not done here: registry status is unchanged (still unsupported); PROGRESS.md and COMPLETION_CHECKLIST.md untouched by request; nothing committed.
