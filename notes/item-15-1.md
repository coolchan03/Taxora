# Item 15.1 — Government, client and preparer copies

Status: selection logic built and tested. Not committed. COMPLETION_CHECKLIST.md and PROGRESS.md untouched (per task rules).

## Built

- `taxora/copies.py`: `build_copies(model)` returns `{"government", "client", "preparer"}`, each with ordered `pages` and `attachments` id lists. Input model is not mutated.
- `tests/test_copies.py`: 9 synthetic-model tests covering each copy's contents, the government and client exclusion rules, fail-closed handling of unknown page kinds and audience values, and non-mutation.

## Input shape (assumed; no print model module exists in the repo yet)

No print model is defined in the repo at this point, so `copies.py` defines the input it needs:

- `pages`: `{id, kind, title, body}`. Kinds: `return`, `schedule`, `worksheet`, `statement` go to all three copies. `diagnostic`, `preparer_notes`, `review_notes` go to the preparer copy only.
- `attachments`: `{id, title, audience}`, where audience is any of `government`, `client`, `preparer`.

When the real print model lands (from another item), it should map onto this shape or this module should be adapted to it. Nothing was imported or edited from other items.

## Verification

- `python -B -m unittest discover -s tests -p "test_copies.py"`: 9 tests, OK.

## Decisions to confirm

- Client copy also excludes `preparer_notes` and `diagnostic` pages. The rule only required excluding internal review notes; I chose to exclude preparer-facing material too, and this is easy to loosen.
- Unknown page kinds and audience values raise `ValueError` instead of being placed somewhere. This is the fail-closed choice.

## Not done

- Field mapping to official PDF names (15.2) and IRS assembly order (15.3) are out of scope.
- No rendering of the selected pages; this only selects ids.
- Checklist and PROGRESS.md were not updated, per the task rules.
