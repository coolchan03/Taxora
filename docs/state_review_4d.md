# Independent verification review 4d: pass 4e fixes and new nonresident fiduciary schedules

Date: 2026-12-29
Reviewer: independent AI verifier (second-person check against the pinned 2025 official PDFs). This is not a preparer
sign-off and does not make any state return filing-ready.

Base: checkpoint `2b65c07d` on `main`. Other workers had uncommitted files in the worktree during this review
(KY 720 family, OH CAT/RITA, IL-1041/MN M2); those were not part of this review and were not touched.

Method: hashed each scope PDF on disk against its `data/<code>-2025-sources-sha256.json` pin, read the relevant
official pages, worked small examples by hand, then ran the modules with `TAXORA_STATES=1` and compared.

## 1. Source and pin check

All scope PDFs are on disk under `references/state-local/` and their SHA-256 values equal the pin lists:

| State | PDFs hashed and matched |
|---|---|
| NY | `nyc-2s_2025.pdf`, `nyc-2s_instr_2025.pdf`, `nyc-202_2025.pdf`, `nyc-202-instr_2025.pdf`, `nyc-202s_2025.pdf`, `nyc-202s-instr_2025.pdf`, `nyc-204_2025.pdf`, `nyc-204-instr_2025.pdf`, `nyc-2_2025.pdf`, `nyc-2-instr_2025.pdf` |
| NJ | `nj1065-2025.pdf`, `nj1065i-2025.pdf`, `njk1-2025.pdf`, `schedule-njhcc-2025.pdf`, `1040i.pdf` (2025 NJ-1040 booklet), `2210-2025.pdf` |
| OH | `cincinnati-business.pdf` |
| PA | `2025-phila-earnings.pdf` (only this form is pinned for the Earnings Tax in the PA pin list) |
| KS | `k-4125.pdf`, `k-41inst25.pdf` |
| WV | `it141.2025.pdf`, `it141.instructions.2025.pdf` |
| NM | `2025fid-1.pdf`, `2025fid-ins.pdf`, `2025fid-cr.pdf` |
| DE | `FID-TAX_2025.pdf`, `FID-TAX_2025_Instructions.pdf`, `FID-BEN_2025.pdf` |

MN/AL map checks used `US-MN/2025/m1lti-25.pdf`, `m1ma-25.pdf` and `US-AL/2025/25f40nr.pdf`, which are present.

## 2. Checks by item

### 2.1 New York City: NYC-2S loss and UBT `nol_loss`

| Check | Official rule | Hand result | Module result |
|---|---|---|---|
| NYC-2S line 11 loss | 2025 Instructions for Form NYC-2S p. 9: "LINE 11 - NET BUSINESS INCOME If line 11 is a loss, you may not use this form and must file using Form NYC-2." | `federal_taxable_income=-5000`, `gross_receipts=1000` must be refused | Refused: "Schedule B line 11 is a loss; a corporation with a loss must file Form NYC-2." Gain case 100,000 / 200,000 -> b11 100,000, b13 6,500, line 4 6,500; no `nol_loss` key. PASS |
| NYC-202S `nol_loss` | NYC-202S instructions Schedule A line 1: "If line 1 shows a net loss from business, this loss is the 2025 unincorporated business net operating loss." Line 1 is Schedule B line 6 before the Schedule A allowance/exemption. | Zero income -> no loss; net profit -8,000 -> 8,000 | `net_profit=0, gross_receipts=0` -> no `nol_loss`; `-8000` -> `8000.00` (`l3` = line 1 when line 1 <= 0). PASS |
| NYC-202 `nol_loss` | NYC-202 instructions p. 5: "LINE 10 - CURRENT YEAR'S UNINCORPORATED BUSINESS NET OPERATING LOSS If line 10 shows a net loss from business, this loss is the 2025 unincorporated business net operating loss." | Zero income -> no loss; business income -8,000 -> 8,000 | `business_income=0` -> no `nol_loss`; `-8000` -> `8000.00`. PASS for the exemption/allowance fix (see LOW finding 4 for a prior-year NOL deduction) |
| NYC-204 `nol_loss` | NYC-204 instructions: "LINE 10 - TOTAL BEFORE NOL DEDUCTIONS ... If line 10 shows a net loss from business, this loss is the 2025 unincorporated business net operating loss." | Zero income -> no loss; business income -8,000 -> 8,000 | `business_income=0` -> no `nol_loss`; `-8000` -> `8000.00`. PASS for the exemption/allowance fix (see LOW finding 4) |

