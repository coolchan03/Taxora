"""Schedule R-1 (Form 706) (Rev. August 2025), GST tax on a direct skip from a trust.

Sources (pinned, verified against data/irs-2025-pdf-sha256.json):
  f706sr1--2025.pdf (Part I and Part II lines 1-9)
  f706sr--2025.pdf page 3, Schedule R Part III line 9 ("Multiply line 8 by 40% (0.40)")
  i706--2025.pdf page 52, "How To Complete Schedule R-1 (Form 706)"
  i706--2025.pdf page 48, "Schedules R and R-1--Generation-Skipping Transfer Tax"

Part II arithmetic (printed form):
  line 2 = sum of column (iii) estate tax values for the property interests subject to the
           direct skip;
  line 3 = total from column (iii) from additional Parts II attached (entered);
  line 4 = line 2 + line 3 (total estate tax value);
  line 5 = estate taxes, state death taxes, and other charges borne by the listed interests;
  line 6 = line 4 - line 5 (tentative maximum direct skip from trust);
  line 7 = GST exemption allocated; i706: "Do not enter more than the amount on line 6";
  line 8 = line 6 - line 7;
  line 9 = line 8 / 3.5 (tax-inclusive GST tax due from the fiduciary).

When the property interests entered on line 2 will not bear the GST tax, i706 page 52 says
to use 40% (0.40). The sentence prints "multiply line 9 by 40%", which cannot mean the
line 9 result; the parallel official Schedule R Part III line 9 says "Multiply line 8 by
40% (0.40)" for direct skips where the transferred property does not bear the GST tax.
This module therefore uses line 9 = line 8 x 0.40 and returns property_bears_tax separately
for the reviewer. Reviewed 2026-12-30 from f706sr--2025.pdf page 3.

Part I lines 1-8 are name, EIN, address, date of death and filing due date fields. They
carry no arithmetic and are not computed here.

Rounded half-up to whole cents (taxora.money cent rule). Refused (ValueError): unreviewed;
no property interest; negative or non-numeric amounts; line 5 above line 4; line 7 above
line 6. Not built: executor/fiduciary identity validation; whether the trust is a skip
person or the transfer is a direct skip; the GST exemption cap (Schedule R Part I line 1).
"""
from decimal import ROUND_HALF_UP, Decimal

from taxora.diagnostics import refuse
from taxora.money import CENT, money

FORM = "Schedule R-1 (Form 706)"
ZERO = Decimal("0.00")
DIVISOR = Decimal("3.5")
TAX_RATE = Decimal("0.40")
SOURCES = {
    "f706sr1--2025.pdf": "4b89ceb794693f5c35f2a55eb499da3935b99d4d183f298a3d4581364ad93509",
    "f706sr--2025.pdf": "a406ee6ea2b3c2d457251c85f42c14140a79b4bde434dfe9734a2a43c00e49e9",
    "i706--2025.pdf": "2a770dc8b7866838395d272b0ccfd4c6d4dc24efa6a1d9adf05c28f19f3d0411",
}


def _cents(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def _amount(line, label, value):
    if value is None or (isinstance(value, str) and not value.strip()):
        raise refuse(FORM, line, f"Missing Schedule R-1 {label}; enter 0 if none.",
                     f"Enter Schedule R-1 {label}; enter 0 if none.")
    text = value.strip() if isinstance(value, str) else str(value)
    amount = money(text)
    if amount < 0:
        raise refuse(FORM, line, f"Schedule R-1 {label} can't be negative.",
                     f"Enter Schedule R-1 {label} as zero or a positive amount.")
    return amount


def _item_amount(index, value):
    if isinstance(value, dict):
        if "value" not in value:
            raise refuse(FORM, "1", f"Schedule R-1 column (iii) item {index} has no value.",
                         "Give each item's estate tax value as a number or as a value entry.")
        value = value["value"]
    return _amount("1", f"column (iii) item {index}", value)


def schedule_r1(*, items, line3, line5, line7, reviewed, property_bears_tax=True):
    """Figure Schedule R-1 Part II lines 2-9 from the column (iii) item values.

    items: estate tax values of the property interests subject to the direct skip.
    line3: total from additional Parts II attached.
    line5: estate taxes, state death taxes, and other charges borne by the listed interests.
    line7: GST exemption allocated (not more than line 6).
    property_bears_tax: False only when the property interests will not bear the GST tax.
    """
    if reviewed is not True:
        raise refuse(FORM, "n/a", "Schedule R-1 requires an explicitly reviewed input set.",
                     "Review the property values and GST exemption allocation, then mark the input set reviewed.")
    if type(property_bears_tax) is not bool:
        raise refuse(FORM, "9", "property_bears_tax must be true or false.",
                     "Set property_bears_tax to true or false.")
    if not isinstance(items, (list, tuple)) or not items:
        raise refuse(FORM, "1", "Schedule R-1 line 1 needs at least one property interest in column (iii).",
                     "Enter the estate tax value of each property interest subject to the direct skip.")
    l2 = sum((_item_amount(index, value) for index, value in enumerate(items, 1)), ZERO)
    l3 = _amount("3", "line 3", line3)
    l4 = l2 + l3
    l5 = _amount("5", "line 5", line5)
    if l5 > l4:
        raise refuse(FORM, "5", "Schedule R-1 line 5 can't be more than line 4.",
                     "Check lines 2, 3 and 5 so line 5 is not more than line 4.")
    l6 = l4 - l5
    l7 = _amount("7", "line 7", line7)
    if l7 > l6:
        raise refuse(FORM, "7", "Schedule R-1 line 7 can't be more than line 6.",
                     "Reduce the GST exemption allocated on line 7 so it is not more than line 6.")
    l8 = l6 - l7
    l9 = _cents(l8 / DIVISOR) if property_bears_tax else _cents(l8 * TAX_RATE)
    return {"2": l2, "3": l3, "4": l4, "5": l5, "6": l6, "7": l7, "8": l8, "9": l9,
            "property_bears_tax": property_bears_tax,
            "items": [str(_item_amount(index, value)) for index, value in enumerate(items, 1)],
            "sources": dict(SOURCES)}
