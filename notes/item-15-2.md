# Item 15.2: field mapping to official PDF field names

Status: partial. Form 1040 (2025) is mapped for three lines. Every other form is refused as unverified.

## Built

- `taxora/field_map.py`
  - `FORM_SOURCES[("1040", 2025)]` stores the sha256, the field inventory (229 AcroForm field names, full dotted paths), and the verified line-to-field map.
  - `field_name_for(form, year, line)` returns the field name, or raises `FieldMapError`.
  - Refused: unknown form or year, unverified form, line with no verified field, and a mapped name missing from the inventory.
- `tests/test_field_map.py`: 7 tests. Covers 1a, 1z and 9 of Form 1040, unknown line, line without a verified field (1b), unknown form and year, unverified form (4797), and the sha256 format.

## Verification

- `python -B -m unittest discover -s tests -p "test_field_map.py"`: 7 tests, OK.

## Source and hash

- Form 1040 (2025), read with pypdf 7.2.0 from `C:/Users/Alex/AppData/Local/Temp/claude/s/392037410534/scratchpad/src/f1040--2025.pdf`.
- sha256 `3d31c226df0d189ced80e039d01cf0f8820c1019681a0f0ca6264de277b7e982`.
- The PDF is a fillable AcroForm (`/Form fields: fillable`, 229 fields).
- Provenance caveat: I could not locate the `irs-prior` folder. A second copy at `C:/Users/Alex/AppData/Local/Temp/claude/s/195386741647/scratchpad/f1040/f1040--2025.pdf` has a different sha256 (`b9c7d6f6027374fdd5dc4688bd9c8b1098084fabe719910aa2607c8e897ee2ef`). Both have identical field-name sets (229 names). Confirm which file is the official IRS download before relying on the hash. If the official file differs, regenerate the inventory and re-check the three line mappings.

## How the three lines were matched

- Field names were read from the AcroForm dictionary, not typed by hand.
- Each line was matched by position. The label's y-coordinate (from pypdf text visitor) was compared with the widget `/Rect` y-range in the same row:
  - 1a: label y=332, widget `f1_47[0]` at y 330-342, x 504-576.
  - 1z: label y=224, widget `f1_57[0]` at y 222-234.
  - 9: label y=56, widget `f1_73[0]` at y 54-66.
- The matching is by geometry only, with no OCR. A layout change in a future year would need the same check again.

## Refused / not done

- No mapping for any other form. This includes the forms already in the print models (4797, 4562, 8990, 3800, 8995-A, 6251, 1120, and the other print-model forms). Their fields are not extracted and they are unverified. Those forms need the same extraction and position check, one form at a time.
- Other 1040 lines (1b, 1c, ... 11a, etc.) have no mapping and are refused.
- Schedules (1040 Sch 1, A, etc.) are not in scope here.

## Remaining gaps

- Extract and verify the other print-model forms (next step for 15.2).
- Confirm the official IRS source for the 1040 copy and its hash.
