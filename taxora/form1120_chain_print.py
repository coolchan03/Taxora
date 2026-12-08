"""Strict draft rendering bridge for the reviewed 2025 Form 1120 page-1 chain."""

from .form1120_print import build_page1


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
