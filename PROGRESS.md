# Progress

## 2026-12-14 — core foundations (branch `claude/taxora-progress-h51t5h`, draft PR #1)
Verified: `python -m pytest` → 151 passed (Python 3.13, Linux). CI runs the same on 3.11 and 3.13.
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
- Trial balance → tax line mapping by split, account or prefix; book-to-tax reconciliation with
  permanent and temporary differences.
- Documents: content-addressed storage in the `.taxora` file, duplicate checks, extraction evidence
  checks (value must appear on the cited page; taxpayer, year, confidence), field-by-field review,
  and posting only reviewed fields as sourced graph inputs.
- Optional extraction pipeline: OCR engine and local-only Ollama client behind interfaces, strict
  output parsing, manual entry when AI is not configured. No engine is bundled yet.
- Ownership by effective date: per-day and segment allocation in whole cents, K-1 packages with
  fingerprints, linked-return inputs and K-1 total/staleness checks.
- Engagement letters (draft → sent → signed with evidence) and organizers built from last year.
- Deliverables: filing, client, preparer and recipient packages with attachment ordering.
- Notices, extensions, estimated payments and source-backed due dates with deadline diagnostics.
- Permission-scoped agent tools (OpenClaw/MCP core): grants per client and scope, human approval
  bound to the exact arguments for filing and adjustments, one-time execution, audit log.
- Separate book and tax depreciation: declining balance with SL switch, half-year, mid-quarter and
  mid-month conventions, disposals; reproduces Pub. 946 table percentages in tests. Methods,
  periods, Section 179 and special allowance are cited inputs, never decided by the code.
- State apportionment mechanics from cited formulas; supporting statements that tie to their line.
- Vehicle mileage evidence, business use, standard vs actual expenses; next-year projections
  tagged as planning only; balance sheet and capital roll-forward checks.

## Open gates
1. **Upstream gate (not started)**: run `tools/pin_upstreams.py`, confirm licenses, build each
   candidate unchanged and run its tests (docs/UPSTREAM_AUDIT.md). Not possible from the cloud
   session that built the foundations, which could reach only this repository.
2. Taxora is FOSS and not sold (owner, 2026-12-14). License: GPL-3.0-or-later (`LICENSE`), chosen
   because it can combine the widest range of upstream licenses (docs/UPSTREAM_AUDIT.md).
3. UI work waits on the UI UX Pro Max skill and a generated design system (AGENTS.md).
