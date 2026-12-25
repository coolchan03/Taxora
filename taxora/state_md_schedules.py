"""Maryland 2025 worksheets and forms behind Forms 502, 505 and 515: 502CR, 502SU, 502CG and the booklet worksheets.

Sources (pinned in data/md-2025-sources-sha256.json): Forms 502CR, 502SU and 502CG with their instructions, and the resident
booklet.
  13A pension exclusion, each spouse 65 or older or disabled: smaller of the pension and $41,200 less Social Security and
  railroad benefits. 13E retired forest, park or wildlife ranger: smaller of the pension, $15,000 and the same room.
  13D two-income: smaller spouse's Maryland income, up to $1,200, joint return only.
  18A (a qualifying child, or married): line 22 = 50% of the federal earned income credit; refundable part 45% of it less the
  tax. 18A.1 (no child, not married): line 22 = 100%; refundable part = credit less tax. 18B poverty level credit = 5% of
  earned income under the guideline when tax is left after the earned income credit. 19B and 19C are the local versions.
  21C child credit: $500 per child up to $15,000 of federal AGI, less $50 per $1,000 (or part) above it, none above $24,000.
  502CR: Part A one form per state; Part B decimal chart; refundable care credit (21B) only to $60,900, or $91,400 joint.
Entered: certified credits, 502SU amounts (their limits are stated on the form and not checked).
Refused: business credits (Form 500CR must be filed electronically), negative amounts, credits a nonresident cannot take.
"""
from decimal import Decimal, ROUND_CEILING

from taxora._state_lines import ZERO, count, nonneg, signed, whole
from taxora.entry_state_tables import grid, record, rows
from taxora.release_scope import require_state_package
from .diagnostics import refuse

EXCLUSION, RANGER, TWO_INCOME = 41200, 15000, 1200
GUIDELINES = (15650, 21150, 26650, 32150, 37650, 43150, 48650, 54150)
SUBTRACTIONS = {
    "a": "fire and police injury pension", "b": "pass-through entity subtractions", "c": "fiduciary subtractions",
    "d": "accumulated fiduciary income taxed", "e": "profit on Maryland bonds", "f": "Keogh taxed before 1967",
    "g": "wages disallowed, Work Opportunity Credit", "h": "reader for a blind person", "i": "reforestation",
    "j": "official police or fire vehicle", "k": "adoption of a child", "l": "enhanced farm equipment", "m": "artist's contribution (502AC)",
    "n": "length of service award", "o": "farm products donated", "p": "overseas military", "q": "vehicle travel (502V)",
    "r": "State pickup contribution, 1099-R", "s": "dependent child's income", "t": "relocation payments", "u": "military retirement",
    "v": "public safety retirement", "va": "Goldstein volunteer program", "w": "foster parent expenses", "xa": "Prepaid College Trust",
    "xb": "College Investment Plan", "xc": "ABLE distribution", "xd": "ABLE contributions", "xe": "State 529 contribution",
    "y": "Holocaust victim property", "z": "elevator handrails", "aa": "line of duty survivor", "ab": "U.S. obligation income",
    "bb": "decoupled depreciation (500DM)", "cc": "farm loss carryback (500DM)", "cd": "deferred debt income (500DM)",
    "da": "domestic research expensing (500DM)", "dd": "arts district income (502AE)", "de": "original issue discount (500DM)",
    "dm": "other decoupling (500DM)", "ee": "Solar Energy Grant", "ff": "septic nitrogen removal", "hh": "exemption phase-out, U.S. interest",
    "ii": "Build America Bond interest", "jj": "highway acquisition gain", "kk": "forest conservation", "ll": "foreclosure settlement",
    "mm": "discrimination damages", "nn": "student loan discharge", "oo": "law enforcement in high-crime area", "pp": "Olympic medals and prizes",
    "qq": "principal residence debt", "rr": "conservation easement sale", "ss": "organ donation expenses", "tt": "classroom supplies",
    "uu": "racetrack redevelopment", "vv": "Howard County rent subsidy", "ww": "First-Time Homebuyer account", "xx": "diapers and hygiene donations",
    "ya": "age 100 or older", "yb": "licensed cannabis expenses", "yc": "union dues", "yd": "Key Bridge payments",
    "ye": "Fallen Workers Scholarship", "yf": "energy relief refunds"}
FORM_502SU = grid(tuple((k, f"{k}: {v}") for k, v in SUBTRACTIONS.items()), ("amount", "Amount"))
FORM_502CG = record(*((f"line_{k}", f"Line {k}: {v}") for k, v in (
    ("1", "net capital gain in Maryland income"), ("1a", "part from Maryland Schedules K-1"), ("2", "primary residence"),
    ("3", "retirement plan assets"), ("4", "cattle, horses, breeding livestock"), ("5", "land under an easement"),
    ("6", "trade or business property"), ("7", "affordable housing"))))
