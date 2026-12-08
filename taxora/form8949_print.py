"""Draft text rendering for reviewed Form 8949 rows and Schedule D totals."""

from decimal import Decimal

from .form8949 import BOXES, SHORT, LONG, box_totals, schedule_d_totals


class Form8949PrintError(ValueError):
    pass


def _money(value):
    return f"{Decimal(value):,.2f}"


def _validate(rows):
    if not isinstance(rows, list):
        raise Form8949PrintError("Form 8949 rows must be a list.")
    for row in rows:
        if not isinstance(row, dict) or row.get("box") not in BOXES:
            raise Form8949PrintError("Unknown Form 8949 box.")
        if not isinstance(row.get("description"), str) or not row["description"].strip():
            raise Form8949PrintError("Form 8949 row description is required.")
        if row.get("reviewed") is not True:
            raise Form8949PrintError("Only reviewed Form 8949 rows may be printed.")


def render(rows, *, fileable=False, line1a="0", line4="0", line5="0", line6="0",
           line8a="0", line11="0", line12="0", line13="0", line14="0"):
    _validate(rows)
    totals = box_totals(rows)
    reconciliation = schedule_d_totals(rows, line1a, line4, line5, line6,
                                       line8a, line11, line12, line13, line14)
    out = [] if fileable else ["DRAFT - NOT FOR FILING. Reviewed Form 8949 summary."]
    out += ["Form 8949 (2025) - Sales and Other Dispositions of Capital Assets", "-" * 88]
    for row in rows:
        out.append(f"Box {row['box']}  {row['description']}  proceeds {row['proceeds']}  cost {row['cost']}  adjustment {row['adjustment']}")
    out += ["", "Box totals"]
    for box in sorted(totals):
        target = SHORT.get(box) or LONG[box]
        out.append(f"  Box {box} -> Schedule D line {target}: proceeds {_money(totals[box]['proceeds'])}, cost {_money(totals[box]['cost'])}, gain/loss {_money(totals[box]['gain'])}")
    out += ["", "Schedule D reconciliation"]
    for key in ("schedule_d_7", "schedule_d_15", "schedule_d_16"):
        out.append(f"  {key.replace('_', ' ')}: {_money(reconciliation[key])}")
    return "\n".join(out) + "\n"
