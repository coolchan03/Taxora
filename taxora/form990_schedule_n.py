"""Schedule N (Form 990) 2025, Liquidation, Termination, Dissolution, or Significant Disposition of Assets: answers,
dependent sub-questions, the Part III explanations they trigger and the Part X zero-balance tie-out.

Source (pinned): f990sn--2025.pdf. Part I applies when Form 990 Part IV line 31 is Yes, Part II when line 32 is Yes.
Dependencies as printed:
  Part I and II line 2e (name the person and explain in Part III) when any of 2a-2d is Yes;
  Part I line 3 No -> describe in Part III; 4b only when 4a is Yes; 6b and 6c only when 6a is Yes (6b No -> explain in
  Part III, 6b Yes -> describe the defeasance in Part III); line 5 is answered whatever the others are.
  Note on Part I: "If the organization distributed all of its assets during the tax year, then Form 990, Part X,
  column (B), line 16 (Total assets), and line 26 (Total liabilities), should equal -0-." This module takes
  distributed_all_assets and the Part X end-of-year totals and refuses a break in that tie.
Refused (ValueError): a missing answer, an answer to a skipped sub-question, a Part I or II completed when the
Part IV line that triggers it is No, a nonzero end-of-year total with distributed_all_assets, and an unreviewed set.
Not built: the asset rows (columns (a)-(f)), Part III text, state notice rules for line 4a.
"""
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")


def _yn(label, v):
    if not isinstance(v, bool):
        raise refuse('Form 990', 'see message', f"Schedule N line {label} needs an explicit Yes/No answer.", f"Schedule N line {label} needs an explicit Yes/No answer.")
    return v


def _line2(prefix, a2, e_named):
    for k in ("a", "b", "c", "d"):
        _yn(f"{prefix} 2{k}", a2[k])
    if any(a2.values()):
        if e_named is not True:
            raise refuse('Form 990', '2e', f"Schedule N {prefix} line 2e: name the person and explain in Part III when any of "
                             "2a-2d is Yes (enter True once done).", f"Schedule N {prefix} line 2e: name the person and explain in Part III when any of "
                             "2a-2d is Yes (enter True once done).")
        return [f"{prefix} line 2e: name the person involved and explain"]
    if e_named is not None:
        raise refuse('Form 990', '2e', f"Schedule N {prefix} line 2e applies only when any of 2a-2d is Yes.", f"Schedule N {prefix} line 2e applies only when any of 2a-2d is Yes.")
    return []


def schedule_n(*, part4_line31, part4_line32, part1, part2, distributed_all_assets, part10_eoy_total_assets,
               part10_eoy_total_liabilities, reviewed):
    """part1 / part2 are dicts (or None when the Part IV line is No). part1 keys: line2 {a,b,c,d}, line2e, line3,
    line4a, line4b, line5, line6a, line6b."""
    if reviewed is not True:
        raise refuse('Form 990', 'n/a', "Schedule N requires an explicitly reviewed input set.", "Schedule N requires an explicitly reviewed input set.")
    _yn("Part IV 31", part4_line31)
    _yn("Part IV 32", part4_line32)
    if part4_line31 != (part1 is not None) or part4_line32 != (part2 is not None):
        raise refuse('Form 990', '31', "Schedule N Part I is completed only when Part IV line 31 is Yes, and Part II only when "
                         "line 32 is Yes.", "Schedule N Part I is completed only when Part IV line 31 is Yes, and Part II only when "
                         "line 32 is Yes.")
    notes = []
    if part2 is not None:
        notes += _line2("Part II", part2["line2"], part2["line2e"])
    if part1 is not None:
        notes += _line2("Part I", part1["line2"], part1["line2e"])
        if not _yn("3", part1["line3"]):
            notes.append("Part I line 3: describe why assets weren't distributed per the governing instruments")
        if _yn("4a", part1["line4a"]):
            _yn("4b", part1["line4b"])
        elif part1.get("line4b") is not None:
            raise refuse('Form 990', '4b', "Schedule N Part I line 4b applies only when 4a is Yes.", "Schedule N Part I line 4b applies only when 4a is Yes.")
        _yn("5", part1["line5"])
        if _yn("6a", part1["line6a"]):
            if _yn("6b", part1["line6b"]):
                notes.append("Part I line 6c: describe how the tax-exempt bond liabilities were defeased or settled")
            else:
                notes.append("Part I line 6c: explain why the tax-exempt bond liabilities weren't defeased")
        elif part1.get("line6b") is not None:
            raise refuse('Form 990', '6b', "Schedule N Part I line 6b applies only when 6a is Yes.", "Schedule N Part I line 6b applies only when 6a is Yes.")
        _yn("distributed all assets", distributed_all_assets)
        if distributed_all_assets:
            ta = money(part10_eoy_total_assets if isinstance(part10_eoy_total_assets, str)
                       else str(part10_eoy_total_assets))
            tl = money(part10_eoy_total_liabilities if isinstance(part10_eoy_total_liabilities, str)
                       else str(part10_eoy_total_liabilities))
            if ta != 0 or tl != 0:
                raise refuse('Form 990', '16', "Schedule N: all assets were distributed, so Form 990 Part X column (B) lines 16 "
                                 "and 26 must both be zero.", "Schedule N: all assets were distributed, so Form 990 Part X column (B) lines 16 "
                                 "and 26 must both be zero.")
    elif distributed_all_assets is not None:
        raise refuse('Form 990', 'n/a', "Schedule N distributed_all_assets applies only with Part I.", "Schedule N distributed_all_assets applies only with Part I.")
    return {"part_iii_explanations": tuple(notes)}
