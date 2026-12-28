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
Lines 2-51a can be typed one by one (`lines`), or as the totals. The worksheets, 502CR, 502SU and 502CG are in
state_md_schedules. Part-year residents (Instruction 26): line 12 takes out the other months; deduction, exemptions and
the earned income, poverty and refundable credits are multiplied by the Maryland income factor (line 16 / line 1).
Refused: nonresidents (Form 505), spouses in different jurisdictions, unreviewed input, unknown status or county,
line 20a when federal AGI is $350,000 or less, an amount given both as a total and by line.
Not built: Forms 502AC, 502V, 502AE, 500DM, 502TP, 502UP (entered); business credits (electronic filing only).
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora import state_md_schedules as md
from taxora.entry_state_tables import grid
from taxora.release_scope import require_state_package
from taxora.whole_dollars import ZERO, amount, check_common, count, signed, whole
from .diagnostics import refuse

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
        raise refuse('State MD 502', 'n/a', "Maryland 502 filing status must be one of " + ", ".join(STATUSES) + ".", "Maryland 502 filing status must be one of " + ", ".join(STATUSES) + ".")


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
        raise refuse('State MD 502', 'n/a', "Maryland 502 county must be one of " + ", ".join(sorted((*LOCAL_RATES, *GRADUATED))) + ".", "Maryland 502 county must be one of " + ", ".join(sorted((*LOCAL_RATES, *GRADUATED))) + ".")
    return whole(t * Decimal(LOCAL_RATES[county]))


def exemption_amount(filing_status, federal_agi, exemptions, age_or_blind_boxes=0):
    """Line 19."""
    require_state_package("MD")
    _status(filing_status)
    n = count("Maryland 502", "exemptions", exemptions)
    boxes = count("Maryland 502", "65 or older or blind boxes", age_or_blind_boxes, 4 if filing_status == "mfj" else 2)
    if filing_status == "dependent":
        if n or boxes:
            raise refuse('State MD 502', 'n/a', "Maryland 502 a dependent taxpayer enters no exemption.", "Maryland 502 a dependent taxpayer enters no exemption.")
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


LINES = {"2": "tax-exempt interest of other states", "3": "State retirement pickup", "4": "lump sum distributions", "5": "other additions",
         "8": "state tax refunds", "9": "child care expenses", "10a": "pension exclusion (or use the worksheet)",
         "10b": "ranger pension exclusion", "11": "Social Security and railroad", "12": "income while a nonresident",
         "13": "Form 502SU subtractions", "14": "two-income subtraction", "22": "earned income credit", "23": "poverty level credit",
         "24": "Form 502CR Part AA", "29": "local earned income credit", "30": "local poverty level credit", "31": "Form 502CR Part BB",
         "35": "Chesapeake Bay fund", "36": "Developmental Disabilities fund", "37": "Cancer Fund", "38": "Fair Campaign Financing",
         "39": "Veterans Trust Fund", "42": "MW506NRS withholding", "43": "estimated and extension payments",
         "44": "refundable earned income credit", "45": "Form 502CR Part CC", "49": "applied to 2026 estimated tax",
         "51a": "homebuyer account penalty"}
ENTRY_TABLES = {"lines": grid(tuple((k, f"Line {k}: {v}") for k, v in LINES.items()), ("amount", "Amount")),
                "worksheets": md.WORKSHEETS, "form_502cr": md.FORM_502CR, "form_502su": md.FORM_502SU, "form_502cg": md.FORM_502CG}
ENTRY_CAPTIONS = {"additions": "Lines 2-5 total, if not typed by line", "subtractions": "Lines 8-14 total, if not typed by line",
                  "federal_agi": "Line 1: federal adjusted gross income", "itemized_total": "Line 17a: federal itemized deductions",
                  "itemized_income_taxes": "Line 17b: state and local income taxes", "withholding": "Line 41: Maryland tax withheld",
                  "capital_gain_surtax_base": "Line 20a, if not from Form 502CG", "recapture": "Line 21a, if not from Form 502CR",
                  "state_credits": "Lines 22-25 total, if not typed by line", "local_credits": "Lines 29-31 total, if not typed by line",
                  "contributions": "Lines 35-39 total, if not typed by line", "other_payments": "Lines 42-45 total, if not typed by line",
                  "penalty": "Line 51: interest charges", "part_year": "Part-year resident (Instruction 26)",
                  "part_year_or_nonresident": "Nonresident (use Form 505)"}
