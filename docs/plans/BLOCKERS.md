# Blockers

One row per blocked item. "Rechecked" is empty until someone tries again. A 403 is never worked around. "Not tried" means exactly that.
A secondary (third-party) source is allowed only if labeled unverified everywhere; it is never pinned. "Needed from owner" is filled only when no secondary source works, or when an official copy should replace one in use.
A guessed URL that returned 404 does not prove the form is missing: look at the agency's form list first.

## Workstream A (CA IL NC MA MD MN AL LA TX MS UT ID HI AR MT ND)

| Item | What blocks it | First noted | Rechecked | Official source tried | Secondary source tried | Needed from owner |
|---|---|---|---|---|---|---|
| MA Form 1-NR/PY, 355, instructions | 403 on the first path, 404 on others | 2026-12-23 | | mass.gov `/doc/2025-form-1-nrpy-.../download`, `/doc/2025-form-1-nrpy/download`, `/doc/2025-form-355-.../download` | not tried | |
| MS 80-108, 80-160, 80-161, 80-205 | 403 | 2026-12-22 | 2026-12-22 (108/160/161) | dor.ms.gov | not tried | official 2025 copies |
| UT TC-40 set | 403 | 2026-12-22 | 2026-12-22 | tax.utah.gov/forms/current | incometaxpro.com (in use, unverified) | official TC-40 and instructions |
| AR AR1000F form PDF | 404 on guessed names | 2026-12-22 | 2026-12-23 | dfa.arkansas.gov `2025_AR1000F.pdf`, `2025_AR1000F_FI.pdf` | not tried | |
| NC CD-405 | 404 on guessed names | 2026-12-23 | | ncdor.gov `/2025-cd-405-...` | not tried | |
| MN M1NR | 404 on guessed name | 2026-12-23 | | revenue.state.mn.us `m1nr-25.pdf` | not tried | |
| LA IT-540B | 404 on guessed name | 2026-12-23 | | dam.ldr.la.gov | not tried | |
| ND Schedule ND-1NR | 404 on guessed name | 2026-12-23 | | tax.nd.gov | not tried | |
| IL Schedule M | 404 on guessed name | 2026-12-23 | | tax.illinois.gov `schedule-m.pdf` | not tried | |
| AL Business Privilege Tax forms | 2025 URL not found | 2026-12-22 | | revenue.alabama.gov | not tried | |

## Workstream B (NY GA VA NJ MI WI CT SC IA NE ME RI VT DC NH WA AK)

| Item | What blocks it | First noted | Rechecked | Official source tried | Secondary source tried | Needed from owner |
|---|---|---|---|---|---|---|
| NYC-202, NYC-204 | 403 | 2026-12-23 | | nyc.gov finance downloads | not tried | |
| NY IT-360.1 | 404 on guessed name | 2026-12-23 | | tax.ny.gov `it3601_2025_fill_in.pdf` | not tried | |
| NJ CBT-100 for 2025 | the "current" file is the 2026 return | 2026-12-23 | | nj.gov `/pdf/current/cbt/cbt100.pdf` and instructions | not tried | |
| MI-1040 set and city returns | 403 | 2026-12-22 | 2026-12-23 | michigan.gov/taxes | third-party copy in use for MI-1040 (unverified; see `state_mi_1040.py`) | official MI-1040, Schedules 1, W, NR, MI-1040CR, City of Detroit forms |
| Grand Rapids GR-1040 | 404 on guessed name | 2026-12-23 | | grandrapidsmi.gov | not tried | |
| ME, RI, VT returns | 403 | 2026-12-22 | | maine.gov/revenue, tax.ri.gov, tax.vermont.gov | third-party copies in use (unverified) | official 1040ME, RI-1040, IN-111 with instructions |
| SC1040 Schedule NR, SC1120 | 404 on guessed names | 2026-12-23 | | dor.sc.gov | not tried | |
| NH business tax and I&D note | 403 | 2026-12-22 | | revenue.nh.gov | not tried | |
| WA capital gains return | 404 on guessed name | 2026-12-23 | | dor.wa.gov | not tried | |

## Workstream C (PA OH IN AZ MO CO OR KY OK KS DE WV NM FL TN, shared local)

Rechecked at the end of pass 1 and again at the end of pass 2 (both 2026-12-23). A 403 was never worked around. taxformfinder.org, the usual secondary copy, also answers 403.

