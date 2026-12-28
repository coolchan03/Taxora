"""Pennsylvania Form PA-41 (estates and trusts), 2025. Official form with instructions, hash-pinned in data/pa-2025-sources-sha256.json.

Tax is 3.07 percent. Losses never offset other classes of income. Entered: the class totals from the schedules, Schedule DD distributions,
Schedule N withholding for nonresident beneficiaries, credits, penalties. Refused: grantor trusts that report on the grantor's own return.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, whole
from taxora._state_sheet import at_most, sheet, total
from taxora.release_scope import require_state_package
from .diagnostics import refuse


@sheet("PA", "PA-41", "1 interest and gambling; 2 dividends and capital gain distributions; 3 business income; 4 sale of property; 5 rents and royalties; "
       "6 estate or trust income; 8 distributions schedule dd; 11 withheld for nonresident beneficiaries; 13 estimated payments and credits; "
       "14 withheld by entities schedule nrk1; 15 other state credit; 16 other credits schedule oc; 17 pa tax withheld; 19 use tax; "
       "21 penalties and interest; 25 credit to 2026", signed="3 4 5", income_reported_by_grantor=False)
def compute(l, income_reported_by_grantor):
    require_state_package("PA")
    if income_reported_by_grantor:
        raise refuse('State PA Fiduciary', 'n/a', "PA-41: this grantor trust's income belongs on the grantor's PA-40, not on this return.", "PA-41: this grantor trust's income belongs on the grantor's PA-40, not on this return.")
    l["7"] = sum((max(ZERO, l[str(n)]) for n in range(1, 7)), ZERO)
    at_most("PA-41", l, "8", l["7"], "the income on line 7")
    l["9"] = l["7"] - l["8"]
    l["10"] = whole(l["9"] * Decimal("0.0307"))
    l["12"] = l["10"] + l["11"]
    l["18"] = total(l, "13", "14", "15", "16", "17")
    owed = l["12"] + l["19"]
    l["20"] = max(ZERO, owed - l["18"])
    l["22"] = max(ZERO, owed + l["21"] - l["18"])
    l["23"] = max(ZERO, l["18"] - owed - l["21"])
    at_most("PA-41", l, "25", l["23"], "the overpayment on line 23")
    l["24"] = l["23"] - l["25"]
