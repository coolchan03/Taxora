"""2025 Form 8995-A (Qualified Business Income Deduction), Parts II-IV, review-only.

Lines from the printed 2025 Form 8995-A, https://www.irs.gov/pub/irs-prior/f8995a--2025.pdf
(sha256 3362db81b8ef60cfaa93354858c6c92bac16e63984be0805c6479d272a6ec9aa), extracted with pdftotext.
Thresholds printed on lines 21 and 23: $197,300 / $50,000 (single, head of household, MFS) and
$394,600 / $100,000 (married filing jointly). Exact cents.

Refused, not built: specified service trade or business (SSTB) status, patron reduction (line 14),
DPAD under section 199A(g) (line 38), and negative trade QBI (loss carryforward) on this path.
Form 8995 (simplified) remains in taxora/individual_regular_tax.py for taxable income at or below
the threshold.
"""
from decimal import Decimal, ROUND_HALF_UP
from taxora.money import money

ZERO = Decimal("0")
TWENTY = Decimal("0.20")


class Form8995AError(ValueError):
    pass


def _q(x):
    return x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _thresholds(filing_status):
    if filing_status == "mfj":
        return Decimal("394600"), Decimal("100000")
    if filing_status in ("single", "hoh", "mfs"):
        return Decimal("197300"), Decimal("50000")
    raise Form8995AError("Filing status must be single, mfj, hoh or mfs.")


def form8995a(*, trades, taxable_income, filing_status, reit_ptp, reit_ptp_carryforward,
              net_capital_gain_and_qualified_dividends, dpad) -> dict:
    if not trades:
        raise Form8995AError("At least one trade or business is required.")
    threshold, phase_range = _thresholds(filing_status)
    ti = money(taxable_income)                                   # line 33
    line38_input = money(dpad)                                   # line 38 input (cooperative DPAD)
    if line38_input < 0:
        raise Form8995AError("Form 8995-A line 38 cannot be negative.")
    ncg = money(net_capital_gain_and_qualified_dividends)       # line 34
    if ncg < 0:
        raise Form8995AError("Line 34 cannot be negative.")
    reit = money(reit_ptp)                                       # line 28
    reit_cf = money(reit_ptp_carryforward)                       # line 29 (negative if loss)

    components = []
    patrons = []
    for t in trades:
        if t.get("sstb"):
            raise Form8995AError("SSTB trades are not built on Form 8995-A here.")
        qbi = money(t["qbi"])
        if qbi < 0:
            raise Form8995AError("Negative trade QBI (loss carryforward) is not built on this path.")
        w2 = money(t.get("w2", "0.00"))
        ubia = money(t.get("ubia", "0.00"))
        line2 = qbi
        line3 = _q(line2 * TWENTY)
        if ti <= threshold:                                      # skip lines 4-12
            line13 = line3
            lines = {"2": line2, "3": line3, "13": line13, "15": line13}
        else:
            line4 = w2
            line5 = _q(line4 * Decimal("0.50"))
            line6 = _q(line4 * Decimal("0.25"))
            line7 = ubia
            line8 = _q(line7 * Decimal("0.025"))
            line9 = line6 + line8
            line10 = max(line5, line9)
            line11 = min(line3, line10)
            line12 = ZERO
            if ti <= threshold + phase_range and line10 < line3:     # Part III phase-in
                line17 = line3
                line18 = line10
                line19 = line17 - line18
                line20 = ti
                line22 = line20 - threshold
                line24 = line22 / phase_range
                line25 = _q(line19 * line24)
                line26 = line17 - line25
                line12 = line26
            line13 = max(line11, line12)
            lines = {"2": line2, "3": line3, "4": line4, "5": line5, "6": line6, "7": line7,
                     "8": line8, "9": line9, "10": line10, "11": line11, "12": line12,
                     "13": line13, "15": line13}
        patron = _patron_reduction(t, qbi, w2)                   # Schedule D line 6 -> line 14
        lines["14"] = patron["line6"]
        lines["15"] = max(ZERO, lines["13"] - patron["line6"])   # line 15 = line 13 minus line 14
        patrons.append(patron)
        components.append(lines)

    line16 = sum((c["15"] for c in components), ZERO)            # line 16 total component
    line27 = line16
    line30 = max(ZERO, reit + reit_cf)                           # line 30
    line31 = _q(line30 * TWENTY)                                 # line 31
    line32 = line27 + line31                                     # line 32
    line35 = max(ZERO, ti - ncg)                                 # line 35
    line36 = _q(line35 * TWENTY)                                 # line 36
    line37 = min(line32, line36)                                 # line 37
    # Line 38: DPAD allocated from an agricultural or horticultural cooperative, not more than line 33
    # minus line 37 (f8995a--2025.pdf line 38). The amount itself is a caller input; its Schedule D
    # source is not in references (see WORKER_QUEUE.md).
    line38 = min(line38_input, max(ZERO, ti - line37))
    line39 = line37 + line38                                     # line 39 = lines 37 and 38
    line40 = min(ZERO, reit + reit_cf)                           # line 40 carryforward (negative)

    f = lambda d: f"{d:.2f}"
    return {
        "components": [{k: f(v) for k, v in c.items()} for c in components],
        "schedule_d": [{k: (f(v) if isinstance(v, Decimal) else v) for k, v in p.items()} for p in patrons],
        "lines": {"16": f(line16), "27": f(line27), "30": f(line30), "31": f(line31),
                  "32": f(line32), "33": f(ti), "35": f(line35), "36": f(line36),
                  "37": f(line37), "38": f(line38), "39": f(line39), "40": f(line40)},
    }


def _patron_reduction(t, qbi, w2):
    """Form 8995-A Schedule D (Rev. 12-2022), patron reduction for one trade.

    Line 2: QBI allocable to qualified payments received from the cooperative (patron_qbi).
    Line 3: 9% of line 2. Line 4: W-2 wages allocable to those payments (patron_w2).
    Line 5: 50% of line 4. Line 6: smaller of line 3 or line 5; carried to Form 8995-A line 14.
    Source: references/federal/irs/2025/f8995ad--2025.pdf (sha256 993afb44...).
    Both inputs are required when the trade has any patron payments; none are inferred.
    """
    if "patron" in t and money(t["patron"]) != 0:
        raise Form8995AError("Enter patron QBI and W-2 wages on Schedule D, not a patron reduction amount.")
    if "patron_qbi" not in t:
        p2 = ZERO
        if "patron_w2" in t and money(t["patron_w2"]) != 0:
            raise Form8995AError("Schedule D line 4 requires line 2 (patron QBI).")
        return {"line2": "0.00", "line3": "0.00", "line4": "0.00", "line5": "0.00", "line6": ZERO}
    p2 = money(t["patron_qbi"])
    if p2 < 0:
        raise Form8995AError("Schedule D line 2 cannot be negative.")
    if p2 > qbi:
        raise Form8995AError("Schedule D line 2 cannot exceed the trade's QBI.")
    if "patron_w2" not in t:
        raise Form8995AError("Schedule D line 4 (allocable W-2 wages) is required with patron QBI.")
    p4 = money(t["patron_w2"])
    if p4 < 0 or p4 > w2:
        raise Form8995AError("Schedule D line 4 must be between zero and the trade's W-2 wages.")
    p3 = _q(p2 * Decimal("0.09"))
    p5 = _q(p4 * Decimal("0.50"))
    p6 = min(p3, p5)
    f = lambda d: f"{d:.2f}"
    return {"line2": f(p2), "line3": f(p3), "line4": f(p4), "line5": f(p5), "line6": p6}
