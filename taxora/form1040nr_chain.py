"""Form 1040-NR (2025) income lines 1 through 8, line 9 effectively connected income, 10, 11a, 11b.

Pinned source: f1040nr--2025.pdf (sha256 aa1c0523595ad630e097e41d42a35cbc7fa04685633a842d9ff4a7aa7b478c7a),
pages 1-2 printed text.
Printed lines: 1z = 1a + 1b + 1c + 1d + 1e + 1f + 1g + 1h (1i, 1j reserved; 1k treaty-exempt);
9 = 1z + 2b + 3b + 4b + 5b + 7a + 8, effectively connected portion only;
11a = 9 - 10; 11b = 11a.

Effectively-connected split: each of lines 2b, 3b, 4b, 5b, 7a and 8 needs an explicit ECI portion
in eci_split. The non-effectively-connected remainder is reported as non_effectively_connected and
is NOT in line 9. Wages (line 1) are treated as effectively connected by the printed line 1 heading.

Refused (no silent defaults): any treaty-exempt amount on line 1k, any nonzero reserved line 6,
missing inputs, ECI portions outside the sign-bounded range of the item, and withholding inputs
(not accepted as arguments at all). Line 3a qualified dividends are accepted but not summed.
Exact Decimal money via taxora.money.
"""
from decimal import Decimal
import re

from taxora.money import money
from taxora.diagnostics import refuse

ZERO = Decimal("0.00")
WAGE_FIELDS = ("w2_wages", "household_wages", "unreported_tips", "medicaid_waiver",
               "dependent_care", "adoption_benefits", "form_8919_wages", "other_earned")
ECI_FIELDS = ("taxable_interest", "ordinary_dividends", "ira_taxable", "pensions_taxable",
              "capital_gain", "schedule1_line8")  # lines 2b, 3b, 4b, 5b, 7a, 8


def _req(name, value):
    if value is None:
        match = re.search(r"line ([0-9]+[a-z]?)", name)
        line = match.group(1) if match else "input"
        raise refuse("Form 1040-NR", line,
                     f"Required input is missing for {name}.",
                     "Enter the reviewed amount or explicitly document why the line is zero.")
    try:
        return money(value)
    except (TypeError, ValueError):
        match = re.search(r"line ([0-9]+[a-z]?)", name)
        line = match.group(1) if match else "input"
        _refused(line, f"Invalid amount supplied for {name}.",
                 "Enter a finite reviewed amount with no more than two decimal places.")


def _refused(line, message, fix):
    raise refuse("Form 1040-NR", line, message, fix)


