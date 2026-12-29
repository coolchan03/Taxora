# State triage (tax year 2025)

Generated 2026-12-22 from `ROADMAP.md`, `taxora/state_registry.py`, `data/*-2025-sources-sha256.json`, the
`taxora/state_*.py` modules, `BLOCKED_SOURCES.md` and `KNOWN_ISSUES.md`. "Pinned" means the file is in a
`data/<code>-2025-sources-sha256.json` pin list with its SHA-256. Pins are not a coverage claim: a pinned form
still needs a module, tests and a print mapping before it counts as complete (`docs/STATE_PACKAGE_TEMPLATE.md`).
All modules stay gated by `require_state_package`. Since 2026-12-29 the state packages are active review copies by default (`TAXORA_STATES` unset or 1). The table below is a historical 2026-12-22 snapshot; `docs/STATE_REVIEW.md` holds the current coverage.

## Triage

| State | What exists | 2025 official pins | Missing | Smallest next unit |
|---|---|---|---|---|
| MS | 17 gated modules: 80-105 (`state_ms.py`), 80-320 interest and penalty (`state_ms_form80_320.py`, built this pass), 83-105/83-110/83-122/83-125/83-150/83-155, 84-105/84-110/84-122/84-161/84-401 | 16: 80-100 instr, 80-105, 80-320, 83-100 instr, 83-105, 83-110, 83-122, 83-125, 83-150, 83-155, 84-100 instr, 84-105, 84-110, 84-122, 84-161, 84-401 | Form 80-160 and 80-161 (credits, line 18/26): locally present but not pinned, so `state_ms_individual_credits` stays UNVERIFIED. Form 80-108 Schedule N not pinned. Nonresident 80-205 not pinned. | Pin 80-160/80-161 (official Rev. 09/25 copies, hash them, add to the pin list), then re-gate the credits module. |
| AL | Form 40 (`state_al_form40.py`), Form 20C lines 1-19 (`state_al_form20c.py`), Form 20S (`state_al_form20s.py`), Form 65 (`state_al_form65.py`), tables | 7: 40, 40 instr (bk), 20S, 65, 20C, 20C instr, 20C Sch. A/B instr | Schedules B, C, D-1, E built (second pass). 20C lines 20-22, Schedules AB, B-1, BC, D-2 not built | 20C page 1 lines 20-22. |
| AR | AR1000F (`state_ar_ar1000f.py`), 2025 tax table JSON | 2: tax tables, AR1000F/NR instructions | Line 7 credits and lines 33-51 built from instructions (second pass). Form PDF not pinned; Low Income table, NR not built | Pin the AR1000F form PDF, then the Low Income table. |
| FL | F-1120N corporate (`state_fl_f1120.py`) | 2: F-1120N instr, F-1120 | Schedules I-IV built (second pass). Schedules III-D, V, R not built | Schedule R. |
| GA | Form 500, Net Worth tax, Schedule 1, Schedule 3, other-state credit; Form 600S Schedules 5-8 (`state_ga_form600s_income.py`) | 6: IT-511, IT-611S, IT-611, printed 600, 600S, 700 | 600S Schedules 1-4 and 9-12; Form 600 Schedules 1-9 built (second pass); Form 700 not built | 600S Schedule 1 (income tax) with the Schedule 10 80% NOL limit. |
| IL | IL-1040 resident lines 1-41 (`state_il_il1040.py`, second pass) | 2: IL-1040, instructions | Schedules M, IL-E/EITC, ICR, CR, NR | Schedule IL-E/EITC. |
| PA | PA-40 resident lines 1a-36 (`state_pa_pa40.py`, second pass) | 2: PA-40, booklet | PA schedules, SP forgiveness | Schedule SP. |
| KY | Nothing | 0 | Form 740 packet, Schedule A, 740-NP: every revenue.ky.gov URL returns 403 here | Blocked on a source file. Record unblock: place the 2025 740 packet in the reference folder. |
| LA | IT-540 (`state_la.py`), credits (`state_la_credits.py`); registry status "partial" | 2: IT-540 form, IT-540 instr | CIT-620 corporate source and full return not pinned in the list; return incomplete per registry | Pin CIT-620 (already noted in registry sources) or close the IT-540 review items. |
| NC | D-400 (`state_nc_d400.py`) | 2: D-401I instr, D-400F | Schedule A built (second pass). Schedules S, PN, AM, D-400TC not built | Schedule S. |
| OK | Form 511 lines 9-14a (`state_ok_form511.py`) | 1: 511 packet (instructions, form, tax table) | Lines 1-8, 14b-42, Schedules 511-A to 511-I, 511-NR | Schedule 511-A/B (lines 1-7). |
| SC | SC1040 (`state_sc_sc1040.py`) | 3: SC1040 instr, SC1040TT, IIT packet | Worksheets p, q, t, w built (second pass). Schedule NR, I-335, SC1040TC not built | Pin and build I-335. |
| TN | FAE 170 (`state_tn_fae170.py`) | 1: FAE 170 instr | The FAE 170 form PDF is not pinned | Pin the FAE 170 form. |
| TX | Franchise tax 05-158 pass-through (`state_tx_franchise.py`) | 1: 05-158-A | Other TX franchise report forms not pinned | Pin the next TX franchise form the module depends on. |
| VA | Form 760 (`state_va_form760.py`) | 2: 760 instr, 760 form | Age deduction and STA worksheets built (second pass). Schedules ADJ, A, CR, OSC not built | Schedule ADJ. |
| WV | IT-140 (`state_wv_it140.py`), tax tables | 3: IT-140 forms and instr, rate schedules, tax table | Line 5 exclusion and Schedule FTC-1 built (second pass). Schedule M and other credits not built | Schedule M. |

Other registry codes (the 35 remaining codes in `STATE_CODES`) have no package and are unsupported (`jurisdiction_status`).

## Unit built this pass: Mississippi Form 80-320

- `taxora/state_ms_form80_320.py`: underestimate of estimated tax (lines 1-11, columns A-D), first-time home buyer
  penalty (line 12), late filing (lines 13-14), late payment interest and penalty (lines 15-18), total (line 19).
- Gated by `require_state_package("MS")`. Pinned PDF `80320258.pdf`, SHA-256 matches the pin list.
- Hand-checked against the printed worked example, plus cap, minimum, refusal and switch-off tests in
  `tests/test_state_ms_form80_320.py`.
- Refused, fail closed: farming or fishing exception, late-after-due-date exception, line 3 zero with liability over $200,
  a line 4 that does not split into whole cents, and a $100 minimum that conflicts with the 25% cap.

## Not in the table

`ROADMAP.md` lists these as a draft that the owner has not confirmed (`BLOCKED_SOURCES.md`). Only the 15 codes in
the table have a package or a pin. The registry's `PRIORITY` codes (TX, MS, LA) are covered above.

State depth pass (branch work/state-depth): part-year or nonresident paths for CA, NY, PA, IL, NC, VA (763), NJ and credit schedules for NY, PA, IL, OH, NC; see KNOWN_ISSUES.md. The table above predates it.

Second pass (2026-12-22): IL and PA pinned and started. CA, NY, MA, CO, UT serve 2025 files and are not yet pinned (KNOWN_ISSUES.md STATE-BLOCK-2).

Third pass (2026-12-22): AZ, CA, CO, CT, IA, ID, KS, MA, MT, ND, NE, NJ, NY and OR pinned and started as gated resident returns (KNOWN_ISSUES.md STATE-3A). UT is blocked (STATE-UT-1). These are not in the table above.