### 2.2 New Jersey: NJ-1065, NJK-1, NJ-HCC

| Check | Official rule | Hand result | Module result |
|---|---|---|---|
| Omitted income line 4 | NJ-1065 has four income rows plus blank lines; a partnership with no guaranteed payments leaves line 4 blank (line 4 is "Guaranteed payments to partners"). | Income `{"1":"100000"}`, factor 0.5, one RI partner 100% -> line 4 zero, 22a 100,000, 22b 50,000 | `r("4")` = 0, `22a` 100000, `22b` 50000; no KeyError. PASS |
| Column K partner types | NJ-1065 instructions p. 11: "Column K: Complete column K only if you indicate at Schedule A, Part II, line 3 that the Share of Pass-Through Business Alternative Income Tax will be allocated to the partners. All partners must be individuals, trusts, or estates (RI, NR, PI, RT, NT, RE, or NE)." | RI + FC partners with `ptet_allocated_to_partners=True` must be refused | Refused: "column K is allowed only when every partner is an individual, trust or estate (codes RI, NR, PI, RT, NT, RE, NE)." PASS on the type gate itself; see MEDIUM finding 3 for PI |
| NJK-1 mixed-sign shares | Schedule NJK-1 Part I asks for both "Profit Sharing %" and "Loss Sharing %" (form p. 1); instructions p. 15 line 1: column A = partner's share of line 22 column A, column B = share of line 22 column B. | Profit share 60, loss share 40, total 1,000, NJ -1,000 -> 1a 600, 1b -400 | `1a` 600, `1b` -400. PASS (share chosen by each column's sign) |
| NJ-HCC part-year Part III | 2025 NJ-1040 booklet p. 41 (PDF p. 43), "Part-Year Residents": "Part III, Lines 1a, 2a, and 6. Multiply the number of individuals by the number of months you were a New Jersey resident. Do not multiply by 12." | Single, line 27 income 60,000, 6 resident months, 1 adult covered 2 months: p1_7 = 1,250 x 6/12 = 625; 3_1a = 6, 3_1b = 2, 3_1c = 4, 3_1d = 4 x 57.92 = 231.68; 3_6 = 6, 3_7 = 2, 3_8 = 4, 3_9 = 66.67%; 3_10 = 625 x 4/6 = 416.67; payment 417 | 3_1a 6, 3_1b 2, 3_1c 4, 3_1d 231.68, 3_6 6, 3_7 2, 3_8 4, 3_9 66.67, 3_10 416.67, 3_13 416.67, payment 417. PASS |

### 2.3 Cincinnati $10 threshold and Philadelphia Earnings income-based rate

| Check | Official rule | Hand result | Module result |
|---|---|---|---|
| Cincinnati due and refund threshold | 2025 Cincinnati business return p. 1 and p. 5 line instructions: line 11 "(Amounts less than $10.00 are not due)"; line 13 "(Amounts less than $10.00 will not be refunded)" | Tax 10.00 -> line 11 10.00; tax 9.99 -> line 11 0; overpayment 10 with refund 10 -> line 13 10.00; overpayment 10 with refund 9.99 must be refused | 10.00 / 10.00; 9.99 / 0; 10.00 / 10.00; 9.99 refused ("amounts less than $10 are not refunded"). PASS |
| Philadelphia Earnings income-based rate | 2025 form p. 1: "6. Tax Due (Line 4 times .037500 OR Line 5 times .01500 if claiming Income-based rate)"; same wording for lines 9 (7/.037400 OR 8/.01500), 12 (10/.034400 OR 11/.01500) and 15 (13/.034300 OR 14/.01500) | Resident 40,000 on line 5 (line 4 blank), claim flagged -> line 6 = 600.00; resident 40,000 on line 4, no claim -> 1,500.00; lines 4 and 5 both present with claim -> refused; line 5 50,000 > line 3 40,000 -> refused; line 5 present without claim -> refused | 600.00 (line 16 600.00, line 18 600.00); 1,500.00; refused "lines 4, 7, 10 and 13 must be zero when the income-based rate is claimed"; refused "lines 5, 8, 11 and 14 cannot add to more than line 3"; refused "used only when income_based_rate_claimed is true". PASS |

