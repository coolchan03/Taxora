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

## License decision rules
Taxora is free and open-source software and will not be sold (decided by the owner, 2026-12-14).
Taxora is licensed under the GNU General Public License, version 3 or (at your option) any later
version (GPL-3.0-or-later, see `LICENSE`). The owner left the choice open on 2026-12-14; GPL was
chosen because it can take in the widest range of candidate engines (the Taxora column below):

| Upstream license | If Taxora is GPL-3.0 / AGPL-3.0 | If Taxora is Apache-2.0 / MIT |
|---|---|---|
| MIT, BSD, ISC, Apache-2.0, CC0, Unlicense | can be incorporated with attribution | can be incorporated with attribution |
| MPL-2.0 | file-level copyleft; compatible | usable with MPL files kept under MPL |
| LGPL | compatible | usable as a separately replaceable library |
| GPL-3.0 | compatible (AGPL-3.0 §13 allows combination) | not combinable; the combined work would have to be GPL |
| GPL-2.0-only | **not** compatible with GPL-3.0 / Apache-2.0 | not combinable |
| AGPL-3.0 | compatible with AGPL-3.0; with GPL-3.0 the combination carries AGPL network terms | not combinable |
| no license | reference only, no code copied | reference only |

Always: preserve copyright, NOTICE and attribution; keep each upstream isolated under
`upstream/` at a pinned revision; check per-file notices and the licenses of dependencies.
This table is a screening guide, not legal advice.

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
