"""New Mexico 2025 Form PTE, Pass-Through Entities Tax Return (Sections 1 to 6, lines 1 to 46).

Built from the official 2025 PTE return and the 2025 Instructions for Form PTE, pinned in
data/nm-2025-sources-sha256.json. Whole dollars; percentages are entered as printed (for example 22.6270).
  Section 1: net income. Line 4 = 1 + 2 + 3; line 9 = line 4 less lines 5, 6, 7 and 8 (Schedule PTE-B,
  line 8, column 1); line 11 = line 9 x line 10 (Schedule PTE-A, line 5); line 13 = line 11 + line 12
  (Schedule PTE-B, line 9, column 2). Schedule PTE-A and PTE-B amounts are entered totals, not computed here.
  Section 2: withholding, only when withholding is elected. Line 16 = line 14 x 5.9%; line 18 = line 16 less
  line 17. Section 3: composite tax, only when composite is elected. Line 21 = line 19 x 5.9%.
  Section 4: entity-level tax, only when entity-level tax is elected. Line 22 has to equal line 13; line 24 =
  22 + 23; line 27 = line 24 less lines 25 and 26; line 29 = line 27 x 5.9%.
  Section 5: line 36 = lines 30 through 35. Section 6: line 37 = 18 + 21 + 29; line 39 = 37 + 38; tax due,
  penalty, interest, overpayment, amount applied to 2026 and refund follow the printed instructions.
Refused: an elected section with a missing or mismatched amount, an amount over line 13 (for withholding or
composite tax), a line 17 over line 16, lines 25 and 26 over line 24, line 45 over line 44, line 10 over 100.
Entered, not computed: PTE-A and PTE-B totals, the film credits, penalty and interest, the PTE-D owner listing,
and the rates printed on lines 15, 20 and 28 (5.9%).
"""
from decimal import Decimal

from taxora._state_lines import ZERO, whole
from taxora._state_sheet import at_most, sheet, total
from taxora.release_scope import require_state_package
from .diagnostics import refuse

RATE = Decimal("0.059")


def _refuse(line, message):
    raise refuse("State NM PTE", line, "Form PTE: " + message, "Form PTE: " + message)


@sheet("NM", "Form PTE",
       "1 ordinary business income or loss from federal form 1065 schedule k; 2 other income or loss from federal form 1065 schedule k; "
       "3 interest income from municipal bonds excluding new mexico bonds; 5 interest from us government obligations or federally-taxed new mexico bonds; "
       "6 allowable deductions from schedule k; 7 deduction for certain expenses related to a new mexico licensed cannabis business; "
       "8 total allocated income from schedule pte-b line 8 column 1; 10 average new mexico percentage from schedule pte-a line 5; "
       "12 new mexico allocated income from schedule pte-b line 9 column 2; 14 net income subject to pte withholding tax; "
       "17 withholding tax passed directly to owners; 19 net income subject to composite income tax; "
       "22 new mexico net income from line 13 for entity-level tax; 23 guaranteed payments required to be reported by partnerships; "
       "25 new mexico net capital gains deduction; 26 distributions not subject to entity-level tax; "
       "30 tax withheld from oil and gas proceeds; 31 tax withheld from distributions of a pass-through entity; "
       "32 estimated payments extension payments and overpayments applied from prior year; 33 approved film production tax credit; "
       "34 approved new film production tax credit; 35 approved new mexico film partner new film production credit; "
       "38 amended returns only 2025 refunds received and overpayments applied to 2026; 41 penalty; 42 interest; "
       "45 overpayment applied to 2026",
       signed="1 2", withholding=False, composite=False, entity_level=False)
def compute(l, withholding, composite, entity_level):
    """Sections 1 to 6. Each of withholding, composite and entity_level must be True to complete its section."""
    require_state_package("NM")
    for flag, name in ((withholding, "withholding"), (composite, "composite"), (entity_level, "entity-level")):
        if type(flag) is not bool:
            _refuse("n/a", f"the {name} election must be true or false.")
    at_most("Form PTE", l, "10", 100, "100 percent")
    l["4"] = l["1"] + l["2"] + l["3"]
    l["9"] = l["4"] - total(l, "5", "6", "7", "8")
    l["11"] = whole(l["9"] * l["10"] / 100)
    l["13"] = l["11"] + l["12"]

    if not withholding:
        if l["14"] or l["17"]:
            _refuse("14", "lines 14 and 17 are completed only when withholding is elected.")
        l["16"] = l["18"] = ZERO
    else:
        at_most("Form PTE", l, "14", max(ZERO, l["13"]), "line 13 net income")
        l["16"] = whole(l["14"] * RATE)
        at_most("Form PTE", l, "17", l["16"], "line 16 withholding tax")
        l["18"] = l["16"] - l["17"]

    if not composite:
        if l["19"]:
            _refuse("19", "line 19 is completed only when composite income tax is elected.")
        l["21"] = ZERO
    else:
        at_most("Form PTE", l, "19", max(ZERO, l["13"]), "line 13 net income")
        l["21"] = whole(l["19"] * RATE)

    if not entity_level:
        if any(l[k] for k in ("22", "23", "25", "26")):
            _refuse("22", "lines 22 through 26 are completed only when entity-level tax is elected.")
        l["24"] = l["27"] = l["29"] = ZERO
    else:
        if l["22"] != l["13"]:
            _refuse("22", "line 22 has to equal line 13 net income when entity-level tax is elected.")
        l["24"] = l["22"] + l["23"]
        if l["25"] + l["26"] > l["24"]:
            _refuse("25", "lines 25 and 26 cannot be more than the line 24 subtotal.")
        l["27"] = l["24"] - l["25"] - l["26"]
        l["29"] = whole(l["27"] * RATE)

    l["36"] = total(l, "30", "31", "32", "33", "34", "35")
    l["37"] = total(l, "18", "21", "29")
    l["39"] = l["37"] + l["38"]
    l["40"] = max(ZERO, l["39"] - l["36"])
    l["43"] = total(l, "40", "41", "42")
    l["44"] = max(ZERO, l["36"] - l["39"])
    at_most("Form PTE", l, "45", l["44"], "line 44 overpayment")
    l["46"] = l["44"] - l["45"]
