# Item 4.9 — Printable Form 1040 with captions and attachments list

Status: print-model module built and tested with synthetic values. Not built: the official
government-form rendering, line-level computation from workpapers, and validation of
conditional attachments.

## Built
- `taxora/form1040_print.py`: ordered (line, printed caption, amount) rows; attachments list in
  printed sequence order; `render()` text output with a DRAFT banner unless `fileable=True`.
- `tests/test_form1040_print.py`: 16 tests, all passing
  (`python -B -m unittest discover -s tests -p "test_form1040_print.py"`).

## Sources (downloaded to scratch, read with pdftotext; nothing committed)
- Form 1040 2025: `https://www.irs.gov/pub/irs-prior/f1040--2025.pdf`,
  sha256 `3d31c226df0d189ced80e039d01cf0f8820c1019681a0f0ca6264de277b7e982`.
  Note: the current-form URL `irs.gov/pub/irs-pdf/f1040.pdf` is the 2026 form; it was not used.
- Attachments (2025 prior-year PDFs, title and Sequence No. read from page 1):
  Schedule 1 (01), 1-A (1A), 2 (02), 3 (03), A (07), B (08), C (09), D (12), E (13), SE (17),
  8812 (47, file `f1040s8--2025.pdf`), Form 8949 (12A), 6251 (32), 8960 (72), 8995 (55),
  8995-A (55A). Downloaded to `scratchpad\attach`.

## Choices to review
- Captions are the printed text with dot leaders removed. Two captions are composed:
  25a–25c carry the "Federal income tax withheld from:" lead-in from line 25, and checkbox
  captions keep their printed text (16, 28). Confirm this is acceptable for the printed copy.
- Line 27b is printed as "Clergy filing Schedule SE (see instructions)" and is kept as printed.
- Attachment titles for Form 8995 and 8995-A are joined with " - " (8995's title is printed on
  two lines: "Qualified Business Income Deduction" / "Simplified Computation").
- Attachments are derived from line values only where the printed caption names the schedule
  (lines 8/10 Schedule 1; 13b Schedule 1-A; 17/23 Schedule 2; 20/31 Schedule 3; 19/28 Schedule 8812).
  Schedules A, B, C, D, E, SE and Forms 8949, 8960, 6251, 8995, 8995-A are caller-named (`extra`)
  because their trigger is a conditional rule not modeled here.
- Only supplied lines print. A None value is refused (MissingAmountError), not printed as zero.

## Not verified
- Not checked against an official filing copy or against the other workpaper outputs in this repo;
  no computed 1040 line source is wired to this module yet.
