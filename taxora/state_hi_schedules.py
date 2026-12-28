"""Hawaii 2025 worksheets and schedules for Forms N-11 and N-15: itemized deductions, tax on capital gains, other-state credit, N-311, Schedules X and CR.

Sources (pinned in data/hi-2025-sources-sha256.json): N-11 instructions pages 20 and 32-33, N-15 instructions pages 27, 39 and 41, N-311, Schedule X and
Schedule CR (Rev. 2025). Whole dollars, 50 cents up.
  Itemized (N-11): medical over 7.5%, casualty over 10%, miscellaneous over 2% of Hawaii AGI; the total falls by the smaller of 80% of the deductions
  other than medical, investment interest, casualty and gambling, and 3% of AGI above $166,800 ($83,400 separate).
  Capital gains: tax on the larger of ordinary income and $24,000 / $36,000 (HOH) / $48,000 (joint) plus 7.25% of the rest, if less than the regular tax.
  N-311: credit per exemption by federal AGI, none from $40,000 single or $60,000 others. Schedule X: renters $50 per exemption (AGI under $30,000, net rent
  over $1,000); child care up to $10,000 / $20,000 x .25 to .15.
Entered: every credit on Schedule CR (from its own form). Refused: a separate filer's child care credit, credits above the unused amount.
"""
from decimal import Decimal

from taxora.entry_state_tables import grid, record
from taxora.release_scope import require_state_package
from taxora.whole_dollars import ZERO, amount, count, whole
from .diagnostics import refuse

MEDICAL_ETC = (("medical", "Medical and dental expenses"), ("income_or_sales_tax", "State and local income or sales tax (income limits apply)"), ("real_estate_tax", "Real estate taxes"),
               ("property_tax", "Personal property taxes"), ("other_taxes", "Other taxes"), ("mortgage_1098", "Home mortgage interest on Form 1098"),
               ("mortgage_other", "Home mortgage interest not on Form 1098"), ("points", "Points not on Form 1098"), ("investment", "Investment interest (N-158)"),
               ("cash_gifts", "Gifts by cash or check"), ("other_gifts", "Gifts other than cash"), ("gift_carryover", "Gift carryover"), ("casualty", "Casualty and theft losses"),
               ("employee", "Unreimbursed employee expenses"), ("preparation", "Tax preparation fees"), ("other_2_percent", "Other expenses (2% limit)"),
               ("other_full", "Other deductions, not limited"), ("gambling", "Part of those: gambling, casualty and theft losses"))
REFUNDABLE = {"1": "capital goods excise (N-312)", "2": "fuel tax for commercial fishers (N-163)", "3": "motion picture (N-340)", "4": "renewable energy (N-342)",
              "5": "important agricultural land (N-344)", "6": "research (N-346)", "7": "renewable fuels (N-360)", "8": "earned income (N-356)", "9": "claim of right (N-364)",
              "10a": "real property tax withheld by an entity", "10b": "regulated investment company"}
CARRYOVERS = {"14": "energy conservation", "15": "high technology investment", "16": "cesspool upgrade", "17": "technology infrastructure", "18": "hotel construction",
              "19": "residential construction", "20": "renewable energy before July 1, 2009", "21": "organic foods", "22": "renewable fuels before 2022", "23": "capital infrastructure (N-348)",
              "24": "earned income (N-356)", "25": "low-income housing (N-586)", "26": "vocational rehabilitation (N-884)", "27": "school repair (N-330)",
              "28": "nonrefundable renewable energy (N-342)", "29": "healthcare preceptor (N-358)", "30": "historic preservation (N-325)", "31": "nonrefundable renewable fuels (N-360)",
              "32": "pass-through entity (N-362)"}
ENTRY_TABLES = {
    "capital_gains": record(("long_term", "Hawaii net long-term capital gain"), ("net", "Hawaii net capital gain"), ("n158", "Form N-158 line 4e")),
    "other_state": record(("income", "Out-of-state income, gains included"), ("gain", "Long-term gains from outside Hawaii"), ("state_tax", "Tax paid to other states"),
                          ("foreign_tax", "Tax paid to foreign countries"), ("federal_credit", "Federal foreign tax credit used")),
    "n311": record(("persons", "Line 2: qualified persons", "count"), ("agency_children", "Line 3: minor children supported by public agencies", "count"),
                   ("spouse_agi", "Line 5: spouse's federal AGI (separate returns)")),
    "renters": record(("rent", "Line 5: rent paid"), ("exclusions", "Line 6: exclusions"), ("persons", "Line 8: qualified persons", "count"),
                      ("age_65", "Lines 9 and 10: you and your spouse age 65 or over", "count")),
    "child_care": record(("persons", "Qualifying persons", "count"), ("expenses", "Line 21(e): qualified expenses"), ("earned", "Line 23: your earned income"),
                         ("spouse_earned", "Line 24: spouse's earned income"), ("benefits", "Line 2: dependent care benefits"), ("carried_in", "Line 3: carried over from 2024"),
                         ("forfeited", "Line 4: forfeited or carried to 2026"), ("self_employed", "Line 12: part of line 2 from your own business")),
    "schedule_cr": grid(tuple((k, f"Line {k}: {v}") for k, v in REFUNDABLE.items()) + (("12", "Line 12: other state or foreign tax (blank when figured)"), ("13", "Line 13: enterprise zone (N-756)"))
                        + tuple((k, f"Line {k}: {v}") for k, v in CARRYOVERS.items()), ("amount", "Amount (lines 1-13)"), ("a", "(a) Carryover in"), ("b", "(b) New credit (lines 25-32)"),
                        ("c", "(c) Applied to 2025"))}
