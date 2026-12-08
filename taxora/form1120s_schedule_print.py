"""Strict draft rendering for the reviewed 2025 S-corporation Schedule K."""

from decimal import Decimal

from .form1120s_schedules import K_ALL_LINES


class SchedulePrintError(ValueError):
    pass


LINE_ORDER = (*K_ALL_LINES, "18")


def render_schedule_lines(title, values, *, captions, entity_name, ein, fileable=False,
                          line_order=None):
    if not isinstance(values, dict) or not entity_name or not ein:
        raise SchedulePrintError("Schedule identity and reviewed schedule values are required.")
    order = tuple(LINE_ORDER if line_order is None else line_order)
    if not isinstance(captions, dict) or any(key not in captions or not str(captions[key]).strip()
                                             for key in order):
        raise SchedulePrintError("Verified printed captions are required for every schedule line.")
    unknown = [key for key in values if key not in order]
    if unknown:
        raise SchedulePrintError(f"{title} line {unknown[0]!r} has no printed caption.")
    out = [] if fileable else [f"DRAFT - NOT FOR FILING. Reviewed {title} summary."]
    out += [f"{title} (2025) - {entity_name} - EIN {ein}", "-" * 82]
    for key in order:
        raw = values.get(key)
        value = "MISSING" if raw is None else f"{Decimal(raw):,.2f}"
        out.append(f"  Line {key:>3}  {captions[key]:<52} {value:>16}")
    return "\n".join(out) + "\n"


def render_schedule_k(values, *, captions, entity_name, ein, fileable=False):
    return render_schedule_lines("Schedule K (Form 1120-S)", values, captions=captions,
                                entity_name=entity_name, ein=ein, fileable=fileable)


def render_schedule_l(values, *, captions, entity_name, ein, fileable=False, line_order=None):
    order = tuple(line_order or tuple(values))
    if not isinstance(values, dict):
        raise SchedulePrintError("Schedule L values must be a mapping.")
    if any(key not in values for key in order) or any(key not in captions or not str(captions[key]).strip()
                                                     for key in order):
        raise SchedulePrintError("Verified printed captions are required for every Schedule L line.")
    for key in order:
        if not isinstance(values[key], dict) or set(values[key]) - {"beginning", "end"}:
            raise SchedulePrintError(f"Schedule L line {key!r} needs beginning/end columns.")
    out = [] if fileable else ["DRAFT - NOT FOR FILING. Reviewed Schedule L summary."]
    out += [f"Schedule L (Form 1120-S) (2025) - {entity_name} - EIN {ein}", "-" * 92,
            f"{'Line':>6}  {'Caption':<52} {'Beginning':>16} {'End':>16}"]
    for key in order:
        row = values[key]
        beginning = "MISSING" if row.get("beginning") is None else f"{Decimal(row['beginning']):,.2f}"
        end = "MISSING" if row.get("end") is None else f"{Decimal(row['end']):,.2f}"
        out.append(f"{key:>6}  {captions[key]:<52} {beginning:>16} {end:>16}")
    return "\n".join(out) + "\n"
