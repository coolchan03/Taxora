"""Arkansas 2025 schedules for Forms AR1000F and AR1000NR: AR3, AR1000D, AR1000ADJ, AR-OI, AR2441 (Part II) and AR1000TC.

Sources (pinned in data/ar-2025-sources-sha256.json): the 2025 forms, the AR1000F/AR1000NR instruction booklet, the AR1000TC instructions, the
Additional Tax Credit worksheet (ARTCW). Whole dollars. Columns: a primary or joint, b spouse (filing status 4 only), c Arkansas (AR1000NR only).
  AR3: medical over 10% and miscellaneous over 2% of line 25 A + B; line 33 whole percent splits line 30 for statuses 4 and 5.
  AR1000D: 7a = long-term gain less short-term loss; 8 = 50% of a gain up to $10,000,000, or the loss; 12 loss limited to $3,000 ($1,500 per
  taxpayer for statuses 4 and 5). AR2441: 10 = smallest of expenses and earned income x decimal x 20%.
  AR1000TC: 1 up to $50 per taxpayer; 2 = smaller of the other states' tax and Arkansas tax with less Arkansas tax without that income; 3 = 20% of
  the federal credit; 5 = $500 each; 6 from the table; 7 = $500 each.
Entered: every other amount. Refused: unknown lines, a column the return does not use, dependent care benefits (AR2441 Part III).
"""
from decimal import Decimal, ROUND_CEILING, ROUND_HALF_UP

from taxora.entry_state_tables import grid, record, rows
from taxora._state_lines import ZERO, count, nonneg, signed, whole
from taxora.release_scope import require_state_package
from .diagnostics import refuse

AR3 = {"1": "medical and dental", "5": "real estate tax", "6": "personal property and other taxes", "8": "home mortgage interest to a bank",
       "9": "home mortgage interest to an individual", "10": "points", "11": "investment interest", "13": "cash contributions",
       "14": "art and literary contributions", "15": "other contributions", "16": "contribution carryover", "18": "casualty and theft (AR4684)",
       "19": "post-secondary tuition (AR1075)", "20": "employee business expenses (AR2106)", "21": "other expenses (2% limit)",
       "26": "volunteer firefighter expenses", "27": "gambling losses", "28": "other miscellaneous"}
ADJ = {"1": "border city exemption", "2": "tuition savings program", "3": "IRA", "4": "MSA", "5": "HSA", "6": "student loan interest",
       "7": "intergenerational trust", "8": "moving expenses (AR3903)", "9": "self-employed health insurance", "10": "Keogh, SEP and SIMPLE",
       "11": "early withdrawal penalty", "12": "alimony paid", "13": "support of a disabled individual (AR1000DC)", "14": "organ donor (AR1000-OD)",
       "15": "military reserve expenses", "16": "reforestation", "17": "teacher classroom expense (AR1000CE)", "18": "ABLE contributions"}
OI = {"1": "federal depreciation", "2": "HSA and MSA taxable distributions", "3": "long-term care contracts", "4": "gambling winnings",
      "5": "lottery and contest winnings", "6": "scholarships and stipends", "7": "pass-through entity adjustment", "8": "canceled debt",
      "9": "name, image and likeness income", "10": "other income", "12": "state depreciation", "13": "net operating loss (AR1000NOL)",
      "14": "foreign earned income exclusion", "15": "loss on excess deferral distribution", "16": "pass-through entity adjustment",
      "17": "name, image and likeness income", "18": "other subtractions"}
D = {"1": "federal long-term gain or loss", "2": "adjustment to line 1", "4": "federal net short-term loss (as a positive amount)",
     "5": "adjustment to line 4", "9": "federal short-term gain", "10": "adjustment to line 9"}
COLUMNS = (("a", "A: primary or joint"), ("b", "B: spouse (status 4)"), ("c", "C: Arkansas (AR1000NR)"))
_lines = lambda names, head: tuple((k, f"{head} line {k}: {v}") for k, v in names.items())
ENTRY_TABLES = {
    "ar3": grid(_lines(AR3, "AR3"), ("amount", "Amount")), "ar1000adj": grid(_lines(ADJ, "AR1000ADJ"), *COLUMNS),
    "ar_oi": grid(_lines(OI, "AR-OI"), *COLUMNS), "ar1000d": grid(_lines(D, "AR1000D"), *COLUMNS),
    "ar2441": record(("persons", "Qualifying persons", "count"), ("expenses", "Line 3: qualified expenses"), ("earned", "Line 4: your earned income"),
                     ("spouse_earned", "Line 5: spouse's earned income (statuses 2 and 4)"), ("federal_agi", "Line 7: federal AGI"),
                     ("early_childhood", "Part taken as the early childhood credit (line 43)")),
    "ar1000tc": record(("political", "Line 1: political contributions paid"), ("other_state_tax", "Line 2: tax of the other states"),
                       ("tax_without_other_state", "Line 2, step 2: Arkansas total tax without the other states' income"),
                       ("federal_adoption", "Line 3: federal adoption credit"), ("pku", "Line 4: phenylketonuria credit (AR1113)"),
                       ("stillborn", "Line 5: stillborn children", "count"), ("not_timely", "Return not filed on time (no line 6 credit)", "bool"),
                       ("disabled_dependents", "Line 7: individuals with developmental disabilities", "count"),
                       ("business", "Line 8: credit certificates", rows(("spouse", "Spouse's", "bool"), ("code", "Code"), ("amount", "Amount"), limit=6)))}