ENTRY_CAPTIONS = {"capital_gains": "Tax on Capital Gains Worksheet", "other_state": "Other State and Foreign Tax Credit Worksheet", "n311": "Form N-311 food/excise credit",
                  "renters": "Schedule X Part I: low-income renters", "child_care": "Schedule X Part II: child and dependent care", "schedule_cr": "Schedule CR tax credits", "child_restraint": "Bought a child passenger restraint system (5 credit)",
                  "disabled_people": "Blind, deaf or totally disabled taxpayers (Form N-172)", "spouse_65": "The spouse who is not disabled is 65 or over",
                  "earned_income": "Earned income (when claimed as a dependent)"}
STANDARD = {"1": 4400, "2": 8800, "3": 4400, "4": 6424, "5": 8800}


def _reader(name, entered):
    return lambda k: amount("Hawaii " + name, k.replace("_", " "), (entered or {}).get(k) or "0")


def standard_deduction(filing_status, dependent=False, earned_income="0"):
    require_state_package("HI")
    full = Decimal(STANDARD[filing_status])
    return min(full, max(Decimal(500), amount("Hawaii", "earned income", earned_income))) if dependent else full


def exemption(filing_status, exemptions, disabled=0, spouse_65=False):
    require_state_package("HI")
    n = count("Hawaii", "exemptions", exemptions)
    if not count("Hawaii", "disabled taxpayers", disabled, 2 if filing_status == "2" else 1):
        return Decimal(1144 * n)
    spouse = 1144 * (2 if spouse_65 else 1) if filing_status == "2" and disabled == 1 else 0
    return Decimal(7000 * disabled + spouse)


def limited_itemized(total, protected, agi, separate):
    """Total Itemized Deductions Worksheet."""
    require_state_package("HI")
    floor = 83400 if separate else 166800
    if protected >= total or agi <= floor:
        return total
    return total - min(whole((total - protected) * Decimal("0.8")), whole((agi - floor) * Decimal("0.03")))


def itemized_n11(entered, agi, separate):
    """Worksheets A-1 to A-6: lines 21a-21f and 22."""
    require_state_package("HI")
    n, over = _reader("itemized deductions", entered), lambda x, rate: max(ZERO, x - max(ZERO, whole(agi * Decimal(rate))))
    if n("gambling") > n("other_full"):
        raise refuse('State HI Schedules', 'n/a', "Hawaii itemized deductions: the gambling and casualty part cannot exceed the unlimited deductions.", "Hawaii itemized deductions: the gambling and casualty part cannot exceed the unlimited deductions.")
    l = {"21a": over(n("medical"), "0.075"), "21b": n("income_or_sales_tax") + n("real_estate_tax") + n("property_tax") + n("other_taxes"),
         "21c": n("mortgage_1098") + n("mortgage_other") + n("points") + n("investment"), "21d": n("cash_gifts") + n("other_gifts") + n("gift_carryover"),
         "21e": over(n("casualty"), "0.1"), "21f": over(n("employee") + n("preparation") + n("other_2_percent"), "0.02") + n("other_full")}
    l["22"] = limited_itemized(sum(l.values(), ZERO), l["21a"] + n("investment") + l["21e"] + n("gambling"), agi, separate)
    return l


def capital_gains_tax(entered, *, filing_status, taxable, regular):
    """(tax, gain taxed at 7.25%). `regular(amount)` is the table or schedule tax."""
    require_state_package("HI")
    n = _reader("capital gains worksheet", entered)
    gain = min(n("long_term"), n("net")) - n("n158")
    floor = Decimal({"1": 24000, "3": 24000, "4": 36000}.get(filing_status, 48000))
    plain = regular(taxable)
    if gain <= 0 or taxable <= floor:
        return plain, ZERO
    ordinary = max(taxable - gain, floor)
    special = regular(ordinary) + whole((taxable - ordinary) * Decimal("0.0725"))
    return (special, taxable - ordinary) if special < plain else (plain, ZERO)


