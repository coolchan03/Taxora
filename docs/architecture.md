# Taxora architecture and adoption decision

## Decision
Use an original Python calculation runtime with exact decimal inputs and a declarative dependency graph. Each jurisdiction/return/year is an immutable, separately versioned rule package. The initial native Windows client uses Tk/ttk; the core and persistence APIs remain independent of widgets so a later web service can use the same calculation packages.

This is the lead developer's implementation decision under the user's instruction to proceed. Evaluated alternatives were adopting one consumer individual-return engine wholesale, combining engines by form, and an original common runtime with independent comparison engines. The first two leave business-year coverage, numeric semantics and license boundaries unresolved. Candidate archives remain independent research/test references. No candidate code is copied into the production runtime.

The binding requirements are MASTER_PLAN.md and the current master assignment. Original code remains private; a public distribution license is a separate release decision. Actual upstream license findings and baseline results live in docs/upstream-evaluation.md and UPSTREAM_MANIFEST.json. A permissive label alone is not proof of calculation correctness.

## Deterministic calculation boundary
Input money is a finite decimal string with at most two fractional digits. Integers are accepted as exact values; binary floats, booleans, exponent notation and nonfinite values are rejected. Calculations use an explicit local Decimal context and cent rounding. No live network, clock, random data, LLM or upstream engine participates in a calculation.

A package names its year, jurisdiction, form, version, inputs, rule operations, dependencies and official sources. Package fingerprints cover the canonical declarative definition. Rule evaluation validates identifiers, source years, allowed operations and an acyclic graph before calculation. Missing or invalid inputs suppress dependent results rather than supplying zero. Every calculated line retains transitive input references and legal source IDs.

The first package implements the arithmetic portion of the 2024 federal 1120-H: income and deduction subtotals, specific deduction, income tax, entered credits/recapture, payments and balance. It uses cents consistently, as the instructions permit. It does not establish section 528 qualification or full deductible/credit limitations. Nonzero schedule-dependent inputs activate attachment blockers. Complete return status and filing remain blocked.

Sources:
- https://www.irs.gov/pub/irs-prior/f1120h--2024.pdf
- https://www.irs.gov/pub/irs-prior/i1120h--2024.pdf

The source registry must retain checksums of downloaded originals, revision/applicability years, retrieval metadata and section/line locators. A future correction creates a new immutable package version and a recalculation comparison; it must not silently alter an archived return. Rules before 2010 are prohibited.

## Coverage and diagnostics
registry/coverage.json enumerates registered federal forms, schedules, worksheets and state/DC coverage targets for 2010 onward. State/local family entries are targets, not assertions that every jurisdiction levies each tax. Unknown combinations always resolve to unsupported. The reference-download inventory and calculation-coverage registry serve different purposes: acquiring a form does not implement it.

An implemented arithmetic line is not a completed return. Release gates separately cover required inputs, qualification, limitations, attached forms, printed government output, supporting statements, year/jurisdiction support and electronic filing authorization. Critical diagnostics are not overridden by AI or an ordinary user action. Tax research conclusions remain reviewable source-backed workpapers.

## Client container
A permanent UUID and immutable client number identify one client/entity across all years. The native application's v1 .taxora file contains a versioned SQLite schema, client metadata, annual draft snapshots and revision history. The opt-in v2 provider adds independently indexed return instances and versions under the same permanent identity. Transactions and optimistic revision checks prevent lost updates. Backups use SQLite's consistent backup operation and must reopen successfully. Temporary rollback journals are recovery mechanisms; single-file-at-rest does not justify disabling them.

The first backend accepts synthetic data only. It has no pretend password or encryption feature. Professional real-data release requires a reviewed encryption provider, access controls, key recovery, encrypted backups and sensitive temporary-file handling. Optional app/client password policy will be implemented independently of tax rules. SQLCipher or another reviewed page-encryption provider can fit this boundary; encrypted archive/export alone is not equivalent to protected active database pages.

Cross-year transfer is a proposal/fill operation for explicitly allowlisted identification and contact fields. Existing target values are preserved. Financial inputs, losses, basis, elections, assets, dependent claims and future-year amounts never move automatically into prior years. Future forward carryforward rollovers require validated year-to-year schedules and provenance, not generic object copying.

## Preparation interface
One client/year context controls navigation, dense entry, live calculation results, source tracing, diagnostics and history. Client numbers/codes are visible and sortable. Keyboard access, persistent labels, visible focus and textual errors accompany restrained light/dark themes. UI UX Pro Max guidance is pinned and the selected design system is saved before interface implementation. Native Tk is not a listed stack in that skill; stack-agnostic desktop guidance applies, with desktop-specific exceptions documented.

Draft saving runs outside the UI thread, is coalesced, and retains edits after a conflict or failed write. A pending save must resolve before changing client/year or closing. The initial calculation preview is a preparation worksheet, not an authorized government PDF or a claim of complete filing coverage.

