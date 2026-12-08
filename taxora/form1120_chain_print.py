"""Strict draft rendering bridge for the reviewed 2025 Form 1120 page-1 chain."""

from .form1120_print import build_page1, build_schedule_j


def render_page1(lines, *, entity_name, ein, fileable=False):
    if not isinstance(lines, dict) or not entity_name or not ein:
        raise ValueError("Entity name, EIN and reviewed Form 1120 lines are required.")
    normalized = {key: f"{value:.2f}" if value is not None else None
                  for key, value in lines.items()}
    section = build_page1(normalized)
    out = [] if fileable else ["DRAFT - NOT FOR FILING. Reviewed Form 1120 page 1."]
    out += [f"Form 1120 (2025) - {entity_name} - EIN {ein}", "-" * 78, section["title"]]
    for row in section["lines"]:
        out.append(f"{row['key']:>4}  {row['caption']:<60} {row['value']:>12}")
    return "\n".join(out) + "\n"


def render_schedule_j(lines, *, entity_name, ein, fileable=False):
    """Render reviewed Schedule J lines using the pinned caption table."""
    if not isinstance(lines, dict) or not entity_name or not ein:
        raise ValueError("Entity name, EIN and reviewed Schedule J lines are required.")
    normalized = {key: f"{value:.2f}" if value is not None else None
                  for key, value in lines.items()}
    if "9" in normalized:
        if "9z" in normalized:
            raise ValueError("Schedule J cannot contain both aggregate line 9 and line 9z.")
        normalized["9z"] = normalized.pop("9")
    section = build_schedule_j(normalized)
    out = [] if fileable else ["DRAFT - NOT FOR FILING. Reviewed Form 1120 Schedule J."]
    out += [f"Form 1120 (2025) - {entity_name} - EIN {ein}", "-" * 78, section["title"]]
    for row in section["lines"]:
        out.append(f"{row['key']:>4}  {row['caption']:<60} {row['value']:>12}")
    return "\n".join(out) + "\n"
