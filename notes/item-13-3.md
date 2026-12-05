# Item 13.3 — Encrypted backups and restore tested end to end

Status: **built and tested** (pending user review). Not marked done in COMPLETION_CHECKLIST.md or PROGRESS.md; those are not edited here.

## Decision
User chose the `cryptography` package (2026-12-04). Added `dependencies = ["cryptography>=43"]` to `pyproject.toml`. Installed version 51.0.1 in the Python 3.13 environment.

Note: `pyproject.toml` was changed by another session during this work (`dynamic` version). That change was left as is.

## What was built
- `taxora/backup.py`
  - `create_backup(source_path, archive_path, key) -> manifest`: AES-256-GCM over `4-byte manifest length | JSON manifest | payload`. The manifest records `sha256`, `size`, `source_name`, format and version. The magic header is bound as associated data. Nonce is random per archive.
  - `restore_backup(archive_path, dest_path, key, overwrite=False) -> manifest`: refuses to overwrite an existing dest unless `overwrite=True` (raises `FileExistsError` before decrypting). Wrong key or tampered bytes raise `BackupError` with nothing written. The manifest hash and size are checked against the restored payload before anything is replaced. Writes to a temp file in the destination folder, fsyncs, then `os.replace`.
  - Key must be exactly 32 bytes. Empty or short keys raise `BackupError`. No default key is generated or stored (13.2 untouched).
- `tests/test_backup.py`: 8 tests covering round trip, no plaintext in archive, manifest hash, wrong key refused with nothing written, tampered archive refused, no overwrite without flag, overwrite with flag, missing/short key refused.

## Verification
`python -B -m unittest discover -s tests -p "test_backup*.py"` → Ran 8 tests, OK. Failing run before implementation: import error (module missing), as expected under TDD.

## Not done / follow-ups
- Store-module integration (taking a backup of a live `.taxora` file under 13.1's locking) is not wired; this module works on any file path.
- No CLI command added.
- Synthetic data only.
