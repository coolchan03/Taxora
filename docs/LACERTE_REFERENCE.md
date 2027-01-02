# Lacerte workflow reference

Read 2026-12-31 and 2027-01-01 from public Intuit help pages. These pages describe the screens in words; no screenshot was
copied and no Lacerte file, logo, icon or code is used here. This is a guide to task flow. It is not a claim that Taxora
matches Lacerte.

| Source (Intuit help, Lacerte) | Screen or workflow | Useful pattern |
|---|---|---|
| [Enter tax return data and find inputs](https://accountants.intuit.com/support/en-us/help-article/ui-elements/enter-tax-return-data-find-inputs-lacerte/L3MU1G5nK_US_en_US) | Detail tab, Forms tab | A contents list on the left, sections inside a long screen, a Find button for inputs and typed text, and "Jump to Input" from a form line |
| [Split and pop-out views](https://accountants.intuit.com/support/en-us/help-article/partnership/using-split-pop-views-lacerte/L7u2wdUYN_US_en_US) | Entry and form side by side | List, entry and form in one window when wide, stacked when narrow; form and diagnostics can move to a second monitor |
| [Viewing forms](https://accountants.intuit.com/support/en-us/help-article/ui-elements/viewing-forms-lacerte/L6PKe6EAn_US_en_US) | Forms tab | Pick US or a state, show forms that did not generate, zoom, print one form, and a check mark that turns red when a reviewed line changes |
| [Allocate amounts on a multi-state return](https://accountants.intuit.com/support/en-us/help-article/form-1040/allocate-amounts-multi-state-individual-return/L2oI1HNmM_US_en_US) | Allocation window | Description, amount and state rows for one input, or a percentage of source income for a business or rental |
| [The Source column](https://accountants.intuit.com/support/en-us/help-article/state-taxes/using-source-column-understanding-meaning-n/L2J9TDno9_US_en_US) | State-only and federal-only amounts | One column says whether an amount is for the state only, the federal return only, or both |
| [Return print options](https://accountants.intuit.com/support/en-us/help-article/printing-preferences/set-return-print-options-lacerte/L02MJAfI3_US_en_US) | Print settings | Separate preparer, client and government copies, each with its own list and order of items |

Not available: a page that shows the diagnostics tab. Two searches on accountants.intuit.com returned community posts and
single-diagnostic articles only.

## What Taxora does with these patterns

| Pattern | Taxora now | Still to do |
|---|---|---|
| Find a form or client | Ctrl+F form search, Ctrl+O clients, F6 between panes | Search typed values across all forms |
| Entry beside the form | Form preview panel (F8) that follows the entry, and clicks from an entry to its printed line | A preview that can move to a second monitor |
| Federal only, state only or both, with a split | "Federal, state and local items" grid for 2025: dollars, percent, days or all, with duplicates and over-allocation refused | The same grid for 2026 once state rules exist |
| Forms that did not generate | The 2026 set lists every form it leaves out, with the reason | The same list for 2025 print sets |
| Copies for preparer, client and government | The three copies exist in print sets | A saved choice of items for each copy |
| Reviewed line that changes later | Approval covers every printed value of a filing copy and ends when one changes | A mark on single lines |

The items grid was built with the existing Taxora grid before this page was written. The Intuit pages were then used to
check its federal-only, state-only and both choices; nothing had to change.
