# Aera–Taxora v1 (draft)
Versioned export, permanent company/client IDs, tax year, currency, accounting basis, adjusted trial balance, account/split IDs and tax mappings, source hashes, payroll, ownership, assets (acquisition, placed-in-service, depreciable status, cost, business use, disposal, book and tax basis), mileage by vehicle and trip purpose (business/personal/commuting/other), actual expense evidence; idempotent imports, reconciliation, explicit approval of AJEs. Never transmit secrets. Validate before posting.

## Taxora implementation checkpoint

The draft Taxora-side aera-taxora/1.0 proposal envelope and its validation limits are described in docs/aera-import-boundary.md and examples/aera-synthetic.json. prepare_import produces review proposals only; it does not post to either application. The actual Aera exporter contract, durable acceptance ledger, period semantics, and approved adjusting-entry roundtrip remain integration gates. The original shared requirements above remain binding.
