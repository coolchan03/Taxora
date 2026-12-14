# Decision: separate return instances within a permanent client file

Status: accepted architecture direction. The bounded synthetic v2 provider and lossless migration utility are now implemented in the continuation described in [return-instance-storage-v2.md](return-instance-storage-v2.md). The native interface continues to use v1 and its one working draft per client and tax year. Dated fact records, cross-return atomic operations, dependent calculation invalidation, cross-client links and automatic cutover remain future work.

## Decision and reason

Use indexed tables for individual return identities and immutable versions. Retain JSON for each return's inputs, calculation evidence and preparation state.

A single annual JSON container would put federal, state, local and amended drafts behind one revision counter. It would also make periods and filing relationships difficult to constrain. Separate return identities let those drafts have independent logical revisions while retaining one permanent client and one self-contained .taxora file.

Independent logical revisions do not imply simultaneous physical writes. The SQLite provider may still serialize writes to the file and report a transient lock error. The storage adapter and caller must preserve unsaved data and distinguish retryable contention from a stale revision.

This decision is a data-model choice. It does not establish tax-law eligibility, calculation coverage, filing authorization, encryption, or a production security release.

## Target records

| Record | Identity and responsibility |
|---|---|
| client | Retain the permanent client UUID and immutable client number. Code, display name and assignments remain editable labels. |
| return_instances | Stable return UUID, owning client UUID and creation provenance. Return identity is independent of filenames and display labels. |
| return_versions | Append-only (return UUID, revision) records. Each native v2 version freezes its identity envelope, payload, evidence and a version-tagged digest. |
| return_heads | One current revision pointer per return. Draft reads join the head to its immutable version. |
| legacy_return_map | An explicit mapping from each v1 annual slot to its migrated return UUID, with source snapshot and migration identity. |
| client_fact_versions | Versioned ownership and tax-classification facts, with subject, scope, declared effective bounds, recorded time, provenance, confirmation state and correction links. Return versions pin the fact versions actually used. |

The native return envelope must distinguish jurisdiction, primary form, tax-year label, explicit period start and end, declared period kind, filing kind and any known related return/revision. Unknown or conflicting facts remain visible as unresolved inputs. A year label must not silently become a calendar-year period.

Package selection must validate the declared period against the applicable form revision and rule package. No tax-year convention is inferred solely from the start or end calendar year. The product's supported tax-year boundary remains 2010 onward.

An original, amended or superseding filing is a separate return instance with an explicit relationship when known. An edit revision is never interpreted as an amendment. A relationship should identify the retained target revision when known, rather than following whatever draft happens to be current later. Same-client relationships must reject self-links and cycles. Conflicting period, jurisdiction or form evidence requires review; it is not permission to invent a filing relationship.

## Save and dependency invariants

A save checks the expected revision of the selected return, inserts its next immutable version and advances its head in one transaction. Another return's ordinary edit does not share that logical revision counter. Cross-return operations that require an atomic change must declare all affected return identities and expected revisions.

Calculation evidence must identify the exact rule package, return version, source records and dated facts used. Values consumed from another return require explicit versioned dependencies and provenance. Updating an upstream return can make dependent calculations stale; it must not silently rewrite historical snapshots or make an unsupported return complete.

Supporting schedules, worksheets and attachment decisions belong to a particular return version. Required government attachments remain distinct from client/preparer workpapers. A state return or a short period does not justify creating a duplicate permanent client.

Recorded time and effective time are separate facts. The current immutable client.entity_type label does not establish a classification history valid for every year. Ownership and classification changes require reviewed, dated records under the same client identity.

## Migration contract

Migration must create a new, exclusive target from a consistent v1 snapshot and preserve the original file. It must not recalculate returns, transfer financial amounts, insert default zeroes, rewrite source labels or automatically confirm recovered facts.

Retain the v1 tables as an immutable legacy archive. Preserve every original data_json string, digest, timestamp and revision exactly, together with all client metadata. A v2 version may reference the exact legacy row instead of reserializing it. Legacy digests must remain explicitly tagged with the v1 hash definition; an old payload-only digest must never be described as covering a newly added identity envelope. Subsequent v2 edits use a separately tagged envelope-and-payload digest.

Each legacy annual slot maps to one reviewable legacy return stub. Preserve its complete revision sequence. Unknown dates, jurisdiction, filing kind and relationships remain unknown. Conflicting scope among historical revisions requires review; migration must not silently split or merge histories. Filling reviewed metadata creates a new version and does not rewrite an older snapshot.

Before declaring the target valid, verify exact archive payload and hash equality, row counts, contiguous revisions, head correspondence, foreign keys and unique legacy mappings. Preserve the original history even when unresolved scope prevents a legacy row from becoming a usable native return.

Record the source snapshot's client-metadata and head/digest fingerprint. Cutover must detect edits made to v1 after that snapshot instead of discarding them. Source files and backup copies retain the same client identity; divergent copies require explicit reconciliation.

Append-only access and content digests are integrity contracts for the storage implementation. They are not a claim of cryptographic authentication or protection against a writer who can alter both data and hashes. Security and encrypted storage remain separate release gates.

## Implemented boundary and remaining decisions

The v2 implementation accepts explicit opaque catalog references without asserting tax coverage. It fixes the tax-year label at instance creation, permits an unknown filing kind to become known, freezes a known filing kind, freezes all confirmed identity dimensions, and represents corrections as separate instances with pinned provenance. Unconfirmed relationships may remain unresolved; confirmation requires a valid retained target revision. These decisions are specified in [return-instance-storage-v2.md](return-instance-storage-v2.md).

Catalog membership and tax-period eligibility still require year-specific rule packages. The exact date-bound semantics, overlap and correction rules for ownership/classification records, cross-client or combined-return references, cross-return atomic editing, dependent calculation invalidation and automatic cutover/reconciliation remain open implementation work. They are explicit gaps, not implicit defaults or implemented capabilities.

The existing provider remains limited to synthetic development data. This decision neither migrates an existing client file nor expands tax or filing coverage.
