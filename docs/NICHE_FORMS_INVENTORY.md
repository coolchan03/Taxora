# Niche federal 2025 forms inventory

## Update 2026-12-30 (Schedule P and audit pass)
This block supersedes the older blockers below.
- **Schedule P (Form 706) is built and printable** from the official Rev. August 2025 `f706scp--2025.pdf` (pinned in `data/irs-2025-pdf-sha256.json`, SHA-256 `0d821a022c21b38d18172253d4a7711cfc979f7b3f715fd0c0a630ccc66b0b65`, 57,733 bytes). The map has 26 checked fields; `taxora/form706_schedule_p.py` computes parts 1-11, `706sp` is wired into Calculate (`CALCS` now 140, 190 mapped screens, 50 print-only), `print_set.py` maps it to `f706scp--2025.pdf`, and it is listed in the 706 no-printed-sequence group.
- **Form 8980** is pinned as XFA-only `f8980.pdf` (Rev. December 2024, 243,380 bytes, 0 AcroForm fields) in `data/irs-bba-pdf-sha256.json`. A reviewed workpaper engine now exists (`taxora/form8980.py`, from pinned Pub. 5346) plus a labeled review copy (`form8980_review_pdf`); there is still no flat official-form print.
- **Forms 8985/8986** have an official XFA data-fill path (`taxora/xfa_fill.py`); Adobe Reader is required to display or print it, and the labeled text review copies remain. There is no flattened official-form print.
- **Form 8813:** tax year 2025 stays blocked (only Rev. December 2026 served). Tax year 2026 is built from pinned `f8813--2026.pdf` as a direct voucher helper (`taxora/form8813.py`), not a 2025 form or screen.
- **Schedule R-1:** the 40% reading is resolved from pinned `f706sr--2025.pdf` Part III line 9 (line 8 x 40%; `i706` page 52 is a drafting typo); second-person review remains open.
- **Fixed-asset state schedules:** a PA 2025 workpaper is built from pinned PA-40 sources; all other states remain not built.
- **Still open:** 8980/8985/8986 flattened official printing; R-1 second-person review; fixed-asset state schedules other than PA; 1120-PC M-3 map/engine; 1065 Schedule M-3 2025 pin. `scripts/verify_irs_manifest.py` verifies 334 PDFs.

## Update 2026-12-29 (third niche pass; release 1.0.12)
This block supersedes the older blockers below.
- Schedule M-3 (Form 1120-F): pages 2-4 table keys are now printed line/column keys; Part II/III rows, totals and Part I line 11 write back to the screen through Calculate. Page 1 line 10 stays in `w6`.
- Schedule R (Form 990): the served Rev. December 2024 `f990sr.pdf` is a fillable AcroForm PDF (pinned in `data/irs-990-schedules-pdf-sha256.json`); it has a full 585-field map and official-field printer (`taxora/form990sr_print.py`, `990sr-2025.json`). The `f990sr--2025.pdf` path is only an IRS placeholder. Forms 8985 and 8986 remain XFA-only labeled text review copies (`taxora/review_copy_pdf.py`).
- Schedule M-3 (Form 1065) sources are now pinned for 2025: `f1065sm3--2021.pdf` (Rev. December 2021 form, SHA `e4089c97...`) and `i1065sm3.pdf` (Rev. November 2023 instructions, SHA `086c4b79...`). The current `irs-pdf/f1065sm3.pdf` is Rev. December 2026 only, which is why the prior-revision form is used.
- Schedule M-3 (Form 1120-PC): form `f1120pm3--2021.pdf` (Rev. December 2021, SHA `ffccc803...`) is pinned with `i1120pm3--2025.pdf` instructions; no 1120-PC M-3 map or engine is built. Schedule M-3 (Form 1120-L): IRS now serves `f1120ls3.pdf` (Rev. December 2021, SHA `85e13ce8...`), pinned as `f1120ls3--2021.pdf`; 383-field map, captions, engine (`taxora/form1120l_m3.py`), Calculate adapter and Form 1120-L attachment printing are built (mixed-group line 29a stays preparer-reviewed).
- Form 1065 K-2/K-3: official-page printing now covers Parts V-XIII (K-2 pages 10-19, K-3 pages 11-21) via `taxora/k2k3_pages_print.py`, using widget-verified layouts from the pinned PDFs.
- `i8986.pdf` pin moved to the served Rev. December 2026 instructions (SHA `89f361c1...`), which state they apply to the December 2024 Form 8986 (`f8986.pdf` unchanged). `scripts/verify_irs_manifest.py` now verifies all 333 pinned PDFs.
- Still blocked/deferred: 8813 (only Rev. December 2026 served); 706 Schedule P and 8980 (owner deferred); Schedule R-1 40% tax-exclusive reading awaits reviewer confirmation; 8985/8986 official printing.

