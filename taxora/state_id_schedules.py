"""Idaho 2025 Forms 39R, 39NR, 44 and CG (line 11) and the food tax credit worksheet.

Sources (pinned in data/id-2025-sources-sha256.json): EFO00088 (39R), EFO00087 (39NR), EFO00006 (44, 08-18-2025), EFO00093 (CG, 09-18-2025), each
with its instructions, and EIN00046. Whole dollars, 50 cents up; percentages to four decimals.
  Child care = smallest of expenses, $12,000 less excluded benefits, and earned income. Energy devices = 40% of 2025 cost, 20% of 2022-2024 cost,
  up to $5,000. Retirement deduction = smaller of $48,216 ($72,324 joint) less social security and railroad benefits, and the qualifying benefits.
  Tax paid to other states: 39R = smaller of Idaho tax x (other income / Idaho income) and the other state's tax; 39NR part C also limits the other
  state's tax to the doubly taxed share. Contributions: half of the gift, up to 50% / 20% of tax and $500 / $100 ($1,000 / $200 joint).
  Home credit $100 a person up to $300. CG 11 = smaller of 60% of the net qualifying gain and the net gain in federal income.
  Food credit: $12.92 a month ($155 for the year) a person, or actual tax up to $250 a person.
Entered: other additions, subtractions and credits. Refused: separate filers' retirement deduction, home deduction with the home credit.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.entry_state_tables import grid, record, rows
from taxora._state_lines import ZERO, count, nonneg, signed, whole
from taxora.release_scope import require_state_package
from .diagnostics import refuse

R_ADD = {"1": "federal net operating loss deduction", "2": "capital loss carryover from before Idaho residency", "3": "non-Idaho bond interest", "4": "college savings withdrawal",
         "5": "bonus depreciation", "6": "other additions"}
R_SUB = {"1": "Idaho net operating loss", "2": "state income tax refund", "3": "U.S. government interest", "4": "energy efficiency upgrades", "7": "social security and railroad benefits",
         "9": "technological equipment donation", "10": "capital gains deduction (blank with Form CG)", "11": "active-duty pay earned outside Idaho", "12": "adoption expenses",
         "13": "medical savings account", "14": "college savings program", "15": "home for the aged or disabled deduction", "16": "lottery winnings under $600",
         "17": "income earned on a reservation", "18": "health insurance premiums", "19": "long-term care premiums", "20": "workers' compensation premiums",
         "21": "bonus depreciation", "22": "first-time home buyer account", "23": "other subtractions"}
NR_ADD = {"1": "non-Idaho bond interest", "2": "college savings withdrawal", "3": "bonus depreciation", "4": "other additions"}
NR_SUB = {"1": "Idaho net operating loss", "2": "state income tax refund", "3": "U.S. government interest", "4": "child care (column A blank when figured)",
          "5": "social security and railroad benefits", "6": "capital gains deduction (column A blank with Form CG)", "7": "resident active-duty pay earned outside Idaho",
          "8": "medical savings account", "9": "college savings program", "10": "adoption expenses", "11": "home for the aged or disabled deduction",
          "12": "lottery winnings under $600", "13": "income earned on a reservation", "14": "workers' compensation premiums", "15": "pass-through subtractions",
          "16": "energy efficiency upgrades", "17": "technological equipment donation", "18": "health insurance premiums", "19": "long-term care premiums",
          "20": "energy devices, Idaho amount (column B only)", "22g": "qualifying retirement benefits in Idaho income (column B only)",
          "23": "nonresident military pay (column A only)", "24": "bonus depreciation", "25": "first-time home buyer account (column B only)", "26": "other subtractions"}
CREDITS = {"1": "investment (Form 49)", "2": "post-consumer waste equipment", "3": "promoter-sponsored event", "4": "research (Form 67)", "5": "broadband (Form 68)",
           "6": "small employer investment (Form 83)", "7": "small employer real property (Form 84)", "8": "small employer new jobs (Form 85)", "9": "employee college savings (ID-529)"}
RECAPTURE = {"1": "investment (49R)", "2": "broadband (68R)", "3": "small employer investment (83R)", "4": "small employer real property (84R)", "5": "small employer new jobs (85R)"}
_AMOUNT = ("amount", "Amount")
_AB = (("a", "A: federal"), ("b", "B: Idaho"))
_state = (("state", "State"), ("income", "Income taxed by the other state (39R line 2; 39NR part C line 2, part D line 2)"), ("both", "39NR part C line 3: income both states taxed"),
          ("tax", "Other state's tax due less its credits"))
_common = (("retirement", record(("railroad", "Railroad Retirement benefits"), ("social_security", "Social security benefits"), ("benefits", "Qualifying retirement benefits in federal income"))),
           ("child_care", record(("expenses", "Qualified expenses"), ("excluded", "Excluded benefits (Form 2441 Part III)"), ("earned", "Your earned income"), ("spouse_earned", "Spouse's earned income"))),
           ("energy", grid((("2025", "2025 (40%)"), ("2024", "2024 (20%)"), ("2023", "2023 (20%)"), ("2022", "2022 (20%)")), ("cost", "Total cost"))),
           ("gifts", record(("education", "Gifts to Idaho educational entities"), ("youth", "Gifts to youth and rehabilitation facilities"), ("organ", "Live organ donation expenses"))),
           ("other_states", rows(*_state, limit=3)))
ENTRY_39R = {"additions_39r": grid(tuple((k, f"Part A line {k}: {v}") for k, v in R_ADD.items()), _AMOUNT),
             "subtractions_39r": grid(tuple((k, f"Part B line {k}: {v}") for k, v in R_SUB.items()), _AMOUNT)}
ENTRY_39NR = {"additions_39nr": grid(tuple((k, f"Part A line {k}: {v}") for k, v in NR_ADD.items()), *_AB),
              "subtractions_39nr": grid(tuple((k, f"Part B line {k}: {v}") for k, v in NR_SUB.items()), *_AB)}
ENTRY_COMMON = {**dict(_common), "form_cg": record(("gains", "Lines 1 to 5: qualifying gains and losses"), ("carryover", "Line 7: qualifying loss carryover"), ("net_gain", "Line 10: capital gain in federal income")),
                "food_people": rows(("months", "Qualified months", "count"), ("actual", "Or actual sales tax paid on food"), limit=12),
                "form_44": grid(tuple((k, f"Line {k}: {v}") for k, v in CREDITS.items()), ("allowed", "Credit allowed"), ("carryover", "Carryover")),
                "recapture_44": grid(tuple((k, f"Part II line {k}: {v}") for k, v in RECAPTURE.items()), _AMOUNT),
                "prior_credit_44": record(("credits", "Part III line 1: credits by year, total"), ("carryover", "Line 2: carryover"), ("tax_due", "Line 4: tax due plus penalty and interest"))}
CAPTIONS = {"additions_39r": "Form 39R additions", "subtractions_39r": "Form 39R subtractions", "additions_39nr": "Form 39NR additions", "subtractions_39nr": "Form 39NR subtractions",
            "retirement": "Retirement benefits deduction", "child_care": "Child and dependent care deduction", "energy": "Alternative energy devices", "gifts": "Contribution and organ donation credits",
            "other_states": "Tax paid to other states", "form_cg": "Form CG capital gains deduction", "food_people": "Food tax credit, one row per person", "form_44": "Form 44 business credits",
            "recapture_44": "Form 44 credit recapture", "prior_credit_44": "Form 44 prior-year nonrefundable credit", "home_members": "Home for family members: people claimed for the credit"}


def _grid(name, table, allowed, columns=("amount",)):
    require_state_package("ID")
    unknown = sorted(set(table or {}) - set(allowed))
    if unknown:
        raise refuse('State ID Schedules', 'see message', f"Idaho {name} has no entry line {unknown[0]}.", f"Idaho {name} has no entry line {unknown[0]}.")
    return {(k, c): nonneg(f"Idaho {name}", "line " + k, (table or {}).get(k, {}).get(c) or "0") for k in allowed for c in columns}


def ratio(part, all_, places="0.0001"):
    """0 to 1; 100% when the denominator is not positive and the numerator is."""
    require_state_package("ID")
    if part <= 0:
        return ZERO
    return Decimal(1) if all_ <= part else (part / all_).quantize(Decimal(places), ROUND_HALF_UP)


def _reader(name, values):
    return lambda k: nonneg(f"Idaho {name}", k.replace("_", " "), (values or {}).get(k) or "0")


def child_care(entered, joint):
    require_state_package("ID")
    n = _reader("child care deduction", entered)
    return min(n("expenses"), max(ZERO, 12000 - n("excluded")), n("earned"), n("spouse_earned") if joint else n("earned"))


def form_cg(entered):
    """Form CG lines 6-11."""
    require_state_package("ID")
    n = _reader("Form CG", entered)
    l = {"6": signed((entered or {}).get("gains") or "0"), "7": n("carryover"), "10": n("net_gain")}
    l["8"] = l["6"] - l["7"]
    l["9"] = whole(max(ZERO, l["8"]) * Decimal("0.6"))
    l["11"] = min(l["9"], l["10"])
    return l


def _retirement(entered, status):
    n = _reader("retirement deduction", entered)
    v = {"b": n("railroad"), "c": n("social_security"), "e": n("benefits")}
    if status == "mfs" and v["e"]:
        raise refuse('State ID Schedules', 'n/a', "Idaho retirement benefits deduction is not allowed to married taxpayers filing separately.", "Idaho retirement benefits deduction is not allowed to married taxpayers filing separately.")
    v["a"] = Decimal(72324 if status == "mfj" else 48216)
    v["d"] = max(ZERO, v["a"] - v["b"] - v["c"])
    v["f"] = min(v["d"], v["e"])
    return v if v["e"] else {}


def _energy(table):
    v = {year: whole(x * Decimal("0.4" if year == "2025" else "0.2")) for (year, _c), x in _grid("energy devices", table, ("2025", "2024", "2023", "2022"), ("cost",)).items()}
    v = dict(zip("abcd", v.values()))
    v["e"] = min(Decimal(5000), sum(v.values(), ZERO))
    return v


def _set(target, line, value, form):
    if value and target.get(line):
        raise refuse('State ID Schedules', 'see message', f"Idaho {form} line {line} is figured from its worksheet; leave the box blank.", f"Idaho {form} line {line} is figured from its worksheet; leave the box blank.")
    if value:
        target[line] = value


def gift_credits(entered, *, joint, tax, other_state, investment):
    require_state_package("ID")
    n, twice = _reader("contribution credits", entered), 2 if joint else 1
    half = lambda k: whole(n(k) / 2)
    l = {"1": max(ZERO, min(half("education"), whole(tax / 2), Decimal(500 * twice), tax - other_state))}
    l["2"] = max(ZERO, min(half("youth"), whole(tax / 5), Decimal(100 * twice), tax - other_state - l["1"] - investment))
    l["3"] = max(ZERO, min(n("organ"), Decimal(5000), tax - other_state - l["1"] - l["2"] - investment))
    l["4"] = l["1"] + l["2"] + l["3"]
    return l


def home_credit(members, deduction):
    require_state_package("ID")
    people = count("Idaho home for family members", "people claimed", members, 3)
    if people and deduction:
        raise refuse('State ID Schedules', 'n/a', "Idaho: the home credit cannot be claimed with the home deduction.", "Idaho: the home credit cannot be claimed with the home deduction.")
    return Decimal(100 * people)


def adjustments_39r(additions, subtractions, *, status, retirement=None, care=None, energy=None, cg=None):
    """39R parts A and B: {"a7": ..., "b24": ...}."""
    require_state_package("ID")
    a = {k: v for (k, _c), v in _grid("39R part A", additions, R_ADD).items()}
    b = {k: v for (k, _c), v in _grid("39R part B", subtractions, R_SUB).items()}
    a["7"] = sum(a.values(), ZERO)
    b.update({"5" + k: v for k, v in _energy(energy).items()})
    b["6"] = child_care(care, status == "mfj") if care else ZERO
    b.update({"8" + k: v for k, v in _retirement(retirement, status).items()})
    _set(b, "10", cg, "39R part B")
    b["24"] = sum((v for k, v in b.items() if k.isdigit()), ZERO) + b["5e"] + b.get("8f", ZERO)
    return {**{"a" + k: v for k, v in a.items()}, **{"b" + k: v for k, v in b.items()}}


def adjustments_39nr(additions, subtractions, *, status, retirement=None, care=None, energy=None, cg=None):
    """39NR parts A and B, keys such as a5_a (part A, line 5, column A) and b27_b."""
    require_state_package("ID")
    a, b = _grid("39NR part A", additions, NR_ADD, "ab"), _grid("39NR part B", subtractions, NR_SUB, "ab")
    for line, column in (("20", "a"), ("22g", "a"), ("23", "b"), ("25", "a"), ("13", "a")):
        if b.pop((line, column)):
            raise refuse('State ID Schedules', 'see message', f"Idaho 39NR part B line {line} has no entry in column {column.upper()}.", f"Idaho 39NR part B line {line} has no entry in column {column.upper()}.")
    for c in "ab":
        a["5", c] = sum((a[k, c] for k in NR_ADD), ZERO)
    for line, value in (("4", child_care(care, status == "mfj") if care else ZERO), ("6", cg)):
        if value and b[line, "a"]:
            raise refuse('State ID Schedules', 'see message', f"Idaho 39NR part B line {line} column A is figured from its worksheet; leave it blank.", f"Idaho 39NR part B line {line} column A is figured from its worksheet; leave it blank.")
        b[line, "a"] = value or b[line, "a"]
    for k, v in _energy(energy).items():
        b["20" + k, "a"] = v
    b["20e", "b"] = min(Decimal(5000), b.pop(("20", "b")))
    lines = [k for k in NR_SUB if k.isdigit() and int(k) < 20] + ["20e"]
    for c in "ab":
        b["21", c] = sum((b.get((k, c), ZERO) for k in lines), ZERO)
    r = _retirement(retirement, status)
    b.update({("22" + k, "a"): v for k, v in r.items()})
    share = ratio(b["22g", "b"], r.get("e", ZERO), "0.01") if r else ZERO
    if b["22g", "b"] and not r:
        raise refuse('State ID Schedules', '22g', "Idaho 39NR line 22g needs the federal retirement benefits.", "Idaho 39NR line 22g needs the federal retirement benefits.")
    b["22h", "b"], b["22i", "b"] = share * 100, whole(r.get("f", ZERO) * share)
    b["27", "a"] = b["21", "a"] + r.get("f", ZERO) + b["23", "a"] + b["24", "a"] + b["26", "a"]
    b["27", "b"] = b["21", "b"] + b["22i", "b"] + b["24", "b"] + b["25", "b"] + b["26", "b"]
    return {**{f"a{k}_{c}": v for (k, c), v in a.items()}, **{f"b{k}_{c}": v for (k, c), v in b.items()}}


def _named(row):
    if not str(row.get("state") or "").strip():
        raise refuse('State ID Schedules', 'n/a', "Idaho credit for tax paid to other states needs the state's name.", "Idaho credit for tax paid to other states needs the state's name.")
    return _reader("credit for tax paid to other states", row)


def other_state_39r(row, *, tax, income):
    """39R part C."""
    require_state_package("ID")
    n = _named(row)
    l = {"1": tax, "2": n("income"), "3": income, "6": n("tax")}
    share = ratio(l["2"], income)
    l["4"], l["5"] = share * 100, whole(tax * share)
    l["7"] = min(l["5"], l["6"])
    return {"c" + k: v for k, v in l.items()}


def other_state_39nr(row, *, tax, income, military):
    """39NR part C (part-year residents) or D (residents on active military duty)."""
    require_state_package("ID")
    n = _named(row)
    if military:
        return {"d" + k[1:]: v for k, v in other_state_39r({**row, "both": None}, tax=tax, income=income).items()}
    l = {"1": income, "2": n("income"), "3": n("both"), "4": tax, "7": n("tax")}
    if l["3"] > l["2"]:
        raise refuse('State ID Schedules', '3', "Idaho 39NR part C line 3 cannot exceed line 2.", "Idaho 39NR part C line 3 cannot exceed line 2.")
    ours, theirs = ratio(l["3"], income), ratio(l["3"], l["2"])
    l["5"], l["6"], l["8"], l["9"] = ours * 100, whole(tax * ours), theirs * 100, whole(l["7"] * theirs)
    l["10"] = min(l["6"], l["9"])
    return {"c" + k: v for k, v in l.items()}


def form_44(credits, recapture, prior):
    require_state_package("ID")
    one = _grid("Form 44 part I", credits, CREDITS, ("allowed", "carryover"))
    if one["3", "carryover"]:
        raise refuse('State ID Schedules', '3', "Idaho Form 44 line 3 has no carryover.", "Idaho Form 44 line 3 has no carryover.")
    l = {k + ("" if c == "allowed" else "_carryover"): v for (k, c), v in one.items() if k != "3" or c == "allowed"}
    l["10"] = sum((one[k, "allowed"] for k in CREDITS), ZERO)
    two = {k: v for (k, _c), v in _grid("Form 44 part II", recapture, RECAPTURE).items()}
    two["6"] = sum(two.values(), ZERO)
    n = _reader("Form 44 part III", prior)
    three = {"1": n("credits"), "2": n("carryover"), "4": n("tax_due")}
    three["3"] = three["1"] + three["2"]
    three["5"] = min(three["3"], three["4"])
    three["6"] = three["3"] - three["5"]
    return {**l, **{"r" + k: v for k, v in two.items()}, **{"p" + k: v for k, v in three.items()}}


def food_credit(people):
    """Whole-dollar credit before any part-year limit."""
    require_state_package("ID")
    months = actual = ZERO
    for row in people or []:
        m, paid = count("Idaho food tax credit", "qualified months", row.get("months") or 0, 12), nonneg("Idaho food tax credit", "actual tax", row.get("actual") or "0")
        months += 155 if m == 12 else m * Decimal("12.92")
        actual += min(paid, Decimal(250))
        if m and paid:
            raise refuse('State ID Schedules', 'n/a', "Idaho food tax credit: use the monthly amount or the actual tax, not both.", "Idaho food tax credit: use the monthly amount or the actual tax, not both.")
    if months and actual:
        raise refuse('State ID Schedules', 'n/a', "Idaho food tax credit: use one method for the whole household.", "Idaho food tax credit: use one method for the whole household.")
    return whole(months + actual)
