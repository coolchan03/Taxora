# Item 7.4 - Printable Form 1120 set

## Built
- `taxora/form1120_print.py`: print model for page 1, Schedule J, Schedule L (two columns),
  Schedule M-1, Schedule M-2, and an attachments list. `render_text()` gives a plain text copy.
- `tests/test_form1120_print.py`: 23 tests, synthetic values only. Run:
  `python -B -m unittest discover -s tests -p "test_form1120_print.py"` (23 OK).

## Caption source
- Printed 2025 Form 1120 at `https://www.irs.gov/pub/irs-prior/f1120--2025.pdf`.
- The web-fetch subagent could not read the PDF text. The saved copy was then read with
  `pdftotext -layout` and the captions were transcribed from that text.
- Local copies: the fetched PDF is under
  `C:\Users\Alex\.claude\projects\P--AI-Projects\75655679-834c-41a0-81e3-640bbb00278a\tool-results\webfetch-1796421919793-kya8yw.pdf`,
  and the extracted text is in the session scratchpad (`f1120-2025.txt`).
- The `irs-prior/` folder is not in this worktree. The PDF text was not checked against a
  second copy.

## Rules enforced
- Only printed keys are accepted. Unknown keys are refused. No field IDs are invented.
- A printed line with no caption in the caption table is refused at build time.
- A missing value prints `MISSING`, never 0.00. The section and the document carry a `complete` flag.
- Amounts go through `taxora.money` (exact Decimal, two cents, no floats).
- An attachment is listed only when the printed caption on the cited line names that form.

## Attachments
- Accepted from printed captions: Form 8990 (Schedule K line 24), Form 4797 (page 1 line 9),
  Form 4562 (page 1 line 20), Form 3800 (Schedule J line 5c), and Form 7205, 1125-A, 1125-E,
  Schedule D, Schedule PH, Form 2220, Form 8611, Form 8697, and others named by the captions.
- **Form 8949 is refused.** Form 1120 page 1 does not cite it. It belongs on Schedule D
  (Form 1120), which cites Form 8949 only in its own instructions. A brief example listed it, so
  this is a deliberate departure from the example.

## Known gaps / judgment calls
- Schedule L, M-1 and M-2 captions are abbreviated from the printed layout. The M-1 and M-2
  captions use the printed text, but the printed header wording is shortened (for example,
  "Income recorded on books this year not included on this return (itemize)"). Caption wording
  should be reviewed against the printed PDF before any official-copy use.
- Schedule J line 3 and line 4 caption placement was clear in the extracted text, but the
  `pdftotext` layout was jumbled around lines 3-9. Checked against the standard form layout only.
- Page 1 lines 37c-37e (routing and account numbers) are intentionally not printed.
- Keys `1a`, `1b`, `1c` and `2` through `8` repeat between page 1 and Schedule J. Attachment
  citations resolve to page 1 first, so a citation to those keys is ambiguous. Current
  attachment citations do not use these keys.
- Output is a print model. It is not the official government copy and does not decide filing.
- `taxora/form1120_chain.py` and `corporate_*` were not touched. Nothing was committed, staged, or
  stashed. COMPLETION_CHECKLIST.md and PROGRESS.md were not edited.
