"""Form 8959, Additional Medicare Tax, lines 1-24 for 2025.

Source: f8959--2025.pdf (sha256 13e64004948331d2b708c80b1b664bf69675028edd0b84f2de6e3ca9afaa996d),
Parts I-V. Thresholds on lines 5, 9 and 15: $250,000 married filing jointly,
$125,000 married filing separately, $200,000 for every other status. The rate is
0.9% (lines 7, 13, 17) and regular Medicare withholding is 1.45% of line 1 (line 21).

This is the whole form, including unreported tips (Form 4137 line 6), Form 8919
wages and RRTA compensation, which the reviewed payroll path
(taxora.individual_payroll.form8959) leaves out. Amounts are exact dollar strings;
products are rounded half up to the cent, line by line, as the form computes them.
Line 18 goes to Schedule 2 line 11 and line 24 is part of Form 1040 line 25c.
"""
from taxora.individual_payroll import WorkpaperError, cents, rate, usd, guided

THRESHOLD = {"single": 20_000_000, "hoh": 20_000_000, "qss": 20_000_000,
             "mfj": 25_000_000, "mfs": 12_500_000}
FIELDS = ("medicare_wages", "unreported_tips", "form8919_wages", "se_income",
          "rrta_compensation", "medicare_withheld", "rrta_additional_withheld")


def form8959(filing_status, **amounts):
    """Return Form 8959 lines 1-24 and the Schedule 2 / Form 1040 line candidates.

    `se_income` is Schedule SE Part I line 6 and may be negative (a loss enters as 0 on
    line 8). Every other amount must be zero or more; missing amounts are zero.
    """
    if filing_status not in THRESHOLD:
        raise guided("Form 8959", "Filing status",
            "Unsupported filing status for Form 8959.",
            "Enter a supported filing status.")
    unknown = set(amounts) - set(FIELDS)
    if unknown:
        raise guided("Form 8959", "Inputs",
            "Unknown Form 8959 input: " + ", ".join(sorted(unknown)) + ".",
            "Remove the unknown inputs this message lists.")
    v = {k: cents(amounts.get(k, "0"), signed=(k == "se_income")) for k in FIELDS}
    t = THRESHOLD[filing_status]
    l = {}
    l[1], l[2], l[3] = v["medicare_wages"], v["unreported_tips"], v["form8919_wages"]
    l[4] = l[1] + l[2] + l[3]
    l[5] = t
    l[6] = max(0, l[4] - l[5])
    l[7] = rate(l[6], 9, 1000)
    l[8] = max(0, v["se_income"])
    l[9] = t
    l[10] = l[4]
    l[11] = max(0, l[9] - l[10])
    l[12] = max(0, l[8] - l[11])
    l[13] = rate(l[12], 9, 1000)
    l[14] = v["rrta_compensation"]
    l[15] = t
    l[16] = max(0, l[14] - l[15])
    l[17] = rate(l[16], 9, 1000)
    l[18] = l[7] + l[13] + l[17]
    l[19] = v["medicare_withheld"]
    l[20] = l[1]
    l[21] = rate(l[20], 145, 10000)
    l[22] = max(0, l[19] - l[21])
    l[23] = v["rrta_additional_withheld"]
    l[24] = l[22] + l[23]
    return {
        "lines": {str(k): usd(n) for k, n in l.items()},
        # The form is required when any amount is over its threshold or Additional
        # Medicare Tax was withheld, even if 0.9% rounds to zero cents.
        "required": bool(l[6] or l[12] or l[16] or l[24]),
        "line_candidates": {"schedule2.11": usd(l[18]),
                            "1040.25c.additional_medicare_component": usd(l[24])},
    }
