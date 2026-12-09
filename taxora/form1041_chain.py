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
  - capital losses (Schedule D loss limitations/carryovers) and unbuilt Schedule I/J amounts
  - qualified-dividend tax unless the caller explicitly confirms Schedule D is not required and
    provides Form 4952 line 4g (including explicit zero)
  - other Schedule G Part I taxes are accepted as an explicit reviewed aggregate for line 9;
    subtype computation remains outside this chain.
Exact Decimal money. Taxable income (line 23) cannot be less than the larger of inversion gain and
excess inclusions; a negative line 22/23 result is reported as a loss (see instructions) with tax 0.
Schedule D Part V and the full Schedule D Tax Worksheet are supported from reviewed Schedule D and
Form 4952 line inputs. Not included: NOL computation, Schedule I/J, AMT, credits, or QBI computation
(line 20 is an input).
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.diagnostics import DiagnosticError, make
from taxora.source_registry import require_verified

CENT = Decimal("0.01")
ZERO = Decimal("0.00")
_FORM_1041_SOURCE = require_verified("f1041", 2025)
_FORM_1041_INSTRUCTIONS = require_verified("i1041", 2025)
_SCHEDULE_D_SOURCE = require_verified("f1041sd", 2025)
_SCHEDULE_D_INSTRUCTIONS = require_verified("i1041sd", 2025)
SOURCE_EVIDENCE = {
    "form1041": {"url": _FORM_1041_SOURCE.url, "sha256": _FORM_1041_SOURCE.sha256},
    "form1041_instructions": {"url": _FORM_1041_INSTRUCTIONS.url,
                               "sha256": _FORM_1041_INSTRUCTIONS.sha256},
    "schedule_d": {"url": _SCHEDULE_D_SOURCE.url, "sha256": _SCHEDULE_D_SOURCE.sha256},
    "schedule_d_instructions": {"url": _SCHEDULE_D_INSTRUCTIONS.url,
                                 "sha256": _SCHEDULE_D_INSTRUCTIONS.sha256},
}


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
                   qualified_dividends_beneficiaries="0.00", schedule_d_details=None,
                   other_schedule_g_taxes="0.00", schedule_d_not_required=None,
                   investment_interest_deduction=None):
    """Schedule G tax using ordinary rates, the QD worksheet, or Schedule D Part V."""
    ti = _amt("taxable income (line 23)", taxable_income)
    if ti < 0:
        _refused("23", "Taxable income cannot be negative for the Schedule G rate calculation.",
                 "Report the Form 1041 line 23 loss separately and enter zero taxable income for the tax worksheet.")
    capital = _amt("capital gain (line 4)", capital_gain)
    qualified = _amt("qualified dividends (line 2b(2))", qualified_dividends_estate)
    beneficiary_qualified = _amt("qualified dividends for beneficiaries (line 2b(1))",
                                 qualified_dividends_beneficiaries)
    if qualified < 0:
        _refused("2b(2)", "Qualified dividends retained by the estate or trust cannot be negative.",
                 "Reconcile Form 1041 line 2b(2) to the reviewed dividend allocation.")
    if beneficiary_qualified < 0:
        _refused("2b(1)", "Qualified dividends allocated to beneficiaries cannot be negative.",
                 "Reconcile Form 1041 line 2b(1) to the reviewed dividend allocation.")

    worksheet = None
    worksheet_kind = None
    if schedule_d_details is not None:
        if schedule_d_not_required is True:
            _refused("Schedule D", "Schedule D details conflict with the review that Schedule D is not required.",
                     "Reconcile the Schedule D status with the reviewed Schedule D lines.")
        details = _validated_schedule_d_details(schedule_d_details)
        if details["line19_total"] < 0:
            allowed_loss = -min(abs(details["line19_total"]), Decimal("3000"))
            if capital != allowed_loss:
                _refused("Schedule D line 20", "Form 1041 line 4 does not match the Schedule D capital-loss limitation.",
                         "Enter the smaller of the Schedule D line 19 loss or $3,000 as the negative line 20 amount on Form 1041 line 4.")
            tax = _rate_schedule_tax(ti)
            other_tax = _amt("other Schedule G taxes", other_schedule_g_taxes)
            return {"1a": tax, "9": tax + other_tax,
                    "schedule_d_capital_loss_limitation": {
                        "19": details["line19_total"], "20": capital,
                    }}
        if details["line19_total"] != capital:
            _refused("Schedule D line 19", "Schedule D total net gain does not reconcile to Form 1041 line 4.",
                     "Reconcile Schedule D line 19 column (3) to Form 1041 line 4.")
        worksheet_required = bool(
            details["line18b_estate"] or details["line18c_estate"]
            or (beneficiary_qualified > 0 and details["form4952_line4g"] > 0)
            or (details["form4952_line4e"] > 0 and details["form4952_line4g"] > 0)
        )
        # The IRS exception sends these cases to the ordinary Schedule G rate schedule.
        if ti <= 0 or details["line18a_estate"] <= 0 or details["line19_estate"] <= 0:
            tax = _rate_schedule_tax(ti)
        elif worksheet_required:
            worksheet = _schedule_d_tax_worksheet(ti, qualified, details)
            worksheet_kind = "schedule_d_tax_worksheet"
            tax = worksheet["44"]
        elif details["line18a_estate"] > 0 and details["line19_estate"] > 0:
            worksheet = _schedule_d_part_v(ti, qualified, details)
            worksheet_kind = "schedule_d_part_v"
            tax = worksheet["45"]
        else:
            tax = _rate_schedule_tax(ti)
    elif capital != 0:
        if capital < 0:
            _refused("4", "Capital losses require Form 1041 Schedule D loss-limit and carryover support.",
                     "Complete the Schedule D capital-loss limitation and carryover workpapers before calculating tax.")
        _refused("4", "Capital gain is present but reviewed Schedule D Part V line inputs are missing.",
                 "Provide reviewed Schedule D lines 18a, 18b, 18c, and 19 plus Form 4952 lines 4e and 4g.")
    elif schedule_d_not_required is False:
        _refused("Schedule D", "Schedule D is marked required but its reviewed tax lines are missing.",
                 "Provide reviewed Schedule D Part III line inputs and Form 4952 lines 4e and 4g.")
    elif qualified != 0:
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
        worksheet_kind = "qualified_dividends_tax_worksheet"
        tax = worksheet["23"]
    else:
        tax = _rate_schedule_tax(ti)

    other_tax = _amt("other Schedule G taxes", other_schedule_g_taxes)
    result = {"1a": tax, "9": tax + other_tax}
    if worksheet is not None:
        result[worksheet_kind] = worksheet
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


