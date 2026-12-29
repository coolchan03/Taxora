# Independent state rule review 4b: Ohio, New York City business taxes, New Jersey

Date: 2026-12-29
Reviewer: independent AI subagent (second-person check against the pinned 2025 official PDFs). This is not a preparer sign-off and does not make any return filing-ready.

Scope: the code and print maps added or changed in passes 4a-4d for:
- Ohio: `taxora/state_oh_it4708.py` (IT 4708, IT K-1), `state_oh_fiduciary.py` (IT 1041), `state_oh_city_business.py` (Cincinnati, Toledo, Dayton R-B, Akron BR), `state_oh_2210.py` (IT/SD 2210), and OH maps.
- New York City: `taxora/state_ny_business.py` (NYC-202S, NYC-202, NYC-204, NYC-2S, NYC-2) and NYC maps.
- New Jersey: `taxora/state_nj_1065.py` (NJ-1065, NJK-1, NJ-CBT-1065), `state_nj_schedules.py` (NJ-BUS-1, NJ-BUS-2, NJ-COJ, NJ-DOP, NJ-HCC, NJ-2210) and NJ maps.

## Source and map check

| State | Pins matched on disk (SHA-256) | Maps checked | Maps with pinned file + matching SHA |
|---|---:|---:|---|
| OH | 38 / 38 | 29 | 29 / 29 |
| NY | 41 / 41 | 5 (NYC maps) | 5 / 5 |
| NJ | 22 / 22 | 11 | 11 / 11 |

All maps named in the scope load with `form`, `file`, `url`, `sha256`; every `file` is in that state's 2025 pin list and every `sha256` equals the pin. `tests/test_state_oh_missing.py`, `tests/test_state_nyc_business.py` and `tests/test_state_nj_missing.py` pass (66 tests, 98 subtests) with `TAXORA_STATES=1`.

## Hand checks

Each check was read from the pinned 2025 form or instructions and then run against the module with `TAXORA_STATES=1`.

### Ohio

