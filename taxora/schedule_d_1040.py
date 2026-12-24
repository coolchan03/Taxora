"""2024 and 2025 Schedule D (Form 1040) lines 1a-22 with the line 18 and line 19 worksheets.

tax_year=2024 (f1040sd--2024.pdf, i1040sd--2024.pdf, pinned): the same lines, worksheets and
$3,000 / $1,500 loss limit; Form 8949 has boxes A-F only; prior_year holds the 2023 inputs to the
carryover worksheet, which has the same 13 steps as the 2025 one.

Sources: 2025 Schedule D (Form 1040) and its 2025 instructions,
https://www.irs.gov/pub/irs-prior/i1040sd--2025.pdf (sha256 650643a6...):
- Form 8949 boxes A-L to lines 1b, 2, 3, 8b, 9, 10 (taxora/form8949.py);
- lines 6 and 14 from the Capital Loss Carryover Worksheet (taxora/capital_loss_carryover.py), or the
  reviewed carryover amounts;
- line 18 from the 28% Rate Gain Worksheet (page 11), line 19 from the Unrecaptured Section 1250
  Gain Worksheet (page 12);
- line 21: the smaller of the line 16 loss or $3,000 ($1,500 married filing separately);
- line 22 / Form 1040 line 16: Schedule D Tax Worksheet when line 18 or 19 is more than zero and
  lines 15 and 16 are gains; otherwise the Qualified Dividends and Capital Gain Tax Worksheet.

Amounts are exact decimal strings in, two-decimal strings out. Leaf amounts from Forms 4797, 6252,
4684, 6781, 8824, 2439, 1099-DIV and Schedules K-1 are reviewed inputs here. Calculation only.
"""
from __future__ import annotations

from .capital_loss_carryover import carryover_2025
from .form8949 import LONG, schedule_d_totals
from .individual_payroll import WorkpaperError, cents, usd, guided

STATUSES = ("single", "mfj", "mfs", "hoh", "qss")
SECTION_1202_SHARE = {50: (1, 1), 60: (2, 3), 75: (1, 3), 100: (0, 1)}


def need(ok, msg):
    if not ok:
        raise guided("Schedule D (Form 1040)", "Lines 1a to 22",
            msg,
            "Correct the Schedule D entry this message names, then recompute.")


def _pos(name, v):
    n = cents(v, True)
    need(n >= 0, f"{name} must be zero or more.")
    return n


def rate_gain_28(rows, *, other_collectibles="0", reported_collectibles="0", line14_carryover=0, line7=0):
    """28% Rate Gain Worksheet lines 1-7 (Schedule D line 18). Amounts in cents."""
    l1 = l2 = 0
    for r in rows:
        long = r.get("box") in LONG
        if r.get("collectible"):
            need(long, "Collectibles gain belongs in Form 8949 Part II (held more than 1 year).")
            l1 += cents(r["proceeds"]) - cents(r["cost"]) + cents(r["adjustment"], True)
        pct = r.get("section_1202_exclusion_pct")
        if pct is not None:
            need(long and r.get("code", "").find("Q") >= 0, "A section 1202 exclusion needs code Q in Part II.")
            need(pct in SECTION_1202_SHARE, "Section 1202 exclusion must be 50, 60, 75 or 100 percent.")
            num, den = SECTION_1202_SHARE[pct]
            excl = -cents(r["adjustment"], True)
            need(excl >= 0, "The section 1202 exclusion is a negative column (g) amount.")
            l2 += (2 * excl * num + den) // (2 * den)   # half up to the cent
    l3 = cents(other_collectibles, True)
    l4 = _pos("28% worksheet line 4", reported_collectibles)
    l5 = -line14_carryover
    l6 = min(0, line7)
    l7 = max(0, l1 + l2 + l3 + l4 + l5 + l6)
    return {"1": l1, "2": l2, "3": l3, "4": l4, "5": l5, "6": l6, "7": l7}


def unrecaptured_1250(*, properties=(), form6252_line4="0", k1_partnership_scorp="0", form4797_line7="0",
                      form4797_line8="0", partnership_interest="0", reported_other="0", non_4797="0",
                      line14_28pct=0, line7=0, line14_carryover=0):
    """Unrecaptured Section 1250 Gain Worksheet lines 1-18 (Schedule D line 19). Amounts in cents.

    properties: one dict per Form 4797 Part III section 1250 property entered in Part I, with
    'line22' (depreciation), 'line24' (total gain) and 'line26g' (section 1250 recapture).
    """
    l = {}
    gain7 = cents(form4797_line7, True)
    if gain7 > 0:
        l3 = 0
        for p in properties:
            need(set(p) == {"line22", "line24", "line26g"}, "Each property needs Form 4797 lines 22, 24 and 26g.")
            l3 += max(0, min(_pos("Form 4797 line 22", p["line22"]), _pos("Form 4797 line 24", p["line24"]))
                      - _pos("Form 4797 line 26g", p["line26g"]))
        l["3"] = l3
        l["4"] = _pos("1250 worksheet line 4", form6252_line4)
        l["5"] = _pos("1250 worksheet line 5", k1_partnership_scorp)
        l["6"] = l["3"] + l["4"] + l["5"]
        l["7"] = min(l["6"], gain7)
        l["8"] = _pos("Form 4797 line 8", form4797_line8)
        l["9"] = max(0, l["7"] - l["8"])
    else:
        need(not properties, "Lines 1-9 apply only with a gain on Form 4797 line 7.")
        l["9"] = 0
    l["10"] = _pos("1250 worksheet line 10", partnership_interest)
    l["11"] = _pos("1250 worksheet line 11", reported_other)
    l["12"] = _pos("1250 worksheet line 12", non_4797)
    l["13"] = l["9"] + l["10"] + l["11"] + l["12"]
    l["14"] = line14_28pct
    l["15"] = min(0, line7)
    l["16"] = -line14_carryover
    combined = l["14"] + l["15"] + l["16"]
    l["17"] = -combined if combined < 0 else 0
    l["18"] = max(0, l["13"] - l["17"])
    return l


