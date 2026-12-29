# Independent state rule review 4c: NC, PA-40 schedules, fiduciary returns, WI schedules, local/misc

Date: 2026-12-29
Reviewer: independent AI subagent (second-person check against the official 2025 PDFs). This is not a preparer
sign-off and does not make any return filing-ready.

Scope: code added or changed in passes 4a-4d outside OH/NYC/NJ:
- North Carolina: `taxora/state_nc_partnership.py` (D-403), `taxora/state_nc_fiduciary.py` (D-407), maps NC-D403/NC-D407.
- Pennsylvania PA-40 schedules: `taxora/state_pa_schedules.py` (`compute_schedule_c1`, `compute_schedule_c`,
  `compute_schedule_gl`, `compute_schedule_nrh`, `compute_schedule_oc`), maps PA-C/C1/GL/NRH/OC.
- Fiduciaries: `state_pa_fiduciary.py` (Schedule N, RK-1, NRK-1), `state_mo_fiduciary.py` (MO-NRF),
  `state_ok_fiduciary.py` (513-NR), `state_in_fiduciary.py` (IT-41), `state_az_fiduciary.py` (141AZ),
  `state_co_fiduciary.py` (DR 0105), `state_or_fiduciary.py` (OR-41), `state_ks_fiduciary.py` (K-41),
  `state_de_fiduciary.py` (FID-TAX), `state_wv_fiduciary.py` (IT-141), `state_nm_fiduciary.py` (FID-1), and the new
  `compute_wi_schedule_nr` / `compute_wi_2k1` in `state_wi_form2.py` (no pins or maps).
- Local/misc: `state_mo_pte_bd.py`, `state_mo_e1cr.py`, `state_nm_pte.py`, the NM CIT-1 map in `state_nm_cit1.py`,
  `state_pa_philadelphia.py` (SIT and Earnings), and the TX 05-169 map.

## Pin and map check

All 27 new maps (NC-D403, NC-D407, PA-C, PA-C1, PA-GL, PA-NRH, PA-OC, PA-41N, PA-41RK1, PA-41NRK1, MO-NRF,
OK-513NR, IN-IT41, AZ-141AZ, CO-105, OR-41, KS-K41, DE-FID, WV-IT141, NM-FID1, MO-PTEBD, MO-STLE1CR, NM-PTE,
NM-CIT1, TX-05169, PA-PHLSIT, PA-PHLEARN) were checked: each map's `file` and `sha256` match an entry in
`data/<code>-2025-sources-sha256.json`, and a PDF with that SHA-256 exists on disk under
`references/state-local`. The `FORM_SHA256` / `INSTRUCTIONS_SHA256` constants in the fiduciary modules for IN, AZ,
CO, OR, KS, DE, WV and NM match the pin lists and the map hashes. All pinned source files checked by name/glob
(NC D-403, D-403A, D-407, D-407A, D-403 NC-NPA; PA C, NRH, G-L, OC, PA-41N/RK-1/NRK-1, Philadelphia SIT, Earnings;
MO-NRF, Schedule PTE-BD, St. Louis E-1CR; OK 513-NR packet; IN IT-41; AZ 141AZ plus instructions; CO DR 0105;
OR-41; KS K-41 plus instructions; DE FID-TAX plus instructions; WV IT-141 plus instructions; NM FID-1 plus
instructions, PTE plus instructions, CIT-1; TX 05-169) match their pin hashes on disk.

Edition notes (not hash errors): PA Schedule OC is the 2025-folder form; PA Schedule C (`c.pdf`, "PA-40 C (EX)
03-26 (FI)"), NRH ("03-24") and G-L ("MOD 03-24") are the department's current files, as the 2025-folder URLs for
those three return 404 (recorded in the PA pin note). St. Louis E-1CR is the city's single form (Rev 02/16, blank
year box, `stl-e1cr-2026.pdf`) posted for the 2026 filing season. The Wisconsin Schedule NR (I-052) and Schedule
2K-1 (I-021) PDFs are **not** in `data/wi-2025-sources-sha256.json`.

## Hand checks

### North Carolina D-403 and D-407

