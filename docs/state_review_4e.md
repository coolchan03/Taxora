# Independent state rule review 4e: legacy high-population individual returns

Date: 2026-12-29
Reviewer: independent AI subagent (second-person check against the pinned 2025 official PDFs).
Checkpoint: `2b65c07d` on `main`. This is an AI review, **not a preparer sign-off**, and it does not make any return filing-ready.

Scope: a sample of the highest-population individual state modules built in earlier passes:
California 540 (`state_ca_540.py`), New York IT-201/IT-203 (`state_ny_it201.py`, `state_ny_it203.py`),
Illinois IL-1040 (`state_il_il1040.py`), Massachusetts Form 1 (`state_ma_form1.py`), New Jersey NJ-1040
(`state_nj_nj1040.py`), Pennsylvania PA-40 (`state_pa_pa40.py`), Georgia Form 500 (`state_ga_form500.py`),
Virginia Form 760 (`state_va_form760.py`), North Carolina D-400 (`state_nc_d400.py`) and Ohio IT 1040
(`state_oh_it1040.py`).

## Sources on disk

| State | Pin file entries | Pinned PDFs present under references/state-local | Files used here |
|---|---:|---|---|
| CA | 26 | none (no US-CA folder on disk) | skipped |
| NY | 41 | yes (`US-NY/2025`) | it201i_2025.pdf, it203i_2025.pdf, it203_2025_fill_in.pdf |
| IL | 20 | yes (`US-IL/2025`) | il-1040-instr.pdf, il-1040-schedule-nr.pdf/.instr, il-1040-schedule-il-e-eic.pdf/.instr, il-1040-schedule-icr.pdf/.instr |
| MA | 24 | none (no US-MA folder on disk) | skipped |
| NJ | 22 | yes (`US-NJ/2025`) | 1040i.pdf |
| PA | 33 | yes (`US-PA/2025`) | 2025_pa-40in.pdf, 2025_pa-40sp.pdf |
| GA | 9 | yes (`US-GA/2025`) | it511.pdf |
| VA | 25 | yes (`US-VA/2025`) | 2025-760-instructions.pdf |
| NC | 16 | yes (`US-NC/2025`) | d401i.pdf |
| OH | 42 | yes (`US-OH/2025`) | it1040-booklet.pdf |

CA and MA were skipped as instructed because their pinned PDFs are not present on disk. Their pin lists exist
(`data/ca-2025-sources-sha256.json`, `data/ma-2025-sources-sha256.json`) but no PDF under
`references/state-local/US-CA/` or `US-MA/` could be opened to check the rules.

Method: read each rule in the official PDF (page cited), work a small example by hand, and run the module with
`TAXORA_STATES=1`. No code or data was changed by this review. Full test suite was not run.

## Hand checks

### New York — IT-201 and IT-203

