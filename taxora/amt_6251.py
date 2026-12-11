"""Form 6251 (Alternative Minimum Tax), 2025, for returns with no capital-gain or qualified-
dividend tax worksheet. Lines and amounts from the printed 2025 Form 6251
(https://www.irs.gov/pub/irs-prior/f6251--2025.pdf, sha256 6995bfd29c6fe1b80fdc396c9c4796c7cef58a966070db0346721eae815fea3f):
exemptions $88,100 single/HOH, $137,000 MFJ, $68,500 MFS, with thresholds $626,350 / $1,252,700 / $626,350;
rates 26% and 28% with the $239,100 / $119,550 bracket and $4,782 / $2,391 subtraction.
Line 5 exemption phase-out follows the Exemption Worksheet in the printed 2025 Instructions for Form 6251
(https://www.irs.gov/pub/irs-prior/i6251--2025.pdf, sha256 b130e873...). Refused: MFS line 4 above $900,350,
capital-gain / qualified-dividend worksheet, and all other line 2 and line 3 adjustments. Review-only.
"""
from decimal import Decimal, ROUND_HALF_UP
from taxora.money import money


class AmtError(ValueError):
    pass


EXEMPTION = {"single": (Decimal("88100"), Decimal("626350")), "hoh": (Decimal("88100"), Decimal("626350")),
             "mfj": (Decimal("137000"), Decimal("1252700")), "mfs": (Decimal("68500"), Decimal("626350"))}
BRACKET = {"single": Decimal("239100"), "hoh": Decimal("239100"), "mfj": Decimal("239100"), "mfs": Decimal("119550")}
SUBTRACT = {"single": Decimal("4782"), "hoh": Decimal("4782"), "mfj": Decimal("4782"), "mfs": Decimal("2391")}
ALLOWED_ADJ = {"2a", "2b", "2e"}


def _q(x):
    return x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def amt_2025(*, filing_status, agi, line14, sch1a37, salt_addback, refund, nol,
             regular_tax, other_adjustments, net_capital_gain, qualified_dividends,
             capital_inputs=None, amt_foreign_tax_credit="0.00") -> dict:
    if filing_status not in EXEMPTION:
        raise AmtError("Unsupported filing status for Form 6251 in this package.")
    for k in other_adjustments:
        if k not in ALLOWED_ADJ and money(other_adjustments[k]) != 0:
            raise AmtError(f"Form 6251 line {k} adjustment is not built.")
    capital_path = money(net_capital_gain) != 0 or money(qualified_dividends) != 0
    if capital_path and capital_inputs is None:
        raise AmtError("Form 6251 Part III (capital gains) needs the explicit Part III inputs.")
    line1a = money(line14) - money(sch1a37)
    line1b = money(agi) - line1a
    line2a = money(salt_addback)
    line2b = -abs(money(refund))
    line2e = money(nol)
    line4 = line1b + line2a + line2b + line2e
    base, phase_start = EXEMPTION[filing_status]
    if filing_status == "mfs" and line4 > Decimal("900350"):
        raise AmtError("MFS line 4 above $900,350 needs the additional amount in the instructions; not built.")
    # Exemption Worksheet for line 5 (Instructions for Form 6251, 2025): 25% phase-out of excess over phase_start.
    line5 = max(Decimal("0"), base - _q(max(Decimal("0"), line4 - phase_start) * Decimal("0.25")))
    line6 = max(Decimal("0"), line4 - line5)
    bracket = BRACKET[filing_status]
    if capital_path:
        part3 = _part3(filing_status, line6, capital_inputs)
        line7 = part3["40"]
    else:
        part3 = None
        if line6 <= bracket:
            line7 = _q(line6 * Decimal("0.26"))
        else:
            line7 = _q(line6 * Decimal("0.28") - SUBTRACT[filing_status])
    line8 = money(amt_foreign_tax_credit)                          # Form 6251 line 8 (AMT FTC), explicit input
    if line8 < 0:
        raise AmtError("Form 6251 line 8 (AMT foreign tax credit) cannot be negative.")
    tmt = line7 - line8                                           # line 9 = line 7 minus line 8 (no floor printed)
    line11 = max(Decimal("0"), tmt - money(regular_tax))
    f = lambda d: f"{d:.2f}"
    out = {"line4": f(line4), "line5": f(line5), "line6": f(line6), "line7": f(line7),
           "line8": f(line8), "line9": f(tmt), "line11": f(line11)}
    if part3 is not None:
        out["part3"] = {k: f(v) for k, v in part3.items()}
    return out


