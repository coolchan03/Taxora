"""Form 1065-X (Rev. October 2025): the three-column amounts and the path through item Part I.

Sources (pinned, data/irs-2025-pdf-sha256.json): f1065x--2025.pdf and i1065x--2025.pdf. Column (c) is (a)
plus (b) and every change needs a Part V explanation. The imputed underpayment is figured in
taxora/imputed_underpayment.py. Not built: netting of adjustments, statements, Forms 8979/8980 and printing.
"""
from taxora.diagnostics import refuse
from taxora.niche_inputs import amount, require_reviewed

FORM = "Form 1065-X"
SOURCES = {"f1065x--2025.pdf": "0796e450b150b6dcbe77dab0f9b8a123a5ab9908cdd1eebb1147b273f68a607d", "i1065x--2025.pdf": "360c0280e77e2bce7d9ac18f7fde1fed301936dcd844fb9a72a3fbbd215febff"}


def adjustments(items, *, reviewed, explanations=None):
    """items: {line: (as originally reported, net change)}."""
    require_reviewed(FORM, "II", reviewed)
    explanations = dict(explanations or {})
    out = {}
    for line, pair in items.items():
        if not isinstance(pair, (tuple, list)) or len(pair) != 2:
            raise refuse(FORM, str(line), "Enter columns (a) and (b).", "Give both amounts.")
        a = amount(FORM, str(line), "column (a)", pair[0], signed=True)
        b = amount(FORM, str(line), "column (b)", pair[1], signed=True)
        if b and not str(explanations.get(line, "")).strip():
            raise refuse(FORM, "V", f"Line {line} changes with no explanation.", "Explain it in Part V.")
        out[str(line)] = {"a": a, "b": b, "c": a + b}
    if not out:
        raise refuse(FORM, "II", "No item was entered.", "Enter the items being changed.")
    return {"lines": out, "sources": dict(SOURCES)}


# Part II lines and the Schedule K (Form 1065) line each one takes: "Column (a). Enter the amounts from Form
# 1065, Schedule K, as originally filed or as previously adjusted" and "Column (c). Enter the correct amount"
# (2025 i1065x, Part II). The Part II captions follow the Schedule K captions line for line; line 3 is "Other net
# rental income (loss)" (Schedule K line 3c) and line 4 is "Guaranteed payments" (Schedule K line 4c).
PART2_FROM_K = {"1": "1", "2": "2", "3": "3c", "4": "4c", "5": "5", "6a": "6a", "6b": "6b", "6c": "6c", "7": "7",
                "8": "8", "9a": "9a", "9b": "9b", "9c": "9c", "10": "10", "11": "11", "12": "12", "13a": "13a",
                "13b": "13b", "13c": "13c", "13d": "13d", "13e": "13e", "14a": "14a", "14b": "14b", "14c": "14c",
                "15a": "15a", "15b": "15b", "15c": "15c", "15d": "15d", "15e": "15e", "15f": "15f", "17a": "17a",
                "17b": "17b", "17c": "17c", "17d": "17d", "17e": "17e", "17f": "17f", "18a": "18a", "18b": "18b",
                "18c": "18c", "19a": "19a", "19b": "19b", "20a": "20a", "20b": "20b", "20c": "20c", "21": "21"}


def from_schedules_k(original, corrected, *, reviewed, explanations=None):
    """Part II from two Schedule K (Form 1065) value sets: column (a) the original (or previously adjusted)
    amount, column (b) the net change for each line being changed, column (c) the correct amount.

    original, corrected: {Schedule K line: amount}, e.g. form1065_return's forms.schedule_k.values.
    """
    if type(original) is not dict or type(corrected) is not dict:
        raise refuse(FORM, "II", "Give the original and corrected Schedule K values.", "Pass both value sets.")
    items = {}
    for part2, k_line in PART2_FROM_K.items():
        a = amount(FORM, part2, "column (a)", original.get(k_line, "0"), signed=True)
        c = amount(FORM, part2, "column (c)", corrected.get(k_line, "0"), signed=True)
        if a != c:
            items[part2] = (a, c - a)
    if not items:
        raise refuse(FORM, "II", "The corrected Schedule K is the same as the original.",
                     "Change the Schedule K amounts being amended.")
    return adjustments(items, reviewed=reviewed, explanations=explanations)
