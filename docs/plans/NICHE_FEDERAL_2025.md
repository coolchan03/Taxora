# Niche federal forms (tax year 2025) — section plan

Status: in progress, 2026-12-29. This plan follows `docs/WHAT_IS_LEFT.md` section 2.

## Goal

Close the remaining review-copy gaps for niche 2025 federal forms without inventing
tax rules, captions, thresholds or PDF field IDs:

1. Add screens and checked print maps for the mapped-but-missing niche forms.
2. Add Calculate adapters for niche screens that only collect and print.
3. Wire standalone niche results into whole-return paths where the official
   instructions and existing engines support it.
4. Add official-form printing for 8805 (Rev. November 2019, in force for 2025) and
   8288 (Rev. January 2023, in force for 2025), and cover Schedule PC (Form 706).
5. Expand K-2/K-3 maps beyond Part IV where pinned forms allow; build Schedule M-3
   screens/printing where the form is available; add statement printing.
6. Record honestly what remains blocked or has no fillable PDF.

## Official sources

Only hash-pinned IRS PDFs in `data/irs*sha256.json` are used. 2025 forms use the
2025 revision; prior revisions are used only when the IRS still serves that
revision as the one in force for 2025 (Form 8805 Rev. November 2019 and Form 8288
Rev. January 2023). No 2026 revision is pinned for a 2025 return.

## Work streams

- **Maps and screens:** `scripts/build_niche_maps.py` geometry draft, render every
  page with `scripts/render_map.py`, look at the pages, then `scripts/approve_pages.py`.
  Forms: 1120-F, 1120-L, 1120-PC, 1120-REIT, 1120-RIC, 1120-FSC, 1120-IC-DISC,
  4626, 4720, 5227, 5471, 8865, 3468, 4136, 1118, 8288, 8805, and Schedule PC
  (Form 706). 706 Schedule P and 8980 stay deferred by the owner.
- **Calculations:** list/prior-year/nested inputs are collected as JSON answers or
  screen lines; every adapter calls the existing engine and refuses a blank or
  incomplete entry instead of guessing. Adapters live in separate modules by
  family and register in `taxora/form_calcs.py`.
- **Whole returns:** use the existing return builders:
  - Form 1041: `form172` and Form 1041-T already flow into `form1041_return`;
    keep that path covered.
  - Form 1120: Schedule M-3 and Form 1118 flow into the return; check the Form
    4626 and Form 3468 paths before adding them.
  - Form 1040-NR: schedules OI, NEC, P and A feed `form1040nr_return`.
  - Form 8804/8805: `form8804` produces the 8805 statements used by
    `form8805_print`.
- **No-fillable forms:** 8985, 8986 and 990 Schedule R have XFA/placeholder PDFs
  with no AcroForm widgets. They keep a clear refusal for official-PDF printing;
  no field IDs are invented.
- **Blocked:** Form 8813 (no 2025-era official form served).

## Acceptance checks

- `tests/test_form_screens.py`, `tests/test_niche_print.py`,
  `tests/test_form_calcs.py`, and the new niche adapters/map tests pass.
- `scripts/audit_refusals.py --check`, `scripts/state_review_sheet.py --check`
  and `scripts/release_check.py` pass when run.
- `docs/NICHE_FORMS_INVENTORY.md`, `PROGRESS.md`, `KNOWN_ISSUES.md` and
  `COMPLETION_CHECKLIST.md` state the new coverage and the remaining gaps.
