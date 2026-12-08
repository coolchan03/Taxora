# Tax reference acquisition coverage

Snapshot: 2026-12-01T04:29:32.055573+00:00

These are original reference artifacts. Acquisition does not establish tax-rule correctness, form applicability, or filing approval.

## Acquisition counts

| Collection | Planned | Download records | Unique files | Failed | Pending |
|---|---:|---:|---:|---:|---:|
| excel1040 | 23 | 22 | 22 | 1 | 0 |
| irs | 3369 | 155 | 155 | 0 | 3214 |
| state-local | 821 | 114 | 114 | 0 | 707 |

Counts are a timestamped snapshot. Pending or undiscovered items remain outstanding. Successful artifacts passed binary-signature/MIME checks and their exact bytes were hashed.

## Excel1040

Original author source: https://sites.google.com/view/incometaxspreadsheet/home/download . Years before 2010 are excluded. The page supplies main workbooks, 2011-2014 Lite variants, separate 2010 schedules, an extra link labeled 2023, and a separate 2026 forecast.
Every recorded workbook file was rehashed for this snapshot. No spreadsheet application, macros, formula evaluation, protection bypass, or formula extraction was used. Originals remain outside Git; derivative and redistribution permission is unresolved.
Downloaded main-workbook years: 2010-2025. Main years without a confirmed source record: []. Year-label/filename conflicts requiring review: 0.

## Core federal catalog coverage

Source: https://www.irs.gov/prior-year-forms-and-instructions . Exact PDF URLs come from the official catalog, excluding the draft-form archive. This table records catalog revision years. A missing annual record may require applicability review rather than a separate annual publication.

| Product | Form revision years recorded | Instruction revision years recorded |
|---|---|---|
| 1040 | 2020-2025 | 2020-2025 |
| 1040NR | 2020-2025 | 2020-2025 |
| 1065 | 2020-2025 | 2020-2025 |
| 1120S | 2020-2025 | 2021-2025 |
| 1120 | 2020-2025 | 2020-2025 |
| 1120H | 2020-2025 | 2020-2025 |
| 1041 | 2020-2025 | 2020-2025 |
| 990 | 2021-2025 | 2021-2025 |
| 990EZ | 2021-2025 | 2021-2025 |
| 990PF | 2021-2025 | 2021-2025 |
| 990T | 2021-2025 | 2021-2025 |
| 706 | 2025 | 2021-2026 |
| 709 | 2020-2025 | 2021-2025 |

Machine-readable missing-record lists and exact URLs/hashes are in registry/reference_sources.json. Form 706 and other revision-based products require applicability review. No row constitutes implemented return support.

## State and local collection

| Jurisdiction | Download records | Reference years | Tax year unassigned |
|---|---:|---|---:|
| US-LA | 61 | 2010, 2019-2026 | 5 |
| US-MS | 53 | 2022-2025 | 1 |

The selected collection prioritizes Texas franchise archives, Mississippi 83/84 business forms, Louisiana corporation/partnership references, NYC UBT archives, and Philadelphia BIRT/NPT examples. It is not a nationwide form collection.
Texas report year is not assumed to equal income year. Louisiana preserves applicability periods and source context. Its 2025 CIT-620 also identifies 2026 short-period S corporation information returns. A published URL reused across several years has unresolved tax-year applicability.
The 50-state/DC registry derives links from https://www.irs.gov/businesses/small-businesses-self-employed/state-government-websites . Individual tax-agency endpoint availability is not independently certified.
Agency registry: 51 jurisdiction rows; 51 with taxation links discovered. Missing links: [].

## Reproduce and resume

Use Python 3.11+ on Windows. Output is restricted to D:. The default corpus is D:\AI Projects\Taxora\references. Resume verifies completed artifact checksums; different content at an existing filename receives a hash suffix.

```text
python -B scripts/acquire_references.py excel
python -B scripts/acquire_references.py irs
python -B scripts/build_agency_registry.py
python -B scripts/acquire_state_local.py
python -B scripts/audit_references.py
```

Raw binaries, source snapshots, append-only ledgers, and audit snapshots remain outside Git. Tracked files contain workflow code, public metadata, and coverage reports. Never stage the references directory.

## Verification

All four workflow scripts passed Python syntax parsing. 56 stored artifacts were rehashed: every recorded workbook plus representative oldest/latest official documents. All checked bytes and SHA-256 values match their ledgers. The bootstrap separately validated the frozen author index as 23 labeled 2010+ records with one 2026 forecast.
Nationwide coverage, tax-rule accuracy, complete year packages, e-file authorization, and filing readiness remain unverified. Failures and pending counts are explicit.