def read_columns(name, table, allowed, cols, read=signed):
    """{(line, column): amount} of a grid, refusing unknown lines and columns the return does not use."""
    require_state_package("AR")
    unknown = sorted(set(table or {}) - set(allowed))
    if unknown:
        raise refuse('State AR Schedules', 'see message', f"Arkansas {name} has no entry line {unknown[0]}.", f"Arkansas {name} has no entry line {unknown[0]}.")
    out = {}
    for k in allowed:
        row = (table or {}).get(k, {})
        for c, text in row.items():
            if c not in cols and signed(text or "0"):
                raise refuse('State AR Schedules', 'see message', f"Arkansas {name} line {k}: column {c.upper()} is not used on this return.", f"Arkansas {name} line {k}: column {c.upper()} is not used on this return.")
        for c in cols:
            out[k, c] = read(row.get(c) or "0")
    return out


def _nonneg(name):
    return lambda text: nonneg("Arkansas " + name, "amount", text)


def form_adj(table, cols):
    require_state_package("AR")
    v = read_columns("AR1000ADJ", table, ADJ, cols, _nonneg("AR1000ADJ"))
    l = {k + c: x for (k, c), x in v.items()}
    for c in cols:
        l["19" + c] = sum((v[k, c] for k in ADJ), ZERO)
    return l


def form_oi(table, cols):
    require_state_package("AR")
    v = read_columns("AR-OI", table, OI, cols, signed)
    l = {k + c: x for (k, c), x in v.items()}
    for c in cols:
        l["11" + c] = sum((v[str(k), c] for k in range(1, 11)), ZERO)
        l["19" + c] = sum((v[str(k), c] for k in range(12, 19)), ZERO)
        l["20" + c] = l["11" + c] - l["19" + c]
    return l


def form_d(table, cols, status):
    require_state_package("AR")
    v = read_columns("AR1000D", table, D, cols, signed)
    l = {k + c: x for (k, c), x in v.items()}
    limit = Decimal(1500 if status in (4, 5) else 3000)
    for c in cols:
        if v["4", c] < 0 or v["9", c] < 0 or v["4", c] and v["9", c]:
            raise refuse('State AR Schedules', '4', "Arkansas AR1000D: enter either a short-term loss (line 4) or a short-term gain (line 9), as a positive amount.", "Arkansas AR1000D: enter either a short-term loss (line 4) or a short-term gain (line 9), as a positive amount.")
        l["3" + c], l["6" + c], l["11" + c] = v["1", c] + v["2", c], v["4", c] + v["5", c], v["9", c] + v["10", c]
        l["7a" + c] = l["3" + c] - l["6" + c]
        l["7b" + c] = min(l["7a" + c], Decimal(10000000))
        l["8" + c] = whole(l["7b" + c] / 2) if l["7b" + c] > 0 else l["7b" + c]
        l["12" + c] = max(-limit, l["8" + c] + l["11" + c])
    for k in ("1", "4", "9"):
        l[k + "f"] = sum((v[k, c] for c in cols if c != "c"), ZERO)
    return l


