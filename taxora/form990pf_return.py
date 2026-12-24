"""Form 990-PF (2025) whole-return figures: the computed parts tied together.

Sources (pinned, verified against data/irs-2025-pdf-sha256.json): f990pf--2025.pdf and i990pf--2025.pdf,
"Which Parts To Complete" table, Part I lines 7, 8 and 12, Part III, Part IV, Part X and Part XI.

Ties made here, on top of each part's own checks (taxora.form990pf_core):
  Part I line 7 column (b) = Part IV line 2 when a gain, else 0 (f990pf Part IV line 2).
  Part I line 8 column (c) = Part IV line 3 plus any short-term gain from debt-financed property,
    not below zero, for a foundation claiming operating status ("Only private operating
    foundations report their short-term capital gains on line 8"); 0 for any other foundation.
  Part IV line 3 is required only of foundations that complete Part I column (c) (the table).
  Part III from Part I line 27a and Part II line 29.
  Part V line 1b from Part I line 27b.
  Part X line 1 = Part IX line 6, line 2a = Part V line 5; Part XI line 1a = Part I line 26 column (d);
    Part XII line 1 = Part X line 7 and line 4 = Part XI line 4.
  A foundation claiming operating status leaves Parts X and XII out and completes Part XIII; an
    exempt operating foundation (section 4940(d)(2)) claims operating status.

Exempt foreign foundations (``foreign``, f990pf Heading items D1 and D2; i990pf "Which Parts To
Complete" and Item D2): part5 kind "exempt_foreign" (4% of Part I line 12 column (b)); no Part IV and
nothing on Part I line 7. "d1" completes Parts IX-XII like a domestic foundation; "d2" (the 85% test
of Regulations 53.4948-1(b) met, section 4948(b)) leaves Parts X and XII out, and Parts IX and XI
too unless it claims operating status. A taxable foreign foundation (Form 1040-NR or 1120-F filer)
doesn't complete Part V and isn't built.

Refused: a part given that the table leaves out; a tie that doesn't hold.
"""
from decimal import Decimal

from taxora.form990pf_core import (part1, part2, part3, part4, part5, part9, part10, part11, part12, part15a,
                                   part13)
from taxora.money import money

ZERO = Decimal("0.00")
INPUTS = {"part1", "part2", "part3", "part4", "part5", "part9", "part10", "part11", "part12", "part13", "part15a"}


