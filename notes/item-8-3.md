# Item 8.3 - Forms 706 and 709 (estate and gift): BLOCKED, UNVERIFIED

Status: stopped before writing taxora/gift_709.py. No code, no tests, no checklist edits.

## Why stopped
The task requires every line to be pinned to the printed 2025 Form 709 text (irs-prior source). If that text is unreadable, mark unverified and stop.

- Source: https://www.irs.gov/pub/irs-prior/f709--2025.pdf (registry/reference_sources.json, sha256 e84d666f..., 770209 bytes).
- A web-fetch subagent received the raw PDF bytes (%PDF-1.7, compressed object streams) and could not extract any printed Part 1 / Schedule A label, line text, annual exclusion note, or revision year.
- The saved local copy (tool-results webfetch-1796422329796-a31a00.pdf) could not be read: the Read tool needs pdftoppm (poppler), and a Python PDF text extraction attempt (pypdf / PyMuPDF) hung past the shell timeout in this environment.
- No copy of f709--2025.pdf exists in the repo or third_party folder.

## Not verified (do not use)
- Part 1 gift listing line labels and totals.
- Annual exclusion amount for 2025 (the figure $19,000 was mentioned by the subagent from general knowledge, NOT from the printed form; do not code it until read from the PDF).
- Split-gift rules, GST, and Form 706 coverage - all out of scope regardless.

## To unblock
1. Install a PDF text tool (poppler `pdftotext`, or `pip install pypdf` in a working environment), then extract f709--2025.pdf and pin Part 1 lines and the annual exclusion line with page numbers.
2. Or paste the Part 1 / Schedule A page text into this folder and re-run item 8.3.

Once printed text is available: write failing tests (synthetic values, exact Decimal), implement taxora/gift_709.py refusing split gifts, GST and Form 706 computations, then run `python -B -m unittest discover -s tests -p "test_gift_709*.py"` and the full suite.