SCHEDULE_D_DETAILS = frozenset({
    "line18a_estate", "line18b_estate", "line18c_estate", "line19_estate",
    "line19_total", "form4952_line4e", "form4952_line4e_worksheet_amount",
    "form4952_line4g",
})
SCHEDULE_D_CARRYOVER_DETAILS = frozenset({"line7_total", "line16_total"})


def _validated_schedule_d_details(value):
    if not isinstance(value, dict) or frozenset(value) not in {
            SCHEDULE_D_DETAILS, SCHEDULE_D_DETAILS | SCHEDULE_D_CARRYOVER_DETAILS}:
        _refused("Schedule D", "Reviewed Schedule D tax details are incomplete or contain unsupported fields.",
                 "Provide reviewed Schedule D lines 18a-18c and 19 plus Form 4952 lines 4e, its worksheet amount, and 4g.")
    result = {name: _amt(f"Schedule D {name}", value[name]) for name in SCHEDULE_D_DETAILS}
    if SCHEDULE_D_CARRYOVER_DETAILS <= set(value):
        result.update({name: _amt(f"Schedule D {name}", value[name])
                       for name in SCHEDULE_D_CARRYOVER_DETAILS})
    for name, amount in result.items():
        if amount < 0 and name not in {
                "line19_estate", "line19_total", "line7_total", "line16_total"}:
            _refused(f"Schedule D {name}", "Schedule D tax worksheet amounts cannot be negative.",
                     "Enter nonnegative reviewed Schedule D and Form 4952 amounts.")
    if result["form4952_line4e_worksheet_amount"] > result["form4952_line4e"]:
        _refused("4952 line 4e", "The Schedule D worksheet amount cannot exceed Form 4952 line 4e.",
                 "Reconcile the Form 4952 line 4e worksheet amount to the reviewed line 4e deduction.")
    if SCHEDULE_D_CARRYOVER_DETAILS <= result.keys():
        if result["line7_total"] + result["line16_total"] != result["line19_total"]:
            _refused("Schedule D lines 7, 16, and 19",
                     "Schedule D lines 7 and 16 do not reconcile to total line 19.",
                     "Reconcile the reviewed short-term and long-term totals to Schedule D line 19.")
    return result