## Update 2026-12-29 (niche federal pass)
The table below is the original 2026-12-22 inventory and some rows are stale. Current state:
- Every listed form that has a checked 2025 map now has a generated screen (93 niche forms; 187 maps in total). New maps in this pass: 1120-F, 1120-L, 1120-PC, 1120-REIT, 1120-RIC, 1120-FSC, 1120-IC-DISC, 4626, 4720, 5227, 5471, 8865, 3468, 4136, 1118, 8288, 8805, 706spc, 1120fm3, 1120sk2, 1120sk3, 8865sk2, 8865sk3; 1065sk2/1065sk3 maps now cover every page and Part IV keys are preserved.
- **Update 2026-12-29 (second niche pass):** Calculate buttons now cover 138 forms (`taxora/form_calcs.py`), adding `706sr1` (Schedule R-1 engine), `706spc` (Schedule PC reviewed claim-record validator, no tax computed), `1120fm3` (Schedule M-3 Form 1120-F engine), `1120sk2`, `1120sk3`, `8865sk2`, `8865sk3` (K-2/K-3 Form 1120-S and Form 8865 engines) and `1065sk2`, `1065sk3` (remaining Form 1065 K-2/K-3 parts VII-XIII). `706sr1` and `1120fm3` use `niche_calcs_estate.py` and `niche_calcs_intl.py`; the K-2/K-3 adapters are in `niche_calcs_k2k3.py` and `niche_calcs_k2k3_1065.py`. Remaining limits: 1120-F M-3 pages 2-4 rows stay in the result (positional map); K-2/K-3 section 951/951A/960, Form 8991/8993 and PFIC figures behind the new parts stay reviewed inputs; 1065 K-2/K-3 printed pages beyond Part IV are not built (remaining maps positional-only). Still without a calculation: no listed form is collect-and-print only; 706spc validates a record and computes no tax. 4136/8805/8082/8282/8892/706spc maps are positional-only.
- Whole-return links added in `taxora/niche_return_integration.py` (Form 4626 -> 1120 Schedule J line 3; Form 1118 -> 1120 Schedule J; Form 8804 + 8805 statements). Existing 1041 and 1040-NR chains remain the whole-return paths.
- Official printing is closed for 8805 (Rev. November 2019, pinned) and 8288 (Rev. January 2023, pinned). Forms 8985, 8986 and Schedule R (990) have no fillable official PDF; `taxora/review_copy_pdf.py` makes clearly labeled text review copies only.
- Superseded by the 2026-12-30 update above: 706 Schedule P, 1120-L M-3 and Form 8980 now have modules; 8813 tax year 2025 stays blocked; 8980/8985/8986 flattened official print, 1065 Schedule M-3 2025 pin and 1120-PC M-3 map/engine remain open. See `KNOWN_ISSUES.md` and `PROGRESS.md` (2026-12-30).

