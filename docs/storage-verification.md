# Storage verification checkpoint

The corrected simultaneous-writer test passed against the unchanged current storage runtime and was promoted after both existing full runs finished. **No clean full-suite rerun with the promoted harness is claimed.** The evidence consists of 23 other cases passing in the current-runtime full run, plus the corrected concurrency case passing separately.

The [machine-readable verification record](../registry/storage-verification.json) preserves the run scopes, exact raw source hashes, focused persistence evidence, and promotion details. Raw logs and tracebacks remain outside published source.

## Observed runs

| Run | Cases | Result | Reported unittest time |
|---|---:|---|---:|
| Original 23-case run, process 6332 | 23 | Exit 1: one failure and one cleanup error in the old concurrency harness | 10,943.858 s |
| Current-runtime 24-case run, process 24948 | 24 | Exit 1: the same harness failure and cleanup error; the other 23 cases passed | 9,834.926 s |
| Corrected isolated concurrency case, process 4032 | 1 | **Exit 0: passed, no failures, no errors** | 529.131 s |

The original 23-case run loaded an earlier test/runtime version. This record does not assign the later current-source hashes to that historical loaded version. The archived raw test hash below identifies the current 24-case source before promotion.

## Confirmed failure and bounded conclusion

Both full runs failed at `tests/test_storage.py:207`, where the old harness asserted `self.assertFalse(thread.is_alive())` after a 20-second join. A worker was still alive. Fixture cleanup then raised `PermissionError` with Windows error 32 because a worker still held the synthetic SQLite file.

The harness did not own every started worker through cleanup. Its early liveness assertion prevented the test from reaching the saved-winner, stale-write rejection, and history assertions. These failures therefore do not establish production data loss. The correction changes the test harness; it makes no storage-runtime change.

The replacement uses a `ThreadPoolExecutor` context to wait for every submitted worker, including coordinator/open failure paths. Workers publish readiness or explicit failure, and a coordinator `finally` block releases waiters. Thirty-second polls report progress; they are not completion deadlines or pass criteria. No worker is terminated.

## What the focused passing case proved

The focused runner imported the intended `taxora/storage.py`, verified its source hash, and ran exactly `ClientStoreTests.test_simultaneous_writers_do_not_lose_updates`.

1. Both contenders opened their own connections and reported readiness before writes began.
2. Worker A saved the expected revision-1 draft as revision 2, with data `{"winner": "A"}`.
3. Worker B initially received genuine `SQLITE_BUSY` (code 5) from `BEGIN IMMEDIATE`. A busy result alone was not accepted as successful stale-write rejection.
4. Both worker connections closed before the stale retry. The retry used B's identical `{"winner": "B"}` payload and identical expected revision of 1.
5. That retry raised an actual `VersionConflict` for tax year 2024 with expected revision 1 and actual revision 2.
6. The persisted snapshot exactly matched A's saved snapshot. History contained exactly revisions `[1, 2]` and exactly the original snapshot followed by A's winning snapshot. No extra history row appeared.

The observed conflict path is **`retried_after_busy`**. This run does not claim to exercise the direct simultaneous `VersionConflict` path.

The initial snapshot payload digest was `d6b8147092053882dfd51ac7adac39ef185c128fbbbede81818f23715f84f359`. The winning snapshot payload digest was `ea059ecc6057876d30e6103cf11c557a676c9ee10010cdc737c59ac54220be41`. The machine-readable record retains their timestamps and complete synthetic snapshots.

## Source and evidence fingerprints

These fingerprints identify exact retained raw bytes. Before/after guards confirmed that the original test, current runtime, and candidate remained unchanged throughout the focused run.

| Artifact | Raw bytes | SHA-256 |
|---|---:|---|
| Current 24-case test before promotion; archived as `original-test_storage.py` | 20,764 | `2aaf85110c7bb10f93ff29294f958f4d3788b8c9c780ef71f2813bc04526c70f` |
| Executed candidate and raw promoted `tests/test_storage.py` | 28,487 | `c7e1f58b43273a8a94a1e2fd695469be13002b7f96b6e785b488ec1dd74415c7` |
| Unchanged current `taxora/storage.py` | 21,536 | `9581de8e2ee20d0c412ad1223751b1ae79dba47fba3ad23402b65e8e658352be` |
| Retained `focused-result.json` | 6,374 | `03a916d17ebac61b4fb6c90c571b575b4ef67311b97129a01c5fefe4b2586c8d` |
| Retained promotion record | 1,036 | `a9a60a1c08573444ac4111b9730ab4f0752e9d87809aee2e2cc0a8e44da0dcca` |

The candidate, archived original, focused report, runner, and raw log are retained under `.artifacts/storage-concurrency-candidate/`. Raw tracebacks and private host/account paths are not reproduced in these published evidence files.

The focused report records a start of `2026-12-01T06:37:07.240691+00:00` and finish of `2026-12-01T06:45:57.057338+00:00`. Its observed child exit was 0, with exactly one test, empty failures, and empty errors.

## Review and promotion

A separate reviewer examined the replacement method, added standard-library imports, and focused runner, including its source, hash, and exit guards. The code review was accepted with no material blocker. That review was not an independent test rerun.

Promotion was recorded at **2026-12-01T06:50:41.155267+00:00** in `promotion-20261201T065041155323Z.json`, after the two existing full runs had finished naturally. Root independently verified the exact candidate bytes in both the isolated client-storage worktree and the foundation worktree. The original 20,764-byte file was archived as `.artifacts/storage-concurrency-candidate/original-test_storage.py`. AST comparison established that the other 23 test methods were unchanged. The runtime stayed unchanged.

Git publication may normalize text to LF with one final newline after verifying AST equivalence. The hashes above remain references to the executed raw bytes, including the candidate's CRLF line endings; they are not claims about an unmeasured normalized Git blob.

## Reproduction instructions

**The following commands are instructions, not additional observed runs.** Use Python 3.13 or later from the repository root, with the checkout and temporary directories on the authorized project volume. These tests create synthetic fixtures; `-B` suppresses bytecode-cache writes.

Run only the corrected concurrency case:

```console
python -B -m unittest discover -s tests -p test_storage.py -k test_simultaneous_writers_do_not_lose_updates -v
```

Run the full storage suite:

```console
python -B -m unittest discover -s tests -p test_storage.py -v
```

No post-promotion full-suite result, schema migration, or performance guarantee is asserted by this checkpoint.
