# OpenClaw update prompt — Taxora

Work on the Taxora repositories and worktrees under `D:\AI Projects\Taxora` and `D:\AI Projects\Taxora-Workspaces`. The verified migration target is D:, not P:.

## Required reading before changing code

Read the applicable `AGENTS.md`, `UNFINISHED_WORK.md`, `PROGRESS.md`, `COMPLETION_CHECKLIST.md`, `README.md`, `registry/coverage.json`, and `docs/milestone-gates.md`. Inspect Git status, branches, worktrees, recent commits, and branch relationships before editing.

Recent Taxora development is distributed across parallel branches. Do not assume that the newest timestamp is a consolidated release. Never commit client data, credentials, copyrighted reference documents, OpenTaxSolver archives, downloaded binaries, caches, or unreviewed generated artifacts.

## Update workflow

1. Start from the latest reviewed Taxora branch appropriate to the selected feature. Use a new branch and do not develop directly on `main`.
2. Use `D:\AI Projects\_Scratch\Taxora-OpenClaw` only for disposable downloads, extracted references, generated analysis, and temporary files.
3. Choose a specific incomplete checklist item. Record authoritative source year/version, exact scope, unsupported cases, and acceptance criteria before coding.
4. Preserve deterministic calculations, explicit missing-data behavior, versioned rules, diagnostics, provenance, and the single calculation engine. Never infer unsupported tax rules.
5. Use synthetic fixtures only. Implement the smallest coherent change with focused tests and integration coverage.
6. Run focused tests, then the broadest relevant regression suite. Clearly separate arithmetic coverage, form-layout coverage, UI behavior, storage behavior, native checks, and filing authorization.
7. Update `PROGRESS.md`, `COMPLETION_CHECKLIST.md`, and `UNFINISHED_WORK.md` truthfully. Keep PARTIAL labels until all documented cases and dependencies pass.
8. Review `git diff`, run `git diff --check`, scan staged content for secrets, client information, reference PDFs/ZIPs, and unintended generated files, then commit.
9. Push the branch to `origin`. Report branch, commit hash, source citations/hashes, tests, failures, skipped or unrun checks, changed files, unsupported cases, and remaining blockers.
10. After the push and verification, delete only `D:\AI Projects\_Scratch\Taxora-OpenClaw`; never delete repositories, worktrees, reference evidence, recovery files, or the shared scratch root.

Do not merge parallel branches automatically. First compare their histories and tests, resolve overlap deliberately, and create a reviewed integration branch. If authentication or project state blocks safe progress, preserve work on a named branch and report the exact blocker.
