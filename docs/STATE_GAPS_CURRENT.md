# Current state and local tax gaps (tax year 2025)

Written 2026-12-29 by an inventory worker. Base: checkout `7fe43a83` on `main` plus concurrent uncommitted work read while the inventory ran (for example the nonresident fiduciary schedules and their test file appeared during the check). No code, map, pin or test was edited.

Method: read `taxora.state_coverage.coverage()`, `taxora.state_registry`, `taxora.entry_states.FORMS`, `data/state_print_maps/*.json`, `data/*-2025-sources-sha256.json`, module docstrings of `taxora/state_*.py`, tests under `tests/test_state*.py`, `docs/state_review_4a.md`, `docs/plans/BLOCKERS.md` and `docs/plans/status/*.md`. "Verify" marks anything that could not be confirmed from code in the time available. Nothing here is a review or filing-readiness claim.

## 1. Current summary

- Jurisdictions: 51 (50 states and DC). Status: **46 built_unreviewed**, **1 partial_unreviewed (LA)**, **4 not_supported (NV, NH, SD, WY)**. States are active review copies by default (`TAXORA_STATES` unset or 1). **0 filing-ready, 0 preparer sign-offs**.
- Entry screens: **447** forms. Forms with a printable map: **398**. Print-map files: **693** under `data/state_print_maps/*-2025.json`. State pin files: **45** (`data/*-2025-sources-sha256.json`; none for AK, NV, NH, SD, WA, WY). State code modules: **237** (about 826 public functions). State test files: **221** under `tests/test_state*.py`.
- Unverified sources: only **MI** is reported by `state_coverage` as having unverified sources. Code also labels the AK corporate layout (statute only, forms 403), the MI corporate/city pieces, and the Kansas City RD-109 worksheet UNVERIFIED. KS/MI/MO-NRF etc. notes: see section 5.
- Independent review: one AI second-person review exists (`docs/state_review_4a.md`, ME/RI/VT/UT/KY/MS; 4 findings fixed). No human preparer sign-off exists for any state. Independent reviews for OH/NYC/NJ/NC/fiduciaries/PA-40/locals are still pending.
- Individual income tax states: 42 jurisdictions (41 states plus DC; no wage income tax in AK, FL, NV, NH, SD, TN, TX, WA, WY). All 42 have a resident individual workpaper and at least one part-year/nonresident form or refusal. Known NR/PY holes: **AL part-year refused** on both Form 40 and Form 40NR; **DC nonresident return not built** (D-40 refuses nonresidents; D-40B is a refund request); **MI Schedule NR not built** (blocked).
- Business workpapers exist for 44 jurisdictions (all except UT and WA among business-tax states, plus none for NV/NH/SD/WY). Most are entered by line with typed credits; see section 4.
- Fiduciary modules exist for 20 states: AZ, CO, CT, DE, IN, IA, KS, KY (741), MO, NC, NE, NJ, NM, NY (IT-205), OH, OK, OR, PA, SC, WV (plus WI Form 2 partially). Nonresident fiduciary schedules were being added during this check: KS K-41 Parts II-IV, WV Schedule NR, DE Schedule C/FID-BEN, NM FID-B/FID-CR/FID-D (`tests/test_state_fiduciary_nr.py`).
- Local returns built: Ohio (Columbus, Cincinnati resident/nonresident, Toledo resident/nonresident, Dayton, Akron, RITA Form 37, CCA, Cincinnati/Toledo/Dayton/Akron business), Oregon (Metro MET-40, Multnomah MC-40), Missouri (St. Louis E-1/E-1R/E-234/E-1CR; KC RD-109 workpaper UNVERIFIED), Pennsylvania (CLGS-32-1 and LST; Philadelphia SIT and Employee Earnings Tax), Kentucky (OL-D), Colorado (Denver OPT), New York (NYC 202S/202/204/2S/2, Yonkers Y-203, MCTMT), plus county/local add-ons inside state returns (MD, IN, IA).
- Print maps with zero coverage: AK (0), TN (0), WA (0); MI prints only the five Grand Rapids maps. NH/NV/SD/WY have no package.

## 2. Owner's original gaps that are now closed

- States switched on by default: `taxora/release_scope.py`, `state_registry.py`, `state_coverage.py`, `web/api/web_years.py`, `scripts/state_review_sheet.py`, `docs/STATE_REVIEW.md`, tests `test_state_scope/registry/coverage/v1_state_activation`.
- Official sources replaced the third-party/unverified copies for **ME, RI, VT, UT, KY** and the **MS credits** (80-160/80-161; also 80-107/108/401/205). `entry_states.UNVERIFIED` is now `{MI}`. Pins: ME 29, RI 27, VT 24, UT 13, KY 21, MS 22.
- Printing now built: ME (5 maps: ME, ME-NR, ME-S1A, ME-S1S, ME-PTFC), RI (3: RI, RI-NR, RI-H), VT (4: VT, VT-IN112, VT-IN112P2, VT-IN113), UT (4: UT, UT-TC40B, UT-TC40S, UT-TC40W), KY (10: KY, KY-A, KY-J, KY-M, KY-P, KY-NP, KY-ITC, KY-2210K, KY-741, KY-OLD), MS (18 maps including new 80-107/108A/108B/108C/108IV/108N/160/161/205/401).
- Ohio: IT 4708 + IT K-1, IT 1041, Cincinnati/Toledo/Dayton/Akron business returns, IT/SD 2210 (`state_oh_it4708.py`, `state_oh_fiduciary.py`, `state_oh_city_business.py`, `state_oh_2210.py`); 8 new maps; `tests/test_state_oh_missing.py`.
- NYC business returns: NYC-202S, NYC-202, NYC-204, NYC-2S and NYC-2 (`state_ny_business.py`; maps NY-NYC2S/202/204/2S/2; `tests/test_state_nyc_business.py`).
- Fiduciary returns: resident built for IN (IT-41), AZ (141AZ), CO (DR 0105), OR (OR-41), KS (K-41), DE (FID-TAX), WV (IT-141), NM (FID-1); gaps PA/MO/OK/WI closed as PA-41 Schedule N/RK-1/NRK-1, MO-NRF, OK 513-NR, WI Form 2 Schedule NR/2K-1 (WI calc only). Nonresident fiduciary schedules for KS/WV/DE/NM were being checked in during this inventory (`tests/test_state_fiduciary_nr.py`).
- New calculations: VT IN-152, UT TC-40W, KY Schedules P/J, 2210-K, 741, MS 80-107/108/401, NJ-1065/NJK-1/CBT-1065 + NJ-BUS-1/2, NJ-COJ, NJ-DOP, NJ-HCC, NJ-2210 (`state_nj_1065.py`, `state_nj_schedules.py`), NC D-403/D-407 (`state_nc_partnership.py`, `state_nc_fiduciary.py`), PA-40 Schedules C-1/C/G-L/NRH/OC (`state_pa_schedules.py`), PA-41 Schedule N/RK-1/NRK-1, MO-NRF, OK 513-NR, WI Schedule NR/2K-1, MO Schedule PTE-BD, NM Form PTE, Philadelphia SIT and Earnings, TX 05-169 map, NM CIT-1 page 2 map, St. Louis E-1CR map.
- Nonresident/part-year returns verified and fixed where already built: MN M1NR (map rebuilt with lowercase keys; below-minimum line 29 and 5-place factor fixed), AZ 140PY/140NR, OR-40-N/P (citations fixed), CT-1040NR/PY (division-by-zero fix), OK 511-NR, VA 760PY (refusal fix), SC Schedule NR, IA 126, KS Schedule S, DE PIT-NON (line 45 part-year gate), MO-NRI.
- Review 4a findings fixed: MS 80-401 code 60 no-carryover; UT code 01 at-home parent credit eligibility inputs; RI-1040H A-E wording; `docs/STATE_REVIEW.md` regenerated.

