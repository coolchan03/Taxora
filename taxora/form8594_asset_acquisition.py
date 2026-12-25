"""Form 8594 (Rev. 11-2021), Asset Acquisition Statement Under Section 1060: Part II residual-method allocation and Part III supplement.

Sources (pinned): f8594 and i8594 (current posting, Rev. November 2021, the latest revision), data/irs-v1-sources-sha256.json.
Residual method per the instructions (Regs. 1.338-6/1.338-7 substituting consideration for ADSP/AGUB):
  1. reduce consideration by the Class I assets transferred (Class I is the actual amount);
  2. allocate what is left to Class II, then III, IV, V, VI in that order, each class limited to its aggregate fair market value
     (within a class, assets share in proportion to FMV; this module works at the class level);
  3. the remainder goes to Class VII (goodwill and going concern value), which has no FMV cap.
  Form row "Class VI and VII" = Class VI allocation + Class VII allocation. Line 4 total = line 3 total sales price.
  Part III: the redetermined allocation is the same residual computation on the new total consideration with the same FMVs;
  increase/(decrease) = redetermined - previously reported. A decrease reduces Class VII first, then VI, V, IV, III, II
  (the same result as recomputing, and never below zero).
Refused (ValueError): negative or non-numeric amounts; consideration below the Class I amount; an unreviewed input.
Entered, not computed: class FMVs, total consideration, which assets fall in which class, answers to lines 5 and 6, party details.
Not built: per-asset allocation within a class, the section 1.338-6 priority rules for assets that fit two classes.
"""
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
CLASSES = ("I", "II", "III", "IV", "V", "VI")


def _a(label, v):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0:
        raise refuse('Form 8594', 'n/a', f"Form 8594 {label} cannot be negative.", f"Form 8594 {label} cannot be negative.")
    return m


def _fmv(class_fmv):
    unknown = set(class_fmv) - set(CLASSES)
    if unknown:
        raise refuse('Form 8594', 'n/a', f"Form 8594 unknown asset classes: {sorted(unknown)}", f"Form 8594 unknown asset classes: {sorted(unknown)}")
    return {c: _a(f"Class {c} FMV", class_fmv.get(c, "0")) for c in CLASSES}


def residual_allocation(total_consideration, fmv):
    total = _a("line 3 total sales price", total_consideration)
    if total < fmv["I"]:
        raise refuse('Form 8594', 'n/a', "Form 8594: consideration is below the Class I amount.", "Form 8594: consideration is below the Class I amount.")
    alloc = {"I": fmv["I"]}
    remaining = total - fmv["I"]
    for c in ("II", "III", "IV", "V", "VI"):
        a = min(remaining, fmv[c])
        alloc[c] = a
        remaining -= a
    alloc["VII"] = remaining
    return alloc


def original_statement(*, total_consideration, class_fmv, class_vii_fmv="0", reviewed=False):
    if not reviewed:
        raise refuse('Form 8594', 'n/a', "Form 8594 input must be reviewed.", "Form 8594 input must be reviewed.")
    fmv = _fmv(class_fmv)
    alloc = residual_allocation(total_consideration, fmv)
    vii_fmv = _a("Class VII FMV", class_vii_fmv)
    rows = {c: {"fmv": fmv[c], "allocation": alloc[c]} for c in ("I", "II", "III", "IV", "V")}
    rows["VI_VII"] = {"fmv": fmv["VI"] + vii_fmv, "allocation": alloc["VI"] + alloc["VII"]}
    total_fmv = sum(r["fmv"] for r in rows.values())
    total_alloc = sum(r["allocation"] for r in rows.values())
    return {"rows": rows, "total_fmv": total_fmv, "total_allocation": total_alloc,
            "line3": _a("line 3", total_consideration), "class_vii_residual": alloc["VII"]}


def supplemental_statement(*, previous_allocation, new_total_consideration, class_fmv, reviewed=False):
    """previous_allocation: dict of row -> amount for I, II, III, IV, V, VI_VII as previously reported."""
    if not reviewed:
        raise refuse('Form 8594', 'n/a', "Form 8594 input must be reviewed.", "Form 8594 input must be reviewed.")
    keys = ("I", "II", "III", "IV", "V", "VI_VII")
    if set(previous_allocation) != set(keys):
        raise refuse('Form 8594', '8', "Form 8594 line 8 needs previous allocations for I, II, III, IV, V and VI_VII.", "Form 8594 line 8 needs previous allocations for I, II, III, IV, V and VI_VII.")
    prev = {k: _a(f"previous {k}", previous_allocation[k]) for k in keys}
    fmv = _fmv(class_fmv)
    alloc = residual_allocation(new_total_consideration, fmv)
    new = {c: alloc[c] for c in ("I", "II", "III", "IV", "V")}
    new["VI_VII"] = alloc["VI"] + alloc["VII"]
    rows = {k: {"previous": prev[k], "change": new[k] - prev[k], "redetermined": new[k]} for k in keys}
    return {"rows": rows, "total_previous": sum(prev.values()), "total_redetermined": sum(new.values()),
            "total_change": sum(new.values()) - sum(prev.values())}