### 2.4 Kansas K-41: interest, Parts II-IV and nonresident computation

| Check | Official rule | Hand result | Module result |
|---|---|---|---|
| Line 21 interest | K-41 instructions p. 2 refers to the website: "See our website for interest rates" (no rate printed); penalty is 1% per month, maximum 24% (booklet) | `interest_months=2` must not be computed from an assumed rate; entered `interest="37"` with `penalty_months=2` and line 20 underpayment 2,758 -> line 22 = 55 | `interest_months=2` refused: "the pinned 2025 booklet does not print an interest rate (it refers to KDOR's website); enter the interest amount." Entered case: 20 = 2758, 21 = 37, 22 = 55, 23 = 2850. PASS |
| Part II | Instructions p. 6: line 27 modification is allocated by Column C percentage; line (i) charitable, line (j) fiduciary; "To determine each individual's and the fiduciary's share ... multiply the amount on line 27, Part I, by the percentage in Column C." | Modification 10,000; resident 30%, nonresident 20%, charitable 10% -> 3,000 / 2,000 / 1,000; fiduciary 40% = 4,000 | nonresident_percent 20, resident_percent 30, charitable_amount 1,000, fiduciary_percent 40, fiduciary_amount 4,000, total 10,000. PASS |
| Part III | Instructions p. 6: Column D = each Column C entry x "the fiduciary's percentage of the Kansas fiduciary adjustment as shown in Part II"; undistributed Kansas capital gain goes on line 31 Column D; line 47D exemption = federal exemption x line 44D / line 44B; lines 50C = total nonresident beneficiary percentages, 51C = 49C x 50C. Form p. 3 line 49D goes to page 1 line 1 (instructions p. 3). | Rows (total / Kansas): 28 (10,000 / 5,000), 29 (5,000 / 2,000), 34 (15,000 / 3,000), 39 (4,000 / 2,000), 40 (1,000 / 500), 45 (8,000 / 4,000); fiduciary 50%, federal exemption 600, undistributed capital gain 1,000, nonresident beneficiary 20%: 36 = 30,000/10,000/6,000; 43 = 5,000/2,500/1,250; 44 = 25,000/7,500/4,750; 47 = 600/0/114; 48 = 8,600/4,000/2,114; 49 = 16,400/3,500/2,636; 50C 20; 51C 700 | 36b 30000, 36c 10000, 36d 6000; 43b 5000, 43c 2500, 43d 1250; 44b 25000, 44c 7500, 44d 4750; 47b 600, 47c 0, 47d 114; 48b 8600, 48c 4000, 48d 2114; 49b 16400, 49c 3500, 49d 2636; 50c 20, 51c 700. PASS |
| Part IV | Form p. 4 / instructions p. 7: Column D = Column C x line 49 Column C; Column E = Column D x 2.5%; Column E total goes to page 1 line 6 | 20% and 30% of 3,500 -> 700 and 1,050; tax 17.5 -> 18 and 26.25 -> 26; total 44 | rows 700/18 and 1,050/26; total_tax 44. PASS |
| Nonresident K-41 | Instructions p. 3: nonresident line 1 = Part III line 49 column D; line 2 = 0 (no modification); form p. 1 lines 6-7 add nonresident beneficiary tax | Line 1 2,636; 5.2% of 2,636 = 137.07 -> 137; line 6 44; line 7 and payable 181 | 1 = 2636, 2 = 0, 3 = 2636, 4 = 137, 6 = 44, 7 = 181, 11/20/23 = 181, 24 = 0. Resident with P2/P4: line 2 4,000, line 4 1,252 (24,000: 1,196 + 1,000 x 5.58%), line 6 44, line 7 1,296. PASS |

### 2.5 Nonresident fiduciary schedules: WV, NM, DE