Generated 2026-12-22 from the module list and the `data/irs*-sha256.json` pin manifests. Sources: ROADMAP.md 1.2 (990 family, 706/709, 1041, 1040-NR, K-2/K-3, BBA, foreign partner withholding), docs/MISSING_FORMS.md B1 and related IRS forms. `registry/coverage.json` marks all of these `unsupported` for 2025.

Status: **none** (no module), **record only** (required entries checked, nothing computed), **calc only**, **printable** (official-PDF output), **assembled** (a module assembles the return from entries). No status here means filing-ready.


Update (branch work/print-screens): 2025 forms with a title in `taxora.form_screens.NICHE_TITLES` now have a generic entry screen and official-PDF printing. The screens collect and print only; they are not wired to the calculation modules. The Status and Note columns below predate this.

Note 2026-12-23: some forms (1041-A, 1041-V, 5227, 1120-C, F, FSC, IC-DISC, L) have two rows; the "calc only" row is current and the "none" row is stale. With the stale rows removed, only 8813 tax year 2025 (blocked source) has no 2025 module; 706 Schedule P, 8980 and the other listed forms now have modules. No official-form print was added for the XFA-only forms.

## Estates, trusts, gift and GST

| Form | Status | Source pin | Note |
|---|---|---|---|
| 1041 | assembled | 1041: pinned `f1041--2025.pdf` | form1041_return; PDF printing open |
| 1041 Schedule A/B/G/I/J | calc only | 1041: pinned `f1041--2025.pdf`; 1041si: pinned `f1041si--2025.pdf`; 1041sj: pinned `f1041sj--2025.pdf` | feed the 1041 return |
| 1041 Schedule D | calc only | 1041sd: pinned `f1041sd--2025.pdf` |  |
| 1041 Schedule K-1 | calc only | 1041sk1: pinned `f1041sk1--2025.pdf` | allocation and coded boxes |
| 1041-ES | calc only | 1041es: pinned `f1041es--2025.pdf` | form1041es; capital gain worksheet entered |
| 1041-N | calc only | 1041n: pinned `f1041n--2025.pdf` |  |
| 1041-QFT | calc only | 1041qft: pinned `f1041qft--2025.pdf` |  |
| 1041-T | calc only | 1041t: pinned `f1041t--2025.pdf` | feeds 1041 return |
| 1041-V | none | 1041v: pinned `f1041v--2025.pdf` | payment voucher, no calculation |
| 1041-A | none | 1041a: pinned `f1041a.pdf` |  |
| 5227 | calc only | 5227: pinned `f5227--2025.pdf` | form5227 (Parts I-VI, Schedule A Part I) |
| 1041-V | calc only | 1041v: pinned `f1041v--2025.pdf` | form1041a.voucher |
| 1041-A | calc only | 1041a: pinned `f1041a.pdf` | form1041a (totals and balance sheet) |
| 5227 | none | 5227: pinned `f5227--2025.pdf` | split-interest trust |
| 706 | assembled | 706: pinned `f706--2025.pdf`; 706sa: pinned `f706sa--2025.pdf` | form706_return; partial schedules |
| 706 Schedule P | calc + official print | 706sp: pinned `f706scp--2025.pdf` (Rev. August 2025) in `data/irs-2025-pdf-sha256.json` | built 2026-12-30: `form706_schedule_p.py`, 26-field map/captions, Calculate `706sp`, attachment printing; still needs second-person review |
| 706 Schedule R/R-1 | calc only | 706sr: pinned `f706sr--2025.pdf`; 706sr1: pinned `f706sr1--2025.pdf` |  |
| 706-A | assembled | 706a: pinned `f706a--2025.pdf` | form706a; schedule item lists not built |
| 706-CE | record only | 706ce: pinned `f706ce--2025.pdf` | disclosure_forms |
| 706-GS(D) | calc only | 706gsd: pinned `f706gsd--2025.pdf` |  |
| 706-GS(D-1) | calc only | 706gsd1: pinned `f706gsd1--2025.pdf` |  |
| 706-GS(T) | calc only | 706gst: pinned `f706gst--2025.pdf` | one Schedule A |
| 706-NA | assembled | 706na: pinned `f706na--2025.pdf` | form706na; schedules not built |
| 706-QDT | assembled | 706qdt: pinned `f706qdt--2025.pdf` | form706_qdt; recomputations entered |
| 709 | assembled | 709: pinned `f709--2025.pdf` | form709_return |
| 709-NA | assembled | 709na: pinned `f709na--2025.pdf` | form709na; GST and schedules B-D detail not built |
| 4768 | calc only | 4768: pinned `f4768.pdf` | extension_forms (payment part) |
| 8892 | calc only | 8892: pinned `f8892.pdf` | extension_forms (voucher amounts) |
| 8971 | calc only | 8971: pinned `f8971--2025.pdf` | form8971 (line 9 and due date) |
| 56 | record only | 56: NOT pinned | disclosure_forms; Rev. November 2022, pinned in irs-niche2 |

