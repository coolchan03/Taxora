"""Connecticut 2025 Form CT-1040 (full-year resident): lines 1-30 and the Schedule 3 property tax credit.

Sources (pinned in data/ct-2025-sources-sha256.json): 2025 CT-1040 (Rev. 12/25) and its instructions, including
the Tax Calculation Schedule (Tables A-E, pages 19-23), the Property Tax Credit Table (page 27) and Schedule CT-EITC
line instructions.
  5 = 1 + 2 - 4; 6 = Tax Calculation Schedule: exemption (A), rates (B), 2% phase-out add-back (C), recapture (D),
  personal credit decimal (E); 11 = property tax paid up to $300 and line 10, reduced by the page 27 decimal;
  12, 14, 16 floor at zero; 20a = 40% of federal EIC plus $250 with a qualifying child; 21, 22, 25, 26, 30.
The schedule is used for every income; the DRS web tax tables (AGI up to $102,000) are not used and can differ by
a few dollars. Whole dollars, 50 cents up.
Refused: unreviewed input, part-year/nonresident (CT-1040NR/PY), unknown status, negative amounts, CT EITC on MFS
(spouse allocation), a second vehicle unless joint, lines 23-24a above line 22.
Entered, not computed: 1, 2, 4 (additions and subtractions, including Social Security and pension worksheets), 7, 9,
13, 15, 18, 19, 20, 20b-d, 27-29. Schedules CT-IT Credit, CT-6251, CT-2210 are not built.
"""
from decimal import Decimal, ROUND_CEILING

from taxora._state_lines import ZERO, gate_inputs, nonneg, signed, status, whole
from taxora.release_scope import require_state_package

_P = "Connecticut CT-1040"
STATUSES = ("single", "mfj", "mfs", "hoh", "widowed")
_GROUP = {"single": "s", "mfs": "f", "mfj": "j", "widowed": "j", "hoh": "h"}
_EXEMPT = {"s": (15000, 30000), "j": (24000, 48000), "f": (12000, 24000), "h": (19000, 38000)}
_RATES = {
    "s": ((0, 0, "0.02"), (10000, 200, "0.045"), (50000, 2000, "0.055"), (100000, 4750, "0.06"),
          (200000, 10750, "0.065"), (250000, 14000, "0.069"), (500000, 31250, "0.0699")),
    "j": ((0, 0, "0.02"), (20000, 400, "0.045"), (100000, 4000, "0.055"), (200000, 9500, "0.06"),
          (400000, 21500, "0.065"), (500000, 28000, "0.069"), (1000000, 62500, "0.0699")),
    "h": ((0, 0, "0.02"), (16000, 320, "0.045"), (80000, 3200, "0.055"), (160000, 7600, "0.06"),
          (320000, 17200, "0.065"), (400000, 22400, "0.069"), (800000, 50000, "0.0699"))}
# add-back: (start, step, amount per step, cap)
_ADDBACK = {"s": (56500, 5000, 25, 250), "j": (100500, 5000, 50, 500), "f": (50250, 2500, 25, 250),
            "h": (78500, 4000, 40, 400)}
# recapture: sum of (start, step, amount per step, cap)
_RECAPTURE = {"s": ((105000, 5000, 25, 250), (200000, 5000, 90, 2700), (500000, 5000, 50, 450)),
              "j": ((210000, 10000, 50, 500), (400000, 10000, 180, 5400), (1000000, 10000, 100, 900)),
              "h": ((168000, 8000, 40, 400), (320000, 8000, 140, 4200), (800000, 8000, 80, 720))}
_HUNDREDTHS = (75, 70, 65, 60, 55, 50, 45, 40, 35, 30, 25, 20, 15, 14, 13, 12, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1, 0)
_CREDIT_BOUNDS = {
    "s": (15000, 18800, 19300, 19800, 20300, 20800, 21300, 21800, 22300, 25000, 25500, 26000, 26500, 31300, 31800,
          32300, 32800, 33300, 60000, 60500, 61000, 61500, 62000, 62500, 63000, 63500, 64000, 64500),
    "j": (24000, 30000, 30500, 31000, 31500, 32000, 32500, 33000, 33500, 40000, 40500, 41000, 41500, 50000, 50500,
          51000, 51500, 52000, 96000, 96500, 97000, 97500, 98000, 98500, 99000, 99500, 100000, 100500),
    "f": (12000, 15000, 15500, 16000, 16500, 17000, 17500, 18000, 18500, 20000, 20500, 21000, 21500, 25000, 25500,
          26000, 26500, 27000, 48000, 48500, 49000, 49500, 50000, 50500, 51000, 51500, 52000, 52500),
    "h": (19000, 24000, 24500, 25000, 25500, 26000, 26500, 27000, 27500, 34000, 34500, 35000, 35500, 44000, 44500,
          45000, 45500, 46000, 74000, 74500, 75000, 75500, 76000, 76500, 77000, 77500, 78000, 78500)}
# property credit: AGI up to start has no reduction, then 0.15 per $10,000 (MFS $5,000) until 1.00
_PROPERTY = {"s": (49500, 10000), "j": (70500, 10000), "f": (35250, 5000), "h": (54500, 10000)}


def _steps(agi, start, step):
    return max(ZERO, ((agi - start) / step).to_integral_value(ROUND_CEILING))


