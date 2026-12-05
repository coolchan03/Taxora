# Item 3.9 - HOA user screen

Status: built and tested. Not committed (no git add/commit per session rules). Checklist and PROGRESS.md not edited.

## Built
- taxora/hoa_screen.py: headless view model. `build_view(association_type, items, expenditures, qualifying_expenditures)` returns `HoaScreenView` with status (`qualifies` | `does_not_qualify` | `blocked`), income totals and rows (with IRS citation), two test rows (60% gross income, 90% expenditure; "Not evaluated" when blocked), and diagnostics from taxora/diagnostics.py (severity, form, line, message, fix). Every bad item is listed, not just the first. Missing expenditures keep classified income visible and block only the tests. An info diagnostic states the screen is not a filing decision.
- taxora/ui/__init__.py and taxora/ui/hoa_screen.py: `HoaScreen(ttk.Frame)`. Entry form (label, category, amount, association type, expenditures), Treeviews for items, tests and diagnostics. Keys: Enter adds item, Delete/Backspace removes selected item, F5 re-checks, Alt+I focuses entry. Theme via taxora.ui_theme.apply_theme. No network.

## Tests
- tests/test_hoa_screen.py: 11 view-model tests, headless.
- tests/test_hoa_screen_ui.py: 3 Tk construction tests; skipped automatically when no display (this machine has one, so they ran).
- Results: `python -B -m unittest discover -s tests -p "test_hoa_screen*.py"` -> 14 tests OK. Regression `-p "test_hoa_*.py"` -> 78 tests OK.
- TDD: view-model tests were written first and failed on the missing module; one expectation was then corrected to the designed behavior (blocked = tests not evaluated).

## Not done / limits
- Dark-theme rendering was not visually inspected; only apply_theme is called. Keyboard flow was checked by unit path (add/remove/refresh), not by a manual Tab-order walk.
- Expenditure fields are free text validated by taxora/money.py via qualification.
- Per-item errors are checked one item at a time; cross-item errors (none exist in classify today) are not checked.
