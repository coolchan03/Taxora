# Taxora architecture (current state)

Taxora is being built engine-first: the foundations below are deliberately free of tax rules.
Rules arrive later as immutable year packages from the engine chosen after the upstream
audit (docs/UPSTREAM_AUDIT.md).

```
src/taxora/
  money.py           exact Decimal money; floats rejected; explicit rounding
  years.py           tax years 2010+ only; hashed, immutable year packages
  clients.py         permanent ULID client IDs, editable client codes, SSN/ITIN/EIN checks
  diagnostics.py     severities, critical blockers, documented and reviewed overrides
  coverage.py        coverage per year/jurisdiction/form; preview/paper/e-file gate
  graph.py           deterministic calculation kernel: citations, source trace, MISSING
  store/             the .taxora client file (SQLite, append-only history, drafts,
                     backups, AES-256-GCM encryption by default)
  returns.py         return workflow, filing history, amended/superseded/short-year
  rollover.py        year-to-year copy, carryforward continuity
  integrations/aera.py  Aera v1 export validation, idempotent import, tax-only adjustments
tools/pin_upstreams.py  acquire and pin upstream candidates, screen licenses
```

## Principles enforced in code
- **No unsupported filing**: every (year, jurisdiction, form) is UNSUPPORTED until a coverage
  entry with evidence says otherwise; preview needs CALCULATES, paper needs VALIDATED, e-file
  needs EFILE_APPROVED (assurance testing passed).
- **Never invent values**: missing inputs propagate as `MISSING` with a diagnostic; there is no
  default-to-zero.
- **Traceability**: every input carries a `Source` (document page/box, import, preparer, prior
  year); every formula carries a citation and formula version; `Evaluation.trace()` explains a
  value back to its sources.
- **Overrides are documented**: written reason + preparer, and for error diagnostics a different
  reviewer; critical diagnostics cannot be overridden.
- **Books stay books**: only approved AJEs post; tax-only adjustments are kept separately.
- **One file per client**: all years in one `.taxora` file; history is append-only and hash
  chained; crash recovery via drafts; verified external backups; encryption on by default.

## Not started (needs decisions or blocked)
- Engine selection and any tax rules (blocked on the upstream gate).
- UI (AGENTS.md requires the UI UX Pro Max skill and a generated design system first).
- OCR/LLM extraction, OpenClaw MCP tools, e-file schemas and transmission.
