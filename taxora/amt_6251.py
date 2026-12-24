"""Form 6251 (Alternative Minimum Tax), 2024, 2025 and 2026. Lines and amounts from the printed 2025 Form 6251
(https://www.irs.gov/pub/irs-prior/f6251--2025.pdf, sha256 6995bfd29c6fe1b80fdc396c9c4796c7cef58a966070db0346721eae815fea3f):
exemptions $88,100 single/HOH, $137,000 MFJ, $68,500 MFS, with thresholds $626,350 / $1,252,700 / $626,350;
rates 26% and 28% with the $239,100 / $119,550 bracket and $4,782 / $2,391 subtraction.
Line 5 exemption phase-out follows the Exemption Worksheet in the printed 2025 Instructions for Form 6251
(https://www.irs.gov/pub/irs-prior/i6251--2025.pdf, sha256 b130e873...). Lines 2c-2t and 3 are
reviewed differences entered by the caller; line 8 (AMT foreign tax credit) is not built and is zero.

Part III (lines 12-40, Tax Computation Using Maximum Capital Gains Rates) is figured by `part3` from the
printed 2025 Form 6251 page 2: line 19 $96,700 MFJ/QSS, $48,350 single/MFS, $64,750 HOH; line 25
$533,400 single, $300,000 MFS, $600,050 MFJ/QSS, $566,700 HOH. Line 13, 14, 20 and 27 come from the regular
tax Qualified Dividends and Capital Gain Tax Worksheet or Schedule D Tax Worksheet (lines 13 and 14 as
refigured for the AMT, which the caller must supply). Married filing separately line 4 above $900,350
includes the additional amount from the line 4 instructions (25% of the excess, at most $68,500).
Form 2555 cases are refused. Products are rounded half up to the cent.

2026 (f6251--2026.pdf, sha256 e5fda128e9345ae30e3ac45d21abb093303018882e378b39b80303280d60d38c;
Rev. Proc. 2025-32): exemptions $90,100 single/HOH, $140,200 MFJ/QSS, $70,100 MFS;
line 5 phase-out 50% of the excess over $500,000 / $1,000,000 / $500,000; 28% rate
threshold $244,500 / $122,250 with $4,890 / $2,445 subtraction; Part III line 19
$98,900 / $49,450 / $66,200 and line 25 $545,500 / $306,850 / $613,700 / $579,600.
Line 1a subtracts 2026 Schedule 1-A line 43 from Form 1040 line 14. The 2026
instructions were not posted as of December 2026, so MFS line 4 above $640,200 is
refused rather than guessing the line 4 additional amount.
"""
from decimal import Decimal, ROUND_HALF_UP
from taxora import year_rules
from taxora.money import money


class AmtError(ValueError):
    pass


EXEMPTION = {"single": (Decimal("88100"), Decimal("626350")), "hoh": (Decimal("88100"), Decimal("626350")),
             "mfj": (Decimal("137000"), Decimal("1252700")), "qss": (Decimal("137000"), Decimal("1252700")),
             "mfs": (Decimal("68500"), Decimal("626350"))}
BRACKET = {"single": Decimal("239100"), "hoh": Decimal("239100"), "mfj": Decimal("239100"),
           "qss": Decimal("239100"), "mfs": Decimal("119550")}
SUBTRACT = {"single": Decimal("4782"), "hoh": Decimal("4782"), "mfj": Decimal("4782"), "qss": Decimal("4782"),
            "mfs": Decimal("2391")}
ZERO_RATE_TOP = {"single": Decimal("48350"), "mfs": Decimal("48350"), "hoh": Decimal("64750"),
                 "mfj": Decimal("96700"), "qss": Decimal("96700")}           # Part III line 19
FIFTEEN_TOP = {"single": Decimal("533400"), "mfs": Decimal("300000"), "hoh": Decimal("566700"),
               "mfj": Decimal("600050"), "qss": Decimal("600050")}         # Part III line 25
