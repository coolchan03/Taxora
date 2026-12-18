# Item 11.3 — Louisiana individual and corporate (tax year 2025)

## What was built
- `taxora/state_la.py`: pinned 2025 workpapers only.
  - `la_status(kind, year)` returns `pinned_2025` for 2025 individual/corporate and `unsupported` with a reason for any other year.
  - `individual_income_tax(year, filing_status, line7, line9d=0)`: IT-540 Lines 8–11.
  - `corporate_income_tax(period_start_year, taxable_income)`: CIT-620 Schedule H Lines 1–2.
- `tests/test_state_la.py`: 18 tests, all synthetic values. Run with `python -B -m unittest discover -s tests -p "test_state_la.py"`. Result: OK (18 tests).

## Deviation from the brief
- The brief said to follow the `state_ms` pattern. No `state_ms` module exists in this repo; item 11.2 (Mississippi) is still TODO. I followed the status / printed-line / refusal structure of the candidate `integration_candidates/state_local/state_local.py` instead. Its LA rate constant (55) was not reused because it was not verified against the printed form.

## Pinned sources (fetched 2026-12-04 to scratch, read with pdftotext)
| Use | Printed source | SHA-256 (first 16 hex) |
|---|---|---|
| Individual rate and standard deduction | IT-540 instructions 2025, `IT540i-WEB-2025-Revised-7-26.pdf` | b301af5be15b42c5 |
| Individual Lines 7–11 | IT-540 WEB-BC 2025, `IT540WEB-BC-2025-F.pdf` | e6b029c3a113b55f |
| Corporate instructions | CIT-620 instructions 2025, `Cit620i-2025-revised 4-10-2026 FINAL.pdf` | 92b1336aea4720c8 |
| Corporate Schedule H | CIT-620 WEB-BC 2025, `Cit620WEB-BC-2025-revised 4-10-26-F FINAL.pdf` | 33ee7eaf02631913 |

Rules as printed:
- Individual: flat 3% ("Act 11 of the 2024 Third Extraordinary Legislative Session changed the income tax rate to a flat tax rate of 3%"). Line 8 standard deduction $12,500 for status 1 or 3, $25,000 for status 2, 4 or 5. Line 10 = Line 7 − Line 8 − Line 9D, floor 0. Line 11 = Line 10 × .03, rounded to the nearest dollar.
- Corporate: Schedule H Line 2 = Line 1 × 5.5%, rounded to the nearest dollar. The LDR business page (`revenue.louisiana.gov/businesses/widely-used-tax-types/corporate-income-franchise-tax`) also states 5.5% for tax periods beginning on or after 1/1/2025.

## Refusals and open items
- Only tax year 2025 is supported. Other years raise `LaUnsupported` or return `unsupported` with a reason.
- Schedule H-1 (3% pass-through entity election) is not implemented. The CIT-620 instructions state a 3% rate on Louisiana-attributable income for pass-through/S-corp use, which is a different computation and is not covered here.
- Not implemented: Louisiana income base (Lines 1–7, Schedule B/C/D/E/F credits), the franchise tax, the Louisiana corporate apportionment (Schedule for Line 1B/1C), local taxes, and corporate Line 1A/1B/1C base inputs. These must come from the caller as already-computed Line 7 / Line 1 values.
- Revision-date caveat: the CIT-620 WEB-BC file is labelled "(1/26…revised 4/10/2026)" and its title reads "Tax Return for 2025 Filers Beginning On or After 1/1/2026" on the cover. The 5.5% Schedule H line is the 2025 printed rate; if the cover wording means a different period is intended, this should be re-checked before relying on it for any 2026-start period (the code refuses 2026 anyway).
- Not run: `state_registry.py` still marks LA as `unsupported`. I did not change the registry; that is a separate step once the reviewer agrees LA is supported.
- Not verified by a second reviewer. Status for item 11.3: implemented and tested for the pinned 2025 rules; not marked DONE in COMPLETION_CHECKLIST.md (not edited per instructions).