| Check | Official rule (pinned source) | Hand calculation | Module result |
|---|---|---|---|
| D-403 tax rate | D-403A p. 6: individual rate 4.25% for 2025; partnerships use the same rate; form Part 4 line 18 and Part E line 25 "Multiply ... by 4.25%" | 31,300 x 4.25% = 1,330.25 -> **1,330** | 1,330: match |
| D-403 income and partner tax | Form lines 1-13 and Part 4 lines 11-20; Part 2 factor = NC receipts / everywhere, 4 decimals; Part 3 direct allocation | Part 6: 100,000 + 20,000 guaranteed = line 1 120,000; line 2 20,000; +5,000 additions -2,000 deductions = line 7 103,000; 60,000/100,000 = 60.0000%; Part 3 net 8,000 and NC 5,000 -> line 9 95,000. Partner: 47,500 + 0 = line 11; x60% = 28,500; +2,500 +300 = **31,300**; tax **1,330**; line 11/13 = 1,330; payments 500 -> line 19 **830**; penalties/interest 15 -> line 22 **845** | All matched (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14e 500, 16 500, 18 500, 19 830, 20 0, 21d 15, 22 845, 23 0, 27 0) |
| D-403 Taxed Partnership / NC-NPA eligibility | D-403A pp. 3-5, 13-14 and NC-NPA: no publicly traded partnership election; Part C for nonresident corporate/partnership partners unless NC-NPA; Part E for other partners; NC-NPA excludes individuals and grantor trusts | Entity/eligibility branches read against the pinned text | Match; one new Foreign Gov refusal is consistent with D-403A p. 3 |
| D-407 rate and page 1 | Form D-407 lines 1-17; line 8 "Multiply Line 7 by 4.25% (0.0425)" | Federal taxable 50,000 + additions 2,000 - deductions 1,000 = 51,000; Schedule B 5,000 -> line 7 46,000; tax **1,955**; payments 9d 500 -> line 11 1,455, 14 0; penalties 20 + interest 10 = 12c 30, line 13 **1,485** | All matched |
| D-407 Schedule A/B | Form page 2: Schedule A lines 1-5 (fiduciary plus three beneficiary columns); Schedule B lines 1-5 | Schedule A/B key sets and roll-up read against the form | Match; ESBT worksheet, D-407TC and NC K-1 are documented as not built |

### Pennsylvania PA-40 Schedules C-1, C, G-L, NRH, OC

| Check | Official rule (pinned source) | Hand calculation | Module result |
|---|---|---|---|
| Schedule C-1 | Form lines 1-8: 2c = 2a - 2b; 6 = 1 + 2c + 3 + 4 + 5; 8 = 6 - 7 | 1,000 + (5,000 - 200) + 1,000 + 300 + 100 - 800 = **6,400** (2c 4,800; 6 7,200) | 4,800 / 7,200 / 6,400: match |
| Schedule C | Form lines 1a-39; line 38 adds lines 6-36 and 37 | 1c 19,500; 2 = C-1 line 8 6,400; 3 13,100; 5 13,400; 37 75; 38 4,075; **39 9,325** | Match; line captions checked against `c.pdf` (6-36) |
| Schedule G-L | Form and instructions: Column C lesser of A and B, zero on a loss; 4c = lesser of 4a/4b; Section III line 3 = line 1 / Column B lines 2c-2j, six places; line 4 = 1 - line 3; line 5 = line 4 x 4c; 4e = 4c - 4d; line 5 = line 3 x 3.07%; credit = lesser of 4e and line 5 | Printed **Example 2 (Andy, DE)**: Column A after the 20,000 line 10 deduction: 64,000 / 2,400 / 4,000 / 6,400 / 3,200; Column B 72,000 / 8,000 / 4,000; Column C 64,000 + 6,400 + 3,200 = **73,600**; Section III line 2 84,000; line 3 **0.876190**; line 4 **0.123810**; line 5 **743**; 4e **5,257**; line 5 **2,260**; credit **2,260** | Every figure matched |
| Schedule NRH | Form lines 1-22; Part A 5 = line 4 / (line 1 - line 2); Part B 8 = line 7 / line 6; line 12 = 9 x percentage; line 19 = apportioned reimbursements; Section II average of factors | 365 - 119 = 246 days; 100/246 = **0.406504**; 50,000 x = 20,325 (rounded 20,325.2); expenses 2,000 x = 813; reimbursements 1,000 x = 407; line 20 20,732; **line 22 19,919**. Section II: 0.400000 and 0.200000, line 4 0.600000, line 5 **0.300000**, net profits 30,000 -> **9,000** | Match |
| Schedule OC | 2025 form: up to ten restricted credits, printed credit-type abbreviations and source codes CY/PT/PA/CO; line 11 total | 500 JCTC/CY + 250 SAAB/PT = **750** | 750: match; all 23 abbreviations in the form's list are accepted |

### Fiduciary returns

