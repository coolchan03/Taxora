# Item 14.5 — Print preview and print for forms and schedules

## What was built
- `taxora/print_preview.py`
  - `PrintLine(line, caption, amount, attachments)` and `PrintModel(title, lines)` define the generic print-model contract.
  - `render_preview(model, page_size=40)` returns a list of fixed-width plain-text pages (78 columns). Each page carries the title, a column header, and a `Page n of m` footer.
  - Captions are left-aligned in a 57-column field and wrap onto continuation rows. Amounts are right-aligned in a 14-column field, formatted with grouping and two decimals. A missing amount prints `MISSING`, never zero.
  - Attachments print on indented rows under their line.
  - `print_model(model, sender=None, scratch_dir=None, page_size=40)` renders the model and passes the pages to `sender`. The default sender writes `<title>.txt` (pages separated by form feeds) into a scratch directory and returns its path. No printer is touched by default. A real Windows printer call belongs in a caller-supplied sender.
  - `write_to_scratch(pages, scratch_dir, name=...)` is the default file writer.
- `tests/test_print_preview.py` — 20 tests: pagination, page headers and footers, alignment, wrapping, MISSING handling, attachments, refusal (missing or blank caption, blank title, refusal before any output), and the injectable sender and scratch file.

## Refusal rules
- A line whose caption is `None` or blank raises `ValueError`.
- A model with a blank title raises `ValueError`.
- Refusal happens before the sender is called, so nothing is printed.

## Not done / scope limits
- The print models owned by items 4.9, 5.5, 6.4 and 7.4 are not imported or adapted here. This module defines the generic contract they should map onto. The brief said to import those models, not edit them, but I did not add adapters because this worktree has no shared model interface for them to import.
- No real Windows printing path is implemented. The sender hook is the seam for it.
- PROGRESS.md and COMPLETION_CHECKLIST.md were not edited, per the brief.
- Nothing was committed or staged.

## Verification
- `python -B -m unittest discover -s tests -p "test_print_preview.py"` — 20 tests, OK.
- Full suite run: see the result reported in the session's final message.