| Check | Official 2025 rule | Hand calculation | Module result |
|---|---|---|---|
| IT 4708 rate and lines | IT 4708 instructions Rev. 11/25, Highlights and line 10: 3.125%; line 9 = 7 + 8 floored at 0; line 12 = 10 − 11 floored at 0; line 17 = 14 + 15 − 16; line 21 = 12 + 13 − 17; line 23 = 21 + 22 | Income 100,000 + 2,000, deductions 2,000, property (20+80)/(120+80)=.5, payroll 25/100=.25, sales 50/100=.5, weighted .45: line 7 = 45,000; line 10 = 1,406 (1,406.25); line 12 = 1,306; line 17 = 1,100; line 21 = 211; line 23 = 214 | 1406, 1306, 1100, 211, 214: match |
| IT 4708 Schedule III weights | 20% property, 20% payroll, 60% sales; zero-everywhere factor reweighted (instructions p. 17 ABC LLC example: no payroll -> property 25%, sales 75%) | Property and sales ratios each 1.0: .25 + .75 = 1.000000 | `45cg` .250000, `47g` .750000, `48` 1.000000: match |
| IT K-1 | Instructions: line 2a/2b Ohio column = total x apportionment ratio (2a may add non-apportioned Ohio); line 2c is "generally line 1a minus line 1b"; line 2d = sum of 2a-2c for each column | Ratio .25; 1a 1,000 -> 250; 1b 400 -> 100; 2a 50,000 -> 12,600 (12,500 + 100); 2b 2,000 -> 500; 2c 600 total / 150 Ohio; 2d 52,600 / 13,250 | 250, 100, 12600, 500, 600, 150, 52600, 13250: match |
| IT 1041 Table 2 | $0-$26,050: 1.31287%; $26,051-$100,000: $342 + 2.75% over $26,050; over $100,000: $2,394.32 + 3.125% over $100,000; whole dollars | Estate taxable 30,000: 342 + 3,950 x 2.75% = 450.625 -> 451; 100,000: 342 + 73,950 x 2.75% = 2,375.625 -> 2,376; 100,001: 2,394.32 + .03125 -> 2,394 | 451, 2376, 2394: match |
| IT 1041 lines 1-8, Schedule V | Trust line 7 = lines 4 + 5 + 6 (Schedule II-IV), estate tax on line 3; Schedule V 20/20/60 with reweighting | Trust with line 47 10,000 x .5 = 5,000; line 50 30,000 x .5 (sales 1/2) = 15,000; line 53 10,000 -> line 7 30,000, tax 451; estate with line 1 only: tax on line 3 | 30000 / 451 trust; estate tax on line 3: match |
| Cincinnati | Form line 7 x 1.8% (.018); Schedule X G = A-F, K = H-J, L = G-K; Schedule Y averages property (owned + rent x 8), wages, receipts | Line 1 100,000; property 100,000/200,000, wages 50,000/100,000, receipts 250,000/500,000 -> 50.0000%; line 5 50,000; line 8 900.00; line 11 900.00 | 50.0000, 50000.00, 900.00, 900.00: match |
| Toledo | Form line 6 x 2.5% (.025); Schedule Y property (rent x 8), wages, gross receipts; $10 or less not remitted | Same 50% factors -> taxable 50,000, tax 1,250; line 10 zero when balance $10 or less | Code rates/factors match; 2.5% and Schedule Y verified |
| Dayton R-B | Form line 8 at 2.50%; Schedule Y property (rent x 8), gross receipts, wages; line 13 = balance + line 12 | Taxable 10,000 at 50% -> 5,000 x 2.5% = 125 | Code rate/factors match |
| Akron BR | Form line 5 at 2.50%; Worksheet Y property (rent x 8), wages, gross receipts; line 9 payment required only if > $10.00 | Taxable 10,000 at 50% -> 5,000 x 2.5% = 125 | Code rate/factors match |
| IT/SD 2210 | Part I stop rules 5, 7, 8; line 9 lesser of lines 3 and 4 when line 6 is yes; Part II percentages 25/50/75/100% and rates 0.019932, 0.026311, 0.017248, 0.013580; lines 10-17 | Taxes paid 2,000, tax 10,000, prior-year 9,000, withholding 2,000: line 4 9,000; line 9 9,000; 10a-d 2,250/4,500/6,750/9,000; 11a-d 500/1,000/1,500/2,000; 14a-d 1,750/3,500/5,250/7,000; 16a-d 35/92/91/95; total 313 | 9000, 2250/4500/6750/9000, 1750/3500/5250/7000, 35/92/91/95, 313: match |

### New York City business taxes

