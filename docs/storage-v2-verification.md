# Return-instance storage verification

## Implemented scope

The opt-in schema-v2 provider retains one permanent synthetic client with independent return identities, immutable revisions and per-return optimistic saves. It adds a lossless v1 migration utility and a point-in-time source reconciliation command. The native preparation interface still uses v1. No tax coverage, filing authorization or real-client security is added.

The final run is performed on the foundation working source after the reviewed insertion guards and test-fixture resource correction. Runtime and test bytes are frozen before and after execution; imported Taxora module paths must resolve into the foundation worktree. Raw logs and synthetic databases remain under .artifacts, outside Git.

## Final working-source result

Completed at 2026-12-01T16:12:03.423788+00:00. All failure, error, skip, expected-failure and unexpected-success counts were zero. All recorded runtime/test source hashes were unchanged, and every imported Taxora module resolved into this worktree.

| Group | Tests passed | Duration (seconds) |
|---|---:|---:|
| Existing calculation/import/core | 42 | 0.041688 |
| Existing session/worksheet | 36 | 0.011985 |
| New identity/storage/migration/guards/CLI | 42 | 2154.334588 |

The final run contains **120 tests**, including all **42 new v2 cases** on the corrected working source. The 22-case candidate and earlier 35-case runs are separate evidence, not extra distinct final tests. Timings include this host's filesystem and test-output costs.

Reproduce the new-feature scope from the foundation directory with:

~~~bat
python -B -m unittest discover -s tests -p "test_return_*.py" -v
~~~

The exact combined driver is retained at .artifacts/return-instances-20261201/verify_final.py. registry/storage-v2-verification.json records per-group results, source hashes, module paths and hashes of the retained raw evidence.

## Earlier evidence retained

- Feature-missing runs: 14 identity tests, 16 storage tests, 5 migration tests and 3 command-line tests each failed before implementation.
- The first identity run passed all 14 cases; the first real SQLite in-memory storage run passed 15 contracts.
- An independent source review found that ordinary UPDATE/DELETE triggers did not fully enforce the intended immutable-key contract against SQLite replacement insertion. Two focused regressions reproduced that behavior. Two retained-history validation regressions already passed. The public save API itself did not issue REPLACE.
- The corrected candidate adds persisted BEFORE INSERT duplicate-key guards. Its 22-case verification passed with no failures, errors, skips, expected failures or unexpected successes; candidate source hashes were unchanged. This covered 15 real SQLite in-memory storage contracts, 4 guard/history regressions and 3 CLI cases, including real-file migration and later source-change detection.
- The earlier 35-case root run completed with no assertion failures and one cleanup error. Its malformed-source fixture used a SQLite transaction context without explicitly closing its raw connection. Windows then refused temporary-file removal. A diagnostic proved the connection was usable after context exit and unusable after explicit close. The test now uses contextlib.closing around its transaction context. Production migration code was not changed for that cleanup error.
- The old v1 23/24-case harness failures and separately passing corrected concurrency case remain documented in storage-verification.md. They are not overwritten or described as a clean full-suite run.

## Review

Independent source review covered identity lifecycle, complete history validation, pinned relationship/correction provenance, transaction boundaries, source preservation and legacy digest semantics. It established no Critical issue and one Important SQL insertion-guard issue, resolved by the focused candidate. Reviewers did not run the host tests; executable evidence is the root's recorded runs.

Documentation review clarified that a known filing kind is immutable before confirmation and that supplied anchors must exist even when missing relationship details remain unresolved.

## Limits

The tests exercise structural persistence, exact input retention, failure behavior, migration and source reconciliation. They do not certify tax-law eligibility or calculation coverage for the stored identity, concurrent multi-process v2 contention under every filesystem, crash recovery of the new v2 schema, encryption, adversarial file authentication, production client admission, UI migration cutover or e-filing.

The new v2 real-file conflict case uses separate connections and a stale saved revision; it is not represented as a simultaneous multi-process write race. Existing v1 crash-recovery/concurrency evidence remains separately scoped. The final run does not repeat the old full v1 storage suite or the native visual UI checks.

## Primary implementation references

- [SQLite isolation](https://www.sqlite.org/isolation.html)
- [SQLite backup](https://www.sqlite.org/backup.html)
- [SQLite conflict handling](https://www.sqlite.org/lang_conflict.html)
- [SQLite triggers](https://www.sqlite.org/lang_createtrigger.html)
- [Python 3.13 sqlite3](https://docs.python.org/3.13/library/sqlite3.html)

SQLite documents the special replacement/deletion-trigger behavior. Python documents that a connection's transaction context does not close the connection. The specific implementation and verification results above are Taxora development evidence.
