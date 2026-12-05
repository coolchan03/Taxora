# Item 15.3 — Attachments in IRS assembly order

Status: BLOCKED / UNVERIFIED. Stopped before building `taxora/attachment_order.py`. No code, no tests written.

## Why stopped

The task rule: attachment sequence numbers must come from printed IRS instructions or forms; if not readable, mark unverified and stop.

Attempt (2025 forms, irs.gov/pub/irs-pdf/):
- `i1040gi.pdf` (2025 general instructions), `f1040s1.pdf`, `f1040s2.pdf`, `f1040s3.pdf`, `f1040sa.pdf`, `f1040sb.pdf`, `f1040sc.pdf`, `f1040sd.pdf`, `f1040se.pdf`, `f1040sse.pdf`, `f8949.pdf`, `f8995a.pdf`, `f6251.pdf`, `f8960.pdf`.
- All returned raw PDF binary (no extractable page text). No "Attachment Sequence No." value and no printed assembly-order statement could be read from any of them.
- A web search also returned no sequence numbers.
- Model summaries of the PDFs mentioned values such as Schedule E = 13 and Form 8949 = 12. These are not confirmed by page text and are NOT used.
- PDF metadata labels some forms as tax year 2026 and others as 2025, so the year on each form also needs checking.

## Values

| Form | Attachment Sequence No. | Assembly order | Status |
|---|---|---|---|
| Schedules 1, 2, 3, A, B, C, D, E, SE | unverified | unverified | not readable |
| Forms 8949, 8995-A, 6251, 8960 | unverified | unverified | not readable |

## To unblock

Need one of:
- Text extraction (or rendered images) of page 1 of each form above, and of the Form 1040 instructions section on attachment order (2025 edition). Re-fetching with WebFetch returns binary again.
- Or a user-supplied printed copy of the 2025 Form 1040 instructions and forms.

Once the values are read from printed text, the next steps are: write failing tests in `tests/test_attachment_order.py` (order of Schedules 1, 2, 3, A, B, C, D, E, SE, Forms 8949, 8995-A, 6251, 8960; unknown ids refused), then implement `taxora/attachment_order.py`.

## Not changed

- `COMPLETION_CHECKLIST.md` and `PROGRESS.md` left untouched (per task rules).
- No git add/commit/stash performed.
