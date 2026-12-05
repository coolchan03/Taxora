# Item 11.2 — Mississippi individual and corporate

Status: BUILT AS STATUS-AND-REFUSE. No Mississippi rate or line text is pinned. Item 11.2 is NOT complete.

## What was built
- `taxora/state_ms.py`
  - `PINNED_PACKAGES = {}` — no tax year is pinned.
  - `individual_status(year)` / `corporate_status(year)` return `status: unverified`, `computable: False`, and diagnostics naming the missing package.
  - `individual_income_tax(year, income, pins=None)` computes exempt-first-then-rate using Decimal and refuses without a pin. The pin argument exists for synthetic tests only.
  - `corporate_income_franchise_tax` always refuses: no pinned corporate rule exists.
- `tests/test_state_ms.py` — 10 tests, all synthetic values (rate 5%, $10,000 exempt, labeled as fixtures, not Mississippi law). Pass.
- `tests/test_state_registry.py` — still passes (4 tests).

## Source check (2025 pinning)
- Fetched `https://www.dor.ms.gov/sites/default/files/tax-forms/individual/80100241.pdf` to scratch. It is the **2024** Form 80-100 instructions (Rev. 10/24), not 2025.
- That 2024 booklet includes a schedule line: "Tax Year 2025 Excess of $10,000 @ 4.4%". This is a forward-looking statement inside a 2024 document. It is recorded here as an **unverified lead**, not a pinned rate.
- A search for the 2025 Form 80-100 instructions on dor.ms.gov did not return a verified PDF.
- No 2025 corporate instructions (83-100/83-105) were found. The newest found were 2021/2022 corporate instructions and a 2024 pass-through form.
- Per the rule "if unreadable mark unverified and stop": 2025 printed sources were not obtained, so nothing is pinned.

## To unblock
1. Obtain the printed **2025** Form 80-100 instructions and Form 80-105 from dor.ms.gov (forms indexed by tax year). Confirm the 2025 rate line and the Form 80-105 line text. Save to a durable location and cite the URL and revision date.
2. Obtain the printed 2025 corporate income and franchise tax instructions and Form 83-105 for the corporate path.
3. Add a pin for each verified year in `PINNED_PACKAGES`, with source URL, revision, and line text. Then the corresponding tests can use the real pin.

## Not done
- No 2025 Mississippi return is computed.
- Form 80-205 (part-year/nonresident) is not handled.
- PROGRESS.md and COMPLETION_CHECKLIST.md were not edited (per task rules). No git operations were run.
