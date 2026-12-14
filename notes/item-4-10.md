# Item 4.10 — Personal return user screen with error guidance

Status: view model and Tk view built and tested. Not committed. COMPLETION_CHECKLIST.md and PROGRESS.md untouched (per task rules).

## Built

- `taxora/personal_return_screen.py` (headless):
  - `SECTIONS` / `FIELDS`: filing status, income, deductions, payments. Each field has a form and line (Form 1040 1a, 2b, 3b, 12, 25a, 26; Schedule 1 line 3; Schedule A line 17).
  - `gather_values(source)`: normalizes raw inputs to every known field as a stripped string; unknown keys ignored; input not mutated.
  - Checks (`DEFAULT_CHECKS`): blank required field, format (non-negative money, up to 2 decimals; choices exact), deduction cross-check (itemized needs Schedule A line 17; standard with a Schedule A total is a warning).
  - `build_screen(source, checks=...)` runs the checks, converts each to `taxora/diagnostics.py` `Diagnostic`s, and returns a `ScreenModel`: `sections` (status ok/warning/blocked), `fields` (value, status ok/missing/invalid/warning/empty), `guidance` (severity, form, line, message, fix, section, field target), `ready`, `focus` (first targeted field). Guidance is sorted blocker, warning, info.
  - Existing refusals (`DiagnosticError`) keep their own diagnostic; other `ValueError`s become a blocker in section `general`.
- `taxora/ui_personal_return_screen.py` (Tk): `PersonalReturnScreen` renders the model. Enter moves to the next field, Ctrl+R re-runs checks, Enter or double-click on a guidance row focuses the fixing field, and the first targeted field takes focus after each refresh. Choice fields are read-only comboboxes.
- Tests:
  - `tests/test_personal_return_screen.py`: 36 tests (headless view model).
  - `tests/test_ui_personal_return_screen.py`: 7 tests, skip with `SkipTest` when Tk has no display.

## Verification

- `python -B -m unittest discover -s tests -p "test_*personal_return_screen*.py"`: 43 tests, OK (Tk tests ran here, display present).

## Deviations

- The widget is at `taxora/ui_personal_return_screen.py`, not `taxora/ui/personal_return_screen.py`. `taxora/ui.py` already exists; a `taxora/ui/` package would shadow it and break `import taxora.ui`. Follows the sibling `ui_*.py` pattern. Moving it would need `ui.py` moved into a package and its relative imports changed, which touches shared files.

## Gaps and refused scope

- The checks are input-shape and cross-field checks only. They do not call the individual workpaper dispatcher (`taxora/individual_workpapers.py` `run`) because that needs full records and trusted inputs per target. Wiring it in is a follow-up: pass its wrapper as an extra check.
- The field set is a small slice of Form 1040 (no dependents, credits, adjustments beyond the listed lines). No tax is computed on screen.
- Tax year is fixed at 2025, matching the individual workpaper dispatcher.
- Not done: no persistence, no notes on print, no keyboard tests with real focus assertions (headless focus is unreliable; the order map is tested instead).
