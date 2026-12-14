# Item 5.5 — Printable Form 1065 and K-1 set

Status: print model built and tested with synthetic values. Captions and field IDs are NOT verified, so this is not a printable government copy yet.

## Built
- `taxora/form1065_print.py`
  - `build_page_print(form, line_order, values, captions, attachments=None, field_map=None)` returns a `PrintSet` with ordered `PrintRow`s (line, caption, exact amount, field_id, attachments).
  - `build_k1_print(...)` does the same for a Schedule K-1 (Form 1065) set.
  - `render_text(model)` prints a plain-text summary. Missing amounts print `MISSING`, never `0.00`.
  - `FIELD_NAME_MAP` is the field-name hook. It is empty; no IDs are invented. Rows get `field_id=None` until a verified mapping is added.
- `tests/test_form1065_print.py` — 14 tests, all passing, synthetic values only.

## Refusals (raise ValueError)
- Any line in `line_order` with no caption, or a blank caption.
- A value or attachment for a line not in `line_order`.
- A blank attachment name.
- Malformed money strings (via `taxora.money.money`).

## Not done / blocked
- **Printed captions are not in the repo.** No 2025 Form 1065 or Schedule K-1 PDF is pinned in `third_party/` or `UPSTREAM_MANIFEST.json`, so no caption text is coded. Captions must be supplied by the caller until the printed 2025 forms are fetched and pinned with sha256.
- **Line order** is also caller-supplied for the same reason.
- **Field names** are unverified; `FIELD_NAME_MAP` stays empty until they are checked against the official forms.
- No government-format output; this is a review/print model only.
- Integration with the 1065 chain (5.2) and schedules (5.3) is not wired: those outputs are not in this worktree, and their files were not edited.
- `PROGRESS.md` and `COMPLETION_CHECKLIST.md` were not edited, per the session brief.
- Git was not touched (no commit/add/stash).

## Verification
Command: `python -B -m unittest discover -s tests -p "test_form1065_print.py"`
Result: Ran 14 tests, OK.

## Next steps for whoever continues
1. Pin the printed 2025 Form 1065 page 1 and Schedule K-1 (Form 1065) sources with sha256, then supply captions and line order from them.
2. Verify official field names and populate `FIELD_NAME_MAP`.
3. Connect the 5.2 and 5.3 outputs to the `values` inputs once they exist.