| Check | Official rule | Hand result | Module result |
|---|---|---|---|
| WV Schedule NR Part I | IT-141 instructions pp. 6-7, form pp. 4-5: lines 1-8 income, 10-15B deductions, 16 total, 17 = 9 - 16, 18 column II = line 18 column I x (line 17 column II / line 17 column I), 21 federal exemption in both columns, 22 = 18-21, 23 = 17 - 22 | Federal 60,000 / WV 20,000; deductions 2,000 / 1,000; distributions 12,000; exemption 600; line 24 51,000: 17 = 58,000/19,000; 18II = 12,000 x 19/58 = 3,931.03 -> 3,931; 23 = 45,400/14,469; 25 = 1,654 (1,165.50 + 5,000 x 4.44% = 1,387.50 for 45,000; 51,000 -> 1,653.90 -> 1,654); 26 = 14,469/45,400 = 0.3187; 27 = 527 | 9i/9ii 60000/20000; 16i/16ii 2000/1000; 17i/17ii 58000/19000; 18ii 3931; 23i/23ii 45400/14469; 24 51000; 25 1654; 26 0.3187; 27 527. PASS (rounding note 7) |
| WV IT-141 integration | IT-141 line 4 = page 1 taxable income; line 5 = Schedule NR line 27 when Schedule NR line 24 equals page 1 line 4 (instructions pp. 4, 7; form p. 1) | Line 4 51,000, line 5 527 | 4 = 51000, 5 = 527. Refuses mismatched Schedule NR line 24/tax/tax-percentage per code lines 157-163. PASS |
| NM FID-B Schedule 1 | Instructions pp. 16-17: column 3 = gross - related expenses; column 4 allocation; lines 1-2 allocated to NM if domiciled; line 4/5 require allocation; line 6 net business/farm income (x Schedule 2 line 5 when apportioned); line 7 allocated if domiciled or NM-source; line 8a = line 8 col 4 / col 3; lines 9-11 col 4 = col 3 x 8a; line 16 = line 15 col 4 / col 3 to four decimals, not below zero and capped at 100% when allocating losses out of NM | Domiciled; line 2 gross 10,000 (net 10,000, NM 10,000), line 6 gross 50,000 NM 30,000; deductions 600 / 5,000 / 1,000 -> 8 = 60,000/40,000; 8a 66.6667%; 12 = 6,600/4,400; 13 = 53,400/35,600; 16 66.6667% | 8_3 60000, 8_4 40000, 8a 66.6667, 12 6600/4400, 13 53400/35600, 16 66.6667. PASS; see MEDIUM finding 1 for the loss-out-of-NM cap |
| NM FID-B Schedule 2 | Instructions pp. 18-20: evenly weighted property/payroll/sales factors, each rounded to four decimals; line 4 total, line 4a count, line 5 = line 4 / count; single sales factor only for an electing manufacturer or headquarters operation, and a factor may otherwise be dropped only when insignificant (Exclusion 3) or not fairly representative | Property 250k/1M = 25.0000%; payroll 100k/500k = 20.0000%; sales 1.2M/2M = 60.0000% -> 4 = 105.0000, 4a = 3, 5 = 35.0000% | 1 25.0000, 2 20.0000, 3 60.0000, 4 105.0000, 4a 3, 5 35.0000. PASS for the three-factor case; see MEDIUM finding 2 for subsets |
| NM FID-CR | Form p. 1 lists 17 non-refundable codes (A01, A02, A04, A05, A07, F02, G01, G05, H02, J01, L01, P01, R01, R02, S01, S02, S03) and 10 refundable codes (C03, C04, F01, F03, F04, G03, R03, S04, S05, T02); line A = sum column C <= FID-1 line 9 less line 10; line B = sum column D; line A goes to FID-1 line 11 and line B to FID-1 line 34 (FID-CR form p. 1; FID-1 form p. 2 lines 11 and 34) | A01 applied 500 + C03 refundable 200, tax_available 1,000 -> A 500, B 200; A01 in column D refused; A 1,100 > 1,000 refused | `A` 500, `B` 200; non-refundable column D refused; line A over tax available refused; code sets equal the form lists. PASS (see note 8 on the instructions PDF saying line 24) |
| NM FID-D | Instructions pp. 35-39, form p. 5: up to 50 rows on paper (51+ must file electronically); line 4 resident N/R; line 5 withholding required Y/N (N requires line 6 reason code 1-11); line 7 beneficiary share of allocable net income (total = FID-1 line 13); line 8 withholding; line 9 composite tax (total = FID-1 line 21); Table T2 p. 39 codes 1-11 (code 10 < $100, code 11 composite return) | Three rows: N/Y 30,000 (withholding 1,770), N/N code 2 10,000, R/N code 1 5,000; allocable 45,000, composite 0 -> totals 45,000 / 1,770 / 0; 51 rows refused | rows stored as given; totals 45000 / 1770 / 0; 51 rows refused ("51 or more beneficiaries require electronic filing"); R with Y refused; N without reason code refused; codes 1-11 accepted. PASS |
| DE FID-BEN | FID-TAX instructions p. 3: lines 1-3 beneficiary's share of trust income; nonresident lines 4-11 amounts derived from Delaware sources; form p. 1 captions: federal DNI, additions, subtractions, Delaware-source business/capital/other/partnership/estate-trust/rent-royalty/S-corp/farm items, credits/payments/refunds lines 12-16 | 10,000 DNI + 200 - 100; line 4 3,000; line 5 -500; credits 50; payments 75; Delaware-source sum 2,500 | 1 10000, 2 200, 3 100, 4 3000, 5 -500, 12 50, 14 75, `delaware_source_total` 2500 (helper not a printed line, documented). PASS (rounding note 7) |
| DE Schedule C and FID-TAX line 6 | FID-TAX form p. 2 Schedule C: line 2 amount from Schedule B col A, line 3 DE-source amount (information only), line 4 share of modifications, line 5 = line 2 plus/minus line 4, line 6 dates, line 7 percent non-residency = days outside / 365 to four decimals, line 8 = line 5 x line 7, line 9 = total line 8; instructions p. 2: line 9 enters page 1 line 6; line 7 page 1 = line 4 +/- line 5 - line 6 | DNI share 10,000, modification -500 -> line 5 9,500; 183 days -> 183/365 = 50.1370%; line 8 = 9,500 x 50.1370% = 4,763.015 -> 4,763; line 9 4,763; FID-TAX: line 4 50,000, line 6 4,763, line 7 45,237, line 8 2,124 (1,001 + 5.55% x 20,237 = 2,124.15) | Schedule C: 9 = 4763, row percent 50.1370, deduction 4763; FID-TAX: 4 50000, 6 4763, 7 45237, 8 2124. PASS (see LOW finding 6 for eligibility) |