def tax_calculation(*, filing_status, ct_agi):
    """Tax Calculation Schedule lines 2-10 (line 10 is CT-1040 line 6)."""
    require_state_package("CT")
    status(_P, filing_status, STATUSES)
    agi = signed(ct_agi)
    group = _GROUP[filing_status]
    rates = _RATES["s" if group == "f" else group]
    maximum, start = _EXEMPT[group]
    s = {"2": max(ZERO, maximum - 1000 * _steps(agi, start, 1000))}
    s["3"] = max(ZERO, agi - s["2"])
    over, base, rate = [band for band in rates if s["3"] > band[0]][-1] if s["3"] > 0 else rates[0]
    s["4"] = whole(base + (s["3"] - over) * Decimal(rate))
    begin, step, each, cap = _ADDBACK[group]
    s["5"] = min(Decimal(cap), each * _steps(agi, begin, step))
    s["6"] = sum((min(Decimal(c), a * _steps(agi, b, d))
                  for b, d, a, c in _RECAPTURE["s" if group == "f" else group]), ZERO)
    s["7"] = s["4"] + s["5"] + s["6"]
    passed = sum(1 for bound in _CREDIT_BOUNDS[group] if agi > bound)
    s["8"] = Decimal(_HUNDREDTHS[passed - 1]) / 100 if passed else ZERO
    s["9"] = whole(s["7"] * s["8"])
    s["10"] = s["7"] - s["9"]
    return s


def property_tax_credit(*, filing_status, ct_agi, property_tax_paid, tax_before_credit):
    require_state_package("CT")
    status(_P, filing_status, STATUSES)
    agi = signed(ct_agi)
    paid, tax = nonneg(_P, "line 63", property_tax_paid), nonneg(_P, "line 10", tax_before_credit)
    line65 = min(paid, Decimal(300))
    start, step = _PROPERTY[_GROUP[filing_status]]
    reduction = min(Decimal("1.00"), Decimal("0.15") * _steps(agi, start, step))
    return min(line65 - whole(line65 * reduction), tax)


def compute_ct1040(*, filing_status, federal_agi, additions="0", subtractions="0", other_jurisdiction_credit="0",
                   amt="0", residence_property_tax="0", vehicle_tax="0", second_vehicle_tax="0", other_credits="0",
                   use_tax="0", withholding="0", estimated_payments="0", extension_payment="0", federal_eic="0",
                   eitc_qualifying_child=False, other_refundable="0", apply_to_estimates="0", chet="0",
                   charity="0", late_charges="0", part_year_or_nonresident=False, reviewed=False):
    require_state_package("CT")
    gate_inputs(_P, reviewed, part_year_or_nonresident)
    status(_P, filing_status, STATUSES)
    n = lambda label, v: nonneg(_P, "line " + label, v)
    l = {"1": signed(federal_agi), "2": n("2", additions), "4": n("4", subtractions)}
    l["3"] = l["1"] + l["2"]
    l["5"] = l["3"] - l["4"]
    l["6"] = tax_calculation(filing_status=filing_status, ct_agi=str(l["5"]))["10"]
    l["7"] = n("7", other_jurisdiction_credit)
    l["8"] = max(ZERO, l["6"] - l["7"])
    l["9"] = n("9", amt)
    l["10"] = l["8"] + l["9"]
    second = n("62", second_vehicle_tax)
    if second and filing_status not in ("mfj", "widowed"):
        raise ValueError(f"{_P} a second vehicle is only for a joint or surviving spouse return.")
    paid = n("60", residence_property_tax) + n("61", vehicle_tax) + second
    l["11"] = property_tax_credit(filing_status=filing_status, ct_agi=str(l["5"]), property_tax_paid=str(paid),
                                  tax_before_credit=str(l["10"]))
    l["12"] = max(ZERO, l["10"] - l["11"])
    l["13"] = n("13", other_credits)
    l["14"] = max(ZERO, l["12"] - l["13"])
    l["15"] = n("15", use_tax)
    l["16"] = l["17"] = l["14"] + l["15"]
    l["18"], l["19"] = n("18", withholding), n("19", estimated_payments)
    l["20"], l["20b-d"] = n("20", extension_payment), n("20b-d", other_refundable)
    eic = n("20a federal EIC", federal_eic)
    if eic and filing_status == "mfs":
        raise ValueError(f"{_P} the earned income credit for a married separate return is not supported.")
    l["20a"] = whole(eic * Decimal("0.40")) + (250 if eic and eitc_qualifying_child else 0)
    l["21"] = l["18"] + l["19"] + l["20"] + l["20a"] + l["20b-d"]
    l["22"], l["26"] = max(ZERO, l["21"] - l["17"]), max(ZERO, l["17"] - l["21"])
    l["23"], l["24"], l["24a"] = n("23", apply_to_estimates), n("24", chet), n("24a", charity)
    if l["23"] + l["24"] + l["24a"] > l["22"]:
        raise ValueError(f"{_P} lines 23 to 24a cannot exceed the line 22 overpayment.")
    l["25"] = l["22"] - l["23"] - l["24"] - l["24a"]
    l["27-29"] = n("27-29", late_charges)
    l["30"] = l["26"] + l["27-29"]
    return l
