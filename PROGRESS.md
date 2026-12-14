# Progress

## 2026-12-14 — core foundations (branch `claude/taxora-progress-h51t5h`, draft PR #1)
Verified: `python -m pytest` → 86 passed (Python 3.13, Linux). CI runs the same on 3.11 and 3.13.
All tests use synthetic data. No tax rules exist yet, so no return can be computed or filed.

Done, with tests:
- Exact `Money` (Decimal, floats rejected, explicit rounding).
- Tax years 2010+ only; immutable, hash-pinned year packages.
- Permanent ULID client IDs, unique editable client codes with history, SSN/ITIN/EIN checks and masking.
- Diagnostics: critical blockers (never overridable); errors need a documented, separately reviewed override.
- Coverage registry per year/jurisdiction/form with evidence; preview/paper/e-file gate.
- Calculation graph kernel: cited, versioned formulas; sourced inputs; deterministic order;
  incremental recompute; MISSING propagation; documented overrides; source trace; fingerprint.
- `.taxora` file: one SQLite file per client, transactional saves, append-only hash-chained history,
  optimistic concurrency, autosave drafts with crash recovery, verified external backups,
  AES-256-GCM encryption by default (key provider or optional scrypt password, password change).
- Aera v1 export validation and idempotent import; only approved AJEs post; tax-only adjustments
  never change books. Schema in `docs/AERA_TAXORA_V1.md`.
- Return workflow: draft → prepared → review (different person) → approved for filing (re-checks
  diagnostics and coverage) → filed (needs recorded taxpayer authorization evidence) → accepted/rejected;
  full event history; amended/superseding returns link to what they replace; short-year periods.
- Year-to-year copy: roll forward (ending → beginning balances, sourced; unknown stays missing with an
  error), copy backward for reconstruction (no amounts copied), carryforward continuity checks.
- `tools/pin_upstreams.py` to acquire/pin upstream candidates and screen licenses.

## Open gates
1. **Upstream gate (not started)**: run `tools/pin_upstreams.py`, confirm licenses, build each
   candidate unchanged and run its tests (docs/UPSTREAM_AUDIT.md). Not possible from the cloud
   session that built the foundations, which could reach only this repository.
2. Taxora is FOSS and not sold (owner, 2026-12-14). Still to choose: which FOSS license (LICENSE file);
   that decides which upstream licenses can be combined (docs/UPSTREAM_AUDIT.md).
3. UI work waits on the UI UX Pro Max skill and a generated design system (AGENTS.md).
