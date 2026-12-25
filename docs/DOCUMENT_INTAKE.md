# Document intake and OCR limits

Status: 1.0.10, 2026-12-25. This page describes what `taxora/document_intake/` does and what it
does not do. The audit lists OCR and document intake as open (BUG-016 and the Part IV workpaper
notes). The code exists, but real documents and real OCR have not been tested.

## What the pipeline does

`taxora.document_intake.pipeline.run_intake(path, ctx=..., known_sha256=..., backends=..., llm_hook=..., vision=...)`
reads a PDF, image or multi-page TIFF and returns an `IntakeReport`:

- file name and SHA-256;
- form kinds found and the source of each page (text layer, OCR, vision or refused);
- candidate values with the printed line that supports them;
- issues and flags (tax-year mismatch or missing year, identity mismatch, missing recipient or
  payer identifier, duplicate document by SHA-256);
- proposals, each linked to a Taxora target line only when `taxora/field_sources.py` has a
  reviewed field for it.

`IntakeReport.written` is always `False`. The pipeline has no write path into a return. A
reviewer must approve a proposal through the approvals workflow before anything is posted.

## Page text sources

1. **PDF text layer.** A PDF page with embedded text is read with `pypdfium2`; no OCR is used.
2. **Local vision model.** If a `VisionClient` is configured (`taxora/document_intake/vision.py`,
   enabled by its own flag), a page without a text layer goes to that model. A model reading
   carries a warning flag and still needs explicit reviewer acceptance.
3. **OCR adapters.** Otherwise the pipeline tries the installed backends in order:
   `tesseract` (command line reads a PNG on stdin) and `paddleocr` (`PaddleOCR` 2.x `ocr()` with
   a 3.x `predict()` fallback; not exercised in this environment).
4. **Refusal.** With no backend available the page is returned with source `refused` and the
   message `OCR backend unavailable`. Nothing is guessed.

## Supported forms and boxes

The deterministic extractor reads only four form kinds and these boxes:

| Form | Boxes | Target when mapped |
|---|---|---|
| Form W-2 | 1 and 2 | Form 1040 lines 1a and 25a |
| Form 1099-INT | 1 | Form 1040 line 2b |
| Form 1099-DIV | 1a | Form 1040 line 3b |
| Form 1099-NEC | 1 | Schedule C line 1 |

A value is proposed only when exactly one amount is found for the box, the box label appears
on the same or the immediately preceding line, and no other line gives a different amount for
the same box. Otherwise no value is produced. A different box or form gets no mapped line and
the report says so.

## Local AI hook

`LocalLlmHook` is optional and disabled by default (`DisabledLlmHook`). In this version it is
never consumed to change a value; the report says `disabled` or
`available; not consumed in this version`.

## Limits (still open)

- No real scanned document or real OCR output has been tested. Tests use synthetic text
  fixtures (`tests/test_document_intake.py`, `tests/test_vision_intake.py`); the OCR source
  caps confidence at medium.
- Tesseract and PaddleOCR are optional local programs. They are not project dependencies and
  are not installed in the build container. PaddleOCR model files carry their own licence and
  were not audited or downloaded.
- A vision model warning always stays on the proposal; a reviewer must accept it.
- Values are proposals only. There is no automatic posting, no batch approval and no intake on
  the web app or Android.
- Only the boxes in the table above are extracted. W-2 box 12, state and local boxes, 1099
  interest and dividend detail beyond the listed boxes, K-1s and business documents are not
  read.
- A corrected document with a different amount is a separate proposal until an earlier one is
  withdrawn; transaction-level duplicate matching is not built.

## How to try it on synthetic data

```bash
python -B -m pytest -q tests/test_document_intake.py tests/test_vision_intake.py
```

The existing tests import `pymupdf`. It is not installed in the build container, so
`tests/test_document_intake.py` was not run in the 2026-12-25 session; run it in an
environment that has `pymupdf`.

To try a real image locally, install `tesseract` (or configure the vision client), then call
`run_intake` on a test copy of a form with `ReturnContext` for a synthetic client. Check the
`pages` list first: a `refused` page means no OCR backend was found. Do not use real taxpayer
documents in a development environment.
