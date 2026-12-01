# Return-instance storage v2 implementation scope

This implements the indexed-return direction in docs/decisions/return-instance-storage.md for synthetic development data. The existing v1 client and native interface remain usable. This slice adds an opt-in storage API and a migration command; the native preparation interface is not switched to v2 automatically.

## Decision

Use a separate ReturnStore provider with SQLite schema version 2. Retain one permanent client and independent immutable return versions and head pointers. A single annual JSON container was rejected because it couples federal, state and amendment revisions. Changing the existing v1 provider in place was rejected because it would require an immediate, lossless UI selection and migration workflow. The separate provider permits real persistence and migration verification before that UI change.

Identity uses taxora-return-identity/1: explicit tax_year, catalog_version, jurisdiction, primary_form, period_start, period_end, period_kind, filing_kind, related_return_id, related_revision and confirmed. Catalog values are caller-supplied version references and identifiers; syntactic validity does not establish coverage or tax eligibility. Unknown values stay null/unknown. No calendar period is inferred from a year label. Calendar periods, when declared, must have calendar boundaries; other period eligibility remains a rule-package responsibility.

The tax-year label is immutable from instance creation. A filing kind may change from unknown to known, but a known filing kind cannot change in an ordinary revision. Confirmed identities cannot change within the same instance. A mistaken confirmed identity is corrected by creating a replacement instance with an explicit correction_of revision and reason in its immutable provenance. This relationship does not imply an amended filing. Filing relationships may remain unanchored while unconfirmed; confirmation requires an existing anchored revision and reviewed consistent identity. Self-links, missing targets and cycles across retained relationships are rejected.

## Persistence and integrity

ReturnStore.create(), create_return(), save_return(), get_return(), history(), list_returns() and backup() operate on a synthetic-only .taxora file. A save checks the selected return's expected revision, inserts its immutable version and advances its head within BEGIN IMMEDIATE. A different return has a separate logical counter. SQLite still serializes physical writes; busy errors and stale revisions remain different outcomes.

The schema has client, return_instances, return_versions, return_heads, legacy_client, legacy_drafts, legacy_draft_history, legacy_return_map and migration_records. A separately tagged instance digest binds creation time, provenance and the exact correction anchor/reason. Native version digests bind that instance evidence, the permanent client, return, revision, identity, payload and saved timestamp under taxora-return-v2. Imported v1 payload hashes retain the payload-v1 definition; they are not represented as covering new metadata. API restrictions and SQL triggers preserve immutable rows, including rejecting replacement insertions of an existing immutable key. Reopen validation checks every retained version, the one-way legacy-to-native transition, confirmed-identity immutability, anchored relationships and a head at the last contiguous revision. These unkeyed hashes do not authenticate a malicious file editor.

## Migration and reconciliation

migrate_v1(source, destination) obtains one validated read-only transaction snapshot, including exact raw JSON strings, timestamps, digests, revisions and client metadata. It creates an exclusive new target. The source is never edited, renamed, replaced or recalculated. Every annual history maps to one unresolved legacy return instance. Scope is not inferred from payloads, and financial values are not transferred between years.

Before returning the target, verify exact archive equality, the full logical source fingerprint, contiguous histories, heads, mappings, schema and foreign keys. Existing targets are never overwritten. A failure may remove only the target exclusively created by that call.

assert_source_unchanged(store, source) compares a fresh validated snapshot with the recorded full client/draft/history fingerprint. It detects intervening metadata or financial edits at the observation point. It is not an automatic cutover, a persistent lock or a guarantee against edits made after the check. Automatic file switching and divergent-copy reconciliation remain unimplemented.

## Explicit boundaries

Tax years are 2010 onward. Only literal synthetic=True is admitted. No encryption, real-client release, additional tax calculation coverage, dated ownership/classification fact ledger, cross-client combined return relationship, cross-return atomic edit API or native v2 interface is added in this slice. Existing jobs and worktrees are preserved.

## References

- https://www.sqlite.org/isolation.html
- https://www.sqlite.org/backup.html
- https://www.sqlite.org/lang_conflict.html
- https://www.sqlite.org/lang_createtrigger.html
- https://docs.python.org/3.13/library/sqlite3.html

SQLite documentation supports explicit transaction boundaries and serialized writers. Python's documented URI read-only connections and backup interface are used where appropriate.
