"""Audit refusal messages in taxora/*.py and render docs/REFUSAL_AUDIT.md.

A *structured* refusal carries a Diagnostic (form, line, message and fix): it uses
``taxora.diagnostics.refuse(...)``, raises ``DiagnosticError`` (or a subclass), uses
``taxora.individual_payroll.guided(...)`` (a WorkpaperError carrying a diagnostic), or uses
a local helper that returns one. A *plain* refusal raises ``ValueError("...")``: the
message reaches the user as text only. ``taxora/diagnostic_adapter.py`` can read the form
and line out of a plain message and pick a fix, but a message that names no form or line
cannot jump to the field that fixes it.

Usage:
  python -B scripts/audit_refusals.py            regenerate docs/REFUSAL_AUDIT.md
  python -B scripts/audit_refusals.py --check    exit 0 when docs/REFUSAL_AUDIT.md is current
  python -B scripts/audit_refusals.py --stdout   print the report instead of writing it
  python -B scripts/audit_refusals.py --json     print the totals as JSON (for the baseline)
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from taxora.diagnostic_adapter import classify_message  # noqa: E402

DEFAULT_OUTPUT = ROOT / "docs" / "REFUSAL_AUDIT.md"

# Counts from before the 2026-12-21 conversion pass (plain ValueError refusals in taxora/*.py).
# The report shows these next to the current counts so each pass can show its change.
BASELINE = {
    "total_sites": 8752,
    "structured": 7786,
    "plain_total": 8,
    "plain_form_line": 0,
    "plain_form_only": 0,
    "plain_no_location": 7,
    "plain_dynamic": 1,
    "other_error": 958,
    "fix_hint": 465,
}

_FIX_HINT = re.compile(r"\b(?:Fix:|Use |Enter |Attach |Complete |Review |Check )", re.IGNORECASE)
_PLACEHOLDER_LINE = re.compile(r"(?i)(\blines?\s+)\{\}")
# Built-in exception classes that do not subclass ValueError are not refusal sites.
_NON_REFUSAL_BUILTINS = {
    "Exception", "RuntimeError", "TypeError", "KeyError", "IndexError", "OSError", "PermissionError",
    "FileNotFoundError", "FileExistsError", "NotImplementedError", "AssertionError", "AttributeError", "StopIteration",
}


@dataclass
class RefusalSite:
    line: int
    kind: str          # "structured", "plain" or "other_error"
    location: str      # "structured", "form_line", "form_only", "none" or "dynamic"
    fix_hint: bool


@dataclass
class ModuleAudit:
    name: str
    structured: int = 0
    form_line: int = 0
    form_only: int = 0
    none: int = 0
    dynamic: int = 0
    other_error: int = 0
    fix_hint: int = 0
    imports_diagnostics: bool = False
    sites: list[RefusalSite] = field(default_factory=list)

    @property
    def plain(self) -> int:
        return self.form_line + self.form_only + self.none + self.dynamic

    @property
    def total(self) -> int:
        return self.structured + self.plain + self.other_error

    def as_row(self) -> dict:
        return {
            "module": self.name, "total": self.total, "structured": self.structured,
            "form_line": self.form_line, "form_only": self.form_only, "none": self.none,
            "dynamic": self.dynamic, "other_error": self.other_error, "fix_hint": self.fix_hint,
            "plain": self.plain, "imports_diagnostics": self.imports_diagnostics,
        }


def _call_name(call: ast.Call) -> str | None:
    if isinstance(call.func, ast.Name):
        return call.func.id
    if isinstance(call.func, ast.Attribute):
        return call.func.attr
    return None


def _message_text(node) -> str | None:
    """Read the literal text of a message argument; {} marks a runtime value; None when unreadable."""
    if node is None:
        return None
    if isinstance(node, ast.Constant):
        return node.value if isinstance(node.value, str) else None
    if isinstance(node, ast.JoinedStr):
        return "".join(
            value.value if isinstance(value, ast.Constant) and isinstance(value.value, str) else "{}"
            for value in node.values
        )
    if isinstance(node, ast.BinOp):
        left = _message_text(node.left)
        if left is None:
            return None
        if isinstance(node.op, ast.Mod):
            return left + "{}"
        if isinstance(node.op, ast.Add):
            right = _message_text(node.right)
            return left + (right if right is not None else "{}")
        return None
    if isinstance(node, ast.IfExp):
        body, other = _message_text(node.body), _message_text(node.orelse)
        if body is None and other is None:
            return None
        return (body or "{}") + " " + (other or "{}")
    return None


def _normalise_message(message: str) -> str:
    """Let a runtime value straight after "line" count as a line for classification only."""
    return _PLACEHOLDER_LINE.sub(r"\g<1>0", message)


def _imports_diagnostics(tree: ast.AST) -> bool:
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            if any("diagnostics" in alias.name for alias in node.names):
                return True
        elif isinstance(node, ast.ImportFrom):
            if node.module and "diagnostics" in node.module:
                return True
            if any("diagnostics" in alias.name for alias in node.names):
                return True
    return False


def diagnostic_error_subclasses(parsed: dict[str, ast.AST]) -> set[str]:
    """Names of classes in the parsed modules that subclass DiagnosticError (directly or not)."""
    bases: dict[str, set[str]] = {}
    for tree in parsed.values():
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                names = set()
                for base in node.bases:
                    if isinstance(base, ast.Name):
                        names.add(base.id)
                    elif isinstance(base, ast.Attribute):
                        names.add(base.attr)
                bases.setdefault(node.name, set()).update(names)
    known = {"DiagnosticError"}
    changed = True
    while changed:
        changed = False
        for name, parents in bases.items():
            if name not in known and parents & known:
                known.add(name)
                changed = True
    return known


def non_refusal_error_subclasses(parsed: dict[str, ast.AST]) -> set[str]:
    """Custom classes rooted in a non-refusal builtin (storage, permission, runtime).

    These are not user-input refusals: a StorageError or PendingEditsError is an internal
    failure, not a diagnostic about a tax line.  ValueError roots stay refusal sites.
    """
    parents: dict[str, set[str]] = {}
    for tree in parsed.values():
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                names = set()
                for base in node.bases:
                    if isinstance(base, ast.Name):
                        names.add(base.id)
                    elif isinstance(base, ast.Attribute):
                        names.add(base.attr)
                parents.setdefault(node.name, set()).update(names)

    def ancestors(name: str, seen: set[str] | None = None) -> set[str]:
        seen = seen or set()
        for parent in parents.get(name, set()):
            if parent not in seen:
                seen.add(parent)
                ancestors(parent, seen)
        return seen

    result = set()
    for name in parents:
        chain = ancestors(name) | parents.get(name, set())
        if chain & _NON_REFUSAL_BUILTINS and not chain & {"ValueError", "DiagnosticError"}:
            result.add(name)
    return result


def _scan_tree(tree: ast.AST, known_errors: set[str], non_refusal_errors: set[str] = frozenset()) -> list[RefusalSite]:
    sites: list[RefusalSite] = []
    raises = [node for node in ast.walk(tree) if isinstance(node, ast.Raise) and node.exc is not None]
    for node in sorted(raises, key=lambda item: (item.lineno, item.col_offset)):
        exc = node.exc
        if isinstance(exc, ast.Call):
            name = _call_name(exc) or ""
            if name in non_refusal_errors:
                continue
            args = exc.args
            is_error_make = any(isinstance(arg, ast.Call) and _call_name(arg) == "make" for arg in args)
            if (name in known_errors or name in ("refuse", "guided") or name.lower().endswith("refuse")
                    or (name == "error" and is_error_make)):
                sites.append(RefusalSite(node.lineno, "structured", "structured", True))
                continue
            if name == "ValueError" or (name.endswith("Error") and name not in _NON_REFUSAL_BUILTINS):
                message = _message_text(args[0] if args else None)
                kind = "plain" if name == "ValueError" else "other_error"
                if message is None:
                    location = "dynamic"
                    fix_hint = False
                else:
                    location = classify_message(_normalise_message(message))
                    fix_hint = bool(_FIX_HINT.search(message))
                sites.append(RefusalSite(node.lineno, kind, location, fix_hint))
                continue
        elif isinstance(exc, ast.Name):
            if exc.id == "ValueError":
                sites.append(RefusalSite(node.lineno, "plain", "dynamic", False))
            elif exc.id in known_errors:
                sites.append(RefusalSite(node.lineno, "structured", "structured", True))
    return sites


def audit_module(source: str, name: str, known_errors: set[str] | None = None,
                 non_refusal_errors: set[str] | None = None) -> ModuleAudit:
    """Audit one module's source text."""
    known_errors = known_errors or {"DiagnosticError"}
    tree = ast.parse(source, filename=name)
    result = ModuleAudit(name=name, imports_diagnostics=_imports_diagnostics(tree))
    for site in _scan_tree(tree, known_errors, non_refusal_errors or set()):
        result.sites.append(site)
        if site.kind == "structured":
            result.structured += 1
        elif site.kind == "other_error":
            result.other_error += 1
        else:
            setattr(result, site.location, getattr(result, site.location) + 1)
        if site.fix_hint and site.kind != "structured":
            result.fix_hint += 1
    return result


