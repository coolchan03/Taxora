# Taxora architecture: single authoritative engine

## Decision
One Taxora-owned calculation engine decides every tax result. There is no second engine and no upstream engine in the calculation path.

- Engine: `taxora/engine.py` (declarative rule interpreter, no dynamic code evaluation).
- Money: `taxora/money.py` (exact Decimal, explicit cent rounding, no binary floats).
- Rule packages: immutable, versioned per year, jurisdiction and form (`taxora/rules.py`, `taxora/model.py`), each source pinned by SHA-256 in its metadata.
- Coverage: `taxora/coverage.py` and `registry/` decide which year/form pairs may be calculated. Unsupported years and forms are refused, never silently routed to another year.

Candidate upstream projects were evaluated and are not merged. They remain independent references. See `docs/upstream-evaluation.md` and `UPSTREAM_MANIFEST.json`. Full rationale: `docs/architecture.md` (Decision section).

## Consequences
- Missing or invalid inputs suppress dependent results. A missing amount is never zero.
- Every calculated line keeps its input references and legal source IDs.
- The rule graph is validated (unknown dependency, cycle, duplicate identifiers) before any calculation. Tests: `tests/test_engine.py`.
- Any change to rule logic changes the package fingerprint.
