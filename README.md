# Taxora

Professional tax preparation for Windows and the web. See `MASTER_PLAN.md` for the full
requirements and `AGENTS.md` for the development rules.

Current state: engine-agnostic core foundations with tests (see `docs/ARCHITECTURE.md` and
`PROGRESS.md`). There are **no tax rules yet** and nothing here can produce a return.

## Development
```
python -m pip install -e ".[test]"
python -m pytest
```
All test data is synthetic. Never commit client data, credentials or reference workbooks.

## License
Taxora is free software under the GNU General Public License, version 3 or any later version.
See `LICENSE`.