### 2.6 Wisconsin labels and MN/AL maps

| Check | Official/expected result | Observed |
|---|---|---|
| WI screens | WI Form 2 Schedule NR and Schedule 2K-1 rules were read from official revenue.wi.gov pages; PDFs are not pinned and there are no maps, so both screens should be labeled unverified | `entry_states.FORMS["WI Form 2 Schedule NR"].label` and `["Form 2 Schedule 2K-1"]` both start with "UNVERIFIED"; `state_wi_form2.py` docstring says "unverified (not pinned)"; no WI pins/maps. PASS on the label; see LOW finding 5 on the label wording |
| MN-LTI map | Lower-case line keys; values print on the kept page | Fresh sample (premiums 3,000/2,500 and 400, medical deduction 2,100) prints 3000, 2500, 1050, 1950, 488, 100, 400, 200 on 1 page. PASS |
| MN-MA map | Lower-case keys; only page 1 printed | Sample 65,000 / 70,000 prints 65000 and 70000 on 1 page. PASS |
| AL-40NR map | Lower-case keys; pages 1-2 only | MFS sample wages 48,000 / 36,000, withholding 900 prints 48000, 36000, 900 on 2 pages. PASS |

Focused test run with `TAXORA_STATES=1` (`test_map_key_case.py`, `test_state_fiduciary_nr.py`,
`test_state_nyc_business.py`, `test_state_nj_missing.py`, `test_state_oh_missing.py`,
`test_state_locals_misc.py`, `test_state_fiduciary_ks_de_wv_nm.py`, `test_state_fiduciary_pa_mo_ok_wi.py`):
157 passed, 360 subtests passed. `tests/test_map_key_case.py` alone: 6 passed.

## 3. Mismatches found

