"""Maryland 2025 Form 502 (full-year resident) with local income tax.

Sources (pinned in data/md-2025-sources-sha256.json): 502.pdf (COM/RAD-009 10/25) and the 2025 resident booklet.
Whole dollars (booklet: fifty cents and above round up).
  7 = 1 + 6; 16 = 7 - 15; 18 = 16 - 17; 20 = 18 - 19 (not below zero).
  17 standard $3,350 (single, married separate, dependent) or $6,700 (joint, head of household, surviving spouse); or
  itemized: federal Schedule A total - state and local income taxes - phaseout (Worksheet 14A: 7.5% of federal AGI over
  $200,000, $100,000 married filing separately).
  19 (Instruction 10, chart 10A): per exemption $3,200 (single/MFS: $1,600 above $100,000, $800 above $125,000, zero above
  $150,000; joint/HOH/widow: $1,600 above $150,000, $800 above $175,000, zero above $200,000); plus $1,000 per
  65-or-older or blind box. Dependent taxpayers claim no exemption.
  21: under $100,000 the 2025 Maryland tax table ($50 rows at the midpoint; rows 0-50, 50-75, 75-100), else Schedule I
  or II. The formula reproduces the printed table rows (checked 2026-12-22).
  21b 2% of line 20a net capital gain when federal AGI exceeds $350,000. 28 local tax: county rate x line 20; Anne Arundel
  is graduated (table midpoint under $100,000); Frederick is one rate for the whole amount, chosen by bracket.
Refused: part-year and nonresident, spouses in different jurisdictions, unreviewed input, unknown status or county,
line 20a when federal AGI is $350,000 or less.
Entered, not computed: lines 2-6 additions, 8-15 subtractions (pension, two-income, Social Security, 502SU), earned
income and poverty level credits (state and local), 502CR, 502CG, contributions, penalties.
Not built: those worksheets and forms, Form 505 and 515.
"""
from decimal import Decimal

from taxora.release_scope import require_state_package
from taxora.whole_dollars import ZERO, amount, check_common, count, signed, whole

STATUSES = ("single", "mfj", "mfs", "hoh", "widowed", "dependent")
WIDE = ("mfj", "hoh", "widowed")
LOCAL_RATES = {
    "baltimore_city": "0.0320", "allegany": "0.0303", "baltimore": "0.0320", "calvert": "0.0320", "caroline": "0.0320",
    "carroll": "0.0303", "cecil": "0.0274", "charles": "0.0303", "dorchester": "0.0330", "garrett": "0.0265",
    "harford": "0.0306", "howard": "0.0320", "kent": "0.0320", "montgomery": "0.0320", "prince_georges": "0.0320",
    "queen_annes": "0.0320", "st_marys": "0.0320", "somerset": "0.0320", "talbot": "0.0240", "washington": "0.0295",
    "wicomico": "0.0320", "worcester": "0.0225"}
GRADUATED = ("anne_arundel", "frederick")
# (over, tax at the floor, rate): Tax Rate Schedules I and II
SCHEDULE_I = ((1000000, "58385", "0.065"), (500000, "27135", "0.0625"), (250000, "12760", "0.0575"),
              (150000, "7260", "0.055"), (125000, "5947.50", "0.0525"), (100000, "4697.50", "0.05"),
              (3000, "90", "0.0475"), (2000, "50", "0.04"), (1000, "20", "0.03"), (0, "0", "0.02"))
SCHEDULE_II = ((1200000, "69822.50", "0.065"), (600000, "32322.50", "0.0625"), (300000, "15072.50", "0.0575"),
               (225000, "10947.50", "0.055"), (175000, "8322.50", "0.0525"), (150000, "7072.50", "0.05"),
               (3000, "90", "0.0475"), (2000, "50", "0.04"), (1000, "20", "0.03"), (0, "0", "0.02"))


def _status(filing_status):
    if filing_status not in STATUSES:
        raise ValueError("Maryland 502 filing status must be one of " + ", ".join(STATUSES) + ".")


def _midpoint(t):
    if t < 50:
        return ZERO
    if t < 100:
        return Decimal("62.5") if t < 75 else Decimal("87.5")
    return t // 50 * 50 + 25


def _schedule(table, t):
    for over, base, rate in table:
        if t > over:
            return Decimal(base) + (t - over) * Decimal(rate)
    return ZERO


def state_tax(filing_status, taxable_income):
    """Line 21."""
    require_state_package("MD")
    _status(filing_status)
    t = amount("Maryland 502", "line 20", taxable_income)
    if t < 100000:
        t = _midpoint(t)
    return whole(_schedule(SCHEDULE_II if filing_status in WIDE else SCHEDULE_I, t))


