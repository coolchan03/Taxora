# Taxora Foundation Implementation Plan

> Execute directly under the user's master assignment, using isolated branches and independent agents for references, upstream evaluation and client storage.

**Goal:** Reproducible engine baselines plus a working professional client and calculation foundation.
**Architecture:** Original Python Decimal declarative graph, immutable tax-year packages, SQLite .taxora client files, compact native Windows preparation UI. Candidate engines remain independent comparison references.
**Tech stack:** Python 3.13+, Decimal, sqlite3, unittest, Tk/ttk.
**Spec:** MASTER_PLAN.md, INTEGRATION_SPEC.md and the user's master assignment.

## Constraints and review focus
All project work on P:. Synthetic data only. Tax years >=2010. No unsupported return can be marked complete or filed. No upstream code adoption before license clearance. UI UX Pro Max design system before UI code. Backward transfers cannot import future amounts, basis, elections or carryforwards. Missing amounts remain missing. Concurrent saves cannot lose edits. Nonfinite/float amounts and invalid years fail validation. Source IDs and exact balance checks govern Aera imports. Real taxpayer storage and filing remain blocked pending security and authorization gates.

## Tasks and acceptance
- [ ] Initialize repository, verify private remote and recover the baseline; preserve existing files and isolate worktrees.
- [ ] Pin all19 upstream archives and preserve license/revision/hash evidence; build/test unchanged TelosTax, OpenTaxEngine and Filed OpenTax. Record real failures. Select one production runtime.
- [ ] Acquire available Excel1040 originals2010+ and official federal/state/local references; record year/applicability/checksum and coverage gaps. Binaries remain gitignored.
- [ ] taxora/storage.py + tests/test_storage.py: permanent client identity, versioned drafts, autosave transactions, optimistic concurrency, safe identity transfers and consistent backup. Red then green; reopen and competing connections tested.
- [ ] taxora/engine.py + taxora/rules.py + tests/test_engine.py: precise money, acyclic rule graph, package fingerprint, deterministic calculation, line/input/legal source trace and blocking diagnostics. Initial bounded package:2024 federal1120-H arithmetic. Test rounding,missing,negative,cycle,repeatability and unsupported forms.
- [ ] taxora/integration.py + tests/test_integration.py: validate Aera v1 envelope and balanced trial balance; preserve account/source IDs, detect duplicates, propose imports without silently posting to either product.
- [ ] Install project-local UI UX Pro Max, persist design system, then implement taxora/ui.py + taxora/__main__.py for real client creation/opening,year navigation,dense inputs,autosave,preview and diagnostics.
- [ ] Run full suite, launch interface, obtain independent review, resolve substantial findings, update PROGRESS.md and commit verified work.

## Milestone boundaries
This foundation does not represent full form coverage, filing authorization, encryption, OCR/AI, multistate returns or finished PDF packages. All such items retain explicit gates. Every completion claim needs files plus test evidence; an acquired PDF is not an implemented return. Each agent records commands, versions, changed files and blockers. Taxora's runtime is original code; upstream comparison does not confer tax-rule coverage.
