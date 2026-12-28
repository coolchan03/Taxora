"""Assembled text preview of a 2025 Form 1065 return set.

Joins the parts Taxora already builds, in form order: page 1 (header items A-J and lines
1a-23), Schedule B, Schedules L, M-1 and M-2, then one Schedule K-1 per partner. It adds
no amounts. Two cross-checks come from the printed form: item I is one Schedule K-1 "for
each person who was a partner at any time during the tax year", so the K-1s must match
the header's partner list; and a "Yes" to Schedule B question 4 means the partnership "is
not required to complete Schedules L, M-1, and M-2", so without it all three are
required. Schedule K and the Analysis of Net Income (Loss) come from
taxora.form1065_schedule_k_print; when M-1 and the analysis are both given, M-1 line 9
must equal analysis line 1. When Schedule B question 2a or 2b is Yes, Schedule B-1 (from
taxora.form1065_schedule_b1) is attached, and it must be the B-1 built from this Schedule B.
A Yes to question 33 attaches Schedule B-2 (taxora.form1065_schedule_b2), whose Part III line 1
must equal item I, the number of Schedules K-1. Schedule K line 2 must equal Form 8825 line 23
(taxora.form8825) when both are given; a nonzero line 2 without Form 8825 is an open part. Schedule K lines 8 and 9a tie the same way
to Schedule D (Form 1065) lines 7 and 15 (taxora.form1065_schedule_d).
Parts not given are listed as open, and the set is never called complete while
any is open or any line is MISSING. A text preview, not a fileable copy.
"""
from decimal import Decimal

from .form1065_header import render_text as render_header
from .form1065_print import PrintSet, render_text as render_printset
from .form1065_schedule_b import render_text as render_schedule_b
from .form1065_schedule_b1 import render_text as render_schedule_b1
from .form1065_schedule_b2 import render_text as render_schedule_b2
from .form1065_schedule_k_print import CHECKBOXES, render_analysis
from .form8825 import render_text as render_form8825
from .form1065_schedule_d import render_text as render_schedule_d
from .form1065_schedule_print import render_schedule_l, render_schedule_m1, render_schedule_m2
from .diagnostics import refuse