1. **MEDIUM - NM FID-B Schedule 1 caps at 100% in the wrong loss case**
   (`taxora/state_nm_fiduciary.py`, `compute_fid_b_schedule1`, flags `any_nm_negative` at lines 377, 415, 420, 451
   and cap at line 462). Instructions p. 17: "The percentage cannot be less than zero. If you are allocating or
   apportioning losses out of New Mexico, the percentage may not exceed 100%." Hand example: line 1 gross 1,000, NM
   1,000; line 5 gross -500, NM 0 (the loss is left outside New Mexico) -> line 8 column 3 = 500, column 4 = 1,000,
   so line 16 must be capped at **100.0000%**. The module returns **200.0000%** because `any_nm_negative` is set only
   when a column 4 amount is negative (a loss allocated *into* New Mexico), not when a loss is allocated out of New
   Mexico. Fix: cap line 16 at 100% whenever line 15 column 4 exceeds line 15 column 3 (or when any loss line has
   column 4 greater than column 3), and add loss-in/loss-out tests.

2. **MEDIUM - NM FID-B Schedule 2 accepts single-factor or dropped-factor apportionment without the required
   election or insignificance test** (`taxora/state_nm_fiduciary.py`, `compute_fid_b_schedule2`, lines 313-322).
   Instructions pp. 18-19 require the evenly weighted three-factor formula, allow a single sales factor only for a
   qualifying manufacturer or headquarters operation after written election (Exclusions 1-2), and allow dropping a
   factor only when it is insignificant (denominator less than 3% of net income) or the three-factor formula does not
   fairly represent the business (Exclusion 3). Hand example: property 250,000/1,000,000, payroll 100,000/500,000,
   sales 1,200,000/2,000,000 with `factors=("sales",)` returns **60.0000%** (12.6 points above the correct 35.0000%)
   with no election or insignificance check. Fix: require an explicit supported election flag/document for a sales-only
   or other subset, or refuse dropped factors unless the 3% insignificance test or an election reason is given; add
   refusal tests.