MFS_EXTRA_START, MFS_EXTRA_CAP = Decimal("900350"), Decimal("68500")
# Lines 2c-2t and 3 are reviewed differences the caller figures from the 2025 instructions (each is a
# regular-tax vs AMT difference or a preference). Lines 2f and 2s print in parentheses: enter them as
# positive amounts and they are subtracted. Lines 2g, 2h and 2t are preferences and can't be negative.
ADJ_LINES = ("2c", "2d", "2f", "2g", "2h", "2i", "2j", "2k", "2l", "2m", "2n", "2o", "2p", "2q", "2r",
             "2s", "2t", "3")
ADJ_SUBTRACT = ("2f", "2s")
ADJ_NONNEG = ("2f", "2s", "2g", "2h", "2t")


def _q(x):
    return x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


PRIOR_YEARS = (2018, 2019, 2020, 2021, 2022, 2023)


def _amt_rules(year):
    if type(year) is int and year in PRIOR_YEARS:
        # 2018-2023: values transcribed from each year's own f6251 and i6251 in taxora/prior_years/yYYYY.py.
        from taxora.prior_years import engine
        data = engine.data_for(year)
        return {**data["amt"], "zero_rate_top": data["zero_top"], "fifteen_rate_top": data["fifteen_top"]}
    if type(year) is not int or year not in (2024, 2025, 2026):
        raise AmtError("Only 2018-2026 Form 6251 are built.")
    return year_rules.rules_for(year)["amt"]


def _tmt(amount, filing_status, year=2025):
    """Line 7 'all others', line 18 and line 39: 26% up to the bracket, else 28% less the subtraction."""
    p = _amt_rules(year)
    if amount <= p["bracket"][filing_status]:
        return _q(amount * Decimal("0.26"))
    return _q(amount * Decimal("0.28") - p["subtract"][filing_status])


def _nonneg(name, value):
    v = value if isinstance(value, Decimal) else money(value)
    if v < 0:
        raise AmtError(f"Form 6251 Part III {name} cannot be negative.")
    return v


def part3(filing_status, *, line12, line13, line14, line20, line27, sdtw_line10=None, year=2025):
    """Form 6251 Part III, lines 12-40 (2024 or 2025, default 2025). `line13` is QDCGT
    Worksheet line 4 or Schedule D Tax Worksheet line 13 (as refigured for the AMT); `line14` is
    Schedule D line 19 (as refigured); `sdtw_line10` is Schedule D Tax Worksheet line 10 (as
    refigured), None when no Schedule D Tax Worksheet was completed; `line20` / `line27` are the
    regular-tax worksheet line 5 / line 14 and line 5 / line 21 (or Form 1040 line 15 when neither
    worksheet was used, floored at zero)."""
    p = _amt_rules(year)
    if filing_status not in p["exemption"]:
        raise AmtError("Unsupported filing status for Form 6251 in this package.")
    l = {12: _nonneg("line 12", line12), 13: _nonneg("line 13", line13), 14: _nonneg("line 14", line14),
         20: _nonneg("line 20", line20), 27: _nonneg("line 27", line27)}
    if sdtw_line10 is None:
        if l[14]:
            raise AmtError("Line 14 (unrecaptured section 1250 gain) needs the Schedule D Tax Worksheet line 10.")
        l[15] = l[13]
    else:
        l[15] = min(l[13] + l[14], _nonneg("Schedule D Tax Worksheet line 10", sdtw_line10))
    l[16] = min(l[12], l[15])
    l[17] = l[12] - l[16]
    l[18] = _tmt(l[17], filing_status, year)
    l[19] = p["zero_rate_top"][filing_status]
    l[21] = max(Decimal("0"), l[19] - l[20])
    l[22] = min(l[12], l[13])
    l[23] = min(l[21], l[22])
    l[24] = l[22] - l[23]
    l[25] = p["fifteen_rate_top"][filing_status]
    l[26] = l[21]
    l[28] = l[26] + l[27]
    l[29] = max(Decimal("0"), l[25] - l[28])
    l[30] = min(l[24], l[29])
    l[31] = _q(l[30] * Decimal("0.15"))
    l[32] = l[23] + l[30]
    l[33] = l[34] = l[35] = l[36] = l[37] = Decimal("0")
    skipped = []
    if l[32] == l[12]:
        skipped = list(range(33, 38))
    else:
        l[33] = l[22] - l[32]
        l[34] = _q(l[33] * Decimal("0.20"))
        if l[14] == 0:
            skipped = [35, 36, 37]
        else:
            l[35] = l[17] + l[32] + l[33]
            l[36] = l[12] - l[35]
            l[37] = _q(l[36] * Decimal("0.25"))
    l[38] = l[18] + l[31] + l[34] + l[37]
    l[39] = _tmt(l[12], filing_status, year)
    l[40] = min(l[38], l[39])
    return {"lines": {str(k): f"{v:.2f}" for k, v in sorted(l.items())}, "skipped_lines": [str(k) for k in skipped],
            "line7": f"{l[40]:.2f}"}