| # | Official rule (file, page) | Hand calculation | Module result | Result |
|---|---|---|---|---|
| 1 | IT-201 standard deduction table (`it201i_2025.pdf` p. 11): 8,000 single/MFS; 16,050 joint/QW; 11,200 HOH; 3,100 single claimed as dependent | Code `_STANDARD` and `compute_it201` line 211 use 8,000 / 16,050 / 11,200 and 3,100 | same | match |
| 2 | State rate schedule (`it201i_2025.pdf` p. 33): single 4% to 8,500; 4.5% to 11,700; 5.25% to 13,900; 5.5% to 80,650; 6% to 215,400; 6.85% to 1,077,550; 9.65% to 5,000,000; 10.3% to 25,000,000; 10.9% above. Joint and HOH columns read the same page | Every bracket base/rate compared with `_SINGLE`, `_JOINT`, `_HOH` | same | match |
| 3 | Tax computation over $107,650 (`it201i_2025.pdf` pp. 34-38): worksheet 2 joint recapture 333 / incremental 807 over $161,550; worksheet 3 1,140 / 2,747 over $323,200; 3,887 / 60,350 over $2,155,350; 64,237 / 32,500 over $5,000,000; single 568 / 1,831 over $215,400, 2,399 / 30,172 over $1,077,550, 32,571 / 32,500 over $5,000,000; HOH 787 / 2,289 over $269,300, 3,076 / 45,261 over $1,616,450, 48,337 / 32,500 over $5,000,000. Worksheet 1 phase-in: 5.5% joint / 6% others, ratio 4 decimals, stop at AGI $157,650 | Joint AGI 300,000, taxable 250,000: schedule tax 13,860 + 333 + 807 × min(50,000, 138,450)/50,000 = **15,000**. Single AGI 120,000, taxable 100,000: schedule 5,432; flat 6,000; excess 568 × 0.2470 = 140.30 -> **5,572** | 15,000; 5,572 | match |
| 4 | Household credit table 1 single (`it201i_2025.pdf` p. 12): 75 / 60 / 50 / 45 / 40 / 20 for AGI up to 5,000 / 6,000 / 7,000 / 20,000 / 25,000 / 28,000. Table 2 joint first two rows also read (90, 105, ... 15; 75, 90, ... 15) | AGI 6,500 single -> 50 | 50 | match |
| 5 | Dependent exemption is $1,000 per dependent (`it201i_2025.pdf` p. 11) | 2 dependents -> 2,000 | line 36 = 1,000 × dependents | match |
| 6 | NYC tax rate schedule (`it201i_2025.pdf` p. 40): single/MFS 3.078% to 12,000, 369 + 3.762% to 25,000, 858 + 3.819% to 50,000, 1,813 + 3.876% over 50,000; joint 21,600 / 45,000 / 90,000 with 665 / 1,545 / 3,264; HOH 14,400 / 30,000 / 60,000 with 443 / 1,030 / 2,176 | All three tables compared with `_CITY` | same | match (schedule only; see limits on the NYC tax table) |
| 7 | NYC school tax credit (`it201i_2025.pdf` p. 20): $63 single/MFS/HOH, $125 joint/QW, income <= $250,000; rate reduction credit (`it201i_2025.pdf` p. 21): 0.171% of NYC taxable income to 12,000 / 21,600 / 14,400, then 21 / 37 / 25 plus 0.228% of the excess, income <= $500,000 | Single NYC taxable 40,000 -> 21 + 28,000 × 0.00228 = 84.84 -> 85 | code lines 69/69a formulas match; 69a gives 85 | match |
| 8 | IT-203 standard deduction table and $1,000 dependent exemption (`it203i_2025.pdf` p. 19); line 32 = line 31 Federal amount column (`it203_2025_fill_in.pdf` p. 2); line 38 tax uses line 32 and line 37 (`it203i_2025.pdf` p. 19); line 45 = NY column line 31 / Federal column line 31 rounded 4 decimals (p. 21); lines 36/37 = line 34 - line 35 (`it203i_2025.pdf` p. 19) | Federal AGI 60,000, NY source 30,000: line 32 60,000; line 33 8,000; line 34 52,000; line 37 52,000; line 38 table row 52,000-52,050 (midpoint 52,025) = 600 + 38,125 × 5.5% = 2,696.88 -> **2,697**; line 45 **0.5000**; line 46 2,697 × 0.5 = 1,348.5 -> **1,349** | 2,697; 0.5000; 1,349 | match |
| 9 | NYC household credit table 6 MFS (`it201i_2025.pdf` p. 14): 15,000 -> 15/30/45/60/75/90/105/15; 17,500 -> 13/25/38/50/63/75/88/13; 20,000 -> 8/15/23/30/38/45/53/8; 22,500 -> 5/10/15/20/25/30/35/5 | Compared with `city_household_credit` MFS rows | same | match |

### Illinois — IL-1040

