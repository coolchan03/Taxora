# Upstream acquisition and license audit

Status: **not started — needs a run on a machine with access to the upstream repositories.**
The first gate in PROGRESS.md is to acquire the upstream candidates, audit their licenses,
build each one unchanged and run its own tests. No upstream code is in this repository.

## How to run the gate
1. From the repository root: `python tools/pin_upstreams.py`. It shallow-clones each candidate
   into `upstream/` (ignored by Git, never executed by the script), records the exact commit
   SHA in `UPSTREAM_MANIFEST.json`, and makes a preliminary SPDX guess from LICENSE/COPYING files.
2. For each candidate, a person confirms the license from the actual files (including any
   per-directory or per-file notices, NOTICE files and dependency licenses) and sets
   `license_review` to `approved`, `reference-only` or `rejected`, with notes.
3. Build each approved candidate **unchanged** in its own isolated environment and run its own
   test suite. Record the command, tool versions and pass/fail counts here.
4. Only then compare engines on accuracy against synthetic scenarios and official examples
   (see "Choosing the engine" below).

## License decision rules (to confirm with counsel)
- Taxora's own license and distribution model (desktop Windows app plus web) decide which
  licenses are compatible. That choice is still open and should be made first.
- Permissive licenses (MIT, BSD, Apache-2.0, ISC) can generally be incorporated with attribution
  and NOTICE preserved.
- Weak copyleft (MPL-2.0, LGPL) can be used with file- or library-level isolation.
- Strong copyleft (GPL, AGPL) code cannot be merged into a closed-source product; it can still
  serve as an independent test oracle run separately, if its license allows that use.
- No license found means all rights reserved: reference only, no code copied.
- Preserve all attribution; keep each upstream isolated under `upstream/` at a pinned revision.

## Choosing the engine
Taxora already has an engine-agnostic kernel (`taxora.graph`): exact money, cited and
versioned formulas, source trace, missing-value propagation, overrides and per-year coverage
gating. A candidate engine is adopted by expressing its rules as year packages that run on this
kernel (or by wrapping it behind the same interface), after:
- license approval;
- unchanged baseline build and passing upstream tests;
- accuracy on a shared synthetic scenario suite and official IRS/state examples;
- coverage of the priority forms (business returns first: 1065, 1120-S, 1120, then TX/MS/LA).

## Candidates
| Repository | Revision | License detected | Review | Baseline tests |
|---|---|---|---|---|
| See `UPSTREAM_MANIFEST.json` (19 candidates) | not pinned | not run | pending | not run |