_AMOUNTS = {
    "b2": "Part B line 2: federal child and dependent care credit", "d1": "Part D: aquaculture oyster floats",
    "g1": "Part G: venison donation", "h1": "Part H line 1: 2024 community investment carryover", "h2": "Part H line 2: approved contributions",
    "i1": "Part I line 1: 2024 Endow Maryland carryover", "i2": "Part I line 2: approved donation", "j1": "Part J line 1: physician preceptor",
    "j2": "Part J line 2: nurse practitioner preceptor", "j3": "Part J line 3: physician assistant preceptor", "k1": "Part K: independent living",
    "l1": "Part L: historically Black colleges", "cc1": "Part CC line 1: student loan debt relief", "cc2": "Part CC line 2: historic revitalization",
    "cc4": "Part CC line 4: section 1341 repayment", "cc5a": "Part CC line 5a: catalytic, completed", "cc5b": "Part CC line 5b: catalytic, phased",
    "cc9": "Part CC line 9: PTE tax paid on your share", "dd1": "Part DD: 2022 student loan credit recapture"}
FORM_502CR = record(
    ("states", "Part A: tax paid to other states", rows(
        ("income", "Line 2: income taxed in both"), ("capital_gain", "Line 6: net capital gain taxed in both"), ("tax", "Line 15: tax to the other state"))),
    ("teachers", "Part C: teachers", rows(("tuition", "Line 2: tuition"), ("reimbursed", "Line 3: reimbursed"), limit=2)),
    ("insured", "Part E: long-term care insurance", rows(("age", "Age", "count"), ("premium", "Premium paid"), limit=4)),
    ("easements", "Part F: easements", rows(("conveyed", "Line 1: amount and carryover"), ("received", "Line 2: payment received"), limit=2)),
    ("seniors", "Part M: taxpayers 65 or older", "count"), *_AMOUNTS.items())
WORKSHEETS = record(
    ("pensions", "13A and 13E: pension exclusion, one row per spouse 65 or older or disabled", rows(
        ("pension", "Taxable employee pension"), ("benefits", "Social Security and railroad benefits"), ("ranger", "Ranger pension"), limit=2)),
    ("incomes", "13D: two-income subtraction, both spouses", rows(
        ("agi", "Federal AGI part"), ("additions", "Additions"), ("subtractions", "Subtractions, lines 8-13"), limit=2)),
    ("federal_eic", "Federal earned income credit"), ("qualifying_child", "Has a qualifying child", "bool"),
    ("earned_income", "Earned income"), ("household", "Persons in the household (0: no poverty credit)", "count"),
    ("other_agi", "18B: joint federal AGI when separate here"), ("children", "21C: children for the child credit", "count"))


def _known(name, given, allowed):
    extra = sorted(set(given) - set(allowed))
    if extra:
        raise refuse('State MD Schedules', 'n/a', f"{name} has no entry {extra[0]}.", f"{name} has no entry {extra[0]}.")


def _names(table):
    return [b.name for b in table.boxes]


def form_502su(*, amounts):
    """Form 502SU; line 1 goes to Form 502 line 13."""
    require_state_package("MD")
    _known("Maryland 502SU", amounts, SUBTRACTIONS)
    l = {k: nonneg("Maryland 502SU", "line " + k, v.get("amount", "0")) for k, v in amounts.items()}
    l["1"] = sum(l.values(), ZERO)
    return l


def form_502cg(*, federal_agi, **entered):
    """Form 502CG; line 9 goes to Form 502 line 20a or Form 505 line 31a."""
    require_state_package("MD")
    name = "Maryland 502CG"
    _known(name, entered, _names(FORM_502CG))
    if signed(federal_agi) <= 350000:
        raise refuse('State MD Schedules', 'n/a', f"{name} is only for federal AGI above $350,000.", f"{name} is only for federal AGI above $350,000.")
    get = lambda k: entered.get("line_" + k, "0")
    l = {"1": max(ZERO, signed(get("1")))}
    for k in ("1a", "2", "3", "4", "5", "6", "7"):
        l[k] = nonneg(name, "line " + k, get(k))
    l["8"] = sum((l[k] for k in "234567"), ZERO)
    l["9"] = max(ZERO, l["1"] - l["8"])
    return l