def compute_income(*, w2_wages, household_wages, unreported_tips, medicaid_waiver,
                   dependent_care, adoption_benefits, form_8919_wages, other_earned,
                   treaty_exempt_1k, reserved_line_6, taxable_interest, ordinary_dividends,
                   ira_taxable, pensions_taxable, capital_gain, schedule1_line8,
                   adjustments_line10, eci_split, qualified_dividends_3a=None) -> dict:
    wages = {
        "1a": _req("line 1a W-2 wages", w2_wages),
        "1b": _req("line 1b household employee wages", household_wages),
        "1c": _req("line 1c unreported tip income", unreported_tips),
        "1d": _req("line 1d Medicaid waiver payments", medicaid_waiver),
        "1e": _req("line 1e dependent care benefits", dependent_care),
        "1f": _req("line 1f adoption benefits", adoption_benefits),
        "1g": _req("line 1g Form 8919 wages", form_8919_wages),
        "1h": _req("line 1h other earned income", other_earned),
    }
    treaty = _req("line 1k treaty-exempt income", treaty_exempt_1k)
    if treaty != ZERO:
        _refused("1k", "Treaty-exempt income cannot be computed by this reviewed chain.",
                 "Complete and review the treaty position before entering Form 1040-NR line 1k.")
    reserved = _req("line 6 (reserved)", reserved_line_6)
    if reserved != ZERO:
        _refused("6", "Form 1040-NR line 6 is reserved and cannot contain a nonzero amount.",
                 "Enter zero for reserved line 6 and report the amount on its applicable line.")
    if qualified_dividends_3a is not None:
        _req("line 3a qualified dividends", qualified_dividends_3a)  # accepted, not summed

    l1z = sum(wages.values(), ZERO)

    totals = {
        "2b": _req("line 2b taxable interest", taxable_interest),
        "3b": _req("line 3b ordinary dividends", ordinary_dividends),
        "4b": _req("line 4b IRA taxable amount", ira_taxable),
        "5b": _req("line 5b pensions taxable amount", pensions_taxable),
        "7a": _req("line 7a capital gain or loss", capital_gain),
        "8": _req("line 8 Schedule 1 additional income", schedule1_line8),
    }
    eci_by_field = {"2b": "taxable_interest", "3b": "ordinary_dividends", "4b": "ira_taxable",
                    "5b": "pensions_taxable", "7a": "capital_gain", "8": "schedule1_line8"}
    if not isinstance(eci_split, dict):
        _refused("ECI split", "ECI split must be a mapping of effectively connected portions.",
                 "Provide a reviewed effectively connected portion for each supported income line.")
    eci = {}
    for line, field in eci_by_field.items():
        if eci_split.get(field) is None:
            _refused(line, f"Missing effectively connected portion for {field}.",
                     f"Enter the reviewed effectively connected portion for Form 1040-NR line {line}.")
        portion = _req(f"effectively connected portion of {field}", eci_split[field])
        total = totals[line]
        low, high = min(ZERO, total), max(ZERO, total)
        if not (low <= portion <= high):
            _refused(line,
                     f"Effectively connected portion of {field} is outside the item amount.",
                     f"Enter an ECI portion between zero and the reported Form 1040-NR line {line} amount.")
        eci[line] = portion

    non_eci = sum((totals[k] - eci[k] for k in totals), ZERO)
    l9 = l1z + sum(eci.values(), ZERO)
    l10 = _req("line 10 adjustments to income", adjustments_line10)
    l11a = l9 - l10

    result = {**wages, "1z": l1z}
    result.update({f"{k}_total": v for k, v in totals.items()})
    result.update({f"{k}_eci": v for k, v in eci.items()})
    result.update({"9": l9, "10": l10, "11a": l11a, "11b": l11a,
                   "non_effectively_connected": non_eci})
    return result


