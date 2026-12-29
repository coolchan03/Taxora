# State and local income tax: plan to finish the section (tax year 2025)

Written 2026-12-23 on branch `work/r7-states`. Covers 41 states with a broad individual income tax plus DC, business returns, and local income taxes.
Since 2026-12-29 states are active review copies by default (`TAXORA_STATES` unset or 1; `TAXORA_STATES=0` turns them off). No state return is filing-ready, and building an item does not make it filing-ready.

## 1. Where the section stands

- 47 screens (one generic screen, `taxora/entry_states.py`) cover every income-tax state plus FL, TN and TX.
- 24 print maps: AL AZ CA CO CT DE FL ID IL IN MA MD MN MO MT NC ND NE NY OH OR PA VA WI.
  Without a map: AR DC GA HI IA KS KY LA ME MI MS NJ NM OK RI SC TN TX UT VT WV.
- Part-year or nonresident calculation: CA NY PA IL NC GA VA(763) NJ(1040NR). These are modules; 540NR, IT-203, 763, NJ-1040NR and Schedule NR have **no screen and no map**.
- Local tax inside a module: NYC full-year residents, Maryland counties, Indiana counties, Iowa school surtax (rate typed). No other local tax.
- Business: FL F-1120, GA 600 and part of 600S, AL 20C/20S/65 (front pages), MS 83/84 series, TX franchise, TN FAE 170, LA CIT-620 Schedule H.
- About 60 more official files were pinned on 2026-12-23 (each fetched twice with the same hash). "Pinned" below means in `data/<code>-2025-sources-sha256.json`.

## 2. Rules for all three builders

1. Work from your own list, top to bottom. One return = calculation, screen, print map, tests, status row. Push after each.
2. **Pass 1 (all states first):** resident return printed; typed-in credits computed for the common ones; part-year/nonresident return. **Pass 2:** business returns. **Pass 3:** local forms marked pass 3, fiduciary, rare credits.
3. If a source is missing for more than about 10 minutes, add a row to `docs/plans/BLOCKERS.md` and move on. At the end of each pass recheck every row; if it is still blocked, look for a secondary source (labeled unverified, no pin); if none, mark "needed from owner".
4. Do not get around a 403 (no browser disguise, no mirror of a blocked site presented as official).
5. Every public function in `state_*.py` starts with `require_state_package("XX")`; the state code is the second part of the file name.
6. Facts a form cannot take are refused with a message that says what to do instead.

