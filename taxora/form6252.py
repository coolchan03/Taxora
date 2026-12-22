"""Form 6252, Installment Sale Income, 2025, and its routing to Form 4797 and Schedule D.

Source: printed 2025 Form 6252 with its instructions on pages 2-4, f6252--2025.pdf
(irs.gov/pub/irs-pdf, sha256 b2d42f31...). The separate i6252 file is not published for 2025; the
form carries its own instructions.
- Part I lines 5-18, Part II lines 19-26, Part III lines 30-37 as printed.
- Line 14: don't file Form 6252 if line 14 is zero or less (report the whole sale on Form 4797,
  Form 8949 or Schedule D); line 24: no installment method for a loss.
- Line 19: "a decimal rounded to at least 4 digits"; this module uses exactly 4, half up.
- Line 25: not more than line 24 (the rest waits for later years); it goes to Form 4797 line 15.
- Line 26 (and 37): business property held more than 1 year to Form 4797 line 4; held 1 year or less,
  or ordinary gain on a noncapital asset, to Form 4797 line 10; capital assets to Schedule D as a
  short- or long-term gain (lines 4 and 11 of the 2025 Schedule D).
- Line 33: the sum of lines 22 and 23.

Part I uses the year-of-sale figures in every year, so line 19 is the year-of-sale percentage. The
recapture on lines 12, 25 and 36 comes from Form 4797 Part III (taxora/form4797_part3.py) and is
entered here. The unrecaptured section 1250 part of line 26 is not split out here: it goes to the
Unrecaptured Section 1250 Gain Worksheet line 4 as a reviewed amount (KNOWN_ISSUES P4). Int cents.

tax_year=2026: f6252--2026.pdf (sha256 efecc62a..., data/irs-2026-pdf-sha256.json). Lines 5-37 are unchanged. Form 4797 line numbers are not printed on the 2026 form and f4797--2026 is not final, so 2026 business routes use keys without Form 4797 line numbers.
"""
from taxora.individual_payroll import WorkpaperError, cents, rate, usd, guided

KINDS = {"capital_short": "schedule_d_line4", "capital_long": "schedule_d_line11",
         "business_long": "form4797_line4", "business_short_or_ordinary": "form4797_line10"}
ROUTE_2026 = {"form4797_line4": "form4797_installment_long_term", "form4797_line10": "form4797_installment_ordinary",
              "form4797_line15": "form4797_installment_recapture"}
PART3_EXCEPTIONS = ("29a", "29b", "29c", "29d", "29e")


def _need(ok, message):
    if not ok:
        raise guided("Form 6252", "Installment sale inputs",
            message,
            "Correct the installment sale entry this message names, then recompute.")


def form6252(*, kind, year_of_sale, line5, line6="0", line8, line9="0", line11="0", line12="0",
             line15="0", line21="0", line23="0", line25="0", related_party=None, tax_year=2025):
    """One sale. related_party: None, or {"second_disposition": bool, "exception": None or "29a".."29e",
    "line30": amount realized on the resale, "line36": ordinary income part of line 35}."""
    _need(tax_year in (2025, 2026), "Form 6252 is built for 2025 and 2026.")
    _need(kind in KINDS, f"kind must be one of {', '.join(KINDS)}.")
    _need(type(year_of_sale) is bool, "year_of_sale must be true or false.")
    v = {k: cents(x) for k, x in (("5", line5), ("6", line6), ("8", line8), ("9", line9), ("11", line11),
                                  ("12", line12), ("15", line15), ("21", line21), ("23", line23),
                                  ("25", line25))}
    _need(v["9"] <= v["8"], "Depreciation (line 9) can't be more than cost (line 8).")
    l7 = v["5"] - v["6"]
    _need(l7 >= 0, "Line 6 can't be more than the selling price on line 5.")
    l10 = v["8"] - v["9"]
    l13 = l10 + v["11"] + v["12"]
    l14 = v["5"] - l13
    _need(l14 > 0, "Line 14 is zero or less: don't file Form 6252; report the whole sale on Form 4797, "
                   "Form 8949 or Schedule D.")
    _need(v["15"] <= l14, "Excluded home gain (line 15) can't be more than line 14.")
    l16 = l14 - v["15"]
    l17 = max(0, v["6"] - l13)
    l18 = l7 + l17
    pct = rate(l16, 10000, l18)                     # line 19 in ten-thousandths
    l20 = l17 if year_of_sale else 0
    l22 = l20 + v["21"]
    l24 = rate(l22 * pct, 1, 10000)
    _need(v["25"] <= l24, "Line 25 can't be more than line 24; carry the rest to later years.")
    l26 = l24 - v["25"]
    lines = {"5": v["5"], "6": v["6"], "7": l7, "8": v["8"], "9": v["9"], "10": l10, "11": v["11"],
             "12": v["12"], "13": l13, "14": l14, "15": v["15"], "16": l16, "17": l17, "18": l18,
             "20": l20, "21": v["21"], "22": l22, "23": v["23"], "24": l24, "25": v["25"], "26": l26}
    out = {k: usd(x) for k, x in lines.items()}
    out["19"] = f"{pct // 10000}.{pct % 10000:04d}"
    gain = l26

    if related_party is not None:
        rp = related_party
        _need(type(rp) is dict and type(rp.get("second_disposition")) is bool,
              "related_party needs second_disposition true or false.")
        exc = rp.get("exception")
        _need(exc is None or exc in PART3_EXCEPTIONS, "exception must be None or one of 29a-29e.")
        if rp["second_disposition"] and exc is None:
            l30, l36 = cents(rp["line30"]), cents(rp.get("line36", "0"))
            l32 = min(l30, l18)
            l33 = l22 + v["23"]
            l34 = max(0, l32 - l33)
            l35 = rate(l34 * pct, 1, 10000)
            _need(l36 <= l35, "Line 36 can't be more than line 35.")
            l37 = l35 - l36
            out.update({"30": usd(l30), "31": usd(l18), "32": usd(l32), "33": usd(l33), "34": usd(l34),
                        "35": usd(l35), "36": usd(l36), "37": usd(l37)})
            gain += l37
            v["25"] += l36
        out["28"] = rp["second_disposition"]
        out["29"] = exc

    routes = {KINDS[kind]: usd(gain), "form4797_line15": usd(v["25"])}
    if tax_year == 2026:
        routes = {ROUTE_2026.get(k, k): x for k, x in routes.items()}
    return {"lines": out, "kind": kind, "tax_year": tax_year, "route": routes}


def route(results):
    """Sum the routed amounts of several Forms 6252 by destination line."""
    years = {r.get("tax_year", 2025) for r in results}
    if len(years) > 1:
        raise guided("Form 6252", "Installment sale inputs", "Forms 6252 for different tax years can't be added.",
                     "Route one tax year at a time.")
    keys = ["schedule_d_line4", "schedule_d_line11", "form4797_line4", "form4797_line10", "form4797_line15"]
    if years == {2026}:
        keys = [ROUTE_2026.get(k, k) for k in keys]
    total = dict.fromkeys(keys, 0)
    for r in results:
        for k, x in r["route"].items():
            total[k] += cents(x)
    return {k: usd(x) for k, x in total.items()}
