# Workstream C status

Item, what is done, what is left. "Printed" means the map was built and every rendered page was looked at.

| Item | State | Done | Not done and why |
| --- | --- | --- | --- |
| C4 | PA | Schedules A, B, D, E, J, O, SP, T, UE: calculated, on screen, printed | G-L, NRH, C, OC: no file found on pa.gov (see BLOCKERS.md) |
| C1 | OH | IT 1040 with business income, part-year/nonresident and resident credit, every line of the credits schedule; Schedules of Adjustments and Business Income; IT RC. Printed, all pages | - |
| C2 | OH | IT NRC Sections I, II and III. Printed | - |
| C3 | OH | SD 100, both tax bases, 210 taxing districts. Printed | Estimated tax penalty (IT/SD 2210) is entered |
| C10 | IN | Schedules 1-6, CT-40, IN-EIC, CC-40, SC-40, Lake County credit; IT-40PNR with Schedules A-G and CT-40PNR (home county and work county). Printed | Perry County lines 5-6; IN-DEP names; IN-H, IN-CR, IN-OCC, IN-EDGE, IT-40NOL, IT-2210 amounts are entered |
| C12 | AZ | Form 140PY and Form 140NR. Printed (pages 1-3) | Page 4-6 schedules (names, other additions and subtractions) are entered as totals; Schedules A(PY), A(PYN), A(NR) entered |
| C13 | AZ | Form 140 Schedule A. Printed | 120, 120S, 165 in pass 2 |
| C14 | MO | MO-A (3 parts), MO-NRI and line 32 percentage, MO-CR + Schedule 1, MO-PTS with chart, MO-WFTC, one negative column, map lines 6/29Y/30S | MO-2210, MO-TC credits (pass 3); MO-1040 lines 39-44 print as one total |
| C17 | CO | DR 0104AD, PN (and DR 0104 line 13), CR, AMT, all printed | DR 0112, 0106 (pass 2); DR 0104CN, 0104TN, 0347 worksheets entered as totals |
| C19 | OR | OR-40-N and OR-40-P complete, printed | alternative tax methods are entered; OR-ADD-DEP, OR-DONATE not built |
| C20 | OR | OR-A, OR-ASC, OR-ASC-NP printed; Kids Credit add-back (worksheet, no form to print) | OR-20, 20-S, 65 (pass 2) |
| C27 | KS | Schedule S A and B, K-40 lines 9-10 for part-year and nonresidents, Schedule A, other-state credit worksheets; K-40, S and A printed | K-210, K-40PT/H (pass 3). The state file carries a 'do not submit photocopies' watermark: review copies only |
| C29 | DE | PIT-NON, PIT-RES filing status 4 (combined separate), PIT-RSA, PIT-NSA, PIT-RSS Schedules I/II, other-state credit worksheet; maps DE-NON, DE-RES4, DE-RSA, DE-NSA, DE-RSS viewed | amended-return lines, PIT-RSS III-V and PIT-NNS lists print blank; PIT-CRS, PIT-UND, PIT-STC amounts are entered |
| C25 | OK | Form 511 all pages (schedules D-G in the same screen), Schedules A-C, Form 511-NR with 511-NR-1 and A-F; maps OK, OK-ABC, OK-NR, OK-NR1, OK-NRABC viewed | Forms 511-TX, 511-CR, 511-EIC, 538-H/S, 573, 576, 578 amounts are entered; use tax is entered |
| C31 | WV | IT-140 printed; nonresident/part-year (Schedule A Parts I and II), Schedules M, E, HEPTC-1, FTC-1, UT, Tax Credit Recap, low-income exclusion; 9 maps viewed | SCTC-A not built: the state accepts only the original it mails; IT-210 penalty entered; Schedules H and DP print blank |
| C33 | NM | PIT-1 all printed lines, 25% working families credit, part-year/nonresident through PIT-B; PIT-ADJ, PIT-RC (Tables 1-4), PIT-B with page 2, PIT-CR, child day care and line 20 worksheets; maps NM, NM-ADJ, NM-RC, NM-B, NM-CR, all pages viewed | Penalty and interest, PIT-110, each PIT-CR credit's own claim form (entered), day care worksheet print |
| C22 | KY | UNVERIFIED (third-party copies): 740 with the family size percentages from KRS 141.066, status 2 combined columns, 740-NP with section B, Schedule M, pension exclusion, Schedule A, Schedule ITC with the other-state credit, Form 8863-K; label shows on the screen and in every result | Print maps (printing needs a pinned official PDF, revenue.ky.gov 403), Schedule P, Schedule J, 2210-K, 740-NP-R |
| C8, C0 | OH local | Columbus IR-25 (and page 2), Cincinnati, Toledo resident and nonresident, Dayton R-I, Akron IR, RITA Form 37 (490 municipalities, 2025 table), CCA return with Schedule R rates. One shared resident credit engine. All nine printed and looked at. C0: the local modules are named state_<xx>_local.py, which the existing activation test already covers, so no test change was needed | RITA Schedule P and Worksheet R, CCA business loss worksheet, city business returns (BR forms, C9); Dayton cap on other-city credit is taken as 2.5 percent, because the scanned instructions only say the credit cannot exceed the tax due that city |
| C21 | OR local | Metro MET-40 and MET-40-NP, Multnomah MC-40 and MC-40-NP (both tiers, other-state credit by the city policy page), Schedule INC with the local percentage. Four forms printed and looked at | Schedule INC is only online (no 2025 PDF found), so it has no print map; Schedule PTI total is entered; Portland and Metro business returns are pass 2 |
| C15 | MO local | St. Louis E-1, E-1R and E-234 (forms have a blank year box; undated official files posted for the 2026 season), printed and looked at. Kansas City RD-109 as an UNVERIFIED worksheet | Kansas City print map and RD-109NR, RD-108 (kcmo.gov answers 403); Form E-1CR (404), its credit is entered |
| C5 | PA local | CLGS-32-1 (04/2024, official, both spouse columns), its withholding, nonreciprocal-state and part-year worksheets, and the local services tax. Printed and looked at; the form's own two examples are tests | A table of municipal rates: the rate is typed and its source must be named |
| C23 | KY local | Form OL-D, the state's standard occupational license fee return (official): Schedules N, G, A, W, apportionment, district minimum and maximum. Printed and looked at | Louisville OL-3 (403) and other city forms; district rates are typed with their source |
| C18 (note) | CO local | Colorado city occupational taxes (for example Denver OPT) are flat monthly amounts withheld and paid by the employer; there is no individual return, so nothing to build | Business owners' own OPT filings |
| C32 (note) | WV local | West Virginia city service (user) fees are flat weekly amounts withheld by the employer; there is no individual return, so nothing to build | none |
| C13 (credits) | AZ | Forms 301 and 309 (with the two-state income allocation), the instructions' own example is a test. Printed and looked at | The claim forms behind Form 301 (308-I, 310, 321-323, 348, 352 and so on) are entered as totals |
| C6 | PA Philadelphia | Earnings tax, net profits tax, school income tax and BIRT worksheets from the city's web pages | The city's forms do not print (PDFs answer 403); the BIRT credit on the net profits tax is entered |
| Blockers | all | Rechecked at the end of pass 1, secondary copies looked for, forms needed from the owner named in BLOCKERS.md | - |
| C7 | PA | RCT-101 Sections B-D and Schedule C-1, RCT-103 (20 loss years), PA-20S/PA-65 pages 1-3, Schedules H, NW, RK-1, NRK-1. Printed and looked at | Schedules behind the totals (REV-798, 802, 803, 860, 934, 1826, 1834, M, D, CP, H-Corp, OC) are entered; the loss-year dates and yes/no questions print blank |
| C11 | IN | IT-20, IT-20S, IT-65, Schedule E, Schedule IT-20NOL, Schedule Composite, Schedule PTET (codes 01-03). Printed and looked at | Schedule E-7, Composite-COR, IT-20 Schedule F detail and IN K-1 not built; their totals are entered; interest and penalties entered |
| C13 (business) | AZ | Form 120 with Schedules A-D, Form 120S and Form 165 with the elective entity tax, and the shared apportionment schedule. Printed and looked at | Forms 300, 220/PTE, 51, Schedules ACA and MSP, worksheet pages, owner lists and K-1s not built; their amounts are entered |
| C16 | MO | MO-1120, MO-MS, MO-C, MO-1120S and MO-1065 with the owner page, MO-MSS, MO-NRS, MO-NRP, MO-PTE, MO-MS PTE. Printed and looked at | Schedule PTE-BD, MO-NAI, MO-2220, MO-5090 and the MO-PTE member page not built; amounts are entered |
| C17 | CO | DR 0112 with Schedule RF, DR 0106 with Part V, DR 0106CR and Colorado K-1 DR 0106K. Printed and looked at | DR 0112CR (404), DR 1366, 1370, 1330, 0619, 1305G and 0205 not built; amounts are entered |
| C20 | OR | OR-20, OR-20-INC, OR-20-S with Schedules SM and ES, OR-65 with Schedule I, OR-AP, OR-ASC-CORP. Printed and looked at | OR-21 calculated, no blank posted (online filing only); OR-21-MD, OR-21-AP, OR-20-INS, OR-FCG-20, OR-37, OR-PI, OR-24, OR-AF; amounts are entered |
| C28 | KS | K-120 with Part I credits, K-120AS, K-120S with the entity election, K-120S AS. Printed and looked at | K-121, K-121S, K-120EX, K-120EL, K-220; partner tables of K-120S by hand; the small 20A-C and 21A-C percents are not stamped |
| C30 | DE | CIT-TAX with Schedules 1 to 4B, SCT-RTN with Schedule 1, SCT-SSA, SCT-SSR, PRT-RTN with Schedule 2. Printed and looked at | BUS-CRS, CIT-SCH, SCT-TAX, CMP-TAX, DE Schedule K-1; amounts are entered |
| C32 | WV | CIT-120 with Schedules 1, 2, B, B-1; CIT-120APT; CIT-120TC; PTE-100 with Schedules A, B, B-1; PTE-100APT; PTE-100TC. Printed and looked at | Schedules UB and UB-CR (combined groups), C, D, NOL, SP by hand; each credit schedule; amounts are entered |
| C9 | OH | IT 4738, IT 1140 (pass-through and trust), Columbus BR-25, RITA Form 27, CCA 120-17-BR with apportionment and loss schedules, calculated and printed | IT 4708 composite, IT K-1, CAT; financial institution worksheet; Cincinnati, Toledo, Dayton and Akron business returns |
| C35 | FL | F-1120 Schedules I to V and R (with III-D) and Form F-2220, calculated and printed | F-1120X, F-1120A, F-7004, F-1158Z; Florida interest rate is entered |
| C36 | TN | FAE 170 Schedules D, E, J, J1 to J4, K, M, N, N1, O, P, R and T calculated from the official instructions | printing (blank FAE 170 refused with 403); Schedules F2, 170NC, 170SF, X; FAE 173, FAE 174 |
| C26 | OK | Forms 512, 512-S, 514 and 514-PT with apportionment and the 512 accrued tax; printed (the state takes them electronically) | consolidated 512-TI, 587-PTE elections, loss carryover schedules, late interest entered |
| C34 | NM | Form CIT-1 with Schedules CIT-A, CIT-B and CIT-C, calculated from the official instructions (no print) | the CIT-1 form for printing, the PTE return, CIT-CR credits |
| C37 | CO, NJ, AL, CA, WV, NY local | Denver occupational tax worksheet (self-employed and small employers); the other places are in the table below | nothing else an individual or small business files with an income tax return |
| Blockers | all | Rechecked at the end of pass 2: Oklahoma 512 family found and built; the other 403 hosts still refuse | - |