def audit_repository(root: Path | str = ROOT) -> dict:
    """Audit every taxora/*.py file under root and return modules and totals."""
    root = Path(root)
    directory = root / "taxora"
    parsed: dict[str, ast.AST] = {}
    for path in sorted(directory.glob("*.py")):
        try:
            parsed[path.name] = ast.parse(path.read_text(encoding="utf-8"), filename=path.name)
        except (SyntaxError, OSError):
            continue
    known_errors = diagnostic_error_subclasses(parsed)
    non_refusal_errors = non_refusal_error_subclasses(parsed)
    modules = [audit_module((directory / name).read_text(encoding="utf-8"), name, known_errors, non_refusal_errors)
               for name in sorted(parsed)]
    modules.sort(key=lambda item: (-item.total, item.name))
    rows = [module.as_row() for module in modules]
    totals = {
        "modules_scanned": len(modules),
        "modules_with_refusals": sum(1 for module in modules if module.total > 0),
        "total_sites": sum(module.total for module in modules),
        "structured": sum(module.structured for module in modules),
        "plain_total": sum(module.plain for module in modules),
        "plain_form_line": sum(module.form_line for module in modules),
        "plain_form_only": sum(module.form_only for module in modules),
        "plain_no_location": sum(module.none for module in modules),
        "plain_dynamic": sum(module.dynamic for module in modules),
        "other_error": sum(module.other_error for module in modules),
        "fix_hint": sum(module.fix_hint for module in modules),
        "modules_without_structured": sum(1 for module in modules if module.plain > 0 and module.structured == 0),
        "modules_importing_diagnostics": sum(1 for module in modules if module.imports_diagnostics),
    }
    return {"modules": modules, "rows": rows, "totals": totals, "known_errors": sorted(known_errors)}