def compute_return(income_inputs, deductions, *, tax=None, settlement=None) -> dict:
    """Compose reviewed Form 1040-NR income, deductions, tax, and settlement.

    Itemized deductions, QBI, estate/trust exemptions, and Schedule 1-A are
    supplied as reviewed source amounts. Eligibility is not inferred here.
    Optional tax and settlement inputs extend the result through line 38.
    """
    if not isinstance(income_inputs, dict):
        _refused("income inputs", "Form 1040-NR income inputs must be an object.",
                 "Provide the reviewed Form 1040-NR income and ECI split inputs.")
    if not isinstance(deductions, dict) or set(deductions) != {
        "line12", "line12_kind", "india_standard_eligible_reviewed",
        "line13a", "qbi_eligibility_reviewed", "line13b", "entity_type",
        "line13c", "line13c_reviewed",
    }:
        _refused("12-15 inputs", "Form 1040-NR deductions must include the complete reviewed lines 12-13c input set.",
                 "Provide reviewed line 12-13c amounts, deduction basis, entity type, and eligibility confirmations.")
    try:
        income = compute_income(**income_inputs)
    except TypeError:
        _refused("income inputs", "Form 1040-NR income inputs do not match the supported income fields.",
                 "Provide every supported income line and ECI split input exactly once.")

    kind = deductions["line12_kind"]
    if kind not in ("itemized", "india_standard"):
        _refused("12", "Line 12 must be reviewed itemized deductions or the limited India treaty standard deduction.",
                 "Select Schedule A (Form 1040-NR) itemized deductions or confirm Article 21(2) standard-deduction eligibility.")
    india_reviewed = deductions["india_standard_eligible_reviewed"]
    if type(india_reviewed) is not bool:
        _refused("12", "India treaty standard-deduction eligibility must be a reviewed yes/no value.",
                 "Confirm the taxpayer qualifies under Article 21(2) of the U.S.-India treaty.")
    if kind == "india_standard" and not india_reviewed:
        _refused("12", "The standard deduction is limited to reviewed eligible India treaty students or apprentices.",
                 "Use reviewed Schedule A (Form 1040-NR) itemized deductions unless Article 21(2) eligibility is confirmed.")
    qbi_reviewed = deductions["qbi_eligibility_reviewed"]
    line13c_reviewed = deductions["line13c_reviewed"]
    if type(qbi_reviewed) is not bool or type(line13c_reviewed) is not bool:
        _refused("13a/13c", "QBI and additional-deduction review confirmations must be boolean values.",
                 "Confirm the source workpapers and eligibility for lines 13a and 13c.")
    entity_type = deductions["entity_type"]
    if entity_type not in ("individual", "estate", "trust"):
        _refused("13b", "Form 1040-NR entity type must be individual, estate, or trust.",
                 "Select the reviewed taxpayer entity type.")

    amounts = {}
    for line in ("12", "13a", "13b", "13c"):
        value = _req(f"line {line}", deductions[f"line{line}"])
        if value < ZERO:
            _refused(line, f"Form 1040-NR line {line} deduction cannot be negative.",
                     "Enter zero or the reviewed allowable deduction amount.")
        amounts[line] = value
    if amounts["13a"] and not qbi_reviewed:
        _refused("13a", "A QBI deduction requires a reviewed eligibility determination.",
                 "Complete the Form 8995 or 8995-A review before entering line 13a.")
    if amounts["13b"] and entity_type == "individual":
        _refused("13b", "Individuals cannot claim the Form 1040-NR line 13b estate or trust exemption.",
                 "Enter zero for an individual; estates and trusts must provide their reviewed exemption amount.")
    if not line13c_reviewed:
        _refused("13c", "Additional deductions require a reviewed Schedule 1-A result.",
                 "Complete the applicable Schedule 1-A review before entering line 13c.")

    line14 = sum((amounts[key] for key in ("12", "13a", "13b", "13c")), ZERO)
    line15 = max(ZERO, income["11b"] - line14)
    lines = {"11b": income["11b"], **amounts, "14": line14, "15": line15}
    result = {"tax_year": 2025, "lines": lines, "income_lines": income,
            "line12_kind": kind,
            "source_evidence": {
                "form_url": "https://www.irs.gov/pub/irs-prior/f1040nr--2025.pdf",
                "instructions_url": "https://www.irs.gov/instructions/i1040nr",
                "form_sha256": "aa1c0523595ad630e097e41d42a35cbc7fa04685633a842d9ff4a7aa7b478c7a",
            },
            "return_complete": False}
    if tax is not None:
        if not isinstance(tax, dict) or set(tax) != {
            "filing_status", "filing_status_reviewed", "qualified_dividends",
            "unsupported_tax_forms_absent_reviewed",
        }:
            _refused("16", "Form 1040-NR line 16 tax requires a complete reviewed tax-method input.",
                     "Provide reviewed filing status, effectively connected qualified dividends, and confirmation that unsupported tax forms do not apply.")
        status = tax["filing_status"]
        if status not in ("single", "mfs", "qss"):
            _refused("16", "Form 1040-NR tax status must be Single, Married filing separately, or Qualifying surviving spouse.",
                     "Enter the reviewed Form 1040-NR filing status; other statuses require a separate return path.")
        if tax["filing_status_reviewed"] is not True or tax["unsupported_tax_forms_absent_reviewed"] is not True:
            _refused("16", "Filing status and tax-form applicability must be reviewed before calculating line 16.",
                     "Confirm individual filing status and that Form 8615, Form 8814, Form 4972, Form 4952 adjustments, Schedule D special-rate worksheet, and Schedule J do not apply.")
        if entity_type != "individual":
            _refused("16", "Estate and trust tax requires the Form 1040-NR Tax Rate Schedule W, which is not supported in this path.",
                     "Use the reviewed Form 1040-NR estate or trust tax-rate workpaper before calculating line 16.")
        if income["7a_eci"] != ZERO:
            _refused("16", "Capital gains or losses require the reviewed Schedule D tax worksheet, which is not supported in this path.",
                     "Complete and review the Form 1040-NR Schedule D tax worksheet before calculating line 16.")
        qdiv = _req("line 3a qualified dividends", tax["qualified_dividends"])
        if qdiv < ZERO or qdiv > income["3b_eci"]:
            _refused("3a", "Effectively connected qualified dividends must be nonnegative and no greater than line 3b effectively connected ordinary dividends.",
                     "Enter the reviewed qualified-dividend amount included in effectively connected ordinary dividends.")
        from .individual_regular_tax import preferential_tax
        from .tax_table_2025 import HTML_SHA256, TABLE_SHA256, SOURCE as TAX_TABLE_SOURCE
        tax_cents, tax_trace = preferential_tax(
            int(line15 * 100), int(qdiv * 100), 0, status)
        lines["3a"] = qdiv
        lines["16"] = Decimal(tax_cents).scaleb(-2).quantize(Decimal("0.01"))
        result["tax_trace"] = tax_trace
        result["source_evidence"]["tax_table_url"] = TAX_TABLE_SOURCE
        result["source_evidence"]["tax_table_sha256"] = TABLE_SHA256
        result["source_evidence"]["tax_table_source_html_sha256"] = HTML_SHA256
    if settlement is not None:
        if tax is None:
            _refused("17-38", "Form 1040-NR settlement requires a calculated line 16 tax result.",
                     "Calculate and review the Form 1040-NR income tax before entering settlement amounts.")
        fields = {
            "line17", "line19", "line20", "line23a", "line23b", "line23c",
            "line25a", "line25b", "line25c", "line25e", "line25f", "line25g",
            "line26", "line27", "line28", "line29", "line30", "line31",
            "line35a", "line36", "line38",
        }
        if not isinstance(settlement, dict) or set(settlement) != fields:
            _refused("17-38", "Form 1040-NR settlement requires the complete reviewed lines 17-38 input set.",
                     "Provide each reviewed tax, credit, withholding, payment, refund, carryforward, and penalty amount; enter zero explicitly when none applies.")
        payment = {}
        for line, value in settlement.items():
            payment[line] = _req(f"line {line.removeprefix('line')}", value)
            if payment[line] < ZERO:
                _refused(line.removeprefix("line"), "Form 1040-NR tax, credit, payment, refund, or penalty amount cannot be negative.",
                         "Enter zero or the reviewed positive amount for this line.")
        if payment["line27"] != ZERO:
            _refused("27", "Form 1040-NR line 27 is reserved.",
                     "Enter zero on reserved line 27 and report any payment on its applicable line.")
        line18 = lines["16"] + payment["line17"]
        line21 = payment["line19"] + payment["line20"]
        if line21 > line18:
            _refused("19/20", "Nonrefundable credits on lines 19 and 20 cannot exceed tax on line 18.",
                     "Reconcile the child/dependent and Schedule 3 credits to their applicable tax limits.")
        line22 = line18 - line21
        line23d = payment["line23a"] + payment["line23b"] + payment["line23c"]
        line24 = line22 + line23d
        line25d = payment["line25a"] + payment["line25b"] + payment["line25c"]
        line32 = sum((payment[f"line{number}"] for number in (28, 29, 30, 31)), ZERO)
        line33 = sum((line25d, payment["line25e"], payment["line25f"],
                      payment["line25g"], payment["line26"], line32), ZERO)
        line34 = max(ZERO, line33 - line24)
        if payment["line35a"] + payment["line36"] != line34:
            _refused("35a/36", "Refund and estimated-tax carryforward must equal the Form 1040-NR overpayment on line 34.",
                     "Allocate the full line 34 overpayment between the line 35a refund and line 36 carryforward.")
        line37 = max(ZERO, line24 - line33)
        lines.update({"17": payment["line17"], "18": line18,
                      "19": payment["line19"], "20": payment["line20"], "21": line21,
                      "22": line22, "23a": payment["line23a"], "23b": payment["line23b"],
                      "23c": payment["line23c"], "23d": line23d, "24": line24,
                      "25a": payment["line25a"], "25b": payment["line25b"],
                      "25c": payment["line25c"], "25d": line25d,
                      "25e": payment["line25e"], "25f": payment["line25f"],
                      "25g": payment["line25g"], "26": payment["line26"],
                      "27": payment["line27"], "28": payment["line28"],
                      "29": payment["line29"], "30": payment["line30"],
                      "31": payment["line31"], "32": line32, "33": line33,
                      "34": line34, "35a": payment["line35a"],
                      "36": payment["line36"], "37": line37, "38": payment["line38"]})
    return result

def review_record(record):
    """Validate and calculate a reviewed Form 1040-NR income record."""
    if not isinstance(record, dict) or set(record) != {"inputs"}:
        _refused("review record", "Form 1040-NR review requires an inputs field.",
                 "Provide exactly the reviewed Form 1040-NR income inputs.")
    inputs=record["inputs"]
    if not isinstance(inputs, dict):
        _refused("review record", "Form 1040-NR review inputs must be an object.",
                 "Provide the reviewed Form 1040-NR income input object.")
    try:
        return compute_income(**inputs)
    except TypeError:
        _refused("review record", "Form 1040-NR review inputs do not match the supported fields.",
                 "Provide every supported Form 1040-NR income and ECI input exactly once.")
