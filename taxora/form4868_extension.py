"""Form 4868 (2025), Application for Automatic Extension of Time To File: Part II lines 4-9, due dates,
the paper mailing address table and the electronic payment confirmation number.

Sources (pinned): f4868--2025.pdf (including its instructions pages 2-4), data/irs-2025-pdf-sha256.json.
  line 6 = line 4 - line 5 (balance due, not below zero); line 7 = amount paid with the extension (entered);
  calendar-year 2025 return: due April 15, 2026; extended due date October 15, 2026 (six months);
  fiscal-year return ending on an ISO date: due the 15th day of the 4th month after the year end, extended
  six months later (the form must be filed on paper);
  out of country on the due date (line 8): two extra months without filing, June 15, 2026 for a calendar year;
  Form 1040-NR with no wages subject to withholding (line 9): June 15, 2026 for a calendar year;
  paper mailing addresses: the state/foreign rows printed on page 4 of f4868--2025.pdf;
  electronic payment confirmation number: typed from the payment confirmation and kept with the records.
Refused (ValueError): an invalid or missing tax year end; a fiscal-year flag without a year end;
negative amounts; line 7 above the balance due plus any estimated overpayment is allowed, so only negative
values are refused; an unreviewed input; an unknown state or inconsistent foreign flags.
Interest still runs on tax unpaid after the original due date; this module doesn't compute it.
"""
from datetime import date
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
STATES_A = frozenset("AL FL GA LA MS NC SC TN TX".split())
STATES_B = frozenset("AZ AR NM OK".split())
STATES_C = frozenset("CT DE DC IL IN IA KY ME MD MA MN MO NH NJ NY PA RI VT VA WV WI".split())
STATES_D = frozenset("AK CA CO HI ID KS MI MT NE NV ND OH OR SD UT WA WY".split())
ALL_STATES = STATES_A | STATES_B | STATES_C | STATES_D
_ADDRESS_PAYMENT_A = "Internal Revenue Service, P.O. Box 1302, Charlotte, NC 28201-1302"
_ADDRESS_NO_PAYMENT_A = "Department of the Treasury, Internal Revenue Service Center, Austin, TX 73301-0045"
_ADDRESS_PAYMENT_BC = "Internal Revenue Service, P.O. Box 931300, Louisville, KY 40293-1300"
_ADDRESS_NO_PAYMENT_C = "Department of the Treasury, Internal Revenue Service Center, Kansas City, MO 64999-0045"
_ADDRESS_NO_PAYMENT_D = "Department of the Treasury, Internal Revenue Service Center, Ogden, UT 84201-0045"
_ADDRESS_PAYMENT_FOREIGN = "Internal Revenue Service, P.O. Box 1303, Charlotte, NC 28201-1303 USA"
_ADDRESS_NO_PAYMENT_FOREIGN = "Department of the Treasury, Internal Revenue Service Center, Austin, TX 73301-0215 USA"
_ADDRESS_NO_PAYMENT_FOREIGN_ESTATE = "Department of the Treasury, Internal Revenue Service Center, Kansas City, MO 64999-0045 USA"


def _a(label, v):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0:
        raise refuse('Form 4868', 'n/a', f"Form 4868 {label} cannot be negative.", f"Form 4868 {label} cannot be negative.")
    return m


def _date(value):
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return date.fromisoformat(value.strip())
        except ValueError:
            pass
    raise refuse('Form 4868', 'Tax year ending', "Enter the tax year ending date as YYYY-MM-DD.",
                 "Enter the tax year ending date as YYYY-MM-DD.")


