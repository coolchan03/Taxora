# Taxora integration candidate: versioned rule coverage and dependency validation

## Status and provenance

This additive Python 3.10+ standard-library-only reference implementation is for
review, not deployment. The private `coolchan03/Taxora` repository and its main
branch returned HTTP 404 through the authenticated GitHub connector. This could
mean the repository is inaccessible, absent or not initialized. Its real tree,
AGENTS.md, CLAUDE.md, MASTER_PLAN.md, INTEGRATION_SPEC.md, UPSTREAM_MANIFEST.json,
PROGRESS.md, selected runtime, tests and current commit could not be inspected.
The path `integration_candidates/rule_registry/` is proposed, not confirmed.
No Taxora base SHA is claimed. No existing file is edited by this patch.

Public architectural references inspected at exact revisions:

- Filed Open Tax Engine (`filedcom/opentax`), commit
  `2cee5550347c19779153ab6f380a09e90d30d1e9`, AGPL-3.0 per GitHub metadata:
  [year-keyed catalog](https://github.com/filedcom/opentax/blob/2cee5550347c19779153ab6f380a09e90d30d1e9/catalog.ts),
  [dependency traversal](https://github.com/filedcom/opentax/blob/2cee5550347c19779153ab6f380a09e90d30d1e9/core/runtime/graph.ts),
  [node registry](https://github.com/filedcom/opentax/blob/2cee5550347c19779153ab6f380a09e90d30d1e9/core/types/node-registry.ts).
- IRS Fact Graph (`IRS-Public/fact-graph`), commit
  `5599f75ba3047294c1b46e16eb3141dcde046643`,
  [README](https://github.com/IRS-Public/fact-graph/blob/5599f75ba3047294c1b46e16eb3141dcde046643/README.md)
  describing a knowledge graph for tax rules. License requires separate review;
  GitHub's metadata returned NOASSERTION.

The code here is independently authored, not a port or copy of either project.
No upstream code, formulas, assets, workbooks, or dependencies are included.
The references are architectural research, not legal authority for tax amounts.

## Behavior

- Scope a package by exact tax year (2010+), jurisdiction and return type;
  require an explicit immutable revision identifier. No nearest-year fallback.
- Register form/schedule/worksheet identifiers as coverage entries; verified
  entries require output rules and declared authority/test evidence; partial or
  unimplemented entries require explicit limitations. Unknown entries block
  calculation. Empty registry means no coverage, not universal coverage.
- Validate the complete dependency graph before use, including disconnected
  nodes. Reject duplicates, missing rule/output identifiers and cycles.
- Plan only the requested forms' transitive rule closure; execute once per node
  in a reproducible topological order. Missing inputs fail before calculation.
- Monetary values are signed integer cents. Reject floats, booleans, strings,
  unknown input names and overrides of derived values. Rules see only declared
  dependencies; return read-only output and trace mappings.
- Export a JSON-compatible coverage manifest with metadata only; no taxpayer data.

## Integration contract and limits

This is a reference boundary, not a recommendation to replace an existing
engine or add a second production calculator. Read the real project instructions
and inspect its selected runtime first. If it already has a registry/graph,
merge the tested validation and fail-closed coverage semantics into that
implementation instead of installing this as a competing engine. If the actual
runtime is not Python, port the contract and tests to its chosen language.
If retained as a Python adapter, preserve one calculation owner and explicitly
map canonical form/line IDs, entity types and jurisdiction IDs.

Each package is an in-process immutable snapshot of metadata; the host must
bind revision IDs to signed or hashed, reviewed code and rule data, archive prior
versions, and ensure distinct code changes receive new IDs. Evidence is a
maintainer assertion, not proof that a test passed or a source is official.
Production registration must independently verify authority, tax year, test
receipts and coverage of every output and its full transitive dependencies.
A form status does not certify the complete return. The host must enumerate all
applicable forms and validate return-level diagnostics separately.

Formula callbacks must be trusted, reviewed, deterministic functions. They may
technically close over mutable state or perform I/O; this module does not isolate
or sandbox them. Do not execute uploaded rules or AI-produced callbacks directly.
Only use audited formulas and rule-specific rounding, including exact rational
or decimal intermediate arithmetic where needed; this boundary represents
monetary facts in cents, not all possible tax fact types. Explicitly model
nonmonetary facts and collection/conditional/cross-jurisdiction dependencies in
the selected engine. No statutory formulas or tax rate tables are included.
No real form is marked verified: every test uses synthetic rules, fake evidence
on the reserved example.invalid domain, and fictional cents. The entity/year
scope in the test fixtures does not assert any actual 1120-S coverage.

The result trace includes financial amounts and must be treated as sensitive
by the application, not dumped to logs. The coverage manifest contains only
public rule metadata, provided maintainers never embed taxpayer information in
identifiers or references. UI and UI UX Pro Max are not relevant to this patch.

## Review and test on Windows

Use an isolated, clean worktree or integration branch under P:. Verify the actual
repository state, project instructions, runtime and destination paths. Save the
patch to a known path on P:, then from the isolated worktree run:

```powershell
git status --short
git apply --stat 'P:\path\Taxora_20261130_2200_rule_registry.patch'
git apply --check 'P:\path\Taxora_20261130_2200_rule_registry.patch'
# Only if review approves the independent candidate and paths are unoccupied:
git apply 'P:\path\Taxora_20261130_2200_rule_registry.patch'
$env:PYTHONPATH = 'integration_candidates/rule_registry'
$env:PYTHONDONTWRITEBYTECODE = '1'
python -m unittest discover -s integration_candidates/rule_registry/tests -v
Remove-Item Env:PYTHONPATH
Remove-Item Env:PYTHONDONTWRITEBYTECODE
```

The patch has no dependencies on other overnight patches. Do not force apply
or overwrite another developer's changes. Run the actual selected engine's
regression suite as well, and update PROGRESS.md only with verified integration
results. No source push, live branch edit, or local-machine access was performed.
