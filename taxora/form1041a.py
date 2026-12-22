"""Form 1041-A (Rev. September 2018) totals and the 2025 Form 1041-V payment voucher.

Sources (pinned): f1041a.pdf (data/irs-niche-2025-pdf-sha256.json) lines 1-46; f1041v--2025.pdf
(data/irs-2025-pdf-sha256.json). Not built: charitable payee itemization and printing.
"""
from taxora.diagnostics import refuse
from taxora.niche_inputs import ZERO, amount, lines, require_reviewed

FORM, VOUCHER = "Form 1041-A", "Form 1041-V"
SOURCES = {"f1041a.pdf": "d9d4ca8eb3e092439fb792e32586e2c2df814e7a4f8fadcb312a8ce57f67da96", "f1041v--2025.pdf": "f3a5625d64a0f63b9fa2e8970779915a4826e8232a118de00e548035a15d6de4"}

INCOME = tuple(str(n) for n in range(1, 9))
DEDUCTIONS = tuple(str(n) for n in range(10, 16))
DISTRIBUTED = ("17a", "17b", "17c", "17d", "17e")
PRINCIPAL = ("23a", "23b", "23c", "23d", "23e")
ASSETS = ("25", "26", "27a", "27b", "28a", "28b", "29", "30", "31", "32", "33", "34a", "34b", "35", "36a",
          "36b", "37")
CONTRA = ("27b", "28b", "34b", "36b")


def information_return(entries, *, reviewed, total_income=None):
    """total_income replaces lines 1-8 when it is $25,000 or less."""
    require_reviewed(FORM, "9", reviewed)
    v = lines(FORM, entries, INCOME + DEDUCTIONS + ("16",) + DISTRIBUTED + ("20", "22") + PRINCIPAL,
              signed=INCOME)
    if total_income is None:
        v["9"] = sum((v[k] for k in INCOME), ZERO)
    else:
        v["9"] = amount(FORM, "9", "total income", total_income, signed=True)
        if v["9"] > 25000 or any(v[k] for k in INCOME):
            raise refuse(FORM, "9", "Direct entry of line 9 is for totals of $25,000 or less with no lines 1-8.",
                         "Enter lines 1-8 instead.")
    v["18"] = sum((v[k] for k in DISTRIBUTED), ZERO)
    if v["18"] > v["16"]:
        raise refuse(FORM, "19", "Distributions exceed the accumulated set-aside income.", "Check lines 16-17.")
    v["19"] = v["16"] - v["18"]
    v["21"] = v["19"] + v["20"]
    v["24"] = sum((v[k] for k in PRINCIPAL), ZERO)
    return {"lines": v, "sources": dict(SOURCES)}


def balance_sheet(entries, *, reviewed):
    require_reviewed(FORM, "38", reviewed)
    v = lines(FORM, entries, ASSETS + ("39", "40", "41", "43", "44"), signed=("43", "44"))
    v["38"] = sum((-v[k] if k in CONTRA else v[k] for k in ASSETS), ZERO)
    v["42"] = v["39"] + v["40"] + v["41"]
    v["45"] = v["43"] + v["44"]
    v["46"] = v["42"] + v["45"]
    if v["38"] != v["46"]:
        raise refuse(FORM, "46", f"Total assets {v['38']} do not equal line 46 {v['46']}.", "Correct the sheet.")
    return {"lines": v, "sources": dict(SOURCES)}


def voucher(*, ein, estate_or_trust_name, fiduciary, address, payment, reviewed):
    require_reviewed(VOUCHER, "1", reviewed)
    for line, value in (("1", ein), ("3", estate_or_trust_name), ("4", fiduciary), ("5", address)):
        if not str(value).strip():
            raise refuse(VOUCHER, line, f"Line {line} is empty.", "Enter it.")
    paid = amount(VOUCHER, "2", "payment", payment)
    if not ZERO < paid < 100000000:
        raise refuse(VOUCHER, "2", "A check is above zero and below $100 million.", "Split or remove the check.")
    return {"1": ein, "2": paid, "3": estate_or_trust_name, "4": fiduciary, "5": address,
            "sources": dict(SOURCES)}
