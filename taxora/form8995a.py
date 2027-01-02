"""2024 and 2025 Form 8995-A (Qualified Business Income Deduction), Parts II-IV, review-only.

tax_year=2024 (f8995a--2024.pdf, f8995aa--2024.pdf and i8995a--2024.pdf, pinned): the same lines with
thresholds $191,950 ($383,900 married filing jointly) and the same $50,000 / $100,000 phase-in ranges.
Schedules C and D are the same continuous-use revision (December 2022) for both years.

Lines from the printed 2025 Form 8995-A, https://www.irs.gov/pub/irs-prior/f8995a--2025.pdf
(sha256 3362db81b8ef60cfaa93354858c6c92bac16e63984be0805c6479d272a6ec9aa), extracted with pdftotext.
Thresholds printed on lines 21 and 23: $197,300 / $50,000 (single, head of household, MFS) and
$394,600 / $100,000 (married filing jointly). Exact cents.

Schedule A (specified service trades or businesses, Part I), Schedule C (loss netting and
carryforward) and Schedule D (patron reduction) are figured here from the printed schedules
(f8995aa--2025.pdf; f8995ac and f8995ad Rev. December 2022) and the 2025 Instructions for Form
8995-A (i8995a--2025.pdf): the SSTB applicable percentage is 100% less (taxable income less the
threshold) / phase-in range, and applies to QBI, W-2 wages and UBIA; netted losses are apportioned
among trades with positive QBI in proportion to their QBI (the last-cent remainder goes to the last
such trade, my reading since the instructions give no rounding rule); a trade whose adjusted QBI is
zero or less uses zero W-2 wages and UBIA; the patron reduction is the smaller of 9% of the QBI
allocable to qualified cooperative payments or 50% of the W-2 wages allocable to them. Line 38 (DPAD)
is an entered amount capped at line 33 minus line 37. Qualifying surviving spouses use the $197,300
threshold ("all other returns"). Refused: PTP SSTB income (Schedule A Part II) and aggregation
(Schedule B), which stay reviewed inputs. Form 8995 (simplified) remains in
taxora/individual_regular_tax.py.
"""
from taxora.diagnostics import DiagnosticError
from decimal import Decimal, ROUND_HALF_UP
from taxora.money import money
from taxora import provisional_2026, year_rules

ZERO = Decimal("0")
TWENTY = Decimal("0.20")


class Form8995AError(DiagnosticError):
    default_form = 'Form 8995-A'
    default_fix = 'Correct the filing status or trade or business input named in the message, then recalculate.'
    pass


def _q(x):
    return x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


THRESHOLDS = {2024: ("383900", "191950"), 2025: ("394600", "197300")}  # (MFJ, all other returns)


def _thresholds(filing_status, tax_year=2025):
    if tax_year == 2026:
        # Rev. Proc. 2025-32, QBI table gives upper endpoints, not widths.
        limits = year_rules.rules_for(tax_year)["qbi_threshold"]
        if filing_status not in limits:
            raise Form8995AError("Unknown filing status for Form 8995-A.")
        upper = {"mfj": 553500, "mfs": 276775}.get(filing_status, 276750)
        return limits[filing_status], Decimal(upper) - limits[filing_status]
    joint, other = THRESHOLDS[tax_year]
    if filing_status == "mfj":
        return Decimal(joint), Decimal("100000")
    if filing_status in ("single", "hoh", "mfs", "qss"):
        return Decimal(other), Decimal("50000")
    raise Form8995AError("Filing status must be single, mfj, hoh or mfs.")


def _schedule_a(trade, ti, threshold, phase_range):
    """Schedule A Part I: the SSTB applicable percentage of QBI, W-2 wages and UBIA."""
    qbi, w2, ubia = money(trade["qbi"]), money(trade.get("w2", "0.00")), money(trade.get("ubia", "0.00"))
    if not trade.get("sstb"):
        return qbi, w2, ubia, None
    if ti <= threshold:
        pct = Decimal("1")
    elif ti > threshold + phase_range:
        pct = ZERO
    else:
        pct = Decimal("1") - (ti - threshold) / phase_range
    out = (_q(qbi * pct), _q(w2 * pct), _q(ubia * pct))
    return out + ({"9": f"{(Decimal('1') - pct):.6f}", "10": f"{pct:.6f}", "11": f"{out[0]:.2f}",
                   "12": f"{out[1]:.2f}", "13": f"{out[2]:.2f}"},)


