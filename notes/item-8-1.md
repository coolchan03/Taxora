# Item 8.1 — Form 1041 (estates and trusts), page 1 chain

Status: built and tested. Not committed. COMPLETION_CHECKLIST.md and PROGRESS.md not edited (per session rules).

## Sources (pinned, verified)
- Form: `P:\AI Projects\Taxora\references\federal\irs\2025\f1041--2025.pdf`, sha256 `95540fbd…8c10` (matches `registry/reference_sources.json`).
- Instructions: `…\2025\i1041--2025.pdf`, sha256 `46b04122…96ffbb` (matches registry).
- Text read with `pdftotext -layout`. Printed page 1 lines 1–23, page 2 Schedule B lines 1–15, Schedule G lines 1a–9.
- Tax Rate Schedule (2025) printed in the instructions under Schedule G line 1a. The form itself says "see instructions", so the table is taken from the instructions text.

## Built: `taxora/form1041_chain.py`
- `compute_page1(...)`: lines 9, 16, 17, 18, 19, 20, 21, 22, 23, 24. Every line input is required; zero must be entered.
- `schedule_b(...)`: lines 1, 6, 7, 11, 13, 14, 15 with all support lines required.
- `schedule_g_tax(...)`: line 1a = line 9 from the printed 2025 rate table (exact Decimal, cents, half-up).
- `exemption_for(entity_type)`: printed Line 21 amounts. Decedent's estate 600; simple trust (distribute currently) 300; qualified disability trust 5,100; other trust 100.

## Refusals (raise ValueError, never estimated)
- Any missing input.
- Line 18 without a Schedule B set, unless `no_distributions=True` is stated explicitly.
- Schedule B line 11 > line 8 (accumulation distribution, Schedule J). Refused.
- Schedule B line 1 must equal page 1 line 17.
- Entity types not built: ESBT, grantor, pooled income fund, other.
- Tax when capital gain (line 4) is nonzero (Schedule D Tax Worksheet not built).
- Tax when qualified dividends (line 2b(2)) are nonzero (Qualified Dividends Tax Worksheet not built).
- Other Schedule G Part I taxes (1b–8) when nonzero.
- Qualified dividends (2b) greater than ordinary dividends (2a).

## Rules applied
- Line 23 floor: the larger of inversion gain and excess inclusions (instructions, Line 23), and zero.
- A negative line 17 less deductions gives line 23 = 0 with `loss_see_instructions=True`. NOL is not computed here.

## Tests
`tests/test_form1041_chain.py`, synthetic values only. 23 tests, all passing:
`python -B -m unittest discover -s tests -p "test_form1041_chain.py"`
The sibling `test_form1120_chain.py` also still passes.

## Not verified / open
- Line 21 exemption is chosen by the caller's `entity_type`; the classification (simple vs complex) is not checked against the trust instrument.
- Line 20 QBI deduction and line 19 estate tax deduction are accepted as stated inputs; no Form 8995 or Section 691(c) computation.
- Line 15b NOL is an input; NOL computation is not built.
- Schedule B line 1 and line 8 are inputs; no derivation from page 1 beyond the line 17 equality check.
- Instructions line 23 "NOL" paragraph was partly cut in the text layout; only the minimum-taxable-income floor is implemented.