def amt_2025(*, filing_status, agi, line14, sch1a37, salt_addback, refund, nol,
             regular_tax, other_adjustments, net_capital_gain, qualified_dividends, part3_inputs=None,
             form2555=False, form2555_line2c=None, amtftc=None) -> dict:
    """Form 6251 lines 1-11. When Part III is required (qualified dividends, capital gain distributions
    on line 7, or gains on both Schedule D lines 15 and 16), pass `part3_inputs` (the `part3` keyword
    arguments other than line12) and line 7 is Part III line 40.

    form2555_line2c: Form 2555 lines 45 and 50 less the disallowed related deductions (the i6251 2025
    Foreign Earned Income Tax Worksheet line 2c). Line 7 is then that worksheet's line 6: the tax on
    line 6 + 2c (Part III with line 12 = worksheet line 3 when Part III applies) less the 26%/28% tax on
    2c. An AMT capital gain excess (Part III line 13 more than line 6) is refused: its Part III
    modifications aren't built.

    amtftc: line 8, only for a foreign tax credit claimed without Form 1116 (i6251 2025: the AMTFTC is
    then the Schedule 3 line 1 credit). Line 9 is line 7 less line 8; when line 10 is at least line 7,
    line 8 is left blank. With Form 1116, pass the AMT Form 1116 line 35 (form1116_foreign_tax_credit.
    amt_line18_worksheet and category_credit with line 20 = this line 7; form1040_from_data does this)."""
    if filing_status not in EXEMPTION:
        raise AmtError("Unsupported filing status for Form 6251 in this package.")
    adj = {}
    for k, raw in other_adjustments.items():
        if k not in ADJ_LINES:
            raise AmtError(f"Form 6251 line {k} is not an other-adjustment line (2a, 2b and 2e have their own inputs).")
        adj[k] = money(raw)
        if k in ADJ_NONNEG and adj[k] < 0:
            raise AmtError(f"Form 6251 line {k} is entered as a positive amount.")
    other = sum((-v if k in ADJ_SUBTRACT else v) for k, v in adj.items())
    if form2555 and form2555_line2c is None:
        raise AmtError("Form 2555 filers need the Foreign Earned Income Tax Worksheet for line 7; give form2555_line2c.")
    fe2c = None if form2555_line2c is None else max(Decimal("0"), money(form2555_line2c))
    needs_part3 = money(net_capital_gain) != 0 or money(qualified_dividends) != 0
    if needs_part3 and part3_inputs is None:
        raise AmtError("Qualified dividends or capital gain need Form 6251 Part III; give part3_inputs.")
    line1a = money(line14) - money(sch1a37)
    line1b = money(agi) - line1a
    line2a = money(salt_addback)
    line2b = -abs(money(refund))
    line2e = money(nol)
    line4 = line1b + line2a + line2b + line2e + other
    base, phase_start = EXEMPTION[filing_status]
    if filing_status == "mfs" and line4 > MFS_EXTRA_START:
        # Instructions for Form 6251 (2025), line 4: add 25% of the excess over $900,350, at most $68,500.
        line4 += min(MFS_EXTRA_CAP, _q((line4 - MFS_EXTRA_START) * Decimal("0.25")))
    # Exemption Worksheet for line 5 (Instructions for Form 6251, 2025): 25% phase-out of excess over phase_start.
    line5 = max(Decimal("0"), base - _q(max(Decimal("0"), line4 - phase_start) * Decimal("0.25")))
    line6 = max(Decimal("0"), line4 - line5)
    p3 = None
    feitw = None
    if line6 <= 0:
        tmt = Decimal("0")
    elif fe2c is not None:
        w3 = line6 + fe2c
        if part3_inputs is not None:
            if not needs_part3:
                raise AmtError("Part III is used only with qualified dividends or capital gain.")
            if money(part3_inputs.get("line13", "0")) > line6:
                raise AmtError("Form 2555 with an AMT capital gain excess needs the i6251 Part III "
                               "modifications, which aren't built; refused.")
            p3 = part3(filing_status, line12=w3, **part3_inputs)
            w4 = money(p3["line7"])
        else:
            w4 = _tmt(w3, filing_status)
        w5 = _tmt(fe2c, filing_status)
        tmt = max(Decimal("0"), w4 - w5)
        feitw = {"1": f"{line6:.2f}", "2c": f"{fe2c:.2f}", "3": f"{w3:.2f}", "4": f"{w4:.2f}",
                 "5": f"{w5:.2f}", "6": f"{tmt:.2f}"}
    elif part3_inputs is not None:
        if not needs_part3:
            raise AmtError("Part III is used only with qualified dividends or capital gain.")
        p3 = part3(filing_status, line12=line6, **part3_inputs)
        tmt = money(p3["line7"])
    else:
        tmt = _tmt(line6, filing_status)
    line10 = money(regular_tax)
    line8 = Decimal("0")
    if amtftc is not None and line10 < tmt:
        line8 = min(_nonneg("line 8 (AMTFTC)", amtftc), tmt)
    line9 = tmt - line8
    line11 = max(Decimal("0"), line9 - line10)
    f = lambda d: f"{d:.2f}"
    out = {"line4": f(line4), "line5": f(line5), "line6": f(line6), "line7": f(tmt), "line9": f(line9),
           "line11": f(line11), "schedule2.2": f(line11)}
    if line8:
        out["line8"] = f(line8)
    if p3 is not None:
        out["part3"] = p3
    if feitw is not None:
        out["foreign_earned_income_tax_worksheet"] = feitw
    return out