def local_tax(county, filing_status, taxable_income):
    """Line 28."""
    require_state_package("MD")
    _status(filing_status)
    t = amount("Maryland 502", "line 20", taxable_income)
    wide = filing_status in WIDE
    if county == "frederick":
        top2, top3 = (100000, 250000) if wide else (50000, 150000)
        rate = "0.0225" if t <= 25000 else "0.0275" if t <= top2 else "0.0296" if t <= top3 else "0.0320"
        return whole(t * Decimal(rate))
    if county == "anne_arundel":
        if t < 100000:
            t = _midpoint(t)
        first, second = (75000, 480000) if wide else (50000, 400000)
        table = ((second, "13932" if wide else "11640", "0.032"), (first, "2025" if wide else "1350", "0.0294"),
                 (0, "0", "0.027"))
        return whole(_schedule(table, t))
    if county not in LOCAL_RATES:
        raise ValueError("Maryland 502 county must be one of " + ", ".join(sorted((*LOCAL_RATES, *GRADUATED))) + ".")
    return whole(t * Decimal(LOCAL_RATES[county]))


def exemption_amount(filing_status, federal_agi, exemptions, age_or_blind_boxes=0):
    """Line 19."""
    require_state_package("MD")
    _status(filing_status)
    n = count("Maryland 502", "exemptions", exemptions)
    boxes = count("Maryland 502", "65 or older or blind boxes", age_or_blind_boxes, 4 if filing_status == "mfj" else 2)
    if filing_status == "dependent":
        if n or boxes:
            raise ValueError("Maryland 502 a dependent taxpayer enters no exemption.")
        return ZERO
    agi = signed(federal_agi)
    first = 150000 if filing_status in WIDE else 100000
    if agi <= first:
        each = 3200
    elif agi <= first + 25000:
        each = 1600
    elif agi <= first + 50000:
        each = 800
    else:
        each = 0
    return Decimal(each * n + 1000 * boxes)


def compute_502(*, filing_status, federal_agi, county, exemptions, age_or_blind_boxes=0, additions="0",
                subtractions="0", itemized_total=None, itemized_income_taxes="0", capital_gain_surtax_base="0",
                recapture="0", state_credits="0", local_credits="0", contributions="0", withholding="0",
                other_payments="0", penalty="0", part_year_or_nonresident=False, reviewed=False):
    require_state_package("MD")
    check_common("Maryland 502", reviewed=reviewed, part_year_or_nonresident=part_year_or_nonresident,
                 filing_status=filing_status, statuses=STATUSES)
    a = lambda label, v: amount("Maryland 502", label, v)
    l = {"1": signed(federal_agi), "6": a("line 6", additions)}
    l["7"] = l["1"] + l["6"]
    l["15"] = a("line 15", subtractions)
    l["16"] = l["7"] - l["15"]
    if itemized_total is None:
        l["17"] = Decimal(6700 if filing_status in WIDE else 3350)
    else:
        threshold = 100000 if filing_status == "mfs" else 200000
        l["17c"] = whole(max(ZERO, l["1"] - threshold) * Decimal("0.075"))
        l["17"] = max(ZERO, a("line 17a", itemized_total) - a("line 17b", itemized_income_taxes) - l["17c"])
    l["18"] = l["16"] - l["17"]
    l["19"] = exemption_amount(filing_status, str(l["1"]), exemptions, age_or_blind_boxes)
    l["20"] = max(ZERO, l["18"] - l["19"])
    l["20a"] = a("line 20a", capital_gain_surtax_base)
    if l["20a"] and l["1"] <= 350000:
        raise ValueError("Maryland 502 line 20a applies only when federal AGI exceeds $350,000.")
    l["21"] = state_tax(filing_status, str(l["20"]))
    l["21a"] = a("line 21a", recapture)
    l["21b"] = whole(l["20a"] * Decimal("0.02"))
    l["26"] = a("line 26", state_credits)
    l["27"] = max(ZERO, l["21"] + l["21a"] + l["21b"] - l["26"])
    l["28"] = local_tax(county, filing_status, str(l["20"]))
    l["32"] = a("line 32", local_credits)
    l["33"] = max(ZERO, l["28"] - l["32"])
    l["34"] = l["27"] + l["33"]
    l["40"] = l["34"] + a("lines 35-39", contributions)
    l["41"] = a("line 41", withholding)
    l["46"] = l["41"] + a("lines 42-45", other_payments)
    l["47"] = max(ZERO, l["40"] - l["46"])
    l["48"] = max(ZERO, l["46"] - l["40"])
    l["51"] = a("line 51", penalty)
    l["52"] = l["47"] + l["51"]
    return l