| # | Official rule (file, page) | Hand calculation | Module result | Result |
|---|---|---|---|---|
| 1 | 4.95% rate and $2,850 personal exemption; no exemption allowance when federal AGI exceeds $500,000 joint / $250,000 others (`il-1040-instr.pdf` p. 1, p. 8) | Single AGI 60,000: line 9 60,000; line 10 2,850; line 11 57,150; line 12 57,150 × 4.95% = 2,828.925 -> **2,829** | 60,000; 2,850; 57,150; 2,829 | match |
| 2 | Schedule NR lines 46-52 (`il-1040-schedule-nr.pdf` p. 2): 46 = Illinois base income; 47 = Form IL-1040 line 9; 48 = line 46 / line 47 rounded to three decimals, 1.000 if line 46 is greater; 50 = line 49 exemption × line 48; 51 = 46 - 50; 52 = 51 × 4.95% | 46 = 50,000; 47 = 80,000 -> 0.625; exemption 2,850 × 0.625 = 1,781.25 -> **1,781**; 51 = 48,219; 52 = 2,386.84 -> **2,387** | `schedule_nr` rounds 0.001, caps at 1.000, multiplies line 10, uses 4.95% | match |
| 3 | Schedule IL-E/EITC Step 4 line 7 = 20% of federal EIC (line 6); line 9 = line 7 × Schedule NR line 48; Step 5 line 12 = 40% of line 11 when a dependent child is under 12 (`il-1040-schedule-il-e-eic.pdf` pp. 2-3) | Federal EIC 1,000, under-12 child: line 7 200; line 9 200; line 12 80 | 200; 200; 80 | match |
| 4 | Schedule ICR property tax credit: line 4g = line 4f × 5%; credits cannot exceed tax; property and K-12 credits not allowed above AGI $500,000 joint / $250,000 others (`il-1040-schedule-icr.pdf` p. 1; `il-1040-schedule-icr-instr.pdf` p. 1) | Property tax 4,000, business portion 1,000 -> 4f 3,000; 4g **150**; line 3 tax 1,000 -> line 5 150 | 150 | match |

### New Jersey — NJ-1040

| # | Official rule (file, page) | Hand calculation | Module result | Result |
|---|---|---|---|---|
| 1 | Tax Rate Schedules (`1040i.pdf` p. 63): Table A single/MFS 1.4% to 20,000; 1.75% - 70; 3.5% - 682.50; 5.525% - 1,492.50; 6.37% - 2,126.25; 8.97% - 15,126.25; 10.75% - 32,926.25. Table B joint/HOH/QW 1.4% to 20,000; 1.75% - 70; 2.45% - 420; 3.5% - 1,154.50; 5.525% - 2,775; 6.37% - 4,042.50; 8.97% - 17,042.50; 10.75% - 34,842.50 | Every band/rate/subtraction compared with `_A` and `_B` | same | match |
| 2 | Tax Table method and example (`1040i.pdf` p. 54): taxable income 39,875 joint -> $628; $50 rows, midpoint 39,875 | Single 39,875 -> 39,875 × 3.5% - 682.50 = 713.125 -> **713**; joint **628** | 713; 628 | match |
| 3 | Pension/retirement exclusion chart (`1040i.pdf` p. 20): maximum $100,000 joint / $75,000 single, HOH, QW / $50,000 MFS up to $100,000 income; 50% / 37.5% / 25% for $100,001-$125,000; 25% / 18.75% / 12.5% for $125,001-$150,000; part-year maximum prorated only when whole-year income is $0-$100,000 | Single 100,000 -> 75,000; joint 125,000 -> 40,000; MFS 150,000 -> 10,000; HOH 150,001 -> 0 | 75,000; 40,000; 10,000; 0 | match |
| 4 | Excess contributions caps (`1040i.pdf` p. 44): UI/WF/SWF $184.02; DI $380.42; FLI $545.82 | Contributions 184.02 + 100 -> 100 excess; 300 + 300 -> 54 excess | 100; 54 | match |
| 5 | Property tax deduction/credit (Worksheet H, `1040i.pdf` p. 29 and p. 31): deduction capped at $15,000 ($7,500 MFS); if the deduction saves less than $50 ($25 MFS) the credit is $50 ($25 MFS) | Single, taxable 59,000, property tax 9,000 -> deduction 9,000 (tax 1,271); property tax 300 -> $50 credit | matches | match |
| 6 | EIC = 40% of federal EIC, or $260 under the age exception (`1040i.pdf` p. 44); child tax credit $1,000 / 800 / 600 / 400 / 200 by taxable income (`1040i.pdf` p. 44) | Federal EIC 1,000 -> 400; one child under 6 with taxable 39,000 -> 800 | 400; 800 | match |
| 7 | **Filing threshold is not a zero-tax rule.** Filing requirement page (`1040i.pdf` p. 3 and p. 20): return required when line 29 exceeds $10,000 single/MFS or $20,000 others. Line 43 instructions (`1040i.pdf` p. 31): if line 42 is under $100,000 use the Tax Table. Tax Table (`1040i.pdf` p. 55): single tax 112 at 8,000-8,050 and 126 at 9,000-9,050 | Single wages 9,000: line 29 9,000; exemption 1,000; line 39 = line 42 = 8,000; table row 8,000-8,050 -> **112**. Single wages 10,000: line 42 = 9,000; table row 9,000-9,050 -> **126** | `compute_nj1040(filing_status="single", wages="9000")` gives line 42 8,000 and line 43 **0**; wages 10,000 gives line 42 9,000 and line 43 **0** (test `tests/test_state_nj_nj1040.py` line 54 asserts 0) | **MISMATCH** |

