"""Form 8582-CR (Rev. December 2024, used for 2025): passive activity credit limitation, lines 1-37.

Sources (pinned): f8582cr.pdf (data/irs-v1-sources-sha256.json) and i8582cr--2025.pdf
(data/irs-2025-pdf-sha256.json): lines 6, 15, 27 and 35 are differences between two tax figures; married
filing separately apart all year halves the line 9, 12, 21, 24 and 35 amounts; lived together skips Parts
II to IV.

The caller supplies tax_of(taxable_income), the same method used for the return. Not built: Worksheets 1-9
(the per-activity allocation), publicly traded partnerships, estates and trusts, Part VI and printing.
"""
from taxora.diagnostics import refuse
from taxora.niche_inputs import ZERO, amount, lines, require_reviewed

FORM = "Form 8582-CR"
SOURCES = {
    "f8582cr.pdf": "1aee00af8e65a87974fec5f5c7b4e35be22cdb522fcc993014791196a82bccc1",
    "i8582cr--2025.pdf": "5bd415f89eab6b370f8e42f549641413cf5c060b2fedd7d542bdec04acf25bd5",
}
ENTRY = ("1a", "1b", "2a", "2b", "3a", "3b", "4a", "4b")


def limit(credits, *, filing_status, taxable_income, net_passive_income, magi, form8582_line9, tax_of,
          reviewed, lived_with_spouse=False):
    require_reviewed(FORM, "1a", reviewed)
    if filing_status not in ("single", "mfj", "mfs", "hoh", "qss"):
        raise refuse(FORM, "9", "Filing status is not one of the five.", "Use single, mfj, mfs, hoh or qss.")
    v = lines(FORM, credits, ENTRY)
    ti = amount(FORM, "6", "taxable income", taxable_income)
    passive = amount(FORM, "6", "net passive income", net_passive_income)
    if passive > ti:
        raise refuse(FORM, "6", "Net passive income exceeds taxable income.", "Check both amounts.")
    mag = max(amount(FORM, "10", "modified AGI", magi, signed=True), ZERO)
    used = amount(FORM, "13", "Form 8582 line 9", form8582_line9)

    def attributable(portion):
        return max(tax_of(ti) - tax_of(max(ti - portion, ZERO)), ZERO)

    for group in "1234":
        v[f"{group}c"] = v[f"{group}a"] + v[f"{group}b"]
    v["5"] = v["1c"] + v["2c"] + v["3c"] + v["4c"]
    v["6"] = attributable(passive)
    v["7"] = max(v["5"] - v["6"], ZERO)
    together = filing_status == "mfs" and lived_with_spouse
    half = 2 if filing_status == "mfs" else 1
    cap = ZERO + 25000 // half
    for line in ("16", "30", "36"):
        v[line] = ZERO
    if not together and v["1c"]:
        v["8"] = min(v["1c"], v["7"])
        v["9"], v["10"], v["13"] = ZERO + 150000 // half, mag, used
        v["12"] = min(max(v["9"] - mag, ZERO) / 2, cap)
        v["14"] = max(v["12"] - used, ZERO)
        v["15"] = attributable(v["14"])
        v["16"] = min(v["8"], v["15"])
    if not together and v["2c"]:
        v["19"] = max(v["7"] - v["16"], ZERO)
        if v["19"]:
            v["20"] = min(v["2c"], v["19"])
            v["21"] = ZERO + 250000 // half
            v["24"] = min(max(v["21"] - mag, ZERO) / 2, cap)
            v["26"] = max(v["24"] - used, ZERO)
            v["27"] = attributable(v["26"])
            v["29"] = max(v["27"] - v["16"], ZERO)
            v["30"] = min(v["20"], v["29"])
    if not together and v["3c"]:
        v["31"] = v["19"] if v["2c"] else max(v["7"] - v["16"], ZERO)
        v["33"] = max(v["31"] - v["30"], ZERO)
        if v["33"]:
            v["34"] = min(v["3c"], v["33"])
            v["35"] = max(attributable(max(cap - used, ZERO)) - v["16"] - v["30"], ZERO)
            v["36"] = min(v["34"], v["35"])
    v["37"] = v["5"] if not v["7"] else v["6"] + v["16"] + v["30"] + v["36"]
    return {"lines": v, "unallowed": v["5"] - v["37"], "sources": dict(SOURCES)}