| Check | Official 2025 rule | Hand calculation | Module result |
|---|---|---|---|
| NYC-202S | Schedule B line 6 = lines 4 - 5 (contributions capped at 5% of line 4); line 2 = 20% of line 1 or $10,000, lower (0 on loss); exemption $5,000 (9 months = $3,750.03; 263 days = $3,603.10); 4%; business tax credit full at $3,400 or less, zero at $5,400 or more, tax x (5,400 - tax)/2,000 between | Net profit 51,000: line 1 51,000; line 2 10,000; 3 41,000; 4 5,000; 5 36,000; 6 1,440; credit 1,440; UBT 0. Net profit 120,000: tax 4,200; credit 4,200 x 1,200 / 2,000 = 2,520; UBT 1,680 | 51000/10000/41000/5000/36000/1440/1440/0 and 4200/2520/1680: match |
| NYC-202 | Form lines 1-31 (line 2 and 8 intentionally omitted); 20%/$10,000 allowance on line 12; $5,000 exemption; 4%; business tax credit; credits 20a-20g; lines 22-31 | Verified line labels and the same credit/allowance formulas as 202S; net overpayment line 27 = line 24 - line 26; line 29 = balance due plus charges over the overpayment | Code line wiring matches form |
| NYC-204 | Form lines 1-34; line 13 allowance = 20% of line 12 or $10,000 per active partner, lower (0 if line 12 loss); line 15 specific exemption (0 if line 12 loss); line 20 UBT paid credit; credits 22a-22g | Business income 150,000, 2 active partners: line 13 min(30,000, 20,000) = 20,000; line 14 130,000; line 15 5,000; line 16 125,000; line 17 5,000; credit 1,000; line 19 4,000 | 20000/130000/5000/125000/5000/1000/4000: match |
| NYC-2S | Schedule B lines 1-13; Schedule E rates: small corporation 6.50% under $1M, 6.50% + 2.35% x (income - 1M)/500,000 up to $1.5M, 8.85% above; manufacturing 4.425%/phase-in/8.85%; rate percentage rounded to 3 decimals; Schedule C 0.15% and 0.04%, $10,000 exclusion, $10M maximum; fixed dollar minimum table and short-period reductions 50% (<=6 months), 25% (7-9), none (>9) | Income 1,200,000: rate 6.50 + 2.35 x 200,000/500,000 = 7.440%; tax 1,200,000 x 7.44% = 89,280 | 7.440, 89280.00: match; FDM table and reductions match the instructions |
| NYC-2 | Schedule B lines 1-38 (line 13 intentionally omitted; line 15 = sum 1-14; 21 = sum 16-20; 22 = 15 - 21; 24 = 22 - 23; 26 = 24 - 25; 28 = 26 + 27; 30 = 28 + 29; 32a = 30 x allocation; 34 = 32a - 33; 36 = 34 - 35; 38 = 36 x 37); Schedule H lines 1-13; Schedule C Part 3 lines 1-5; $10,000,000 capital tax maximum on Schedule A line 2 | Unallocated 5,000,000, 100% allocation: Schedule H line 2 8.85%; line 38 5,000,000 x 8.85% = 442,500; FDM on 10,000,000 receipts = 3,500; Schedule A line 1 442,500, line 2 0, line 3 3,500 | 8.850 (line 2), 442500.00, 3500: match |

### New Jersey

