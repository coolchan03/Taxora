# Independent state rule review 4a: ME, RI, VT, UT, KY, MS

Date: 2026-12-29
Reviewer: independent AI subagent (second-person check against the pinned 2025 official PDFs). This is not a preparer sign-off and does not make any state return filing-ready.

Scope: the Maine, Rhode Island, Vermont, Utah, Kentucky and Mississippi individual modules rebuilt from official 2025 sources in pass 4a (including VT IN-152, UT TC-40W, KY Schedules P/J, 2210-K and 741, MS 80-107/108/160/161/401/205 and credits), plus the 2025 pin integrity and print-map coverage claims for those six states.

Method: every pinned file was hashed against `data/<code>-2025-sources-sha256.json`; three to six representative rules per state were read from the pinned PDF and checked by hand (or at a bracket boundary), then run against the module with `TAXORA_STATES=1`. All calculations below are hand-worked from the official form or instructions text.

## Pin and source check

| State | Pins matched on disk | Maps found | Maps pointing to pinned PDF/SHA | UNVERIFIED form labels |
|---|---:|---:|---|---|
| ME | 29 / 29 | 5 | all 5 match | none |
| RI | 27 / 27 | 3 | all 3 match | none |
| VT | 24 / 24 | 4 | all 4 match | none |
| UT | 13 / 13 | 4 | all 4 match | none |
| KY | 21 / 21 | 10 | all 10 match | none |
| MS | 22 / 22 | 18 | all 18 match | none |

All `SOURCES` URLs in the ME, RI, VT, UT and KY modules appear in their state's pin list. The MS new-form modules carry SHA-256 constants that match the pins for Forms 80-160, 80-161, 80-107, 80-401 and the 80-100 instructions. `entry_states.UNVERIFIED` is `{MI}`; no ME/RI/VT/UT/KY/MS form is marked unverified.

## Maine

| Check | Official 2025 rule | Hand calculation | Module result |
|---|---|---|---|
| Rate schedule (Schedules X/Y) | Single: $1,554 + 6.75% over $26,800; $4,028 + 7.15% over $63,450. HOH: $2,332 + 6.75% over $40,200; $6,041 + 7.15% over $95,150. MFJ: $3,109 + 6.75% over $53,600; $8,057 + 7.15% over $126,900 | Single taxable $42,050: 1,554 + 15,250 x 0.0675 = 2,583.38 -> **2,583**; HOH: 2,332 + 1,850 x 0.0675 = 2,456.88 -> **2,457**; MFJ: 42,050 x 0.058 = 2,438.9 -> **2,439**; single $52,000: 1,554 + 25,200 x 6.75% = 1,554 + 1,701 = **3,255** | 2583, 2439, 2457, 3255: match |
| Tax table first rows (`25_tax_tables.pdf`) | 0-100 = $3; 100-200 = $9; table used under $52,000 at the $100 midpoint | Taxable 50 -> midpoint 50 -> 2.9 -> **3**; taxable 100 -> midpoint 150 -> 8.7 -> **9** | 3 and 9: match |
| Standard deduction / exemption phaseout (instructions pp. 5-6) | Single $15,000 + $2,000 per box; MFJ $30,000 + $1,600 per box; phaseout starts $100,000 (single/MFS), $150,000 (HOH), $200,050 (MFJ/QW); span $75,000 / $112,500 / $150,000. Exemption $5,150; phaseout starts $333,450 / $366,750 / $400,100 / $200,050; span $125,000 ($62,500 MFS) | Single, 1 box: $17,000; AGI $175,000: ratio 1.0000 -> deduction $0. Exemption 2 x $5,150 = $10,300; AGI $333,450 -> full | Code tables `STATUSES` match every printed start and span |
| Dependent exemption credit | $305 per dependent, $610 under 6; less $20 per started $500 over $100,000 single / $125,000 HOH / $150,000 joint / $75,000 MFS | Single AGI $101,000, one child under 6: 610 - 20 x ceil(1,000/500) = **570** | 570: match |
| PTFC / STFC (`25_1040me_sch_ptfc_fillable.pdf`) | PTFC base $2,550 single, $3,300-$4,050 HOH/joint by dependents; 4% of income; cap $1,000 ($2,000 at 65+); limit $63,750 / $82,500 / $101,250 / $102,500 at 65+. STFC table: single starts $25,450 at $155 less $10 per $500; HOH starts $38,200 at $215/250/280 less $15 per $750; MFJ starts $50,950 at $215/250/280 less $20 per $1,000 | PTFC: single income $30,000, property tax $3,000 -> base 2,550; 4% = 1,200; 2,550-1,200 = 1,350; cap 1,000; min(1,000, 3,000) = **1,000**. STFC printed example: MFJ income $59,900, 3 dependents -> **100**; single $32,950 -> **5**; single $32,951 -> **0**; HOH $51,700 (3+) -> **10** | 1000; 100; 5; 0; 10: match |
| Adult dependent care / EIC / child care | 35% falling to 20% in $2,000 steps over $15,000; expenses cap $3,000/$6,000; credit 25%; first $500 refundable. EIC 25% with a qualifying child, 50% without. Child care 25%/50% Star 5, first $500 refundable | AGI $15,001 -> 34%; AGI $43,001 -> 20%. Federal EIC $1,000 with child -> $250; no child -> $500 | Code branch values match the printed table edges |
| Pension deduction | $48,216 cap less social security/railroad; phaseout over $125,000 single/MFS, $187,500 HOH, $250,000 MFJ/QW; span $100,000 ($50,000 MFS) (Schedule 1S worksheet) | Other pension $40,000, social security $0, AGI $100,000 -> $40,000; AGI $175,000 single -> ratio 0.5000 -> $20,000 | Code `_pension_phase_ratio` and P1-P10 match |

