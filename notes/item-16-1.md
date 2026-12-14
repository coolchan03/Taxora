# Item 16.1 - Windows desktop startup test

## What was written
- tests/test_startup_smoke.py (new). Tests:
  - entry module taxora.__main__ imports without a display and exposes main() - PASSED
  - taxora.ui exposes launch() and TaxoraApp - FAILED
  - Launch_Taxora.cmd runs `python -B -m taxora`, which is taxora.__main__ - PASSED
  - window construct/destroy (TaxoraApp on a temp workspace, then destroy root) - ERROR

## Display
- A display WAS available: tkinter.Tk() opened successfully on this Windows session (Tk 8.6, Python 3.13.15), so the window test was not skipped.

## Run
- python -B -m unittest discover -s tests -p "test_startup_smoke.py" -v
- Result: Ran 4 tests, FAILED (failures=1, errors=1).

## Root cause (not fixed here - outside this item)
- taxora/ui.py (old module, contains TaxoraApp and launch) and taxora/ui/ (new package, __init__.py dated 12/4/2026 4:28 PM, with client_list.py, diagnostics_panel.py, hoa_screen.py) now coexist.
- Python loads the package first, so `taxora.ui` no longer exposes launch or TaxoraApp.
- Verified: `python -B -c "from taxora.ui import launch"` -> ImportError.
- Effect: taxora/__main__.py does `from .ui import launch`, so the desktop launch path (Launch_Taxora.cmd / `python -B -m taxora` with no args) fails with a traceback. `--version` still works because it does not import ui.
- Fix options for the owning session: move TaxoraApp/launch into taxora/ui/__init__.py (or a submodule re-exported there), or rename the old taxora/ui.py. Not done by this session.

## Not claimed
- No Windows startup pass is claimed. The launcher and window checks did not pass in this run.
- Git was not used. Checklist and PROGRESS.md were not edited.
