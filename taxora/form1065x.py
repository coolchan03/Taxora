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
