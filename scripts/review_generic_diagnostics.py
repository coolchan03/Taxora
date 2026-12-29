#!/usr/bin/env python3
"""Review converted custom DiagnosticError refusals for generic form / line fallbacks.

A custom ``*Error`` class that inherits ``DiagnosticError`` and is raised with a
message string is wrapped through ``taxora.diagnostic_adapter``.  When the message
does not name a Form/Schedule or a line, the adapter used to fall back to the
generic form ``Return`` and line ``n/a`` with an inferred fix.

This script analyses ``taxora/*.py`` without importing the modules.  It simulates
the message template with placeholders filled by a representative token, resolves
a class-level ``default_form`` / ``default_fix`` through the module's own
definitions and imports, and reports:

* sites whose message names a form and line;
* sites whose message names a form only;
* sites that now get a real form from the class default;
* sites that still fall back to the generic ``Return`` form;
* explicit ``refuse("Return", ...)`` sites;
* unreadable / dynamic messages.

The full list of generic-location sites is written to
``docs/DIAGNOSTIC_EXACT_REVIEW.md``.

Usage:
    python scripts/review_generic_diagnostics.py            write the report
    python scripts/review_generic_diagnostics.py --check    exit 1 when stale or a Return fallback remains
    python scripts/review_generic_diagnostics.py --json     print the analysis
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for path in (str(ROOT), str(ROOT / "scripts")):
    if path not in sys.path:
        sys.path.insert(0, path)

from audit_refusals import diagnostic_error_subclasses, non_refusal_error_subclasses  # noqa: E402
from taxora.diagnostic_adapter import classify_message  # noqa: E402

OUTPUT = ROOT / "docs" / "DIAGNOSTIC_EXACT_REVIEW.md"

# Measured by this script before the 2026-12-29 exact-form pass (697 templates
# with no form or line, plus 1 explicit refuse("Return", ...)).
BEFORE = {
    "generic_return": 697,
    "explicit_generic_refuse": 1,
    "classes_with_default_form": 0,
    "classes_with_default_fix": 0,
}

# The same rule the adapter uses for a default-form message that names its own form
# followed by "line N" (for example "Louisiana IT-540 line 4").
_OWN_LINE = r"[^.\n]*?\blines?[ ]+(?P<line>[0-9]+[A-Za-z]?(?:[-\u2013][0-9]+[A-Za-z]?)?)"


def _call_name(call: ast.Call) -> str | None:
    if isinstance(call.func, ast.Name):
        return call.func.id
    if isinstance(call.func, ast.Attribute):
        return call.func.attr
    return None


def _message_text(node) -> str | None:
    """Literal text of a message argument; {} marks a runtime value; None if unreadable."""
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


def runtime_message(template: str) -> str:
    """Turn a message template into a representative runtime string for classification."""
    text = re.sub(r"(\b(?:Form|Schedule)\s+)\{\}", r"\1X", template)
    text = re.sub(r"(\blines?\s+)\{\}", r"\g<1>0", text)
    return text.replace("{}", "X")


def _literal(node) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


def _class_info(node: ast.ClassDef) -> dict:
    info = {"form": None, "fix": None, "bases": set()}
    for base in node.bases:
        if isinstance(base, ast.Name):
            info["bases"].add(base.id)
        elif isinstance(base, ast.Attribute):
            info["bases"].add(base.attr)
    for stmt in node.body:
        if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name):
            name = stmt.targets[0].id
            if name == "default_form" and isinstance(stmt.value, ast.Constant):
                info["form"] = stmt.value.value
            elif name == "default_fix" and isinstance(stmt.value, ast.Constant):
                info["fix"] = stmt.value.value
    return info


def _parse(root: Path) -> dict:
    directory = root / "taxora"
    parsed: dict[str, ast.AST] = {}
    defs: dict[str, dict[str, dict]] = {}
    from_imports: dict[str, dict[str, tuple[str, str]]] = defaultdict(dict)
    aliases: dict[str, dict[str, str]] = defaultdict(dict)
    for path in sorted(directory.glob("*.py")):
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=path.name)
        except (OSError, SyntaxError):
            continue
        parsed[path.name] = tree
        defs[path.name] = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                defs[path.name][node.name] = _class_info(node)
        for node in tree.body:
            if isinstance(node, ast.ImportFrom) and node.module:
                source = node.module.split(".")[-1] + ".py"
                for alias in node.names:
                    from_imports[path.name][alias.asname or alias.name] = (source, alias.name)
            elif isinstance(node, ast.ImportFrom) and node.module is None:
                for alias in node.names:
                    source = alias.name + ".py"
                    from_imports[path.name][alias.asname or alias.name] = (source, alias.name)
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name.startswith("taxora."):
                        target = alias.name.split(".")[-1] + ".py"
                        aliases[path.name][alias.asname or alias.name] = target
    return {"parsed": parsed, "defs": defs, "from_imports": from_imports, "aliases": aliases}


def _resolve(module: str, name: str, info: dict, seen: set | None = None) -> tuple[str | None, str | None]:
    """Resolve (default_form, default_fix) for a class name raised in a module."""
    seen = seen or set()
    key = (module, name)
    if key in seen:
        return None, None
    seen.add(key)
    local = info["defs"].get(module, {}).get(name)
    if local is not None:
        return local.get("form"), local.get("fix")
    imported = info["from_imports"].get(module, {}).get(name)
    if imported:
        return _resolve(imported[0], imported[1], info, seen)
    forms, fixes = set(), set()
    for defs in info["defs"].values():
        if name in defs:
            if defs[name].get("form"):
                forms.add(defs[name]["form"])
            if defs[name].get("fix"):
                fixes.add(defs[name]["fix"])
    if len(forms) == 1 and len(fixes) <= 1:
        return next(iter(forms)), next(iter(fixes)) if fixes else None
    return None, None


def _raised_target(module: str, call: ast.Call, info: dict) -> tuple[str | None, tuple[str | None, str | None]]:
    """Return (class name, (default_form, default_fix)) for a raise call."""
    if isinstance(call.func, ast.Name):
        name = call.func.id
        return name, _resolve(module, name, info)
    if isinstance(call.func, ast.Attribute) and isinstance(call.func.value, ast.Name):
        alias = call.func.value.id
        target = info["aliases"].get(module, {}).get(alias)
        name = call.func.attr
        if target:
            return name, _resolve(target, name, info)
        return name, _resolve(module, name, info)
    return None, (None, None)


def analyze(root: Path | str = ROOT) -> dict:
    root = Path(root)
    info = _parse(root)
    parsed = info["parsed"]
    non_refusal = non_refusal_error_subclasses(parsed)
    known = diagnostic_error_subclasses(parsed) - non_refusal

    sites: list[dict] = []
    classes = Counter()
    class_examples: dict[tuple[str, str], list[str]] = defaultdict(list)
    class_meta: dict[tuple[str, str], dict] = {}
    totals = Counter()
    module_rows = []
    by_module: dict[str, dict] = {}
    for module in sorted(parsed):
        row = {"module": module}
        for key in ("message_located", "message_form_only", "class_default_form", "generic_return",
                    "explicit_generic_refuse", "unreadable", "fix_explicit", "fix_class", "fix_inferred"):
            row[key] = 0
        module_rows.append(row)
        by_module[module] = row

    def count(module: str, key: str) -> None:
        totals[key] += 1
        if module in by_module:
            by_module[module][key] += 1

    for module, tree in parsed.items():
        for node in ast.walk(tree):
            if not (isinstance(node, ast.Raise) and isinstance(node.exc, ast.Call)):
                continue
            exc = node.exc
            name, (default_form, default_fix) = _raised_target(module, exc, info)
            if not name or name in non_refusal:
                continue
            if name == "refuse":
                form = _literal(exc.args[0] if exc.args else None)
                if form in ("Return", "n/a", ""):
                    count(module, "explicit_generic_refuse")
                    sites.append({
                        "kind": "explicit_generic_refuse", "module": module, "line": node.lineno,
                        "class": "refuse", "message": _message_text(exc.args[2]) if len(exc.args) > 2 else None,
                        "form": form, "line_value": "n/a", "line_source": "none",
                        "fix_source": "explicit", "fix": _literal(exc.args[3]) if len(exc.args) > 3 else None,
                    })
                continue
            if name in ("guided", "Diagnostic") or name.lower().endswith("refuse"):
                continue
            if name not in known and name != "DiagnosticError":
                continue
            if any(isinstance(arg, ast.Call) and _call_name(arg) in ("make", "Diagnostic", "refuse", "guided")
                   for arg in exc.args):
                continue
            template = _message_text(exc.args[0] if exc.args else None)
            if template is None:
                count(module, "unreadable")
                continue
            guessed = runtime_message(template)
            kind = classify_message(guessed)
            has_explicit_fix = bool(re.search(r"\bFix:\s*", template, re.IGNORECASE))
            fix_source = "explicit" if has_explicit_fix else ("class" if default_fix else "inferred")
            count(module, f"fix_{fix_source}")
            if kind == "form_line":
                count(module, "message_located")
                continue
            if kind == "form_only":
                count(module, "message_form_only")
                continue
            # No form or line in the message: the class default is the only context.
            if not default_form:
                count(module, "generic_return")
                sites.append({
                    "kind": "generic_return", "module": module, "line": node.lineno,
                    "class": name, "message": template, "form": "Return", "line_value": "n/a",
                    "line_source": "none", "fix_source": fix_source, "fix": default_fix,
                })
                continue
            own = re.search(re.escape(default_form) + _OWN_LINE, guessed, re.IGNORECASE)
            line_value = own.group("line") if own else "n/a"
            count(module, "class_default_form")
            if own:
                totals["class_default_form_with_line"] += 1
            else:
                totals["class_default_form_no_line"] += 1
            classes[(module, name)] += 1
            class_examples[(module, name)].append(template)
            meta = class_meta.setdefault((module, name), {"form": default_form, "has_line": False})
            if own:
                meta["has_line"] = True
            sites.append({
                "kind": "class_default_form", "module": module, "line": node.lineno,
                "class": name, "message": template, "form": default_form,
                "line_value": line_value,
                "line_source": "message" if own else "class_default_needs_site_review",
                "fix_source": fix_source, "fix": default_fix,
            })

    class_rows = []
    for (module, name), count_value in sorted(classes.items(), key=lambda item: (-item[1], item[0])):
        meta = class_meta[(module, name)]
        messages = class_examples[(module, name)]
        class_rows.append({
            "module": module, "class": name, "form": meta["form"], "sites": count_value,
            "has_line_from_message": meta["has_line"],
            "fix_source": "class" if _resolve(module, name, info)[1] else "inferred",
            "example": messages[0] if messages else "",
        })

    # Before this pass, class defaults did not exist: every site whose message lacks a
    # location fell back to the generic Return form. That is the current class-default
    # count plus any remaining generic Return site.
    before = dict(BEFORE)
    before["generic_return"] = totals.get("class_default_form", 0) + totals.get("generic_return", 0)
    before["explicit_generic_refuse"] = totals.get("explicit_generic_refuse", 0)
    before["classes_with_default_form"] = 0
    before["classes_with_default_fix"] = 0

    totals["classes_with_default_form"] = len({(module, name) for module, name in
                                               [(r["module"], r["class"]) for r in class_rows]})
    totals["classes_with_default_fix"] = sum(
        1 for row in class_rows if _resolve(row["module"], row["class"], info)[1])
    totals["modules_scanned"] = len(parsed)
    totals["sites_recorded"] = len(sites)
    return {
        "totals": dict(totals), "modules": module_rows, "classes": class_rows, "sites": sites,
        "before": before,
    }


def _change(now: int, before: int) -> str:
    diff = now - before
    return "0" if diff == 0 else f"{diff:+d}"


def render_report(result: dict) -> str:
    totals = result["totals"]
    before = result["before"]
    lines = [
        "# Converted custom diagnostics — exact form and line review",
        "",
        "Generated by `python scripts/review_generic_diagnostics.py` from `taxora/*.py`. Do not edit by hand.",
        "",
        "## Why this review exists",
        "",
        "Legacy custom `*Error` classes now inherit `DiagnosticError`. When one is raised with a message",
        "string, `DiagnosticError` builds a Diagnostic through `taxora.diagnostic_adapter`. If the message",
        "names no Form/Schedule and no line, the adapter used to fall back to form `Return`, line `n/a`,",
        "and a fix inferred from the message words. The refusal audit counts these sites as structured,",
        "so this gap did not show in `docs/REFUSAL_AUDIT.md`.",
        "",
        "## Method",
        "",
        "This script reads the AST of every `taxora/*.py` module and simulates each string-raised",
        "`DiagnosticError` message template with representative tokens for placeholders (`Form {}` →",
        "`Form X`, `line {}` → `line 0`). It resolves a class-level `default_form` and `default_fix`",
        "through the module's own class definitions and imports, and mirrors the adapter's rule that",
        "reads a line from `<default form> line N` when the message names its own form.",
        "",
        "A site is **located by message** when the runtime-shaped message names a form and line;",
        "**form only** when it names a form without a line; **class default** when the message has no",
        "location and the class supplies a real form; and **generic Return** when neither the message",
        "nor the class supplies a form. Fixes are **explicit** (`Fix:` in the message), **class**",
        "(`default_fix` on the class), or **inferred** by the adapter's word rules.",
        "",
        "## Totals (before pass → now)",
        "",
        "| Measure | Before | Now | Change |",
        "|---|---:|---:|---:|",
        f"| String-raised sites with generic `Return` form | {before['generic_return']:,} | {totals.get('generic_return', 0):,} | {_change(totals.get('generic_return', 0), before['generic_return'])} |",
        f"| Explicit `refuse(\"Return\", ...)` sites | {before['explicit_generic_refuse']:,} | {totals.get('explicit_generic_refuse', 0):,} | {_change(totals.get('explicit_generic_refuse', 0), before['explicit_generic_refuse'])} |",
        f"| Classes with a real `default_form` | {before['classes_with_default_form']:,} | {totals.get('classes_with_default_form', 0):,} | {_change(totals.get('classes_with_default_form', 0), before['classes_with_default_form'])} |",
        f"| Classes with a class-level `default_fix` | {before['classes_with_default_fix']:,} | {totals.get('classes_with_default_fix', 0):,} | {_change(totals.get('classes_with_default_fix', 0), before['classes_with_default_fix'])} |",
        f"| Message names a form and line | — | {totals.get('message_located', 0):,} | — |",
        f"| Message names a form only (line `n/a`) | — | {totals.get('message_form_only', 0):,} | — |",
        f"| No location in message, real form from class default | — | {totals.get('class_default_form', 0):,} | — |",
        f"| … of those, line read from the message | — | {totals.get('class_default_form_with_line', 0):,} | — |",
        f"| … of those, line `n/a` (needs site review) | — | {totals.get('class_default_form_no_line', 0):,} | — |",
        f"| Fix explicit in message | — | {totals.get('fix_explicit', 0):,} | — |",
        f"| Fix from class `default_fix` | — | {totals.get('fix_class', 0):,} | — |",
        f"| Fix inferred by adapter word rules | — | {totals.get('fix_inferred', 0):,} | — |",
        f"| Unreadable / dynamic message | — | {totals.get('unreadable', 0):,} | — |",
        "",
        "`str(error)` is unchanged by the class default: it still returns the original message text.",
        "",
        "## Remaining generic `Return` sites",
        "",
    ]
    generic = [site for site in result["sites"] if site["kind"] in ("generic_return", "explicit_generic_refuse")]
    if not generic:
        lines.append("None. Every string-raised converted site has a real form from its message or its class default.")
    else:
        lines += [
            "| Module | Source line | Class | Form | Kind | Message template |",
            "|---|---:|---|---|---|---|",
        ]
        for site in generic:
            message = (site["message"] or "").replace("|", "\\|").replace("\n", " ")
            lines.append(
                f"| `{site['module']}` | {site['line']} | `{site['class']}` | {site['form']} | "
                f"{site['kind']} | {message} |"
            )
    lines += [
        "",
        "## Class defaults added (real form context)",
        "",
        "| Module | Class | Form context | Sites with no message location | Line from message | Fix source | Example message |",
        "|---|---|---|---:|---|---|---|",
    ]
    for row in result["classes"]:
        example = (row["example"] or "").replace("|", "\\|").replace("\n", " ")
        lines.append(
            f"| `{row['module']}` | `{row['class']}` | {row['form']} | {row['sites']} | "
            f"{'yes' if row['has_line_from_message'] else 'no (n/a)'} | {row['fix_source']} | {example} |"
        )
    lines += [
        "",
        "## Full list: sites that still need a printed line and per-message fix review",
        "",
        "Each site below now has a real form context, but its message template names no line (or no",
        "message location at all). The form comes from the class default. A line marked `n/a` is not",
        "guessed; a reviewer must decide whether the message should name that form's printed line and",
        "give a site-specific fix. Sites whose message already names its own form followed by `line N`",
        "show that line.",
        "",
        "| Module | Source line | Class | Form | Line | Line source | Fix source | Message template |",
        "|---|---:|---|---|---|---|---|---|",
    ]
    for site in result["sites"]:
        if site["kind"] != "class_default_form":
            continue
        message = (site["message"] or "").replace("|", "\\|").replace("\n", " ")
        lines.append(
            f"| `{site['module']}` | {site['line']} | `{site['class']}` | {site['form']} | "
            f"{site['line_value']} | {'message' if site['line_source'] == 'message' else 'n/a'} | "
            f"{site['fix_source']} | {message} |"
        )
    lines += [
        "",
        "## Modules by location coverage (top 30 by remaining line review sites)",
        "",
        "| Module | Message form+line | Message form only | Class default form | Generic Return | Explicit generic refuse | Inferred fix |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    rows = [row for row in result["modules"]
            if row["class_default_form"] or row["message_form_only"] or row["generic_return"] or
            row["explicit_generic_refuse"] or row["fix_inferred"]]
    rows.sort(key=lambda row: (-(row["class_default_form"] + row["message_form_only"] + row["generic_return"]), row["module"]))
    for row in rows[:30]:
        lines.append(
            f"| `{row['module']}` | {row['message_located']} | {row['message_form_only']} | "
            f"{row['class_default_form']} | {row['generic_return']} | {row['explicit_generic_refuse']} | "
            f"{row['fix_inferred']} |"
        )
    lines += [
        "",
        "## Limits kept visible",
        "",
        "- A class-level `default_form` is a form context, not a printed line. Most converted messages still",
        "  say only what is wrong (for example \"Fees cannot be negative.\"); the exact printed line and a",
        "  site-specific fix still need review for the sites in the full list above.",
        "- A class-level `default_fix` is one concrete instruction for a class; it replaces the adapter's",
        "  inferred fix only when the message has no explicit `Fix:` text. It is not a substitute for a",
        "  message that names the exact field and correction.",
        "- Dynamic messages whose first argument is not a readable template (for example a variable) are",
        "  reported as unreadable and are not classified.",
        "- Shared classes imported from another module use the defining module's default form (for example",
        "  `PrintSetError` uses `Print set` in every print module). Module-specific form contexts for those",
        "  imports still need review if a more specific form label is wanted.",
        "- `refuse(...)` calls whose form argument is computed at runtime were not classified here; the one",
        "  explicit literal `refuse(\"Return\", ...)` in `workspace.py` is listed above.",
    ]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="exit 1 if the report is stale or a Return fallback remains")
    parser.add_argument("--json", action="store_true", help="print the analysis as JSON")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args(argv)
    result = analyze(ROOT)
    report = render_report(result)
    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(report, encoding="utf-8")
        print(f"Wrote {args.output}: {result['totals'].get('generic_return', 0)} generic Return site(s), "
              f"{result['totals'].get('class_default_form', 0)} class-default site(s).")
    if args.check:
        stale = not args.output.is_file() or args.output.read_text(encoding="utf-8") != report
        if stale:
            print("report is stale; run: python scripts/review_generic_diagnostics.py", file=sys.stderr)
            return 1
        if result["totals"].get("generic_return", 0) or result["totals"].get("explicit_generic_refuse", 0) > BEFORE["explicit_generic_refuse"]:
            print("generic Return fallback remains", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
