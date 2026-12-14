# Taxora 0.1.0 development release

This is a development foundation release. It is not a filing-ready tax product.

## Included

- Deterministic, exact-decimal federal workpapers across the reviewed 2025 individual, business, fiduciary, exempt-organization, estate, and gift slices.
- Structured diagnostics with form, line, message, and corrective action.
- Versioned coverage and source registries with SHA-256 pins for reviewed sources.
- SQLite client storage with revisions, audit history, encrypted storage, and encrypted backup APIs.
- Government/client/preparer copy selection and validated draft package envelopes.
- D:-drive Windows launcher guard and versioned PyInstaller build entry point.
- Optional `--encrypted` Windows launch mode with a native password prompt; credentials are not accepted on the command line.
- Native preparation UI with client sorting, diagnostics navigation, source detail, light/dark themes, and keyboard paths.

## Verification

The current regression suite passes 2,395 tests with 5 intentional skips. Run:

```bat
python -B -m unittest discover -s tests -q
```

## Explicit limitations

Official IRS PDF layouts and field IDs, complete return packages, electronic filing, signed installer distribution, historical-year verification, nationwide state/local calculations, and several tax-law branches remain incomplete. Unsupported paths fail closed and must not be treated as filing authorization.