## Exempt organizations

| Form | Status | Source pin | Note |
|---|---|---|---|
| 990 | calc only | 990: pinned `f990--2025.pdf` | parts built separately; no full assembly |
| 990 Schedules A, C-O, R | calc only | 990sa: pinned `f990sa--2025.pdf`; 990sc: pinned `f990sc--2025.pdf`; 990sd: pinned `f990sd.pdf`; 990se: pinned `f990se.pdf`; 990sf: pinned `f990sf.pdf`; 990sg: pinned `f990sg.pdf`; 990sh: pinned `f990sh--2025.pdf`; 990si: pinned `f990si.pdf`; 990sj: pinned `f990sj.pdf`; 990sk: pinned `f990sk.pdf`; 990sl: pinned `f990sl.pdf`; 990sm: pinned `f990sm--2025.pdf`; 990sn: pinned `f990sn--2025.pdf`; 990so: pinned `f990so.pdf`; 990sr: pinned `f990sr.pdf` in `data/irs-990-schedules-pdf-sha256.json` (official-field printer built; `f990sr--2025.pdf` is only a placeholder) | J and L use Rev. 12-2024; R uses Rev. 12-2024 |
| 990 Schedule B | calc only | 990ezb: pinned `f990ezb.pdf` | form990_schedule_b; 501(c)(7)(8)(10) rules refused |
| 990-EZ | assembled | 990ez: pinned `f990ez--2025.pdf` | form990ez_return (Part I plus core) |
| 990-PF | calc only | 990pf: pinned `f990pf--2025.pdf` | partial core |
| 990-T and Schedule A | calc only | 990t: pinned `f990t--2025.pdf`; 990tsa: pinned `f990tsa--2025.pdf` | partial core |
| 4720 | calc only | 4720: pinned `f4720--2025.pdf` | form4720 (Schedules A-O, Parts I-III; initial taxes) |
| 8868 | calc only | 8868: pinned `f8868--2025.pdf` | extension_forms (lines 3a-3c, return codes) |
| 5768 | calc only | 5768: pinned `f5768.pdf` | form5768 (timeliness) |
| 8872 | calc only | 8872: pinned `f8872.pdf` | form8872 (totals and due dates) |
| 8282 | calc only | 8282: pinned `f8282.pdf` | form8282 (filing requirement and due date) |

## Nonresident and international individual