def amt_2026(*, filing_status, agi, line14, sch1a43, salt_addback, refund, nol,
             regular_tax, other_adjustments, net_capital_gain, qualified_dividends, part3_inputs=None,
             form2555=False) -> dict:
    """Form 6251 (2026) lines 1-11.

    Lines 1a/1b use Form 1040 line 14 minus Schedule 1-A line 43 (`sch1a43`). Line 2b is
    the Schedule 1 line 1 or 8z refund (`refund`). Line 5 applies the 2026 50% exemption
    phase-out. MFS line 4 above $640,200 is refused because the 2026 instructions are not
    posted. Part III uses the 2026 line 19/25 amounts. Form 2555 is refused; line 8 is zero.
    """
    p = _amt_rules(2026)
    if filing_status not in p["exemption"]:
        raise AmtError("Unsupported filing status for Form 6251 in this package.")
    adj = {}
    for k, raw in other_adjustments.items():
        if k not in ADJ_LINES:
            raise AmtError(f"Form 6251 line {k} is not an other-adjustment line (2a, 2b and 2e have their own inputs).")
        adj[k] = money(raw)
        if k in ADJ_NONNEG and adj[k] < 0:
            raise AmtError(f"Form 6251 line {k} is entered as a positive amount.")
    other = sum((-v if k in ADJ_SUBTRACT else v) for k, v in adj.items())
    if form2555:
        raise AmtError("Form 2555 filers need the Foreign Earned Income Tax Worksheet for line 7; not built.")
    needs_part3 = money(net_capital_gain) != 0 or money(qualified_dividends) != 0
    if needs_part3 and part3_inputs is None:
        raise AmtError("Qualified dividends or capital gain need Form 6251 Part III; give part3_inputs.")
    line1a = money(line14) - money(sch1a43)
    line1b = money(agi) - line1a
    line2a = money(salt_addback)
    line2b = -abs(money(refund))
    line2e = money(nol)
    line4 = line1b + line2a + line2b + line2e + other
    if filing_status == "mfs" and line4 > p["mfs_extra_start"]:
        raise AmtError("Form 6251 line 4 for married filing separately is over $640,200; the 2026 "
                       "instructions for the additional amount are not posted. Figure Form 6251 by hand.")
    # Form 6251 (2026) line 5 and Rev. Proc. 2025-32: 50% phase-out of the excess over phase_start.
    line5 = max(Decimal("0"), p["exemption"][filing_status]
                - _q(max(Decimal("0"), line4 - p["phase_start"][filing_status]) * Decimal("0.50")))
    line6 = max(Decimal("0"), line4 - line5)
    p3 = None
    if line6 <= 0:
        tmt = Decimal("0")
    elif part3_inputs is not None:
        if not needs_part3:
            raise AmtError("Part III is used only with qualified dividends or capital gain.")
        p3 = part3(filing_status, line12=line6, year=2026, **part3_inputs)
        tmt = money(p3["line7"])
    else:
        tmt = _tmt(line6, filing_status, 2026)
    line10 = money(regular_tax)
    if line10 < 0:
        raise AmtError("Form 6251 line 10 regular tax cannot be negative.")
    line11 = max(Decimal("0"), tmt - line10)
    f = lambda d: f"{d:.2f}"
    out = {"line1a": f(line1a), "line1b": f(line1b), "line2a": f(line2a), "line2b": f(line2b),
           "line2e": f(line2e), "line4": f(line4), "line5": f(line5), "line6": f(line6),
           "line7": f(tmt), "line9": f(tmt), "line10": f(line10), "line11": f(line11),
           "schedule2.2": f(line11)}
    if p3 is not None:
        out["part3"] = p3
    return out


