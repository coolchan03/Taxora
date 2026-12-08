"""Strict draft rendering for the reviewed 2025 S-corporation Schedule K."""

from decimal import Decimal

from .form1120s_schedules import K_ALL_LINES


class SchedulePrintError(ValueError):
    pass


LINE_ORDER = (*K_ALL_LINES, "18")
def render_schedule_k(values, *, captions, entity_name, ein, fileable=False):
    if not isinstance(values, dict) or not entity_name or not ein:
        raise SchedulePrintError("Entity name, EIN and reviewed Schedule K values are required.")
    if not isinstance(captions, dict) or any(key not in captions or not str(captions[key]).strip()
                                             for key in LINE_ORDER):
        raise SchedulePrintError("Verified printed captions are required for every Schedule K line.")
    unknown = [key for key in values if key not in LINE_ORDER]
    if unknown:
        raise SchedulePrintError(f"Schedule K line {unknown[0]!r} has no printed caption.")
    out = [] if fileable else ["DRAFT - NOT FOR FILING. Reviewed Schedule K summary."]
    out += [f"Schedule K (Form 1120-S) (2025) - {entity_name} - EIN {ein}", "-" * 82]
    for key in LINE_ORDER:
        raw = values.get(key)
        value = "MISSING" if raw is None else f"{Decimal(raw):,.2f}"
        out.append(f"  Line {key:>3}  {captions[key]:<52} {value:>16}")
    return "\n".join(out) + "\n"