def _schedule_c(qbis, carryforward):
    """Schedule C: net losses (and the prior-year carryforward) against positive QBI."""
    line3 = sum((q for q in qbis if q < 0), ZERO) - carryforward
    line4 = sum((q for q in qbis if q > 0), ZERO)
    line5 = min(-line3, line4)
    reductions = [ZERO] * len(qbis)
    positive = [i for i, q in enumerate(qbis) if q > 0]
    left = line5
    for n, i in enumerate(positive):
        share = left if n == len(positive) - 1 else _q(line5 * qbis[i] / line4)
        reductions[i] = share
        left -= share
    adjusted = [max(ZERO, q - r) for q, r in zip(qbis, reductions)]
    line6 = min(ZERO, line3 + line5)
    return adjusted, {"2": -carryforward, "3": line3, "4": line4, "5": line5, "6": line6,
                      "column_b": reductions, "column_c": adjusted}


def form8995a(*, trades, taxable_income, filing_status, reit_ptp, reit_ptp_carryforward,
              net_capital_gain_and_qualified_dividends, dpad, qbi_loss_carryforward="0.00",
              tax_year=2025, qbi_loss_carryforward_active=None) -> dict:
    """Form 8995-A (2024 or 2025 rules). Each trade: qbi (signed), w2, ubia, sstb (bool), and for a cooperative
    patron patron_qbi / patron_w2 (Schedule D lines 2 and 4). `qbi_loss_carryforward` is the prior-year
    qualified business net loss carryforward entered as a positive amount (Schedule C line 2).
    `qbi_loss_carryforward_active` is its part from businesses the owner materially participated in, in cents (2026).
    `dpad` is the cooperative's section 199A(g) amount for line 38.
    Tax year 2026 uses the 2026 thresholds with PROVISIONAL 2025 form mechanics (owner direction
    2026-12-25). The result is marked ``provisional_2026`` and must be changed when the final 2026
    Form 8995-A and instructions are posted. Any other tax year is refused."""
    if type(tax_year) is not int or (tax_year not in THRESHOLDS and tax_year != 2026):
        raise Form8995AError(
            f"Form 8995-A for {tax_year} is not built: the {tax_year} Form 8995-A and its instructions are not "
            "pinned in data/. Use the simplified Form 8995 only if taxable income is at or under the year's "
            "threshold and there are no cooperative amounts; otherwise enter the QBI deduction as reviewed input.")
    if not trades and not money(reit_ptp):
        raise Form8995AError("At least one trade or business, or REIT dividends, is required.")
    threshold, phase_range = _thresholds(filing_status, tax_year)
    ti = money(taxable_income)                                   # line 33
    dpad_in = money(dpad)
    if dpad_in < 0:
        raise Form8995AError("Line 38 (DPAD) cannot be negative.")
    ncg = money(net_capital_gain_and_qualified_dividends)       # line 34
    if ncg < 0:
        raise Form8995AError("Line 34 cannot be negative.")
    reit = money(reit_ptp)                                       # line 28
    reit_cf = money(reit_ptp_carryforward)                       # line 29 (negative if loss)
    carry = money(qbi_loss_carryforward)
    if carry < 0:
        raise Form8995AError("Enter the qualified business loss carryforward as a positive amount.")

    sched_a, prepared = [], []
    for t in trades:
        if money(t.get("patron", "0.00")) != 0:
            raise Form8995AError("Give the patron reduction as patron_qbi and patron_w2 (Schedule D lines 2 and 4).")
        qbi, w2, ubia, a_lines = _schedule_a(t, ti, threshold, phase_range)
        sched_a.append(a_lines)
        prepared.append((qbi, w2, ubia, t))
    qbis = [p[0] for p in prepared]
    netting = any(q < 0 for q in qbis) or carry > 0
    sched_c = None
    if netting:
        adjusted, sched_c = _schedule_c(qbis, carry)
    else:
        adjusted = qbis

    components = []
    phase_in = []
    for index, ((qbi_raw, w2, ubia, t), qbi) in enumerate(zip(prepared, adjusted)):
        if qbi <= 0:
            w2 = ubia = ZERO                                     # i8995a: no W-2 wages or UBIA
        line2 = qbi
        line3 = _q(line2 * TWENTY)
        if ti <= threshold:                                      # skip lines 4-12
            line13 = line3
            lines = {"2": line2, "3": line3, "13": line13}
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
                # Keep the ratio unrounded for line 25. Line 24 displays percent.
                phase_in.append({"trade_index": index, "lines": {
                    "17": f"{line17:.2f}", "18": f"{line18:.2f}", "19": f"{line19:.2f}",
                    "20": f"{line20:.2f}", "21": f"{threshold:.2f}", "22": f"{line22:.2f}",
                    "23": f"{phase_range:.2f}", "24": f"{line24 * 100:.6f}%",
                    "25": f"{line25:.2f}", "26": f"{line26:.2f}"}})
            line13 = max(line11, line12)
            lines = {"2": line2, "3": line3, "4": line4, "5": line5, "6": line6, "7": line7,
                     "8": line8, "9": line9, "10": line10, "11": line11, "12": line12,
                     "13": line13}
        pq, pw = money(t.get("patron_qbi", "0.00")), money(t.get("patron_w2", "0.00"))
        if pq < 0 or pw < 0:
            raise Form8995AError("Schedule D amounts cannot be negative.")
        line14 = min(_q(pq * Decimal("0.09")), _q(pw * Decimal("0.50")))   # Schedule D line 6
        lines["14"] = line14
        lines["15"] = lines["13"] - line14
        components.append(lines)

    line16 = sum((c["15"] for c in components), ZERO)            # line 16 total component
    line27 = line16
    line30 = max(ZERO, reit + reit_cf)                           # line 30
    line31 = _q(line30 * TWENTY)                                 # line 31
    line32 = line27 + line31                                     # line 32
    line35 = max(ZERO, ti - ncg)                                 # line 35
    line36 = _q(line35 * TWENTY)                                 # line 36
    line37 = min(line32, line36)                                 # line 37
    line38 = min(dpad_in, max(ZERO, ti - line37))                # line 38, capped at line 33 - 37
    line39 = line37 + line38                                     # line 39
    line40 = min(ZERO, reit + reit_cf)                           # line 40 carryforward (negative)

    f = lambda d: f"{d:.2f}"
    result = {
        "part_iii": phase_in,
        "components": [{k: f(v) for k, v in c.items()} for c in components],
        "lines": {"16": f(line16), "27": f(line27), "28": f(reit), "30": f(line30), "31": f(line31),
                  "32": f(line32), "33": f(ti), "34": f(ncg), "35": f(line35), "36": f(line36),
                  "37": f(line37), "38": f(line38), "39": f(line39), "40": f(line40)},
        "schedule_a": sched_a,
        "schedule_c": None if sched_c is None else {
            k: ([f(x) for x in v] if isinstance(v, list) else f(v)) for k, v in sched_c.items()},
        "qbi_net_loss_carryforward": f(-sched_c["6"]) if sched_c else "0.00",
    }
    result["tax_year"] = tax_year
    result["threshold"], result["phase_in_range"] = f(threshold), f(phase_range)
    if tax_year == 2026:
        result = provisional_2026.mark(result, "f8995a")
        from taxora.deductions_2026 import active_income, minimum
        active = active_income([p[3] for p in prepared], [int(q * 100) for q in qbis], int(carry * 100),
                               qbi_loss_carryforward_active)
        info = minimum(int(line39 * 100), active)
        result["minimum_2026"] = info
        result["threshold_tax_year"] = 2026
        # 2026 draft Part IV. Preserve the 2024/2025 positions for prior years.
        lines = result["lines"]
        lines["42"] = lines.pop("40")
        if info["minimum"] is not None:
            lines["40"] = info["minimum"]
        lines["41"] = info["deduction"]
    return result