PART3_THRESHOLD = {"single": Decimal("239100"), "hoh": Decimal("239100"), "mfj": Decimal("239100"),
                   "qss": Decimal("239100"), "mfs": Decimal("119550")}
PART3_LINE19 = {"single": Decimal("48350"), "mfs": Decimal("48350"), "hoh": Decimal("64750"),
                "mfj": Decimal("96700"), "qss": Decimal("96700")}
PART3_LINE25 = {"single": Decimal("533400"), "hoh": Decimal("566700"), "mfs": Decimal("300000"),
                "mfj": Decimal("600050"), "qss": Decimal("600050")}


def _part3(filing_status, line12, inputs):
    """Form 6251 Part III, lines 12-40 (Tax Computation Using Maximum Capital Gains Rates).

    Source: references/federal/irs/2025/f6251--2025.pdf page 2. Lines 13, 14, 15's Schedule D cap, 20
    and 27 come from the regular-tax Qualified Dividends and Capital Gain Tax Worksheet or Schedule D Tax
    Worksheet, refigured for the AMT where needed; the caller supplies them explicitly.
    """
    if filing_status not in PART3_THRESHOLD:
        raise AmtError("Unsupported filing status for Form 6251 Part III.")
    for k in ("line13", "line14", "line20", "line27"):
        if k not in inputs:
            raise AmtError(f"Form 6251 Part III line {k[4:]} input is required; enter zero explicitly.")
    l13 = money(inputs["line13"]); l14 = money(inputs["line14"])
    l20 = money(inputs["line20"]); l27 = money(inputs["line27"])
    for name, v in (("13", l13), ("14", l14), ("20", l20), ("27", l27)):
        if v < 0:
            raise AmtError(f"Form 6251 Part III line {name} cannot be negative.")
    l12 = line12
    if l14 == 0:
        l15 = l13                                                  # no Schedule D tax worksheet
    else:
        if "line15_cap" not in inputs:
            raise AmtError("Form 6251 line 15 needs the Schedule D Tax Worksheet line 10 amount.")
        cap = money(inputs["line15_cap"])
        l15 = min(l13 + l14, cap)
    l16 = min(l12, l15)
    l17 = l12 - l16
    l18 = _q(l17 * Decimal("0.26")) if l17 <= PART3_THRESHOLD[filing_status] else \
        _q(l17 * Decimal("0.28") - SUBTRACT[filing_status])
    l19 = PART3_LINE19[filing_status]
    l21 = max(Decimal("0"), l19 - l20)
    l22 = min(l12, l13)
    l23 = min(l21, l22)
    l24 = l22 - l23
    l25 = PART3_LINE25[filing_status]
    l26 = l21
    l28 = l26 + l27
    l29 = max(Decimal("0"), l25 - l28)
    l30 = min(l24, l29)
    l31 = _q(l30 * Decimal("0.15"))
    l32 = l23 + l30
    if l32 == l12:
        l33 = l34 = l35 = l36 = l37 = Decimal("0")
    else:
        l33 = l22 - l32
        l34 = _q(l33 * Decimal("0.20"))
        if l14 == 0:
            l35 = l36 = l37 = Decimal("0")
        else:
            l35 = l17 + l32 + l33
            l36 = max(Decimal("0"), l12 - l35)      # printed without a floor; a negative amount is taxed at no 25% rate
            l37 = _q(l36 * Decimal("0.25"))
    l38 = l18 + l31 + l34 + l37
    l39 = _q(l12 * Decimal("0.26")) if l12 <= PART3_THRESHOLD[filing_status] else \
        _q(l12 * Decimal("0.28") - SUBTRACT[filing_status])
    l40 = min(l38, l39)
    return {"12": l12, "13": l13, "14": l14, "15": l15, "16": l16, "17": l17, "18": l18, "19": l19,
            "20": l20, "21": l21, "22": l22, "23": l23, "24": l24, "25": l25, "26": l26, "27": l27,
            "28": l28, "29": l29, "30": l30, "31": l31, "32": l32, "33": l33, "34": l34, "35": l35,
            "36": l36, "37": l37, "38": l38, "39": l39, "40": l40}
