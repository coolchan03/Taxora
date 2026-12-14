# Aera → Taxora export, v1.0 (draft)

Implements `INTEGRATION_SPEC.md`. Validation lives in `src/taxora/integrations/aera.py`;
a synthetic example is `tests/fixtures/aera_sample.json`.

## Envelope
| Field | Type | Notes |
|---|---|---|
| `schema` | `"aera-taxora"` | required |
| `schema_version` | `"1.0"` | required |
| `export_id` | string | stable id of this export in Aera |
| `exported_at` | ISO 8601 | |
| `company.company_id` | string | permanent Aera company id |
| `tax_year` | int ≥ 2010 | |
| `period.start` / `period.end` | `YYYY-MM-DD` | < 364 days raises a short-year warning |
| `currency` | `"USD"` | only USD for now |
| `accounting_basis` | `cash` \| `accrual` \| `modified_cash` \| `tax` | |

**All amounts are decimal strings** (`"1234.50"`). JSON numbers with a fraction are rejected at parse time.

## Sections
- `trial_balance[]`: `account_id`, `name`, `debit`, `credit`, `tax_mapping`, `source_hash`, optional `splits[]` (`split_id`, `amount`; must net to debit − credit). Debits must equal credits.
- `adjusting_entries[]`: `aje_id`, `description`, `approved` (bool), `approved_by`, `lines[]` (`account_id`, `debit`/`credit`). Each AJE must balance; only approved AJEs post to book balances.
- `ownership[]`: `owner_id`, `name`, `percent`, `effective_from`, optional `effective_to`. Active owners at period end must total 100%.
- `assets[]`: `asset_id`, `description`, `acquired`, `placed_in_service`, `depreciable`, `cost`, `business_use_percent`, `disposed`, `book_basis`, `tax_basis`.
- `vehicles[]`: `vehicle_id`, `trips[]` (`date`, `miles`, `purpose` ∈ business/personal/commuting/other, `evidence`), `actual_expenses[]` (`category`, `amount`, `evidence`).
- `payroll[]`: `period`, `gross_wages` (summary level; detail TBD).

## Import rules
- Any CRITICAL or ERROR diagnostic stops the import (validate before posting).
- Field names that look like secrets (password, token, api key, credential) are rejected.
- Imports are idempotent by SHA-256 of the canonical export. A changed export with an already-imported `export_id` must be confirmed with `supersedes`.
- Tax-only adjustments (`TaxAdjustment`, permanent or temporary) produce tax balances alongside the books and never change book balances.