| Form | Status | Source pin | Note |
|---|---|---|---|
| 1040-NR | assembled | 1040nr: pinned `f1040nr--2025.pdf` | form1040nr_return; no PDF map |
| 1040-NR Schedules A, OI, P | calc only | 1040nra: pinned `f1040nra--2025.pdf`; 1040nro: pinned `f1040nro--2025.pdf`; 1040nrp: pinned `f1040nrp--2025.pdf` |  |
| 1040-NR Schedule NEC | calc only | 1040nrn: pinned `f1040nrn--2025.pdf` | check form1040nr_chain |
| 1040-SS | calc only | 1040ss: pinned `f1040ss--2025.pdf` | form1040ss |
| 8233 | record only | 8233: pinned `f8233.pdf` | disclosure_forms |
| 8288 / 8288-A | calc only | 8288: NOT pinned; 8288a: pinned `f8288a.pdf` | form8288 (Rev. January 2023, irs-niche2 pin); 8288-A record in disclosure_forms |
| 8833 | record only | 8833: pinned `f8833.pdf` | disclosure_forms |
| 8840 | calc only | 8840: pinned `f8840--2025.pdf` | form8840 (presence test and exception eligibility) |
| 8843 | calc only | 8843: pinned `f8843--2025.pdf` | form8843 (excluded days) |
| 8854 | calc only | 8854: pinned `f8854--2025.pdf` | form8854_covered (covered expatriate test only) |
| 8621 | calc only | 8621: pinned `f8621--2025.pdf` | form8621 (Parts III-V); interest entered |
| 1042 / 1042-S | calc only | 1042: pinned `f1042--2025.pdf`; 1042s: pinned `f1042s--2025.pdf` | form1042 |

## Partnership international, foreign partner withholding, BBA

| Form | Status | Source pin | Note |
|---|---|---|---|
| Schedules K-2/K-3 (1065) | calc + official-page print | 1065sk2: pinned `f1065sk2--2025.pdf`; 1065sk3: pinned `f1065sk3--2025.pdf` | Parts V-XIII pages via `taxora/k2k3_pages_print.py`; remaining computed inputs stay reviewed |
| Schedules K-2/K-3 (1120-S) | calc only | 1120sk2: pinned `f1120sk2--2025.pdf`; 1120sk3: pinned `f1120sk3--2025.pdf` | filing exception only |
| 8865 and schedules | calc only | 8865: pinned `f8865--2025.pdf` | form8865 (categories, Schedules B, M-1, M-2, N) |
| 8804 and Schedule A | calc only | 8804: pinned `f8804--2025.pdf`; 8804sa: pinned `f8804sa--2025.pdf` |  |
| 8805 | printable | 8805: pinned `f8805--2019.pdf` (Rev. November 2019) in `data/irs-niche2-2025-pdf-sha256.json` | form8805_print uses the 2019 revision in force for 2025; current `f8805.pdf` is Rev. December 2026 and not used for 2025 |
| 8813 | none (2025) | 8813: NOT pinned for 2025 | 2025 blocked: only Rev. Dec 2026 served. Tax year 2026 voucher helper built from pinned `f8813--2026.pdf` |
| 1065-X | calc only | 1065x: pinned `f1065x--2025.pdf` | form1065x (columns a-c) |
| 8082 | calc only | 8082: pinned `f8082--2025.pdf` |  |
| 8978 | calc only | 8978: pinned `f8978.pdf` |  |
| 8979 | record only | 8979: pinned `f8979.pdf` | disclosure_forms; Rev. September 2025, pinned in irs-niche2 |
| 8980 | calc + review copy | 8980: pinned `f8980.pdf` (Rev. December 2024) in `data/irs-bba-pdf-sha256.json` | reviewed workpaper engine (`form8980.py`, pinned Pub. 5346) and labeled text review copy; XFA-only, 0 AcroForm fields, no flat official-form print |
| 8985 | calc + XFA fill | 8985: pinned `f8985.pdf` | arithmetic in form8986.py; `xfa_fill.py` injects the official XFA dataset (Adobe Reader required for display/print); labeled review copy remains |
| 8986 | calc + XFA fill | 8986: pinned `f8986.pdf` | `xfa_fill.py` injects the official XFA dataset (Adobe Reader required for display/print); labeled review copy remains |

## Other corporate returns

