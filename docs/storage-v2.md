# Independently versioned client returns

## Scope

The schema-v2 provider is an opt-in synthetic development API and migration utility. The native preparation application continues to use the existing v1 provider. Opening a v2 file in that v1 application is unsupported; the migration tool does not switch, rename or replace the active client file.

This feature adds persistence and identity handling. It does not add tax calculation coverage, government PDFs, filing permission, encryption, client passwords or access controls. Ownership/classification fact history and cross-client combined-return links remain separate work.

## One client, multiple returns

ReturnStore retains one permanent client UUID and number. Each return has its own UUID, immutable versions and current head. Federal, state, local, amended and short-period work can therefore coexist without creating another permanent client or sharing one annual revision counter.

Identity is explicit and versioned under taxora-return-identity/1. It records the tax-year label, catalog reference, jurisdiction, primary form, period dates and kind, filing kind, relationship anchor and confirmation state. Storage preserves opaque catalog identifiers without claiming that those identifiers are supported tax forms.

Unknown fields remain null or unknown. A year never supplies calendar dates automatically. Period eligibility and rule-package selection are calculation-engine responsibilities.

## Identity lifecycle

- A return's tax-year label is fixed at creation. Relabeling historical financial data into another year requires a separate, explicit correction instance.
- An unknown filing kind may become known. Once known, ordinary saves cannot turn an original into an amendment or change another filing kind.
- A confirmed identity envelope is immutable. Preparation amounts can still change through a new revision.
- An amended or superseding filing is a separate return instance. Its identity records the specific related return and revision when known.
- Missing relationship details may remain unknown for review. A supplied related return must already exist in the same client file, and a supplied revision must exist. Confirmation requires an explicit revision anchor and a structurally complete, confirmed related identity with consistent scope.
- Correcting mistaken confirmed metadata creates another instance with correction_of, the exact target revision and a reason. This correction relationship does not itself mean amended filing.
- Self-links, missing anchors and cycles across retained filing/correction relationships are rejected.

An empty identity_issues list means the stored identity has met its structural review requirements. It never means that the tax return is complete, accurate, authorized or filable.

## Persistence API

The provider is in taxora.return_store. Its main methods are:

| Operation | Contract |
|---|---|
| ReturnStore.create(path, ..., synthetic=True) | Exclusively creates a new .taxora client; refuses an existing destination and nonliteral synthetic admission. |
| create_return(identity, data, provenance=..., correction_of=...) | Creates an independent instance at revision 1 with immutable creation provenance. |
| save_return(return_id, data, expected_revision=..., identity=...) | Appends a version and advances its head in one transaction. |
| get_return(return_id, revision=...) | Reads a particular retained revision, or the current head when revision is omitted. |
| history(return_id) | Reads the complete ordered version history. |
| list_returns(tax_year=...) | Lists independent current returns, optionally limited to a year. |
| backup(destination) | Creates a consistent, exclusive .taxora backup and validates it. |

A save rejects an obsolete expected revision with ReturnVersionConflict. The exception identifies the return, expected revision and actual revision. Another return's edit does not increment this counter. SQLite still serializes physical writes; lock contention remains an operational error that a caller must distinguish from stale data and must not treat as a successful save.

The payload uses the existing exact JSON contract: dictionaries, lists, strings, integers, Boolean values and null are admitted; floating-point values and credential keys are rejected. Monetary input strings are preserved exactly. Tax-specific amount validation remains in the calculation engine.

## Integrity and history

Native versions use taxora-return-v2 digests that bind permanent client and return identities, instance evidence, revision, identity envelope, payload and save time. The instance digest covers creation time, provenance and any correction anchor/reason.

The schema guards immutable records against updates, deletes and replacement insertion of an existing key. A provider open validates the exact schema, SQLite integrity, foreign keys, all retained versions, contiguous revisions, current heads, relationships, confirmation lifecycle and legacy prefix. Digests and SQL guards provide integrity checks; they do not authenticate a malicious editor who can alter both records and evidence.

## Migration

The migration utility accepts only a valid synthetic v1 client and a separate destination. Example from the foundation worktree:

~~~powershell
python -I -S -B scripts/migrate_client.py --source "D:\AI Projects\Taxora-Workspaces\foundation\.artifacts\clients\synthetic-source.taxora" --destination "D:\AI Projects\Taxora-Workspaces\foundation\.artifacts\clients\synthetic-candidate-v2.taxora" --synthetic
~~~

Use the actual installed Python path if python is not on PATH. The source file must already exist. The command does not generate, locate or open real client data.

Migration captures all v1 rows through one validated read-only transaction. It preserves every raw data_json string, digest, timestamp, revision and client-metadata value in sealed legacy tables. Each old annual slot maps to one new review-required return identity. The full old revision sequence is retained.

Even if an old payload contains form names, migration does not infer jurisdiction, primary form, dates or filing relationships. Conflicting form scope across old versions remains visible in the preserved payloads. Nothing is recalculated, filled with default zeroes or transferred into another year.

The old payload-only hash remains explicitly tagged payload-v1. It is not relabeled as protecting the newly added identity envelope. Subsequent v2 edits append native digests and preserve the original archived prefix.

Before returning the candidate, the provider verifies archive equality, logical source fingerprint, row/history consistency, annual mappings, heads and references. Existing targets are never overwritten. A failed creation may remove only the target exclusively created by that operation.

## Source reconciliation is a point-in-time check

The source remains independently usable. Before considering a switch, compare it with the migration snapshot:

~~~powershell
python -I -S -B scripts/migrate_client.py --source "D:\AI Projects\Taxora-Workspaces\foundation\.artifacts\clients\synthetic-source.taxora" --destination "D:\AI Projects\Taxora-Workspaces\foundation\.artifacts\clients\synthetic-candidate-v2.taxora" --synthetic --check-source
~~~

The check includes all client metadata and all draft/history rows, including exact payloads, hashes and timestamps. An intervening financial revision or metadata edit raises MigrationConflict and requires reconciliation.

A successful check reports its observation time. It does not lock the original indefinitely, persist a permanent synchronized state, authorize filing or switch the native application. Edits after that check remain possible. Automatic cutover and divergent-copy reconciliation are not implemented.

## Design references

- docs/decisions/return-instance-storage.md
- docs/decisions/return-instance-storage-v2.md
- https://www.sqlite.org/isolation.html
- https://www.sqlite.org/backup.html
- https://docs.python.org/3.13/library/sqlite3.html
