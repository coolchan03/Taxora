# Blockers

One row per blocked item. "Rechecked" is empty until someone tries again. A 403 is never worked around. "Not tried" means exactly that.
A secondary (third-party) source is allowed only if labeled unverified everywhere; it is never pinned. "Needed from owner" is filled only when no secondary source works, or when an official copy should replace one in use.
A guessed URL that returned 404 does not prove the form is missing: look at the agency's form list first.

## Workstream A (CA IL NC MA MD MN AL LA TX MS UT ID HI AR MT ND)

| Item | What blocks it | First noted | Rechecked | Official source tried | Secondary source tried | Needed from owner |
|---|---|---|---|---|---|---|
| MS 80-205, 80-107, 80-108, 80-160, 80-161, 80-401 blank forms | 403, then 404 | 2026-12-22 | 2026-12-23 | dor.ms.gov (web search finds only older years) | efile.com lists the 2025 form without a copy; 80-205 and Schedule A are computed from the official 80-100 instructions, 80-160 and 80-161 stay unverified | official 2025 Forms 80-205, 80-107, 80-108, 80-160, 80-161, 80-401 |
| UT TC-40 set (TC-40, TC-40A, TC-40B, TC-40S, TC-40W), TC-20, TC-20S, TC-65 | 403 | 2026-12-22 | 2026-12-23 | tax.utah.gov/forms/current | incometaxpro.com (in use for the TC-40 set, unverified); none tried for TC-20, 20S, 65 | official 2025 TC-40 set, TC-20, TC-20S and TC-65 with instructions |
| TX 05-169, 05-160, 05-102, 05-167 blanks | 403 (the pinned 05-158-A file also holds page B; 05-914 was fetched earlier) | 2026-12-23 | 2026-12-23 | comptroller.texas.gov/forms | not tried | official 2025-report 05-169, 05-160, 05-102 and 05-167 (and the 2026-report set) |
| NC D-403 (partnership), D-407 (fiduciary) | 404 on guessed names | 2026-12-23 | | ncdor.gov/tax-forms | not tried | |

Found and removed from this list on 2026-12-23: MA 1-NR/PY, 355 and 355S (mass.gov lists), AR AR1000F and AR1000NR, NC CD-405 and CD-401S (ncdor.gov/tax-forms/2025-...), MN M1NR, LA IT-540B, ND-1NR, IL Schedule M, AL PPT and CPT.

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

| Item | What blocks it | First noted | Rechecked | Official source tried | Secondary source tried | Needed from owner |
|---|---|---|---|---|---|---|
| OH IT NRC | 404 on guessed names | 2026-12-22 | 2026-12-23 | dam.assets.ohio.gov `.../2025/it-nrc.pdf` | not tried | |
| OH cities: Columbus, CCA, RITA | 404 (Columbus, CCA); RITA link is a web page | 2026-12-23 | | columbus.gov, ccatax.ci.cleveland.oh.us, ritaohio.com | not tried | |
| PA Act 32 return | 404 on guessed name | 2026-12-23 | | dced.pa.gov | not tried | |
| Philadelphia NPT | 403 | 2026-12-23 | | phila.gov/media | not tried | |
| PA RCT-101, PA-20S/65, Schedule NRH | 404 on guessed names | 2026-12-23 | | pa.gov formsandpublications | not tried | |
| Kansas City RD-109 | 403 | 2026-12-23 | | kcmo.gov | not tried | |
| St. Louis E-1 | 404 on guessed name | 2026-12-23 | | stlouis-mo.gov | not tried | |
| CO DR 0104PN | 403 | 2026-12-23 | | tax.colorado.gov `DR0104PN_2025.pdf` | not tried | |
| CO DR 0112 | file served, tax year not confirmed on its first pages | 2026-12-23 | | tax.colorado.gov `DR0112_2025.pdf` | not tried | |
| Portland Metro and Multnomah | 404 on guessed name | 2026-12-23 | | portland.gov | not tried | |
| KY 740 packet, 740-NP, 720 | 403 | 2026-12-22 | 2026-12-22 | revenue.ky.gov | third-party copy in use for Form 740 (unverified) | official 740 packet |
| Louisville OL-3 | 403 | 2026-12-23 | | louisvilleky.gov | not tried | |
| Wilmington returns | 403 on a guessed path | 2026-12-23 | | wilmingtonde.gov | not tried | |
| OK 511-NR | 404 on guessed name | 2026-12-23 | | oklahoma.gov | not tried | |
| TN FAE 170 form | 404 (form); the pinned instructions link now answers 403 | 2026-12-22 | 2026-12-23 (form) | tn.gov | not tried | FAE 170 form if the recheck fails |
| AZ Form 120 | 404 on guessed name | 2026-12-23 | | azdor.gov | not tried | |
| IN IT-40PNR | document number unknown | 2026-12-23 | | forms.in.gov `Download.aspx?id=16917` (Schedule IT-40NOL) | not tried | |

## Every stream

| Item | What blocks it | First noted | Rechecked | Official source tried | Secondary source tried | Needed from owner |
|---|---|---|---|---|---|---|
| Review of the state line rules | no second person has reviewed any state | 2026-12-22 | | not applicable | not applicable | a preparer's review before the switch is turned on |