## 3. Per-state inventory (from code; verify where marked)

Columns: Screens/maps = entry screens / screens with a printable map from `state_coverage.coverage()` (counts include business and fiduciary screens). NR/PY = part-year or nonresident forms found in modules/screens/maps.

| State | Screens/maps | Resident individual | NR/PY | Business | Fiduciary | Local | Notes / open items |
|---|---|---|---|---|---|---|---|
| AL | 7/7 | Form 40 | 40NR (part-year refused) | 20C, 20S, 65, CPT, PPT | none | none | Credits, balance sheets, Schedule K-1/PAB/OZ typed; 20C lines 20-22, Schedules AB/B/B-1... not built; part-year not built |
| AK | 1/0 | no individual income tax | n/a | corporate workpaper from statute (UNVERIFIED layout) | none | none | 6000/6100 blocked (403); oil/gas, combined groups, federal-based credits not built |
| AZ | 14/14 | 140 (+Sch A, 301, 309) | 140PY, 140NR | 120, 120E, 120S, 165 | 141AZ | none | NR fiduciary Sch A/D not built; credits and claim forms typed; 140 lines entered-only |
| AR | 6/6 | AR1000F | AR1000NR | AR1100CT, AR1100S, AR1050, AR1100PET | none | none | Schedules, Low Income table typed; AR1100PET member list, balance sheets not built; penalties typed |
| CA | 6/6 (29 maps) | 540 | 540NR | 100, 100S, 565, 568 | none (541 not built) | none | Schedule P (540NR), FTB 3519, 100W not built; credits/AMT typed; SF business tax not built |
| CO | 13/12 | DR 0104 | DR 0104PN | DR 0112, 0106, 0112RF, 0112CR? | DR 0105 | Denver OPT | DR 0105 NR Schedule E not built; DR 0112/0106 and credits entered; DR 0112CR pinned not built; Glendale/Greenwood Village/Sheridan not built |
| CT | 5/5 | CT-1040 | CT-1040NR/PY | CT-1120, CT-1065/1120SI | CT-1041 | none | CT-2210 typed; CT-1120K/CT-PET/combined not built; CT-1041 ESBT and K-1 not built |
| DE | 14/13 | PIT-RES | PIT-NON, PIT-NSA/RSA/RSS | CIT-TAX, SCT | FID-TAX, FID-BEN, Sch C | Wilmington not built (403) | PIT-CRS/STC/UND typed; PRT-K1/PRT-RTN missing; amended lines not built |
| DC | 6/6 | D-40 (part-year) | nonresident return not built (D-40B refund request only) | D-20, D-30, D-65 | none | n/a | HSR/Schedules N, ELC, D-2210 typed; combined reports, D-20CR not built |
| FL | 5/5 | no individual income tax | n/a | F-1120, Schedules I-IV; F-2220 | none | none | Schedules V, R typed; apportionment, F-1120X not built (status marks F-2220 screen; verify) |
| GA | 6/6 | Form 500 (+ Sch 1, 3, IND-CR) | Form 500 with Schedule 3 | 600, 600S, 700, 501 | none | none | Credits (Sch 2/2B), UET typed; Form 700 partner list, credit schedules 10-13, 600S Schedules 1-4/9-12 not built |
| HI | 5/5 | N-11 | N-15 | N-30, N-35, N-20 | none | none | Schedule CR credits, penalties typed; combined unitary not built |
| ID | 5/5 | Form 40 (+39R, 44, CG) | Form 43 (+39NR) | 41, 41S, 65 (+42, 44) | none | none | Credits (Form 44) typed; Forms 41A/41ESR/PTE-12/ABE, unitary group not built |
| IL | 4/4 (9 maps) | IL-1040 | Schedule NR | IL-1120, IL-1120-ST, IL-1065 | none (1041 not built) | none | Schedule M/CR/ICR/EIC computed when filled; IL-2220 and business schedules typed; IL-1041 missing |
| IN | 29/28 | IT-40 | IT-40PNR (+ Schedules A-G, CT-40PNR) | IT-20, IT-20S, IT-65, PTE | IT-41 | county tax inside IT-40 | IT-2210 typed; Schedule Composite-COR, E-7 not built; fiduciary line 2-4 etc. entered |
| IA | 5/5 | IA 1040 (+ Sch 1, 126, 130) | IA 126 | IA 1120, 1120S, 1065 | IA 1041 | school surtax (typed rate) | IA 2220 typed; PTE-C, K-1s, composite, IA 1120F not built; IA 1041 K-1 not built |
| KS | 15/13 | K-40 (+ Sch S, A) | Schedule S Part A/B | K-120, K-120S, PTE (K-120PT) | K-41 (NR Parts II-IV being added) | none | K-220 typed/not built; K-121/K-121S combined not built; K-210 status verify |
| KY | 13/10 | 740 (+ Sch A, ITC, P, J, 2210-K) | 740-NP | 720/720U/PTE pinned, not built | 741 | OL-D (OL-3 blocked) | Business returns not built; 741 Schedule M/B totals entered; Schedule P/J computed |
| LA | 4/4 (status partial) | IT-540 (lines 7-47, Schedules C-J) | IT-540B | CIT-620, IT-565 | none | none | LA is the only partial package; CIT-620 Schedules A, E, G, I-L, composite, IT-565 Sch A/B not built; credits typed |
| ME | 2/1 | 1040ME (+ 1A, 1S, PTFC; 5 maps) | Schedule NR (map ME-NR) | corporate | none | none | Schedule 2, CP, NRH, Form 2210ME not built; entered itemized/credits; maps exist beyond entry screen count |
| MD | 6/6 | 502 (+ booklets, 502CR, SU, CG) | 505, 505NR | 500, 510, 511 | none | county tax inside 502 | 502AC/AE/V/TP/UP, 500DM typed; member lists/Schedule K-1 (510/511), 500CR not built |
| MA | 5/2 | Form 1 (+ Sch B, D, X, Y, CB, HC, OJC) | Form 1-NR/PY (Schedule NTS-L) | 355, 355S, 3 (e-file only; not printable) | none (1041 not built) | none | Schedules C/E/DI/CMS etc., penalties typed; 355/355S/3 not printed (official blanks marked e-file only); 355U, 63D-ELT not built |
| MI | 7/4 | MI-1040 (UNVERIFIED third-party) | Schedule NR not built (blocked) | CIT from statute (UNVERIFIED) | none | Grand Rapids CF-1040 res/NR/PY, wage schedule, other city rates typed | Only Grand Rapids prints; Detroit 5118/5119/5120, CIT 4891/4893 stuck (403); Schedules W/NR, 4884, MI-1040D/H, 5674, 5792 not built; all of MI unverified |
| MN | 4/4 | M1 (+ M1NR, M1M, M1SA, ...) | Schedule M1NR | M4 (+M4I/A/T/DIV), M8, M3 | none (M2 not built) | none | M1NR map/test verified 2026-12-29; many schedules typed (M1MT, M1ED, M1RCR, M1R, M1QPEN...); business AMTI/AMTT, RD, NOL typed |
| MS | 9/9 (18 maps) | 80-105 (+ Sch A) | 80-205 | 83-105, 84-105 (+schedules), PTE | none | none | 80-107/108/160/161/401/205 built; PTE 84-110/122/401/161 typed/not built; 80-320 exceptions not built; K-1/composite not built |
| MO | 29/28 | MO-1040 (+ MO-A, CR, PTS, WFTC) | MO-NRI | 1120, 1120S, 1065, PTE; PTE-BD | MO-1041, MO-NRF | St. Louis E-1/E-1R/E-234/E-1CR; KC RD-109 (UNVERIFIED) | MO-2210, MO-TC typed; MO-NAI 2025 not posted (404); KC print blocked (403); MO-NRF Part 6 not built |