| Check | Official 2025 rule | Hand calculation | Module result |
|---|---|---|---|
| NJ-1065 | Lines 1-26 per form/instructions; nonresident noncorporate share of tax 6.37% (codes NR, NT, NE), corporate 9% (NP, FC, NO); Column H = D + F (no entry if loss); filing fee $150 per owner when more than two owners (resident, physical-nexus NPM/FCM/NOM, and nonresident without physical nexus x factor), cap $250,000, installment 50% (zero on final return) | Income 100,000 (line 4 = 1,000 guaranteed payments), factor .5, partners RI 50%, NR 30% with 1,000 GP, NPM 20%: line 22a 100,000; 22b 50,000; NR line 1a 30,000, 1b 15,000, 2a 1,000, 2b 500, 4b 15,500; H 15,500; I 15,500 x 6.37% = 987.35 -> 987; fee 1a 150, 1b 150, 1c 75, 1d 375; line 2 188 (187.5 half up); line 6 563 | 100000/50000; 30000/15000/1000/500; H 15500; I 987; fee 150/150/75/375/188/563: match |
| NJK-1 | Lines 1-6: 1a/1b share of line 22 column A/B; 2b and 3b = column A x factor; 4 = 1 + 2 - 3; line 5 column A only (no column B); line 6 complete-liquidation gain; Part III line 1 = share of tax from column I/J | Partner NR, 1,000 net GP, factor .5: 2a 1,000, 2b 500; 3b = k401 x .5; 4 = 1 + 2 - 3; line 5 column B absent | Matches, except the mixed-sign share issue below |
| NJ-CBT-1065 | Form lines 1-14: 4 = 2 + 3; 6 = 4 + 5; 11/12 = balance/overpayment after lines 7-10; 13 credit to 2026; 14 = 12 - 13 | Line 1 100,000, line 2 987, line 3 0, line 5 50, line 7 100, line 9 200: 4 987; 6 1,037; paid 300; 11 737; 12 0; 14 0 | Code matches form |
| NJ-BUS-1 / NJ-BUS-2 | BUS-1 Parts I-IV line 4 (line 18/21/22/23 only if positive) and line 5 PTET totals (line 63); BUS-2: 6b = 1b+2b+3b+4b-5b, 7 = 6a, 8 = 6b if positive else 0, 9 = 7-8 floored 0, 10 = 50%, 11 = 9 x 50%, 12 = loss from 6b | BUS-2 regular 40,000, alternative -5,000, carryforward 2,000: 6a 40,000; 6b -7,000; 8 0; 9 40,000; 11 20,000; 12 7,000 | 40000, -7000, 0, 40000, 20000, 7000: match; BUS-1 line mappings match the form (positive-only entries on NJ-1040) |
| NJ-COJ | Lines 1-9; line 1 <= line 2; line 3 = line 1 / line 2 to seven decimals (half up); column A only when eligible for a property tax benefit, otherwise column B only; line 8 = line 7 x line 3; line 9 = lesser of line 8 or box 9a | Line 1 5,000, line 2 20,000 -> 25.0000000%; taxable 15,000 -> 2025 single tax 210; line 8 = 210 x 25% = 52.5 -> 53; paid 1,000 -> credit 53 | 25.0000000, 210, 53, 53: match |
| NJ-DOP | Lines 1-4; line 4 total netted, zero if a loss (NJ-1040 line 19) | Gain 10,000 - basis 6,000 = 4,000; distributions 1,000; other -500 -> line 4 4,500; net -500 -> 0 | 4000, 1000, -500, 4500: match |
| NJ-HCC / Worksheet L | Part I: lines 1-4 household income; line 5 $10,000 single/MFS, $20,000 others; line 7 x 2.5%. Part II: $695 adult, $347.50 child, flat cap $2,085, greater of flat and income amount, household cap $4,908/$9,816/$14,724/$19,632/$24,540. Part III: $57.92 adult month and $28.96 child month, same cap and income percentage by uncovered months | Single, income 40,000: Part I 5 10,000; 6 30,000; 7 750. Part II 1 adult no coverage: 695; cap 695; greater of 695/750 = 750; household cap 4,908; payment 750 | p1_5 10000, p1_6 30000, p1_7 750, 2_1 695, 2_4 695, 2_6 750, 2_7 4908, 2_8 750, payment 750: match; part-year Part III is refused (finding below) |
| NJ-2210 | Lines 1-19: line 3 under $400 stops; 4a 80% (2/3 farmers); 4b 2024 tax; line 5 = lesser of 4a/4b / 4; line 6 withholding evenly over four periods unless shown; lines 7-13 carryover; exceptions 1-4 (25/50/75/100%; 25/50/75/100% of 2024 gross income at 2025 rates less COJ; 20/40/60% of annualized; 90% of 3/5/8-month income); no interest when line 14 >= any exception; Option 1 multipliers .018/.027/.036/.025 | Tax 10,000, withholding 2,000, prior-year 10,000: line 3 8,000; 4a 8,000; 4b 10,000; line 5 2,000; line 6 500 each; line 14 cumulative 500/1,000/1,500/2,000; interest 1,500 x .018 = 27, 3,000 x .027 = 81, 4,500 x .036 = 162, 6,000 x .025 = 150; total 420 | 420: match (line 3/4a/4b/5 = 8000/8000/10000/2000) |

## Mismatches found

1. **HIGH - NYC-2S accepts a loss on Schedule B line 11 instead of refusing** (`taxora/state_ny_business.py`, docstring lines 51-54 and `compute_nyc_2s` lines 633-634).
   The 2025 Instructions for Form NYC-2S, page 9, line 11 say: "If line 11 is a loss, you may not use this form and must file using Form NYC-2."
   Reproduction: `compute_nyc_2s(federal_taxable_income="-5000", gross_receipts="1000", reviewed=True)` returns a result with `b11 = -5000.00`, `b13 = 0.00`, `line 4 = 25.00` (fixed dollar minimum) and `nol_loss = 5000.00` instead of refusing.
   Fix: raise `refuse("NYC-2S", "b11", ...)` when Schedule B line 11 is negative; remove the `nol_loss` return for NYC-2S (losses must use NYC-2); update the docstring and add a refusal test.

