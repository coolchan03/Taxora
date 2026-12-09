# Form 1065 Schedule Review Design

## Intent

Expose the existing reviewed Form 1065 Schedule L, M-1, M-2, and plain-amount K-1 review calculations through the desktop return workflow. A preparer should be able to save a structured review record, recalculate it, and see precise blockers without changing the page-1 tax inputs.

## Goals

- Accept one JSON-safe reviewed schedule record under the existing draft review container.
- Validate Schedule L, M-1, M-2, and partner K-1 rows using the existing reviewed functions.
- Return line-oriented structured diagnostics for malformed or unsupported schedule data.
- Keep the workflow explicitly non-fileable and preserve existing page-1 behavior.

## Non-goals

- Official government PDF layout or fileable package assembly.
- Coded K-1 boxes, K-2/K-3 foreign tax computation, or M-3.
- Replacing the existing CLI contracts.

## Approach

The recommended approach is a thin adapter in the existing application calculation path, backed by a small headless review function. The adapter reuses `taxora.form1065_schedules` rather than duplicating tax arithmetic, stores only JSON-safe values, and reports the first-class diagnostic contract already used by the app. A separate UI redesign is deferred; the first delivery uses the existing review/diagnostics surfaces.

## Constraints

- Python standard library and current project dependencies only.
- Exact Decimal arithmetic and existing structured diagnostics.
- D: drive workspace boundaries remain unchanged.
- Every new behavior gets a failing test before production code.

## Success evidence

Focused schedule-review tests pass, the full unittest suite passes, the branch is clean, and the verified batch is committed and pushed to `claude/individual-return-ui`.