def form_3(table, *, status, agi_a, agi_b):
    """`agi_a`/`agi_b`: line 25 columns A and B (statuses 4 and 5: yours and your spouse's)."""
    require_state_package("AR")
    v = {k: x for (k, _c), x in read_columns("AR3", table, AR3, ("amount",), _nonneg("AR3")).items()}
    l, agi = dict(v), max(ZERO, agi_a + agi_b)
    if v["26"] > (2000 if status in (2, 4) else 1000):
        raise refuse('State AR Schedules', '26', "Arkansas AR3 line 26 cannot exceed $1,000 per volunteer firefighter.", "Arkansas AR3 line 26 cannot exceed $1,000 per volunteer firefighter.")
    l["2"], l["3"] = agi, whole(agi / 10)
    l["4"] = max(ZERO, l["1"] - l["3"])
    l["7"] = l["5"] + l["6"]
    l["12"] = l["8"] + l["9"] + l["10"] + l["11"]
    l["17"] = l["13"] + l["14"] + l["15"] + l["16"]
    l["22"], l["23"], l["24"] = l["20"] + l["21"], agi, whole(agi * Decimal("0.02"))
    l["25"] = max(ZERO, l["22"] - l["24"])
    l["29"] = l["26"] + l["27"] + l["28"]
    l["30"] = sum((l[k] for k in ("4", "7", "12", "17", "18", "19", "25", "29")), ZERO)
    if status in (4, 5):
        l["31a"], l["31b"], l["32"] = agi_a, agi_b, agi_a + agi_b
        share = ZERO if l["32"] <= 0 else min(Decimal(1), max(ZERO, agi_a / l["32"])).quantize(Decimal("0.01"), ROUND_HALF_UP)
        l["33"] = share * 100
        l["34"] = whole(l["30"] * share)
        l["35"] = l["30"] - l["34"]
    return l


def form_2441(entered, status):
    require_state_package("AR")
    name = "Arkansas AR2441"
    n = lambda k: nonneg(name, k.replace("_", " "), (entered or {}).get(k) or "0")
    persons = count(name, "qualifying persons", (entered or {}).get("persons", 0) or 0, 10)
    if status == 5:
        raise refuse('State AR Schedules', 'n/a', f"{name}: married filing separately on different returns needs the exception in its instructions; not built.", f"{name}: married filing separately on different returns needs the exception in its instructions; not built.")
    l = {"3": min(n("expenses"), Decimal(0 if not persons else 3000 if persons == 1 else 6000)), "4": n("earned"), "7": n("federal_agi")}
    l["5"] = n("spouse_earned") if status in (2, 4) else l["4"]
    l["6"] = min(l["3"], l["4"], l["5"])
    steps = max(ZERO, ((min(l["7"], Decimal(43001)) - 15000) / 2000).to_integral_value(ROUND_CEILING))
    l["8"] = Decimal("0.35") - min(steps, Decimal(15)) / 100
    l["9"] = whole(l["6"] * l["8"])
    l["10"] = whole(l["9"] * Decimal("0.2"))
    return l


def additional_credit(status, incomes):
    """AR1000TC line 6 from the ARTCW table; `incomes` is line 28 (both columns for status 4)."""
    require_state_package("AR")

    def one(income):
        if income > 27600:
            return ZERO
        return Decimal(60) - 5 * max(ZERO, ((income - 26500) / 100).to_integral_value(ROUND_CEILING))

    return sum((one(x) for x in incomes), ZERO) * (2 if status == 2 else 1)


def form_tc(entered, *, status, total_tax, incomes, nonresident):
    require_state_package("AR")
    name, e = "Arkansas AR1000TC", entered or {}
    n = lambda k: nonneg(name, k.replace("_", " "), e.get(k) or "0")
    if nonresident and n("other_state_tax"):
        raise refuse('State AR Schedules', '2', f"{name} line 2 is for residents only.", f"{name} line 2 is for residents only.")
    l = {"1": min(n("political"), Decimal(100 if status in (2, 4) else 50)),
         "2": min(n("other_state_tax"), max(ZERO, total_tax - n("tax_without_other_state"))),
         "3": whole(n("federal_adoption") / 5), "4": n("pku"),
         "5": min(total_tax, Decimal(500 * count(name, "stillborn children", e.get("stillborn", 0) or 0, 5))),
         "6": ZERO if e.get("not_timely") else additional_credit(status, incomes),
         "7": Decimal(500 * count(name, "individuals with developmental disabilities", e.get("disabled_dependents", 0) or 0, 6))}
    slots = {False: ["8a", "8b", "8c"], True: ["8d", "8e", "8f"]}
    total = ZERO
    for row in e.get("business") or []:
        code, amount = str(row.get("code", "")).strip().zfill(4), nonneg(name, "line 8 amount", row.get("amount") or "0")
        free = slots[bool(row.get("spouse"))]
        if not code.isdigit() or len(code) != 4 or not free or row.get("spouse") and status not in (2, 4):
            raise refuse('State AR Schedules', '8', f"{name} line 8 takes a four-digit code, three certificates per person.", f"{name} line 8 takes a four-digit code, three certificates per person.")
        slot = free.pop(0)
        l[slot], l[slot + "code"] = amount, "code:" + code
        total += amount
    l["8"] = total
    l["9"] = sum((l[str(k)] for k in range(1, 9)), ZERO)
    return l
