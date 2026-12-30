"""Schedule P (Form 706) (August 2025), Credit for Certain Foreign Taxes.

Sources (pinned, verified against data/irs-2025-pdf-sha256.json):
  f706scp--2025.pdf (the IRS file for Schedule P; page 1 Parts I-III)
  i706--2025.pdf pages 44-45, "Schedule P--Credit for Certain Foreign Taxes"

Part III arithmetic (printed form):
  line 6 = total foreign estate, inheritance, legacy and succession taxes imposed in the
           country on line 3, attributable to property in that country included in the
           gross estate;
  line 7 = adjusted gross estate;
  line 8 = adjusted value of property situated in that country and included in the
           gross estate;
  line 9 = section 2001 tax reduced by the credits under sections 2010 and 2012;
  line 10 = line 8 / line 7 x line 9 (federal estate tax attributable to the property);
  line 11 = smaller of line 6 or line 10, also entered on Form 706, Part II, line 13.

A separate Schedule P is filed for each foreign country.  The country names on line 1
are free text (up to the 14 printed boxes); lines 2-5 are free text; line 3 identifies
the country whose credit is computed on this copy.  The module does not decide whether
a treaty or statute allows the credit, whether the foreign tax was actually paid, or
whether Form 706-CE is attached.  Those stay with the reviewer.

Rounded half-up to whole cents (taxora.money cent rule).  Refused (ValueError):
unreviewed; missing or malformed identity, country list or text; more than 14
countries; negative amounts; line 7 not more than zero; line 8 above line 7.
"""
from decimal import ROUND_HALF_UP, Decimal

from taxora.diagnostics import refuse
from taxora.money import CENT, money

FORM = "Schedule P (Form 706)"
ZERO = Decimal("0.00")
MAX_COUNTRIES = 14
SOURCES = {
    "f706scp--2025.pdf": "0d821a022c21b38d18172253d4a7711cfc979f7b3f715fd0c0a630ccc66b0b65",
    "i706--2025.pdf": "2a770dc8b7866838395d272b0ccfd4c6d4dc24efa6a1d9adf05c28f19f3d0411",
}
_IDENTITY_KEYS = {"decedent_name", "decedent_ssn"}


def _cents(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def _text(line, label, value):
    if not isinstance(value, str) or not value.strip():
        raise refuse(FORM, line, f"Missing Schedule P {label}.",
                     f"Enter Schedule P {label}.")
    text = value.strip()
    if len(text) > 120 or any(ord(c) < 32 for c in text):
        raise refuse(FORM, line, f"Schedule P {label} must be one line of at most 120 characters.",
                     f"Shorten Schedule P {label} to one line of 120 characters or fewer.")
    return text


def _ssn(value):
    text = _text("SSN", "decedent's social security number", value)
    digits = text.replace("-", "").replace(" ", "")
    if len(digits) != 9 or not digits.isdigit():
        raise refuse(FORM, "SSN", "Schedule P decedent's social security number must have nine digits.",
                     "Enter the decedent's nine-digit social security number.")
    return digits          # the official box has 9 comb positions and formats the dashes


def _amount(line, label, value, *, required=True):
    if value is None or (isinstance(value, str) and not value.strip()):
        if required:
            raise refuse(FORM, line, f"Missing Schedule P {label}; enter 0 if none.",
                         f"Enter Schedule P {label}; enter 0 if none.")
        return ZERO
    text = value.strip() if isinstance(value, str) else str(value)
    amount = money(text)
    if amount < 0:
        raise refuse(FORM, line, f"Schedule P {label} can't be negative.",
                     f"Enter Schedule P {label} as zero or a positive amount.")
    return amount


def _countries(value):
    if not isinstance(value, (list, tuple)):
        raise refuse(FORM, "1", "Schedule P line 1 country list must be a list of names.",
                     "Enter the foreign countries on line 1 as a list, one name per box.")
    rows = []
    for index, item in enumerate(value, 1):
        if not isinstance(item, str) or not item.strip():
            raise refuse(FORM, "1", f"Schedule P line 1 country {index} is blank or not text.",
                         "Enter a country name or remove the blank row.")
        rows.append(_text("1", f"line 1 country {index}", item))
    if not rows:
        raise refuse(FORM, "1", "Schedule P line 1 needs at least one foreign country.",
                     "List the foreign countries for which a credit is claimed.")
    if len(rows) > MAX_COUNTRIES:
        raise refuse(FORM, "1", f"Schedule P line 1 has {MAX_COUNTRIES} printed country boxes; "
                     f"{len(rows)} were given.",
                     "List at most 14 countries; attach a statement for any remaining countries.")
    return rows


def schedule_p(*, identity, countries, tax_name, country_name, authority, citizenship,
               line6, line7, line8, line9, reviewed):
    """Figure Schedule P (Form 706) Part III lines 10-11 from reviewed entries.

    identity: mapping with decedent_name and decedent_ssn.
    countries: one to 14 foreign country names for Part I line 1.
    tax_name, country_name, authority, citizenship: Part II lines 2-5 free text.
    line6-line9: Part III reviewed amounts (line 6 foreign death taxes, line 7 gross
    estate, line 8 foreign property value, line 9 section 2001 tax less sections 2010
    and 2012 credits).
    """
    if reviewed is not True:
        raise refuse(FORM, "n/a", "Schedule P requires an explicitly reviewed input set.",
                     "Review the foreign tax, country and estate values, then mark the input set reviewed.")
    if not isinstance(identity, dict):
        raise refuse(FORM, "Identity", "Schedule P identity must be a mapping.",
                     "Give decedent_name and decedent_ssn.")
    unknown = sorted(set(identity) - _IDENTITY_KEYS)
    if unknown:
        raise refuse(FORM, "Identity", f"Unknown Schedule P identity field {unknown[0]!r}.",
                     "Use only decedent_name and decedent_ssn.")
    decedent_name = _text("Name", "decedent's name", identity.get("decedent_name"))
    decedent_ssn = _ssn(identity.get("decedent_ssn"))
    rows = _countries(countries)
    l2 = _text("2", "line 2 death tax name(s)", tax_name)
    l3 = _text("3", "line 3 country name", country_name)
    l4 = _text("4", "line 4 treaty or statute title", authority)
    l5 = _text("5", "line 5 citizenship", citizenship)
    l6 = _amount("6", "line 6 foreign death taxes", line6)
    l7 = _amount("7", "line 7 gross estate", line7)
    if l7 <= 0:
        raise refuse(FORM, "10", "Schedule P line 10 divides by line 7, so line 7 must be more than zero.",
                     "Enter the adjusted gross estate on line 7.")
    l8 = _amount("8", "line 8 foreign property value", line8)
    if l8 > l7:
        raise refuse(FORM, "8", "Schedule P line 8 can't be more than line 7.",
                     "Check lines 7 and 8; the foreign property value cannot exceed the gross estate.")
    l9 = _amount("9", "line 9 section 2001 tax less credits", line9)
    l10 = _cents(l8 * l9 / l7)
    l11 = min(l6, l10)
    country_lines = {f"1.{index}": name for index, name in enumerate(rows, 1)}
    lines = {**country_lines, "2": l2, "3": l3, "4": l4, "5": l5,
             "6": l6, "7": l7, "8": l8, "9": l9, "10": l10, "11": l11}
    return {
        "identity": {"decedent_name": decedent_name, "decedent_ssn": decedent_ssn},
        "countries": rows,
        **lines,
        "lines": lines,
        "sources": dict(SOURCES),
    }