def pension_exclusion(rows_in):
    """(line 10a, line 10b) of Form 502 from worksheets 13A and 13E."""
    require_state_package("MD")
    plain = rangers = ZERO
    for r in rows_in:
        room = max(ZERO, EXCLUSION - nonneg("Maryland 13A", "benefits", r.get("benefits", "0")))
        plain += min(room, nonneg("Maryland 13A", "pension", r.get("pension", "0")))
        rangers += min(room, Decimal(RANGER), nonneg("Maryland 13E", "ranger pension", r.get("ranger", "0")))
    return plain, rangers


def two_income(filing_status, incomes):
    """Line 14 of Form 502 (worksheet 13D)."""
    require_state_package("MD")
    if filing_status != "mfj" or len(incomes) != 2:
        raise refuse('State MD Schedules', 'n/a', "Maryland 13D the two-income subtraction needs a joint return and both spouses.", "Maryland 13D the two-income subtraction needs a joint return and both spouses.")
    own = [signed(r.get("agi", "0")) + nonneg("Maryland 13D", "additions", r.get("additions", "0"))
           - nonneg("Maryland 13D", "subtractions", r.get("subtractions", "0")) for r in incomes]
    return max(ZERO, min(Decimal(TWO_INCOME), *own))


def household_limit(persons):
    require_state_package("MD")
    persons = count("Maryland poverty level credit", "persons", persons)
    if persons > len(GUIDELINES):
        raise refuse('State MD Schedules', 'n/a', "Maryland poverty level credit a household above 8 persons is not in the booklet chart.", "Maryland poverty level credit a household above 8 persons is not in the booklet chart.")
    return Decimal(GUIDELINES[persons - 1]) if persons else ZERO


def personal_credits(*, filing_status, line_7, tax, local_rate, factor=Decimal(1), federal_eic="0", qualifying_child=False,
                     earned_income="0", household=0, other_agi="0", children=0, federal_agi="0"):
    """Worksheets 18A, 18A.1, 18B, 19B, 19C, 21A and 21C: Form 502 lines 22, 23, 29, 30, 44 and 502CR Part CC line 8."""
    require_state_package("MD")
    name, tax = "Maryland credits", nonneg("Maryland credits", "tax", str(tax))
    credit = whole(nonneg(name, "federal earned income credit", federal_eic) * factor)
    earned = nonneg(name, "earned income", earned_income)
    l = dict.fromkeys(("22", "23", "29", "30", "44", "child"), ZERO)
    if qualifying_child or filing_status in ("mfj", "mfs"):
        l["22"] = whole(credit / 2)
        if tax <= l["22"]:
            l["44"] = max(ZERO, whole(credit * Decimal("0.45")) - tax)
    else:
        l["22"] = credit
        l["44"] = max(ZERO, credit - tax)
    income = max(signed(str(line_7)), nonneg(name, "joint federal AGI", other_agi), earned)
    if filing_status != "dependent" and household and income < household_limit(household) and tax > l["22"]:
        l["23"] = whole(whole(earned * Decimal("0.05")) * factor)
        l["30"] = whole(whole(earned * local_rate) * factor)
    l["29"] = whole(credit * local_rate * 10)
    n, over = count(name, "children", children), signed(str(federal_agi)) - 15000
    if n and over <= 9000:
        steps = (max(ZERO, over) / 1000).to_integral_value(ROUND_CEILING)
        l["child"] = n * max(ZERO, 500 - 50 * steps)
    return l


def care_decimal(joint, federal_agi):
    """Decimal of the 502CR Part B chart."""
    require_state_package("MD")
    agi = signed(str(federal_agi))
    first, step, last = (50000, 3000, 174300) if joint else (30000, 2000, 112100)
    if agi > last:
        return Decimal("0.0000")
    steps = max(ZERO, (Decimal(agi - first) / step).to_integral_value(ROUND_CEILING))
    return Decimal("0.3200") - steps * Decimal("0.0032")


