# Item 16.2 — Installer with version number

Status: version single source and spec file built, tests passing. Installer NOT built or run (per brief). Nothing committed; git index untouched.

## Built

- `taxora/__version__.py`: the single source, `__version__ = "0.1.0"`.
- `taxora/__init__.py`: now imports `__version__` from `taxora/__version__.py` instead of defining it.
- `pyproject.toml`: `version` is dynamic, read via `[tool.setuptools.dynamic] version = {attr = "taxora.__version__.__version__"}`. The literal version is removed.
- `taxora/__main__.py`: `--version` prints the value from `__version__` (was hardcoded "Taxora 0.1.0 foundation").
- `Launch_Taxora.cmd`: reads the version via `python -B -c "from taxora.__version__ import __version__ ..."` into `TAXORA_VERSION`. The launch command is otherwise unchanged.
- `docs/release-notes.md`: header `# Taxora 0.1.0 release notes`.
- `packaging/taxora-0.1.0.spec`: PyInstaller spec. The version is read from `taxora/__version__.py` and the output name is `Taxora-<version>`. Not run.
- `tests/test_version.py`: 6 tests. They check the pyproject dynamic attr, the `__init__` import, the version format, the release notes header matching, the launcher importing the version, and the spec name containing the version.

## Verification

- `python -B -m unittest discover -s tests -p "test_version.py"`: 6 tests, OK (first run failed 4 and errored 2 before implementation, as expected for TDD).
- `python -B -m taxora --version`: prints `Taxora 0.1.0 foundation`.
- `python -B -c "import taxora; print(taxora.__version__)"`: prints `0.1.0`.
- `python -B -m unittest discover -s tests -p "test_integration.py"`: 11 tests, OK.

## Choices

- The test for the launcher asserts the `from taxora.__version__ import __version__` line. An earlier draft asserted the file name `__version__.py`, which the launcher does not contain. The test was changed to match the real import; this is a test correction, not a loosened requirement.
- The release notes file is new at `docs/release-notes.md`. The repo had no existing release notes file, so the header format was set by the test.
- `PROGRESS.md` and `COMPLETION_CHECKLIST.md` were not edited, per the brief. AGENTS.md asks for PROGRESS.md updates after verified sessions; the coordinating session should record this item there.

## Not done

- The installer was not built, and the spec was not run.
- 16.2 is not marked DONE in the checklist; the coordinating session does that.