def _due(year, month, day, add_months):
    index = year * 12 + (month - 1) + add_months
    return date(index // 12, index % 12 + 1, day)


def _calendar_tax_year(end):
    return end == date(2025, 12, 31)


def extension(*, estimated_total_tax, total_payments, amount_paying="0", out_of_country=False, form_1040nr_no_wages=False,
              fiscal_year=False, tax_year_end=None, payment_confirmation=None, reviewed):
    if reviewed is not True:
        raise refuse('Form 4868', 'n/a', "Form 4868 requires an explicitly reviewed input set.",
                     "Review the amounts and extension facts, then mark the input set reviewed.")
    if fiscal_year and tax_year_end is None:
        raise refuse('Form 4868', 'Tax year ending', "Form 4868 fiscal-year filers need the tax year ending date.",
                     "Enter the fiscal year ending date as YYYY-MM-DD.")
    end = _date(tax_year_end) if tax_year_end is not None else date(2025, 12, 31)
    l4, l5, l7 = _a("line 4", estimated_total_tax), _a("line 5", total_payments), _a("line 7", amount_paying)
    if _calendar_tax_year(end):
        original = date(2026, 6, 15) if form_1040nr_no_wages else date(2026, 4, 15)
        auto = date(2026, 6, 15) if out_of_country else None
        extended = date(2026, 10, 15)
    else:
        original = _due(end.year, end.month, 15, 6 if form_1040nr_no_wages else 4)
        auto = _due(original.year, original.month, 15, 2) if out_of_country else None
        extended = _due(original.year, original.month, 15, 6)
    result = {
        "line4": l4, "line5": l5, "line6": max(ZERO, l4 - l5), "line7": l7,
        "tax_year_end": end, "original_due_date": original,
        "automatic_out_of_country_date": auto, "extended_due_date": extended,
        "fiscal_year": not _calendar_tax_year(end),
    }
    if payment_confirmation is not None:
        text = str(payment_confirmation).strip()
        if len(text) > 120 or any(ord(c) < 32 for c in text):
            raise refuse('Form 4868', 'Confirmation number', "The payment confirmation number must be one line of at most 120 characters.",
                         "Enter the confirmation number as one line of 120 characters or fewer.")
        if text:
            result["payment_confirmation"] = text
    return result


def filing_address(*, state=None, making_payment, foreign=False, apo_fpo=False, section_933=False,
                   form_2555_or_4563=False, dual_status=False, nonpermanent_guam_usvi=False,
                   form_1040nr=False, form_1040ss=False, foreign_estate_or_trust=False):
    """Return the page 4 paper mailing address for Form 4868 as {kind, address}.

    state is the two-letter postal abbreviation for a domestic filer. making_payment chooses the
    payment address or the no-payment address. Foreign and special-status flags select the foreign row.
    """
    if type(making_payment) is not bool:
        raise refuse('Form 4868', 'Mailing address', "Say whether you are making a payment with Form 4868.",
                     "Set making_payment to true or false.")
    foreign_row = (foreign or apo_fpo or section_933 or form_2555_or_4563 or dual_status
                   or nonpermanent_guam_usvi)
    if foreign_estate_or_trust and not form_1040nr:
        raise refuse('Form 4868', 'Mailing address', "Foreign estate and trust filers must be Form 1040-NR filers.",
                     "Set form_1040nr when the filer is a foreign estate or trust.")
    if form_1040nr or form_1040ss:
        if foreign_estate_or_trust:
            payment = _ADDRESS_PAYMENT_FOREIGN
            no_payment = _ADDRESS_NO_PAYMENT_FOREIGN_ESTATE
            group = "foreign estate or trust Form 1040-NR"
        elif foreign_row:
            payment = _ADDRESS_PAYMENT_FOREIGN
            no_payment = _ADDRESS_NO_PAYMENT_FOREIGN
            group = "foreign or special-status filer"
        else:
            payment = _ADDRESS_PAYMENT_FOREIGN
            no_payment = _ADDRESS_NO_PAYMENT_FOREIGN
            group = "all other Form 1040-NR and Form 1040-SS"
    elif foreign_row:
        payment, no_payment, group = _ADDRESS_PAYMENT_FOREIGN, _ADDRESS_NO_PAYMENT_FOREIGN, "foreign or special-status filer"
    else:
        code = (state or "").strip().upper()
        if code not in ALL_STATES:
            raise refuse('Form 4868', 'Mailing address', "Enter the two-letter state abbreviation for the filer's address.",
                         "Enter a state postal abbreviation, or set the foreign flag for a foreign address.")
        if code in STATES_A:
            payment, no_payment, group = _ADDRESS_PAYMENT_A, _ADDRESS_NO_PAYMENT_A, "Alabama/Florida/Georgia/Louisiana/Mississippi/North Carolina/South Carolina/Tennessee/Texas"
        elif code in STATES_B:
            payment, no_payment, group = _ADDRESS_PAYMENT_BC, _ADDRESS_NO_PAYMENT_A, "Arizona/Arkansas/New Mexico/Oklahoma"
        elif code in STATES_C:
            payment, no_payment, group = _ADDRESS_PAYMENT_BC, _ADDRESS_NO_PAYMENT_C, "Connecticut/Delaware/DC/Illinois/Indiana/Iowa/Kentucky/Maine/Maryland/Massachusetts/Minnesota/Missouri/New Hampshire/New Jersey/New York/Pennsylvania/Rhode Island/Vermont/Virginia/West Virginia/Wisconsin"
        else:
            payment, no_payment, group = _ADDRESS_PAYMENT_BC, _ADDRESS_NO_PAYMENT_D, "Alaska/California/Colorado/Hawaii/Idaho/Kansas/Michigan/Montana/Nebraska/Nevada/North Dakota/Ohio/Oregon/South Dakota/Utah/Washington/Wyoming"
    return {"kind": "payment" if making_payment else "no_payment", "address": payment if making_payment else no_payment,
            "group": group, "source": "f4868--2025.pdf page 4"}
