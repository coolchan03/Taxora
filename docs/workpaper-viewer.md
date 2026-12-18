# Native calculation-workpaper inspector

The main Taxora toolbar has a Workpapers button. It opens a separate,
nonmodal read-only window using the existing light/dark ttk theme.

Seven fixed synthetic examples are bundled: retirement income and senior
deduction, Texas sales tax and Schedule A, employment tax, page-two
refund/penalty, a composed retirement-to-refund calculation, a QBI
and preferential-income tax calculation, and a child-credit refund. The exact JSON bytes are hash-pinned.
No external client JSON, identity import, source review admission, storage,
or filing is exposed by the window. The worker computes only in memory and
returns the existing dispatcher result, with all filing flags false.

The calculation tab shows grouped form/workpaper line numbers and amounts;
the Review tab displays diagnostics; Sources and digests lists the supporting
authorities and reviewed input fingerprints. Filter by line or description,
use Ctrl+C on a selected row, and Escape to close. No change to the existing
client calculation engine, save workflow, or client database.