def _capital_loss_carryover(taxable_income_or_loss, schedule_d_loss, exemption,
                            line7_short_term, line16_long_term):
    """2025 Schedule D Capital Loss Carryover Worksheet lines 1-14."""
    l = {1: taxable_income_or_loss, 2: schedule_d_loss, 3: exemption}
    l[4] = max(l[1] + l[2] + l[3], ZERO)
    l[5] = min(l[2], l[4])
    l[6] = -line7_short_term if line7_short_term < 0 else ZERO
    l[7] = line16_long_term if line16_long_term > 0 else ZERO
    l[8] = l[5] + l[7]
    l[9] = max(l[6] - l[8], ZERO)
    l[10] = -line16_long_term if line16_long_term < 0 else ZERO
    l[11] = line7_short_term if line7_short_term > 0 else ZERO
    l[12] = max(l[5] - l[6], ZERO)
    l[13] = l[11] + l[12]
    l[14] = max(l[10] - l[13], ZERO)
    return {str(line): amount for line, amount in l.items()}


def _schedule_d_part_v(taxable_income, qualified_dividends, details):
    """2025 Schedule D (Form 1041) Part V, lines 21-45, standard-rate case."""
    l = {21: taxable_income,
         22: min(details["line18a_estate"], details["line19_estate"]),
         23: qualified_dividends,
         25: details["form4952_line4g"]}
    l[24] = l[22] + l[23]
    l[26] = max(l[24] - l[25], ZERO)
    l[27] = max(l[21] - l[26], ZERO)
    l[28] = min(l[21], Decimal("3250"))
    l[29] = min(l[27], l[28])
    l[30] = max(l[28] - l[29], ZERO)
    l[31] = min(l[21], l[26])
    l[32] = max(l[26] - l[30], ZERO)
    l[33] = min(l[21], Decimal("15900"))
    l[34] = l[27] + l[30]
    l[35] = max(l[33] - l[34], ZERO)
    l[36] = min(l[32], l[35])
    l[37] = l[36] * Decimal("0.15")
    l[38] = l[31]
    l[39] = l[30] + l[36]
    l[40] = max(l[38] - l[39], ZERO)
    l[41] = l[40] * Decimal("0.20")
    l[42] = _rate_schedule_tax(l[27])
    l[43] = l[37] + l[41] + l[42]
    l[44] = _rate_schedule_tax(l[21])
    l[45] = min(l[43], l[44]).quantize(CENT, rounding=ROUND_HALF_UP)
    return {str(line): amount for line, amount in l.items()}


