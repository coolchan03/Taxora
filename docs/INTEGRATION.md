# Taxora integration handoff

## Source and runtime

Use the worktree at `D:\AI Projects\Taxora-Workspaces\individual-return-ui` on branch `claude/individual-return-ui`. The canonical repository is `D:\AI Projects\Taxora`. Keep source, workspaces, temporary build output, and client artifacts on D:.

Python 3.13 is required. The deterministic regression command is:

```bat
python -B -m unittest discover -s tests -q
```

## CLI boundaries

All JSON monetary values must be decimal strings or exact whole-dollar integers. Floats, duplicate keys, nonfinite values, and unsupported form/year combinations are rejected. Calculation actions produce review output only; a successful calculation is not filing authorization.

The Aera boundary is proposal-only:

```bat
python -B -m taxora --prepare-import examples\aera-synthetic.json --company-id synthetic-company-001 --year 2024
```

The package boundary is also review-only:

```bat
python -B -m taxora --assemble-package package.json
```

`package.json` must contain `form`, `tax_year`, `model`, and optional `fileable`. Fileable government attachments require unique nonnegative reviewed sequence numbers.

## Storage and security

Use the `.taxora` client container APIs for revisions and audit history. Encrypted storage requires an explicit 32-byte key or password-derived key; access-control, key recovery, and operational backup policy remain deployment responsibilities.

## Release workflow

Run `packaging\build_windows.ps1` from the D: worktree after installing the reviewed build dependencies. The script derives the executable name from `taxora/__version__.py`, refuses non-D: roots, and verifies the versioned artifact. Code signing and installer distribution are not included.
