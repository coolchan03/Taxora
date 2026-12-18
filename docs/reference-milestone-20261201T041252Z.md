## Verified acquisition milestone — 2026-12-01

This progress snapshot was captured from complete acquisition-ledger lines between **04:09:18 and 04:12:52 UTC on December 1, 2026**. It records completed original downloads separately from unattempted planned sources. Download workers continue independently.

| Collection | Planned source records | Successful downloads | Failed | Not yet attempted |
|---|---:|---:|---:|---:|
| Excel1040 original author links | 23 | 22 | 1 | 0 |
| Selected IRS prior-year documents | 3,369 | 108 | 0 | 3,261 |
| Selected state/local business references | 821 | 68 | 0 | 753 |

All captured ledgers had zero invalid complete lines and zero incomplete trailing bytes. These counts concern acquisition records, not implemented tax calculations, validated filing packages, or nationwide form coverage.

### Excel1040

All main tax years **2010–2025** are represented. The 22 successful files have 22 distinct paths and content hashes, totaling **44,994,112 bytes**. The set contains 17 main-workbook records (including two distinct 2023 revisions), three Lite workbooks for 2011–2013, the separate 2010 schedules workbook, and a separately classified 2026 forecast.

Every successful original filename contains a year matching its author-provided label. In particular, the two links labeled 2023 deliver **23_1040.xlsx** and **23_1040 (Rev. 0).xlsx**, with distinct SHA-256 values. No pre-2010 reference year appears in the captured records. Filename/year agreement is a metadata check; it does not establish calculation correctness.

The **2014 Lite** author link redirects an anonymous request to Google sign-in and returns HTML instead of a workbook. No protected download, authentication, access bypass, or author contact was attempted. The 2014 main workbook is already acquired. The failed optional Lite variant remains explicitly recorded rather than being counted as a successful workbook.

Original source: https://sites.google.com/view/incometaxspreadsheet/home/download

### Federal and state/local progress

The 108 completed IRS documents occupy **64,182,284 bytes** and currently record revision years 2022–2026. The larger discovery plan includes 2010 onward, but those planned years must not be presented as fully downloaded coverage. Revision year is kept distinct from tax-year applicability where uncertain.

The 68 completed state/local documents occupy **26,902,511 bytes**: **61 Louisiana** and **7 Mississippi** records at this snapshot. Texas, NYC, and Philadelphia sources are in the running selected acquisition plan; this snapshot does not establish their completed acquisition.

The authority registry contains all **50 states plus DC**, with taxation links discovered for all **51 jurisdictions** from the official IRS directory. Agency endpoint availability, complete state/local form collection, and implemented tax-rule support are separate and remain unverified.

### Exact 2024 Form 1120-H source bindings

Both official sources were independently fetched again on December 1, 2026 at 04:08:57 UTC, checked for a PDF signature and end-of-file marker, and hashed in memory. Their retained copies and existing canonical IRS copies were subsequently rehashed and matched.

| Source | Bytes | SHA-256 |
|---|---:|---|
| https://www.irs.gov/pub/irs-prior/f1120h--2024.pdf | 85,764 | 9d78b08c745e6f50c4797a77add349d8cb56af5e478e34022ff38d763da9c3ea |
| https://www.irs.gov/pub/irs-prior/i1120h--2024.pdf | 176,621 | 724848a5d49161c4d324b8f88df1b1900e6cdc54bc86dc17bf0956a704eb9850 |

### Storage and permission boundaries

Raw workbooks, PDFs, source snapshots, private acquisition ledgers, and intermediate artifacts stay under the P: reference and artifact directories, outside published Git. Tracked deliverables contain acquisition workflow code, public provenance metadata, an authority-source registry, and coverage documentation.

No workbook formulas or macros were evaluated. Free download availability is not treated as a grant of derivative or redistribution rights; Excel1040 permissions remain unresolved for those uses. This reference milestone does not establish e-file authorization or filing readiness.