### Pennsylvania — PA-40

| # | Official rule (file, page) | Hand calculation | Module result | Result |
|---|---|---|---|---|
| 1 | Tax rate 3.07% (`2025_pa-40in.pdf` p. 1) | Wages 50,000 + interest 1,000, no deductions: line 11 51,000; 51,000 × 3.07% = 1,565.70 -> **1,566**; withholding 2,000 -> overpayment **434** | 51,000; 1,566; 434 | match |
| 2 | Schedule SP Eligibility Income Tables (`2025_pa-40sp.pdf` p. 6): Table 1 unmarried $6,500 + $9,500 per dependent child; Table 2 married $13,000 + $9,500 per child; 100% then 90%, 80% ... 10% in $250 steps | Single, eligibility income 6,750 -> 90%; tax 1,000 -> **900**. Married with 1 child, 22,750 -> 100% + 250 -> 90%; 1,000 -> **900** | 0.90; 900; 0.90; 900 | match |

### Georgia — Form 500

| # | Official rule (file, page) | Hand calculation | Module result | Result |
|---|---|---|---|---|
| 1 | Rate 5.19% (`it511.pdf` p. 9, p. 17); standard deduction $24,000 joint, $12,000 others (`it511.pdf` p. 16); dependent exemption $4,000 × line 7c (`it511.pdf` p. 17) | Single AGI 30,000, 1 dependent, no adjustments: line 13 18,000; line 14 4,000; line 15a 14,000; line 16 14,000 × 5.19% = 726.60 -> **727**; withholding 500 -> **227** due | 18,000; 4,000; 14,000; 727; 227 | match |
| 2 | Low Income Credit Worksheet (`it511.pdf` p. 35 image; p. 17): federal AGI under $20,000, not claimed dependent, not inmate; table under $6,000 $26; $6,000-$7,999 $20; $8,000-$9,999 $14; $10,000-$14,999 $8; $15,000-$19,999 $5; line 2 exemptions = self, spouse, natural or legally adopted children (unborn excluded); line 3 = 1 if one spouse is 65 or older, 2 if both | AGI 9,000, 1 exemption -> **14**; AGI 7,000, 2 exemptions -> 40; AGI 18,000, 1 exemption + 1 age 65 -> 10 | 14; 40; 10 | match |
| 3 | NOL limit (`it511.pdf` p. 17, p. 28): post-2017 losses limited to 80% of Georgia income before NOL | Line 15a 100,000; pre-2018 10,000 + min(100,000, 80,000, 90,000) = 90,000 used; line 15c 10,000; tax 519 | 90,000; 10,000; 519 | match |
| 4 | Line 22 instruction (`it511.pdf` p. 18): "Add Lines 17-21 ... The amount cannot exceed Line 16." Low income credit is a nonrefundable credit limited to tax on line 16 | MFJ AGI 18,000: standard deduction 24,000 -> line 15a 0, line 16 0; Low Income Credit worksheet gives $5-$10 used; line 22 = min(credit, 0) = **0** | `form500(status="mfj", federal_agi="18000", reviewed=True)` raises a blocker "total credits (line 22) cannot exceed line 16" | **MISMATCH** (see below) |

### Virginia — Form 760