| Check | Official rule (pinned source) | Hand calculation | Module result |
|---|---|---|---|
| KS K-41 rate / lines | K-41 instructions tax computation schedule: 5.2% to $23,000; $1,196 + 5.58% above. Line 3 = 1 + 2; line 19 = payments - line 18; penalty 1%/month, next 24% | 30,000 + 1,000 - 500 = 30,500; 1,196 + 7,500 x 5.58% = 1,614.50 -> **1,615**; withholding 2,000 -> line 19 2,000, refund **385**; 23,000 -> **1,196**; 30,000 -> **1,587** | Match for all figures |
| DE FID-TAX rate / lines | Form page 2 schedule (2.2% over 2,000; 66 + 3.9% over 5,000; 261 + 4.8% over 10,000; 741 + 5.2% over 20,000; 1,001 + 5.55% over 25,000; 2,943.50 + 6.6% over 60,000); form lines 1-19c | 57,000 -> **2,777**; 65,000 -> 3,273.50 -> **3,274**; 59,999 -> 2,943; 60,000 -> 2,944. Lines 4 61,000; 7 57,000; 8 2,777; 12 2,677; 15/17 3,000; 19a 323; 19c 100; **19b 223** | Level and 1-19c mapped captions matched the form |
| WV IT-141 rate / lines | IT-141 instructions p. 8 rate schedule: 2.22% under 10,000; $222 + 2.96% to 25,000; $666 + 3.33% to 40,000; $1,165.50 + 4.44% to 60,000; $2,053.50 + 4.82% above; Schedule SB Column G is preprinted 4.82% | 45,000 -> 1,165.50 + 5,000 x 4.44% = 1,387.50 -> **1,388**; 51,000 -> 1,653.90 -> **1,654**; lines 4 51,000; 7 1,454; 8 10,000 -> line 9 **482**; line 10 1,936; payments 1,500 -> **17 436** | Match |
| NM FID-1 rate / lines | FID-1 instructions rate table: 1.5% to 5,500; 3.2% to 16,500 ($82.50); 4.3% to 33,500 ($434.50); 4.7% to 66,500 ($1,165.50); 4.9% to 210,000 ($2,716.50); 5.9% above ($9,748); lines 15/20 withholding/composite 5.9% preprinted | 30,000 -> 434.50 + 13,500 x 4.3% = **1,015**; 50,000 -> 1,165.50 + 16,500 x 4.7% = **1,941**; withholding 10,000 -> 590; composite 5,000 -> 295; total 2,826; payments 1,000 -> **29 1,826**; 30,000 x 50% -> **508** | Match |
| IN IT-41 rate / lines | Form line 10 "multiply line 9 by .03"; booklet line 4: federal NOL deduction is an add-back (positive); line 20 is line 15 minus line 12 | 100,000 + 5,000 + 2,000 = 107,000; 107,000 - 1,000 - 20,000 - 3,000 = 83,000; 3% = **2,490**; credits 1,600; line 16 **890**; penalty+interest 70 -> **19 960**; line 20 0 | Match |
| AZ 141AZ rate / lines | Form line 17 "Multiply line 16 by 2.5% (.025)"; line 11/13/16/20/25-31 as printed | 50,000 + 3,000 fiduciary share (5,000 - 2,000) + 1,000 ESBT = 54,000; 15d 10,000 x 25% = 2,500; line 16 51,500; tax 1,287.50 -> **1,288**; credit 100 -> 20 1,188; payments 500 -> **28 688** | Match |
| CO DR 0105 rate / lines | Guide line 12 "Multiply line 11 by 4.4%"; lines 19-22, 43, 46-49 as printed; lines 23-42 are payments and credits | 50,000; additions 1,500; subtractions 3,000 -> net -1,500; beneficiary share -500 -> line 11 49,000; 4.4% = **2,156**; credits 100 -> 20 2,056; repayment 50 -> 22 2,106; payments 100 -> **46 2,006** | Match; CREDIT_FIELDS lines 23-42 match the guide's line list |
| OR-41 rate / lines | OR-41 page 4 rate schedule: 4.75% to 4,400; $209 + 6.75% to 11,100; $661 + 8.75% to 125,000; $10,627 + 9.9% above; lines 1-27 as printed | 50,000 -> 661 + 38,900 x 8.75% = **4,065**; 47,500 -> **3,846**; 11,100 -> 661; 4,400 -> 209; 125,000 -> 10,627; DNI 60,000, federal tax subtraction 3,000 -> line 3 16.6667%; 5a 500; line 6 9,500; line 7 47,500; **8 3,846** | Match |
| PA-41 Schedule N | Form 2025: Section I lines 1-8 (7 = lesser of 3b and DD 14b; 8 = lesser of 6 and 7); Section II col C = A x B; Section III 3 = 1 x 2, 4 = 3 x 3.07%, zero when $1 or less and PA-41 line 10 is zero; Section IV col D = A/B x C | 20,000 x 50% = 10,000; x 3.07% = **307**; allocations 30/50 and 20/50 -> **184** and **123** (sum 307) | Match; `p10` zero rule matches the instructions' wording |
| PA-41 RK-1 / NRK-1 | 2025 forms: RK-1 lines 1-2; NRK-1 lines 1-3 | Line sets checked against the forms | Match |
| MO-NRF | Form: Part 1 lines 1-24, Part 2 line 3 "Add Lines 1 and 2" (subtraction as a negative), Part 3 percentage = line 24 / line 23 rounded whole, Part 4 percent x totals, Part 5 lines 1-9 | Federal: 9 12,000, 16 500, 17 11,500, 23 11,500; Missouri 24 6,700; percentage 6,700/11,500 = 58.26% -> **58%**; Part 3 line 3 580; estate shares DNI 670, adjustment 30; line 5 700; less 580, 50, 600 x 58% = 348 -> **line 9 -278** | Match (the module's signed subtraction convention matches the form's "Add Lines 1 and 2") |
| OK 513-NR | Tax table in the 513-NR packet: 50,000-50,050 -> $2,188; $3,660 + 4.75% over $81,000; lines 19/19a split, line 20/28 percentage, line 26 formula, line 14 Oklahoma column only | 9a 53,000 / 9b 38,000; 12a 54,000 / 12b 39,000; subtractions 5,500 each; 19a 48,500 / 19b 33,500; percentage **69.0722%**; 26b 42,900; 27b **1,850**; 29b **1,278**; 31 **778**; 38 1,500; 39/41 **722**; 50,000 -> 2,188; 81,000 -> 3,660; 90,000 -> 4,087.50 -> **4,088** | Match for all figures |

