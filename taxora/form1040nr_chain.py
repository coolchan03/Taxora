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
