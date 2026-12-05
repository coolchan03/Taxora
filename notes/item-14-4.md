# Item 14.4: Diagnostics panel that jumps to the input

## Built
- `taxora/diagnostics_panel_model.py` (headless): `sort_diagnostics` (blocker, warning, info, then form, then natural line order so 9 precedes 24 and 2 precedes 2a), `resolve_target` (explicit `target` when present, else form as screen and line as field), `activate` (calls the navigation callable with `(screen, field)`).
- `taxora/ui/diagnostics_panel.py`: `DiagnosticsPanel(ttk.Frame)`, a compact Treeview with severity, form, line and message columns. Enter and double click call `activate` with the navigate callable supplied by the caller. It does not import navigation.
- `tests/test_diagnostics_panel_model.py` (10 tests), `tests/test_diagnostics_panel_ui.py` (4 Tk tests, skipped without a display).

## Verified
- `python -B -m unittest discover -s tests -p "test_diagnostics_*.py"`: 14 tests, OK. This run includes the Tk tests, which ran on this machine.
- The existing `tests/test_diagnostics.py` was not changed.

## Open items and hand-over
1. **Package name collision (for item 14.1).** `taxora/ui.py` is a module, and this item adds the `taxora/ui/` directory. A `taxora/ui/__init__.py` would shadow `ui.py` and break `from taxora import ui` (used by `__main__` and tests). Item 14.1 needs to move `ui.py` into the package, for example to `taxora/ui/app.py` with an `__init__.py` re-export, before `import taxora.ui.diagnostics_panel` works. Until then the Tk test loads the file by path with `importlib`.
2. **Explicit target (for item 2.3).** `taxora/diagnostics.py` has no `target` field yet, so every diagnostic falls back to form and line. Once 2.3 adds the field, `resolve_target` reads it as a mapping with `screen` and `field`, or as a `(screen, field)` pair. Item 2.3 should keep one of those shapes, or the model needs a change.
3. **Navigation wiring.** The panel receives a `navigate(screen, field)` callable. Item 14.1 should pass its navigation model's open-screen-and-field method. Nothing is wired in the app yet.
4. **Design.** The panel uses the default ttk theme, compact rows and no custom colors. Light and dark theme handling is left to 14.1's theme work, per MASTER.md and AGENTS.md.
5. **Not touched:** `COMPLETION_CHECKLIST.md`, `PROGRESS.md`, `taxora/diagnostics.py`, `taxora/ui.py`, and the git index.
