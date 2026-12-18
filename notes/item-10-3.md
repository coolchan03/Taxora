# Item 10.3 — NOL carryforward by year: Form 172 source check

Status: BLOCKED. No readable 2025 Form 172 or 2025 Form 172 instructions were found at the URLs checked. No carryover text was extracted; no code was built.

Check run: 2026-12-04, single pass, curl with a browser User-Agent.

| URL | HTTP / Content-Type | Bytes | sha256 | Result |
|---|---|---|---|---|
| https://www.irs.gov/pub/irs-prior/f172--2025.pdf | 200, text/html (Last-Modified 2026-12-04) | 85687 | 77767b9c6a3994083e60acda201b0b6e6011ed313e8e295ad850b8c28f685b08 | HTML page titled "404 \| Internal Revenue Service" — not a PDF |
| https://www.irs.gov/pub/irs-prior/i172--2025.pdf | 200, text/html (Last-Modified 2026-12-04) | 85687 | (same as above, identical bytes) | HTML 404 page — not a PDF |
| https://www.irs.gov/pub/irs-pdf/f172.pdf | 200, application/pdf (Last-Modified 2025-01-17) | 116608 | 5e11c7acd788ce5681cd921a4bc75b5368b4e2385f79eaf62f7be278db13e749 | Readable PDF, but revision is **Form 172 (12-2024)**, not 2025 |

Header bytes of the PDF: `%PDF-1.7`.

## Findings

- The 2025 prior-year URLs return the IRS 404 page (identical body for both, so neither exists at those paths).
- The current-revision URL serves Form 172 (Rev. 12-2024). It is not a 2025 revision. Its Part II (NOL Carryover) text was readable via pdftotext, e.g. line 10: "NOL carryover to the subsequent year. Subtract line 9 from line 1…", and the line 9 / line 15 limitation text. Do not treat it as the 2025 carryover rules without confirming against the 2025 revision.
- The 2025 Form 172 instructions (i172) were not found at any URL checked.

## Next step to unblock

Obtain the 2025 Form 172 and its instructions from another source (e.g. a verified IRS forms page listing prior-year revisions, or a copy supplied by the user). Record the sha256 and revision, then extract Part II carryover text.
