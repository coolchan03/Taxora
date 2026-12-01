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