2. **MEDIUM - NJ-1065 raises KeyError when the income table omits line 4** (`taxora/state_nj_1065.py` lines 216, 244 and 250 use `s["4"]` directly).
   A partnership with no guaranteed payments can leave line 4 out of the income entry. Reproduction: `compute_nj_1065(income={"1": "100000"}, allocation_factor="0.5", partners=[{"code": "RI", "profit_share": "100"}], reviewed=True)` raises `KeyError: '4'` (also `income=None`). `Sheet` treats missing lines as zero; the direct subscript defeats that.
   Fix: use `s("4")` (or `s.get("4", ZERO)`) in lines 216, 244 and 250; add a test with income line 4 omitted.

3. **MEDIUM - NJ-1065 column K does not enforce the partner-type rule** (`taxora/state_nj_1065.py` lines 255-276).
   The 2025 NJ-1065 instructions for Column K: "Complete column K only if you indicate at Schedule A, Part II, line 3 that the Share of Pass-Through Business Alternative Income Tax will be allocated to the partners. All partners must be individuals, trusts, or estates (RI, NR, PI, RT, NT, RE, or NE)."
   Reproduction: a partner row coded `NP` with `ptet_share="1000"` and `ptet_allocated_to_partners=True` is accepted and column K returns 1,000.
   Fix: when any `ptet_share` is present (or `ptet_allocated_to_partners` is set), refuse unless every partner's base code is in `{"RI", "NR", "PI", "RT", "NT", "RE", "NE"}` (`PI` is already refused by `_code`); add a refusal test.

4. **MEDIUM - NJ-HCC Part III refuses part-year residents, but the 2025 booklet provides the adjustment** (`taxora/state_nj_schedules.py` lines 337-339 and the module docstring).
   The 2025 NJ-1040 booklet page 41 (PDF page 43), "Part-Year Residents", says for Worksheet L: Part III Lines 1a, 2a and 6 are multiplied by the number of months the filer was a New Jersey resident (not 12); only Part I line 7 and Part II line 3 use the months/12 proration. The module instead raises "the 2025 booklet gives no part-year adjustment for Part III; use the online calculator."
   Reproduction: `compute_nj_hcc(filing_status="single", line_27_total_income="40000", members=[{"adult": 1, "months_covered": "3"}], months_nj_resident="6", reviewed=True)` is refused.
   Fix: for a part-year resident, use `months` instead of 12 in Part III lines 1a, 2a and 6 (coverage months already cannot exceed the resident months), keep the existing Part I line 7 and Part II line 3 proration, remove the refusal, update the docstring and add a hand-worked part-year test from booklet page 41.

5. **MEDIUM - NJK-1 line 1 column B uses the wrong sharing percentage when the two columns have opposite signs** (`taxora/state_nj_1065.py` lines 183-184 in `_njk1_lines`).
   `share = profit_share if line22a >= 0 else loss_share` is chosen from the total-income column and then used for both line 1a and line 1b. Part I of Schedule NJK-1 asks for both profit-sharing and loss-sharing percentages; if line 22 column A is income and column B is a loss (or the reverse), column B should use the loss-sharing percentage.
   Reproduction: `compute_njk1(code="NR", profit_share="60", loss_share="40", partnership_income_total="1000", partnership_income_nj="-1000", allocation_factor="1", reviewed=True)` returns `1a = 600`, `1b = -600`; with the loss share on column B the result is `1b = -400`.
   Fix: choose the percentage per column by the sign of that column's line 22 amount (profit share for income, loss share for a loss), and add a mixed-sign test. If the partnership agreement uses a single percentage for both columns, state that and document the assumption.

