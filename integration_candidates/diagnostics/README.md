# Taxora integration candidate: preparation diagnostics

## Scope and status

Target: `coolchan03/Taxora`, eventually `P:\AI Projects\Taxora`.
Additive Python 3.10+ standard-library module, not a deployed feature. Private
repository metadata returned HTTP 404 via the GitHub connector on 2026-12-01;
therefore no actual Taxora commit, file layout, engine selection, progress file,
license, or adapter can be verified. Only the new `integration_candidates/diagnostics/`
paths are proposed. No upstream code is copied and no actual tax formula is
included. No production data, network submission or AI is needed. No UI changes.

## Why this patch matters

At OpenTaxEngine revision `90035119e91513e6eae1473f47e9eb8abb2467e8`, inspected
read-only through the public GitHub connector:

* [`opentaxengine/engine.py`](https://github.com/cameronehrlich/opentaxengine/blob/90035119e91513e6eae1473f47e9eb8abb2467e8/opentaxengine/engine.py)
  (blob `819bb318d14dcf236ab28fb87d5f66a3e7bd2caa`): `_resolve_atom` substitutes
  zero for unknown field references; `TaxReturn.compute` catches formula
  exceptions and continues. A returned numeric result or provenance record alone
  therefore cannot demonstrate complete dependency resolution.
* [`opentaxengine/data_model.py`](https://github.com/cameronehrlich/opentaxengine/blob/90035119e91513e6eae1473f47e9eb8abb2467e8/opentaxengine/data_model.py)
  (blob `747fc40320c3cf546b769cbf57936b78e3ca28c2`): the canonical data model uses
  Decimal monetary values, many of which have zero defaults; flattening alone
  cannot tell a genuine confirmed zero from an absent source field.

The independent module addresses those integration hazards with explicit
input/receipt evidence, typed statuses and fail-closed workflow gates. It does
not repair the upstream evaluator itself. Do not mark upstream coverage or
results verified merely because the legacy engine returned a number.

Authoritative filing context (consulted 2026-12-01):
[IRS MeF schemas and business rules](https://www.irs.gov/e-file-providers/modernized-e-file-mef-schemas-and-business-rules).
Actual reject criteria and XML schemas vary by return type and version; many
packages are distributed through registered e-services access. This patch is
preparation diagnostics, not an implementation of those official rejection
rules or evidence of e-file authorization, filing eligibility, or ATS approval.
The synthetic tests use a 2025 federal 1065 scope only to exercise scope matching;
none of their input/output inventories are certified Form 1065 requirements.

## Design and integration contract

1. The authoritative Taxora policy catalog selects a reviewed `Policy` by exact
   tax year, jurisdiction, return type, policy revision, rule revision. Missing
   policy or mismatched scope is a blocker. The caller must not manufacture a
   fallback policy or omit legally required fields/forms. `Requirement` lists
   controlled field keys and their types. All conditional applicability uses
   explicitly confirmed Boolean facts; unknown flags are not false. Required
   inputs cannot be downgraded to advisories. Advisory fields must be internal,
   non-calculation data and never govern applicability or tax amounts.
2. The client data adapter builds an immutable `Snapshot` using a new opaque
   UUID for each immutable return revision. Distinguish missing, proposed (e.g.
   OCR), confirmed and explicitly inapplicable. Confirmed facts must reference a
   protected evidence/entry record. Do not copy raw SSNs, EINs or source text
   into keys or public diagnostics. For identity use a vault reference. Map all
   values from the authoritative store without converting missing data to zero.
3. Call `diagnose(snapshot, policy)` before calculation. A `Stage.CALCULATION`
   blocker prevents passing that snapshot to the strict engine. Missing inputs,
   invalid amounts, and uncertain applicability appear with stable diagnostic
   IDs and field targets. Later-stage findings are withheld until prerequisite
   issues are resolved to avoid cascades of spurious messages.
4. Only a trusted server-side engine adapter may issue a `CalculationReceipt`.
   Bind the receipt to exact snapshot UUID, scope, policy/rule revision, and a
   unique run UUID. Set `coverage_confirmed` only from a verified, complete
   coverage inventory for all applicable forms and rules. Set
   `dependencies_confirmed` only when the actual execution verified every
   required dependency and succeeded. Produce typed output records and protected
   trace UUIDs; use `DEFAULTED`, `FAILED`, `MISSING` or `UNSUPPORTED` as appropriate.
   For Decimal engines, `decimal_to_cents` converts exact amounts without
   rounding or binary floats, regardless of ambient Decimal context. Subcent
   values must be handled by the applicable reviewed tax-year rounding rule
   before conversion. Do not mark missing or defaulted amounts `VERIFIED`.
5. `diagnose(snapshot, policy, calculation)` gates review. A failed, incomplete,
   unsupported, stale or unproven calculation, missing required output, or
   invalid output blocks review and all subsequent stages. No acknowledgment can
   override these blockers.
6. Once authorized review is performed, the existing access-control/review
   system issues a `ReviewReceipt` bound to the snapshot, policy and calculation
   run UUID, with reviewer reference and exactly the current warning IDs. The
   module checks binding and acknowledgment; it does not authenticate a reviewer
   or verify the existence of a trace/evidence UUID. Use transactional
   server-side comparison against the latest stored revision before any final
   action to avoid stale/TOCTOU races. Clients, AI or arbitrary JSON must never
   issue trusted receipts. Keep signed/auditable receipt history in the protected
   client store; never treat a user-supplied `Report` as an authorization token.
7. `Report.as_dict()` is a stable, value-free view for a future diagnostics
   center; `Issue.target` can link to the field/form via a trusted mapping.
   Local finalization readiness is not permission to print a "file-ready" mark,
   transmit a return, or bypass official form, schema, attachment, signature,
   review or security requirements. No e-filing is implemented.

### Compatibility with earlier integration candidates

No import or dependency on patches 01 (rule registry) or 02 (client year
storage); all three can be applied independently. Do not create a duplicate
calculation or client database. Adapter plan:

* Use rule registry `Scope`, `RulePack.revision`, `Coverage`, and `Result` to
  build exact-scope policy and engine receipt. Translate `MissingInputs`,
  `CoverageError`, and `CalculationError` into blocked statuses. The metadata
  and trace still require reviewed rules, execution evidence and complete
  applicable coverage. Do not infer `VERIFIED` from arbitrary dictionary keys.
* Use the client store's permanent client identity/year/revision to identify the
  authoritative immutable return snapshot; mint/persist an opaque unique
  snapshot UUID when the return version changes. Do not derive the UUID from
  SSN/EIN or simply use revision number alone (collisions across clients/years).
* Future patches may supply Schedule L/M-1 arithmetic diagnostics, real form
  policies, attachments, linked returns, OCR confirmation workflow and
  jurisdiction-specific rule packages. Keep these as separate domain validators
  under one authoritative engine and policy catalog. Do not add fake rules or
  mark any actual tax form covered by this diagnostic layer alone.

## Tests and safe application

Use a clean isolated worktree and inspect current source and policies before
applying. Check all three paths are unused or byte-identical to the candidate.
From the intended Taxora repository root, using the exact downloaded patch path:

```powershell
git status --short --branch
git apply --check <downloaded-patch-path>
git apply <downloaded-patch-path>
python -m unittest discover -s integration_candidates/diagnostics/tests -v
git diff --check
```

Stage the new files for review, run the selected production engine's tests and
integrate the actual trusted adapters before claiming completion. No changes to
main, live client files or filing services have been made. A standalone test
pass establishes the candidate's behavior, not that it works in the unknown
private codebase. The morning developer must also add integration tests for
actual source-to-snapshot binding, real rule coverage and permission-checked
review/finalization. The module deliberately does not implement statutory
rounding, official rejection rules, encrypted persistence or authorization.