## Rhode Island

| Check | Official 2025 rule | Hand calculation | Module result |
|---|---|---|---|
| Tax table / computation worksheet | Table under $100,000 at $50 midpoints; 0-50 = $0, 50-100 = $3. Computation worksheet: 3.75%; 4.75% with $799 subtraction; 5.99% with $3,051.46 subtraction | $75 -> midpoint $75 -> 2.8125 -> **3** (table 50-100 = 3); $99,975 -> 4,748.8125 - 799 = 3,949.81 -> **3,950**; $100,000 -> 4,750 - 799 = **3,951** | 3, 3950, 3951: match. $100,000 uses the worksheet, as the table's last page says "$100,000 or over" |
| Standard deduction and exemptions | $10,900 single/MFS, $21,800 joint/QW, $16,350 HOH; exemption $5,100 each; over $254,250 reduce by 20% per started $7,250 (80/60/40/20%), zero over $29,000 excess | Single $10,900 at line 3 $261,500 (excess $7,250): ratio 1 -> 80% -> **8,720**; at excess $29,001 -> **0** | 8720 and zero: match |
| RI-1040H table and cap | 3% under $6,991; 4% $6,991-$10,480; 5% $10,481-$13,970; 5% (2+ persons) $13,971-$17,460, 6% for one person; 6% over; tax or 20% rent less that percentage of income, cap $700; income limit $40,730 | Single, income $30,000, property tax $3,000: 3% = 900; 3,000 - 900 = 2,100; min(2,100, 700) = **700** | `3`=3, `4`=900, `5`=2,100, `6`=700: match |
| EIC | 16% of federal earned income credit (RI-1040 instructions lines 39-41) | Federal EIC $1,000 -> **$160** | Code 16%: match |

## Vermont

