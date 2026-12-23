# Workstream A status

A0 done: named boxes and saved entries. For builders B and C: put `ENTRY_TABLES`, `ENTRY_CAPTIONS` and `ENTRY_CHOICES` in your
state module (see `taxora/entry_state_tables.py`); no change to `entry_states.py` is needed. One-line change outside the state
screen: `taxora/ui/workspace.py` passes itself to `open_states` so the screen can save.

Printing: a form can have several maps ("section", "title", "order", "also", "decimals", "parens" and "sections" in the map config;
see `scripts/build_state_print_maps.py`). `print_states.fill_set` prints the main form and every schedule that has amounts.

| State | Done | Not done |
|---|---|---|
| AL | Form 40NR pages 1-2 with Schedule A, printed; Form 40 as before | Schedules B, D, E, RS, OC, CR, CP (entered); part-year; 20C, 20S, 65, BPT |
| CA | 540 with Schedule CA, Schedule P Parts I-II, FTB 3506, FTB 3514; 540NR with Schedule CA (540NR), 3506, 3514; Forms 100, 100S, 565, 568 with Schedules F, V, J, K, A, B, T, IW and R (sales factor, contributions); maps for all | FTB 3519 voucher, Schedule S, Schedule P (540NR), Schedule P Part III beyond the care credit; Forms 100W, 541, Schedules H, D, C, P (100), three-factor Schedule R, combined reports, Schedules L and M (business returns); K-1s |
| IL | IL-1040 (all lines mapped) with Schedules M, CR, NR by column, ICR, IL-E/EITC and the use tax worksheet; IL-1120, IL-1120-ST, IL-1065 with sales apportionment; all printed | Expanded EITC worksheet, 1299-C, 4255, Schedule G; IAF and PST worksheets; Schedules UB, NB, NLD, B, K-1-P, 80/20, 1299 and Forms IL-477, IL-4562, IL-2220 (business, amounts entered) |
| NC | D-400 (all lines) with Schedules S, A, PN, PN-1 and D-400TC, all printed | Schedule AM, NC-NOL, NC-Rehab, NC-478; business returns |
| MA | Form 1 (all lines but reserved ones) with Schedules B, D, X, Y, CB, HC (penalty), OJC, 4% Surtax and the AGI worksheet; Form 1-NR/PY with Schedule NTS-L; all printed | Schedules C, E, DI, CMS, D-IS, R/NR, TDS, FCI, 62-WH (amounts entered); ovals; business returns |
| MN | M1 (all lines) with Schedules M1M, M1MB, M1SA, M1NR, M1C, M1REF, M1CWFC, M1RENT, M1CD, M1MA, M1CR, M1LTI, M1W; dependent standard deduction; all printed | M1MT, M1ED, M1RCR, M1NC, M1R, M1QPEN, M1HOME, M1529 (amounts entered); M4, M8, M3, M2 |
| MD | 502 by line with booklet worksheets, 502CR, 502SU, 502CG, part-year factor; 505 with 505NR; 515; all printed | Forms 502AC, 502AE, 502V, 502TP, 502UP, 500DM (entered); 500CR (electronic only); 500, 510 |
| LA | IT-540 lines 7-47 with Schedules C, D, E, F, I, J and the child care worksheets; IT-540B with the NPR worksheet and its schedules; all printed (credit codes too) | Credit descriptions, R-6135 numbers and loss boxes are not printed; R-10606, R-19000A, R-210R, interest and penalty worksheets (entered); CIT-620, IT-565 |
| ND | ND-1 (all lines) for residents, part-year and nonresidents with Schedules ND-1NR, ND-1SA, ND-1CR (three states), ND-1TC; all printed | Schedules ND-1FA, ND-1UT, ND-1FC, ND-1PG, ND-1QEC, ND-1PSC, ND-1AC, ME, MCP, RZ (amounts entered); 40, 60, 58 |
| AR | AR1000F and AR1000NR lines 7A-52C (all statuses, low income tables) with AR3, AR1000D, AR1000ADJ, AR-OI, AR2441 Part II, AR1000TC; all printed | AR2441 Part III, AR1000TD, AR2210, AR2106, AR1075, AR4684, AR1000NOL, AR4 (amounts entered); AR1100CT, AR1100S, AR1050 |
| MT | Form 2 whole return, page 2 worksheet, Schedules I, II, III (Parts I and II, three states), IV and 2EC; part-year, mixed residency and nonresident returns; all printed | QEC, RCYL, TETC, IUFC, JGI, ADPT, EST-I, Form DE (amounts entered); Schedule V; CIT, PTE |
| ID | Form 40 with Forms 39R (parts A-E, three states), 44, CG and the food credit by month or actual tax; Form 43 with Form 39NR (part-year, nonresident, active military); all printed | names, dates and check boxes; Forms 49, 67, 68, 83-85, 75, 49ER (amounts entered); the preprinted $10 building fund tax must be struck by hand when exempt; 41, 41S, 65 |
| HI | N-11 with Worksheets A-1 to A-6, itemized limit, capital gains and other-state worksheets, dependents, disability exemption, N-311, Schedules X and CR; N-15 with the same schedules; all printed | N-15 worksheets NR/PY and Schedule J (amounts entered); credit forms on Schedule CR (amounts entered); N-210; the shaded minus box prints as a minus sign; N-30, N-35, N-20 |
| MS | 80-105 columns A and B with Schedule A, combined-return split, settlement; 80-205 from the official instructions (not printed: form refused, 403); 83-105 with 83-110, 83-122, 83-125, 83-155, 83-150, 84-161, 83-401 totals; 84-105 with 84-110, 84-122, 84-125 factors; 80-105, 83-105, 83-110, 83-122, 83-125, 84-105, 84-110, 84-122 printed | 80-107, 80-108, 80-160, 80-161, 80-205, 80-401 blank forms (403); 83-124, 83-305, 83-310 (amounts entered); 83-150, 83-155, 84-161, 84-401 computed, not printed; checkboxes |
| UT (unverified) | TC-40 lines 4-43 for full-year, part-year and nonresident filers; TC-40A credit worksheets, TC-40B, TC-40S, all from third-party copies and labeled | printing (no official blank); TC-40W; business returns |
