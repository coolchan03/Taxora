"""Form 8936 (2025), Clean Vehicle Credits: Part I (MAGI test, lines 1a-5), Parts II-V (lines 6-21).

Sources (pinned): f8936--2025 and i8936, data/irs-v1-sources-sha256.json.
  line 2 = 1a through 1e; line 4 = 3a through 3e; the credit parts III/IV apply only when the smaller of lines 2 and 4 does not exceed the
  limit for the 2024 filing status on line 5: Parts II/III: single, MFS and estates/trusts $150,000, head of household $225,000, MFJ and
  QSS $300,000; Part IV: single and MFS $75,000, HOH $112,500, MFJ and QSS $150,000 (estates and trusts can't claim Part IV). The form
  says a taxpayer exceeding the limit "for both 2024 and 2025" can't claim, so being within either year's limit qualifies.
  Part II: line 8 = 6 + 7 (to Form 3800 line 1y); Part III: line 12 = 10 - 11 (zero or less: no personal credit); line 13 = smaller of 9 and 12;
  Part IV: line 17 = 15 - 16; line 18 = smaller of 14 and 17; Part V: line 21 = 19 + 20 (to Form 3800 line 1aa).
Refused (ValueError): an unknown 2024 filing status; negative amounts; a credit claimed in Part III or IV above the MAGI limit (the credit
is set to zero instead only when the caller marks it as disallowed: the module returns 0 and a reason); an unreviewed input.
Entered, not computed: the Schedule A (Form 8936) credit amounts (VIN, MSRP, battery and final assembly rules), lines 10, 11, 15, 16.
Not built: Schedule A, the transfer-to-dealer reconciliation, the instructions' smaller-than-credit allocation (lines 13 and 18).
Law note: this module reads the 2025 form as printed; it doesn't apply the post-September 30, 2025 acquisition cutoff, which belongs on Schedule A.
"""
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
LIMITS = {"S": (150000, 75000), "MFS": (150000, 75000), "HOH": (225000, 112500), "MFJ": (300000, 150000),
          "QSS": (300000, 150000), "ESTATE": (150000, None)}


def _a(label, v):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0:
        raise refuse('Form 8936', 'n/a', f"Form 8936 {label} cannot be negative.", f"Form 8936 {label} cannot be negative.")
    return m


def clean_vehicle(*, magi_2025, magi_2024, filing_status_2024, part2_credit="0", part2_from_pass_through="0", part3_credit="0",
                  line10="0", line11="0", part4_credit="0", line15="0", line16="0", part5_credit="0",
                  part5_from_pass_through="0", reviewed):
    """magi_2025 and magi_2024: lists of five amounts (a through e) for lines 1 and 3."""
    if reviewed is not True:
        raise refuse('Form 8936', 'n/a', "Form 8936 requires an explicitly reviewed input set.", "Form 8936 requires an explicitly reviewed input set.")
    if filing_status_2024 not in LIMITS:
        raise refuse('Form 8936', 'n/a', "Form 8936 2024 filing status must be one of " + ", ".join(sorted(LIMITS)) + ".", "Form 8936 2024 filing status must be one of " + ", ".join(sorted(LIMITS)) + ".")
    if len(magi_2025) != 5 or len(magi_2024) != 5:
        raise refuse('Form 8936', '1a', "Form 8936 lines 1a-1e and 3a-3e need five amounts each.", "Form 8936 lines 1a-1e and 3a-3e need five amounts each.")
    l2 = sum((_a("line 1", x) for x in magi_2025), ZERO)
    l4 = sum((_a("line 3", x) for x in magi_2024), ZERO)
    test = min(l2, l4)
    lim23, lim4 = LIMITS[filing_status_2024]
    ok23 = test <= lim23
    ok4 = lim4 is not None and test <= lim4
    l8 = _a("line 6", part2_credit) + _a("line 7", part2_from_pass_through)
    l21 = _a("line 19", part5_credit) + _a("line 20", part5_from_pass_through)
    r = {"line2": l2, "line4": l4, "magi_test_amount": test, "part23_limit": Decimal(lim23), "part4_limit": lim4,
         "line8": l8, "line21": l21}
    l9 = _a("line 9", part3_credit)
    if not ok23 and (l9 > 0 or l8 > 0):
        r["part2_part3_reason"] = "MAGI above the limit for both years: Parts II and III credits are not allowed"
        r.update(line8=ZERO, line13=ZERO, line12=ZERO)
    else:
        l12 = max(ZERO, _a("line 10", line10) - _a("line 11", line11))
        r.update(line12=l12, line13=min(l9, l12) if l12 > 0 else ZERO)
    l14 = _a("line 14", part4_credit)
    if not ok4 and l14 > 0:
        r["part4_reason"] = "MAGI above the Part IV limit for both years: the previously owned vehicle credit is not allowed"
        r.update(line17=ZERO, line18=ZERO)
    else:
        l17 = max(ZERO, _a("line 15", line15) - _a("line 16", line16))
        r.update(line17=l17, line18=min(l14, l17) if l17 > 0 else ZERO)
    return r