| Check | Official 2025 rule | Hand calculation | Module result |
|---|---|---|---|
| Rate schedules (`TaxRateSched-2025.pdf`) | Single: 3.35% to $49,400; $1,655 + 6.6% to $75,000; $3,345 + 6.6% to $119,700; $6,295 + 7.6% to $249,700; $16,175 + 8.75% above. MFJ: $2,764 + 6.6% over $82,500; $10,482 + 7.6% over $199,450; $18,428 + 8.75% over $304,000. HOH: $2,218 over $66,200; $2,799 over $75,000; $9,135 over $171,000; $17,179 over $276,850. MFS: $1,382 / $3,609 / $5,241 / $9,214 | MFJ $85,000 (printed example): 2,764 + 2,500 x 6.6% = **2,929**; single $49,450: 1,655 + 50 x 6.6% = 1,658.3 -> **1,658**; single $75,000: **3,345** | 2929, 3345, 1658: match; all four schedules in `SCHEDULES` match the printed bases and rates |
| Tax table / standard deduction / exemptions | Table under $75,000: 0-100 = $0; 100-200 = $5; 200-300 = $8. Standard deduction $7,650 single/MFS, $15,300 joint/QW, $11,450 HOH; +$1,250 per age/blind box; exemptions $5,300 each | Taxable $100 -> midpoint 150 -> 5.025 -> **5**; taxable $99 -> **0**. Charitable credit 5% of first $20,000 capped $1,000; AGI > $150,000 uses greater of 3% x (AGI - U.S. interest) or schedule tax | 5 and 0: match; deductions/exemptions and 3% minimum rule match |
| Worksheet IN-152 | 90% current / 100% prior-year tax less credits, lesser of the two; 25% per quarter; 5a = 25% of lines 26a+26d+26e; due 4/15, 6/15, 9/15, 1/15; interest 8.50% for 2025 and 7.75% for 2026 on days/365; penalty 1% per month; no charge when tax less withholding < $500 (IN-111 instructions line 31) | Tax $10,000, withholding $2,000, no prior year, no estimates: line 1 = **9,000**; line 4 = **2,250**; 5a = **500**; line 6 = **1,750** each quarter. Q1 paid 4/15/2026: 261 days x 8.5% = **106.37** plus 104 days x 7.75% = **38.64**; penalty 12 x 1% x 1,750 = **210** | 9000, 2250, 500, 1750, 106.37, 38.64, 210: match. One quarter's total interest in the run was 381.25 and penalty 560.00 |
| IN-112 Part II credits | 72% of federal care credit; $1,000 per child born 2019-2025, less $20 per $1,000 of AGI over $125,000; EIC 38% with children (100% without); veteran $250 less $5 per $100 over $25,000, gone at $30,000; part-year share = IN-113 14B / 14A | AGI $125,001, care credit $1,000, one child, federal EIC $2,000, no EIC children: 720 + 980 + 2,000 + 0 = **3,700**. Part-year 60,000/100,000: 60.0000%, credit 2,460 x 60% = **1,476** | 720, 980, 2,000, 3,700; 60.0000 and 1,476: match |
| Use tax table / medical deduction / retirement exemption | Up to $20,000 = $0; 20,001-30,000 = $10; then +$5 per $10,000 to $45 at $90,001-100,000; over $100,000 = 0.05% of AGI (max $150). Medical = medical - nonallowable - IN-111 line 6. Retirement: full below $55,000 ($70,000 joint), partial to $65,000 ($80,000 joint) at (threshold - AGI)/10,000 to two decimals | AGI $20,001 -> 5 x 3 - 5 = **10**; $30,001 -> **15**; $100,000 -> **45**. Medical $10,000, no nonallowable, line 6 = $13,000 -> deduction **0** | 10, 15, 45 and 0: match |

## Utah

| Check | Official 2025 rule | Hand calculation | Module result |
|---|---|---|---|
| TC-40 tax and taxpayer credit | 4.5% of line 9; $2,111 per dependent; 6% of line 15; phaseout 1.3% of line 9 over $18,213 single/MFS, $27,320 HOH, $36,426 joint/QW; exempt if federal AGI <= federal standard deduction + senior deduction | Single, AGI $60,000, federal deduction $15,750, 0 dependents: line 10 = **2,700**; line 16 = **945**; line 18 = 41,787; line 19 = **543**; line 20 = **402**; line 22 = **2,298**. AGI $15,000: line 21 = X, line 22 = **0** | 60000, 2700, 945, 402, 2298; exempt True and 0: match |
| TC-40A credits | Code 18: $450/person less 2.5% over $25,000 single, $32,000 joint/HOH/QW, $16,000 MFS. Code 23: 4.5%, cap $300 single / $600 joint / $900 with dependents. AH: 4.5% less 2.5% over $54,000/$90,000/$45,000. AT: $1,000 per child under 6 less 10% over $43,000/$54,000/$27,000. AM: 20% of federal EIC, not over Utah W-2 wages. 02: 50%, cap $200. 47: $0.385/gallon | AT: single, total income $50,000, two children under 6: 2,000 - 10% x (50,000 - 43,000) = **1,300** | 1300: match; other formulas and thresholds match the TC-40 instructions |
| TC-40W | W-2/1099 rows; whole-dollar rounding half up (printed example $32,519.85 -> $32,520 and $767.99 -> $768) | One W-2 row: wages 32,519.85 -> 32,520; withholding 767.99 -> 768; total = **768** | 768: match |
| TC-40B / TC-40S | TC-40B line 38B must equal TC-40 line 9; line 39 = 38A/38B (4 decimals, max 1); line 41 = line 40 x 39. TC-40S line 7 = lesser of proportional tax and tax paid | TC-40B 38A 6,000 / 38B 10,000 -> 0.6000; tax 1,000 -> **600** | Code implements the same ratio and cap |

