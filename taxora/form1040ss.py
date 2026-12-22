"""Form 1040-SS (2025): total tax, payments and the Puerto Rico additional child tax credit (Part II).

Sources (pinned, data/irs-2025-pdf-sha256.json): f1040ss--2025.pdf (Part I lines 3-16, Part II lines 1-19)
and i1040ss--2025.pdf. Schedule SE, Schedule H, Forms 4137, 8919 and 8959 are figured elsewhere; their
results are entered. Not built: the form print, the refund split and Schedule SE's optional methods.
"""
from decimal import Decimal, ROUND_CEILING, ROUND_HALF_UP

from taxora.diagnostics import refuse
from taxora.niche_inputs import ZERO, lines, require_reviewed

FORM = "Form 1040-SS"
SOURCES = {
    "f1040ss--2025.pdf": "4b8383bd330ef96cd51f216621af2635e0313a37719d3109d9e1dcada9c408f6",
    "i1040ss--2025.pdf": "dd18702d57c62ee350daa7b4106298afaf0401f30ecacbd72c023142bb2a8835",
}
PER_CHILD_ACTC, PER_CHILD_CTC, PER_OTHER = Decimal(1700), Decimal(2200), Decimal(500)
STATUSES = ("single", "mfj", "mfs", "hoh", "qss")
ENTRY = ("3", "4", "5", "6a", "6b", "6c", "6d", "8", "9", "11a", "11b")
ACTC_ENTRY = ("3", "8", "12b", "13a", "13e", "15")  # Part II entry lines (line 8 is a count)


def _count(line, value):
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise refuse(FORM, line, f"Line {line} needs a whole number of people.", "Count them.")
    return value


def _actc(v, status, children, others, magi, part2, puerto_rico):
    if puerto_rico is not True:
        raise refuse(FORM, "II-1", "Only bona fide residents of Puerto Rico can claim this credit here.",
                     "Remove the children, or confirm Puerto Rico residence.")
    p = lines(FORM, part2, ("12b", "13a", "13e", "15"))
    out = {"2": children * PER_CHILD_ACTC, "3": magi, "4": Decimal(400000 if status == "mfj" else 200000)}
    if magi <= out["4"]:
        out["11"] = out["2"]
    else:
        out["5"] = ((magi - out["4"]) / 1000).to_integral_value(ROUND_CEILING) * 1000
        out["6"] = (out["5"] * Decimal("0.05")).quantize(ZERO, ROUND_HALF_UP)
        out["7"] = children * PER_CHILD_CTC
        out["8"] = others * PER_OTHER
        out["9"] = out["7"] + out["8"]
        out["10"] = max(out["9"] - out["6"], ZERO)
        out["11"] = min(out["2"], out["10"])
    out["12a"] = (v["3"] / 2).quantize(ZERO, ROUND_HALF_UP)
    out["12b"] = p["12b"]
    out["12c"] = out["12a"] + p["12b"]
    out.update({"13a": p["13a"], "13b": v["6a"], "13c": v["6c"], "13d": v["6b"] + v["6d"], "13e": p["13e"]})
    out["13f"] = sum((out[k] for k in ("13a", "13b", "13c", "13d", "13e")), ZERO)
    out["14"] = out["12c"] + out["13f"]
    out["15"] = p["15"]
    out["16"] = max(out["14"] - p["15"], ZERO)
    out["17"] = v["11b"]
    out["18"] = max(out["16"] - out["17"], ZERO)
    out["19"] = min(out["11"], out["18"])
    return out


def prepare(*, filing_status, entries, reviewed, qualifying_children=0, other_dependents=0,
            modified_agi="0", part2_entries=None, puerto_rico_resident=False):
    require_reviewed(FORM, "1", reviewed)
    if filing_status not in STATUSES:
        raise refuse(FORM, "1", "Filing status is not one of the five.", "Use single, mfj, mfs, hoh or qss.")
    v = lines(FORM, entries, ENTRY)
    children, others = _count("II-2", qualifying_children), _count("II-8", other_dependents)
    magi = lines(FORM, {"II-3": modified_agi}, ("II-3",), signed=("II-3",))["II-3"]
    part2 = _actc(v, filing_status, children, others, magi, part2_entries, puerto_rico_resident) if children else {}
    out = dict(v)
    out["6e"] = v["6a"] + v["6b"] + v["6c"] + v["6d"]
    out["7"] = v["3"] + v["4"] + v["5"] + out["6e"]
    out["10"] = part2.get("19", ZERO)
    out["12"] = v["8"] + v["9"] + out["10"] + v["11a"] + v["11b"]
    out["13"] = max(out["12"] - out["7"], ZERO)
    out["16"] = max(out["7"] - out["12"], ZERO)
    return {"lines": out, "part2": part2, "sources": dict(SOURCES)}