def _schedule_d_tax_worksheet(taxable_income, qualified_dividends, details):
    """2025 Schedule D Tax Worksheet lines 1-44 from the IRS instructions."""
    l = {1: taxable_income, 2: qualified_dividends,
         3: details["form4952_line4g"],
         4: details["form4952_line4e_worksheet_amount"]}
    l[5] = max(l[3] - l[4], ZERO)
    l[6] = max(l[2] - l[5], ZERO)
    l[7] = min(details["line18a_estate"], details["line19_estate"])
    l[8] = min(l[3], l[4])
    l[9] = max(l[7] - l[8], ZERO)
    l[10] = l[6] + l[9]
    l[11] = details["line18b_estate"] + details["line18c_estate"]
    l[12] = min(l[9], l[11])
    l[13] = max(l[10] - l[12], ZERO)
    l[14] = max(l[1] - l[13], ZERO)
    l[15] = min(l[1], Decimal("3250"))
    l[16] = min(l[14], l[15])
    l["17a"] = max(l[1] - l[10], ZERO)
    l["17b"] = min(l[1], Decimal("11450"))
    l["17c"] = min(l[14], l["17b"])
    l[18] = max(l["17a"], l["17c"])
    l[19] = max(l[15] - l[16], ZERO)
    l[20] = min(l[1], l[13])
    l[21] = l[19]
    l[22] = max(l[20] - l[21], ZERO)
    l[23] = min(l[1], Decimal("15900"))
    l[24] = l[18] + l[19]
    l[25] = max(l[23] - l[24], ZERO)
    l[26] = min(l[22], l[25])
    l[27] = l[26] * Decimal("0.15")
    l[28] = ZERO  # Reserved on the printed worksheet.
    l[29] = l[19] + l[26]
    l[30] = max(l[20] - l[29], ZERO)
    l[31] = l[30] * Decimal("0.20")
    l[32] = min(l[9], details["line18b_estate"])
    l[33] = l[10] + l[18]
    l[34] = l[1]
    l[35] = max(l[33] - l[34], ZERO)
    l[36] = max(l[32] - l[35], ZERO)
    l[37] = l[36] * Decimal("0.25")
    l[38] = l[18] + l[19] + l[26] + l[30] + l[36]
    l[39] = max(l[1] - l[38], ZERO)
    l[40] = l[39] * Decimal("0.28")
    l[41] = _rate_schedule_tax(l[18])
    l[42] = l[27] + l[31] + l[37] + l[40] + l[41]
    l[43] = _rate_schedule_tax(l[1])
    l[44] = min(l[42], l[43]).quantize(CENT, rounding=ROUND_HALF_UP)
    return {str(line): amount for line, amount in l.items()}


def compute_page1(*, entity_type, no_distributions=False, schedule_b=None,
                  schedule_d_not_required=None, schedule_d_details=None,
                  investment_interest_deduction=None, **kw):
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
                         qualified_dividends_beneficiaries=v["qualified_dividends_beneficiaries"],
                         schedule_d_details=schedule_d_details,
                         other_schedule_g_taxes=v["other_schedule_g_taxes"],
                         schedule_d_not_required=schedule_d_not_required,
                         investment_interest_deduction=investment_interest_deduction)
    capital_loss_carryover = None
    if "schedule_d_capital_loss_limitation" in tax:
        details = _validated_schedule_d_details(schedule_d_details)
        if details["line19_total"] < Decimal("-3000") or loss:
            if not SCHEDULE_D_CARRYOVER_DETAILS <= details.keys():
                _refused("Schedule D capital loss carryover", "The 2025 Capital Loss Carryover Worksheet requires reviewed Schedule D lines 7 and 16.",
                         "Enter reviewed Schedule D line 7 short-term and line 16 long-term amounts to calculate carryovers.")
            capital_loss_carryover = _capital_loss_carryover(
                line23_raw,
                -tax["schedule_d_capital_loss_limitation"]["20"],
                exemption,
                details["line7_total"],
                details["line16_total"],
            )
    return {"9": line9, "16": line16, "17": line17, "18": line18, "19": line19,
            "20": line20, "21": exemption, "22": line22, "23": line23,
            "loss_see_instructions": loss, "24": tax["9"], "schedule_b": sb_lines,
            "schedule_g": tax, "schedule_d_capital_loss_carryover": capital_loss_carryover}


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
