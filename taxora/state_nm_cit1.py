"""New Mexico Form CIT-1 for 2025 with Schedules CIT-A (three-factor apportionment), CIT-B (non-business income) and CIT-C (foreign dividends).

Built from the official 2025 CIT-1 form and instructions, hash-pinned in data/nm-2025-sources-sha256.json. Page 2 prints through
the NM-CIT1 static map (data/state_print_maps/NM-CIT1-2025.json); the Schedule CIT-A, CIT-B and CIT-C pages do not print.
Entered, not computed: Schedule CIT-CR credits, the loss worksheet RPD-41379, late interest, estimated-tax penalty.
Refused: special industry apportionment (contractors, airlines, railroads, truckers, banks, broadcasters, publishers).
"""
from decimal import Decimal

from taxora._state_lines import ZERO, whole
from taxora._state_sheet import at_most, sheet, total
from taxora.release_scope import require_state_package
from .diagnostics import refuse

FOUR = Decimal("0.0001")
FRANCHISE_TAX = 50
_KINDS = ("dividends", "interest", "rents", "royalties", "asset sales", "partnerships", "other")
ENTRY_CHOICES = {"apportionment": ("none", "three_factor", "sales_only")}


@sheet("NM", "Form CIT-1", "1 federal taxable income before losses; 1a captive reit costs added back; 1b exempt entity amounts added back; "
       "2 other states municipal interest; 3 unitary group additions; 5 federal special deductions; 6 us and new mexico bond interest; 7 cannabis expenses; "
       "9 unitary group subtractions; 17 new mexico loss deduction; 18 liquor license lessor deduction; 21 credits from schedule citcr; "
       "25 amended return refunds received; 27 estimated and extension payments; 28 oil and gas withholding; 29 pass through withholding; 32 late penalty; "
       "33 late interest; 36 applied to 2026; 38 refundable credits from schedule citcr; "
       "a1a inventory everywhere; a1b inventory new mexico; a2a real property everywhere; a2b real property new mexico; a3a personal property everywhere; "
       "a3b personal property new mexico; a4a net annual rent everywhere; a4b net annual rent new mexico; a6a payroll everywhere; a6b payroll new mexico; "
       "a7a sales everywhere; a7b sales new mexico; "
       + "; ".join(f"b{n}a nonbusiness {name} gross; b{n}b nonbusiness {name} expenses; b{n}d nonbusiness {name} new mexico" for n, name in enumerate(_KINDS, 1))
       + "; c1 foreign dividends schedule c 14; c2 subpart f schedule c 16c; c3 gilti net of deduction; c4 foreign gross up schedule c 18",
       signed="1 3 " + " ".join(f"b{n}a b{n}d" for n in range(1, 8)), apportionment="none", special_industry=False)
def compute(l, apportionment, special_industry):
    """a is Schedule CIT-A (property averages, 5 total property), b CIT-B (c net, d New Mexico) and c CIT-C; "8" is the CIT-C total."""
    require_state_package("NM")
    form = "Form CIT-1"
    if special_industry:
        raise refuse('State NM Cit1', 'n/a', f"{form}: a special industry has its own apportionment rules, which are not supported.", f"{form}: a special industry has its own apportionment rules, which are not supported.")
    if apportionment not in ENTRY_CHOICES["apportionment"]:
        raise refuse('State NM Cit1', 'n/a', f"{form}: apportionment is none, three_factor or sales_only.", f"{form}: apportionment is none, three_factor or sales_only.")
    at_most(form, l, "18", 50000, "50,000")
    l["4"] = total(l, "1", "1a", "1b", "2", "3")
    l["8"] = total(l, "c1", "c2", "c3", "c4")
    l["10"] = l["4"] - total(l, "5", "6", "7", "8", "9")
    l["11"] = l["15"] = ZERO
    for n in range(1, 8):
        net = l[f"b{n}c"] = l[f"b{n}a"] - l[f"b{n}b"]
        here = l[f"b{n}d"]
        if not min(ZERO, net) <= here <= max(ZERO, net):
            raise refuse('State NM Cit1', 'see message', f"{form} Schedule CIT-B line {n}: the New Mexico part has to be between zero and the net amount.", f"{form} Schedule CIT-B line {n}: the New Mexico part has to be between zero and the net amount.")
        l["11"] += net
        l["15"] += here
    l["12"] = l["10"] - l["11"]
    factors = [n for n in l if n[0] == "a"]
    percent = Decimal(100)
    if apportionment == "none":
        if any(l[n] for n in factors):
            raise refuse('State NM Cit1', 'n/a', f"{form}: choose three_factor or sales_only to use the Schedule CIT-A amounts, or clear them.", f"{form}: choose three_factor or sales_only to use the Schedule CIT-A amounts, or clear them.")
    else:
        for c in "ab":
            l["a4" + c] *= 8
            l["a5" + c] = total(l, *(f"a{n}{c}" for n in range(1, 5)))
        used = []
        for row, words in (("a5", "property"), ("a6", "payroll"), ("a7", "sales")):
            everywhere, here = l[row + "a"], l[row + "b"]
            if here > everywhere:
                raise refuse('State NM Cit1', 'n/a', f"{form} Schedule CIT-A: New Mexico {words} cannot be more than {words} everywhere.", f"{form} Schedule CIT-A: New Mexico {words} cannot be more than {words} everywhere.")
            if everywhere:
                l[row + "p"] = (here / everywhere * 100).quantize(FOUR)
                if apportionment == "three_factor" or row == "a7":
                    used.append(l[row + "p"])
        if not used:
            raise refuse('State NM Cit1', 'n/a', f"{form} Schedule CIT-A: enter the amounts everywhere; without them the State taxes all of the income.", f"{form} Schedule CIT-A: enter the amounts everywhere; without them the State taxes all of the income.")
        l["a8"], l["a9"] = sum(used), Decimal(len(used))
        percent = l["a10"] = (l["a8"] / len(used)).quantize(FOUR)
    l["13"] = percent
    l["14"] = whole(l["12"] * percent / 100)
    l["16"] = l["14"] + l["15"]
    at_most(form, l, "17", whole(max(ZERO, l["16"]) * Decimal("0.8")), "80 percent of line 16")
    l["19"] = l["16"] - l["17"] - l["18"]
    l["20"] = whole(max(ZERO, l["19"]) * Decimal("0.059"))
    at_most(form, l, "21", l["20"], "the tax on line 20")
    l["22"] = l["20"] - l["21"]
    l["23"] = Decimal(FRANCHISE_TAX)
    l["24"] = l["22"] + l["23"]
    l["26"] = l["24"] + l["25"]
    l["30"] = total(l, "27", "28", "29")
    l["31"] = max(ZERO, l["26"] - l["30"])
    at_most(form, l, "32", whole(l["31"] * Decimal("0.2")), "20 percent of the tax due")
    l["34"] = total(l, "31", "32", "33")
    l["35"] = max(ZERO, l["30"] - l["26"])
    at_most(form, l, "36", l["35"], "the overpayment on line 35")
    l["37"] = l["35"] - l["36"]
    l["39"] = l["37"] + l["38"]
