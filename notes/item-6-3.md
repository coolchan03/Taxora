# Item 6.3: Form 1120-S Schedules K, L, M-1, M-2 and Schedule K-1 printing

Status: STOPPED, UNVERIFIED. No code written. No tests written. Nothing under `taxora/` changed.

## Why it stopped

The working rule is: pin every printed line to the printed 2025 Form 1120-S and Schedule K-1 (1120-S) sources; if a source cannot be read, mark it unverified and stop.

- The workspace holds no 2025 Form 1120-S PDF. A glob for `*1120s*` under the worktree and `f1120s*` under `C:/Users/Alex/AppData/Local/Claude-Data` found nothing.
- `registry/reference_sources.json` has a pin for `f1120s--2025.pdf` (sha256 `c4b7cae7...`, 267113 bytes, IRS prior-year catalog). That pin has no local file behind it, so the printed lines cannot be read from here.
- The registry has no pin at all for a Schedule K-1 (Form 1120-S) PDF. The only `i1120s` entries are instructions for 2021 to 2025. No K-1 caption can be pinned.

Without the printed text, Schedule K line numbers, Schedule M-1 and M-2 captions, and the K-1 captions cannot be verified. They were not written from memory.

## What the existing code does (for the next session)

- `taxora/schedule_l.py`, `taxora/schedule_m1.py` and `taxora/schedule_m2.py` are pinned to the printed Form 1120 (f1120--2025). Their own docstrings say Schedule L uses the same layout for 1120-S. That claim has not been checked against the 1120-S text.
- Schedule M-2 in `taxora/schedule_m2.py` is the Form 1120 retained-earnings roll-forward. Form 1120-S Schedule M-2 is different: it carries the AAA, other adjustments account, and E&P columns. Reusing `schedule_m2.roll_forward` for 1120-S would be wrong. Confirm against the printed 1120-S before building.

## To unblock

1. Place the printed 2025 `f1120s--2025.pdf` in the workspace, or give its local path, and confirm the sha256 matches the pin `c4b7cae7f2283a2e3225523ea001a710109fee34aad909461421025b287cd18d`.
2. Add a registry pin for the 2025 Schedule K-1 (Form 1120-S) PDF, with its sha256, and place the file the same way.
3. Re-run this item. Build `taxora/form1120s_schedules.py` with TDD, reusing the tie-out shape from `schedule_l.py`, `schedule_m1.py` and `schedule_m2.py`. Refuse boxes that are not built.

Nothing in this note was committed or staged. No git commands were run.
