# Taxora continuation — cycle 10

Status: corporate runtime staged on P:, 111/111 corporate regression tests passed on Windows (105.872s). 23 settlement tests and 9 return-chain tests are new; 79 are recovered corporate limit/return tests. Prior cycle's 505-test suite was independently green. No claim of a complete tax return or filing support.

- Parent: continuation-corporate-20261201; pinned prior snapshot: continuation-snapshot-20261201-c; base b069e0708cec2cd7b42e81b95f2bc067bca27ed1.
- Recovered source: RECOVERED_CORPORATE_SOURCE.json; runtime files under taxora/_corporate_nodes/ including corporate_settlement.py and rule_packages/.
- New taxora/corporate_chain.py; CLI --corporate-return-chain with review digest; tests/test_corporate_chain.py, test_corporate_nodes_settlement.py, test_corporate_nodes_limits.py.
- Source archive SHA256 a55db2f4a14aa26fb5ee11bde5c0245f815165d6c8add40d6df51712a6572437 verified on P: before extraction. corporate-chain-tests.log contains actual 111-test result.
- New chain reconciles income, interest/charity/NOL, detailed Schedule L/M-1/M-2, Schedule J credits/payments and refund/amount owed; crosschecks independent line 28; fails closed for unsupported scope and stale reviews.
- extend_cycle10.py SHA256 d0ed0b1234be60a306b901e2de75a1820f2a30497f2089b6bbda425de603dc38 verified. Extension launched after full 111-test pass; proposed 7 partial coverage targets, ninth synthetic workpaper and combined suite not accepted until combined-tests.log is green.
- Prior 176-file snapshot promotion to continuation-20261201-b passed hash preflight; do not modify that worktree until merge_verified_snapshot.py exits and promotion/full regression receipts are inspected. Main repository unchanged by this cycle.
- Next: inspect combined-tests.log and promotion receipts, resolve failures without weakening tests; then promote verified overlay to isolated integration branch, rerun full suite and perform actual native UI and storage/filing validations. Do not overwrite concurrent work.

## Cycle 12 verified checkpoint
650/650 post-allocation tests; 22/22 Form 7203 focused tests; 680/680 combined calculation, coverage, CLI and Workpapers display-model tests. 36 partial targets; 11 synthetic examples. Actual native window and storage acceptance still pending. All files on P:. CYCLE12_MANIFEST.json binds the staged source. Main repository not changed by this cycle. Next: complete guarded promotion, expand multiple-note basis, link K-1 and Form 7203 into individual-return source review, and implement partnership allocations/basis.

## Cycle 13 verified checkpoint
715/715 combined tests; 27 focused partnership calculation and 8 new CLI/viewer tests. 40 partial coverage targets, 13 synthetic examples. Linked 1065 allocation and outside basis; no client posting or filing. CYCLE13_MANIFEST.json pins source and dependencies. Next: complete conflict-checked isolated promotion, individual K-1 review pipeline, Form 6198 and Form 8582.
