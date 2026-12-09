"""Form 1041 (estates and trusts) page 1 income, deductions, taxable income, Schedule B
distribution deduction, and Schedule G Part I line 1a/9 tax via the printed 2025 Tax Rate Schedule.

Sources (pinned, official IRS 2025 text):
  f1041--2025.pdf page 1 lines 1-23; line 24 = Schedule G Part I line 9 (page 2).
  f1041--2025.pdf page 2 Schedule B lines 1-15.
  i1041--2025.pdf: 2025 Tax Rate Schedule (Schedule G line 1a); Line 21 exemptions;
  Line 23 minimum taxable income; Line 18 Schedule B requirement.

Refused (raise ValueError), never estimated:
  - any missing input (every page 1 line must be stated; zero must be entered explicitly)
  - distribution deduction without a complete Schedule B support set, or with
    total distributions (Schedule B line 11) above accounting income (line 8) (accumulation / Schedule J)
  - entity types whose exemption/tax rules are not built here (ESBT, grantor, pooled income fund, other)
  - tax when capital gain (line 4) is present: Schedule D tax worksheets not implemented
  - qualified-dividend tax unless the caller explicitly confirms Schedule D is not required and
    provides Form 4952 line 4g (including explicit zero)
  - other Schedule G Part I taxes are accepted as an explicit reviewed aggregate for line 9;
    subtype computation remains outside this chain.
Exact Decimal money. Taxable income (line 23) cannot be less than the larger of inversion gain and
excess inclusions; a negative line 22/23 result is reported as a loss (see instructions) with tax 0.
Not included: NOL computation, Schedule D, Schedule I/J, AMT, credits, QBI computation (line 20 is an input).
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.diagnostics import DiagnosticError, make

CENT = Decimal("0.01")
ZERO = Decimal("0.00")


class Form1041DiagnosticError(DiagnosticError):
    """Backward-compatible structured refusal for unsupported Form 1041 paths."""


def _refused(line, message, fix):
    raise Form1041DiagnosticError(make("blocker", "Form 1041", line, message, fix))

# Exemption amounts printed in i1041--2025.pdf, Line 21--Exemption.
EXEMPTIONS = {
    "decedent_estate": Decimal("600.00"),
    "simple_trust": Decimal("300.00"),              # trust required to distribute all income currently
    "qualified_disability_trust": Decimal("5100.00"),
    "other_trust": Decimal("100.00"),               # all other trusts (complex)
}

# 2025 Tax Rate Schedule printed in i1041--2025.pdf (Schedule G, line 1a).
# (over, not_over, base_tax, rate, excess_over)
RATE_SCHEDULE = (
    (Decimal("0"), Decimal("3150"), Decimal("0"), Decimal("0.10"), Decimal("0")),
    (Decimal("3150"), Decimal("11450"), Decimal("315.00"), Decimal("0.24"), Decimal("3150")),
    (Decimal("11450"), Decimal("15650"), Decimal("2307.00"), Decimal("0.35"), Decimal("11450")),
    (Decimal("15650"), None, Decimal("3777.00"), Decimal("0.37"), Decimal("15650")),
)

LINE_1_TO_8 = ("interest", "ordinary_dividends", "business_income", "capital_gain",
               "rents_royalties", "farm_income", "ordinary_gain", "other_income")
LINE_10_TO_15B = ("interest_expense", "taxes", "fiduciary_fees", "charitable",
                  "attorney_accountant_fees", "other_deductions", "nol_deduction")
REQUIRED_PAGE1 = LINE_1_TO_8 + LINE_10_TO_15B + (
    "qualified_dividends_beneficiaries", "qualified_dividends_estate",
    "estate_tax_deduction", "qbi_deduction", "inversion_gain", "excess_inclusions",
    "other_schedule_g_taxes")
SCHEDULE_B_FIELDS = ("adjusted_total_income", "tax_exempt_interest", "net_gain_schedule_d",
                     "schedule_a_line4", "schedule_a_line5", "page1_line4_gain",
                     "accounting_income", "required_current", "other_distributions",
                     "tax_exempt_in_distributions")


def _amt(name, value):
    if value is None:
        _refused(name, f"Missing Form 1041 input: {name}.",
                 "Enter a reviewed amount for this Form 1041 line; enter zero explicitly when applicable.")
    if isinstance(value, Decimal):
        value = str(value)
    try:
        return money(value)
    except (TypeError, ValueError) as exc:
        _refused(name, f"Invalid Form 1041 input for {name}: {exc}",
                 "Enter a valid reviewed money amount for this Form 1041 line.")


def _sum(values):
    total = ZERO
    for v in values:
        total += v
    return total


def exemption_for(entity_type):
    if entity_type not in EXEMPTIONS:
        _refused("entity type", f"Form 1041 entity type not supported: {entity_type!r}.",
                 "Select a supported estate or trust entity type before calculating Form 1041.")
    return EXEMPTIONS[entity_type]


def schedule_b(**kw):
    """Schedule B lines 1-15 (distribution deduction). All support lines are required."""
    v = {}
    for name in SCHEDULE_B_FIELDS:
        v[name] = _amt(f"Schedule B {name}", kw.get(name))
    # Line 6: page 1 line 4 gain entered as a negative number (loss entered as positive).
    line6 = -v["page1_line4_gain"]
    line1_to_6 = [v["adjusted_total_income"], v["tax_exempt_interest"], v["net_gain_schedule_d"],
                  v["schedule_a_line4"], v["schedule_a_line5"], line6]
    line7 = max(_sum(line1_to_6), ZERO)
    line11 = v["required_current"] + v["other_distributions"]
    if line11 > v["accounting_income"]:
        _refused("11", "Schedule B line 11 exceeds line 8 accounting income; accumulation distribution requires Schedule J.",
                 "Complete Schedule J accumulation-distribution support before entering these distributions.")
    line13 = line11 - v["tax_exempt_in_distributions"]
    line14 = max(line7 - v["tax_exempt_interest"], ZERO)
    line15 = min(line13, line14)
    return {"1": v["adjusted_total_income"], "6": line6, "7": line7, "11": line11,
            "13": line13, "14": line14, "15": line15}


def schedule_g_tax(*, taxable_income, capital_gain="0.00", qualified_dividends_estate="0.00",
                   other_schedule_g_taxes="0.00", schedule_d_not_required=None,
                   investment_interest_deduction=None):
    """Schedule G line 1a/9 with ordinary rates or the qualified-dividend worksheet."""
    ti = _amt("taxable income (line 23)", taxable_income)
    if ti < 0:
        _refused("23", "Taxable income cannot be negative for the Schedule G rate calculation.",
                 "Report the Form 1041 line 23 loss separately and enter zero taxable income for the tax worksheet.")
    if _amt("capital gain (line 4)", capital_gain) != 0:
        _refused("4", "Capital gain is present but the Schedule D Tax Worksheet is not implemented.",
                 "Complete the Schedule D Tax Worksheet before calculating Form 1041 tax.")
    qualified = _amt("qualified dividends (line 2b(2))", qualified_dividends_estate)
    if qualified < 0:
        _refused("2b(2)", "Qualified dividends retained by the estate or trust cannot be negative.",
                 "Reconcile Form 1041 line 2b(2) to the reviewed dividend allocation.")
    worksheet = None
    if qualified != 0:
        if schedule_d_not_required is not True:
            _refused("2b(2)", "Qualified dividends require an explicit review confirming Schedule D (Form 1041) is not required.",
                     "Complete Schedule D when required, or confirm its Part I and Part II are not required before using the Qualified Dividends Tax Worksheet.")
        if investment_interest_deduction is None:
            _refused("4952 line 4g", "Qualified-dividend tax requires a reviewed Form 4952 line 4g amount, including zero.",
                     "Enter the reviewed investment-interest amount from Form 4952 line 4g, or enter zero when Form 4952 does not apply.")
        investment_interest = _amt("Form 4952 line 4g", investment_interest_deduction)
        if investment_interest < 0:
            _refused("4952 line 4g", "Investment-interest deduction cannot be negative.",
                     "Enter the nonnegative reviewed amount from Form 4952 line 4g.")
        worksheet = _qualified_dividends_tax_worksheet(ti, qualified, investment_interest)
        tax = worksheet["23"]
    elif ti <= 0:
        tax = ZERO
    else:
        tax = _rate_schedule_tax(ti)
    other_tax = _amt("other Schedule G taxes", other_schedule_g_taxes)
    result = {"1a": tax, "9": tax + other_tax}
    if worksheet is not None:
        result["qualified_dividends_tax_worksheet"] = worksheet
    return result


def _rate_schedule_tax(taxable_income):
    if taxable_income <= 0:
        return ZERO
    for _, not_over, base, rate, excess_over in RATE_SCHEDULE:
        if not_over is None or taxable_income <= not_over:
            return (base + rate * (taxable_income - excess_over)).quantize(CENT, rounding=ROUND_HALF_UP)
    raise AssertionError("Tax rate schedule has no open-ended band.")


def _qualified_dividends_tax_worksheet(taxable_income, qualified_dividends, investment_interest):
    """2025 Form 1041 instructions worksheet, lines 1-23 (no Schedule D required)."""
    l = {1: taxable_income, 2: qualified_dividends, 3: investment_interest}
    l[4] = max(l[2] - l[3], ZERO)
    l[5] = max(l[1] - l[4], ZERO)
    l[6] = min(l[1], Decimal("3250"))
    l[7] = min(l[5], l[6])
    l[8] = max(l[6] - l[7], ZERO)
    l[9] = min(l[1], l[4])
    l[10] = max(l[4] - l[8], ZERO)
    l[11] = min(l[1], Decimal("15900"))
    l[12] = l[5] + l[8]
    l[13] = max(l[11] - l[12], ZERO)
    l[14] = min(l[10], l[13])
    l[15] = l[14] * Decimal("0.15")
    l[16] = l[9]
    l[17] = l[8] + l[14]
    l[18] = max(l[16] - l[17], ZERO)
    l[19] = l[18] * Decimal("0.20")
    l[20] = _rate_schedule_tax(l[5])
    l[21] = l[15] + l[19] + l[20]
    l[22] = _rate_schedule_tax(l[1])
    l[23] = min(l[21], l[22]).quantize(CENT, rounding=ROUND_HALF_UP)
    return {str(line): amount for line, amount in l.items()}


def compute_page1(*, entity_type, no_distributions=False, schedule_b=None,
                  schedule_d_not_required=None, investment_interest_deduction=None, **kw):
    """Form 1041 page 1 lines 1-24. Every line input is required (zero must be stated)."""
    if entity_type is None:
        _refused("entity type", "Missing Form 1041 input: entity_type.",
                 "Select a supported estate or trust entity type.")
    exemption = exemption_for(entity_type)
    v = {name: _amt(name, kw.get(name)) for name in REQUIRED_PAGE1}
    x ={name: _amt(name, kw[name]) for name in LINE_1_TO_8}
    y = {name: _amt(name, kw[name]) for name in LINE_10_TO_15B}

    if v["qualified_dividends_beneficiaries"] + v["qualified_dividends_estate"] > x["ordinary_dividends"]:
        _refused("2b", "Qualified dividends on line 2b exceed ordinary dividends on line 2a.",
                 "Reconcile qualified dividends to the ordinary-dividend amount before calculating Form 1041.")

    line9 = _sum(x.values())
    line16 = _sum(y.values())
    line17 = line9 - line16
    if no_distributions and schedule_b is not None:
        _refused("18", "Give either a Schedule B support set or no_distributions, not both.",
                 "Provide Schedule B support or set no_distributions=True, but not both.")
    if schedule_b is not None:
        sb = schedule_b_for(schedule_b, line17)
        line18 = sb["15"]
        sb_lines = sb
    elif no_distributions:
        line18 = ZERO
        sb_lines = None
    else:
        _refused("18", "Income distribution deduction requires Schedule B support.",
                 "Provide the complete Schedule B support set or state no_distributions=True.")
    line19 = v["estate_tax_deduction"]
    line20 = v["qbi_deduction"]
    line22 = line18 + line19 + line20 + exemption
    line23_raw = line17 - line22
    floor = max(v["inversion_gain"], v["excess_inclusions"])
    loss = line23_raw < 0
    line23 = max(line23_raw, floor, ZERO)
    tax = schedule_g_tax(taxable_income=line23,
                         capital_gain=x["capital_gain"],
                         qualified_dividends_estate=v["qualified_dividends_estate"],
                         other_schedule_g_taxes=v["other_schedule_g_taxes"],
                         schedule_d_not_required=schedule_d_not_required,
                         investment_interest_deduction=investment_interest_deduction)
    return {"9": line9, "16": line16, "17": line17, "18": line18, "19": line19,
            "20": line20, "21": exemption, "22": line22, "23": line23,
            "loss_see_instructions": loss, "24": tax["9"], "schedule_b": sb_lines,
            "schedule_g": tax}


def schedule_b_for(sb_kwargs, line17):
    """Schedule B with a cross-check: Schedule B line 1 must equal page 1 line 17."""
    result = schedule_b(**sb_kwargs)
    if _amt("Schedule B adjusted_total_income", sb_kwargs.get("adjusted_total_income")) != line17:
        _refused("Schedule B line 1", "Schedule B line 1 must equal page 1 line 17.",
                 "Reconcile Schedule B adjusted total income to Form 1041 page 1 line 17.")
    return result

def review_record(record):
    """Validate and calculate a reviewed Form 1041 page-one record."""
    if not isinstance(record, dict) or set(record) != {"inputs"}:
        _refused("review record", "Form 1041 review requires an inputs field.",
                 "Provide exactly the reviewed Form 1041 page-one inputs.")
    inputs=record["inputs"]
    if not isinstance(inputs, dict):
        _refused("review record", "Form 1041 review inputs must be an object.",
                 "Provide the reviewed Form 1041 input object.")
    try:
        return compute_page1(**inputs)
    except TypeError:
        _refused("review record", "Form 1041 review inputs do not match supported fields.",
                 "Provide every supported Form 1041 input exactly once.")
