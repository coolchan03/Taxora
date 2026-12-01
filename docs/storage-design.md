# Client file storage foundation

## Scope and release boundary

The initial storage backend keeps one synthetic client's identity and all tax years in one `.taxora` SQLite file. It supports explicit saves, reopen/recovery, revision history, protected identity transfer, and consistent backups. It does not calculate tax or claim filing support.

**This implementation is for synthetic development data only.** `ClientStore.create(..., synthetic=True)` requires the literal boolean `True`; other values fail before creating a file. Opening a file also verifies its synthetic marker. The file and its backups are plaintext. No password or encryption UI is implied. Production taxpayer storage must use a separately reviewed encryption and access-control provider before this gate can be removed. Credential-shaped JSON keys are rejected as an additional guard; this is not comprehensive secret detection.

## Future return identity

This foundation stores one working return per client and tax year. Its current
year key does not model several federal or state forms, short tax periods, or
separate original and amended returns in the same year.

A future schema must give each return instance a stable ID that distinguishes
jurisdiction, form, tax period, and its original, amended, or superseding
relationship. The permanent client UUID and client number must remain unchanged;
all existing revision history and source provenance must survive an explicit,
validated migration. Independently edited return instances need separate
optimistic revision checks.

A saved draft revision is an edit-history checkpoint, not an amended return.
Migration must not guess missing legacy period start/end dates. State returns,
short-year returns, and amendments must not be represented by duplicating the
client identity. This is a design boundary only; no return-instance schema or
migration is implemented in this milestone.

## Public API

| Operation | Behavior |
| --- | --- |
| `ClientStore.create(path, *, client_number, client_code, display_name, entity_type, synthetic=True)` | Exclusively creates a new file and permanent UUID; refuses an existing path. |
| `ClientStore(path)` | Opens an existing supported file; never creates or upgrades a file implicitly. |
| `store.client` | Returns a detached dictionary of client metadata. |
| `store.update_client(**changes)` | Updates only `client_code`, `display_name`, `preparer`, and `reviewer` atomically. |
| `store.save_draft(year, data, *, expected_revision)` | Atomically stores the next revision and immutable history snapshot. A new year requires revision `0`. |
| `store.get_draft(year)` | Returns the current snapshot, or `None`. |
| `store.list_years()` | Returns years in ascending order. |
| `store.history(year)` | Returns snapshots in revision order, or an empty list. |
| `store.transfer_identity(source_year, target_year, *, expected_revision=0)` | Fills only missing, explicitly allowed identity fields and records a confirmation-required transfer. |
| `store.backup(destination)` | Uses SQLite's online backup API to create a consistent independent `.taxora` file, refusing overwrite. |
| `store.close()` / context manager | Releases the database connection; close is idempotent. |

A snapshot contains `tax_year`, `revision`, `data`, `digest`, and `saved_at`. The digest is the SHA-256 of canonical UTF-8 JSON: sorted keys, no insignificant whitespace, Unicode preserved. Timestamps are UTC with a `Z` suffix. Returned dictionaries are independent of both stored data and caller-owned objects.

The UUID, client number, entity type, synthetic marker, and creation timestamp are fixed through this API. Client codes, names, preparer, and reviewer are editable. Entity-type conversion requires a future explicit workflow.

Client metadata updates are transactional field-level changes; they do not have same-field optimistic concurrency protection. Concurrent changes to the same metadata field use the last committed value. The native dialog submits only fields the user changed, so saving a name change does not overwrite an unrelated reviewer or preparer update. Draft inputs use the revision protection described below.

Validation errors raise `ValueError`. Invalid or unsupported files raise `InvalidStoreError`, a `StorageError` subclass. Stale writes raise `VersionConflict`, with `tax_year`, `expected_revision`, and `actual_revision` attributes. Existing or missing file paths raise the corresponding standard filesystem exceptions. SQLite I/O/locking errors remain observable; callers must report a failed save rather than claim it succeeded.

## Exact input boundary

Tax years are integers from 2010 onward; booleans, floats, and numeric strings are not years. Revisions are nonnegative integers and are also strict about booleans.

Draft data must be a JSON object containing only string-keyed objects, arrays, strings, integers, booleans, and nulls. Floats, nonfinite numbers, `Decimal` instances, tuples, sets, cycles, and excessive nesting are rejected. Represent monetary amounts as exact decimal strings, such as `"123.45"`. The calculation engine remains responsible for their domain-specific interpretation.

Known credential-shaped keys are rejected recursively. Never place actual taxpayer data, authentication material, or production credentials in this development backend.

## Transaction and file contract

Schema version 1 contains a singleton `client` row, the latest per-year `drafts`, and append-only `draft_history`. SQLite `application_id` and `user_version`, the exact application schema, metadata, foreign keys, revision continuity, current/history correspondence, canonical JSON, and every snapshot digest are validated on open. Unsupported schemas fail without migrations or silent repair.

