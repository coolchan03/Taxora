# Provisional 2026 placeholders (use 2025, change later)

Owner direction (2026-12-25): for 2026 lines that lack a final 2026 form, instructions or
threshold, use the **2025 version** as a placeholder and **mark every such result as something
to change later**.

These placeholders are not final 2026 tax law. They are not filing-ready. Every result that
uses one carries `provisional_2026: True`, `can_file: False` and `can_efile: False`, and says
`PROVISIONAL 2026 - USES 2025 SOURCES; CHANGE WHEN FINAL 2026 SOURCES POST` in `unverified`.

## What is provisional

| Key | 2025 source used for 2026 | Where it runs | What to change later |
| --- | --- | --- | --- |
| `f1040sa` | 2025 layout with 2026 SALT parameters and carryover years | `taxora/individual_schedule_a.py` `calculate` for `tax_year=2026` (prior-year opening must be 2025); `taxora/form1040_from_data.py` accepts a 2026 `schedule_a` result | Pin final 2026 `f1040sa` and `i1040sca`, check every line and limit, then remove the 2025 rule-year mapping |
| `f8995a` | 2025 layout with 2026 Rev. Proc. 2025-32 thresholds and ranges. Minimum applied to qualifying active trades using provisional 2026 line numbers | `taxora/form8995a.py` for `tax_year=2026`; `form1040_from_data.py` QBI path when 2026 taxable income is above the simplified limit | Pin final 2026 `f8995a` and `i8995a`, reconcile the minimum deduction and trade eligibility, update tests |
| `i1040gi` | 2025 Form 1040 instructions | `taxora/form1040_from_data.py` accepts 2026 Schedule 2 lines 1y, 7, 8, 13a, 13b, 13g-13o, 13z and Schedule 3 lines 6z, 13b, 13z as reviewed inputs; the 2026 Schedule 2/3 form arithmetic still applies | Read the final 2026 Form 1040 instructions for each line, confirm which lines are entry vs worksheet lines, then replace or remove the 2025-instruction allowance |
| `f1120` | 2025 Form 1120 and 2025 Form 1120 instructions, including 2025 Schedule J and NOL split | `taxora/form1120_chain.py` `compute` and `schedule_j` for `tax_year=2026` via `_rule_year` (maps 2026 to 2025) | Pin final 2026 `f1120` and `i1120`, check page 1 and Schedule J lines, add 2026 PDF/return sets |
| `f4562` | 2025 Form 4562 instructions and 2025 MACRS GDS tables | `taxora/fixed_asset_ledger.py` `build_ledger` and `calculate_asset` for `tax_year=2026` | Pin final 2026 `f4562`, reconcile the implemented 2026 section 179 limits, special allowance and listed-property limits, then remove the mapping |
| `f4797` | 2025 Form 4797 | `taxora/form4797.py` `form4797(tax_year=2026)` and the 2026 fixed-asset ledger Form 4797 candidates | Pin final 2026 `f4797` and `i4797`, check lines and recapture rules |
| `f8949` | 2025 Form 8949 boxes and 2025 Schedule D line map | `taxora/form8949.py` `box_totals` and `schedule_d_totals` for `tax_year=2026` | Pin final 2026 `f8949`, confirm boxes G-L and Schedule D links |

The shared helper is `taxora/provisional_2026.py` (`CHANGE_LATER`, `warning`, `mark`).
Each marked result has:

- `provisional_2026: True`
- `provisional_sources`: the keys used, for example `["f8995a"]`
- `change_later`: one plain sentence per key, saying what is a placeholder
- `unverified`: the provisional warning with the source names
- `rules_tax_year: 2025` where the result reports a rule year
- `can_file: False` and `can_efile: False`

The 2026 Form 1040 print cover also shows a provisional line when the result is marked.
The final 2026 values already in the engine (standard deduction, brackets, Schedule 2/3 form
faces, 2026 credits and inflation figures) are not changed by this policy.

## Not done under this policy

- No 2026 SHA-256 pins are added and no draft 2026 PDF is used. No result claims final 2026 law.
- Form 1120-S and Form 1065 chains are not changed; they remain 2024/2025 only.
- 2026 Form 1120 PDF, return and print sets (`form1120_pdf.py`, `form1120_return.py`,
  `print_set.py`) still refuse 2026. Only the calculation chain is provisional.
- The provisional 2025 instructions are only entry-level acceptance for the listed Schedule 2/3
  lines. Other unsupported 2026 Schedule 2/3 lines still refuse.
- No 2026 state returns, e-filing or filing-ready returns.

## Change-later checklist

1. When a final 2026 source posts on irs.gov, download it, verify the SHA-256 and add the pin
   in `data/irs-2026-pdf-sha256.json` only after the line review.
2. Compare the final 2026 form and instructions with the 2025 placeholder lines used above.
3. Update the affected module and test to the 2026 rules, then remove that key from the
   provisional path (and from `taxora/provisional_2026.py`) so 2026 results no longer carry
   the provisional mark for it.
4. Regenerate `docs/REFUSAL_AUDIT.md` if refusal sites change, and update
   `YEAR_2026_STATUS.md`, `KNOWN_ISSUES.md`, `PROGRESS.md` and `docs/release-notes.md`.
5. Do not tag or release until the final 2026 sources are in place.