| Form | Status | Source pin | Note |
|---|---|---|---|
| 1120-C | calc only | 1120c: pinned `f1120c--2025.pdf` | form1120c (page 1, Schedules G, H, J; Schedule C via the 1120 workpaper) |
| 1120-F | calc only | 1120f: pinned `f1120f--2025.pdf` | form1120f (page 1, Sections I-III, Schedules C, J, W) |
| 1120-FSC | none | 1120fsc: pinned `f1120fsc--2025.pdf` |  |
| 1120-H | assembled | 1120h: pinned `f1120h--2025.pdf` | hoa_return and hoa_pdf |
| 1120-IC-DISC | none | 1120icd: pinned `f1120icd--2025.pdf` |  |
| 1120-L | calc only | 1120l: pinned `f1120l--2025.pdf` | form1120l (page 1, Schedules A, B, F, G, K) |
| 1120-C | none | 1120c: pinned `f1120c--2025.pdf` |  |
| 1120-F | none | 1120f: pinned `f1120f--2025.pdf` |  |
| 1120-FSC | calc only | 1120fsc: pinned `f1120fsc--2025.pdf` | form1120fsc; small FSC refused |
| 1120-H | assembled | 1120h: pinned `f1120h--2025.pdf` | hoa_return and hoa_pdf |
| 1120-IC-DISC | calc only | 1120icd: pinned `f1120icd--2025.pdf` | form1120icdisc |
| 1120-L | none | 1120l: pinned `f1120l--2025.pdf` |  |
| 1120-ND | assembled | 1120nd: pinned `f1120nd--2025.pdf` | form1120nd; schedules L and M not built |
| 1120-PC | calc only | 1120pc: pinned `f1120pc--2025.pdf` | form1120pc (page 1, Schedules A, B, C, E, F, H) |
| 1120-POL | assembled | 1120pol: pinned `f1120pol--2025.pdf` | form1120pol |
| 1120-REIT | calc only | 1120rei: pinned `f1120rei--2025.pdf` | form1120reit (Parts I-IV, Schedules A, J) |
| 1120-RIC | calc only | 1120ric: pinned `f1120ric--2025.pdf` | form1120ric (Parts I-II, Schedules A, B, J) |
| 1120-SF | assembled | 1120sf: pinned `f1120sf--2025.pdf` | form1120sf; schedule L not built |
| 4626 | calc only | 4626: pinned `f4626--2025.pdf` | form4626 (Parts I-III, IV Section I, VI Section II; corporate AMT) |

## Other niche individual and supporting forms

| Form | Status | Source pin | Note |
|---|---|---|---|
| 4952 | calc only | 4952: pinned `f4952--2025.pdf` | form4952 |
| 4970 | calc only | 4970: pinned `f4970--2025.pdf` |  |
| 4972 | calc only | 4972: pinned `f4972--2025.pdf` | form4972; instructions are printed on the form |
| 461 | calc only | 461: pinned `f461--2025.pdf` | excess_business_loss |
| 172 | calc only | 172: pinned `f172--2025.pdf` |  |
| 6198 | calc only | 6198: pinned `f6198--2025.pdf` | loss_limitations |
| 4835 | calc only | 4835: pinned `f4835--2025.pdf` |  |
| 3468 | calc only | 3468: pinned `f3468--2025.pdf` | form3468 (Parts II-VII arithmetic) |
| 5471 | calc only | 5471: pinned `f5471--2025.pdf` | form5471 (categories, Schedules C and F) |
| 8582-CR | calc only | 8582cr: pinned `f8582cr.pdf` | form8582cr (lines 1-37) |
| 2848 / 8821 / 8822 / 8822-B | record only | 2848: pinned `f2848.pdf`; 8821: pinned `f8821.pdf`; 8822: pinned `f8822.pdf`; 8822b: pinned `f8822b.pdf` | disclosure_forms |
| 5884-C | calc only | 5884c: pinned `f5884c.pdf` | form5884c |

Counts (rows): assembled 13, calc only 46, none 28, printable 1.
Counts (rows): assembled 13, calc only 56, record only 6, none 12, printable 1.