Each write uses `BEGIN IMMEDIATE`. The revision is compared while the write lock is held. The current draft and history entry commit together or both roll back. Two concurrent writers starting from the same revision cannot both succeed. A conflict requires a fresh read and a deliberate merge or user choice; blindly retrying the old payload would defeat this protection.

`foreign_keys=ON`, `synchronous=FULL`, and rollback journal mode `DELETE` are configured. The database is a single file at rest. SQLite may create a transient `-journal` file while writing and needs it for crash recovery. Do not remove that journal or copy an active client file manually. Filesystem locking and durable-write behavior remain part of the deployment qualification; the implementation does not promise survival of broken storage hardware or filesystems that ignore synchronization.

A SHA-256 digest detects inconsistency; it is not a signature or an access-control mechanism. An attacker with write access can replace both payload and digest. Opening validates all retained history, which favors integrity over startup speed in this foundation and will require measured optimization if histories become large.

## Protected year transfer

Transfer reads the source and target in the same transaction and performs the same target revision check as an ordinary save. It creates a normal target revision. It supports both earlier and later target years.

Only explicitly allowlisted name, entity label, address, and contact fields under `data["identity"]` can transfer. Each leaf must be a string. Unknown keys and unexpected shapes are omitted. SSNs, EINs, dates, filing status, elections, dependents, assets, income, expenses, amounts, basis, credits, and carryforwards are excluded. No source financial field outside `identity` is copied.

The complete leaf allowlist is:

- Flat name fields: `name`, `first_name`, `middle_name`, `last_name`, `suffix`, `preferred_name`, `taxpayer_name`, `spouse_name`, `legal_name`, `business_name`, `entity_name`, and `dba`. Those same name fields may appear within `taxpayer` or `spouse` objects.
- Other flat fields: `entity_type`, `address_line1`, `address_line2`, `city`, `state`, `postal_code`, `country`, `email`, `phone`, `mobile`, and `fax`.
- Nested `address`: `line1`, `line2`, `street`, `street2`, `city`, `state`, `postal_code`, `zip`, and `country`. Nested `contact`: `email`, `phone`, `mobile`, and `fax`.

Existing target values are preserved, including empty strings and nulls. Nested address/contact fields are filled only when the target does not already contain that key. Different existing values are reported as conflicts. A malformed target identity or transfer-history container fails rather than being overwritten.

Each successful transfer appends a record to the reserved `data["_transfer_history"]` list with:

- `source_year`, `source_revision`, and `source_digest`;
- `target_year`;
- `requires_confirmation: true`;
- `copied_fields` and `conflicting_fields`, containing paths but no discarded values.

The application must surface that confirmation requirement. A transferred identity is not evidence that an address, entity classification, or other fact applied in a historical year. This backend provides no automatic confirmation endpoint. Financial continuity and carryforward imports require a separate future workflow with year-specific validation and explicit approval.

## Backup contract

Backups use `sqlite3.Connection.backup`, not a byte copy of an active file. The destination is created exclusively, is independently reopenable, and includes client metadata, all years, and full version history. A backup does not replace or restore over an existing file. After a successful return it is a self-contained `.taxora` file. Backups inherit the same plaintext, synthetic-only boundary as the source.

The foundation keeps the existing single-client API as the boundary for a future encryption provider. Replacing the backend requires a reviewed format/version change, key management, authenticated encryption, recovery procedures, access controls, and compatibility tests. A password flag alone does not meet that requirement.

## Verification

Run from the repository worktree with Python 3.13 or newer:

`python -B -m unittest discover -s tests -p test_storage.py -v`

The tests place temporary client files inside the worktree's `.test-tmp/storage` directory with an explicit `TemporaryDirectory(dir=...)`. On the authorized workstation the worktree and temporary files are on P:. Run with `TEMP` and `TMP` also directed to P:, and use `-B` to avoid bytecode artifacts.

Behavioral coverage includes reopen and immutable identity, exact serialization and digests, rejected inputs, history rollback when a SQLite trigger aborts a write, simultaneous writers, process-exit recovery of an uncommitted write, malformed/unsupported schema rejection, consistent online backup, and forward/backward transfers with poisoned financial fields.

## Primary technical references

- [Python 3.13 sqlite3 documentation](https://docs.python.org/3.13/library/sqlite3.html), including explicit transaction control and `Connection.backup`.
- [SQLite Online Backup API](https://www.sqlite.org/backup.html), describing consistent database snapshots while the source is live.
- [SQLite file locking and rollback journal recovery](https://www.sqlite.org/lockingv3.html), describing rollback journal transaction behavior and recovery.
