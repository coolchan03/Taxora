# Blocked sources (needs a human or another session)

Each item lists what is missing, why nothing was built, and what unblocks it. Nothing here was built from memory or search summaries. Last updated 2026-12-17.

## Deferred by the owner
- **Form 8980** (BBA partner's reporting-year computation): form is an interactive PDF with no text layer and no instructions reachable. Owner said to handle it later, probably in Codex.
- **Form 706 Schedule P**: deferred by the owner, same plan.

## Federal: no usable 2025 revision on irs.gov
- **Forms 8805 and 8813** (foreign partner withholding): only the Dec 2026 revision is served. Needs the Dec 2025 PDFs.
- **Form 4972**: instructions (Tax Rate Schedule) return 404 at every IRS path tried.
- **Forms 1045 and 1139**: need the prior-year engine and their instructions.
- **Forms 8867, 8379, 5472, 8858, 8938**: only the Dec 2026 revision is served.
- **Schedule R (706), Schedules J and L (990)**: only later revisions are served.
- **Form 1125-A, 1125-E, 1120 Schedule C**: not at the irs-prior path, so no field maps yet.
- **Election forms (2553, 8832, 851, 1122, 1120-W)**: no calculation; need data capture and PDF mapping only.

## States
- **Kentucky**: every revenue.ky.gov PDF returns HTTP 403 from this environment (Form 740 packet, Schedule A, 740-NP). Needs the 2025 740 packet in the reference folder.
- **Oklahoma**: every oklahoma.gov 2025 Form 511 URL returns 404. Needs the 2025 511 packet with its tax tables.
- **Georgia Form 600S / 600**: the booklet has instructions only; the printed 2025 form is an online fillable app with no PDF. Needs the printed 2025 600S and 600 PDFs.
- **Alabama Form 20C and Business Privilege Tax**: 2025 file URLs not found.
- **Louisiana, Texas**: partial work only; not re-checked this session.

## Unconfirmed owner decisions
- The southern-state list in `ROADMAP.md` is a draft (AL, MS, AR, FL, GA, KY, NC, OK, SC, TN, VA, WV, plus LA and TX). The owner has not confirmed it.

## Judgment calls that need a check before real client use
See `KNOWN_ISSUES.md` entries V1-MS84401 (carryover reading), V1-VA760 (tax table versus schedule), V1-TNFAE170 ("major fraction"), V1-6765 (Dec 2024 revision used).
