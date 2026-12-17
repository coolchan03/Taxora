"""Schedule 8812 (Form 1040) helper worksheets, 2025: Credit Limit Worksheet A (line 13), Credit
Limit Worksheet B and the Earned Income Worksheet (line 18a and Worksheet B line 3).

Source: 2025 Instructions for Schedule 8812 (Form 1040), i1040s8--2025.pdf, irs.gov/pub/irs-prior,
sha256 bb9788cdf068... (dated Jan 23, 2026), pages 3-7.

- Worksheet A: line 1 is Form 1040 line 18; line 2 adds Schedule 3 lines 1, 2, 3, 4, 5b, 6d, 6f, 6l
  and 6m; line 4 is Worksheet B's last line (zero when Worksheet B isn't used); line 5 = 3 - 4.
- Worksheet B is used only when the return claims Form 8396, Form 8839, Form 5695 Part I or Form
  8859, no Form 2555 is filed, and Schedule 8812 line 4 is more than zero. Line 14 is the amount those
  credits' own forms use as their limit; line 15 (Schedule 3 lines 5a, 6c, 6g and 6h) goes to
  Worksheet A line 4.
- Earned Income Worksheet lines 1a-7, with the optional farm method cap on line 2e.

Refused: the Additional Medicare Tax and RRTA Tax Worksheet path for Worksheet B line 7, and bona fide
residents of Puerto Rico. Money is int cents; the one product (15%) is rounded half up to the cent.
"""
from taxora.individual_payroll import WorkpaperError, cents, rate, usd

ACTC_PER_CHILD = 170_000            # $1,700 (Worksheet B line 2)
EARNED_FLOOR = 250_000              # $2,500 (Worksheet B line 4)
THREE_CHILD_ACTC = 510_000          # $5,100 (Worksheet B line 6)
LIMIT_A_LINES = ("1", "2", "3", "4", "5b", "6d", "6f", "6l", "6m")
LIMIT_B_LINES = ("5a", "6c", "6g", "6h")


def _need(ok, message):
    if not ok:
        raise WorkpaperError(message)


def _sched3(raw, allowed):
    _need(type(raw) is dict, "Schedule 3 amounts must be a mapping of line to amount.")
    for k in raw:
        _need(k in allowed, f"Schedule 3 line {k} does not belong on this worksheet line.")
    return {k: cents(raw.get(k, "0")) for k in allowed}


def earned_income_worksheet(*, form1040_line1z, nontaxable_combat_pay="0", statutory_employee="0",
                            business_profit="0", farm_profit="0", farm_optional_line15=None,
                            medicaid_waiver_not_included="0", schedule1_line15="0"):
    """Earned Income Worksheet (Schedule 8812 instructions, 2025). Business and farm amounts are
    signed (line 2b Schedule C line 31 and K-1 box 14 code A; line 2c Schedule F line 34 and farm
    K-1 amounts). `farm_optional_line15` is Schedule SE line 15 when the farm optional method was used."""
    l = {"1a": cents(form1040_line1z), "1b": cents(nontaxable_combat_pay), "2a": cents(statutory_employee),
         "2b": cents(business_profit, True), "2c": cents(farm_profit, True)}
    if farm_optional_line15 is None:
        l["2e"] = l["2c"]
    else:
        l["2d"] = cents(farm_optional_line15)
        l["2e"] = min(l["2c"], l["2d"]) if l["2c"] > 0 else l["2c"]
    l["3"] = l["1a"] + l["1b"] + l["2a"] + l["2b"] + l["2e"]
    if l["3"] <= 0:
        out = {k: usd(v) for k, v in l.items()}
        out["7"] = usd(0)
        return 0, out
    l["4"] = cents(medicaid_waiver_not_included)
    l["5"] = cents(schedule1_line15)
    l["6"] = l["4"] + l["5"]
    l["7"] = l["3"] - l["6"]
    return l["7"], {k: usd(v) for k, v in l.items()}


def credit_limit_worksheet_b(*, line12_8812, ctc_children, earned_income, ss_medicare_withheld,
                             schedule1_line15="0", schedule2_5="0", schedule2_6="0", schedule2_13="0",
                             form1040_27a="0", schedule3_11="0", schedule3=None,
                             additional_medicare_or_rrta=False, puerto_rico_resident=False,
                             form2555=False):
    """Credit Limit Worksheet B (2025). `earned_income` is Earned Income Worksheet line 7 (int cents
    or a money string). Returns (line 15 for Worksheet A line 4, lines)."""
    _need(not form2555, "Credit Limit Worksheet B isn't used with Form 2555.")
    _need(type(ctc_children) is int and ctc_children > 0,
          "Credit Limit Worksheet B is used only when Schedule 8812 line 4 is more than zero.")
    _need(not additional_medicare_or_rrta,
          "Line 7 needs the Additional Medicare Tax and RRTA Tax Worksheet; not built.")
    _need(not puerto_rico_resident, "Bona fide residents of Puerto Rico are not built.")
    l = {"1": cents(line12_8812), "2": ctc_children * ACTC_PER_CHILD,
         "3": earned_income if type(earned_income) is int else cents(earned_income)}
    l["4"] = max(0, l["3"] - EARNED_FLOOR)
    l["5"] = rate(l["4"], 15, 100)
    skipped = []
    if l["2"] >= THREE_CHILD_ACTC and l["5"] < l["1"]:
        l["7"] = cents(ss_medicare_withheld)
        l["8"] = sum(cents(x) for x in (schedule1_line15, schedule2_5, schedule2_6, schedule2_13))
        l["9"] = l["7"] + l["8"]
        l["10"] = cents(form1040_27a) + cents(schedule3_11)
        l["11"] = max(0, l["9"] - l["10"])
    else:
        skipped = ["7", "8", "9", "10"]
        l["11"] = 0
    l["12"] = max(l["5"], l["11"])
    l["13"] = min(l["2"], l["12"])
    l["14"] = 0 if l["13"] > l["1"] else l["1"] - l["13"]
    s3 = _sched3(schedule3 or {}, LIMIT_B_LINES)
    l["15"] = sum(s3.values())
    return l["15"], {"lines": {k: usd(v) for k, v in l.items()}, "skipped_lines": skipped,
                     "limit_for_8396_8839_5695_8859": usd(l["14"])}


def credit_limit_worksheet_a(*, form1040_line18, schedule3=None, worksheet_b_line15=0):
    """Credit Limit Worksheet A (2025). Line 5 goes to Schedule 8812 line 13."""
    l = {"1": cents(form1040_line18)}
    s3 = _sched3(schedule3 or {}, LIMIT_A_LINES)
    l["2"] = sum(s3.values())
    l["3"] = l["1"] - l["2"]
    _need(l["3"] >= 0, "Schedule 3 credits on Worksheet A line 2 can't be more than Form 1040 line 18.")
    l["4"] = worksheet_b_line15 if type(worksheet_b_line15) is int else cents(worksheet_b_line15)
    l["5"] = max(0, l["3"] - l["4"])
    return l["5"], {k: usd(v) for k, v in l.items()}
