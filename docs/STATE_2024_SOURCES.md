# 2024 state sources — pass 1 (Pennsylvania)

Date: 2026-12-29. Status: partial. Only Pennsylvania PA-40 and Schedule SP have official
2024 sources pinned and a 2024 calculation workpaper. All other 50 states and DC stay
`blocked_source` in `taxora/state_2024.py`.

## Pinned official 2024 sources (Pennsylvania)

Manifest: `data/pa-2024-sources-sha256.json`. PDFs are downloaded into gitignored
`references/state-local/US-PA/2024/` and verified against the SHA-256 pins.

| File | Official URL | Bytes | SHA-256 |
|---|---|---:|---|
| `2024_pa-40.pdf` | https://www.pa.gov/content/dam/copapwp-pagov/en/revenue/documents/formsandpublications/formsforindividuals/pit/documents/2024/2024_pa-40.pdf | 588,580 | `d84fa37ad65e9e54003c3996620965bb8bb590b3993582beb17ab9ecfaa198bd` |
| `2024_pa-40in.pdf` | https://www.pa.gov/content/dam/copapwp-pagov/en/revenue/documents/formsandpublications/formsforindividuals/pit/documents/2024/2024_pa-40in.pdf | 895,067 | `de983ef28babe59e4e5da1ed0100f996e219b2aaa2119757eace746170c0a822` |
| `2024_pa-40sp.pdf` | https://www.pa.gov/content/dam/copapwp-pagov/en/revenue/documents/formsandpublications/formsforindividuals/pit/documents/2024/2024_pa-40sp.pdf | 1,296,589 | `b402f78f91867253ce7a737ae986bb87a1edeea3d7466b4e4457cf9eac03926e` |

The 2024 PA-40 prints "PA-40 (EX) MOD 03-24 (FI)"; the booklet prints "PA-40 IN 07-24";
Schedule SP prints "PA-40 SP (EX) MOD 03-24 (FI)".

Rules read from these 2024 sources only:
- Tax rate: 3.07 percent (0.0307) — PA-40 line 12 and booklet page 1 ("The state income
  tax rate for 2024 is 3.07 percent").
- Lines 1a-36, spouse loss netting for lines 4-6 and lines 9-12 and 13-36 — 2024 booklet.
- Schedule SP: base eligibility income $6,500 unmarried / $13,000 married, plus $9,500 per
  dependent child; percentage 100% down to 10% in $250 steps (2024 Eligibility Income
  Tables 1 and 2); line 16 = line 14 x line 15 decimal.

## What is built

`taxora/state_pa_2024.py`:
- `compute_pa40(...)`: 2024 PA-40 resident, part-year and nonresident line arithmetic.
- `schedule_sp(...)`: 2024 Schedule SP lines 11-16.
- `tax_year` must be 2024. Whole dollars, half-up. Reviewed input required; states switch
  (`TAXORA_STATES`) required. No value is read from the 2025 module or 2025 pins.
- Limits: no 2024 entry screen or official-form printing; other schedules and credits are
  entered by the reviewer; no preparer second review; not filing-ready.

Status wiring (isolated to 2024 handling):
- `taxora/state_2024.py` reports PA as `partial` (pinned sources + engine, active review
  copy when states are on); the other 51 rows stay `blocked_source`.
- `taxora/state_registry.py` delegates 2024 to the 2024 layer and `available_states(2024)`
  now returns `("PA",)` only when states are active.
- `taxora/state_coverage.py` 2024 branch reports PA as `partial_unreviewed`, no entry or
  printing forms, not filing-ready.
- `taxora/entry_states.py` 2024 branch refuses the PA entry form with a message that names
  the partial PA-40/Schedule SP workpaper instead of claiming no 2024 package exists.

## Other states tried (not pinned in this pass)

Reachability checks on 2026-12-29 (browser-style GET, no 403 workarounds):

| State site | Result |
|---|---|
| https://www.pa.gov (revenue forms path) | 200 — Pennsylvania pinned |
| https://www.ncdor.gov/2024-d-401-individual-income-tax-instructions/open | 200 (instructions only; 2024 D-400 form path tried returned 404) |
| https://www.ncdor.gov/2024-d-400-individual-income-tax-return/open | 404 |
| https://www.tax.ny.gov/ | 200 (no 2024 form path tried yet) |
| https://tax.iowa.gov/ and https://revenue.iowa.gov/ | 200 (no 2024 form path tried yet) |
| https://www.revenue.state.mn.us/ | 200 (no 2024 form path tried yet) |
| https://www.revenue.pa.gov/ | 200 |
| https://www.tax.virginia.gov/ | 200 (no 2024 form path tried yet) |
| https://tax.illinois.gov/ | 200; guessed 2024 IL-1040 PDF path returned 404 |
| https://www.michigan.gov/taxes | 200 (2025 module is third-party unverified; 2024 not pinned) |
| https://www.azdor.gov/ | 200; guessed forms page returned 404 |
| https://comptroller.texas.gov/forms/ | 200 (no individual income tax) |
| https://www.tax.ohio.gov/, https://tax.ohio.gov/ | 404 |
| https://dor.wa.gov/ | 403 |
| https://www.mass.gov/orgs/massachusetts-department-of-revenue | 403 |
| https://www.tax.utah.gov/ | 403 |
| https://www.dor.ga.gov/, https://www.taxpro.dor.ga.gov/ | no response (000) |
| https://www.tax.colorado.gov/ | no response (000) |

These other states have no 2024 pin file and remain `blocked_source`. A future pass must
download and hash the official 2024 form, instructions and rate/rule document before
building any 2024 engine for them.

## Remaining work

- 2024 Pennsylvania: entry screen, printing, remaining schedules/credits, second review.
- Other states: official 2024 sources and engines (none pinned yet).
- No 2024 state return is filing-ready.
