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
from taxora.diagnostics import DiagnosticError, make

ZERO = Decimal("0")
TWENTY = Decimal("0.20")


class Form8995AError(DiagnosticError):
    """Backward-compatible structured refusal for unsupported Form 8995-A paths."""


def _refused(line, message, fix):
    raise Form8995AError(make("blocker", "Form 8995-A", line, message, fix))


def _q(x):
    return x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _thresholds(filing_status):
    if filing_status == "mfj":
        return Decimal("394600"), Decimal("100000")
    if filing_status in ("single", "hoh", "mfs"):
        return Decimal("197300"), Decimal("50000")
    _refused("filing status", "Filing status must be single, mfj, hoh or mfs.",
             "Select a supported filing status before calculating Form 8995-A.")


def form8995a(*, trades, taxable_income, filing_status, reit_ptp, reit_ptp_carryforward,
              net_capital_gain_and_qualified_dividends, dpad) -> dict:
    if not trades:
        _refused("2", "At least one trade or business is required.",
                 "Enter at least one reviewed trade or business for Form 8995-A.")
    threshold, phase_range = _thresholds(filing_status)
    ti = money(taxable_income)                                   # line 33
    if money(dpad) != 0:
        _refused("38", "Form 8995-A line 38 (DPAD) is not built.",
                 "Complete the section 199A(g) DPAD workpaper before entering line 38.")
    ncg = money(net_capital_gain_and_qualified_dividends)       # line 34
    if ncg < 0:
        _refused("34", "Form 8995-A line 34 cannot be negative.",
                 "Enter a nonnegative reviewed net capital gain and qualified-dividend amount.")
    reit = money(reit_ptp)                                       # line 28
    reit_cf = money(reit_ptp_carryforward)                       # line 29 (negative if loss)

    components = []
    for t in trades:
        if t.get("sstb"):
            _refused("2", "SSTB trades are not built on Form 8995-A here.",
                     "Complete the SSTB eligibility and limitation workpaper before entering this trade.")
        if money(t.get("patron", "0.00")) != 0:
            _refused("14", "Patron reduction (line 14) is not built.",
                     "Complete the patron-reduction calculation before entering line 14.")
        qbi = money(t["qbi"])
        if qbi < 0:
            _refused("2", "Negative trade QBI loss carryforward is not built on this path.",
                     "Complete the negative-QBI carryforward workpaper before entering this trade.")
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
        components.append(lines)

    line16 = sum((c["15"] for c in components), ZERO)            # line 16 total component
    line27 = line16
    line30 = max(ZERO, reit + reit_cf)                           # line 30
    line31 = _q(line30 * TWENTY)                                 # line 31
    line32 = line27 + line31                                     # line 32
    line35 = max(ZERO, ti - ncg)                                 # line 35
    line36 = _q(line35 * TWENTY)                                 # line 36
    line37 = min(line32, line36)                                 # line 37
    line39 = line37                                              # line 39 (line 38 is zero)
    line40 = min(ZERO, reit + reit_cf)                           # line 40 carryforward (negative)

    f = lambda d: f"{d:.2f}"
    return {
        "components": [{k: f(v) for k, v in c.items()} for c in components],
        "lines": {"16": f(line16), "27": f(line27), "30": f(line30), "31": f(line31),
                  "32": f(line32), "33": f(ti), "35": f(line35), "36": f(line36),
                  "37": f(line37), "39": f(line39), "40": f(line40)},
    }


def review_record(record):
    """Validate a reviewed Form 8995-A record for desktop integration."""
    if not isinstance(record, dict):
        _refused("record", "Form 8995-A review must be an object.", "Provide reviewed Form 8995-A inputs.")
    allowed = {"trades", "taxable_income", "filing_status", "reit_ptp", "reit_ptp_carryforward",
               "net_capital_gain_and_qualified_dividends", "dpad"}
    unknown = set(record) - allowed
    if unknown:
        _refused("record", f"Unsupported Form 8995-A review field {sorted(unknown)[0]}.",
                 "Use only the reviewed Form 8995-A input fields.")
    missing = allowed - set(record)
    if missing:
        _refused("record", f"Missing Form 8995-A review field {sorted(missing)[0]}.",
                 "Provide every reviewed Form 8995-A input field.")
    return form8995a(**record)