### Local / misc

| Check | Official rule (pinned source) | Hand calculation | Module result |
|---|---|---|---|
| MO Schedule PTE-BD | Form lines 1-9: line 8 = total Column C reduced by negatives but not below $0; line 9 = 20% of line 8 Column C | Col C 60,000 + 5,000 - 4,000 - 1,000 = 60,000 -> 20% = **12,000**; negative case 0 / 0 | Match |
| St. Louis E-1CR | Form lines 1-6: line 2 = 1% of line 1; line 5 = line 3 - line 4; line 6 = smaller of line 2 and line 5 | 40,000 -> 400; 2,500 - 600 = 1,900; credit **400** | Match |
| NM Form PTE | Form lines 1-46: line 9 = 4 - (5+6+7+8); 11 = 9 x 10; 13 = 11+12; 16 = 14 x 5.9%; 18 = 16-17; 21 = 19 x 5.9%; 24 = 22+23; 27 = 24-(25+26); 29 = 27 x 5.9%; 36 = sum 30-35; 37 = 18+21+29; 39 = 37+38; 40/44 = balance; 43 = 40+41+42; 46 = 44-45 | 212,000; 200,000; 50,000; 52,500; 1,770; 1,500; 295; 52,500; 51,000; 3,009; 800; 4,804; 4,004; 4,100 | All matched |
| NM CIT-1 map | 2025 CIT-1 page 2 line list 1, 1a, 1b, 2-39 (line 13 is the percentage) | 41 mapped keys checked against the page 2 text; all 41 boxes are unique | Key set matches the page 2 line list; no duplicate boxes |
| TX 05-169 map | 2025 Form 05-169 items 1-17 (no item 18 on this form) | 17 mapped keys match items 1-17; item 13 is a 4-digit decimal cell config; items 14-17 are 10-cell fields | Key set and cells match the map config; see LOW finding on item 14 rounding |
| Philadelphia SIT | Form line 12 "Multiply line 11 by .037400"; line 14/15a/15b | 17,500 - 1,500 = 16,000 x 3.74% = **598.40**; credit 1,000 -> **15a 401.60** | Match |
| Philadelphia Earnings | Form: resident half rates .037500/.037400, nonresident .034400/.034300, income-based **.01500**; line 6/9/12/15 = line 4/7/10/13 x normal rate **OR** line 5/8/11/14 x .015 if claiming income-based rate | Non-claim case: 40,000 x 3.75% = 1,500.00 and 40,000 x 3.74% = 1,496.00; total 2,996.00; less 1,000 and 500 -> 1,496.00 | Non-claim case matches; **income-based case mismatches the form** (see HIGH finding) |

