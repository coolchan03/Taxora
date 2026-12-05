# Restart state (2026-12-04)

Nothing committed or pushed. Resume from here.

## Git
- Last commit: d4e2b06 (Form 3800 Sections B-D, 10.5 partial).
- Staged, NOT committed: 7.2 Form 1120 NOL/Schedule J and 9.4 election-out (tests pass).
- Index lock was removed; no git.exe writes were in progress when paused.
- Stale worktree folder for 4.1 renamed to
  P:\AI Projects\Taxora-Workspaces\item-4-1-worktree.stale-20261204 (partial copy, no .git). Safe to delete after review.
- Worktree for 12.1 (claude-cycle13-item-12-1) may be half-reset: recreate before committing 12.1.

## taxora/ui clash
- taxora/ui.py moved to taxora/ui/app.py; taxora/ui/__init__.py re-exports TaxoraApp and launch.
- Tests passing: workpaper viewer, startup smoke, client list UI, HOA screen UI.

## Uncommitted work
- About 126 changed/untracked entries; per-item status in notes/item-*.md.

## Still to do (from the list)
- 4.2, 5.4, 5.5, 6.2, 6.4, 8.1, 9.4 (acquisition edge cases), 14.3, 15.2, 13.1 (autosave).
- 4.1: recreate as clean worktree.
- Late-filing penalties and interest: needs printed source and scope decision.
- Blocked on 2025 sources or decisions: 1.6, 4.8, 6.1, 7.3, 8.2, 8.3, 10.3, 11.1, 13.2, 15.3.

## Before commit
- Run full suite (about 70 min), then commit and push only when everything is done.
