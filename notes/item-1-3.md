# Item 1.3: source pinning registry

Status: registry and tests added; 13/13 tests pass
(`python -B -m unittest discover -s tests -p "test_source_registry.py"`).

## Files
- `taxora/source_registry.py`: `Source` records (form id, year, URL, sha256, status, used_by), `get_source`, `require_verified`, `validate_source`, `validate_registry`.
- `tests/test_source_registry.py`: consistency, rejection of missing/malformed sha256, rejection of unverified or blocked entries used by computing modules, fail-closed lookups, seeded hashes match existing pins.
- `notes/item-1-3.md`: this note.

## Method
- Seeded from sha256 pins in PROGRESS.md and module docstrings.
- Re-downloaded each official PDF from irs.gov to a scratch folder and hashed it with sha256sum. Forms with a full pin in the repo matched it. Forms with only an 8-character prefix in PROGRESS.md (f1040sb, f1040sc, f1040se, i8990, p915) matched the prefix; the full hash is now recorded from the fresh download.
- Read the printed year with `pdftotext` for f1040, f8995, f1040sd, f8949, i8960, i8990, f1040sb, and the Schedule 1/A/C/E/SE PDFs. The 2025 year is confirmed for f1040, f8995, f1040sd, f8949, i8960, i8990 and f1040sb. For the rest, the year rests on the filename and the prior pin. Treat this as a gap to close.

## Status summary
- Verified: 27 entries, including every entry with a `used_by` computing module.
- Unverified: `f1040` (no repo pin, no computing module) and `f8995` (no repo pin, not computed).
- Blocked: none. No source was unobtainable.
- Years: only 2025 is registered. Any other year fails closed.

## Findings and open items
- `taxora/niit_8960.py`: docstring cites `irs-pdf/i8960.pdf` with no year in the URL. The printed text reads 2025, so the registry pins it as 2025.
- `taxora/social_security_taxable.py` (p915) and `taxora/business_interest_8990.py` (i8990 in docstring) rely on prefix-only pins in PROGRESS.md. The registry now has the full hashes from a fresh download. Consider replacing the prefixes in PROGRESS.md.
- The registry does not yet link the computing modules to the registry at runtime. Modules still hardcode their pins in docstrings. The tests check only the registry's own data.
- Not done: no other years; no state or local forms; PROGRESS.md and COMPLETION_CHECKLIST.md untouched.
- TDD: I wrote the tests before the module, but did not capture the initial failing run. The 13-test run above is the passing result.
- Git: no git commands run; changes are uncommitted.
