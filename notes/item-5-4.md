# Item 5.4: Schedule K-2 / K-3 (foreign and international items)

Status: data model and validation built; 18 tests pass. Not wired into the return engine, UI, storage or printing. No foreign tax credit computed.

## Files
- taxora/k2k3.py: line captions, category list, `caption()`, `validate_items()`.
- tests/test_k2k3.py: 18 synthetic tests (caption lookup, refusal of unknown lines, foreign-item country/category checks, normalization, no-FTC output shape).

## Sources (printed 2025, Form 1065 schedules)
Local copies in Federal_Tax_Library\Excluded_Secondary_and_Return_Materials\12_Entity_Schedules_2025:
- f1065sk2_2025_ed9fdea03.pdf, sha256 f309b5afea77110c95356d4105a7b83b836069103b73aa60fbe4d17fa4660a98 (Schedule K-2, Parts I, II, III)
- f1065sk3_2025_de45434b8.pdf, sha256 6285dcb7162786d5d79c4cb38e95ff5fe7cba18c61de7f5ca84c6686a49a3bfd (Schedule K-3, Parts I, II, III)

Captions were read from pdftotext -layout output.

## Caveats
- These are the Form 1065 schedules. The folder also holds the Form 1120-S versions (f1120sk2/sk3); they are not modeled. The brief named "irs-prior" sources, which I did not find locally. I used these files because they are the printed 2025 text available here. Confirm they are the intended sources.
- Some captions wrap in print. Stored captions are the first printed line only, and a few lines are truncated (for example "Ordinary dividends (exclude amount"). Verify against the PDF before any printed output.
- K-2 Part III is not pinned. Lines not listed are refused, not guessed.
- Category codes (letters) are blank in the text layer, so the model stores printed category captions only. Country codes are validated as two uppercase letters; no country list is embedded, so an invalid but well-formed code is not caught.
- K-3 Part I line 12 ("Form 8865 information") is in the K-3 table only; K-2 Part I line 12 is "Reserved for future use".

## Validation rules
- Item needs form, part, line, amount, source ("us" or "foreign").
- Unknown form, part or line is refused.
- Amounts are exact decimal strings (signed), normalized to two places.
- A foreign item without a two-letter uppercase country code, or without a printed category, refuses the whole batch.
- US items carry no country or category.

## Not done
- No foreign tax credit, Form 1116/1118, or apportionment computation.
- No wiring into return storage, schedules or printing.
- K-2 Part III and the remaining K-3 Part III lines are not pinned.