| MT | 3/3 | Form 2 (+ Schedules I-IV, 2EC) | part-year, mixed residency, nonresident in Form 2 | CIT, PTE | none | none | Credits typed; Schedule V, K-Combined, Schedule M, PTE K-1 not built |
| NE | 5/5 | 1040N (+ Sch I-III) | 1040N Schedule III | 1120N, 1120-SN, 1065N | 1041N | none | 2210N, NOL, 4797N, PTC typed/not built; 1041N ESBT/PTET typed or not built; business Schedules III/IV/K-1N not built |
| NV | 0/0 | not supported (no individual income tax) | n/a | none (commerce tax not built) | none | none | not_supported |
| NH | 0/0 | not supported (I&D repealed) | n/a | none (BET/BPT not built; 403) | none | none | not_supported; business taxes blocked |
| NJ | 16/11 | NJ-1040 | NJ-1040NR (+ Part II) | CBT-100, CBT-100S, NJ-1065, PTE; NJ-BUS-1/2, COJ, DOP, HCC, 2210 | NJ-1041 | none (Newark/Jersey City payroll not built) | CBT-100/100S e-file only (no print); NJ-2450 2025 not found; Schedule A/O/L totals, CBT-160-P, NJ-1065E, composite, CBT-100U not built; NJ-2210 Option 2 refused |
| NM | 10/8 | PIT-1 (+ PIT-ADJ, RC, CR) | PIT-B | CIT-1, PTE | FID-1 (+ FID-B/CR/D being added) | none | CIT-1 pages CIT-A/B/C not mapped; PTE-A/B typed; CIT-CR, loss worksheet, penalty typed; penalty/interest not built |
| NY | 23/21 | IT-201 (+ IT-196, 213, 215, 216) | IT-203 (+ 203-B, 203-ATT, IT-360.1) | CT-3, CT-3-S, IT-204, IT-204-LL | IT-205 | NYC 202S/202/204/2S/2, Yonkers Y-203, MCTMT | NYC-2A, NYC-222, NYC Schedule D, NYC-2.1-2.5, Schedule C Parts 1-2 not built; CT-3-A, CT-3-M, CT-34-SH, IT-204-IP/CP, IT-205-A/IT-205-T not built; many lines typed |
| NC | 5/5 | D-400 (+ Sch S, A, PN, PN-1, TC) | Schedule PN | CD-405, CD-401S (+ Schedules C/O etc.) | D-407 | none | D-403/D-407 built 2026-12-29 (D-403 Part 1 / D-407 page 1 maps only); Schedule AM, NC-NOL, NC-Rehab, CD-425 typed; D-403 Part E loss handling and Parts 2-6 detail open; ESBT worksheet, D-407TC, NC K-1 not built |
| ND | 4/4 | ND-1 (+ ND-1NR, SA, CR, TC) | ND-1NR | 40, 58, 60 (+ schedules) | none | none | ND-1FA/UT, K-1s, Schedule CR consolidated, 40-X not built; credits/penalties typed |
| OH | 29/29 | IT 1040 (+ IT RC, SD 100, IT NRC) | IT NRC; part-year via IT 1040 | IT 20, IT 20S, IT 4708? (business module; CAT and IT 4708 composite not built) | IT 1041 | Columbus, Cincinnati res/NR, Toledo res/NR, Dayton, Akron, RITA 37, CCA; Cincinnati/Toledo/Dayton/Akron business | IT/SD 2210 built; CAT, IT 4708 composite (in `state_oh_business.py`), RITA Schedule P/Worksheet R, CCA business loss worksheet, Columbus jobs credit/consolidated not built; penalties typed |
| OK | 15/14 | Form 511 (+ Schedules A-C, 511-EIC, 538-H/S) | Form 511-NR (+ 511-NR-1, A-C) | 512, 512-S, 514, PTE | 513, 513-NR | none | 511-CR, 573, 576, 578 typed; estimated-tax interest and penalties typed; 511-TX not built |
| OR | 20/17 | OR-40 (+ OR-A, ASC, ASC-NP) | OR-40-N, OR-40-P | OR-20, 20-S, 65, OR-21? | OR-41 | Metro MET-40/MET-40-NP, Multnomah MC-40/MC-40-NP | Schedule INC online only (no map); OR-SCH-P (NR fiduciary Schedule P) not built; OR-24, Portland/Metro business returns not built; kicker/penalty typed |
| PA | 35/30 | PA-40 (+ Schedules A, B, D, E, J, O, OC, SP, T, UE, C, C-1, G-L, NRH) | PA-40 Schedule NRH | PA-20S/PA-65, RCT-101, PTE | PA-41 (+ N, RK-1, NRK-1) | CLGS-32-1 and LST; Philadelphia SIT, Earnings (NPT/BIRT pins only) | Schedules D-1, D-71, 19, DC, F, C-2 not built; business schedules entered as totals; Philadelphia NPT/BIRT still worksheets; municipal EIT rate typed |
| RI | 6/3 | RI-1040 (+ RI-1040H) | RI-1040NR (+ wage days, business %) | corporate | none | none | RI-2210 not built; Schedule M/CR/U/W typed; corporate combined etc. not built |
| SC | 6/6 | SC1040 (+ worksheets, I-335, SC1040TC, I-319) | SC1040 with Schedule NR | SC1120, SC1120S, SC1065 | SC1041 | none | SC2210, SC4972, I-435 typed/not built; credit codes on SC1040TC not printed; SC1120 annual report/consolidated, K-1s, SC1120S-WH not built |
| SD | 0/0 | not supported (no individual income tax) | n/a | none | none | none | not_supported |
| TN | 4/0 | no wage income tax; FAE 170 built from instructions | n/a | FAE 170 + Schedules J/K/M, apportionment, D/E/T | none | none | No print (FAE 170 form 403); Schedules D, E, G, J, N-R, T, F2, short-period, Industrial Machinery Credit not built; credits/payments typed |
| TX | 3/2 | no individual income tax | n/a | Franchise 05-158-A/B, 05-169 (2 maps); 05-160/05-102/05-167 pinned not built | none | none | Franchise credits typed; combined groups and tiered partnership refused; 05-160/102/167 not built |
| UT | 2/2 (4 maps) | TC-40 (+ TC-40A/B/S, TC-40W) | TC-40B | none (TC-20/20S/65 not built; sources blocked/not pinned) | none | none | TC-40W Parts 2-3 not built; TC-20/20S/65 sources not obtained |
| VA | 6/6 | Form 760 (+ ADJ, OSC, age, spouse) | 760PY, 763 | 500 (+500A/ADJ), 502 (+502A/ADJ), 770 | none | none | Schedule A/CR/VAC typed; 760C, 500CR, 500AB/AC/EL, 500T/HS, 502PTET, 765, VK-1 not built; border-state OSC refused |
| VT | 3/1 (4 maps) | IN-111 (+ IN-112, IN-113) | IN-113 | corporate | none | none | IN-117, IN-119, IN-153, HS-122, HI-144, RCC-146 typed/not built; IN-152 built; IN-152A not built; business from statute/unitary not built |
| WA | 1/0 | no wage income tax | n/a | capital gains calculated; B&O not built | none | none | Capital gains return is online only (no print/map); penalties and interest not built; charitable deduction MFS refused |
| WV | 17/16 | IT-140 (+ Schedules M, A, E, HEPTC-1, FTC-1, UT, recap) | Schedule A Parts I-II | CIT-120, PTE-100, PTE | IT-141 (+ Schedule NR being added) | city user fees (employer note) | SCTC-A not built (original only); IT-210 typed; combined UB/UB-CR not built; Schedule B/SB detail not built |
| WI | 9/7 | Form 1 (+ Sch 1, 2, AD, SB, OS, H, WI-2441) | Form 1NPR (+ Schedule M) | 4, 5S, 3 (+ schedules); 5K/5M/Q/S/3K | Form 2 (+ Sch A, B, NR, 2K-1 calc) | none | Schedule NR/2K-1 have calculations + screens only (no pins, no maps); combined Form 6, 5K-1, 3K-1, PW-1, 1CNS, 1CNP not built; Schedule I/CR/use tax typed |
| WY | 0/0 | not supported (no individual income tax) | n/a | none | none | none | not_supported |