| # | Official rule (file, page) | Hand calculation | Module result | Result |
|---|---|---|---|---|
| 1 | Tax rate schedule (`2025-760-instructions.pdf` p. 19, p. 41): 2% to 3,000; 60 + 3% to 5,000; 120 + 5% to 17,000; 720 + 5.75% over 17,000 | Single AGI 60,000: line 11 8,750; line 12 930; line 15 50,320; 720 + 33,320 × 5.75% = 2,635.90 -> **2,636** | 50,320; 2,636 | match |
| 2 | Standard deduction raised for 2025-2026 to $8,750 single / $17,500 joint (`2025-760-instructions.pdf` p. 7) | code `STANDARD` = 8,750 / 17,500 / 8,750 | same | match |
| 3 | Exemptions $930 each; $800 per 65-or-older or blind box (`2025-760-instructions.pdf` p. 15) | Single, no boxes -> 930 | 930 | match |
| 4 | Filing threshold: $11,950 single/MFS, $23,900 joint (`2025-760-instructions.pdf` p. 9) | Code `below = below_filing_threshold or l9 < (23900 if status 2 else 11950)` | same | match |

### North Carolina — D-400

| # | Official rule (file, page) | Hand calculation | Module result | Result |
|---|---|---|---|---|
| 1 | Rate 4.25% (`d401i.pdf` p. 7, p. 14) | Taxable 46,250 × 4.25% = 1,965.625 -> **1,966** | 1,966 | match |
| 2 | Standard deduction (`d401i.pdf` p. 6, p. 14): 12,750 single/MFS; 25,500 joint/QW; 19,125 HOH | Single 60,000 -> 12,750 | 12,750 | match |
| 3 | Child deduction table (`d401i.pdf` p. 13): joint 3,000 to 40,000; 2,500 to 60,000; 2,000 to 80,000; 1,500 to 100,000; 1,000 to 120,000; 500 to 140,000; HOH 30,000 / 45,000 / 60,000 / 75,000 / 90,000 / 105,000; single/MFS 20,000 / 30,000 / 40,000 / 50,000 / 60,000 / 70,000 | Single AGI 60,000, 1 qualifying child -> 1,000 | 1,000 | match |
| 4 | Schedule PN taxable percentage rounded to four decimals (`d401i.pdf` p. 14, p. 22) | NC 60,000 / total 100,000 -> 0.6000 | 0.6000 | match |

### Ohio — IT 1040

| # | Official rule (file, page) | Hand calculation | Module result | Result |
|---|---|---|---|---|
| 1 | Exemption amount (`it1040-booklet.pdf` p. 17): $2,400 up to $40,000 MAGI; $2,150 to $80,000; $1,900 to $749,999; $0 at $750,000+ | MAGI 60,000, 1 exemption -> 2,150 | 2,150 | match |
| 2 | Nonbusiness income tax (`it1040-booklet.pdf` p. 18): 0% to $26,050; $342 + 2.750% over $26,050 to $100,000; $2,394.32 + 3.125% over $100,000 | Taxable 57,850 -> 342 + 31,800 × 2.75% = 1,216.50 -> **1,217** | 1,217 | match |
| 3 | Business income deduction $250,000 ($125,000 MFS) and flat 3% on the rest (`it1040-booklet.pdf` p. 11) | Business income 0 -> no deduction; code limit/3% read from lines 128-133 and 176 | same | match |
| 4 | Retirement income credit Table 2 (`it1040-booklet.pdf` p. 44): 0-500 $0; 501-1,500 $25; 1,501-3,000 $50; 3,001-5,000 $80; 5,001-8,000 $130; 8,001+ $200, max $200 (p. 28); senior citizen credit $50 (p. 28); EIC 30% of federal EIC (p. 30); joint filing credit 20% / 15% / 10% / 5% by MAGI less exemptions, max $650, MAGI under $750,000 (p. 29) | Retirement income 3,000 -> 50; age 65 -> 50; federal EIC 1,000 -> 300. MFJ 60,000 with 2 exemptions: reduced 60,000 - 4,300 = 55,700 -> 10% × 1,157 = 115.70 -> **116** | 50; 50; 300; 116 | match |

## Mismatches found