## Kentucky

| Check | Official 2025 rule | Hand calculation | Module result |
|---|---|---|---|
| Form 740 rate and standard deduction | Standard deduction $3,270; 4% of taxable income | AGI $50,000: taxable 46,730; 46,730 x 4% = 1,869.2 -> **1,869** | 3270, 46730, 1869: match |
| Family Size Tax Credit table | Thresholds $15,650 / $21,150 / $26,650 / $32,150; percentages 100/104/108/112/116/120/124/127/130/133% for 100..10%, upper bounds rounded up to the next dollar | Family 1 MGI $16,000 -> **90%**; $20,815 -> **10%**; $20,816 -> **0%**. Printed upper bounds checked: 127% of 15,650 = 19,876; 133% of 15,650 = 20,815; 127% of 32,150 = 40,831; 133% of 32,150 = 42,760 | 0.9, 0.1, 0: match; code formula reproduces the printed bounds |
| Modified gross income | Greater of federal AGI plus non-Kentucky municipal interest plus lump-sum pension distributions, or Kentucky AGI plus lump-sum distributions | Federal 50,000, Kentucky 46,730, exempt interest 1,000, lump sum 0 -> **51,000** | Code formula matches |
| Schedule P / child care / education credit | Pension exclusion $31,110 per person; pre-1998 pension fully exempt; child care 20% of federal Form 2441 line 11; Form 8863-K 25% of federal credit, AOC max $625/student, Lifetime max $500/return | Care credit $1,000 -> **200**; AOC $2,500 one student -> 625; Lifetime $2,000 -> 500 | Code 20% and 25% with the $2,500/$2,000 federal cap refusals: match |
| Form 2210-K | 90% current (66 2/3% farmers/fishers) or 100% prior year; 110% when prior KY AGI over $150,000 ($75,000 MFS); more than $500 due; 25% quarterly; 10% for 2025 and 9% for 2026 | Tax $10,000, prior $10,000, AGI $100,000, no payments: line 8 = 9,000; line 9 = 2,250. A: 61 days x 10% on 2,250 -> **38**; B: 92 days on 4,500 -> **113**; C: 107 days at 10% + 15 days at 9% on 6,750 -> **223**; D: 90 days at 9% on 9,000 -> **200** | 9000, 2250, 38, 113, 223, 200: match |
| Schedule J / Form 741 | Schedule J prior rates 5% (2022), 4.5% (2023), 4% (2024 and 2025); Form 741 tax 4% (line 17(a)) | Schedule J line 8 uses 5%, line 12 4.5%, lines 4 and 16 4%; Form 741 line 17(a) 4% | Match |

## Mississippi

| Check | Official 2025 rule | Hand calculation | Module result |
|---|---|---|---|
| Form 80-105 rate, exemption, deduction | 0% first $10,000; 4.4% above $10,000. Exemption $12,000 joint/combined/spouse died, $6,000 single/MFS, $8,000 HOH; standard deduction $4,600 / $2,300 / $3,400; $1,500 per dependent or age/blind box; MFS line 15 = half of line 12 | Single AGI $30,000, no dependents: deduction 2,300; exemption 6,000; taxable 21,700; 11,700 x 4.4% = 514.8 -> **515** | 30000, 2300, 6000, 515: match |
| Form 80-108 Schedule A | Medical over 7.5% of federal AGI; taxes limited to $40,000 ($20,000 MFS); state income tax excluded on 3b; Mississippi gambling losses deducted on 7b | AGI $50,000, medical $5,000 -> 5,000 - 3,750 = **1,250**; taxes $45,000 -> refused over $40,000 | `itemized_deductions` matches the printed lines |
| Form 80-160 credit | Line 6A = first $10,000 of line 4 col 6; line 7B = 4.4% of remainder; each state's line 7 = ratio x line 7B; line 10 = lesser of line 8 or line 9; line 12 = lesser of line 10 total or MS tax due | One state, taxable $30,000, tax paid $1,000, MS tax due $800: tax = 20,000 x 4.4% = **880**; credit = min(880, 1,000, 800) = **800** | 880.00, 880.00, 800.00: match |
| Form 80-161 credit | Line 3D = total tax paid by electing pass-through entities (32 rows); lines 4-6 cap at MS tax due and show excess; Form 80-105 line 26 / 80-205 line 28 take line 3D | Two entities: tax 400 + 150 = **550**; MS tax due $500 -> line 5 = **500**, line 6 = **50** | 550.00, 500, 50.00: match |
| Form 80-107 | No total boxes; W-2G excluded; up to 4 statements per form (80-100 instructions p. 15) | Three statements total withholding equals control; W-2G refused | Code matches |
| Form 80-401 | Line 1 = total column E; line 2 = total column G (B+C+D-E-F); asterisked codes have no carryover (80-100 instructions p. 27 list marks *02, *03, *11, *12, *27, *41, *44, *50, **and *60**) | Code 05 earned 100 + carryover 50 -> line 2 = **150**; code 60 earned 100 + carryover 50 should be **refused** | Code 05: 150.00 match. Code 60: accepted with line 2 = 150.00 - **mismatch, see below** |
| Form 80-205 references | 13c ratio; 14b/15b = deduction/exemption x ratio; 20 = 4.4% over $10,000; 21 from 80-401 line 1; 28 from 80-161 line 3D | Line 21 takes credit summary line 1; line 28 takes 80-161 line 3D | Matches the form lines |