6. **LOW - Cincinnati $10 threshold uses "or less" instead of the form's "less than $10.00"** (`taxora/state_oh_city_business.py` lines 147 and 152, using `_over_ten` from `state_oh_local.py` line 46 which returns zero for amounts <= 10).
   The 2025 Cincinnati Business Tax Return line 11 says "Amounts less than $10.00 are not due" and line 13 says "Amounts less than $10.00 will not be refunded" (so exactly $10.00 is due/refundable).
   Reproduction: tax of $10.00 (line 1 = 555.56 x 1.8%) gives line 11 = 0; an overpayment of $10.00 (line 1 = 1,000, estimates 28) with line 13 refund 10.00 is refused with "amounts of $10 or less are not refunded".
   Fix: use a strict `> 10` / `< 10` test for Cincinnati lines 11 and 13 (keep `_over_ten`'s "<= 10" for Toledo and Akron, whose forms say "$10 or less"), and add boundary tests.

7. **LOW - NYC UBT `nol_loss` includes the unused exemption/allowance** (`taxora/state_ny_business.py` lines 359, 425 and 500).
   `compute_nyc_202s(net_profit="0", gross_receipts="0", reviewed=True)` and `compute_nyc_204(business_income="0", reviewed=True)` both return `nol_loss = 5000.00` because the return is computed before the $5,000 exemption and (for 204) the active-partner allowance. A zero-income business has no $5,000 loss. This field is informational (the NOL deduction forms are not built), but it should not be used as a carryforward without checking Form NYC-NOLD-UBTI.
   Fix: either compute the reported loss from income before the exemption/allowance (and state the rule with a pinned citation) or rename/document the field as "unused exemption, not a verified NOL".

8. **LOW - NYC-2 fixed dollar minimum receipts default** (`taxora/state_ny_business.py` lines 836-839).
   Schedule A line 3 is based on NYC receipts from Schedule F Part 1 Column A line 1 or Part 2 Column A line 2a, while Schedule A line 23 is federal gross receipts. When `nyc_receipts` is omitted and the allocation is 100%, the module uses `gross_receipts` for line 3. Those can differ. Fix: require `nyc_receipts` (or document that `gross_receipts` must be the Schedule F NYC receipts figure), and keep a separate parameter for Schedule A line 23.

9. **NOTE - Toledo form line labels conflict inside the official file.** Page 1 prints 11a 2210 Assessment, 11b Penalty, 11c Interest, 11d Late filing fee, 11e total 11a+11b+11c+11d, and line 12 says "Total Line 10 and Line 11d"; instruction page 4 says Line 11a Penalty, 11b Interest, 11c Late filing fee, 11d total. The module follows page 1 (11a-11e) and adds 11e on line 12, which is the sensible reading; record this in the module docstring for the next reviewer.

## Limits

- Representative rules were checked per form (3-6 each), not every line of every module. Not checked in detail: OH IT 4708 Schedule II nonbusiness rules, IT 1041 Schedule II-IV definitions beyond the arithmetic, city Schedule X/Y line-by-line descriptions beyond the tested paths, Toledo penalties/interest amounts; NYC-2 Schedule C Part 2 liability attribution, Schedule D and Forms NYC-2.1-2.5; NJ Schedules A/O/L, composite returns, PTE-100 interactions, and the NJ-1065 filing-fee interaction with exempt entities; the RITA/CCA/Columbus/etc. Ohio city returns (other modules).
- Print maps were checked for pinned file name and SHA-256 equality and through the existing rendered-text tests; this review did not re-render the pages and look at coordinates (that was done by the build workers).
- NJ-1065 column I/J behavior when a partnership files PTE-100 (instructions say no amount is required in column I/J for a partner that reasonably expects a refund) is not modelled; the module always computes column I/J from column H. This is a documented limitation, not a tested mismatch.
- No human preparer sign-off is recorded; no state return is filing-ready.
