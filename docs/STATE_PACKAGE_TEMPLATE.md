# State package template

Purpose: make adding a state (1.1 and later) quick and reviewable. This is a skeleton and a checklist. It is not
a state. Nothing here is active in v1.0, and no existing state's numbers are changed by it.

Files: `taxora/state_template.py` (non-operative stub), `tests/test_state_template.py` (runs only with
`TAXORA_STATES=1`).

## 1. Release gate

- Every public entry point of a state module calls `release_scope.require_state_package("XX")` first.
  With `TAXORA_STATES` off (the v1.0 default) it refuses. Do not add a bypass.
- `TAXORA_STATES` is read only by `taxora/release_scope.py`. Truthy values are `1`, `true`, `on`, `yes`.
  Anything else stays off (fail closed).
- Tests for a state package must either pass with the switch off (refusal) or be skipped unless the switch is
  on. Tests that need the switch on use `unittest.skipUnless(release_scope.states_active(), ...)`.

## 2. Source pins

- Pin every instruction and form PDF by SHA-256 before it is used. Add a `data/<code>-<year>-sources-sha256.json`
  file, the same format as `data/irs-v1-sources-sha256.json`. Record the file name, source URL, printed revision,
  tax year and hash.
- A file whose printed revision is after the tax year is not used for that year's rules (ROADMAP.md working rules).
- Do not commit copyrighted reference workbooks or client data. Use synthetic fixtures.
- If an official PDF is not available for the year, mark the state BLOCKED in `BLOCKED_SOURCES.md` and do not
  calculate from memory or from an unpinned third-party copy without recording that in `KNOWN_ISSUES.md`.

## 3. Rule citations

- Every rate, threshold, credit limit and rounding rule in the module carries a citation in the module docstring
  or next to the code: the statute or regulation where it is given, plus the instruction page or line of the
  pinned source. Example from `taxora/state_tn_fae170.py`: "Schedule A: line 3 = $0.25 per $100 ... (Tenn. Code
  Ann. 67-4-2121)".
- Where the source is ambiguous (for example "major fraction"), write the reading chosen and why. Do not pick
  silently.
- Each cited line gets at least one test that uses a hand-checked number from the instructions.

## 4. Module layout

- `taxora/state_<code>_<form>.py`: one module per form or schedule, starting from `taxora/state_template.py`.
- Public functions take named keyword inputs and a `reviewed=False` flag. Unreviewed input is refused.
- Money uses `taxora.money.money` and `Decimal`. Rounding is stated per line (for example `ROUND_HALF_UP` to the cent).
- Negative amounts, out-of-range ratios and unsupported options raise `ValueError` with the state and line in the
  message. Each refusal is listed in the module docstring as "Refused".
- Entered-not-computed items and not-built items are listed in the docstring, so nobody mistakes a gap for a result.

## 5. Residency inputs

- Use `taxora/state_residency.py` for part-year and nonresident allocation (`proration_factor`, `allocate_by_days`,
  `part_year_income`, `nonresident_taxable_income`). Do not write a second allocation.
- Part-year and nonresident returns are after v1.0 (ROADMAP.md). A 1.1 state package that is resident-only must say
  so and refuse a part-year or nonresident input.
- Residency fields are entered, never guessed. Missing residency dates raise a refusal.

## 6. Registry and wiring

- Add the state code to `taxora/state_registry.py` only when the package is ready for review. Until then the
  template is not in the registry (`tests/test_state_template.py` checks this).
- Each form needs a coverage registry entry, a print mapping and an entry screen before it is called complete
  (ROADMAP.md, "v1.0 form inventory"). Screens and printouts are UI work and are tracked separately.

## 7. Tests

Minimum set per state form:

1. Refusal with the switch off (`require_state_package` message).
2. Hand-checked numbers from the pinned instructions, one test per cited line group.
3. Each refusal path (negative input, unreviewed input, out-of-range ratio, unsupported option).
4. Rounding edge cases (a remainder exactly at the half-cent, a major-fraction boundary).
5. Tests that need the switch on are skipped when the switch is off.

Run: `python -m pytest -q tests/test_state_template.py` (skipped), and `TAXORA_STATES=1 python -m pytest -q
tests/test_state_template.py` (runs).

## 8. KNOWN_ISSUES entries

Every state package adds entries to `KNOWN_ISSUES.md` for anything open. Use this shape:

- **What it is:** the state form or rule that is not built, refused or entered by hand.
- **Why open:** missing source, unbuilt schedule, unreviewed reading, owner decision.
- **Closes when:** the specific source is pinned, the calculation is built and tested, or the owner decides.

Take an entry out only when the fix is pushed with tests (KNOWN_ISSUES.md header rule).

## 9. Definition of done for a state package

- Source pins exist and match their SHA-256.
- Every cited rule has a test.
- Refusals are tested with the switch off and on.
- Not-built items are in the docstring and in `KNOWN_ISSUES.md`.
- `PROGRESS.md` is updated with the evidence (AGENTS.md).