def other_state_credit(entered, *, taxable, special_gain, tax, liability, regular):
    """Other State and Foreign Tax Credit Worksheet, line 20."""
    require_state_package("HI")
    n = _reader("other state credit", entered)
    eligible = n("state_tax") + max(ZERO, n("foreign_tax") - n("federal_credit"))
    source = max(ZERO, taxable - n("income"))
    gain = min(source, max(ZERO, special_gain - n("gain")))
    without = regular(source - gain) + whole(gain * Decimal("0.0725"))
    return min(eligible, max(ZERO, tax - without), max(ZERO, liability))


def form_n311(entered, *, filing_status, federal_agi):
    require_state_package("HI")
    e, l = entered or {}, {"4": max(ZERO, federal_agi), "5": _reader("N-311", entered)("spouse_agi")}
    if l["5"] and filing_status != "3":
        raise refuse('State HI Schedules', '5', "Hawaii N-311 line 5 is for married taxpayers filing separately.", "Hawaii N-311 line 5 is for married taxpayers filing separately.")
    l["2"], l["3"] = Decimal(count("Hawaii N-311", "qualified persons", e.get("persons") or 0)), Decimal(count("Hawaii N-311", "children", e.get("agency_children") or 0))
    l["6"] = l["4"] + l["5"]
    steps = ((15000, 220), (20000, 200), (25000, 170), (30000, 140), (40000, 110)) + (() if filing_status == "1" else ((50000, 90), (60000, 70)))
    l["7"] = Decimal(next((c for top, c in steps if l["6"] < top), 0))
    if not l["7"]:
        raise refuse('State HI Schedules', 'n/a', "Hawaii N-311: income is too high for the food/excise credit.", "Hawaii N-311: income is too high for the food/excise credit.")
    l["8"] = l["2"] + l["3"]
    l["9"] = l["8"] * l["7"]
    return l


def renters_credit(entered, *, agi, filing_status):
    """Schedule X Part I (r5-r12)."""
    require_state_package("HI")
    e, n = entered or {}, _reader("Schedule X Part I", entered)
    l = {"5": n("rent"), "6": n("exclusions"), "8": Decimal(count("Hawaii Schedule X", "qualified persons", e.get("persons") or 0))}
    l["7"] = l["5"] - l["6"]
    if agi >= 30000 or l["7"] <= 1000 or not l["8"]:
        raise refuse('State HI Schedules', 'n/a', "Hawaii renters credit needs adjusted gross income under $30,000, net rent over $1,000 and a qualified person.", "Hawaii renters credit needs adjusted gross income under $30,000, net rent over $1,000 and a qualified person.")
    old = count("Hawaii Schedule X", "people 65 or over", e.get("age_65") or 0, 2 if filing_status in ("2", "3") else 1)
    l["9"], l["10"] = Decimal(min(1, old)), Decimal(max(0, old - 1))
    l["11"] = l["8"] + l["9"] + l["10"]
    l["12"] = 50 * l["11"]
    return {"r" + k: v for k, v in l.items()}


def child_care_credit(entered, *, agi, filing_status):
    """Schedule X Part II (c2-c28)."""
    require_state_package("HI")
    e, n = entered or {}, _reader("Schedule X Part II", entered)
    if filing_status == "3":
        raise refuse('State HI Schedules', 'n/a', "Hawaii child care credit for a separate return needs the exception in its instructions; not built.", "Hawaii child care credit for a separate return needs the exception in its instructions; not built.")
    people = count("Hawaii Schedule X", "qualifying persons", e.get("persons") or 0, 10)
    cap, spent, l = Decimal(0 if not people else 10000 if people == 1 else 20000), n("expenses"), {}
    earned, spouse = n("earned"), n("spouse_earned") if filing_status == "2" else n("earned")
    limit = cap
    if n("benefits") or n("carried_in"):
        l.update({"2": n("benefits"), "3": n("carried_in"), "4": n("forfeited"), "6": spent, "8": earned, "9": spouse, "11": Decimal(5000), "12": n("self_employed"), "17": cap})
        l["5"] = l["2"] + l["3"] - l["4"]
        if l["5"] < 0 or l["12"] > l["5"]:
            raise refuse('State HI Schedules', '4', "Hawaii Schedule X lines 4 and 12 cannot exceed the benefits.", "Hawaii Schedule X lines 4 and 12 cannot exceed the benefits.")
        l["7"] = min(l["5"], l["6"])
        l["10"] = min(l["7"], l["8"], l["9"])
        l["13"], l["14"] = l["5"] - l["12"], min(l["10"], l["11"], l["12"])
        l["15"] = max(ZERO, min(l["10"], l["11"]) - l["14"])
        l["16"], l["18"] = max(ZERO, l["13"] - l["15"]), l["14"] + l["15"]
        l["19"] = max(ZERO, l["17"] - l["18"])
        l["20"] = max(ZERO, spent - l["18"])
        limit = l["19"]
        spent = l["20"]
    l["22"], l["23"], l["24"], l["26"] = min(spent, limit), earned, spouse, agi
    l["25"] = min(l["22"], l["23"], l["24"])
    l["27"] = Decimal(next((r for top, r in ((25000, "0.25"), (30000, "0.24"), (35000, "0.23"), (40000, "0.22"), (45000, "0.21"), (50000, "0.20")) if agi <= top), "0.15"))
    l["28"] = whole(l["25"] * l["27"])
    return {"c" + k: v for k, v in l.items()}