## Mismatches found

1. **HIGH - Philadelphia Employee Earnings Tax: income-based rate formula and required inputs do not match the
   official form and instructions** (`taxora/state_pa_philadelphia.py`, lines 79-90).
   - The 2025 form prints: "6. Tax Due (Line 4 times .037500 **OR** Line 5 times .01500 if claiming Income-based
     rate)" (and the same for lines 9, 12 and 15). The 2025 instructions (p. 3, "Line 6 - Taxable Gross
     Compensation") say: "Residents enter Column A on Page 1, Line 4, **or use Line 5 if you are eligible for the
     low-Income rate**; Column B on Page 1, Line 7 or line 8 if eligible for Income-based rate. Non-residents use
     Column A on Page 1, Line 10 or Line 11 ...; Column B on Page 1, Line 13 or Line 14 ...". So a filer claiming the
     income-based rate puts the eligible compensation on line 5 (and line 8/11/14) **instead of** line 4 (line
     7/10/13), and the tax on line 6 is `line 5 x 1.5%`.
   - The module instead (a) refuses `line 5 > line 4` (`at_most(form, l, eligible, l[gross], ...)` at line 80), so a
     form-compliant return with line 4 blank and line 5 = 40,000 is refused with "line 4 gross taxable
     compensation"; and (b) computes a blended `(line 4 - line 5) x normal rate + line 5 x 1.5%` (lines 86-88),
     which is not on the form. Examples: a resident eligible filer with 40,000 of compensation enters line 5 =
     40,000 and leaves line 4 blank; the form gives 40,000 x 1.5% = **600.00**, but the module refuses. Under the
     form's literal OR rule, when line 5 is used line 6 is line 5 x 1.5% with no blend; the module's blend also
     gives a different answer whenever both boxes are populated: line 4 = 40,000 and line 5 = 10,000 returns
     30,000 x 3.75% + 10,000 x 1.5% = **1,275.00**, where the form's line 6 wording gives 10,000 x 1.5% = 150.00
     (and a form-compliant return would not put both amounts on the two lines). A nonresident with 20,000 Jan-Jun
     compensation enters line 11 = 20,000 and line 10 blank; the form gives 300.00, and the module refuses.
   - Fix: when `income_based_rate_claimed` is true, require lines 4, 7, 10 and 13 to be zero/blank (or at least do
     not use them), require lines 5/8/11/14 to be the compensation, and compute lines 6/9/12/15 = line 5/8/11/14 x
     0.015; when false, keep requiring lines 5/8/11/14 to be zero and compute line 4/7/10/13 x the normal rate.
     Update the docstring, the entry caption/table if it describes a blended rate, and
     `tests/test_state_locals_misc.py::PhiladelphiaTests::test_earnings_income_based_and_overpayment` (which
     currently asserts the blended 1,275 / 1,010 / 591 / 343 figures). Also check the total-of-bands limit
     (`lines 4/7/10/13 > line 3`) against the replacement convention.

2. **MEDIUM - Kansas K-41 computed interest rate has no pinned citation** (`taxora/state_ks_fiduciary.py`, lines
   48 and 244). The pinned 2025 K-41 booklet states penalty "at 1% per month ... maximum penalty is 24%" (confirmed)
   but for interest only says "interest ... from the due date of the return" and "See our website for interest
   rates". The module computes interest when whole months are given using `INTEREST_RATE_MONTH = 0.006667`
   (8% a year), a rate that is not in the pinned source. Fix: pin the official KDOR interest-rate notice for 2025
   and cite it, or make interest entered-only (with no computed rate).

3. **MEDIUM - Wisconsin Schedule NR and Schedule 2K-1 are unpinned, unmapped, and not marked unverified on the
   screen** (`taxora/state_wi_form2.py` lines 14, 155, 191; `taxora/entry_state_rows_extra_fid_c.py` lines 3 and
   15). The arithmetic was checked against the official 2025 I-052 (R. 7-25), I-021 (R. 7-25), I-121 and I-022
   instructions fetched from revenue.wi.gov with the web reader: Part II lines 3/4 rules, line 16 = lines 1 through
   8 minus line 9d plus/minus line 13 income/deductions in columns (d) and (e), and the column rules all match. But
   neither PDF is in `data/wi-2025-sources-sha256.json`, there are no print maps, and `UNVERIFIED = frozenset()` so
   the screens do not carry the unverified label that the project's source rule requires for rules not backed by a
   pinned copy (the module docstring does say "not pinned"). Fix: download and pin the two 2025 PDFs (with maps) when
   revenue.wi.gov becomes reachable, or mark these two screens/forms unverified in the module, entry rows and
   KNOWN_ISSUES.md.

