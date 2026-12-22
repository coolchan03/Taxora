"""Form 5884-C (Rev. March 2021): work opportunity credit for tax-exempt organizations hiring veterans.

Source (pinned, data/irs-niche-2025-pdf-sha256.json): f5884c.pdf (lines 4a-12). Veteran certification and
the qualified first-year wage amounts are reviewed entries. Not built: printing.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.diagnostics import refuse
from taxora.niche_inputs import ZERO, lines, require_reviewed

FORM = "Form 5884-C"
SOURCES = {"f5884c.pdf": "39dd4d639f56d61ab8b54830dadb80215884704510d1d635c8b06fdd19763224"}


def _times(value, rate):
    return (value * Decimal(rate)).quantize(ZERO, ROUND_HALF_UP)


def credit(entries, *, qualified_organization, reviewed):
    require_reviewed(FORM, "1", reviewed)
    if qualified_organization is not True:
        raise refuse(FORM, "1", "Only a section 501(c) organization exempt under 501(a) can claim this.",
                     "Do not file the form.")
    v = lines(FORM, entries, ("4a", "5a", "7", "9"))
    v["4b"], v["5b"] = _times(v["4a"], "0.26"), _times(v["5a"], "0.1625")
    v["6"] = v["4b"] + v["5b"]
    if v["7"] > v["6"]:
        v["12"] = v["7"] - v["6"]
    else:
        v["8"] = v["6"] - v["7"]
        v["10"] = _times(v["9"], "0.062")
        v["11"] = min(v["8"], v["10"])
    return {"lines": v, "sources": dict(SOURCES)}
