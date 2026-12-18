# Item 4.8 — Form 8812 / 8863 source check

Status: **still UNVERIFIED.** No readable 2025 Form 8812 was obtained, so no child tax credit lines were extracted and no code was built.

Check run: 2026-12-04, one pass, three URLs. Hashes are SHA-256 of the response body as downloaded (curl -L, browser-like User-Agent).

| # | URL | HTTP / Content-Type / Bytes | Head bytes (hex, first 16) | SHA-256 | Form revision |
|---|-----|-----------------------------|----------------------------|---------|---------------|
| 1 | https://www.irs.gov/pub/irs-prior/f8812--2025.pdf | 404 / text/html / 85689 | `3c 21 44 4f 43 54 59 50 45 20 68 74 6d 6c 3e 0a` (`<!DOCTYPE html>.`) | `7f46db37f6590e7c98f9c1fb65c2b1aae74036bba2ddaa6187e2fe218e5c52a9` | None (not a PDF; IRS 404 page) |
| 2 | https://www.irs.gov/pub/irs-prior/i8812--2025.pdf | 404 / text/html / 85689 | `3c 21 44 4f 43 54 59 50 45 20 68 74 6d 6c 3e 0a` (`<!DOCTYPE html>.`) | `a043721127697b84ff999e49fbc0e7bceea75e631aeedc38fdb4a257bc644881` | None (not a PDF; IRS 404 page) |
| 3 | https://www.irs.gov/pub/irs-pdf/f8812.pdf | 200 / application/pdf / 115238 | `25 50 44 46 2d 31 2e 37 0d 25 e2 e3 cf d3 0d 0a` (`%PDF-1.7.%...`) | `b455b07017ace21619cf87252a919210a7edfd0f8c3261eaf09369551cb0df75` | **Form 8812 (2011)**, OMB 1545-0074, Attachment Sequence No. 47, Cat. No. 10644E |

## Findings

- URLs 1 and 2 (`irs-prior` 2025 files) return the same 404 HTML page. Both are the IRS error page, not a form.
- URL 3 is a readable PDF, but it is the **2011 revision** (it says "Form 8812 (2011)" and "income received in 2011"). It is not 2025 and must not be used for 2025 child tax credit rules.
- Because no readable 2025 PDF exists in these three sources, the child tax credit lines (Part I/II/III, lines 1–13) are **not** extracted for 2025. Do not treat the 2011 lines as the source of truth.

## Next step to close 4.8

- Obtain the 2025 Form 8812 and its instructions from a source that serves the current-year revision (for example the IRS forms index page https://www.irs.gov/forms-pubs/about-form-8812, or the 2025 Form 1040 instructions), then re-run the hash and extract the lines.
- Form 8863 was not checked in this pass.

Scratch copies of the downloads: `/tmp/tmp.fVNlsHoQgB/dl1.bin`, `dl2.bin`, `dl3.bin` (session scratch, may be cleared).
