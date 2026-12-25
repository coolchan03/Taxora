"""2025 Form 4797 Parts I and II, individual line 18 split (review-only).

2026 is accepted with the 2025 Form 4797 as a PROVISIONAL placeholder (owner direction
2026-12-25). A 2026 result is marked provisional_2026, names the 2025 source and must change
when the final 2026 form posts.

Transcribed from the printed 2025 Form 4797, https://www.irs.gov/pub/irs-prior/f4797--2025.pdf
(sha256 e8ab787f2caab6a5f22894e4d13585afafaefcbc59428b70e590a84ea8cf9b54), extracted with pdftotext.
Exact cents; no rounding.

Scope: Part I line 2 property rows (gain = (d) + (e) - (f)), line 4 (Form 6252, taxora/form6252.py), lines 6-8 inputs, lines 9-12,
Part II lines 10-17 and individual lines 18a/18b. Not built: Part III (lines 19-32, sections
1245/1250/1252/1254/1255 detail), Part IV recapture (lines 33-35). Line 6 (gain, from Part III
line 32 in taxora/form4797_part3.py) and lines 10, 13-16 (signed) are carried in; line 13 comes
from Part III line 31.
"""
from taxora.individual_payroll import WorkpaperError, cents, usd, guided
from taxora import provisional_2026


def _nonneg(v):
    n = cents(v, True)
    if n < 0:
        raise guided("Form 4797", "Amounts",
            "Enter this amount as a positive value.",
            "Enter the amount as a positive value without a minus sign.")
    return n


def _signed(v):
    return cents(v, True)


def form4797(*, part1, line3="0.00", line4="0.00", line5="0.00", line6="0.00", line8="0.00", line10="0.00", line13="0.00", line14="0.00",
             line15="0.00", line16="0.00", line18a="0.00", pass_through=False, tax_year=2025) -> dict:
    """Return Form 4797 line values and routing amounts.

    part1: list of dicts with proceeds, cost, depreciation (line 2 columns d, f, e).
    Returns {"lines": {...}, "schedule_d_long_term_gain": str, "schedule_a_line16_loss": str}.

    pass_through=True is the partnership or S corporation return. Form 4797 (2025) line 7:
    "Partnerships and S corporations. Report the gain or (loss) following the instructions for
    Form 1065, Schedule K, line 10, or Form 1120-S, Schedule K, line 9. Skip lines 8, 9, 11, and
    12 below." Line 7 then stays out of line 17 (page 1), and line 8 must be zero.
    """
    if tax_year not in (2025, 2026):
        raise guided("Form 4797", "Tax year",
            "Form 4797 is built for 2025; 2026 is provisional with the 2025 form.",
            "Use tax_year 2025 or 2026.")

    g_total = 0
    for r in part1:
        proceeds = _nonneg(r["proceeds"])
        cost = _nonneg(r["cost"])
        dep = _nonneg(r.get("depreciation", "0.00"))
        g_total += proceeds + dep - cost            # line 2 column (g) per row

    l3 = _nonneg(line3)                             # line 3: gain, if any, from Form 4684 line 39
    l5 = _signed(line5)                             # line 5: section 1231 gain or (loss) from like-kind exchanges, Form 8824
    l4 = _nonneg(line4)                             # line 4: section 1231 gain from Form 6252 line 26 or 37
    l6 = _nonneg(line6)                             # line 6: Part III line 32 gain other than casualty or theft
    l7 = g_total + l3 + l4 + l5 + l6                # line 7: combine lines 2-6
    l8 = _nonneg(line8)                             # nonrecaptured net 1231 losses, prior years
    if pass_through:
        if l8:
            raise guided("Form 4797", "Line 8",
                "Partnerships and S corporations skip Form 4797 line 8.",
                "Leave line 8 empty for a partnership or S corporation return.")
        l9 = l11 = l12 = 0                          # skipped; line 7 goes to Schedule K
    else:
        l9 = max(0, l7 - l8)                        # line 9
        if l9 > 0:
            l12 = l8                                # line 12 = line 8 amount when line 9 > 0
        else:
            l12 = max(0, l7)                        # line 12 = gain from line 7 when line 9 is zero
        l11 = min(0, l7)                            # loss from line 7 (shown negative)

    l10 = _signed(line10)
    l13 = _signed(line13)
    l14 = _signed(line14)
    l15 = _signed(line15)
    l16 = _signed(line16)
    l17 = l10 + l11 + l12 + l13 + l14 + l15 + l16   # line 17: lines 10-16 combined

    if pass_through and _nonneg(line18a):
        raise guided("Form 4797", "Line 18a",
            "Form 4797 line 18a is for individual returns only.",
            "Leave line 18a empty for a partnership or S corporation return.")
    l18a = _nonneg(line18a)
    l18b = l17 + l18a                               # redetermine excluding the 4684 loss

    out = {
        "lines": {
            "2g": usd(g_total) if part1 else usd(0),
            "3": usd(l3), "4": usd(l4), "5": usd(l5), "6": usd(l6), "7": usd(l7), "8": usd(l8), "9": usd(l9), "11": usd(l11), "12": usd(l12),
            "10": usd(l10), "13": usd(l13), "14": usd(l14), "15": usd(l15), "16": usd(l16),
            "17": usd(l17), "18a": usd(l18a), "18b": usd(l18b),
        },
        "schedule_d_long_term_gain": usd(l9),
        "schedule_a_line16_loss": usd(l18a),
    }
    if tax_year == 2026:
        out = provisional_2026.mark(out, "f4797")
        out["rules_tax_year"] = 2025
    return out
