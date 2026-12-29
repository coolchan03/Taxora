"""St. Louis 2025 Form E-1CR, credit for income taxes paid to other states or political subdivisions.

Built from the official Form E-1CR (Rev 02/16, blank calendar year box) posted by the City of St. Louis for
the 2026 filing season (tax year 2025), pinned in data/mo-2025-sources-sha256.json. The city keeps one form
with a blank year box, like Forms E-1, E-1R and E-234.
  Line 1: taxable net income earned in the other state or political subdivision (a part-year resident leaves
  out income earned while not a city resident).
  Line 2: earnings tax, 1 percent of line 1.
  Line 3: income tax paid to the other state or political subdivision.
  Line 4: resident credit claimed on the Missouri return (Form MO-CR).
  Line 5: line 3 less line 4.
  Line 6: the smaller of line 2 and line 5. One form is completed for each state or political subdivision and
  the line 6 amounts are added to Form E-1 line 7.
Whole cents. Refused: a line 4 credit larger than the line 3 tax paid to the other jurisdiction.
Entered, not computed: penalty and interest on the main E-1 return.
"""
from decimal import ROUND_HALF_UP, Decimal

from taxora._state_sheet import sheet
from taxora.release_scope import require_state_package
from .diagnostics import refuse


@sheet("MO", "St. Louis E-1CR",
       "1 taxable net income earned in other state or political subdivision; "
       "3 income tax paid to other state or political subdivision; "
       "4 resident credit claimed on state of missouri tax return",
       cents=True)
def compute_st_louis_e1cr(l):
    """Line 2 is 1 percent of line 1; line 6 is the smaller of line 2 and line 3 less line 4."""
    require_state_package("MO")
    form = "St. Louis E-1CR"
    l["2"] = (l["1"] * Decimal("0.01")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if l["4"] > l["3"]:
        message = f"{form} line 4: the credit claimed on the Missouri return cannot be more than the income tax paid to the other state or political subdivision on line 3."
        raise refuse("State MO E1CR", "4", message, message)
    l["5"] = l["3"] - l["4"]
    l["6"] = min(l["2"], l["5"])