4. **LOW - NC D-403 Part E loss clamping vs the Partners' Total column** (`taxora/state_nc_partnership.py` lines
   230 and 236). Part E line 24 is "Income attributable to North Carolina (Enter the amount from Part 4, Line 17)"
   and line 25 is "Tax due (Multiply line 24 by 4.25%)" per partner, with a Partners' Total column. The module
   computes `4.25% x max(line 17, 0)` per partner. If a partner's line 17 is a loss, the form's literal wording
   would give a negative product for that partner (and the total column would net it); the clamping is a plausible
   reading of "tax due" but is not stated on the form or in the D-403A pages checked (pp. 13-14). Confirm with NC DOR
   guidance or document the loss treatment in the docstring and add a test with a loss partner.

5. **LOW - OK 513-NR line 38 wording vs subtraction of line 37** (`taxora/state_ok_fiduciary.py` line 121). The
   form prints "38. Total of lines 32 through 37", but line 37 is "Any refunds or overpayment applied (amended
   return only)" (the instructions describe it as a refund previously received or overpayment previously applied).
   The module subtracts line 37 (`paid - 37b`), the same way the resident Form 513 function treats its line 33.
   That is the sensible reading, but it contradicts the literal "total of lines" wording; add a docstring note or
   verify against the Schedule 513-NR-X / 513-X worksheet.

6. **LOW - PA-40 Schedule C / NRH / G-L source editions** (`data/pa-2025-sources-sha256.json` note;
   `taxora/state_pa_schedules.py` lines 3-8). Those three forms are pinned from pa.gov's current files with
   revision marks "03-26" (Schedule C) and "03-24" (NRH, G-L); the 2025-folder URLs return 404 and the department's
   note says the current files are the ones posted for the 2025 return. The math and line captions match those
   files (G-L Example 2 matches exactly), but the coordinator should confirm that pa.gov's current 03-26/03-24
   revisions are the tax-year 2025 forms. Also documented but not mapped: Schedule C lines 37a-37j (only the line 37
   total is printed) and the G-L Section II source worksheet (typed sources, totals not computed).

7. **LOW - TX 05-169 item 14 rounding** (`taxora/state_tx_report.py` line 105; map `TX-05169`). The 2025 form labels
   item 14 "(Dollars and cents)", but `out["14"] = times(out["10"], out["13"])` rounds item 14 to whole dollars
   before item 15 is computed at 0.331%. This is pre-existing code rather than new in this pass, but the new map now
   prints it. Example: revenue 1,234,567 x 0.5000 = 617,283.50; the module returns 617,284. Item 15 is 2,043.21
   either way here, but a case can differ by a cent. Either document the whole-dollar rounding or carry cents on
   item 14.

8. **LOW - St. Louis E-1CR source edition note** (`taxora/state_mo_e1cr.py` lines 3-6). The pinned form is the
   city's single Rev 02/16 form with a blank year box (file name `stl-e1cr-2026.pdf`, posted for the 2026 filing
   season). The arithmetic and line captions match the form. Keep the docstring note and make sure
   docs/WHAT_IS_LEFT.md / KNOWN_ISSUES.md call out that the pinned file's revision is 02/16 with a blank year box.

## Limits

- Representative rules were checked per form (2-4 per form; one full worked example for the small forms), not
  every line of every module.
- Map checks verified file name, SHA-256 against the pin list and disk, key set, and unique boxes; rendered page
  coordinates were not re-viewed by this reviewer (previous workers reported viewing them and the test suite
  checks rendered text).
- The Wisconsin rules were read from the official revenue.wi.gov PDFs via the web reader because the shell
  download times out; those files are not pinned (finding 3).
- Not reviewed: the PA-41 main return and its other schedules; PA-40 Schedules A, B, D, E, J, O, SP, T and UE;
  NC D-400 and NC corporate returns; OH/NYC/NJ work (another reviewer's scope); TN/NH/AK/WA/MI; and all business
  returns outside the forms listed in the scope.
- No human preparer sign-off is recorded; no state return is filing-ready.
