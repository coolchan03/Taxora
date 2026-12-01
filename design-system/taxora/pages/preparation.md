# Taxora preparation desktop override

This page deliberately adapts the generated UI UX Pro Max finance recommendation to the user's professional preparation workflow.

## Basis and fit
- Generator: nextlevelbuilder/ui-ux-pro-max-skill, commit 8dcc92c1970fa40d204dcdcce42bda9862371501.
- Query: professional tax accounting desktop; density 9, variance 2, motion 1.
- Relevant result: Invoice & Billing Tool, Minimalism & Swiss Style, restrained finance palette.
- This is an adjacent accounting profile, not proof of a dedicated professional tax product profile.
- Apply accessibility, visual hierarchy, contrast, and restrained finance styling. Native desktop behavior and the user's requirements take precedence over web landing-page recommendations.

## Desktop decisions
- One persistent client/year navigation tree; no competing global navigation.
- Dense, labeled input rows; no decorative dashboard charts, hero sections, calendars, card grids, gradients, or animation.
- Client number is permanent. Client code, name, preparer, and reviewer are editable.
- Show one concise synthetic-development notice. Unsupported coverage and filing blocks remain visible beside calculations.
- Segoe UI 10 for Windows labels and inputs; Consolas 10 for amounts, codes, and source identifiers.
- Align monetary entries and form amounts consistently; use clear focus borders and selected rows.
- Controls may use compact desktop sizing with keyboard operation; do not impose mobile card dimensions.
- Light and dark themes use the same layout. Optional accents change selection/focus, not diagnostic meaning.
- Light palette: background #F8FAFC, surface #FFFFFF, text #0F172A, muted text #475569, border #CBD5E1, focus #1E3A5F, error #B91C1C.
- Dark palette: background #111827, surface #1F2937, text #F9FAFB, muted text #CBD5E1, border #64748B, focus #93C5FD, error #FCA5A5.
- Motion is disabled. Avoid hover-only information; diagnostic and source controls must work by keyboard.

## Behavior and evidence
- New monetary fields start blank. Zero must be entered or explicitly confirmed.
- Autosave runs in a worker and acknowledges the exact submitted revision; later edits stay dirty.
- Conflicts and failed writes retain visible edits. Navigation, backup, and close must wait for or explicitly resolve unsaved changes.
- Calculations use the versioned deterministic package only. The current preview is a calculation worksheet, not a government form PDF.
- Line selection shows contributing inputs and legal sources; source jumps focus the relevant labeled field.
- Required government attachments and preparer workpapers are distinct.
- Ctrl+N, Ctrl+O, Ctrl+S and F6 support efficient operation.
- Verify light/dark screenshots for clipping, contrast, readable labels, and actual client/year actions before delivery.

Narrower retry: `tax preparation --domain product --json` returned no exact product match. The documented adjacent finance profile is intentionally adapted above.
