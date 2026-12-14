"""Assembled text preview of a 2025 Form 1065 return set.

Joins the parts Taxora already builds, in form order: page 1 (header items A-J and lines
1a-23), Schedule B, Schedules L, M-1 and M-2, then one Schedule K-1 per partner. It adds
no amounts. Two cross-checks come from the printed form: item I is one Schedule K-1 "for
each person who was a partner at any time during the tax year", so the K-1s must match
the header's partner list; and a "Yes" to Schedule B question 4 means the partnership "is
not required to complete Schedules L, M-1, and M-2", so without it all three are
required. Parts Taxora does not print yet (pages 3-5 other than these schedules, Schedule
K, and any attachments) are listed as open, and the set is never called complete while
any is open or any line is MISSING. A text preview, not a fileable copy.
"""
from .form1065_header import render_text as render_header
from .form1065_print import PrintSet, render_text as render_printset
from .form1065_schedule_b import render_text as render_schedule_b
from .form1065_schedule_print import render_schedule_l, render_schedule_m1, render_schedule_m2

NOT_PRINTED = ("Schedule K (Partners' Distributive Share Items)", "Analysis of Net Income (Loss) per Return")


def assemble(*, header, page1, schedule_b, k1s, schedule_l=None, schedule_m1=None, schedule_m2=None):
    """Return {"text", "complete", "open_parts"} for the return set."""
    if type(header) is not dict or "items" not in header:
        raise ValueError("The return set needs the page 1 header model.")
    if not isinstance(page1, PrintSet):
        raise ValueError("The return set needs the page 1 print model.")
    if type(schedule_b) is not dict or "answers" not in schedule_b:
        raise ValueError("The return set needs the Schedule B model.")
    if type(k1s) is not dict or any(not isinstance(v, PrintSet) for v in k1s.values()):
        raise ValueError("Give one Schedule K-1 print model per partner.")
    if len(k1s) != header["items"]["I"] or set(k1s) != set(header["partners"]):
        raise ValueError("Attach one Schedule K-1 for each partner counted in item I.")
    small = schedule_b["answers"]["4"]
    parts = {"Schedule L": schedule_l, "Schedule M-1": schedule_m1, "Schedule M-2": schedule_m2}
    open_parts = list(NOT_PRINTED)
    if not small:
        open_parts += [name for name, model in parts.items() if model is None]
    text = ["Form 1065 (2025) return set - text preview, not a fileable government copy", "=" * 78,
            render_header(header), render_printset(page1), render_schedule_b(schedule_b)]
    if schedule_l is not None:
        text.append(render_schedule_l(schedule_l))
    if schedule_m1 is not None:
        text.append(render_schedule_m1(schedule_m1))
    if schedule_m2 is not None:
        text.append(render_schedule_m2(schedule_m2))
    for partner in sorted(k1s):
        text.append(f"Schedule K-1 for partner {partner}")
        text.append(render_printset(k1s[partner]))
    missing = not page1.complete or any(not k.complete for k in k1s.values())
    if schedule_l is not None and not schedule_l["balanced"]:
        open_parts.append("Schedule L does not balance")
    attachments = list(schedule_b["attachments"])
    if attachments:
        text.append("Attachments called for by Schedule B: " + "; ".join(attachments))
    if open_parts:
        text.append("Open parts: " + "; ".join(open_parts))
    complete = not missing and not open_parts
    text.append("Set complete." if complete else "Set incomplete.")
    return {"text": "\n".join(text), "complete": complete, "open_parts": open_parts,
            "attachments": attachments}
