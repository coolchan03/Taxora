# Item 8.4 — Form 1040-NR income lines 1-8, line 9 ECI split, 10, 11a, 11b

Status: increment built and tested. Not committed. COMPLETION_CHECKLIST.md and PROGRESS.md left untouched per task rules.

## Built

- `taxora/form1040nr_chain.py`: `compute_income(...)`.
  - Line 1z = 1a through 1h (1i, 1j reserved; 1k treaty-exempt, not in 1z).
  - Line 9 = 1z + effectively connected portions of 2b, 3b, 4b, 5b, 7a, 8.
  - `eci_split` must give an explicit ECI portion for each of those six items. Each portion must lie between 0 and the item amount (sign-bounded for losses). The remainder is returned as `non_effectively_connected` and is not in line 9.
  - Line 10 adjustments; 11a = 9 - 10; 11b = 11a.
  - Exact Decimal money through `taxora.money`.
- `tests/test_form1040nr_chain.py`: 13 synthetic-value tests.

## Pinned source

- `P:\AI Projects\Taxora\references\federal\irs\2025\f1040nr--2025.pdf`
- sha256 `aa1c0523595ad630e097e41d42a35cbc7fa04685633a842d9ff4a7aa7b478c7a` (matches `registry/reference_sources.json`, 177160 bytes).
- Text read with pypdf from pages 1-2. The line wording used in the code was taken from that extracted text. Page rendering was not available (pdftoppm not installed), so the text was not checked visually.

## Verification

- `python -B -m unittest discover -s tests -p "test_form1040nr_chain.py"`: 13 tests, OK (run after the module was written; the red run before implementation failed on the missing module as expected).

## Refused

- Line 1k treaty-exempt income: any nonzero amount raises. No treaty claims are modeled.
- Line 6 (reserved): any nonzero amount raises.
- Withholding inputs: not accepted as arguments at all (TypeError). No withholding detail is computed.
- Missing inputs, missing ECI portions, and out-of-range ECI portions raise ValueError. Nothing is defaulted to zero.

## Remaining gaps (not done)

- Lines 12 onward (itemized or standard deduction, QBI, taxable income, tax, Schedule 2/3 links) are not built.
- Line 2a, 3a, and 4c/5c checkbox details are accepted or ignored, not computed (3a is accepted but not summed, as the printed form does not add it to line 9).
- Wage treatment: all line 1 wages are assumed effectively connected per the printed line 1 heading. Withholding and Form 1042-S mechanics are out of scope.
- Schedule OI / Schedule NEC linkage for non-ECI income is not built; the non-ECI remainder is only reported.
- Not verified against the 2025 Form 1040-NR instructions text (i1040nr--2025.pdf); only the form's printed line text was checked.
- The test file changed on disk during this session after first write; the current content was re-read and the 13 tests run against it.
