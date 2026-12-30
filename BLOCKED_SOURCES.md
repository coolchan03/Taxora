# Blocked sources (needs a human or another session)

Each item lists what is missing, why nothing was built, and what unblocks it. Nothing here was built from memory or search summaries. Last updated 2026-12-30.

## Added 2026-12-21 (v1.0 reference fetch pass)
- Resolved on irs.gov under another revision name, or copied from an already verified file with the same SHA-256: `f1120sm3-2025.pdf`, `f7203--2025.pdf`, `f7205-2025.pdf`, `i7205-2025.pdf`, `f8995ad--2025.pdf`, `f172--2025.pdf`, `i172--2025.pdf`, `f1040es`, `f1045`, `f1116`, `f2441`, `f4972`, `f6252`, `f8396`, `f8582`, `f8859`, `f8908`, `i2441`, `i8582`, `f8993--2025.pdf`, `i8993--2025.pdf`, `f1118sk--2018.pdf`, `i1118sk--2018.pdf`, `p510--2025.pdf`, `f8611--2021-12.pdf`, `f2439--2021-11.pdf`, `f8826--2017-09.pdf`, `f1125a--2025.pdf`, `f1125e--2025.pdf`. See `scripts/fetch_pinned_references.py` and `data/irs-2025-pdf-sha256.json` (326 verified files).
- Still blocked: **Forms 8979 and instructions** (`f8979.pdf`, `i8979.pdf`, Rev. 9-2025 pins): irs.gov serves a different hash now. The AR, SC, TN and WV state pin files also have named missing files (see below).

## Resolved by a workpaper, still open for official print
- **Form 8980** (BBA partner's reporting-year computation): the official Rev. December 2024 `f8980.pdf` is pinned in `data/irs-bba-pdf-sha256.json` (SHA-256 `20221137...`, 243,380 bytes) and remains XFA-only (0 AcroForm fields). `taxora/form8980.py` now implements a reviewed workpaper from pinned Pub. 5346 (`p5346.pdf`), and `taxora/review_copy_pdf.py` makes a labeled text review copy. Official-form print still needs an XFA render/fill path or a fillable official revision.
- **Forms 8985 and 8986:** official PDFs are XFA-only. `taxora/xfa_fill.py` now fills the official XFA dataset for the built core fields, but Adobe Reader is required to display or print it; non-Adobe viewers show the placeholder, and there is no flattened official-form print.

## Federal: no usable 2025 revision on irs.gov
- **Form 8813** (foreign partner withholding): tax year 2026 is built from the pinned Rev. December 2026 `f8813--2026.pdf` and `i8804--2026.pdf`. Tax year 2025 remains blocked because only the Rev. December 2026 revision is served; a 2025-era PDF is still needed. Form 8805 uses the pinned Rev. November 2019 `f8805--2019.pdf` in force for 2025. Form 706 Schedule P is no longer blocked: `f706scp--2025.pdf` (Rev. August 2025) is pinned and built.
- **Form 4972**: instructions (Tax Rate Schedule) return 404 at every IRS path tried.
- **Forms 1045 and 1139**: need the prior-year engine and their instructions.
- **Forms 8867, 8379, 5472, 8858, 8938**: only the Dec 2026 revision is served.
- **Fixed-asset state schedules:** only Pennsylvania 2025 is pinned (PA-40 IN and PA-40 Schedule C instructions) and built as a workpaper; all other states still need pinned state depreciation rules.
- **Schedule R (706), Schedules J and L (990)**: only later revisions are served.
- **Form 1125-A, 1125-E, 1120 Schedule C**: not at the irs-prior path, so no field maps yet.
- **Election forms (2553, 8832, 851, 1122, 1120-W)**: no calculation; need data capture and PDF mapping only.

## States
- **Kentucky**: every revenue.ky.gov PDF returns HTTP 403 from this environment (retried 2026-12-22, still 403) (Form 740 packet, Schedule A, 740-NP). Needs the 2025 740 packet in the reference folder.
- **Oklahoma**: resolved 2026-12-22. The 2025 packet is at the `past-year/2025/511-Pkt-2025.pdf` path on oklahoma.gov and is pinned in `data/ok-2025-sources-sha256.json`.
- **Georgia Form 600S / 600**: resolved 2026-12-22. Printed 2025 blanks for 600, 600S and 700 are on dor.georgia.gov/print-blank-tax-forms and are pinned.
- **Alabama Form 20C**: resolved 2026-12-22, the 2025 form and instructions are pinned. **Business Privilege Tax**: 2025 file URLs still not found.
- **Louisiana, Texas**: partial work only; not re-checked this session.

- **Mississippi Forms 80-160, 80-161, 80-108**: dor.ms.gov returns HTTP 403 to this environment (retried 2026-12-22). Not evaded. Needs the 2025 copies.

## Unconfirmed owner decisions
- The southern-state list in `ROADMAP.md` is a draft (AL, MS, AR, FL, GA, KY, NC, OK, SC, TN, VA, WV, plus LA and TX). The owner has not confirmed it.

## Judgment calls that need a check before real client use
See `KNOWN_ISSUES.md` entries V1-MS84401 (carryover reading), V1-VA760 (tax table versus schedule), V1-TNFAE170 ("major fraction"), V1-6765 (Dec 2024 revision used).

## Added 2026-12-18 (v1.0 federal forms)
- **Form 8992 (GILTI, now NCTI):** only the Rev. December 2026 form is served; no 2025 revision. Not built. Needs the 2025 form and instructions.
- **Form 8991 (BEAT):** the form is Rev. December 2024 but the instructions are Rev. December 2025 and describe final regulations published December 18, 2025
  and the 2025 law change to the BEAT rate. The pair does not match, and the form only applies to corporations with $500 million or more of gross receipts. Not built.
- **Form 8869 (QSub election, Rev. Dec 2020) and Form 8918 (material advisor disclosure, Rev. Nov 2021):** available, but they are information-only filings with no
  calculation. They need data capture and PDF mapping, not a module; not built. The Form 2553, 8832, 851, 1122 and 1120-W entries above are the same kind.