def _change(now: int, before: int) -> str:
    diff = now - before
    return "0" if diff == 0 else f"{diff:+d}"


def render_report(result: dict) -> str:
    """Render the audit result as deterministic Markdown."""
    totals = result["totals"]
    rows = result["rows"]
    modules = result["modules"]
    lines: list[str] = [
        "# Refusal audit (plain error messages)",
        "",
        "Generated by `python -B scripts/audit_refusals.py` from `taxora/*.py`. Do not edit this file by hand.",
        "Run the script again after changing a refusal.",
        "",
        "## Why this file exists",
        "",
        "A structured refusal carries a diagnostic: it names the form, the line, the problem and the exact fix,",
        "and the Problems panel can jump to the field that fixes it. It uses `taxora.diagnostics.refuse(...)`,",
        "raises `DiagnosticError` (or a subclass), raises `taxora.individual_payroll.guided(...)` (a",
        "`WorkpaperError` that carries the diagnostic), or calls a local helper that returns one.",
        "",
        "A plain refusal raises `ValueError(\"...\")`. The message reaches the user as text only.",
        "`taxora/diagnostic_adapter.py` reads the form and line from the message and picks a fix from its words,",
        "but a message with no form or line cannot jump to the field that fixes it.",
        "",
        "## Totals (before pass -> now)",
        "",
        "| Measure | Before pass | Now | Change |",
        "|---|---:|---:|---:|",
    ]
    measures = (
        ("Plain `ValueError` refusals", "plain_total"),
        ("- names a form and a line", "plain_form_line"),
        ("- names a form only", "plain_form_only"),
        ("- names no location", "plain_no_location"),
        ("- message not readable (dynamic)", "plain_dynamic"),
        ("Structured diagnostics (`DiagnosticError`, `refuse`, `guided`, helpers)", "structured"),
        ("Other custom `*Error` classes", "other_error"),
        ("Plain messages with a fix hint", "fix_hint"),
        ("All refusal sites", "total_sites"),
    )
    for label, key in measures:
        before = BASELINE.get(key, totals[key])
        lines.append(f"| {label} | {before:,} | {totals[key]:,} | {_change(totals[key], before)} |")
    lines.extend([
        "",
        f"Modules scanned: **{totals['modules_scanned']:,}**. "
        f"Modules with at least one refusal: **{totals['modules_with_refusals']:,}**. "
        f"Modules with plain refusals and no structured diagnostic yet: **{totals['modules_without_structured']:,}**. "
        f"Modules that import `diagnostics`: **{totals['modules_importing_diagnostics']:,}**.",
        "",
        "## Top modules by refusal sites (top 40)",
        "",
        "| Module | Total | Structured | Form + line | Form only | No location | Dynamic | Custom `*Error` | Fix hint |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for row in rows[:40]:
        lines.append(
            f"| `{row['module']}` | {row['total']} | {row['structured']} | {row['form_line']} | "
            f"{row['form_only']} | {row['none']} | {row['dynamic']} | {row['other_error']} | {row['fix_hint']} |"
        )
    lines.extend([
        "",
        "## Modules with plain refusals and no structured diagnostic yet",
        "",
        "Top 25 by plain refusal count:",
        "",
        "| Module | Plain | Form + line | Form only | No location | Dynamic | Reads diagnostics? |",
        "|---|---:|---:|---:|---:|---:|---|",
    ])
    plain_only = [module for module in modules if module.plain > 0 and module.structured == 0]
    plain_only.sort(key=lambda item: (-item.plain, item.name))
    for module in plain_only[:25]:
        lines.append(
            f"| `{module.name}` | {module.plain} | {module.form_line} | {module.form_only} | "
            f"{module.none} | {module.dynamic} | {'yes' if module.imports_diagnostics else 'no'} |"
        )
    lines.extend([
        "",
        f"<details><summary>All {len(plain_only)} modules with plain refusals and zero structured diagnostics</summary>",
        "",
        ", ".join(f"`{module.name}`" for module in sorted(plain_only, key=lambda item: item.name)) or "(none)",
        "",
        "</details>",
        "",
        "## Biggest modules (plain refusals)",
        "",
    ])
    by_plain = sorted((module for module in modules if module.plain > 0), key=lambda item: (-item.plain, item.name))
    for index, module in enumerate(by_plain[:15], start=1):
        lines.append(
            f"{index}. `{module.name}` — {module.plain} plain sites "
            f"({module.form_line} form + line, {module.form_only} form only, {module.none} no location, {module.dynamic} dynamic)"
        )
    f = totals
    lines.extend([
        "",
        "## What to do next",
        "",
        f"- **Add the line where only the form is named:** {f['plain_form_only']:,} plain messages. "
        "Each one becomes `refuse(form, line, message, fix)` with the printed line and a specific fix.",
        f"- **Add the form and line where neither is named:** {f['plain_no_location']:,} plain messages. "
        "Name the form and printed line, or raise a `DiagnosticError` with an explicit `Target`.",
        f"- **Add a fix hint where the message already names form and line:** {f['plain_form_line']:,} plain messages. "
        "Convert them to `refuse(...)` so the fix is written for that field.",
        f"- **Check the other custom `*Error` classes:** {f['other_error']:,} raises. "
        "A class that subclasses `ValueError` (not `DiagnosticError`) should become `DiagnosticError` or use `refuse`.",
        "- **Keep the baseline honest:** update `BASELINE` in `scripts/audit_refusals.py` only when starting a new pass; "
        "the `Change` column then shows that pass's progress.",
        "",
        "The adapter tests are in `tests/test_diagnostic_adapter.py`; this audit is tested in `tests/test_refusal_audit.py`.",
        "",
    ])
    return "\n".join(lines)


def write_report(result: dict, output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(render_report(result), encoding="utf-8")


def check_report(result: dict, output: Path) -> bool:
    """Return True when the file at output equals the report for result."""
    try:
        current = output.read_text(encoding="utf-8")
    except OSError:
        return False
    return current == render_report(result)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit plain refusal messages in taxora/*.py.")
    parser.add_argument("--check", action="store_true", help="exit 0 when the report file is current, 1 otherwise")
    parser.add_argument("--stdout", action="store_true", help="print the report instead of writing it")
    parser.add_argument("--json", action="store_true", help="print the totals as JSON")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="report path (default docs/REFUSAL_AUDIT.md)")
    args = parser.parse_args(argv)
    result = audit_repository(ROOT)
    if args.json:
        print(json.dumps(result["totals"], indent=2, sort_keys=True))
        return 0
    if args.stdout:
        sys.stdout.write(render_report(result))
        return 0
    if args.check:
        if check_report(result, args.output):
            print(f"{args.output} is current.")
            return 0
        print(f"{args.output} is out of date; run: python -B scripts/audit_refusals.py")
        return 1
    write_report(result, args.output)
    totals = result["totals"]
    print(
        f"Wrote {args.output}: {totals['total_sites']:,} refusal sites "
        f"({totals['structured']:,} structured, {totals['plain_total']:,} plain ValueError, "
        f"{totals['other_error']:,} other custom errors)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