**Done-check for every item (call it D).** An item is done only when all of these hold:
- D1 rules cite a pinned source, or are labeled unverified in the module, on the screen and in the blocker list;
- D2 tests use numbers worked by hand from the instructions or a printed example, plus one test per refusal and the switch-off test;
- D3 the form is in `entry_state_rows_<a|b|c>.py`, and `tests/test_entry_states.py` passes;
- D4 the map is built and its rendered pages were looked at (each marker value sits in its own line's box), and `tests/test_print_states.py` passes;
- D5 the state's row in your status file is updated; branch pushed.
The "Done when" column below adds the item-specific check.

**Tools.** `scripts/build_state_print_maps.py` maps fillable PDFs from printed line numbers and flat PDFs with `static` entries (see its docstring; NC, OH, FL, WI and CT are examples). Session-only helpers in `/tmp/claude-0/s/562988149357/scratchpad/r7/`: `pdf/<code>/` (all pinned files), `dl.py` (stdin lines "code file url"), `b.sh` (build maps and make images: set WT and OUT), `lab.py` (printed line numbers and positions), `cells.py` (digit boxes), `plug/capkeys.py` + `keys.json` (result line names per form).

## 3. Files and owners

| File | Owner | Others |
|---|---|---|
| `taxora/state_<code>_*.py`, `tests/test_state_<code>_*.py`, `data/<code>-2025-sources-sha256.json`, `data/state_print_maps/<CODE>*.json` | the stream that has the state | never touch |
| `taxora/entry_state_rows_a.py` / `_b` / `_c` | A / B / C | never touch |
| `data/state_print_maps.config.d/a.json` / `b.json` / `c.json` | A / B / C. An entry here replaces one with the same key in the old `state_print_maps.config.json`; leave the old file alone | never touch |
| `docs/plans/status/a.md` / `b.md` / `c.md` (create: per-state row: calculates, prints, screen, part-year/nonresident, unverified, open issues) | A / B / C | never touch |
| `taxora/entry_states.py`, `taxora/ui/entry_states.py`, `taxora/print_states.py`, `scripts/build_state_print_maps.py`, their two tests | A | ask A |
| `taxora/state_registry.py`, `taxora/state_residency.py`, `taxora/_state_lines.py`, `taxora/whole_dollars.py` | B (status changes only at the end) | read only |
| `taxora/local_*.py`, `tests/test_local_*.py`, `data/local-<place>-2025-sources-sha256.json`, `tests/test_v1_state_activation.py` (extend the gate check to `local_*.py`) | C | A and B put a local tax that prints on the state return in their own state module |
| `KNOWN_ISSUES.md`, `docs/WHAT_IS_MISSING.md`, `docs/STATE_TRIAGE.md`, `PROGRESS.md`, `BLOCKED_SOURCES.md` | the coordinator, merged from the status files at the end of each pass | do not edit |
| `docs/plans/BLOCKERS.md` | everyone, only under your own heading | |

Shared first jobs (small, do before anything else): **A0** make the state screen a real screen: named sub-fields for table entries instead of JSON, and values saved in the client file (M-L; done when a saved client reopens with the same state entries). Until A0 lands, B and C keep new parameters flat (one parameter per box), which suits both screens. **C0** the `local_*` gate test (S).

## 4. Sizes

S = under half a session (a map or one worksheet). M = one module with tests, screen and map. L = several linked forms.
"NR" = part-year/nonresident return. "Typed" = the amount is entered, not computed. Business form names marked (?) must be confirmed on the agency's 2025 list first.

## 5. Workstream A: CA IL NC MA MD MN AL LA TX MS UT ID HI AR MT ND

| # | Return | Module today | Missing | Print / screen | Source | Size | Done when |
|---|---|---|---|---|---|---|---|
| A1 | CA 540NR (NR) | `state_ca_540nr` lines 7-125 | Schedule CA (540NR) Parts I-III by column | neither; form is fillable | 540NR, 540nr-ca pinned | M | Part II column E total equals line 32 input |
| A2 | CA credits | typed on 540 lines 40-45, 75 | FTB 3514 (CalEITC, YCTC, FYTC), 3506 child care, 3519 | neither | 3514 + booklet, 3506 pinned | L | booklet EITC table rows reproduced |
| A3 | CA 540 schedules | typed | Schedule CA (540), Schedule P (AMT), itemized deduction limit; map lines 100, 110-115 | 540 mapped except 7 lines | 540-ca, 540-p pinned; Schedule CA instructions are in the 540 booklet (confirm) | L | Schedule CA totals feed lines 14 and 16 |
| A4 | CA 100, 100S | none | tax side, minimum franchise tax, Schedules F/H/R minimum set, 3805Q NOL | neither; fillable | pinned with booklets | L | first-year, minimum-tax and S rate cases by hand |
| A5 | CA 565, 568 | none | 568 LLC fee table, $800 tax, Schedule K; 565 same | neither; fillable | pinned with booklets | L | each fee bracket edge tested |
| A6 | IL-1040 remainder | `state_il_il1040` 1-41, NR, ICR, EITC | Schedule M, Schedule CR, UT worksheet, NR Steps 3-4; map lines 1, 6, 10 | IL-1040 mapped; NR, ICR, EITC, CR not | CR pinned; Schedule M form not found | M | NR Column B lines add to today's typed totals |
| A7 | IL-1120, 1120-ST, 1065 | none | base income, apportionment, replacement tax, NLD | neither; fillable | pinned with instructions | L | 1120 tax + replacement tax by hand; 1065 1.5% case |
| A8 | NC D-400 remainder | `state_nc_d400`, Sch. A | Schedule S lines, PN Part B, D-400TC credits | D-400 mapped (not line 13); schedules not | need Schedule S, PN, TC forms | M | Schedule S totals feed 7 and 9 |
| A9 | NC CD-405, CD-401S, D-403 (?) | none | income and franchise tax | neither | guessed URLs 404; find | L | franchise minimum and rate by hand |
| A10 | MD 502 remainder | `state_md_502` with county rates | pension exclusion, two-income, EIC and poverty worksheets, 502CR, 502SU, 502CG | 502 mapped | 502, booklet pinned; 502CR etc. needed | L | booklet pension worksheet example |
| A11 | MD 505 (NR) + 505NR, 515 | none | nonresident tax, special nonresident rate | neither; fillable | 505 and booklet pinned; 505NR may be in the booklet; 515 needed | M | 505NR factor by hand |
| A12 | MD 500, 510 | none | corporate tax, apportionment; PTE tax | neither; fillable | forms pinned; instructions needed | M | rate and apportionment case |
| A13 | MA Form 1 remainder | `state_ma_form1` | 5.85% option, Schedules B, D, HC penalty, X/Y; excess exemption worksheets; map 28 unmapped lines | Form 1 partly mapped | Form 1 pinned; schedules needed | M | surtax edge and HC table tested |
| A14 | MA 1-NR/PY, then 355, 355S, 3 | none | all | neither | mass.gov answered 403/404; recheck once | L | NR ratio by hand |
| A15 | MN M1 remainder | `state_mn_m1` | M1M, M1SA, M1C, M1WFC (child and working family), M1REF, M1RENT; dependent standard deduction | page 1 of M1 is unmapped (13 lines) | M1 pinned; schedules needed | L | credit phase-out table rows |
| A16 | MN M1NR, then M4, M8, M3 | none | all | neither | guessed M1NR URL 404; find | L | M1NR ratio by hand |
| A17 | AL 40NR (NR) | none | all; reuse Form 40 tables | neither; fillable | pinned; booklet needed | M | ratio of AL to total income by hand |
| A18 | AL 20C, 20S, 65, BPT | front pages | 20C lines 20-22, AB, B-1, BC; 65 lines 33+; 20S schedules; BPT return | not mapped; 20S and 65 have no screen; all fillable | 20C, 20S, 65 pinned; BPT not found | L | 20C prints with Schedules A-E |
| A19 | LA IT-540 | `state_la*` | one entry point for lines 7-47 (none today, so **no screen**); Schedules C, E, F, H, J | none; fillable | pinned | M | worked return from line 7 to 47 |
| A20 | LA IT-540B (NR), CIT-620, IT-565 (?) | CIT-620 Schedule H only | all else | none | IT-540B URL 404; CIT-620 file not pinned | L | NR ratio by hand |
| A21 | TX franchise 05-158-A/B, 05-169, 05-163 | `state_tx_franchise` | revenue and COGS/compensation line build, page B, EZ report, 05-102/05-167 | none; 05-158 fillable | 05-158-A pinned; others needed | L | item 10-37 result keys match the form; printed |
| A22 | MS 80-105, 83-105, 84-105 | modules built | print only; 80-108 schedules; 80-160/161 unverified | three fillable forms, none mapped | pinned; 80-108/160/161 need owner | M | all three printed |
| A23 | MS 80-205 (NR) | none | all | neither | 403 | M | ratio by hand |
| A24 | UT TC-40 | unverified, 4-43 | TC-40A, TC-40B (NR), TC-40W; TC-20, 20S, 65 | not mapped | 403; third-party copy only | L | label shows on output |
| A25 | ID 40 remainder, Form 43 (NR), 41, 41S, 65 | `state_id_40` | 39R, 39NR, 44; Form 43 | 40 mapped except 6; 43 fillable | 43 pinned; others needed | L | food credit by months |
| A26 | HI N-11, N-15 (NR), N-30, N-35, N-20 | `state_hi_n11` | capital gains worksheet, food/excise and renters credits, dependents; N-15 | N-11 flat, unmapped | N-11, N-15 pinned; others needed | L | capital gains worksheet example |
| A27 | AR AR1000F, NR, AR1100CT, AR1100S, AR1050 | lines 25-30 + settlement helper | one entry point for the whole return, low income table, statuses 4 and 5, NR proration | none | tables, instructions pinned; no form PDF found | L | full return, printed |
| A28 | MT Form 2 remainder, NR, CIT, PTE (?) | `state_mt_form2` | Schedules I-IV, 2EC; map 1, 5, 15 | page 1 mapped | Form 2 pinned (schedules inside: confirm) | M | NR ratio by hand |
| A29 | ND-1 remainder, ND-1NR, 40, 60, 58 | `state_nd_nd1` | ND-1NR, ND-1SA, ND-1CR, ND-1TC; map 31, 34, 35 | mapped | ND-1 pinned; ND-1NR URL 404 | M | NR ratio by hand |

## 6. Workstream B: NY (with NYC, Yonkers) GA VA NJ MI WI CT SC IA NE ME RI VT DC NH WA AK

| # | Return | Module today | Missing | Print / screen | Source | Size | Done when |
|---|---|---|---|---|---|---|---|
| B1 | NY IT-203 (NR) | `state_ny_it203` 19-70 | IT-203-B, IT-203-ATT, income lines by column, IT-360.1 (NYC/Yonkers part-year) | neither; fillable | all pinned except IT-360.1 (URL 404) | M | column totals equal line 31 |
| B2 | NY credits | `state_ny_credits` | IT-216 (State and NYC), NYC EIC (IT-215 Worksheet C), IT-213/215 maps; connect to IT-201 lines 63-70 | neither | pinned | M | IT-216 instruction table rows |
| B3 | Yonkers and NYC on the State return | typed | Yonkers resident surcharge (IT-201 line 55), Y-203, NYC line 51 one-spouse case, line 47 gift worksheet, MCTMT 54a-e | Y-203 neither | IT-201-I, Y-203 pinned | M | surcharge by hand from the worksheet |
| B4 | NY IT-196, IT-201-ATT | typed | itemized deduction, other credits; IT-201 map ranges (20-31, 63-71, 80-82) | fillable | pinned; IT-196-I needed | M | line 49 limit cases |
| B5 | NY CT-3, CT-3-S, IT-204, IT-204-LL | none | three-base tax, fixed dollar minimum, MTA surcharge refused or built | neither; CT-3 files flat, IT-204 fillable | CT-3, CT-3-S + instr., IT-204 pinned; IT-204-LL needed | L | fixed dollar minimum table edges |
| B6 | NYC UBT, corporate (NYC-202, 204, 2, 2S) (?) | none | all; NYC credit for UBT | neither | nyc.gov 403 | L | pass 3 |
| B7 | GA Form 500 | `state_ga_form500` + Sch. 1, 3 | screen row missing for the individual return; IND-CR; UET | not mapped; no screen | Form 500 pinned (blank for printing) | M | all 500 pages printed incl. Schedule 3 |
| B8 | GA 600, 600S, 700 | 600 Sch. 1-9; 600S Sch. 5-8 | 600S 1-4, 9-12; 700 | 600 result is nested (`s1`..`s9`), needs line keys; flat PDFs | pinned | M | 600 page 1 printed |
| B9 | VA 760PY, 763 (NR) | 763 built | 760PY module; 763 ADJ; screens | neither; both fillable | pinned with instructions | M | 760PY two-column case |
| B10 | VA 760 remainder | `state_va_form760` | Schedule ADJ, A, CR (EITC, low income), OSC, VAC; connect age and STA worksheets; map 9, 19b | mapped | 760 pinned; schedules needed | M | Schedule ADJ totals feed 4, 7 |
| B11 | VA 500, 502 | none | corporate tax, 500A apportionment; PTE | neither; fillable | forms pinned; instructions needed | M | 6% case with factor |
| B12 | NJ-1040, NJ-1040NR | both built | maps (digit boxes), NR screen, COJ credit, NJ-BUS, property tax worksheets | none | pinned | M | both printed |
| B13 | NJ CBT-100, CBT-100S, NJ-1065 | none | all | neither | the live files are 2026; 2025 path needed | L | |
| B14 | MI-1040 | unverified, 9-39 | Schedule 1, W, NR; MI-1040CR; home heating refused | not mapped | 403; third-party copy | M | label shows on output |
| B15 | MI cities (Detroit and the other city returns) | none | shared city engine: resident/nonresident rate, exemption, credit for other city | neither | Detroit is a State form (403); each city's page | L | one worked return per rate pair |
| B16 | MI CIT, flow-through entity tax (?) | none | all | neither | 403 | L | pass 2 |
| B17 | WI Form 1 remainder, 1NPR (NR) | `state_wi_form1` | 1NPR; school property tax, working families, Schedules AD, SB, CR, OS, WI-2441; add lines 14-20, 30-36 to the result | Form 1 mapped; 1NPR flat | 1NPR + instructions pinned; schedules needed | L | page 19/20 credit table rows |
| B18 | WI Form 4, 5S, 3 | none | all | neither | Form 4 pinned; rest needed | L | |
| B19 | CT-1040 remainder, 1040NR/PY | `state_ct_1040` | NR/PY; CT-EITC, IT Credit, Schedule 1 worksheets (Social Security, pension); add 27-29, 20b-d to the result | 1040 mapped; NR/PY flat | NR/PY pinned; its instructions needed | M | Schedule 1 feeds 2 and 4 |
| B20 | CT-1120, CT-1065/1120SI | none | all | neither | needed | L | |
| B21 | SC1040 | `state_sc_sc1040` | Schedule NR, I-335, SC1040TC, lines f-w | not mapped (flat, booklet) | booklet pinned; Schedule NR may be inside (check), URL 404 | M | printed; NR ratio |
| B22 | SC1120, SC1120S, SC1065 | none | all | neither | guessed URL 404 | L | |
| B23 | IA 1040 | `state_ia_1040` | Schedule 1, IA 126 (NR), 130, 148; district rate table instead of a typed rate | not mapped (flat) | IA 1040, instructions pinned; 126 needed | M | table rate for sample districts |
| B24 | IA 1120, 1120S, 1065 | none | all | neither | needed | L | |
| B25 | NE 1040N | `state_ne_1040n` | Schedules I, II, III (NR); map 4, 16, ranges | mapped | 1040N pinned (schedules inside: confirm) | M | Schedule III ratio |
| B26 | NE 1120N, 1120-SN, 1065N | none | all | neither | needed | L | |
| B27 | ME 1040ME, RI-1040, VT IN-111 | unverified | NR schedules (ME NR, RI-1040NR, IN-113), credits (ME PTFC/STFC, RI-1040H, IN-112), use tax | not mapped | 403; third-party copies | L | label shows on output |
| B28 | ME, RI, VT business | none | all | neither | 403 | L | pass 2 |
| B29 | DC D-40, D-40B, D-20, D-30, D-65 | `state_dc_d40` | Schedules S, I, U, H; D-30 (unincorporated business) | not mapped (flat, booklet pages 46-48) | D-40 book pinned; others needed | L | D-40 printed |
| B30 | WA capital gains excise; AK corporate; NH BET and BPT | none (notes only) | all | neither | guessed WA URL 404; NH 403; AK not tried | L | no-tax notes confirmed from an official page |

## 7. Workstream C: PA OH (with locals) IN AZ MO CO OR KY OK KS DE WV NM FL TN, and all shared local taxes

| # | Return | Module today | Missing | Print / screen | Source | Size | Done when |
|---|---|---|---|---|---|---|---|
| C1 | OH IT 1040 remainder | `state_oh_it1040`, printed | Schedule of Business Income (deduction, 3% rate), Schedule of Adjustments lines, IT RC, credit totals lines 10, 36, 40 | 1040 + credits mapped; other pages of the bundle not | bundle and booklet pinned | M | $250,000 deduction cases incl. MFS |
| C2 | OH IT NRC (NR) | refused | nonresident credit | neither | URL 404 | M | booklet example |
| C3 | OH SD 100 school district tax | none | traditional and earned income bases, rate table | neither; flat | SD 100 pinned; rates in booklet (confirm) | M | one district of each base |
| C4 | PA-40 schedules | `state_pa_pa40` with SP | Schedule O, SP print, UE, NRH, A/B/C/D/E, G-L; per-spouse line 10 | PA-40 mapped; SP and O fillable, not mapped | SP, O pinned; rest needed | L | SP and O printed |
| C5 | PA local earned income tax (Act 32), LST | none | resident/nonresident EIT, credit for out-of-state and Philadelphia tax; municipality rates typed with the source named | neither | dced.pa.gov path 404 | M | resident above and below work-place rate |
| C6 | Philadelphia (wage, NPT, SIT, BIRT) | none | NPT and school income tax first | neither | 403 | L | |
| C7 | PA-20S/PA-65, RCT-101 | none | all | neither | guessed URLs 404 | L | |
| C8 | OH municipal (Columbus, RITA, CCA, Cincinnati, Toledo, Dayton, Akron) | none | one engine: taxable wages, net profit, credit for tax paid with credit rate and limit; city table | neither | paths 404 or not a PDF; find each | L | one worked return per credit type |
| C9 | OH IT 4738, IT 1140, CAT (?) | none | pass-through entity tax first | neither | needed | L | |
| C10 | IN IT-40 remainder, IT-40PNR (NR) | `state_in_it40` with county tax | Schedules 1, 2, 5, 6; county tax for nonresidents; Perry County | IT-40 mapped; Schedule 3 and CT-40 not | IT-40, 3, CT-40 pinned; PNR needed (guessed id gave another form) | M | county of work vs residence |
| C11 | IN IT-20, IT-20S, IT-65 | none | all | neither | forms.in.gov ids needed | L | |
| C12 | AZ 140PY, 140NR | none | both | neither; fillable | forms pinned; booklets needed | M | AZ ratio by hand |
| C13 | AZ 140 remainder; 120, 120S, 165 | `state_az_140` | Schedule A, 301, 309; map 29a, 29b, 34c | 140 mapped | corporate URL 404 | L | |
| C14 | MO-1040 remainder, MO-NRI (NR), MO-CR | `state_mo_1040` | MO-A, MO-NRI, MO-CR, property tax credit (MO-PTS); map 6, 29, 30 | mapped | MO-NRI pinned; rest needed | M | NRI percent by hand |
| C15 | Kansas City RD-109, St. Louis E-1 | none | 1% earnings tax, workdays for nonresidents | neither | 403, 404 | S-M | workday ratio |
| C16 | MO-1120, 1120S, 1065 | none | all | neither | needed | L | |
| C17 | CO DR 0104 remainder, 0104PN (NR), 0112, 0106 | `state_co_0104` | 0104AD, 0104CR, 0104PN | 0104 mapped | 0104PN 403; the served DR 0112 file could not be confirmed as 2025 (not pinned); PN may be in Book104 | L | PN ratio by hand |
| C18 | Colorado city occupational taxes | none | flat monthly employee tax: note only | none | needed | S | |
| C19 | OR-40-N, OR-40-P (NR) | none | both | neither; fillable | pinned; instructions needed | M | Oregon percentage by hand |
| C20 | OR-40 remainder; OR-20, 20-S, 65 | `state_or_form40` | OR-A, OR-ASC, Kids Credit Part B | mapped | OR-20 pinned; rest needed | L | |
| C21 | Portland Metro SHS, Multnomah PFA (personal and business) | none | thresholds, credit for withholding | neither | 404 | M | threshold edges |
| C22 | KY 740, 740-NP (NR) | unverified | Schedule A, M, ITC, P; NP | not mapped | 403; third-party | M | label shows on output |
| C23 | KY local occupational tax (Louisville OL-3, Lexington, others) | none | wage and net-profit rates; standard State form | neither | 403 | M | |
| C24 | KY 720, PTE, LLET | none | all | neither | 403 | L | |
| C25 | OK 511 | `state_ok_form511` lines 9-14a only | lines 1-8, 14b-42, 511-A to H; 511-NR | not mapped (flat, packet pages 42-49) | packet pinned; NR URL 404 | L | full return printed |
| C26 | OK 512, 512-S, 514 | none | all | neither | needed | L | |
| C27 | KS K-40 | `state_ks_k40` | Schedule S Part A and B (NR), A | fillable copy marked do-not-submit: print flat or ask | pinned | M | NR ratio |
| C28 | KS K-120, K-120S; Kansas local intangibles tax | none | all | neither | needed | L | |
| C29 | DE PIT-NON (NR), PIT-RSA, status 4 | `state_de_pitres` | all three | PIT-RES mapped; PIT-NON not | PIT-NON pinned; instructions needed | M | DE ratio |
| C30 | Wilmington wage and net profits; DE 1100, 1100S, 300 | none | all | neither | Wilmington 403 | L | |
| C31 | WV IT-140 | `state_wv_it140` | Schedule M, Schedule A (NR), E, HEPTC-1, SCTC-A, UT | not mapped (flat, booklet pages 3-16) | booklet pinned | M | Schedule A ratio; printed |
| C32 | WV city user fees (note only); CIT-120, PTE-100 | none | all | neither | needed | L | |
| C33 | NM PIT-1 | `state_nm_pit1` | PIT-ADJ, PIT-RC, PIT-CR, PIT-B (NR) | not mapped (flat, packet) | packet pinned | M | PIT-RC table rows |
| C34 | NM CIT-1, PTE, S-Corp | none | all | neither | needed | L | |
| C35 | FL F-1120 | main form + Schedules I-IV, printed | Schedules V, R, III-D; print of Schedules I-IV; F-2220 | page 1-2 mapped; Schedules pages 3-6 not | pinned | M | Schedule IV flows to line 7 |
| C36 | TN FAE 170 | `state_tn_fae170` | Schedules D, E, G, J, N-R, T; FAE 173, 174 | not mapped | form not found (404/403) | L | |
| C37 | Other local income or payroll taxes: Birmingham and other AL cities, Newark and Jersey City, San Francisco, Denver, WV cities, NY MCTMT for the self-employed | none | list each with rate, base and who files; build only those an individual or small business files | none | each city page | M | table in `docs/plans/status/c.md` |

## 8. Last tier (all streams)

Fiduciary returns (CA 541 and NY IT-205 are pinned), estimated-tax penalties, amended returns, composite and withholding returns, and city or State e-file. Not needed to call the section complete for individuals and small businesses.

## 9. Section complete when

1. Every state with an income tax has a resident and a part-year/nonresident return with D1-D5, or a blocker row marked "needed from owner".
2. C, S and partnership returns exist for every state that has them, or a blocker row.
3. The city, county and school taxes above are built or have a blocker row.
4. `docs/WHAT_IS_MISSING.md` section 6 is replaced by the per-state table built from the three status files.
5. A person has reviewed the line rules. That step is the owner's, and nothing is switched on before it.
