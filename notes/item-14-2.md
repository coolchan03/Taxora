# Item 14.2 — Client list with sortable client number

Status: headless model and Tk view built and tested. Not committed. COMPLETION_CHECKLIST.md and PROGRESS.md left untouched per task rules.

## Built

- `taxora/client_list.py` (headless, no Tk):
  - `natural_key(text)`: digit runs compare by numeric value, text runs case-insensitively (`C-9` < `C-10`).
  - `sort_clients(records, column, *, descending=False)`: returns a new list; ties keep input order (stable, also when descending). Columns: `client_number`, `display_name`; others raise `ValueError`.
  - `filter_clients(records, query)`: case-insensitive substring on `display_name`; blank query returns all.
  - `load_clients(paths)`: reads each `.taxora` store via `ClientStore(...).client` and adds a `path` key.
  - `ClientListModel`: holds records, sort column, direction and filter text. `set_sort(column)` reverses direction when the same column is chosen again, otherwise starts ascending. Sort state survives filter changes. Default: client number ascending.
- `taxora/ui/client_list.py`: `ClientListView(ttk.Frame)` with a filter `Entry` and a `Treeview` (client no., name, code).
  - Heading click calls `heading_clicked(column)`, which toggles sort through the model.
  - Shortcuts on the tree: Ctrl+N sorts by client number, Ctrl+D by name (both return `"break"`).
  - Active heading shows ▲/▼.

## Tests

- `tests/test_client_list.py`: 18 headless tests (numeric sort, stability, descending, case-insensitive name sort, filter, model sort state, load from real `ClientStore` files in a temp dir). All pass.
- `tests/test_client_list_ui.py`: 6 Tk tests, skipped when `tk.Tk()` fails (no display). They pass here. The keyboard test checks the binding and calls the same handler, because synthetic key events did not reach the unfocused test window.

Verification: `python -B -m unittest discover -s tests -p "test_client_list*.py"` → 24 tests, OK.

Red steps were observed first: the headless module was missing (ModuleNotFoundError), then two Tk assertions failed on my own wrong expectations and on keyboard focus. Both test expectations were corrected, and the failures are recorded here.

## Blocker: `taxora/ui` package shadows `taxora/ui.py` (not mine to fix)

- The original repo has `taxora/ui.py` (main app, `TaxoraApp`, `launch`).
- Another session created `taxora/ui/__init__.py` (docstring only) plus `diagnostics_panel.py` and `hoa_screen.py`, during item 14.1 work. That package now shadows `ui.py`.
- Result: `tests/test_workpaper_viewer.py` fails with `cannot import name 'TaxoraApp' from 'taxora.ui'`; `taxora/__main__.py` `from .ui import launch` is also broken until `ui.py` moves into the package or is renamed.
- I did not edit `taxora/ui/__init__.py` or `ui.py`. My `taxora/ui/client_list.py` imports fine through the package, so my tests run.
- Needs a decision from the 14.1 owner: move `ui.py` into `taxora/ui/` (e.g. as `app.py` with `__init__` re-exporting `TaxoraApp` and `launch`), or rename.

## Remaining gaps

- The client list is not wired into the main app: no menu/nav entry, since navigation belongs to 14.1. The view takes any `ClientListModel`, so it can be placed later.
- `load_clients` needs the caller to supply `.taxora` paths; there is no folder scan yet.
- Tk tests were not run on a machine without a display, so the skip path is untested here.
- Not done: COMPLETION_CHECKLIST.md / PROGRESS.md updates (owned by the user or a later step).