# 2024 Form 6251 Part I adjustments (i6251--2024): 2b, 2f and 2s print in parentheses and are
# subtracted; 2g, 2h and 2t are positive-only preferences. Line 2a (taxes) has its own input.
ADJ_LINES_2024 = ("2b", "2c", "2d", "2e", "2f", "2g", "2h", "2i", "2j", "2k", "2l", "2m",
                  "2n", "2o", "2p", "2q", "2r", "2s", "2t", "3")
ADJ_SUBTRACT_2024 = ("2b", "2f", "2s")
ADJ_NONNEG_2024 = ("2f", "2s", "2g", "2h", "2t")


def amt_2024(*, filing_status, line1, taxes_line2a, other_adjustments, regular_tax,
             net_capital_gain, qualified_dividends, part3_inputs=None, form2555=False) -> dict:
    """Form 6251 (2024); see `amt_tcja`."""
    return amt_tcja(2024, filing_status=filing_status, line1=line1, taxes_line2a=taxes_line2a,
                    other_adjustments=other_adjustments, regular_tax=regular_tax,
                    net_capital_gain=net_capital_gain, qualified_dividends=qualified_dividends,
                    part3_inputs=part3_inputs, form2555=form2555)


def amt_tcja(year, *, filing_status, line1, taxes_line2a, other_adjustments, regular_tax,
             net_capital_gain, qualified_dividends, part3_inputs=None, form2555=False) -> dict:
    """Form 6251 Part I lines 1-4 and Part II lines 5-11 for 2018-2024, which share these lines
    (each year's own amounts; 2018-2023 from taxora/prior_years). The 2024 wording follows.

    ``line1`` is 2024 Form 6251 line 1: Form 1040 line 15 if more than zero, otherwise
    Form 1040 line 11 minus line 14 (may be negative). ``taxes_line2a`` is line 2a:
    Schedule A line 7 if Schedule A is filed, otherwise Form 1040 line 12 (zero or more).
    ``other_adjustments`` maps lines 2b-2t and 3 to positive amounts (2b, 2f and 2s are
    subtracted by the form). 20% / capital-gain items use ``part3_inputs`` as in ``part3``
    (without line12). Form 2555 is refused; line 8 (AMT foreign tax credit) is zero.
    Returns the printed line amounts and Schedule 2 line 2.
    """
    if type(year) is not int or year not in PRIOR_YEARS + (2024,):
        raise AmtError("amt_tcja covers 2018-2024.")
    p = _amt_rules(year)
    if filing_status not in p["exemption"]:
        raise AmtError("Unsupported filing status for Form 6251 in this package.")
    if form2555:
        raise AmtError("Form 2555 filers need the Foreign Earned Income Tax Worksheet for line 7; not built.")
    line_1 = _signed_money("line 1", line1)
    line_2a = money(taxes_line2a)
    if line_2a < 0:
        raise AmtError("Form 6251 line 2a taxes cannot be negative.")
    adj = {}
    for k, raw in other_adjustments.items():
        if k not in ADJ_LINES_2024:
            raise AmtError(f"Form 6251 line {k} is not an other-adjustment line (2a has its own input).")
        adj[k] = money(raw)
        if k in ADJ_NONNEG_2024 and adj[k] < 0:
            raise AmtError(f"Form 6251 line {k} is entered as a positive amount.")
    other = sum((-v if k in ADJ_SUBTRACT_2024 else v) for k, v in adj.items())
    needs_part3 = money(net_capital_gain) != 0 or money(qualified_dividends) != 0
    if needs_part3 and part3_inputs is None:
        raise AmtError("Qualified dividends or capital gain need Form 6251 Part III; give part3_inputs.")
    line4 = line_1 + line_2a + other
    if filing_status == "mfs" and line4 > p["mfs_extra_start"]:
        # Instructions for Form 6251, line 4: 25% of the excess over the year's amount, at most its exemption.
        line4 += min(p["mfs_extra_cap"], _q((line4 - p["mfs_extra_start"]) * Decimal("0.25")))
    line5 = max(Decimal("0"), p["exemption"][filing_status]
                - _q(max(Decimal("0"), line4 - p["phase_start"][filing_status]) * Decimal("0.25")))
    line6 = max(Decimal("0"), line4 - line5)
    p3 = None
    if line6 <= 0:
        tmt = Decimal("0")
    elif part3_inputs is not None:
        if not needs_part3:
            raise AmtError("Part III is used only with qualified dividends or capital gain.")
        p3 = part3(filing_status, line12=line6, year=year, **part3_inputs)
        tmt = money(p3["line7"])
    else:
        tmt = _tmt(line6, filing_status, year)
    line10 = money(regular_tax)
    if line10 < 0:
        raise AmtError("Form 6251 line 10 regular tax cannot be negative.")
    line11 = max(Decimal("0"), tmt - line10)
    f = lambda d: f"{d:.2f}"
    out = {"line1": f(line_1), "line2a": f(line_2a), "line4": f(line4), "line5": f(line5),
           "line6": f(line6), "line7": f(tmt), "line9": f(tmt), "line10": f(line10),
           "line11": f(line11), "schedule2.2": f(line11)}
    if p3 is not None:
        out["part3"] = p3
    return out


def _signed_money(name, value):
    v = value if isinstance(value, Decimal) else money(value)
    if not isinstance(v, Decimal):
        raise AmtError(f"Form 6251 {name} must be an exact amount.")
    return v
