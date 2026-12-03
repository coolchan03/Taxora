# 2025 optional sales-tax table worksheet

Implements the IRS 19 income bands and six family-size columns for Texas,
Mississippi and Louisiana plus local tables A/B/C (684 published cells).
State rates: TX 6.25%, MS 7%, LA 5%. Tax-year package digest is returned.
Income includes reviewed nontaxable receipts, not merely AGI.

Scope is full-year single state and locality, with validated contiguous
local-rate periods. TX uses local/state rate ratio; MS maps Jackson to C
and Tupelo to A; LA maps East Baton Rouge to B, the IRS listed parishes to
C, and other reviewed eligible localities to A. The reviewed locality
classification and rate evidence are inputs, not guesses from addresses.
Explicit zero-rate periods supported. Weighted percentage and ratios
rounded to six places; monetary outputs are cent-rounded candidates.

Line 7 includes reviewed personal specified-item tax only, after the
applicable rate limit and current-year refund. Motor vehicles, aircraft,
boats, homes and substantial additions/major renovations have eligibility
requirements reviewed upstream. No automatic claim based on purchase price,
business use, or residency. Family-size and MFS method consistency are
reviewed. Moves between states or localities require a separate worksheet.

The bridge recomputes the worksheet and Schedule A, binds exact identity,
AGI, reviewed sales-table election, source ID and amount, rejects duplicate
or stale inputs, and does not finalize or file. 2025 IRS Schedule A
instructions are the authority; no later-year fallback.