def build_form990pf(*, operating, inputs, debt_financed_short_term_gain="0", foreign=None, reviewed):
    """operating: True when the foundation claims private operating foundation status.

    inputs: {"part1": part1 kwargs, "part2": part2 kwargs, "part3": {"line3", "line5"},
    "part4": {"rows", "line3"} (line3 None when Part I column (c) isn't completed), "part5": part5
    kwargs without line27b and part1_line12b, "part9": part9 kwargs, "part10": {"line2b", "line4",
    "line6"}, "part11": {"line1b", "line2", "line3a", "line3b"}, "part12": part12 kwargs without
    line1 and line4_qualifying, "part13": part13 kwargs, "part15a" (optional): {"rows",
    "special_event_expenses"}, tied to Part I}. Each part's own "reviewed" comes from here.
    """
    if reviewed is not True:
        raise ValueError("Form 990-PF requires an explicitly reviewed input set.")
    if type(operating) is not bool:
        raise ValueError("Form 990-PF operating must be true or false (claims private operating foundation "
                         "status, section 4942(j)(3)).")
    if not isinstance(inputs, dict) or set(inputs) - INPUTS:
        raise ValueError(f"Form 990-PF inputs are by part: {', '.join(sorted(INPUTS))}.")
    if foreign not in (None, "d1", "d2"):
        raise ValueError("Form 990-PF foreign is None (domestic), d1 (exempt foreign organization) or d2 (one "
                         "that meets the 85% test of Regulations 53.4948-1(b)).")
    needed = {"part1", "part2", "part3", "part5"} | (set() if foreign else {"part4"})
    if foreign != "d2" or operating:
        needed |= {"part9", "part11"}
    needed |= {"part13"} if operating else ({"part10", "part12"} if foreign != "d2" else set())
    missing, extra = needed - set(inputs), set(inputs) - needed - {"part15a"}
    if missing:
        raise ValueError(f"Form 990-PF needs {', '.join(sorted(missing))}.")
    if extra:
        raise ValueError(f"Form 990-PF: {', '.join(sorted(extra))} isn't completed by this foundation (i990pf "
                         "2025, Which Parts To Complete: Parts X and XII not by operating or 85%-test foreign "
                         "foundations, Part XIII only by operating ones, Part IV not by foreign ones).")
    for k, v in inputs.items():
        if not isinstance(v, dict) or "reviewed" in v:
            raise ValueError(f"Form 990-PF {k} inputs must be a dict without its own reviewed flag.")
    kind = inputs["part5"].get("kind")
    if (kind == "exempt_foreign" and not foreign) or (foreign and kind == "domestic"):
        raise ValueError("Form 990-PF Part V kind exempt_foreign goes with a foreign foundation (foreign d1 or d2), "
                         "and a foreign foundation uses exempt_foreign or, claiming operating status, "
                         "exempt_operating.")
    if kind == "exempt_operating" and not operating:
        raise ValueError("An exempt operating foundation (section 4940(d)(2)) is a private operating "
                         "foundation; set operating.")

    p1 = part1(**inputs["part1"], reviewed=True)
    p2 = part2(**inputs["part2"], reviewed=True)
    p3 = part3(part2_result=p2, part1_result=p1, **inputs["part3"], reviewed=True)
    if foreign:
        if any(p1["7"][c] != ZERO for c in ("a", "b", "c", "d")):
            raise ValueError("Form 990-PF: a foreign foundation doesn't complete Part I line 7 (i990pf 2025, Item D2 "
                             "note).")
        p4 = {"rows": [], "2": None, "3": ZERO, "part1_line7": ZERO, "part1_line8c": ZERO}
    else:
        p4_in = dict(inputs["part4"])
        if set(p4_in) != {"rows", "line3"}:
            raise ValueError("Form 990-PF part4 inputs are rows and line3.")
        no_line3 = p4_in["line3"] is None
        if no_line3 and operating:
            raise ValueError("Form 990-PF Part IV line 3 is required of a foundation claiming operating status "
                             "(it completes Part I column (c)).")
        p4 = part4(rows=p4_in["rows"], line3="0" if no_line3 else p4_in["line3"], reviewed=True)
        if no_line3:
            p4["3"] = None
    for line, col in (("7", "b"), ("8", "c")):
        stray = [c for c in ("a", "b", "c", "d") if c != col and p1[line][c] != ZERO]
        if stray:
            raise ValueError(f"Form 990-PF Part I line {line} is entered in column ({col}) only (f990pf--2025.pdf); "
                             f"column ({stray[0]}) has an amount.")
    if p1["7"]["b"] != p4["part1_line7"]:
        raise ValueError(f"Form 990-PF Part I line 7 column (b) ({p1['7']['b']}) must be Part IV line 2 when a "
                         f"gain, else 0 ({p4['part1_line7']}).")
    debt = money(debt_financed_short_term_gain if isinstance(debt_financed_short_term_gain, (str, int))
                 else str(debt_financed_short_term_gain))
    if debt < ZERO:
        raise ValueError("Short-term gain from debt-financed property can't be negative.")
    if operating:
        # "add it to the amount reported in Part IV, line 3" (i990pf 2025, line 8): the debt-financed
        # gain joins the net short-term figure, so a short-term loss offsets it (a reading).
        line8c = max(p4["3"] + debt, ZERO)
    else:
        if debt:
            raise ValueError("Only private operating foundations report short-term capital gains on Part I "
                             "line 8 (i990pf 2025); the debt-financed gain doesn't apply.")
        line8c = ZERO
    if p1["8"]["c"] != line8c:
        raise ValueError(f"Form 990-PF Part I line 8 column (c) ({p1['8']['c']}) must be {line8c}: Part IV line 3 "
                         "plus short-term gain from debt-financed property for an operating foundation, "
                         "else 0 (i990pf 2025, line 8).")
    p5 = part5(**inputs["part5"], line27b=p1["27b"], part1_line12b=p1["12"]["b"], reviewed=True)
    p15a = (part15a(**inputs["part15a"], part1_result=p1, reviewed=True) if "part15a" in inputs else None)
    out = {"part15a": p15a, "part1": p1, "part2": p2, "part3": p3, "part4": None if foreign else p4, "part5": p5,
           "item_i": p2["item_i"], "operating": operating, "foreign": foreign}
    if foreign == "d2" and not operating:
        return out
    p9 = part9(**inputs["part9"], reviewed=True)
    p11_in = dict(inputs["part11"])
    if "line1a" in p11_in:
        raise ValueError("Form 990-PF Part XI line 1a is Part I line 26 column (d); don't enter it.")
    p11 = part11(line1a=p1["26"]["d"], **p11_in, reviewed=True)
    out.update(part9=p9, part11=p11)
    if operating:
        out["part13"] = part13(**inputs["part13"], reviewed=True)
        return out
    p10_in = dict(inputs["part10"])
    if {"line1", "line2a"} & set(p10_in):
        raise ValueError("Form 990-PF Part X line 1 is Part IX line 6 and line 2a is Part V line 5; don't enter "
                         "them.")
    p10 = part10(line1=p9["6"], line2a=p5["5"], **p10_in, reviewed=True)
    p12_in = dict(inputs["part12"])
    if {"line1", "line4_qualifying"} & set(p12_in):
        raise ValueError("Form 990-PF Part XII line 1 is Part X line 7 and line 4 is Part XI line 4; don't "
                         "enter them.")
    out["part10"] = p10
    out["part12"] = part12(line1=p10["7"], line4_qualifying=p11["4"], **p12_in, reviewed=True)
    return out