ENTRY_CHOICES = {"filing_status": STATUSES, "county": tuple(sorted((*LOCAL_RATES, *GRADUATED)))}


def local_rate(county):
    """Rate for the local credit worksheets; None when the county's own rate depends on income."""
    require_state_package("MD")
    return Decimal("0.0270") if county == "anne_arundel" else Decimal(LOCAL_RATES[county]) if county in LOCAL_RATES else None


def income_factor(top, bottom):
    """Six-place Maryland income factor."""
    require_state_package("MD")
    if top <= 0:
        return Decimal(0)
    return Decimal(1) if bottom <= 0 else min(Decimal(1), (top / bottom).quantize(Decimal("0.000001"), ROUND_HALF_UP))


def compute_502(*, filing_status, federal_agi, county, exemptions, age_or_blind_boxes=0, additions="0",
                subtractions="0", itemized_total=None, itemized_income_taxes="0", capital_gain_surtax_base="0",
                recapture="0", state_credits="0", local_credits="0", contributions="0", withholding="0",
                other_payments="0", penalty="0", part_year=False, lines=None, worksheets=None, form_502cr=None, form_502su=None,
                form_502cg=None, part_year_or_nonresident=False, reviewed=False):
    require_state_package("MD")
    check_common("Maryland 502", reviewed=reviewed, part_year_or_nonresident=part_year_or_nonresident,
                 filing_status=filing_status, statuses=STATUSES)
    a = lambda label, v: amount("Maryland 502", label, v)
    typed, extra = {k: a("line " + k, v.get("amount", "0")) for k, v in (lines or {}).items()}, {}
    unknown = sorted(set(typed) - set(LINES))
    if unknown:
        raise refuse('State MD 502', 'see message', f"Maryland 502 has no entry line {unknown[0]}.", f"Maryland 502 has no entry line {unknown[0]}.")
    sheets = dict(worksheets or {})

    def computed(line, value):
        if line in typed:
            raise refuse('State MD 502', 'see message', f"Maryland 502 line {line} is computed; clear the typed amount.", f"Maryland 502 line {line} is computed; clear the typed amount.")
        typed[line] = value

    def total(line, given, parts):
        found = [k for k in parts if k in typed]
        given = a("line " + line, given)
        if not found:
            return given
        if given:
            raise refuse('State MD 502', 'see message', f"Maryland 502 line {line}: enter the total or its lines, not both.", f"Maryland 502 line {line}: enter the total or its lines, not both.")
        l.update({k: typed[k] for k in found})
        return sum((typed[k] for k in found), ZERO)

    if form_502su:
        extra["form_502su"] = md.form_502su(amounts=form_502su)
        computed("13", extra["form_502su"]["1"])
    if sheets.get("pensions"):
        plain, ranger = md.pension_exclusion(sheets["pensions"])
        computed("10a", plain)
        if ranger:
            computed("10b", ranger)
    if sheets.get("incomes"):
        computed("14", md.two_income(filing_status, sheets["incomes"]))
    l = {"1": signed(federal_agi)}
    l["6"] = total("6", additions, ("2", "3", "4", "5"))
    l["7"] = l["1"] + l["6"]
    if typed.get("12") and not part_year:
        raise refuse('State MD 502', '12', "Maryland 502 line 12 is for part-year residents.", "Maryland 502 line 12 is for part-year residents.")
    l["15"] = total("15", subtractions, ("8", "9", "10a", "10b", "11", "12", "13", "14"))
    l["16"] = l["7"] - l["15"]
    factor = income_factor(l["16"], l["1"]) if part_year else Decimal(1)
    if itemized_total is None:
        l["17"] = Decimal(6700 if filing_status in WIDE else 3350)
    else:
        threshold = 100000 if filing_status == "mfs" else 200000
        l["17a"], l["17b"] = a("line 17a", itemized_total), a("line 17b", itemized_income_taxes)
        l["17c"] = whole(max(ZERO, l["1"] - threshold) * Decimal("0.075"))
        l["17"] = max(ZERO, l["17a"] - l["17b"] - l["17c"])
    l["17"] = whole(l["17"] * factor)
    l["18"] = l["16"] - l["17"]
    l["19"] = whole(exemption_amount(filing_status, str(l["1"]), exemptions, age_or_blind_boxes) * factor)
    l["20"] = max(ZERO, l["18"] - l["19"])
    l["20a"] = a("line 20a", capital_gain_surtax_base)
    if form_502cg:
        if l["20a"]:
            raise refuse('State MD 502', '20a', "Maryland 502 line 20a comes from Form 502CG; clear the typed amount.", "Maryland 502 line 20a comes from Form 502CG; clear the typed amount.")
        extra["form_502cg"] = md.form_502cg(federal_agi=str(l["1"]), **form_502cg)
        l["20a"] = extra["form_502cg"]["9"]
    if l["20a"] and l["1"] <= 350000:
        raise refuse('State MD 502', '20a', "Maryland 502 line 20a applies only when federal AGI exceeds $350,000.", "Maryland 502 line 20a applies only when federal AGI exceeds $350,000.")
    l["21"] = state_tax(filing_status, str(l["20"]))
    l["21a"] = a("line 21a", recapture)
    l["21b"] = whole(l["20a"] * Decimal("0.02"))
    l["28"] = local_tax(county, filing_status, str(l["20"]))
    if form_502cr and "dd1" in form_502cr:
        if l["21a"]:
            raise refuse('State MD 502', '21a', "Maryland 502 line 21a comes from Form 502CR Part DD; clear the typed amount.", "Maryland 502 line 21a comes from Form 502CR Part DD; clear the typed amount.")
        l["21a"] = a("line 21a", form_502cr["dd1"])
    tax, child = l["21"] + l["21a"] + l["21b"], ZERO
    credit_inputs = {k: v for k, v in sheets.items() if k not in ("pensions", "incomes")}
    if credit_inputs:
        rate = local_rate(county)
        if rate is None:                                   # Frederick: the rate of its own bracket
            rate = next(r for r in map(Decimal, ("0.0225", "0.0275", "0.0296", "0.0320")) if whole(l["20"] * r) == l["28"])
        found = md.personal_credits(filing_status=filing_status, line_7=l["7"], tax=tax, local_rate=rate, factor=factor,
                                    federal_agi=l["1"], **credit_inputs)
        child = found.pop("child")
        for line, value in found.items():
            if value:
                computed(line, value)
    if form_502cr or child:
        cr = extra["form_502cr"] = md.form_502cr(
            filing_status=filing_status, federal_agi=l["1"], taxable=l["20"], gain=l["20a"], tax=l["21"], surtax=l["21b"],
            local=l["28"], state_tax=lambda t: state_tax(filing_status, str(t)),
            local_tax=lambda t: local_tax(county, filing_status, str(t)), child_credit=child, **(form_502cr or {}))
        for line, source in (("24", "aa14"), ("31", "bb1"), ("45", "cc10")):
            if cr[source]:
                computed(line, cr[source])
    l["26"] = total("26", state_credits, ("22", "23", "24"))
    l["27"] = max(ZERO, tax - l["26"])
    l["32"] = total("32", local_credits, ("29", "30", "31"))
    l["33"] = max(ZERO, l["28"] - l["32"])
    l["34"] = l["27"] + l["33"]
    l["40"] = l["34"] + total("40", contributions, ("35", "36", "37", "38", "39"))
    l["41"] = a("line 41", withholding)
    l["46"] = l["41"] + total("46", other_payments, ("42", "43", "44", "45"))
    l["47"] = max(ZERO, l["40"] - l["46"])
    l["48"] = max(ZERO, l["46"] - l["40"])
    l["51"], l["51a"] = a("line 51", penalty), typed.get("51a", ZERO)
    if "49" in typed:
        l["49"] = typed["49"]
        if l["49"] > l["48"]:
            raise refuse('State MD 502', '49', "Maryland 502 line 49 cannot exceed the overpayment.", "Maryland 502 line 49 cannot exceed the overpayment.")
    l["50"] = l["48"] - l.get("49", ZERO)
    l["52"] = l["47"] + l["51"] + l["51a"]
    l.update(extra)
    return l