1. **HIGH — NJ-1040 zeroes the tax for filers at or below the filing threshold** (`taxora/state_nj_nj1040.py` lines 194-201; docstring lines 15-16).
   - The 2025 NJ-1040 booklet uses the $10,000 / $20,000 threshold only to decide whether a return must be filed
     (`1040i.pdf` printed pp. 3 and 20). The Line 43 instruction (printed p. 31) says: if line 42 is less than
     $100,000, use the Tax Table. The Tax Table (printed p. 55) shows tax of $112 for single taxable income
     8,000-8,050 and $126 for 9,000-9,050. No instruction sets tax to zero based on line 29.
   - Reproduction: `compute_nj1040(filing_status="single", wages="9000", reviewed=True)` gives line 42 = 8,000
     and line 43 = 0; the official table gives **112**. `wages="10000"` gives line 42 = 9,000 and line 43 = 0;
     the table gives **126**. The existing test `tests/test_state_nj_nj1040.py` line 54 asserts `wages="10000"`
     -> line 43 = 0, and `state_nj_1040nr.py` lines 109-111 copy the same threshold logic (line 39 and line 40 zeroed).
   - Fix: remove the `under` zeroing and compute line 43 from line 42 through `tax_on_taxable_income` for every
     return; keep the threshold out of the tax computation; update the docstring, the test, and (separately)
     `state_nj_1040nr.py`.

2. **MEDIUM — Georgia Form 500 Low Income Credit: default exemption count and line 22 refusal**
   (`taxora/state_ga_form500.py` line 187 and lines 232-233).
   - Worksheet line 2 (`it511.pdf` p. 35) counts self, spouse and natural or legally adopted children (unborn
     dependents excluded), and line 3 adds 1 or 2 for age 65+. The module defaults `low_income_exemptions` to
     **1 for every filing status**, so an MFJ filer is counted as one exemption and natural/adopted children are
     dropped unless the caller passes the count. Reproduction: single AGI 18,000 with default gives line 17a = 1
     and line 17c = 5; with `low_income_exemptions=2` gives 10.
   - Line 22 instruction (`it511.pdf` p. 18): "Add Lines 17-21 ... The amount cannot exceed Line 16." That is a
     cap, not a refusal. The module raises a blocker when line 22 exceeds line 16 at lines 232-233, so
     `form500(status="mfj", federal_agi="18000", reviewed=True)` (tax 0, standard deduction 24,000, Low Income
     Credit > 0) is refused instead of computing line 22 = 0 and line 23 = 0.
   - Fix: default the exemption count by filing status (2 for MFJ/QSS, 1 otherwise) or require the input when a
     spouse or child exists; cap line 22 (or the total nonrefundable credits) at line 16 so a zero-tax return
     completes; update the docstring and add MFJ zero-tax and child-exemption tests.

## Limits

- Representative sample only (2-9 checks per state), not every line of every module.
- California and Massachusetts: skipped because pinned PDFs are not on disk.
- New York: the 2025 State and NYC Tax Table PDFs are not pinned on disk; the under-$65,000 table rows could not be
  independently compared. Rate schedules, tax computation worksheets, credits and IT-203 checks above were verified.
  IT-201 household credit tables 2-5 and NYC household credit table 4 single were not read in full.
- Illinois: Schedule ICR K-12 and volunteer credit amounts and Schedule CR were not re-verified; Schedule ICR
  property tax credit and AGI limits were.
- NJ-1040NR shares the threshold zeroing pattern (lines 109-111) but is outside this scope; not reviewed in detail.
- Ohio: "MAGI less exemptions" is implemented as MAGI minus the exemption dollar amount (line 4 value). The booklet
  wording was read as the exemption amount, not a count; confirm with Ohio instructions if needed.
- Not reviewed: business, fiduciary and local modules; print maps and rendered pages; no full test suite run;
  no human preparer sign-off.

## Highest-priority fixes

1. NJ-1040: remove the filing-threshold zeroing of line 43; use the tax table/rate schedules for every return; update
   the docstring and `tests/test_state_nj_nj1040.py` line 54; apply the same fix to `state_nj_1040nr.py`.
2. GA Form 500: default/require the Low Income Credit exemption count by filing status; cap line 22 at line 16
   instead of refusing zero-tax low-income returns.
3. Pin the NY State and NYC 2025 tax table PDFs so the under-$65,000 rows can be re-verified against disk.
