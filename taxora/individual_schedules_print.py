"""Strict draft rendering for reviewed individual supplemental schedules."""

from decimal import Decimal


def render_schedule(title, values, *, captions, entity_name, line_order, fileable=False):
    if not isinstance(values, dict) or not isinstance(captions, dict) or not entity_name:
        raise ValueError("Schedule identity, values and verified captions are required.")
    order = tuple(line_order)
    if any(key not in captions or not str(captions[key]).strip() for key in order):
        raise ValueError("Verified printed captions are required for every schedule line.")
    unknown = [key for key in values if key not in order]
    if unknown:
        raise ValueError(f"{title} line {unknown[0]!r} has no printed caption.")
    out = [] if fileable else ["DRAFT - NOT FOR FILING. Reviewed supplemental schedule."]
    out += [f"{title} (2025) - {entity_name}", "-" * 82]
    for key in order:
        raw = values.get(key)
        value = "MISSING" if raw is None else f"{Decimal(raw):,.2f}"
        out.append(f"  Line {key:>3}  {captions[key]:<56} {value:>16}")
    return "\n".join(out) + "\n"