def form_502cr(*, filing_status, federal_agi, taxable, gain, tax, surtax, recapture=None, local=ZERO, state_tax=None, local_tax=None,
               child_credit=ZERO, resident=True, **entered):
    """Form 502CR lines ("a1", "aa14", "bb1", "cc10", "dd1"). `state_tax` and `local_tax` compute the tax on Part A line 3."""
    require_state_package("MD")
    name = "Maryland 502CR"
    _known(name, entered, _names(FORM_502CR))
    states, seniors = entered.get("states", ()), count(name, "taxpayers 65 or older", entered.get("seniors", 0), 2)
    l = {k: nonneg(name, v, entered.get(k, "0")) for k, v in _AMOUNTS.items()}
    if not resident and (states or seniors or l["b2"] or child_credit):
        raise refuse('State MD Schedules', 'n/a', f"{name} Parts A, B and M and the child tax credit are for Maryland residents only.", f"{name} Parts A, B and M and the child tax credit are for Maryland residents only.")
    whole_tax = tax + surtax + l["dd1"]
    # Part A: one form per state, so the lines of the form are filled in only for a single state.
    l["a17"] = l["a18"] = ZERO
    for state in states:
        both, own = (nonneg(name, "Part A", state.get(k, "0")) for k in ("income", "capital_gain"))
        a = {"1": taxable, "2": both, "3": max(ZERO, taxable - both), "5": gain, "6": own, "7": max(ZERO, gain - own)}
        a["4"], a["8"], a["9"] = state_tax(a["3"]), whole(a["7"] * Decimal("0.02")), tax + surtax
        a["10"] = max(ZERO, a["9"] - a["4"] - a["8"])
        a["11"], a["12"] = local, local_tax(a["3"])
        a["13"] = max(ZERO, a["11"] - a["12"])
        a["14"], a["15"] = a["10"] + a["13"], nonneg(name, "Part A line 15", state.get("tax", "0"))
        a["16"] = min(a["14"], a["15"])
        if len(states) == 1:
            l.update({"a" + k: v for k, v in a.items()})
        first = min(a["10"], a["16"])
        l["a17"] += first
        l["a18"] += a["16"] - first
    joint, agi = filing_status == "mfj", signed(str(federal_agi))
    l["b1"], l["b3"] = agi, care_decimal(joint, agi)
    l["b4"] = whole(l["b2"] * l["b3"])
    for n, t in enumerate(entered.get("teachers", ()), 1):
        c = "_" + "ab"[n - 1]
        l["c2" + c], l["c3" + c] = nonneg(name, "tuition", t.get("tuition", "0")), nonneg(name, "reimbursed", t.get("reimbursed", "0"))
        l["c4" + c] = max(ZERO, l["c2" + c] - l["c3" + c])
        l["c6" + c] = min(l["c4" + c], Decimal(1500))
    l["c7"] = l.get("c6_a", ZERO) + l.get("c6_b", ZERO)
    for n, r in enumerate(entered.get("insured", ()), 1):
        age, l[f"e{n}_d"] = count(name, "age", r.get("age", 0), 120), nonneg(name, "premium", r.get("premium", "0"))
        l[f"e{n}_e"] = min(l[f"e{n}_d"], Decimal(500 if age > 40 else 480))
    l["e5"] = sum((v for k, v in l.items() if k[0] == "e" and k.endswith("_e")), ZERO)
    left = ZERO
    for n, r in enumerate(entered.get("easements", ()), 1):
        c = "_" + "ab"[n - 1]
        l["f1" + c], l["f2" + c] = nonneg(name, "conveyance", r.get("conveyed", "0")), nonneg(name, "payment", r.get("received", "0"))
        l["f3" + c], l["f4" + c] = max(ZERO, l["f1" + c] - l["f2" + c]), min(whole_tax, Decimal(5000))
        l["f5" + c] = min(l["f3" + c], l["f4" + c])
        left += l["f3" + c]
    l["f6"] = l.get("f5_a", ZERO) + l.get("f5_b", ZERO)
    l["f7"] = left - l["f6"]
    for p, share, top in (("h", "0.50", 250000), ("i", "0.25", 50000)):
        l[p + "3"] = whole(l[p + "2"] * Decimal(share))
        l[p + "4"] = min(l[p + "3"], Decimal(top))
        l[p + "5"] = l[p + "1"] + l[p + "4"]
    l["j4"] = l["j1"] + l["j2"] + l["j3"]
    wide = filing_status in ("mfj", "hoh", "widowed")
    l["m1"] = ZERO if not seniors or agi > (150000 if wide else 100000) else Decimal(1750 if wide and (seniors == 2 or not joint) else 1000)
    for n, source in enumerate(("a17", "b4", "c7", "d1", "e5", "f6", "g1", "h5", "i5", "j4", "k1", "l1", "m1"), 1):
        l[f"aa{n}"] = l[source]
    l["aa14"] = sum((l[f"aa{n}"] for n in range(1, 14)), ZERO)
    l["bb1"] = l["a18"]
    l["cc5"] = l["cc5a"] + l["cc5b"]
    l["cc7"] = max(ZERO, l["b4"] - whole_tax) if agi <= (91400 if joint else 60900) else ZERO
    l["cc8"] = child_credit
    l["cc10"] = sum((l["cc" + n] for n in "1245789"), ZERO)
    return l
