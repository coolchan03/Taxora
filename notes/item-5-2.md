# Item 5.2 — Form 1065 ordinary income and deductions chain

Status: built, 17 tests passing (`python -B -m unittest discover -s tests -p "test_form1065_chain.py"`).

## Files
- taxora/form1065_chain.py — `compute(...)` returns lines 1c, 2–8, 9–23 (16c for line 16) as exact Decimal.
- tests/test_form1065_chain.py — synthetic values only.

## Source
- references/federal/irs/2025/f1065--2025.pdf (page 1), extracted with `pdftotext -f 1 -l 1 -layout`.
  Line captions in the module docstring were copied from that printed page.
- Note: the checklist names `irs-prior/f1065--2025.pdf`; that folder does not exist here. The copy used is the one under references/federal/irs/2025/.
- Read tool could not render the PDF (no pdftoppm); text extraction was used instead.

## Refusals (no guessing)
- Line 10 guaranteed payments: refused when nonzero.
- Line 20 energy efficient deduction (Form 7205): refused when nonzero.
- K-2/K-3 required flag: refused.
- Blank or missing required line: refused. No defaults.
- Negative values on non-loss lines; 1b > 1a; 16b > 16a: refused.

## Not built / open
- Form 1125-A (lines 2 and 16b) taken as a typed input, not computed.
- Lines 24–32 (tax and payment) not in scope.
- Schedule K, K-1 links, and line 4/5/6/7 source statements are inputs only.
- Line 16c depreciation not linked to Form 4562 yet.
- Not verified by a second reader; line captions match the printed PDF text.

## Not touched
- COMPLETION_CHECKLIST.md, PROGRESS.md, git index, partner allocation files (item 5.1).