3. **MEDIUM - NJ-1065 refuses valid partner code PI (part-year resident individual)**
   (`taxora/state_nj_1065.py`, `_code` lines 122-125; `allowed_k` line 260). NJ-1065 instructions p. 10 list
   "PI - Part-Year Resident Individual" as a Column A partner code, and p. 11 lists PI among the codes allowed for
   Column K ("All partners must be individuals, trusts, or estates (RI, NR, PI, RT, NT, RE, or NE)"). The module
   refuses any PI partner ("part-year resident code PI is refused: use RI or NR for the partner's status at year
   end"), so a partnership with a part-year resident individual partner cannot be entered and the Column K allowed set
   can never actually include PI. This predates pass 4e (review 4b noted the refusal without listing it). Fix: accept
   PI (with the same individual treatment as RI/NR or a documented residency rule) and test a PI partner with and
   without Column K.

4. **LOW - NYC-202/204 `nol_loss` includes a prior-year NOL deduction**
   (`taxora/state_ny_business.py`, lines 427 and 502). The official instructions define the current-year UBT NOL as
   line 10 (202: "LINE 10 - CURRENT YEAR'S UNINCORPORATED BUSINESS NET OPERATING LOSS"; 204: "LINE 10 - TOTAL BEFORE
   NOL DEDUCTIONS"). The module reports `-l14`, and `l14` is after line 11 (`nol_deduction`). Hand example:
   `compute_nyc_202(business_income="-8000", nol_deduction="1000")` returns line 10 -8,000 but `nol_loss` 9,000.
   With no prior NOL deduction the value equals line 10 (8,000); zero income gives no `nol_loss`. NYC-202S is correct
   (line 361 uses line 1 via `l3`). Fix: base `nol_loss` on `l10` for 202/204, or refuse a prior-year NOL deduction
   that increases a current-year loss.

5. **LOW - Wisconsin screens show the wrong unverified reason** (`taxora/entry_states.py` lines 67-68 vs
   `taxora/entry_state_rows_extra_fid_c.py`). The shared `UNVERIFIED_LABEL` says "built from third-party copies of
   the form because the official site refused access", which is true for MI but not for WI: the WI Schedule NR and
   2K-1 rules were read from official revenue.wi.gov pages and only the PDF download timed out (no pins or maps). The
   unverified flag is correct; the reason text is misleading. Fix: a form-specific label or reason string for the two
   WI rows.

6. **LOW - DE Schedule C accepts any `days_outside` without a nonresident eligibility gate or temporary-absence
   refusal** (`taxora/state_de_fiduciary.py`, `compute_de_schedule_c`, lines 195-235). FID-TAX instructions p. 2:
   "A non-resident individual means an individual who (1) is not domiciled in this State, and (2) does not maintain
   an abode in this State, at which he resides an aggregate of 183 days or more during the taxable year", and "A
   beneficiary is not a non-resident or a part-year non-resident due to a temporary or seasonal absence." The module
   takes days outside 0-365 and computes the percentage without asking for residency status; a resident with 183
   vacation days entered would receive a 50.1370% deduction. Fix: require an explicit nonresident/part-year flag and
   refuse temporary-absence or zero-day cases.

7. **LOW - whole-dollar rounding in new DE/WV lines where the forms print cents and the instructions give no
   rounding rule** (`taxora/state_de_fid_ben.py` line 58; `taxora/state_de_fiduciary.py` line 231;
   `taxora/state_wv_fiduciary.py` lines 256, 266, 272). The DE FID-BEN and FID-TAX forms show `.00` boxes (16 and 61
   respectively) and the WV IT-141 shows 98 `.00` boxes; the pinned DE and WV IT-141 instructions state no rounding
   rule. This matches the existing DE/WV sibling-module convention and their tests, but the owner should confirm
   whether whole-dollar rounding is intended or cents should be carried.

8. **LOW / documentation conflict - NM FID-CR refundable credit line** (not a code defect). NM FID-CR instructions
   p. 21 say to transfer line B to "line 24 of the FID return", while the FID-CR form p. 1 and FID-1 form p. 2 line
   34 both say line 34. The module docstring follows the forms (line 34); a note in KNOWN_ISSUES.md would avoid
   confusion.

9. **LOW - Kansas K-41 does not cross-check Part III `fiduciary_percent` against Part II line (j)**
   (`taxora/state_ks_fiduciary.py`, `compute_k41` line 176, `compute_k41_part3` line 400). Instructions p. 6 say
   Column D uses "the fiduciary's percentage of the Kansas fiduciary adjustment as shown in Part II". A resident
   call with `part2` (fiduciary 40%) and `part3` (fiduciary 50%) is accepted and returns line 2 4,000 / line 6 44 /
   line 7 1,296 with no warning. Part III column D is caller-supplied; when both `part2` and `part3` are passed (or
   for a nonresident return where 49D drives line 1), check that the percentages match (or accept `part2` into
   `part3`).

## 4. Limits

- Representative checks only; each area was verified on the specific lines/paths shown, not every line of every
  module. FID-B Schedule 1 lines 14-15 (lump-sum distributions) were not exercised because the instructions do not
  describe how line 15 combines the special line 14 columns; the module adds line 14 column 2 to column 3 and its
  `nm` (default = column 2) to column 4. Worth confirming before a lump-sum case is relied on.
- Pins were hashed only for the scope PDFs listed in section 1, not every pin in each state pin file.
- Map coordinates were not re-rendered and viewed here; map checks used the map JSON keys and rendered PDF text
  extraction (MN-LTI, MN-MA, AL-40NR) plus the existing render tests.
- Not checked: NYC-2 Schedule C Part 2, Schedule D and Forms NYC-2.1-2.5; NJ schedules A/O/L, composite returns and
  PTE-100 interaction; KS K-41V/K-18; WV Schedule SB; DE nonresident sourcing on FID-TAX (still refused by design);
  WI Schedule NR/2K-1 arithmetic (only the label/entry-row check; arithmetic was covered by review 4c); MN/AL
  calculation rules (only map printing); concurrent uncommitted work by other workers.
- No human preparer sign-off is recorded; no state return is filing-ready.

## 5. Highest-priority fixes

1. NM FID-B Schedule 1 line 16 cap trigger (finding 1) - silent overstatement of the New Mexico percentage.
2. NM FID-B Schedule 2 election/insignificance gate for factor subsets (finding 2) - wrong apportionment accepted.
3. NJ-1065 PI partner code refusal (finding 3) - valid 2025 code cannot be entered.
4. NYC-202/204 `nol_loss` based on line 10 rather than line 14 (finding 4).
5. WI unverified label reason (finding 5), DE Schedule C residency gate (finding 6), rounding decisions (finding 7),
   KS Part II/III percentage cross-check (finding 9).
