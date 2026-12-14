# Item 2.3: diagnostics link to the input screen that fixes them

## What changed
- `taxora/diagnostics.py`
  - New `Target(screen, field)`: frozen plain data with `as_dict()`.
  - `Diagnostic.target` is optional (default `None`); `make()` and `refuse()` take `target=`.
  - Targets are validated: must be a `Target`, with non-empty screen and field.
  - New helper `navigation_target(diagnostic)` returns the target or `None`.
- `taxora/hoa_qualification.py`: every refusal targets screen `hoa_1120h` and the input field
  (`gross_income`, `exempt_function_income`, `expenditures`, `qualifying_expenditures`).
- `taxora/hoa_payments.py`: refusals target `hoa_1120h` and the settle() argument name
  (`line22`, `estimated`, `form2439`, `fuel4136`, `elective3800`, `backup`).
- `taxora/hoa_income_classification.py`: unknown association type targets `association_type`;
  all income-item refusals target `income_items`.
- `taxora/balance_check.py`: balance sheet targets `balance_sheet` / `opening_balances`;
  trial balance targets `trial_balance` / `account_balances`.
- `tests/test_diagnostic_targets.py`: 8 tests. Written first and confirmed failing (ImportError),
  then passing. Covers target data shape, validation, and that every HOA and balance diagnostic
  carries a target.

## Screen and field ids (for the UI, item 14.4)
These ids are proposed by this item. No input-screen registry exists in the repo yet, so
nothing in the UI resolves them. Whoever builds the 1120-H screen must use the same ids.
- `hoa_1120h`: gross_income, exempt_function_income, expenditures, qualifying_expenditures,
  line22, estimated, form2439, fuel4136, elective3800, backup, association_type, income_items
- `balance_sheet`: opening_balances
- `trial_balance`: account_balances

## Not covered
- `hoa_payments` line 23a/23c, attachment and recapture `Finding` objects are not `Diagnostic`s and
  carry no target. They were left as they were.
- `Target` has no UI code and no screen registry; that is item 14.4.

## Tests run
- `tests/test_diagnostic_targets.py`: 8 passed.
- `tests/test_diagnostics.py`: 6 passed.
- `tests/test_balance_check.py`: 11 passed.
- `test_hoa*.py` (75 tests): one run reported 1 failure (details not captured, that run's output
  was lost). Two later runs passed 75/75. Unexplained; another session may have edited a shared
  file during that run. Not reproduced.
