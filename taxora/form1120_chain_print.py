"""Strict draft rendering bridge for the reviewed 2025 Form 1120 page-1 chain."""

from .form1120_print import Form1120PrintError, build_page1, build_schedule_j
from taxora.diagnostics import make
from taxora.money import money


def _refused(line, message, fix):
    raise Form1120PrintError(make("blocker", "Form 1120", line, message, fix))


def _validate_reconciliations(lines):
    checks = (
        ("1c", ("1a", "1b"), lambda v: v[0] - v[1]),
        ("3", ("1c", "2"), lambda v: v[0] - v[1]),
        ("11", ("3", "4", "5", "6", "7", "8", "9", "10"), lambda v: sum(v)),
        ("27", tuple(str(n) for n in range(12, 27)), lambda v: sum(v)),
        ("28", ("11", "27"), lambda v: v[0] - v[1]),
        ("29c", ("29a", "29b"), lambda v: sum(v)),
        ("30", ("28", "29c"), lambda v: v[0] - v[1]),
    )
    for target, components, calculate in checks:
        if target not in lines or any(key not in lines for key in components):
            continue
        try:
            actual = money(lines[target])
            expected = calculate([money(lines[key]) for key in components])
        except (TypeError, ValueError) as exc:
            _refused(target, f"Form 1120 contains an invalid amount: {exc}",
                     "Recalculate the reviewed Form 1120 page one before printing.")
        if actual != expected:
            _refused(target, f"Form 1120 line {target} does not reconcile to its printed components.",
                     "Reconcile the supplied Form 1120 page-one lines before printing.")


def render_page1(lines, *, entity_name, ein, fileable=False):
    if not isinstance(lines, dict) or not entity_name or not ein:
        _refused("result", "Entity name, EIN and reviewed Form 1120 lines are required.",
                 "Provide the reviewed entity identity and page-one result before printing.")
    try:
        normalized = {key: f"{value:.2f}" if value is not None else None
                      for key, value in lines.items()}
    except (TypeError, ValueError) as exc:
        _refused("page 1", f"Form 1120 contains an invalid amount: {exc}",
                 "Recalculate the reviewed Form 1120 page one before printing.")
    _validate_reconciliations(normalized)
    section = build_page1(normalized)
    out = [] if fileable else ["DRAFT - NOT FOR FILING. Reviewed Form 1120 page 1."]
    out += [f"Form 1120 (2025) - {entity_name} - EIN {ein}", "-" * 78, section["title"]]
    for row in section["lines"]:
        out.append(f"{row['key']:>4}  {row['caption']:<60} {row['value']:>12}")
    return "\n".join(out) + "\n"


def render_schedule_j(lines, *, entity_name, ein, fileable=False):
    """Render reviewed Schedule J lines using the pinned caption table."""
    if not isinstance(lines, dict) or not entity_name or not ein:
        _refused("Schedule J", "Entity name, EIN and reviewed Schedule J lines are required.",
                 "Provide the reviewed entity identity and Schedule J result before printing.")
    try:
        normalized = {key: f"{value:.2f}" if value is not None else None
                      for key, value in lines.items()}
    except (TypeError, ValueError) as exc:
        _refused("Schedule J", f"Schedule J contains an invalid amount: {exc}",
                 "Recalculate the reviewed Schedule J before printing.")
    if "9" in normalized:
        if "9z" in normalized:
            _refused("Schedule J line 9", "Schedule J cannot contain both aggregate line 9 and line 9z.",
                     "Provide either aggregate line 9 or detailed line 9z, not both.")
        normalized["9z"] = normalized.pop("9")
    section = build_schedule_j(normalized)
    out = [] if fileable else ["DRAFT - NOT FOR FILING. Reviewed Form 1120 Schedule J."]
    out += [f"Form 1120 (2025) - {entity_name} - EIN {ein}", "-" * 78, section["title"]]
    for row in section["lines"]:
        out.append(f"{row['key']:>4}  {row['caption']:<60} {row['value']:>12}")
    return "\n".join(out) + "\n"