def schedule_d(*, filing_status, rows=(), line1a="0", line4="0", line5="0", line8a="0", line11="0",
               line12="0", line13="0", carryover=None, prior_year=None, rate_28=None, section_1250=None,
               qualified_dividends="0", tax_year=2025):
    """Schedule D lines 1a-22 and Form 1040 line 7a.

    carryover: {"line6": positive short-term carryover, "line14": positive long-term carryover}, or
    prior_year: the 2024 inputs to the Capital Loss Carryover Worksheet (see carryover_2025). Not both.
    """
    need(filing_status in STATUSES, "Unsupported filing status.")
    need(tax_year in (2024, 2025), "This Schedule D is built for 2024 and 2025.")
    need(not (carryover and prior_year), "Give the carryover or the 2024 worksheet inputs, not both.")
    if prior_year:
        carryover = carryover_2025(**prior_year)
    carryover = carryover or {"line6": "0", "line14": "0"}
    need(set(carryover) == {"line6", "line14"}, "Carryover needs line6 and line14.")
    c6 = _pos("Schedule D line 6", carryover["line6"])
    c14 = _pos("Schedule D line 14", carryover["line14"])
    rows = list(rows)
    for r in rows:
        if r.get("collectible") or r.get("section_1202_exclusion_pct") is not None:
            need(r.get("box") in LONG, "Collectibles and section 1202 gain belong in Form 8949 Part II.")
    t = schedule_d_totals(rows, line1a=line1a, line4=line4, line5=line5, line6=usd(-c6), line8a=line8a,
                          line11=line11, line12=line12, line13=_check13(line13), line14=usd(-c14), tax_year=tax_year)
    l7, l15, l16 = (cents(t["schedule_d_7"], True), cents(t["schedule_d_15"], True),
                    cents(t["schedule_d_16"], True))
    lines = {k: cents(v, True) for k, v in t["lines"].items()}
    lines.update({"1a": cents(line1a, True), "4": cents(line4, True), "5": cents(line5, True), "6": -c6,
                  "7": l7, "8a": cents(line8a, True), "11": cents(line11, True), "12": cents(line12, True),
                  "13": cents(line13, True), "14": -c14, "15": l15, "16": l16})
    out = {"lines": None, "worksheets": {}, "questions": {}}
    loss_limit = 150000 if filing_status == "mfs" else 300000
    if l16 > 0:
        both_gains = l15 > 0
        out["questions"]["17"] = "yes" if both_gains else "no"
        if both_gains:
            r28 = rate_gain_28(rows, line14_carryover=c14, line7=l7, **(rate_28 or {}))
            u = unrecaptured_1250(line14_28pct=r28["1"] + r28["2"] + r28["3"] + r28["4"], line7=l7,
                                  line14_carryover=c14, **(section_1250 or {}))
            lines["18"], lines["19"] = r28["7"], u["18"]
            need(lines["18"] + lines["19"] <= l16, "Lines 18 and 19 together can't be more than line 16.")
            out["worksheets"] = {"28_rate_gain": {k: usd(v) for k, v in r28.items()},
                                 "unrecaptured_1250": {k: usd(v) for k, v in u.items()}}
            out["questions"]["20"] = "yes" if not lines["18"] and not lines["19"] else "no"
        else:
            need(not rate_28 and not section_1250, "Lines 18-19 apply only when lines 15 and 16 are gains.")
        seven = l16
    else:
        need(not rate_28 and not section_1250, "Lines 18-19 apply only when line 16 is a gain.")
        if l16 < 0:
            lines["21"] = -min(-l16, loss_limit)
            out["questions"]["22"] = "yes" if cents(qualified_dividends) else "no"
        seven = lines.get("21", 0)
    line16_method = ("schedule_d_tax_worksheet" if lines.get("18", 0) or lines.get("19", 0)
                     else "qdcgt_worksheet" if (l15 > 0 and l16 > 0) or cents(qualified_dividends)
                     else "tax_table_or_tcw")
    out["lines"] = {k: usd(v) for k, v in lines.items()}
    out["1040_line_candidates"] = {"7a": usd(seven)}
    out["line16_method"] = line16_method
    out["capital_inputs"] = {"mode": "schedule_d", "1040_7a": usd(seven), "schedule_d_7": usd(l7),
                             "schedule_d_15": usd(l15), "schedule_d_16": usd(l16),
                             "schedule_d_18": usd(lines.get("18", 0)), "schedule_d_19": usd(lines.get("19", 0))}
    out["carryover_used"] = {"line6": usd(c6), "line14": usd(c14)}
    return out


def _check13(v):
    _pos("Schedule D line 13", v)
    return v