def schedule_cr(entered, line_12):
    require_state_package("HI")
    single, unknown = {**REFUNDABLE, "12": "", "13": ""}, set(entered or {}) - set(REFUNDABLE) - set(CARRYOVERS) - {"12", "13"}
    if unknown:
        raise refuse('State HI Schedules', 'see message', f"Hawaii Schedule CR has no entry line {sorted(unknown)[0]}.", f"Hawaii Schedule CR has no entry line {sorted(unknown)[0]}.")
    l = {}
    for k, row in {k: (entered or {}).get(k, {}) for k in (*single, *CARRYOVERS)}.items():
        v = {c: amount("Hawaii Schedule CR", f"line {k}", row.get(c) or "0") for c in ("amount", "a", "b", "c")}
        if k in single and (v["a"] or v["b"] or v["c"]) or k in CARRYOVERS and (v["amount"] or v["b"] and int(k) < 25) or v["c"] > v["a"] + v["b"]:
            raise refuse('State HI Schedules', 'see message', f"Hawaii Schedule CR line {k}: that column is not used, or the credit applied is above the credit available.", f"Hawaii Schedule CR line {k}: that column is not used, or the credit applied is above the credit available.")
        if k in single:
            l[k] = v["amount"]
        else:
            l[k + "a"], l[k + "c"] = v["a"], v["c"]
            if int(k) >= 25:
                l[k + "b"] = v["b"]
            if k != "24":
                l[k + "d"] = v["a"] + v["b"] - v["c"]
    if line_12 and l["12"]:
        raise refuse('State HI Schedules', '12', "Hawaii Schedule CR line 12 is figured from the worksheet; leave the box blank.", "Hawaii Schedule CR line 12 is figured from the worksheet; leave the box blank.")
    l["12"] = line_12 or l["12"]
    l["10c"] = l["10a"] + l["10b"]
    l["11"] = sum((l[str(k)] for k in range(1, 10)), l["10c"])
    l["33"] = l["12"] + l["13"] + sum((l[k + "c"] for k in CARRYOVERS), ZERO)
    return l


def credits(*, form, n311, renters, child_care, cr, other_state, typed, filing_status, federal_agi, agi, taxable, special_gain, tax, regular, child_restraint=False):
    """The credit block both returns share: (refundable lines a-f, adjusted tax, nonrefundable credits, balance, printed schedules)."""
    require_state_package("HI")
    out = {}
    refundable = [ZERO] * 5
    if n311:
        out["n311"] = form_n311(n311, filing_status=filing_status, federal_agi=federal_agi)
        refundable[0] = out["n311"]["9"]
    x = {}
    if renters:
        x.update(renters_credit(renters, agi=agi, filing_status=filing_status))
        refundable[1] = x["r12"]
    if child_care:
        x.update(child_care_credit(child_care, agi=agi, filing_status=filing_status))
        refundable[2] = x["c28"]
    if x:
        out["schedule_x"] = x
    refundable[3] = Decimal(25 if child_restraint else 0)
    refunded = schedule_cr(cr, ZERO)["11"]
    refundable[4] = refunded
    total = sum(refundable, ZERO)
    if total and typed[0]:
        raise refuse('State HI Schedules', 'n/a', f"{form}: refundable credits come from their schedules; leave the total blank.", f"{form}: refundable credits come from their schedules; leave the total blank.")
    total = total or typed[0]
    adjusted = tax - total
    paid = other_state_credit(other_state, taxable=taxable, special_gain=special_gain, tax=tax, liability=adjusted, regular=regular) if other_state else ZERO
    schedule = schedule_cr(cr, paid)
    if schedule["33"] and typed[1]:
        raise refuse('State HI Schedules', 'n/a', f"{form}: nonrefundable credits come from Schedule CR; leave the total blank.", f"{form}: nonrefundable credits come from Schedule CR; leave the total blank.")
    if any(schedule.values()):
        out["schedule_cr"] = schedule
    credit = schedule["33"] or typed[1]
    # nonrefundable credits cannot take a positive liability below zero
    return refundable, total, adjusted, credit, adjusted - min(credit, max(ZERO, adjusted)), out
