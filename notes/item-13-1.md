# Item 13.1 — single .taxora file, revisions, autosave

## Built
- taxora/revision_chain.py: append-only revision hash chain. Each entry commits to the previous entry's hash (SHA-256 over canonical JSON of prev_hash, tax_year, revision, digest, saved_at). verify_chain detects altered entries, removed or reordered revisions, and non-contiguous numbers.
- taxora/revision_chain.py: atomic_write_bytes — temp file in the same directory, fsync, os.replace; temp removed on failure, previous contents kept on failed replace.
- tests/test_revision_chain.py: 10 tests (chain links, determinism, tamper/removal/reorder detection, input validation, no aliasing, atomic replace success/failure, bytes-only).
- Result: 10 tests pass (`python -B -m unittest discover -s tests -p "test_revision_chain.py"`).

## Refused
- Did not change the SQLite schema. ClientStore._validate requires the exact version-1 table set, so persisting the chain inside the .taxora file needs a schema-version bump and migration. Not done here.
- Did not replace a live .taxora file with atomic_write_bytes. The store holds an open SQLite connection; swapping the file under it is unsafe. Draft saves stay on SQLite transactions.
- No encryption (item 13.2) and no client passwords.

## Gaps (not built)
- Revision hash chain is not stored in the .taxora file; existing draft_history rows have no chain hash, so ClientStore.history cannot yet be verified with verify_chain.
- Autosave: the existing save_draft is transactional, but there is no debounced autosave/crash-recovery driver and no atomic-replace path wired into ClientStore.
- Backups (ClientStore.backup) do not use the atomic write helper.
- Encryption at rest and encrypted backups (13.2, 13.3) untouched.

## Evidence: hang in tests/test_storage.py
- Not test_closed_store_rejects_further_operations (it passes). The hang is test_abrupt_process_exit_recovers_uncommitted_changes (tests/test_storage.py:370). Full test_storage run did not finish within 5 minutes; the verbose run stalled on that test name.
- Process list during the stall: test runner (PID 28560) waiting on child `python -B -c "...BEGIN IMMEDIATE; UPDATE drafts ... 'x'*500000 ...; os._exit(17)"` (PID 23592), which was still alive ~1 minute after start. I stopped those two processes only (both were mine). Cause not yet isolated; the child appears stuck during the 500 KB update with cache_size=1 on this Windows setup.
- Not worked around; test left unchanged.
