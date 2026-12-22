"""Form 5471 (Rev. December 2025): categories of filer, Schedule C income statement and Schedule F.

Sources (pinned, data/irs-2025-pdf-sha256.json): f5471--2025.pdf and i5471--2025.pdf (Categories of Filers,
subtypes 1a-1c and 5a-5c, and the unrelated constructive shareholder exception).

Ownership percentages (vote or value, whichever is greater, after section 958) and the CFC and section 965
status are reviewed answers. Not built: other filing exceptions, Schedules A, B, E, G, H, I, I-1, J, M, O, P,
Q and R, translation to dollars, and printing.
"""
from decimal import Decimal, InvalidOperation

from taxora.diagnostics import refuse
from taxora.niche_inputs import ZERO, lines, require_reviewed

FORM = "Form 5471"
SOURCES = {
    "f5471--2025.pdf": "2dabaa1a9643abad7c127fe5fc8ca7f2fbf285e952922a249266b2f79c82f118",
    "i5471--2025.pdf": "3680eca847f93eb6b52812db1397077e2fd6d96924edb4e61bcfd0cd8bd4ec3c",
}


def _pct(label, value):
    try:
        v = Decimal(str(value))
    except InvalidOperation:
        v = None
    if v is None or not 0 <= v <= 100:
        raise refuse(FORM, "B", f"{label} must be a percentage from 0 to 100.", f"Enter {label}.")
    return v


def _subtype(number, held, foreign_controlled, owns_directly_958a, related):
    if held < 10:
        return None
    if not foreign_controlled:
        return f"{number}a"
    if owns_directly_958a:
        return f"{number}a" if related else f"{number}b"
    return f"{number}c" if related else None


def categories(*, held_after, held_before, acquired_alone, control_percent, officer_or_director,
               us_person_reportable_acquisition, section_953c_or_became_us_person, sfc_last_day, cfc_last_day,
               foreign_controlled, owns_958a_stock, related, reviewed):
    """held_after/held_before: the filer's stock percentage; acquired_alone: the percentage just acquired."""
    require_reviewed(FORM, "B", reviewed)
    after, before = _pct("stock held after", held_after), _pct("stock held before", held_before)
    acquired, control = _pct("stock acquired", acquired_alone), _pct("control", control_percent)
    found = []
    if sfc_last_day:
        found.append(_subtype(1, after, foreign_controlled, owns_958a_stock, related))
    if officer_or_director and us_person_reportable_acquisition:
        found.append("2")
    three = ((before < 10 <= after and acquired > 0) or acquired >= 10 or before >= 10 > after
             or (bool(section_953c_or_became_us_person) and after >= 10))
    if three:
        found.append("3")
    if control > 50:
        found.append("4")
    if cfc_last_day:
        found.append(_subtype(5, after, foreign_controlled, owns_958a_stock, related))
    found = [c for c in found if c]
    return {"categories": found, "must_file": bool(found), "sources": dict(SOURCES)}


C_INCOME = ("4", "5", "6a", "6b", "7", "8a", "8b", "9")
C_DEDUCTIONS = ("11", "12a", "12b", "13", "14", "15", "16", "17")
C_ENTRY = ("1a", "1b", "2") + C_INCOME + C_DEDUCTIONS + ("20", "21a", "21b", "23a", "23b", "23c")


def schedule_c(entries, *, reviewed):
    """One currency column; run it once for functional currency and once for U.S. dollars."""
    require_reviewed(FORM, "C-1a", reviewed)
    v = lines(FORM, entries, C_ENTRY, signed=("7", "8a", "8b", "9", "20", "21a", "21b", "23a", "23b", "23c"))
    out = dict(v)
    out["1c"] = v["1a"] - v["1b"]
    out["3"] = out["1c"] - v["2"]
    out["10"] = out["3"] + sum((v[k] for k in C_INCOME), ZERO)
    out["18"] = sum((v[k] for k in C_DEDUCTIONS), ZERO)
    out["19"] = out["10"] - out["18"]
    out["22"] = out["19"] + v["20"] - v["21a"] - v["21b"]
    out["24"] = v["23a"] + v["23b"] - v["23c"]
    return {"lines": out, "sources": dict(SOURCES)}


F_ASSETS = ("1", "2a", "2b", "3", "4", "5", "6", "7", "8", "9a", "9b", "10a", "10b", "11", "12a", "12b",
            "12c", "12d", "13")
F_CONTRA = ("2b", "9b", "10b", "12d")
F_EQUITY = ("15", "16", "17", "18", "19", "20a", "20b", "21", "22", "23")


def schedule_f(entries, *, reviewed):
    """One balance sheet date. Contra lines (2b, 9b, 10b, 12d, 23) are entered as positive amounts."""
    require_reviewed(FORM, "F-1", reviewed)
    v = lines(FORM, entries, F_ASSETS + F_EQUITY, signed=("21", "22"))
    out = dict(v)
    out["14"] = sum((-v[k] if k in F_CONTRA else v[k] for k in F_ASSETS), ZERO)
    out["24"] = sum((-v[k] if k == "23" else v[k] for k in F_EQUITY), ZERO)
    if out["14"] != out["24"]:
        raise refuse(FORM, "F-24", f"Total assets {out['14']} do not equal line 24 {out['24']}.",
                     "Correct the balance sheet.")
    return {"lines": out, "sources": dict(SOURCES)}
