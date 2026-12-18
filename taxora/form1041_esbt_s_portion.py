"""Form 1041 (2025) ESBT Tax Worksheet, Schedule G Part I line 4: tax on the S portion of an
electing small business trust (ordinary income only).

Sources (pinned, official IRS 2025 text; verified against data/irs-2025-pdf-sha256.json):
  i1041--2025.pdf (SHA-256 in the manifest): "Electing Small Business Trusts (ESBTs)", "ESBT (S
    Portion Only)" (S-portion tax is 37% of taxable income, no exemption, no income distribution
    deduction, no rate schedule, except the maximum tax on qualified dividends and capital gains),
    "Line 4--Tax on the ESBT Portion of the Trust" and the "ESBT Tax Worksheet--Schedule G, Part I,
    Line 4" (lines 1-17).
  f1041--2025.pdf Schedule G Part I line 4.

Computed here (lines 1-17 of the worksheet, ordinary income only):
  5 = 1 + 2a + 3 + 4; 12 = 6 + 7 + 8 + 9 + 10 + 11; 13 = 5 - 12;
  14a = 37% x max(line 13, 0); 14c = 14a + 14b; 15e = 15a..15d;
  17 = 14c - 15e + 16 (the amount for Schedule G line 4).

Refused (ValueError), never estimated:
  - line 2b (qualified dividends) or line 3 (capital gain) nonzero: the maximum tax on
    qualified dividends and capital gains for the S portion is not built;
  - any entry missing (14b, 15a-15d and 16 must be entered, even as 0.00);
  - line 2b larger than line 2a; a negative line 6-11, 14b, 15a-15d or 16 entry;
  - line 15e (credits) larger than line 14c: the credit limit belongs to Form 1116 / 3800 and
    is not reconstructed here;
  - no reviewed flag. The line 10 charitable amount must already be limited under the
    Pub. 526 30%/20% rules (the limits are not computed here); line 14b must come from the
    S-portion Schedule I, which is not built.
A negative line 13 gives a zero tax (no loss is carried to the non-S portion).
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money

CENT = Decimal("0.01")
ZERO = Decimal("0.00")
S_PORTION_RATE = Decimal("0.37")  # i1041 2025, "ESBT (S Portion Only)"

SIGNED = ("1", "3", "4")  # may be negative: ordinary income, capital gain, other income
NON_NEGATIVE = ("2a", "2b", "6", "7", "8", "9", "10", "11", "14b", "15a", "15b", "15c", "15d", "16")
REQUIRED = ("1", "2a", "2b", "3", "4", "6", "7", "8", "9", "10", "11", "14b",
            "15a", "15b", "15c", "15d", "16")


def _amt(label, value, *, signed=False):
    if value is None:
        raise ValueError(f"Missing ESBT Tax Worksheet entry: {label}.")
    amount = money(value if isinstance(value, str) else str(value))
    if not signed and amount < 0:
        raise ValueError(f"ESBT Tax Worksheet {label} can't be negative.")
    return amount


def s_portion_tax(*, entries, reviewed):
    """Return ESBT Tax Worksheet lines 1-17 for the S portion of an ESBT.

    entries: a dict keyed by worksheet line (strings "1", "2a", ... "16"). Every line in
    REQUIRED must be present; an absent line is refused, not taken as zero.
    reviewed: must be True; the reviewer confirms line 10 is already limited and line 14b
    is the S-portion AMT from Schedule I.
    """
    if reviewed is not True:
        raise ValueError("The ESBT Tax Worksheet requires an explicitly reviewed input set.")
    extra = set(entries) - set(REQUIRED)
    if extra:
        raise ValueError(f"Unknown ESBT Tax Worksheet lines: {sorted(extra)}.")
    missing = [k for k in REQUIRED if entries.get(k) is None]
    if missing:
        raise ValueError(f"Missing ESBT Tax Worksheet entries: {missing}.")

    v = {}
    for k in REQUIRED:
        v[k] = _amt(f"line {k}", entries[k], signed=k in SIGNED)
    for k in NON_NEGATIVE:
        if v[k] < 0:
            raise ValueError(f"ESBT Tax Worksheet line {k} can't be negative.")

    if v["2b"] > v["2a"]:
        raise ValueError("ESBT Tax Worksheet line 2b (qualified dividends) can't exceed line 2a.")
    if v["2b"] != 0:
        raise ValueError("ESBT S-portion qualified dividends (line 2b) need the maximum-tax "
                         "computation; not built, refused.")
    if v["3"] != 0:
        raise ValueError("ESBT S-portion capital gain (line 3) needs the maximum-tax "
                         "computation and Schedule D; not built, refused.")

    l5 = v["1"] + v["2a"] + v["3"] + v["4"]
    l12 = v["6"] + v["7"] + v["8"] + v["9"] + v["10"] + v["11"]
    l13 = l5 - l12
    l14a = (S_PORTION_RATE * max(l13, ZERO)).quantize(CENT, rounding=ROUND_HALF_UP)
    l14c = l14a + v["14b"]
    l15e = v["15a"] + v["15b"] + v["15c"] + v["15d"]
    if l15e > l14c:
        raise ValueError("ESBT S-portion credits (line 15e) are larger than line 14c; the credit "
                         "limit belongs to Form 1116 / Form 3800 and is refused here.")
    l17 = l14c - l15e + v["16"]
    return {"5": l5, "12": l12, "13": l13, "14a": l14a, "14b": v["14b"], "14c": l14c,
            "15e": l15e, "16": v["16"], "17": l17}