## Mismatches found

1. **HIGH - Mississippi Form 80-401 code 60 carryover is accepted** (`taxora/state_ms_form80_401.py`, `NO_CARRYOVER` at line 38 and docstring lines 17-20). The 2025 Form 80-100 instructions tax credit code list (p. 27) marks `* 60 Mississippi Flexible Tax Incentive Act (MFLEX)` with an asterisk; the note says `* Carryover not available`. The code's no-carryover set is `{2, 3, 11, 12, 27, 41, 44, 50}` and omits 60. Run: `compute_80_401([{'code':'60','earned':'100','carryover':'50'}], reviewed=True)` returned line 2 = `150.00`; it should refuse a column D carryover and any unused column G balance for code 60 (the unused amount belongs in column F). Fix: add 60 to `NO_CARRYOVER`, update the docstring and add a refusal test.

2. **HIGH (coverage document) - `docs/STATE_REVIEW.md` is stale** (`scripts/state_review_sheet.py --check` exits 1: "docs/STATE_REVIEW.md is stale; run: python -B scripts/state_review_sheet.py"). For these states the table still says "Unverified source = yes" for ME, RI, VT, UT and KY (now unverified only for MI) and printing counts of ME 0, RI 0, VT 0, UT 0, KY 1, MS 3 against current `state_coverage.coverage()` values of ME 2/1, RI 6/3, VT 3/1, UT 2/2, KY 13/10, MS 9/9 (entry forms / entry forms with a printable map). The check also lists missing updated rows for AZ, CO, DE, IN and KS (it prints only the first five). Fix: rerun the generator at integration (the sign-off log stays blank).

3. **MEDIUM - Utah at-home parent credit (code 01) misses one eligibility condition** (`taxora/state_ut_schedules.py` lines 39 and 71-78). The 2025 TC-40 instructions for code 01 require both federal AGI of $50,000 or less **and** that the at-home parent's W-2 wages/tips plus federal Schedule C line 7 gross income are $3,000 or less. `figured_credits` checks only AGI and has no input for the wage/gross-income test; `{'infants': 1}` with AGI below $50,000 returns `{'01': 100}` without any way to test the $3,000 condition. Fix: add the wage and Schedule C facts with a refusal above $3,000, or remove code 01 from automatic figuring and document it as entered only.

4. **LOW - Rhode Island RI-1040H eligibility wording** (`taxora/state_ri_schedules.py` lines 67, 220-221). The refusal message and caption say "Questions A-D"; the 2025 RI-1040H Part 1 has questions A-E (E is the $40,730 household income limit, which the function does check separately). Question D (65 or older and/or disabled) is not checked in the function; it relies on the caller passing `eligible=True`. Fix the wording to A-E and state (or take inputs for) the age/disability requirement.

## Limits

- Not every line of every module was checked; the checks above are 3-6 representative rules per state, as requested.
- Print maps were checked for file existence, pin-list membership and matching SHA-256 only; rendered page coordinates were not re-viewed here.
- Not checked: payroll/other business or fiduciary modules of these states (ME 1120ME, RI 1120C/1120S/1065, VT CO-411/BI-471, UT TC-20/20S/65, KY 720/720U/PTE, MS 83/84/80-320), MS 80-320 worksheet logic, ME Schedules 2/NRH/CP and Form 2210ME, VT IN-117/119/153, RI Schedule M/CR/U/2210 calculations, and KY 740 combined/740-NP beyond the references shown above.
- No human preparer sign-off is recorded; no state return is filing-ready.
