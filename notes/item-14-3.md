# Item 14.3 — Return entry screens per form, with line captions (partial)

Status: PARTIAL. Model seam built and tested. Per-form field lists and the Tk screen are NOT done.

## Done
- `taxora/return_entry_model.py`: `build_form_fields(form, registry=..., specs=...)` returns
  `EntryField(form, line, caption, type)` rows. Refuses the whole form on any missing or blank
  caption, on an unknown form, or on a form with no sourced line list. `SUPPORTED_FORMS` lists the
  nine forms in scope; `form_1120s_p1` is excluded until built.
- `tests/test_return_entry_model.py`: 9 headless tests, all passing
  (`python -B -m unittest discover -s tests -p "test_return_entry_model.py"`).

## Blockers
1. **No caption registry exists.** The print models (`taxora/print_preview.py`,
   `taxora/form1065_print.py`, `taxora/hoa_print.py`) take captions from the caller. No module holds
   captions for 1040, Schedule A/C/E, 8949, 4797, 8995-A, 6251 or 1120 page 1. AGENTS.md forbids
   inventing tax captions, so `FORM_SPECS` is empty and every form is refused for now.
   Needed: a verified caption and line source per form (official 2025 printed forms), then
   `FORM_SPECS` and the registry populated from it.
2. **`taxora/ui/` does not exist in this worktree.** Item 14.1 (`navigation.py`, `theme.py`) has not
   landed here. `taxora/ui/return_entry.py` would import them, so it was not written. Item 14.1 must
   land first, or this work must be rebased onto it.
3. **Form 1120-S page 1** is not built, so it is not in `SUPPORTED_FORMS`.

## Not verified
- No Tk tests written (no screen exists yet).
- No full-suite run; only the new test module was run.
