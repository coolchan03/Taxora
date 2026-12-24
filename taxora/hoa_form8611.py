"""2025 HOA low-income housing credit recapture, Form 8611 (Rev. 12-2021)."""
from decimal import Decimal, ROUND_HALF_UP
from hashlib import sha256
from io import BytesIO
from datetime import date

from pypdf import PdfReader, PdfWriter

from .money import money
from .reference_files import reference_path
from .source_registry import require_verified
from .irs_interest import compute as compute_interest
from .individual_payroll import digest as interest_digest
from .diagnostics import refuse

ZERO = Decimal("0.00")
RECAPTURE_RATES = {**{year: Decimal("0.333") for year in range(2, 12)},
                   12: Decimal("0.267"), 13: Decimal("0.200"),
                   14: Decimal("0.133"), 15: Decimal("0.067")}
SOURCE = require_verified("f8611", 2025)
FORM = reference_path("federal", "irs", "2025", "f8611--2021-12.pdf")


def _nonnegative(label, value):
    result = money(str(value))
    if result < ZERO:
        raise refuse("Form 8611", 'n/a', f"Form 8611 {label} cannot be negative.", 'Enter this amount as zero or more.')
    return result


def compute(data):
    """Compute Form 8611 lines 1-15 for one directly owned building.

    Qualified-basis changes, additions, unused-credit history and line 11 interest
    are reviewed source inputs. This module computes the recapture percentages,
    accelerated amount, net recapture, tax and remaining building credit.
    """
    required = {"building_id", "address", "bin", "placed_in_service", "prior_credits",
                "credits_from_basis_additions", "recapture_year", "prior_qualified_basis",
                "current_qualified_basis", "post_first_year_additions", "taxable_disposition",
                "set_aside_breached", "tax_exempt_bond", "bond_issuer", "bond_issue_date",
                "bond_name", "bond_cusip", "prior_recapture", "unused_credits",
                "unused_basis_addition_credits", "interest", "interest_vintages",
                "recapture_tax_year", "reviewed"}
    if type(data) is not dict or set(data) != required or data["reviewed"] is not True:
        raise refuse("Form 8611", 'n/a', "Review the Form 8611 building history and provide all recapture workpaper inputs.", 'Complete every recapture workpaper input and mark the building history reviewed.')
    for key in ("building_id", "address", "bin", "placed_in_service"):
        value = data[key]
        if (type(value) is not str or not value.strip() or not value.isprintable()
                or "|" in value or len(value) > 80):
            raise refuse("Form 8611", 'n/a', f"Form 8611 {key} must be a printable reviewed identifier.", 'Use printable text up to 80 characters with no vertical bar.')
    year = data["recapture_year"]
    if type(year) is not int or year not in RECAPTURE_RATES:
        raise refuse("Form 8611", 'n/a', "Form 8611 recapture year must be year 2 through 15 of the compliance period.", 'Enter a recapture year from 2 through 15 of the compliance period.')
    recapture_tax_year = data["recapture_tax_year"]
    if type(recapture_tax_year) is not int or not 1900 <= recapture_tax_year <= 2100:
        raise refuse("Form 8611", 'n/a', "Form 8611 needs the calendar tax year for the recapture return.", 'Enter the four-digit calendar tax year (1900-2100) for the recapture return.')
    if type(data["taxable_disposition"]) is not bool or type(data["set_aside_breached"]) is not bool:
        raise refuse("Form 8611", 'n/a', "Review the Form 8611 disposition and minimum set-aside tests.", 'Answer yes or no for the taxable disposition and minimum set-aside tests.')
    if type(data["tax_exempt_bond"]) is not bool:
        raise refuse("Form 8611", 'n/a', "Review whether the low-income building is financed with tax-exempt bonds.", 'Answer yes or no for whether the building is financed with tax-exempt bonds.')
    for key in ("bond_issuer", "bond_issue_date", "bond_name", "bond_cusip"):
        value = data[key]
        if type(value) is not str or not value.isprintable() or "|" in value:
            raise refuse("Form 8611", 'n/a', "Form 8611 tax-exempt bond details must be printable text.", 'Enter bond details as printable text with no vertical bar.')
        if data["tax_exempt_bond"] and not value.strip():
            raise refuse("Form 8611", 'n/a', "Complete all four Form 8611 tax-exempt bond fields.", 'Enter the issuer, issue date, bond name and CUSIP, or answer no to bond financing.')
        if not data["tax_exempt_bond"] and value:
            raise refuse("Form 8611", 'n/a', "Leave Form 8611 bond details blank when there is no bond financing.", 'Clear the bond detail fields, or answer yes to bond financing.')

    prior = _nonnegative("line 1 prior credits", data["prior_credits"])
    basis_credits = _nonnegative("line 2 basis-addition credits", data["credits_from_basis_additions"])
    if basis_credits > prior:
        raise refuse("Form 8611", '2', "Form 8611 line 2 cannot exceed line 1 prior credits.", 'Enter basis-addition credits no greater than the line 1 prior credits.')
    line3 = prior - basis_credits
    rate = RECAPTURE_RATES[year]
    line5 = (line3 * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    before = _nonnegative("prior qualified basis", data["prior_qualified_basis"])
    after = _nonnegative("current qualified basis", data["current_qualified_basis"])
    additions = _nonnegative("post-first-year basis additions", data["post_first_year_additions"])
    if data["taxable_disposition"] or data["set_aside_breached"]:
        basis_ratio = Decimal("1.000")
    else:
        if before == ZERO and after > ZERO:
            raise refuse("Form 8611", '6', "Form 8611 qualified basis needs a positive prior-year denominator.", 'Enter a positive prior-year qualified basis, or correct the current qualified basis.')
        gross_decrease = max(before - after, ZERO)
        eligible_decrease = max(gross_decrease - additions, ZERO)
        basis_ratio = (eligible_decrease / before if before else Decimal("0"))
        basis_ratio = basis_ratio.quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
    accelerated = (line5 * basis_ratio).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    prior_recapture = _nonnegative("prior recapture", data["prior_recapture"])
    if prior_recapture > accelerated:
        raise refuse("Form 8611", '7', "Form 8611 prior recapture cannot exceed the current accelerated portion.", 'Enter prior recapture no greater than the current accelerated portion.')
    line7 = accelerated - prior_recapture

    unused = _nonnegative("unused prior credits", data["unused_credits"])
    unused_basis = _nonnegative("unused basis-addition credits", data["unused_basis_addition_credits"])
    if unused_basis > unused:
        raise refuse("Form 8611", '9', "Unused basis-addition credits cannot exceed total unused credits.", 'Enter unused basis-addition credits no greater than total unused credits.')
    line9 = ((unused - unused_basis) * rate * basis_ratio).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP)
    if type(data["interest_vintages"]) is not list:
        raise refuse("Form 8611", '11', "Form 8611 line 11 requires reviewed interest-vintage workpapers.", 'Review the interest-vintage workpapers, or enter the reviewed line 11 interest.')
    interest = ZERO
    interest_details = []
    if data["interest_vintages"]:
        if _nonnegative("line 11 legacy interest", data["interest"]) != ZERO:
            raise refuse("Form 8611", '11', "Do not combine manual line 11 interest with computed interest vintages.", 'Enter interest either as manual line 11 or as computed vintages, not both.')
        prior_years = set()
        for vintage in data["interest_vintages"]:
            fields = {"prior_year", "prior_return_due_date_year", "recapture_amount", "prior_return_due_date",
                      "recapture_return_due_date", "filed_and_paid_date", "rates",
                      "source_id", "reviewed"}
            if type(vintage) is not dict or set(vintage) != fields or vintage["reviewed"] is not True:
                raise refuse("Form 8611", '11', "Each Form 8611 interest vintage needs reviewed prior-year dates, amount and rates.", 'Complete each interest vintage with reviewed dates, amount, rates and source.')
            prior_year = vintage["prior_year"]
            if type(prior_year) is not int or not 1900 <= prior_year < recapture_tax_year or prior_year in prior_years:
                raise refuse("Form 8611", '11', "Form 8611 interest vintages require unique completed prior tax years.", 'Use one interest vintage per completed prior tax year.')
            prior_years.add(prior_year)
            due_year = vintage["prior_return_due_date_year"]
            # A fiscal year beginning in prior_year and ending in its following September-November is due in the
            # January-March two years on, so the due date can fall up to two calendar years later.
            if type(due_year) is not int or due_year not in (prior_year, prior_year + 1, prior_year + 2):
                raise refuse("Form 8611", '11', "Form 8611 prior-year return due date year must match its calendar-year or following-year filing date.", 'Make the prior-year return due date year match its filing year.')
            if (type(vintage["prior_return_due_date"]) is not str
                    or not vintage["prior_return_due_date"].startswith(str(due_year) + "-")):
                raise refuse("Form 8611", '11', "Form 8611 prior-year interest must start on that year's reviewed unextended return due date.", "Start prior-year interest on that year's reviewed unextended return due date.")
            # Like the prior-year date above, a year's unextended due date falls in that year, the next (a
            # calendar-year 2025 return is due April 15, 2026) or, for a late fiscal year, the one after.
            if (type(vintage["recapture_return_due_date"]) is not str
                    or vintage["recapture_return_due_date"][:5] not in (f"{recapture_tax_year}-",
                                                                         f"{recapture_tax_year + 1}-",
                                                                         f"{recapture_tax_year + 2}-")):
                raise refuse("Form 8611", '11', "Form 8611 interest needs the recapture year's unextended return due date.", "Enter the recapture year's unextended return due date.")
            try:
                prior_due = date.fromisoformat(vintage["prior_return_due_date"])
                recapture_due = date.fromisoformat(vintage["recapture_return_due_date"])
                paid_date = date.fromisoformat(vintage["filed_and_paid_date"])
            except (TypeError, ValueError):
                raise refuse("Form 8611", '11', "Form 8611 interest dates must be valid YYYY-MM-DD dates.", 'Enter interest dates as valid YYYY-MM-DD dates.') from None
            if prior_due >= recapture_due or paid_date < prior_due:
                raise refuse("Form 8611", '11', "Form 8611 interest dates are not in chronological order.", 'Put the prior due date, recapture due date and paid date in chronological order.')
            end_date = min(vintage["recapture_return_due_date"], vintage["filed_and_paid_date"])
            interest_input = {"start_date": vintage["prior_return_due_date"], "end_date": end_date,
                              "amounts": [{"date": vintage["prior_return_due_date"], "kind": "amount_due",
                                           "amount": str(_nonnegative("vintage recapture", vintage["recapture_amount"])),
                                           "source_id": vintage["source_id"] + "-recapture"}],
                              "rates": vintage["rates"], "source_id": vintage["source_id"], "reviewed": True}
            computed_interest = compute_interest(interest_input, interest_digest(interest_input))
            interest += _nonnegative("computed interest", computed_interest["interest"])
            interest_details.append({"prior_year": prior_year, "recapture_amount": interest_input["amounts"][0]["amount"],
                                     "start_date": interest_input["start_date"], "end_date": end_date,
                                     "interest": computed_interest["interest"],
                                     "source_id": vintage["source_id"], "segments": computed_interest["segments"],
                                     "review_notes": computed_interest["review_notes"]})
    else:
        interest = _nonnegative("line 11 interest", data["interest"])
    line10 = max(line7 - line9, ZERO)
    line12 = line10 + interest
    line13 = max(unused - line9, ZERO)
    line14 = max(line12 - line13, ZERO)
    line15 = max(line13 - line12, ZERO)
    return {"form": "8611", "building_id": data["building_id"], "address": data["address"],
            "bin": data["bin"], "placed_in_service": data["placed_in_service"],
            "bond_issuer": data["bond_issuer"], "bond_issue_date": data["bond_issue_date"],
            "bond_name": data["bond_name"], "bond_cusip": data["bond_cusip"],
            "interest_vintages": interest_details,
            "lines": {1: prior, 2: basis_credits, 3: line3, 4: rate, 5: line5,
                      6: basis_ratio, 7: line7, 8: ZERO, 9: line9, 10: line10,
                      11: interest, 12: line12, 13: line13, 14: line14, 15: line15},
            "source": SOURCE}


