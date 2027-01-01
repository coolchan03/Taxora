# Aera import proposal boundary

The existing shared INTEGRATION_SPEC.md is a short requirements draft, not an implemented exporter contract. The schema string `aera-taxora/1.0` identifies this Taxora-side proposal envelope. Aera compatibility remains unverified until the actual exporter and both applications' acceptance tests agree.

## Implemented behavior

`taxora.integration.prepare_import` validates an export against the selected stable company ID and tax year. It requires USD, explicit cash/accrual basis, export ID, source revision, a balanced trial balance, exact debit/credit amounts, unique account IDs, and unique original source split IDs. Malformed or non-JSON values, binary floats, invalid years, and changed content under a previously seen export ID are rejected.

The function returns a review proposal. It does not open a client database, apply a tax input, record approval, call Aera, export an adjustment, or transmit a return. Each proposed amount preserves its contributing accounts, source splits, export identity, company, year, and source revision. Supporting asset, vehicle, payroll, and ownership objects are retained unchanged as review workpapers. Their detailed tax eligibility and completeness are not validated yet.

The content digest canonicalizes account order, source split order, and debit/credit string representations. Export IDs, revision labels, and transport timestamps are excluded from semantic content deduplication. Repeating a previously accepted content digest yields no proposed inputs, even if the sender assigned a new export ID. A same-ID/different-content conflict requires investigation.

Book depreciation and amortization mappings never become proposed tax depreciation. Those accounts remain in the source trial balance and produce a review diagnostic. A future independently validated asset schedule must calculate federal and state tax depreciation using cost, classification, service dates, elections, prior depreciation, business use, and disposition facts.

## Remaining integration gates

- Agree the complete envelope with Aera's actual exporter, including accounting periods and short years, version negotiation, per-split hashes, split tax mappings, and ownership effective dates.
- Validate supporting schedules field by field, including asset tax basis, vehicle mileage/actual methods, payroll periods, and ownership percentages.
- Persist accepted import identities and source split ownership transactionally with reviewed postings. The current in-memory previous-import map is caller-supplied evidence, not a durable posting ledger.
- Detect source overlaps across changed-content exports and reversals/corrections before allowing any posting. Current detection covers duplicates within a proposal and repeated accepted content only.
- Keep unreviewed proposals separate from active return inputs, preserve manual overrides, and reconcile source-to-return totals.
- Define separately approved, idempotent financial adjusting-entry exports. Tax-only adjustments must not silently alter books.

All monetary values in transport should be decimal strings. The exact-money parser also accepts integers for explicit whole-dollar values; floats are always rejected. No real-data compatibility or complete Aera integration is claimed by this foundation.

## Complete source-envelope retention

Each proposal includes a deep-copied `source_envelope` containing all accepted top-level and nested source evidence, including additional period and exporter metadata. Mutating the caller's payload cannot change this retained envelope, and mutating the envelope cannot change the separately normalized trial balance. This supports replay of the semantic content-digest calculation from retained original input.

`period_validation: "review_required"` is explicit. Retaining a period does not validate fiscal-year or short-year eligibility, and preserving metadata does not authenticate its sender. The existing depreciation guard recognizes mapped fields containing depreciation/amortization; semantic classification of every book account remains an exporter/review gate. A mislabeled source account must not be treated as a validated deduction.

## Account-group line mapping (proposal only)

Module: `taxora/aera_line_mapping.py`; entry point `map_trial_balance(payload, selected_tax_type=..., expected_company_id=..., expected_tax_year=...)`. It reuses `taxora.integration.prepare_import` for identity, year, company, balance, source-split and duplicate checks and never writes books or returns.

Contract:
- Each trial-balance row must carry exactly one string `account_group`. Missing, unknown, list-valued (split) or per-row `tax_mapping` entries are refused.
- A group is either one target line of the selected tax type (`1065`, `1120`, `1120-S`, `schedule-c`) or one reviewed non-tax bucket (`balance_sheet_asset`, `balance_sheet_liability`, `balance_sheet_equity`, `owner_distributions`, `intercompany_eliminated`). Unmapped accounts are errors, never dropped.
- Balances are debit positive when signed (debit minus credit). Each group declares its normal side; a tax-line account on the opposite side raises a sign-flip error instead of being negated. In a non-tax bucket (accumulated depreciation, an overdraft, a deficit) the balance keeps its sign and an `OPPOSITE_SIDE_BALANCE` diagnostic asks for review.
- Optional export field `tax_type` must equal the selected tax type when present.
- Output (`schema` `aera-taxora/line-mapping-proposal/1`, `posted: false`): per-account mappings with account IDs, groups, signed balances and source split IDs; target totals by form and field with account and source IDs; the prepare_import diagnostics; and a SHA-256 `fingerprint` over the tax type, company, year, export ID, source revision, content digest, mappings and targets.
- Target amounts use the existing prepare_import net by normal balance. Book depreciation/amortization still goes to the diagnostic path, not to a tax field.
- Field names follow printed-line keys already used by the repository chains. Form 1120 page-1 lines 1a-2 names are assumed to match Form 1120-S and are unverified. Schedule C targets are line keys for the expense lines in `schedule_c.py`; line 27a and Part III cost of goods sold are not mapped.

Status: the real Aera exporter is not verified. There is no live Aera API in this repository, so the group names, the `account_group` field and the envelope are Taxora-side assumptions until Aera's exporter and acceptance tests agree.

Fixtures: `examples/aera-line-mapping-1065-2025-synthetic.json` (balanced 2025 Form 1065 example). `examples/aera-synthetic.json` (2024, no groups) is used only as a refusal case. Tests: `tests/test_aera_line_mapping.py`.