| Item | What blocks it | First noted | Rechecked | Official source tried | Secondary source tried | Needed from owner |
|---|---|---|---|---|---|---|
| KY 740 packet, 740-NP, Schedules A, M, P, ITC, 720, PTE | 403 on every file (a wrong name gives 404, so the files exist) | 2026-12-22 | 2026-12-23 | revenue.ky.gov/Forms | third-party copies in use for the 740 family (UNVERIFIED) | 2025 Form 740, 740-NP, Schedules A, M, P, J, ITC, the 740 packet instructions (42A740(PKT)), Forms 720, 720U and PTE |
| Philadelphia forms | web pages open (rates used), every PDF 403 | 2026-12-23 | 2026-12-23 | phila.gov/media | city web pages: worksheets built, not the printed forms | 2025 Net Profits Tax return, School Income Tax return, BIRT return, Earnings Tax annual reconciliation |
| Kansas City RD-109, RD-109NR, RD-108 | 403 | 2026-12-23 | 2026-12-23 | kcmo.gov | search extracts: RD-109 worksheet built (UNVERIFIED) | 2025 RD-109, RD-109NR, RD-108 with instructions |
| Louisville OL-3 | 403 | 2026-12-23 | 2026-12-23 | louisvilleky.gov | the state's standard Form OL-D is built instead | 2025 Form OL-3 with instructions |
| Wilmington returns | 403 | 2026-12-23 | 2026-12-23 | wilmingtonde.gov | none found | 2025 City of Wilmington individual return (WCWT-5) and net profits return |
| PA Schedules G-L, NRH, C, OC | 404 on every name tried; the forms page lists no files in its text | 2026-12-23 | 2026-12-23 | pa.gov formsandpublications 2025 | taxformfinder 403 | 2025 PA-40 Schedules G-L, NRH, C, OC |
| TN FAE 170 form (calculated from its official instructions; no print) | 403 | 2026-12-22 | 2026-12-23 | tn.gov | taxformfinder 403 | Form FAE 170 kit for periods beginning in 2025 |
| NM CIT-1, PTE forms (CIT-1 is calculated from its official instructions; no print) | the state's file host shows no list; only the CIT-1 instructions were found | 2026-12-23 | 2026-12-23 | tax.newmexico.gov, realfile.tax.newmexico.gov | taxformfinder 403 | 2025 Form CIT-1 and Form PTE |
| CO DR 0112CR, corporate booklet | 403 on some files | 2026-12-23 | 2026-12-23 | tax.colorado.gov | not needed for the return itself | 2025 DR 0112CR and the DR 0112 booklet |
| St. Louis E-1CR | 404 | 2026-12-23 | 2026-12-23 | stlouis-mo.gov | none found | Form E-1CR |
| WV SCTC-A | the state accepts only the original it mails | 2026-12-23 | 2026-12-23 | tax.wv.gov | cannot be produced by software | nothing |
| Portland Schedule INC | online only, no 2025 PDF | 2026-12-23 | 2026-12-23 | portland.gov | calculated without a print | nothing |
| MO Schedule MO-NAI, Schedule PTE-BD | 404 | 2026-12-23 | 2026-12-23 | dor.mo.gov/forms | none found | 2025 Schedule MO-NAI and Schedule PTE-BD |
| DE Schedule K-1 for Form PRT-RTN | 404 | 2026-12-23 | 2026-12-23 | revenue.delaware.gov | none found | 2025 Form PRT-K1 |
| OR OR-21, OR-21-MD, OR-21-AP | no blank is posted (online filing only) | 2026-12-23 | 2026-12-23 | oregon.gov/dor | calculated from the official instructions, no print | nothing |
| Newark NJ payroll tax | 403 | 2026-12-23 | 2026-12-23 | newarknj.gov | payroll guides only | nothing; an employer return, not built |

Resolved: OK 512, 512-S, 513 and 514 packets (found on oklahoma.gov under corporate-income-tax); OH IT NRC; Columbus, CCA, RITA, Cincinnati, Toledo, Dayton, Akron; PA Act 32 (CLGS-32-1); PA RCT-101, RCT-103, REV-1200, PA-20S/65 and PA-41 (found on pa.gov);
St. Louis E-1, E-1R, E-234; CO DR 0104PN and DR 0112; Portland Metro and Multnomah; OK 511-NR; AZ 120, 301 and 309; IN IT-40PNR.

## Every stream

| Item | What blocks it | First noted | Rechecked | Official source tried | Secondary source tried | Needed from owner |
|---|---|---|---|---|---|---|
| Review of the state line rules | no second person has reviewed any state | 2026-12-22 | | not applicable | not applicable | a preparer's review before the switch is turned on |