## Aera boundary
The shared v1 specification describes a proposed versioned export of adjusted balances, account/split provenance, payroll, assets, placed-in-service dates, book depreciation, vehicles, ownership and accounting basis. A Taxora import is validated and proposed for review. Exact balancing, source identities, content hashes and repeat detection validate proposals. A durable cross-import posting ledger remains a release gate; this foundation performs no posting. Tax depreciation is computed separately; book depreciation never becomes a tax deduction automatically.

The draft envelope must be confirmed against Aera's actual exporter before compatibility is claimed. Tax-only adjustments remain in Taxora. Exporting a financial adjusting entry requires human approval and a distinct idempotent roundtrip identifier. No runtime in this foundation changes Aera's books.

## Documents, AI and filing
Document originals and extraction proposals will retain page/box references, identity/year checks and duplicate hashes. OCR and Ollama may propose facts; deterministic validation and user review govern posting. Missing values remain missing. Prior-return reconstruction must distinguish a recovered value from a newly computed value.

OpenClaw MCP tools require explicit scopes and approval for sensitive writes, export, signing and filing. No filing transport is installed in this foundation. IRS/state/local developer/transmitter authorization, schemas, assurance tests, rejection handling and permitted tax-year windows are separate release gates. Historical print support remains a requirement even when e-filing is unavailable.

REA is evaluated as a research tool for authorized interoperability and synthetic behavioral observation only. No proprietary code, UI assets, client records or restricted filing credentials are imported. Its source, license and operational limits are recorded independently of the production runtime.

## Evidence contracts clarified by implementation review

The calculation result exposes `source_catalog` with each cited source's title, URL, year, locator, and SHA-256. The installed 2024 sources are bound to retained IRS originals; `registry/source_pins.json` records their provenance. Missing or malformed source pins create a critical evidence diagnostic.

`input_digest` hashes successfully normalized input values and their references. It is not a complete submission fingerprint: invalid or unsupported submitted values are not all included. Preserve the complete client draft/history snapshot or import `source_envelope` whenever original-submission identity matters.

Fractional rates use a distinct exact parser for values from 0 through 1 with at most 12 fractional digits. It does not quantize a rate to cents. A synthetic 3.5% test validates numeric behavior only; it does not add statutory coverage. The current tax operation's explicit rate bounds must be revisited separately for future operations requiring different multiplier semantics.

The graph validator currently covers identities, known dependencies, cycles, source years, and allowed operations. Complete operand-kind and required-parameter validation is a remaining gate before accepting external rule packages. The public calculation entry point selects only the installed reviewed package.

## Return-instance migration boundary

The native preparation interface continues to use v1 and one working annual draft. The separate opt-in ReturnStore implements schema v2 for synthetic data, with one permanent client and indexed return instances, immutable versions and separate heads. Each instance has its own logical revision counter; SQLite still serializes physical writers. Saves check the selected expected revision and append history plus head advancement in one transaction.

An explicit versioned identity envelope records catalog reference, jurisdiction, primary form, tax-year label, period dates/kind, filing kind and any related retained revision. Unknown values remain unresolved. The year label is immutable from instance creation; an unknown filing kind may become known, but a known kind cannot change within that instance. A confirmed envelope cannot change. Corrections create separate instances with immutable reasons and pinned creation provenance. An edit revision is not an amendment.

Native digests bind client, return, instance evidence, identity, payload, revision and timestamp. SQL guards reject mutation and replacement insertion of existing immutable keys. Opening the provider validates the complete retained history, relationships, contiguous revisions and heads. These unkeyed integrity hashes do not authenticate a malicious editor.

Migration reads a complete validated v1 snapshot in one read-only transaction and exclusively creates a separate v2 review candidate. Exact original JSON strings, hashes, timestamps, revisions and client metadata remain sealed in legacy tables; each annual slot maps to an unresolved return with its full history. Legacy hashes remain tagged payload-v1 rather than being relabeled as protecting new identity metadata. Native edits append a separately tagged version.

A fresh full-snapshot comparison detects source edits at the observation point. It does not lock the original indefinitely or switch the native application. Existing destinations are never overwritten. Automatic cutover and divergent-copy reconciliation remain unfinished.

Period eligibility and catalog membership require year-specific rule packages; storage syntax validation grants no tax coverage. Supporting schedules, government attachments and workpapers still need complete return-specific calculation/package integration. Cross-return atomic edits, stale dependent calculations and cross-client combined returns remain future work. The unchanged entity_type label does not implement dated ownership or tax-classification facts.

The target architecture is recorded in [the return-instance decision](decisions/return-instance-storage.md). The implemented boundary, API and evidence are in [the v2 decision](decisions/return-instance-storage-v2.md), [storage-v2.md](storage-v2.md) and [storage-v2-verification.md](storage-v2-verification.md).
