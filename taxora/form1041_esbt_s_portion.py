"""Form 1041 (2025) ESBT Tax Worksheet, Schedule G Part I line 4: tax on the S portion of an
electing small business trust (ordinary income only).

Sources (pinned, official IRS 2025 text; verified against data/irs-2025-pdf-sha256.json):
  i1041--2025.pdf (SHA-256 in the manifest): "Electing Small Business Trusts (ESBTs)", "ESBT (S
    Portion Only)" (S-portion tax is 37% of taxable income, no exemption, no income distribution
    deduction, no rate schedule, except the maximum tax on qualified dividends and capital gains),
    "Line 4--Tax on the ESBT Portion of the Trust" and the "ESBT Tax Worksheet--Schedule G, Part I,
    Line 4" (lines 1-17).
  f1041--2025.pdf Schedule G Part I line 4.

Computed here (lines 1-17 of the worksheet):
  5 = 1 + 2a + 3 + 4; 12 = 6 + 7 + 8 + 9 + 10 + 11; 13 = 5 - 12;
  14a = 37% x max(line 13, 0) when line 2b is zero;
  14a = the Qualified Dividends Tax Worksheet line 23 when line 2b is nonzero (line 3 zero),
    with its 2025 $3,250 / $15,900 bands and 0/15/20% rates on the qualified dividends, and
    37% in place of the rate schedule for lines 20 and 22 (the S portion has no rate schedule;
    i1041 2025 "ESBT (S Portion Only)": 37% except in figuring the maximum tax on qualified
    dividends and capital gains). Hand-checked in tests/test_form1041_esbt_s_portion.py;
  14c = 14a + 14b; 15e = 15a..15d;
  17 = 14c - 15e + 16 (the amount for Schedule G line 4).

Refused (ValueError), never estimated:
  - line 3 (capital gain) nonzero: the maximum tax on capital gains needs Schedule D (Form 1041)
    Part V / Schedule D Tax Worksheet for the S portion and is not built;
  - any entry missing (14b, 15a-15d and 16 must be entered, even as 0.00);
  - line 2b larger than line 2a; a negative line 6-11, 14b, 15a-15d or 16 entry;
  - line 15e (credits) larger than line 14c: the credit limit belongs to Form 1116 / 3800 and
    is not reconstructed here;
  - no reviewed flag. The line 10 charitable amount must already be limited under the
    Pub. 526 30%/20% rules (the limits are not computed here).

Line 14b (S-portion AMT, "Attach Schedule I (Form 1041)") comes either from entries["14b"]
(reviewed by the preparer) or, with s_portion_tax_with_schedule_i, from the S-portion Schedule I
built in s_portion_schedule_i (i1041si 2025 "ESBTs": Part II not completed, line 27 to line 49,
26%/28% on line 50, line 53 = ESBT line 14a less line 15a, line 54 to ESBT line 14b). The
S-portion Schedule I refuses qualified dividends, capital gain, line 6, 22 and 199A inputs, an
AMT foreign tax credit and an estate tax deduction (Part IV and the other lines are not built).
A negative line 13 gives a zero tax (no loss is carried to the non-S portion).
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.form1041_schedule_i import part_i, schedule_i
from taxora.money import money
from .diagnostics import refuse

CENT = Decimal("0.01")
ZERO = Decimal("0.00")
S_PORTION_RATE = Decimal("0.37")  # i1041 2025, "ESBT (S Portion Only)"

SIGNED = ("1", "3", "4")  # may be negative: ordinary income, capital gain, other income
NON_NEGATIVE = ("2a", "2b", "6", "7", "8", "9", "10", "11", "14b", "15a", "15b", "15c", "15d", "16")
REQUIRED = ("1", "2a", "2b", "3", "4", "6", "7", "8", "9", "10", "11", "14b",
            "15a", "15b", "15c", "15d", "16")


def _amt(label, value, *, signed=False):
    if value is None:
        raise refuse('Form 1041', 'n/a', f"Missing ESBT Tax Worksheet entry: {label}.", f"Missing ESBT Tax Worksheet entry: {label}.")
    amount = money(value if isinstance(value, str) else str(value))
    if not signed and amount < 0:
        raise refuse('Form 1041', 'n/a', f"ESBT Tax Worksheet {label} can't be negative.", f"ESBT Tax Worksheet {label} can't be negative.")
    return amount


def _cents(amount):
    return amount.quantize(CENT, rounding=ROUND_HALF_UP)


def _tax_at_37(amount):
    return _cents(S_PORTION_RATE * amount)


def _qualified_dividends_tax(*, taxable, qualified):
    """Qualified Dividends Tax Worksheet, Schedule G Part I line 1a (i1041 2025), for the S
    portion with line 3 (capital gain) zero and no investment interest (Form 4952 line 4g is
    not an S-portion input, so line 3 of that worksheet is zero). Lines 20 and 22 use 37% of the
    S-portion amounts instead of the rate schedule. Returns worksheet line 23."""
    l1 = taxable
    l4 = qualified
    l5 = max(l1 - l4, ZERO)
    l6 = min(l1, Decimal("3250"))
    l7 = min(l5, l6)
    l8 = max(l6 - l7, ZERO)
    l9 = min(l1, l4)
    l10 = l4 - l8
    l11 = min(l1, Decimal("15900"))
    l12 = l5 + l8
    l13 = max(l11 - l12, ZERO)
    l14 = min(l10, l13)
    l15 = _cents(Decimal("0.15") * l14)
    l16 = l9
    l17 = l8 + l14
    l18 = max(l16 - l17, ZERO)
    l19 = _cents(Decimal("0.20") * l18)
    l20 = _tax_at_37(l5)
    l21 = l15 + l19 + l20
    l22 = _tax_at_37(l1)
    return min(l21, l22)


S_PORTION_SCHEDULE_I_LINES = ("2", "3", "4", "5", "7", "8", "9", "10", "11", "12", "13", "14",
                              "15", "16", "17", "18", "19", "20", "21")
REQUIRED_WITH_SCHEDULE_I = tuple(k for k in REQUIRED if k != "14b")


def _parse(entries, *, reviewed, required):
    if reviewed is not True:
        raise refuse('Form 1041', 'n/a', "The ESBT Tax Worksheet requires an explicitly reviewed input set.", "The ESBT Tax Worksheet requires an explicitly reviewed input set.")
    extra = set(entries) - set(REQUIRED)
    if extra:
        raise refuse('Form 1041', 'n/a', f"Unknown ESBT Tax Worksheet lines: {sorted(extra)}.", f"Unknown ESBT Tax Worksheet lines: {sorted(extra)}.")
    missing = [k for k in required if entries.get(k) is None]
    if missing:
        raise refuse('Form 1041', 'n/a', f"Missing ESBT Tax Worksheet entries: {missing}.", f"Missing ESBT Tax Worksheet entries: {missing}.")

    v = {}
    for k in required:
        v[k] = _amt(f"line {k}", entries[k], signed=k in SIGNED)
    for k in NON_NEGATIVE:
        if k in v and v[k] < 0:
            raise refuse('Form 1041', 'see message', f"ESBT Tax Worksheet line {k} can't be negative.", f"ESBT Tax Worksheet line {k} can't be negative.")

    if v["2b"] > v["2a"]:
        raise refuse('Form 1041', '2b', "ESBT Tax Worksheet line 2b (qualified dividends) can't exceed line 2a.", "ESBT Tax Worksheet line 2b (qualified dividends) can't exceed line 2a.")
    if v["3"] != 0:
        raise refuse('Form 1041', '3', "ESBT S-portion capital gain (line 3) needs the maximum-tax "
                         "computation and Schedule D; not built, refused.", "ESBT S-portion capital gain (line 3) needs the maximum-tax "
                         "computation and Schedule D; not built, refused.")
    return v


def _ordinary_tax(v):
    """Lines 5, 12, 13 and 14a from the parsed entries."""
    l5 = v["1"] + v["2a"] + v["3"] + v["4"]
    l12 = v["6"] + v["7"] + v["8"] + v["9"] + v["10"] + v["11"]
    l13 = l5 - l12
    if v["2b"] != 0:
        l14a = _qualified_dividends_tax(taxable=max(l13, ZERO), qualified=v["2b"])
    else:
        l14a = _tax_at_37(max(l13, ZERO))
    return l5, l12, l13, l14a


def _finish(v, *, l5, l12, l13, l14a, l14b):
    l14c = l14a + l14b
    l15e = v["15a"] + v["15b"] + v["15c"] + v["15d"]
    if l15e > l14c:
        raise refuse('Form 1041', '15e', "ESBT S-portion credits (line 15e) are larger than line 14c; the credit "
                         "limit belongs to Form 1116 / Form 3800 and is refused here.", "ESBT S-portion credits (line 15e) are larger than line 14c; the credit "
                         "limit belongs to Form 1116 / Form 3800 and is refused here.")
    l17 = l14c - l15e + v["16"]
    return {"5": l5, "12": l12, "13": l13, "14a": l14a, "14b": l14b, "14c": l14c,
            "15e": l15e, "16": v["16"], "17": l17}


def s_portion_schedule_i(*, line13, line14a, line15a="0.00", line2b="0.00", line3="0.00",
                         adjustments=None, reviewed):
    """S-portion Schedule I (Form 1041) 2025; returns line 54 for ESBT Tax Worksheet line 14b.

    line13: ESBT Tax Worksheet line 13 (Schedule I line 1 for an ESBT). line14a: worksheet
    line 14a (Schedule I line 53 minus the line 15a credit). adjustments: Schedule I lines 2-5,
    7-21 entered by the preparer (line 21 excludes the S-portion section 199A deduction, which is
    already in line 13). Refused: qualified dividends (line2b), capital gain (line3) and any
    line 6, line 22, FTC (line 51) or estate tax deduction input.
    """
    if reviewed is not True:
        raise refuse('Form 1041', 'n/a', "The S-portion Schedule I requires an explicitly reviewed input set.", "The S-portion Schedule I requires an explicitly reviewed input set.")
    if _amt("line 2b (qualified dividends)", line2b) != 0:
        raise refuse('Form 1041', 'n/a', "S-portion Schedule I with qualified dividends needs Part IV; refused.", "S-portion Schedule I with qualified dividends needs Part IV; refused.")
    if _amt("line 3 (capital gain)", line3) != 0:
        raise refuse('Form 1041', 'n/a', "S-portion Schedule I with capital gain needs Part IV; refused.", "S-portion Schedule I with capital gain needs Part IV; refused.")
    adj = dict(adjustments or {})
    bad = set(adj) - set(S_PORTION_SCHEDULE_I_LINES)
    if bad:
        raise refuse('Form 1041', 'n/a', f"Unknown or refused S-portion Schedule I lines: {sorted(bad)}.", f"Unknown or refused S-portion Schedule I lines: {sorted(bad)}.")
    p1 = part_i(line1=_amt("line 13 (ESBT Tax Worksheet)", line13, signed=True),
                adjustments={k: v for k, v in adj.items()})
    # i1041si 2025 line 53: ESBT line 14a minus the line 15a credit; the helper's
    # schedule_g_1a / schedule_g_2a parameters carry those two amounts.
    r = schedule_i(part_i_result=p1, schedule_g_1a=_amt("ESBT line 14a", line14a),
                   schedule_g_2a=_amt("ESBT line 15a", line15a), esbt=True)
    return r


def s_portion_tax(*, entries, reviewed):
    """Return ESBT Tax Worksheet lines 1-17 for the S portion of an ESBT.

    entries: a dict keyed by worksheet line (strings "1", "2a", ... "16"). Every line in
    REQUIRED must be present; an absent line is refused, not taken as zero.
    reviewed: must be True; the reviewer confirms line 10 is already limited and line 14b
    is the S-portion AMT from Schedule I (use s_portion_tax_with_schedule_i to build it).
    """
    v = _parse(entries, reviewed=reviewed, required=REQUIRED)
    l5, l12, l13, l14a = _ordinary_tax(v)
    return _finish(v, l5=l5, l12=l12, l13=l13, l14a=l14a, l14b=v["14b"])


def s_portion_tax_with_schedule_i(*, entries, schedule_i, reviewed):
    """ESBT Tax Worksheet lines 1-17 with line 14b computed from the S-portion Schedule I.

    entries: as s_portion_tax but without "14b". schedule_i: keyword arguments for
    s_portion_schedule_i (line2b/line3 are taken from entries when not given there).
    """
    if "14b" in entries:
        raise refuse('Form 1041', '14b', "ESBT line 14b comes from the S-portion Schedule I; do not enter it.", "ESBT line 14b comes from the S-portion Schedule I; do not enter it.")
    v = _parse(entries, reviewed=reviewed, required=REQUIRED_WITH_SCHEDULE_I)
    l5, l12, l13, l14a = _ordinary_tax(v)
    sched = dict(schedule_i)
    sched.setdefault("line2b", v["2b"])
    sched.setdefault("line3", v["3"])
    sched["line13"] = l13
    sched["line14a"] = l14a
    sched["line15a"] = v["15a"]
    sched.setdefault("reviewed", reviewed)
    sched_result = s_portion_schedule_i(**sched)
    l14b = sched_result["54"]
    out = _finish(v, l5=l5, l12=l12, l13=l13, l14a=l14a, l14b=l14b)
    out["schedule_i"] = sched_result
    return out
