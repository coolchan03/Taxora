# Taxora integration candidate: permanent client IDs and safe tax-year transfer

## Status and upstream research

This is an independently authored, additive Python 3.10+ standard-library-only
candidate, not a confirmed change to Taxora's existing runtime. The GitHub
connector returned HTTP 404 for `coolchan03/Taxora/AGENTS.md`. The private
repository's actual tree, base commit, master plan files, upstream manifest,
engine, schema and integration tests remain inaccessible. The proposed path
`integration_candidates/client_years/` is not asserted to exist upstream.

Public source examined at the exact revision
`2d1c3739079619ae7f67e5aa7242686e60511c6f` of `ustaxes/UsTaxes`:

- [Year-indexed state](https://github.com/ustaxes/UsTaxes/blob/2d1c3739079619ae7f67e5aa7242686e60511c6f/src/redux/data.ts): separates year-specific information and shared assets.
- [Taxpayer and annual information model](https://github.com/ustaxes/UsTaxes/blob/2d1c3739079619ae7f67e5aa7242686e60511c6f/src/core/data/index.ts): distinguishes identity from annual forms and eligibility facts.
- [Year-specific reducer](https://github.com/ustaxes/UsTaxes/blob/2d1c3739079619ae7f67e5aa7242686e60511c6f/src/redux/reducer.ts): initializes blank annual form collections.
- [AGPL-3.0 license](https://github.com/ustaxes/UsTaxes/blob/2d1c3739079619ae7f67e5aa7242686e60511c6f/LICENSE): upstream code reuse requires separate legal and architecture review.

No upstream code, dependencies, assets or tax formulas are copied into this
candidate. The implementation independently uses SQL transactions, revisioned
snapshots, UUID client identities and a closed transfer allowlist.

The IRS [2025 Schedule D instructions](https://www.irs.gov/instructions/i1040sd)
illustrate why a carryforward is not a blind copy of a year's tax inputs: the
carryover for 2025 is based on prior-year facts and a specific worksheet.
This candidate does not implement the worksheet or any tax rule. Do not treat
its identity-only transfer as a statutory carryforward or carryback engine.

## Behavior

- One stable randomly generated client UUID, unique sortable ASCII client code
  and client kind. Tax IDs are never used as client keys.
- Calendar tax-year snapshots from 2010 onward, with append-only revisions
  through the public adapter. Storing a year does not assert tax-rule coverage.
- A caller can create a draft or append a new revision only with the expected
  latest revision. Local locks prevent accidental overwrites of locked drafts.
- Preview a forward or backward transfer without making a change. Only legal
  name, opaque taxpayer-ID vault reference, birth date or formation date are
  eligible. Every selected field requires authenticated target-year review by
  the host. A name may have changed; a vault reference may not have been valid
  in the destination year. Do not auto-confirm or assume those facts.
- Known birth/formation after the destination year blocks the whole transfer.
  Existing destination identity values are never overwritten by the transfer.
- No source income, expenses, spouse/dependent claims, addresses, tax elections,
  banking details, depreciation, credits, loss balances or other annual inputs
  are transferred, regardless of direction. Existing target annual inputs are
  preserved exactly. A separate validated tax-attribute engine must handle
  legally permitted carryforwards and carrybacks, with provenance.
- Commit recomputes the eligible set under a database write transaction; stale
  source or destination revisions are rejected. The revision and receipt commit
  together or neither commits. Receipt records both snapshot revisions, copied
  field names and an opaque reviewer reference without repeating values.
- Generic annual snapshot data rejects binary floats, non-JSON structures and
  excessive nesting. Integer cents and decimal strings survive a round trip;
  the production engine still needs typed validation for all annual inputs.

## Example (synthetic only)

```python
import sqlite3
from uuid import uuid4
from client_years import ClientYearStore

connection = sqlite3.connect(':memory:')
store = ClientYearStore(connection)
client = store.create_client('TEST-100', 'corporation')
store.save_year(client.client_id, 2024, expected_revision=None,
                identity={'legal_name': 'Synthetic LLC', 'formation_date': '2012-01-01'},
                annual={'income_cents': 100_00, 'carryforwards': []})
plan = store.preview_transfer(client.client_id, 2024, 2023)
# Only after an authorized preparer checks the 2023 identity evidence:
receipt = store.apply_transfer(
    client.client_id, 2024, 2023,
    expected_source_revision=plan.source_revision,
    expected_target_revision=plan.target_revision,
    confirmed_fields=['legal_name', 'formation_date'],
    reviewer_ref=str(uuid4()),  # fixture only; host resolves real actor
)
assert store.get_year(client.client_id, 2023).annual == {}
assert store.get_year(client.client_id, 2024).annual['income_cents'] == 100_00
connection.close()
```

## Integration gates (not yet satisfied)

1. Read the actual project instructions and determine the chosen engine, data
   types, client/return model and storage architecture. Do not introduce a
   competing production client database. Adapt the service contract and test
   vectors to the authoritative client repository; the SQLite adapter is a
   candidate, not a migration to apply to an existing production DB.
2. The host must own a properly encrypted client connection and its key lifecycle,
   per-client authorization, identity vault, audit timestamps, authenticated
   reviewer resolution, transaction retries, backup/restore and schema migrations.
   The adapter itself does not implement encryption, access control, secure
   deletion, identity verification, tamper-proof auditing or authentication.
   **Never store real taxpayer data in this unintegrated adapter.** Do not put
   sensitive values in client codes, actor references or debug output. Use an
   isolated encrypted test file or synthetic in-memory DB only.
3. A calendar year is a single draft stream here. Fiscal/short-year periods,
   multiple returns for one entity/year, amended/superseded returns, changing
   entity classifications, joint/separate return changes and related-party
   links need explicit authoritative modeling before production. Historical
   identity values must be confirmed against evidence, not inferred from age.
4. Decide revision retention and compaction policy; retain snapshots referenced
   by audit receipts. Direct SQL changes bypass adapter controls. Do not treat
   this as a database-level immutable audit ledger. Map application locks to
   proper filing and amendment states rather than treating a local lock as filing.
5. Use one transaction manager. This adapter owns transactions and rejects an
   ambient transaction; refactor to the host's unit-of-work pattern if needed.
   Implement contention handling in the host; a busy SQLite error is not success.
6. Add UI preview with explicit field confirmation, target-year verification,
   stale-preview refresh and permission checks. No UI is included, so UI UX Pro
   Max is not applicable to this patch. Add legal tax-attribute transfer later.

## Apply and test

Review the three new files first. In an isolated Git worktree based on the
actual current Taxora commit, run `git apply --check <patch>` and then
`git apply <patch>` only if the path is unoccupied and the project architecture
is compatible. Do not force-apply or copy over existing files. The candidate
has no dependency on the earlier `integration_candidates/rule_registry/` patch.

From repository root (PowerShell):

```powershell
$env:PYTHONPATH = 'integration_candidates/client_years'
$env:PYTHONDONTWRITEBYTECODE = '1'
python -m unittest discover -s integration_candidates/client_years/tests -v
```

The same test command works on Linux with environment variables set using
`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=integration_candidates/client_years`.
All tests use synthetic data and disposable in-memory or temporary databases.
Test results from the offline run accompany the patch separately. Production
integration tests and migration compatibility remain unverified.
