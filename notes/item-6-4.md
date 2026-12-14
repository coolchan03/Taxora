# Item 6.4 - Printable Form 1120-S and K-1 set

## Built
- `taxora/form1120s_print.py`
  - `PAGE1_LINES`: 2025 Form 1120-S page 1 captions, lines 1a through 27 (including 23a-23c, 24a-24d, 24z).
  - `render_page1(...)`: prints values under printed captions, MISSING for absent lines, DRAFT banner when not fileable, attachments list.
  - `render_k1(...)`: prints K-1 values, but only when a verified caption table is supplied.
  - `PrintError`: refuses unknown keys (no invented field IDs), missing captions, empty attachment names, and K-1 values with no verified captions.
- `tests/test_form1120s_print.py`: 11 tests, synthetic values only. Passing: `python -B -m unittest discover -s tests -p "test_form1120s_print.py"`.

## Caption source
- Page 1 captions come from the printed 2025 Form 1120-S (irs-prior `f1120s--2025.pdf`, page 1, text extracted with `pdftotext -layout` from the saved copy). Dot leaders removed, otherwise verbatim.
- Caption check against the printed text is by reading the extraction; the captions have not been machine-diffed against the PDF.

## Not done / open
- **Schedule K-1 captions are NOT verified.** The saved PDF text stops at Schedule M-2 of the 1120-S; the K-1 pages were not in the extracted text. `K1_LINES` is empty, so `render_k1` refuses all K-1 values until the captions are added from the printed 2025 K-1. Do not fill them from memory.
- The web-fetch subagent could not read the PDF; the text came from a local `pdftotext` pass over the harness-saved copy.
- Sibling modules `form1120s_chain` and `form1120s_schedules` do not exist in the repo at the time of writing, so nothing is imported from them. Once they exist, the print model can take their line outputs directly; the line keys match the printed page 1 keys.
- Attachments are caller-supplied strings; no attachment rules are derived here.

## Process note
- I wrote the tests before reading AGENTS.md and MASTER_PLAN.md (CLAUDE.md asks for those first). I read them afterwards; the module follows their rules (no fabricated values, official sources only).