## Other local income and payroll taxes (C37)

Rates from official pages where marked; the others come from a search summary or payroll guides and are UNVERIFIED.

| Place | Rate and base | Who files | Built |
|---|---|---|---|
| Birmingham and 24 other Alabama places (Alabama League of Municipalities table, a survey) | percent of gross pay: 0.5 Red Bay, 0.75 Goodwater, 1.5 Opelika, 2 Attalla, Gadsden, Glencoe, Rainbow City, Southside, Tuskegee, 1 the rest | the employer withholds; no yearly individual return found | no |
| Newark NJ (city page 403; UNVERIFIED) | 1 percent of payroll over 2,500 dollars a quarter, paid by the employer | employer, quarterly | no |
| Jersey City NJ (city page) | 1 percent of gross payroll from 2,500 dollars a quarter; pay of city residents is exempt | employer, quarterly | no |
| San Francisco CA (city treasurer, search extract) | gross receipts tax; from 2025 most businesses with city receipts of 5 million dollars or less owe and file nothing; commercial rents have a lower limit | business over the limit | no |
| Denver CO (city FAQ page) | 5.75 dollars a month per employee earning 500 dollars, plus 4 dollars a month for the business, also for each owner | business; a sole owner once a year | yes |
| Aurora CO (city page, search extract) | ended for 2025 | nobody | - |
| Glendale, Greenwood Village, Sheridan CO (payroll guides, UNVERIFIED) | flat 5, 2 and 3 dollars a month from each side | employer | no |
| West Virginia cities (city pages and a university list, partly UNVERIFIED) | flat weekly fee: Charleston 3.00, Morgantown 3.00, Parkersburg 2.50, Wheeling 2.00, Weirton 2.00, Huntington 5.00 dollars | the employer withholds; self-employed people pay the city | no |
| New York MCTMT, self-employed | 0.60 percent (Zone 1) and 0.34 percent (Zone 2) of net earnings when a zone is over 50,000 dollars | on Form IT-201 or IT-203 | yes, by the New York stream (`state_ny_city_taxes.mctmt`) |
| Pass 3 (fiduciary) | PA, MO, OK | PA-41; MO-1041 with the adjustment, the allocation and the federal tax deduction; OK Form 513 (all 1,611 rows of its tax table checked). Printed and looked at | PA-41 schedules, Form MO-NRF Part 6; MO-NRF Parts 1-5 (`state_mo_monrf`) and OK 513-NR (`state_ok_513nr`) calculated 2026-12-24, not printed; the fiduciary returns of IN, OH, KY, DE and NM (built 2026-12-24, not printed: AZ Form 141AZ `state_az_141`, CO DR 0105 `state_co_105`, KS K-41 `state_ks_k41`, OR OR-41 `state_or_41`, WV IT-141 `state_wv_it141`, AR AR1002F/AR1002NR `state_ar_1002`) |
| Pass 3 (claims) | KS | K-40H, K-40PT, K-40SVR property tax refund claims and Schedule K-210. Printed and looked at | claims for a person who died in 2025, installments paid late; the claim files carry a 'do not submit photocopies' watermark: review copies only |
| Pass 3 (credits) | OK | Forms 538-S, 538-H and 511-EIC (all 9,088 amounts of its table checked against the official one). Printed and looked at | 511-CR, 573, 576 and 578 amounts are entered |
| Blockers | all | Rechecked at the end of pass 3: every 403 and 404 listed in BLOCKERS.md still stands; no new secondary source | - |

## Requests for workstream A (files C may not edit)

- `print_states.line_values` drops the decimals of a ratio of exactly 1.000, so it prints "1" at the right edge of the ratio boxes (OH IT NRC line 19, IN Schedule A
  line 21D, AZ line 27). Keeping the text when the amount has three or more decimals would fix it: `if amount == amount.to_integral_value() and amount.as_tuple().exponent > -3`.