def assemble(*, header, page1, schedule_b, k1s, schedule_k=None, net_income_analysis=None,
             schedule_l=None, schedule_m1=None, schedule_m2=None, schedule_b1=None,
             schedule_b2=None, form8825=None, schedule_d=None, tax_year=2025):
    """Return {"text", "complete", "open_parts"} for the return set."""
    if type(tax_year) is not int or tax_year not in (2024, 2025):
        raise refuse('Form 1065', 'n/a', "Form 1065 return set assembly supports tax years 2024 and 2025.", "Form 1065 return set assembly supports tax years 2024 and 2025.")
    if type(header) is not dict or "items" not in header:
        raise refuse('Form 1065', 'n/a', "The return set needs the page 1 header model.", "The return set needs the page 1 header model.")
    if not isinstance(page1, PrintSet):
        raise refuse('Form 1065', 'n/a', "The return set needs the page 1 print model.", "The return set needs the page 1 print model.")
    if type(schedule_b) is not dict or "answers" not in schedule_b:
        raise refuse('Form 1065', 'n/a', "The return set needs the Schedule B model.", "The return set needs the Schedule B model.")
    if type(k1s) is not dict or any(not isinstance(v, PrintSet) for v in k1s.values()):
        raise refuse('Form 1065', 'n/a', "Give one Schedule K-1 print model per partner.", "Give one Schedule K-1 print model per partner.")
    if len(k1s) != header["items"]["I"] or set(k1s) != set(header["partners"]):
        raise refuse('Form 1065', 'n/a', "Attach one Schedule K-1 for each partner counted in item I.", "Attach one Schedule K-1 for each partner counted in item I.")
    small = schedule_b["answers"]["4"]
    parts = {"Schedule L": schedule_l, "Schedule M-1": schedule_m1, "Schedule M-2": schedule_m2}
    open_parts = []
    if schedule_k is None:
        open_parts.append("Schedule K (Partners' Distributive Share Items)")
    if net_income_analysis is None:
        open_parts.append("Analysis of Net Income (Loss) per Return")
    if schedule_m1 is not None and net_income_analysis is not None:
        if schedule_m1["lines"]["9"] != net_income_analysis["line1"]:
            raise refuse('Form 1065', '9', "Schedule M-1 line 9 must equal Analysis of Net Income (Loss) per Return line 1.", "Schedule M-1 line 9 must equal Analysis of Net Income (Loss) per Return line 1.")
    b1_needed = schedule_b["answers"]["2a"] or schedule_b["answers"]["2b"]
    if schedule_b1 is not None:
        if not b1_needed:
            raise refuse('Form 1065', 'n/a', "Schedule B-1 is attached only after a Yes to Schedule B question 2a or 2b.", "Schedule B-1 is attached only after a Yes to Schedule B question 2a or 2b.")
        if bool(schedule_b1["part_i"]) != schedule_b["answers"]["2a"] or \
                bool(schedule_b1["part_ii"]) != schedule_b["answers"]["2b"]:
            raise refuse('Form 1065', 'n/a', "Schedule B-1 does not match Schedule B questions 2a and 2b.", "Schedule B-1 does not match Schedule B questions 2a and 2b.")
    elif b1_needed:
        open_parts.append("Schedule B-1 (Information on Partners Owning 50% or More of the Partnership)")
    if schedule_b2 is not None:
        if not schedule_b["answers"]["33"]:
            raise refuse('Form 1065', 'n/a', "Schedule B-2 is attached only after a Yes to Schedule B question 33.", "Schedule B-2 is attached only after a Yes to Schedule B question 33.")
        if schedule_b2["part_iii"]["1"] != header["items"]["I"]:
            raise refuse('Form 1065', '1', "Schedule B-2 Part III line 1 must equal the number of Schedules K-1 in item I.", "Schedule B-2 Part III line 1 must equal the number of Schedules K-1 in item I.")
    elif schedule_b["answers"]["33"]:
        open_parts.append("Schedule B-2 (Election Out of the Centralized Partnership Audit Regime)")
    if form8825 is not None:
        if form8825.get("schedule_k_form") != "Form 1065":
            raise refuse('Form 1065', 'n/a', "Attach the partnership's Form 8825, not an S corporation's.", "Attach the partnership's Form 8825, not an S corporation's.")
        if schedule_k is not None and schedule_k["values"]["2"] != Decimal(form8825["summary"]["23"]):
            raise refuse('Form 1065', '2', "Schedule K line 2 must equal Form 8825 line 23.", "Schedule K line 2 must equal Form 8825 line 23.")
    elif schedule_k is not None and schedule_k["values"]["2"] not in (None, Decimal("0.00")):
        open_parts.append("Form 8825 (Rental Real Estate Income and Expenses)")
    if schedule_d is not None:
        if schedule_k is not None:
            for line in ("8", "9a"):
                if line in schedule_d["schedule_k"] and \
                        schedule_k["values"][line] != Decimal(schedule_d["schedule_k"][line]):
                    raise refuse('Form 1065', 'see message', f"Schedule K line {line} must equal the Schedule D (Form 1065) net routed to it.", f"Schedule K line {line} must equal the Schedule D (Form 1065) net routed to it.")
    elif schedule_k is not None and any(schedule_k["values"][line] not in (None, Decimal("0.00"))
                                        for line in ("8", "9a")):
        open_parts.append("Schedule D (Form 1065) (Capital Gains and Losses)")
    if not small:
        open_parts += [name for name, model in parts.items() if model is None]
    text = [f"Form 1065 ({tax_year}) return set - text preview, not a fileable government copy", "=" * 78,
            render_header(header), render_printset(page1), render_schedule_b(schedule_b, tax_year)]
    if schedule_b1 is not None:
        text.append(render_schedule_b1(schedule_b1))
    if schedule_b2 is not None:
        text.append(render_schedule_b2(schedule_b2))
    if form8825 is not None:
        text.append(render_form8825(form8825))
    if schedule_d is not None:
        text.append(render_schedule_d(schedule_d))
    if schedule_k is not None:
        text.append(render_printset(schedule_k["print"]))
        if tax_year == 2024:
            # f1065--2024.pdf page 5 has one line 16 checkbox; 16b is 2025-only.
            text.append(f"16 {'[X]' if schedule_k['checkboxes'].get('16a') else '[ ]'} {CHECKBOXES['16a']}")
        else:
            for box, caption in CHECKBOXES.items():
                text.append(f"{box} {'[X]' if schedule_k['checkboxes'][box] else '[ ]'} {caption}")
    if net_income_analysis is not None:
        text.append(render_analysis(net_income_analysis))
    if schedule_l is not None:
        text.append(render_schedule_l(schedule_l, tax_year))
    if schedule_m1 is not None:
        text.append(render_schedule_m1(schedule_m1, tax_year))
    if schedule_m2 is not None:
        text.append(render_schedule_m2(schedule_m2, tax_year))
    for partner in sorted(k1s):
        text.append(f"Schedule K-1 for partner {partner}")
        text.append(render_printset(k1s[partner]))
    missing = (not page1.complete or any(not k.complete for k in k1s.values())
               or (schedule_k is not None and not schedule_k["print"].complete))
    if schedule_l is not None and not schedule_l["balanced"]:
        open_parts.append("Schedule L does not balance")
    attachments = list(schedule_b["attachments"])
    if attachments:
        text.append("Attachments called for by Schedule B: " + "; ".join(attachments))
    if open_parts:
        text.append("Open parts: " + "; ".join(open_parts))
    complete = not missing and not open_parts
    text.append("Every part Taxora prints is present with no MISSING line; attachments, signatures and the "
                "partnership representative block are outside this preview." if complete else "Set incomplete.")
    return {"text": "\n".join(text), "complete": complete, "open_parts": open_parts,
            "attachments": attachments}