## 4. Gaps that remain and look buildable from official sources

### 4.1 Part-year and nonresident returns
- AL part-year: `state_al_form40.py` and `state_al_form40nr.py` refuse part-year residents (itemized deductions paid in the resident period; Form 40 + 40NR together). Official AL instructions are pinned.
- DC nonresident: `state_dc_d40.py` refuses nonresidents; only D-40B (refund request) exists. DC official D-40 booklet is pinned; a nonresident DC return needs a source check.
- MI Schedule NR: not built (blocked, see section 5).
- Entered-only NR lines in otherwise built forms (examples from docstrings): AL 40NR Schedule A; AR AR1000NR schedules; AZ 140PY/140NR Schedule A(PY/A(PYN/A(NR) and claim forms; CA 540NR Schedule P and many lines; CT CT-6251/CT-2210; DE PIT-NON/NSA lines; GA 500 Schedule 3 columns typed; HI N-15 worksheets NR/PY; ID Form 43 schedules; IL Schedule NR column B IAF/PST worksheets; IN PNR Schedules A-G entered/partly; KS Schedule S entered items; KY 740-NP sections; LA IT-540B schedules entered; MA 1-NR/PY Schedule Y typed; MD 505 forms; ME Schedule NRH not built; MN M1NR (entered lines, $5 alien threshold not modelled); MO-NRI built; MS 80-205 line 13c etc. computed; NC Schedule PN computed in module; ND ND-1NR built; NE 1040N Schedule III built; NJ-1040NR Part III business allocation, NJ-BUS, NJ-NR-A, NJ-2210NR not built; NM PIT-B allocations typed; NY IT-203 several lines typed; OH IT NRC built; OK 511-NR built; OR-40-N/P kicker/recapture/penalty typed; PA NRH built; RI-1040NR built; SC Schedule NR column B typed; UT TC-40B built; VA 760PY Schedule A typed; VT IN-113 built; WI 1NPR typed credits/use tax; WV Schedule A built.

### 4.2 Business returns (C, S, partnership, PTE)
- Missing modules: **UT TC-20, TC-20S, TC-65** (sources not obtained; 403 earlier); **WA B&O** (no module); **KY 720, 720U, PTE** (pinned 2026-12-29, not built); **NH BET/BPT** (blocked).
- Pinned but not built: **TX 05-160** (credit schedule), **05-102**, **05-167**; **CO DR 0112CR** (credit schedule; state_co_schedules has calc but no map/screen).
- Buildable pieces named in docstrings (sources may be pinned; verify each):
  - AL: 20C lines 20-22, Schedules AB, B, B-1, C, D, E, BC; 20S Schedules B, C, PC, PAB, 2220AL; 65 lines 33+; credit computations (Schedule BC/PC, KRCC-B, CP-B, OZ, P, EPT).
  - AR: AR-718 percentage, excess net passive income tax, AR1100ADJ calculations, AR1100PET member list, balance sheets.
  - AZ: AZ 120/120S/165 pieces; credits entered.
  - CA: 100W, 541, Schedules H, D, C, P (100), three-factor Schedule R, combined reports, business Schedules L/M, K-1s.
  - CO: DR 0112/0106 entered lines; combined reports.
  - CT: CT-1120K, CT-1120AB, CT-1120I, CT-PET, CT-1065 Parts 3-7, CT K-1, combined unitary, special apportionment.
  - DC: D-20 combined reports, D-20CR, loss schedules, balance sheets.
  - DE: BUS-CRS, NOL schedule, DE Schedule K-1, PRT-K1/PRT-RTN.
  - FL: Schedules I-V, R calculations, apportionment, F-1120X, F-7004; F-2220 pieces.
  - GA: Form 600 consolidated Schedule 12, credit schedules 10/10B/11; 600S Schedules 1-4, 9-12, 600S-CA; Form 700 Schedule 4 partner list, credit schedules 10-13, composite IT-CR; Form 501 Schedule 6/7; UET penalty.
  - HI: N-310, combined unitary, separate accounting, credit computations, estimated-tax penalty.
  - IA: IA 2220, IA 1120F, IA 101/124/163/4562A/148/200 typed, K-1 forms, composite PTE-C.
  - ID: Form 44 credit computations, PTE-12, ABE composite, 41A/41ESR, ID K-1, unitary spreadsheets.
  - IL: Schedules M, NB, 80/20, 1299, 4255, NLD, B, K-1-P; IL-4562, IL-477, IL-2220; surcharges.
  - IN: Schedule Composite-COR, E-7, IT-20 Schedule F detail, IT-20NOL, ESBT.
  - KS: K-121/K-121S combined, K-120EX expensing, K-220 underpayment, K-220.
  - LA: CIT-620 Schedules A, E, G, I-L, composite; IT-565 Schedules A/B and 6922; credit codes.
  - MA: Schedules NOL, ABI, ABIE, CMS, CRS, 63-WH, SK-1, 3K-1, 355U, 355SC, 63D-ELT.
  - MD: 500CR (electronic only), Schedule B member lists and K-1 (510/511), distributable cash flow worksheet, 500DM, 500UP.
  - ME: unitary combined Form CR, Schedule 1A/1S modification lists.
  - MI: CIT small business credit limits (206.671), CIT 4891/4893 stuck (403); city business returns.
  - MN: Schedules AMTI/AMTT, RD, NOL, M4NC, EST/M15C, KPC, PTE, KS, KPI typed; M2 missing.
  - MO: MO-1120/1120S/1065 typed schedules; MO-2220, MO-TC; PTE-BD built.
  - MS: PTE forms 84-110, 84-122, 84-401, 84-161, 83-305; 83-124, 83-305, 83-310 typed; PTE K-1 matching/carryover; 84-124/125/131/132/150/155 not built; composite.
  - MT: Schedule V, K-Combined, Schedule M, PTE K-1, Schedules VI/VII/DE typed.
  - NC: CD-425 credits, NC-PE, CD-401S Schedule K and NC K-1, Schedules L/M; combined return refused.
  - ND: Schedule CR consolidated, owners' K-1s, 40-X, 40-UT, PWA; property tax clearance.
  - NE: Schedules III/IV/K-1N, combined reports, 2220N, PTET typed.
  - NJ: CBT-100U combined, Schedules B/F/H/K Part IV-A to VII, liquidated Schedule K, PTE-100, CBT-160-P, NJ-1065E, composite NJ-1080-C; CBT-100/100S e-file only.
  - NM: CIT-1 CIT-A/B/C pages, Schedule CIT-CR credits, loss worksheet RPD-41379, estimated-tax penalty; PTE-A/B/PTE-D.
  - NY: CT-3-A, CT-3-M, CT-34-SH, IT-204-IP/CP, IT-204 Section 1 and partner analysis; CT-3.1-3.4 typed.
  - OH: CAT (commercial activity tax), IT 4708 composite for PTEs, RITA Schedule P/Worksheet R, CCA business loss worksheet, Columbus jobs credit, consolidated adjustments; IT/SD 2210 built.
  - OK: 512/512-S/514/PTE pieces; 511-CR credits typed; 511-TX.
  - OR: OR-24, Portland/Metro business returns, OR-SCH-P fiduciary NR; OR-21 has no blank.
  - PA: PA-20S/PA-65 behind REV-798/802/803/860/934/1826/1834 entered as totals; RCT-101; PA-40 Schedules D-1, D-71, 19, DC, F, C-2.
  - RI: RI-1120C/1120S/1065 combined reports, regulated investment companies, loss carryforward schedule.
  - SC: SC1120 annual report and consolidated schedules, SC1120S-WH, K-1s, I-435, SC2210, SC1120TC computations.
  - TN: FAE 170 Schedules D, E, G, J, N-R, T, F2, short period, Industrial Machinery Credit (form print blocked).
  - TX: 05-160, 05-102, 05-167; combined groups refused; tiered partnership.
  - VA: 500CR, Schedules 500AB/500AC/500EL/500T/500HS, VK-1, 502PTET, 765, 760C.
  - VT: unitary groups, digital business tax, BI-471 Schedules BI-472/473/477, adjustments (entered as totals).
  - WI: combined Form 6, Schedules 5K-1/3K-1, PW-1, 1CNS, 1CNP, Schedules CR/MS/ET-OS; Form 2 Schedule C.
  - WV: combined UB/UB-CR, separate credit schedules, CIT/PTE detail.

### 4.3 Fiduciaries
- No fiduciary module found for: **CA (541)**, **IL (1041)**, **MA (1041)**, **MI (1041)**, **MN (M2)**, **WI (1041; Form 2 exists but is not resident-trust/estate Form 1041 equivalent)**, **VT**, **KY (741 exists; other KY fiduciary schedules typed)**, **IN/OH etc. exist**. Verify CA 541 pins (CA has 26 pinned files; 541 not listed as built in module list).
- Built fiduciary gaps by docstring: AZ 141AZ Schedule A/D for nonresidents; CO DR 0105 Schedule E for nonresidents, Schedules A-D/F/G/DR 0619; CT-1041 ESBT, CT-1041 K-1, Schedule I/CT-IT/CT-2210 typed; DE FID-TAX nonresident sourcing (being added), Schedule A/B/C detail, PIT-STC; IN IT-41 lines 2-4, IT-40NOL, ESBT; IA 1041 IA 103/130FID/148/4136/Schedule CC, IA 1041 K-1; KS K-41 K-41V, K-18; MO-NRF Part 6; NC D-407 ESBT worksheet, D-407TC, NC K-1; NE 1041N ESBT/PTET/3800N/PTC; NJ 1041 sales behind line 43, GIT-317, NJ-2210, GIT-DEP, NJ-NR-A, grantor trusts; NM FID-1 Form RPD-41272, lump-sum worksheet; NY IT-205-A, IT-205-T, IT-230, Y-206; OH IT 1041 detail; OK 513/513-NR carry-over boxes (not mapped), 513 schedules; OR OR-SCH-P and NLTCG/PTE worksheets; PA-41 RK-1/NRK-1 shares not wired from Schedule N; SC1041 SC4972, I-335, SC1040TC, SC2210, line 3; WV IT-141 Schedule B/SB detail, credit recap.

### 4.4 Local returns and typed local items
- OH: RITA Schedule P and Worksheet R, CCA business loss worksheet, Columbus jobs credit / consolidated adjustments, city return detail (Dayton cap on other-city credit is assumed 2.5% because the scanned instructions are unclear).
- PA: Philadelphia Net Profits Tax and BIRT (official 2025 PDFs are now pinned in `data/pa-2025-sources-sha256.json`; `state_pa_local.py` still has worksheets, and `state_pa_philadelphia.py` has SIT and Earnings only); municipal EIT rate is typed and must name its source; CLGS-32-1 penalty/collection costs typed.
- MO: Kansas City RD-109NR and RD-108 (403); KC RD-109 workpaper stays UNVERIFIED (official undated packet not pinned); St. Louis E-1CR credit entered on E-1 (E-1CR itself now has a function and map).
- KY: Louisville OL-3 (403); other city forms not built; district rates typed.
- DE: Wilmington WCWT-5/WCWT-6 (403).
- CO: Glendale, Greenwood Village, Sheridan payroll taxes not built (UNVERIFIED rates); Denver OPT built.
- NJ: Newark and Jersey City payroll taxes not built (403/payroll guides only).
- OR: Portland and Metro business returns not built; Schedule INC online only (no print map); Schedule PTI total typed.
- Other localities listed in `docs/plans/status/c.md` (San Francisco gross receipts, AL city payroll, WV city fees) are employer-level or out of scope notes; none built.

### 4.5 Credits, penalties, K-1s, member lists, balance sheets, combined returns still typed
- 138 of 237 state modules contain docstring lines saying amounts are entered or typed instead of computed; 95 name items as not built. Common typed items: state estimated-tax penalties/interest (e.g., CT-2210, RI-2210, MO-2210, SC2210, IN IT-2210, NE 2210N, IL IL-2220, MA penalties, VA 760C, OR kicker/penalty, NC penalty/interest, OK estimated-tax interest; built: NJ-2210, OH IT/SD 2210, KY 2210-K, VT IN-152, UT TC-40W (Parts 1 only), CA FTB 5806? verify, ME 2210ME not built).
- Credits: most state credit claim forms are entered as totals (AL, AR, AZ claim forms, CA 3506/3514 computed when filled, CO, FL, GA, HI, IA, ID, IL, IN, KS, LA codes, MA CMS, MD 500CR, ME, MI, MN, MO, MS credit limits, MT, NC, ND, NE, NH n/a, NJ HEZ/sheltered workshop, NM PIT-CR/CIT-CR, NV n/a, NY credit forms, OH credits, OK 511-CR, OR, PA, RI CR/M, SC, TN, TX credits, UT TC-40A other codes, VA, VT, WA n/a, WI CR, WV).
- K-1s, member lists, balance sheets, combined/consolidated returns: named in 4.2 and 4.3; explicit examples: AR AR1100PET member list; AL balance sheets; MD Schedule B member lists/K-1; GA 700 Schedule 4 partner list; MS PTE K-1s/composite; ND K-1s; NC CD-401S Schedule K/NC K-1; NY IT-204-IP/CP; WI 5K-1/3K-1; WV UB/UB-CR; PA-20S/PA-65 K-1 detail; OH IT 4708 composite; TN consolidated Schedule F2; TX combined groups; CT combined unitary; CO combined; SC consolidated; MA SK-1/3K-1; NJ CBT-100U; MN combined M4A/M4T (up to three corporations built, more typed).

## 5. Gaps blocked by sources, and unverified sources

### 5.1 Blocked (official source not reachable or not posted)
- **MI**: `michigan.gov/taxes` answers 403 to the shell. MI-1040, Schedule 1 and MI-1040CR use third-party copies (UNVERIFIED, not pinned); Schedule NR, Schedule W, 4884, MI-1040D/H, 5674, 5792 not built or typed; Detroit 5118/5119/5120 and CIT 4891/4893/5772 not built. Only the five Grand Rapids forms are pinned and printed. Needed: official 2025 MI-1040, Schedules 1/W/NR, MI-1040CR/CR-2, 4884, 5792, 4891/4893, 5118/5119/5120 with instructions.
- **TN**: FAE 170 form 403 (tn.gov). FAE 170 tax is calculated from pinned official instructions; no print map; Schedules D/E/G/J/N-R/T, F2, short period, Industrial Machinery Credit not built.
- **NH**: revenue.nh.gov 403. BET, BPT, NH-1120, NH-1040, NH-1065 not built; no package.
- **AK**: tax.alaska.gov 403. Forms 6000/6100 cannot be opened; corporate workpaper computes from AS 43.20 at akleg.gov (UNVERIFIED layout, not pinned); no print map.
- **WA**: capital gains return is filed only online through My DOR; calculation exists, no return form to print; B&O not built; penalties/interest not built.
- **WI Schedule NR/2K-1**: revenue.wi.gov PDF downloads time out from the shell. Rules were checked against the official PDFs via the web reader; no pins and no maps yet (not a hard block for reading, blocked for pinning in this environment).
- **MO-NAI**: only Revised 12-2026 is posted; MO-NAI_2025 returned 404. PTE-BD is built.
- **NJ-2450**: 2025 edition not found (only 2026).
- **WV SCTC-A**: state accepts only the original it mails; cannot be produced by software.
- **OR**: Schedule INC, OR-21, OR-21-MD, OR-21-AP have no 2025 blank (online only / calculated from instructions, no print). Portland Schedule INC online only.
- **Locals**: Wilmington WCWT-5/WCWT-6 (403); Louisville OL-3 (403; OL-D built instead); Kansas City RD-108 and RD-109NR (403; an official undated packet is on the city CDN but was not pinned/adopted; KC RD-109 workpaper remains UNVERIFIED); MO E-1CR uses the official 2026-season file with blank year box (pinned like E-1/E-234).
- **Other**: DE Schedule K-1 for PRT-RTN and PRT-RTN detail not built (verify source); Newark NJ payroll tax 403; PA Schedules C/NRH/G-L are pinned from pa.gov's current revisions (03-26/03-24) because the 2025-folder copies return 404; Schedule OC is the 2025-folder PDF. CA and MA are no longer wholly blocked (CA 26 pins/29 maps, MA 24 pins/11 maps), but MA 355/355S/3 are e-file-only blanks and not printed.
- Old blocker rows now closed (update `docs/plans/BLOCKERS.md`): MS 80-205/107/108/160/161/401; UT TC-40 set; TX 05-169 and the 05-160/05-102/05-167 pins; NC D-403/D-407 and NC-NPA; NYC-202/202S/204/2S and NYC-2; NJ 2025 schedules and NJ-1065/NJK-1/CBT-1065; ME/RI/VT individual forms; ME/RI/VT business returns (pins/built); KY 740 family (720 family pinned, not built); Philadelphia NPT/SIT/BIRT/Earnings pins; PA Schedules G-L/NRH/C/OC; NM CIT-1/PTE; St. Louis E-1CR; MO PTE-BD.

### 5.2 Unverified / secondary-source status
- `state_coverage.coverage()` reports `unverified_sources` only for **MI**. `entry_states.UNVERIFIED = {"MI"}`; the UNVERIFIED label shows on all MI entry screens.
- Code-level UNVERIFIED labels outside the MI label: AK corporate layout (`state_ak_corporate.py`, statute only), MI corporate (`state_mi_corporate.py`), MI city other than Grand Rapids (`state_mi_city.py`), Kansas City RD-109 worksheet (`state_mo_local.py`). WA capital gains cites official web pages, not pinned PDFs (not labeled UNVERIFIED).
- All pins for ME/RI/VT/UT/KY/MS/OH/NYC/NJ/NC/PA-40/fiduciaries/locals listed in section 2 are official 2025 editions per their pin notes; `docs/state_review_4a.md` hashed ME/RI/VT/UT/KY/MS pins and found them matching.

## 6. Stale statements in older docs that should be corrected

- `docs/WHAT_IS_LEFT.md` section 1 (partly updated in passes 4a/4d) still says PA-41 Schedule N/RK-1/NRK-1, MO-NRF, OK 513-NR and WI Schedule NR/2K-1 are only partly done (PA/MO/OK are complete with maps/tests; only WI stays calculation+screen), and still lists NYC-2, PA-40 schedules, NJ-1065/NJK-1/CBT-1065 and NC D-403/D-407 as not built (all are built and tested now). Section 0 still says to finish or drop WIP commits on `work/r8-states-b` for New Jersey partnership and schedules untested (NJ-1065/schedules are now on main with `tests/test_state_nj_missing.py`). Still true: OH RITA/CAT open, MI unverified, TN/NH/AK/WA blocked, no human state review.
- `docs/plans/BLOCKERS.md` (last rechecked 2026-12-23) has rows now closed; see the list at the end of section 5.1. Its review row "no second person has reviewed any state" should say one independent AI review exists (`docs/state_review_4a.md`) while human preparer review is still absent.
- `docs/STATE_TRIAGE.md` is a 2026-12-22 snapshot (a note at the top now says so); its rows are stale (e.g., KY "Nothing", MS 80-160 unverified, NC D-403/D-407 missing, UT blocked with third-party copies, NC/OK/SC/VA/WV/MS items).
- `docs/plans/status/a.md`, `b.md`, `c.md` are pass-3 snapshots: e.g., RI/VT/ME "all third-party, no pinned source" (now official pinned, built and printed); KY "UNVERIFIED, no print maps, Schedule P/J/2210-K unbuilt" (now official, built, 10 maps); UT "unverified, no printing, TC-40W/business unbuilt" (official TC-40 set now built and printed; only business unbuilt); MS new forms "403, not printed" (now pinned, built, mapped); NC D-403/D-407 "no form found" (now built); PA G-L/NRH/C/OC "no file found" (now built); OH city business returns "not built" (Cincinnati/Toledo/Dayton/Akron now built; RITA Schedule P, CCA loss worksheet, CAT remain open); C6 Philadelphia says the city's forms do not print (SIT and Earnings now have maps; NPT/BIRT pins added).
- `KNOWN_ISSUES.md` pass 4d says the MN-LTI/MN-MA uppercase map-key bug remains; a scan of all 693 maps now finds 0 maps with uppercase line keys (appears fixed in the working tree; verify with `tests/test_print_states.py`). Its "reviews 4b/4c pending", "WI unpinned/unmapped", "NYC-2A/222/Schedule D open" statements are still true.
- `docs/plans/STATE_LOCAL_PLAN.md` is the original plan (its opening note now says states are active review copies by default); its per-state "Missing" column is stale in the same way as the status files.

## 7. Top 10 highest-value remaining build items

1. **WI Form 2 Schedule NR and 2K-1 print maps and pins** — `taxora/state_wi_form2.py` already computes both; rules read from official revenue.wi.gov PDFs via the web reader; add pins to `data/wi-2025-sources-sha256.json` when the PDFs become downloadable (shell timeout), add maps and rendered checks.
2. **Independent second-person review of the rest** — OH, NYC, NJ, NC, PA-40 schedules, fiduciaries (IN/AZ/CO/OR/KS/DE/WV/NM, PA-41, MO-NRF, OK 513-NR), locals/misc (MO PTE-BD, St. Louis E-1CR, NM PTE/CIT-1, TX 05-169, Philadelphia SIT/Earnings): write `docs/state_review_4b.md`/`4c.md` in the same format as `docs/state_review_4a.md`; fix findings. Human preparer sign-off still required and none exists.
3. **NYC business completion** — NYC-2A combined return, NYC-222 underpayment penalty, NYC Schedule C Parts 1-2 (liability attribution), Schedule D and Forms NYC-2.1-2.5; `taxora/state_ny_business.py`; official 2025 NYC-2 pins already exist.
4. **PA-40 remaining schedules and Philadelphia NPT/BIRT** — PA-40 Schedules D-1, D-71, 19, DC, F, C-2 in `state_pa_schedules.py`; move Philadelphia Net Profits Tax and BIRT from worksheets to official-form calculations and maps (`state_pa_local.py`, `state_pa_philadelphia.py`); 2025 NPT/BIRT PDFs are pinned.
5. **Ohio remaining business/local** — Commercial Activity Tax return, IT 4708 composite for PTEs (`state_oh_business.py`), RITA Schedule P and Worksheet R, CCA business loss worksheet, Columbus jobs credit, consolidated adjustments; official sources need a fresh check on tax.ohio.gov and ritaohio.com.
6. **Kentucky business returns 720, 720U and PTE** — official 2025/2026 PDFs pinned, no module; build `state_ky_business.py` with maps, screens and tests.
7. **Utah business returns TC-20, TC-20S, TC-65** — no module; official sources were not obtained (403 earlier); retry tax.utah.gov, then build.
8. **State estimated-tax penalty modules for pinned forms** — CT-2210, RI-2210, MO-2210, SC2210, IN IT-2210, NE 2210N, IL IL-2220 (verify which official 2025 PDFs/instructions are pinned; NJ-2210, OH IT/SD 2210, KY 2210-K, VT IN-152 are built).
9. **K-1s, member lists, balance sheets and combined returns** — WI Schedules 5K-1/3K-1 and combined Form 6; NY IT-204-IP/IT-204-CP; NC CD-401S Schedule K/NC K-1 and CD-425; GA Form 700 Schedule 4 partner list; AR AR1100PET member list; MD Schedule B member lists/K-1; NJ CBT-100U; CT combined unitary; CO combined. Also ready from pins: TX 05-160, 05-102, 05-167 and CO DR 0112CR (pinned, not built).
10. **Fiduciary gaps** — CA 541, IL 1041, MA 1041, MN M2, WI 1041 (and MI 1041 blocked); nonresident fiduciary schedules for AZ (Sch A/D), CO (Sch E), OR (OR-SCH-P) and the remaining states' docstring lists; finish the concurrently added nonresident fiduciary work (`tests/test_state_fiduciary_nr.py`).

## 8. Verify list (not confirmed from code here)

- Whether the concurrently added nonresident fiduciary functions and `tests/test_state_fiduciary_nr.py` pass in the final tree; entry screens for them were not found in `taxora/entry_state_rows*.py`.
- Whether MN-LTI/MN-MA/AL-40NR map-key fixes are committed (scan shows no uppercase line keys now).
- FL F-2220 screen vs docstring; KS K-210 status; CA FTB 5806/3519; OR-21 entry form; DE PRT-RTN/K-1 source status; NE 1040N entry/print counts; CO DR 0112CR pin and calculation wiring; PA Philadelphia NPT/BIRT pins (present) vs calculations (not built); whether WI Schedule NR/2K-1 has any test beyond the calculation tests.
- Entry-screen counts in `state_coverage.coverage()` count all screens per state (business/fiduciary included); they are not a resident-individual print count.

No code, map, pin or test was modified by this inventory. `docs/STATE_REVIEW.md` remains the coverage sheet and its sign-off log stays empty; this file is not a review or a filing-readiness statement.