def append_pdf(writer, identity, result):
    """Attach the official Form 8611 page for one recapture building."""
    source = FORM.read_bytes()
    if sha256(source).hexdigest() != SOURCE.sha256:
        raise refuse("Form 8611", 'n/a', "Unexpected Form 8611 revision.", 'Restore the pinned official Form 8611 file in the references folder.')
    if type(result) is not dict or result.get("form") != "8611":
        raise refuse("Form 8611", 'n/a', "Attach a computed Form 8611 result.", 'Pass the result of compute() for this building.')
    doc = PdfWriter()
    doc.append(PdfReader(BytesIO(source)), pages=[0])
    lines = result["lines"]
    def percent(value):
        return f"{value:.6f}".rstrip("0").rstrip(".").partition(".")
    rate_whole, _, rate_fraction = percent(lines[4])
    basis_whole, _, basis_fraction = percent(lines[6])
    fields = {"f1_1[0]": identity["name"], "f1_2[0]": identity["ein"],
              "f1_3[0]": result["address"], "f1_4[0]": result["bin"],
              "f1_5[0]": result["placed_in_service"],
              "f1_6[0]": result["bond_issuer"], "f1_7[0]": result["bond_issue_date"],
              "f1_8[0]": result["bond_name"], "f1_9[0]": result["bond_cusip"],
              "f1_10[0]": str(lines[1]), "f1_11[0]": str(lines[2]),
              "f1_12[0]": str(lines[3]), "f1_13[0]": rate_whole,
              "f1_14[0]": rate_fraction, "f1_15[0]": str(lines[5]),
              "f1_16[0]": basis_whole, "f1_17[0]": basis_fraction}
    for field, line in ((18, 7), (19, 8), (20, 9), (21, 10), (22, 11), (23, 12),
                        (24, 13), (25, 14), (26, 15)):
        fields[f"f1_{field}[0]"] = str(lines[line])
    doc.update_page_form_field_values(doc.pages[0], fields, auto_regenerate=False)
    buffer = BytesIO()
    doc.write(buffer)
    reader = PdfReader(buffer)
    reader.add_form_topname("Form8611")
    writer.append(reader)
