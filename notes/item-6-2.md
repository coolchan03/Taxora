# Item 6.2: Form 1120-S income, deductions and tax chain (2025)

Status: PARTIAL (built and tested for page 1 as listed below; not DONE).

## Built
- `taxora/form1120s_chain.py` (`compute`): page 1 lines 1c, 3, 6, 21, 22, 23c, 24z, 25, 26, 27.
  Inputs for lines 1a, 1b, 2, 4, 5, 7-20, 23a, 23b, 24a-24d are required; blanks are refused.
- `tests/test_form1120s_chain.py`: 19 tests, synthetic values only, all passing
  (`python -B -m unittest discover -s tests -p "test_form1120s_chain.py"`).

## Source
- Printed 2025 Form 1120-S page 1, read with `pdftotext -layout -f 1 -l 1`.
  File: `P:\AI Projects\Federal_Tax_Library\Excluded_Secondary_and_Return_Materials\02_Forms\2025_Entities\f1120s--2025.pdf`.
  The `irs-prior/` folder named in the task does not exist in this worktree, so this copy was used.
  SHA-256 not recorded (the hash command hung in this session); add it before marking DONE.
- Captions and line numbers in the module docstring were checked against the printed text.

## Refused (not built)
- Line 23a excess net passive income or LIFO recapture tax, and line 23b built-in gains tax
  (Schedule D). Any nonzero input raises `ValueError`. Line 23c is therefore always 0.
- Schedule K, L, M-1, M-2, K-1 and printing (items 6.3, 6.4) are not part of this module.

## Not verified
- Line 24 credit amounts (24c fuel, 24d Form 3800) and line 25 penalty are taken as supplied inputs;
  they are not computed here. Form 4136, Form 3800 and Form 2220 are not built.
- Lines 28a-28e (credit/refund routing) are not computed.
- Ordinary business income is not tied to Schedule K or M-1 (6.3).

## Related
- Form 1120 chain is separate: `taxora/form1120_chain.py` (C corporations). Nothing shared.
