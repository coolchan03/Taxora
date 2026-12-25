"""Tennessee 2025 Form FAE 170 schedules: D, E, F1, J, J1 to J4, K, M, T and the apportionment Schedules N, N1, O, P and R.

Source: the official 2025 FAE 170 instructions, hash-pinned in data/tn-2025-sources-sha256.json (fae170i.pdf); line numbers are theirs. The blank form
could not be downloaded, so nothing is printed. Excise income is federal income by entity type, adjusted, less a standard deduction of up to $50,000.
Self-employment earnings and partner pension deductions cannot create or increase a loss carryover (Schedule K).
Entered, not computed: loss and credit carryovers from Schedules U and V, Schedule X job credits, the recapture worksheet.
Refused: consolidated net worth (Schedules F2, 170NC, 170NC1, 170SF), a tax credit rate or limit above the standard one.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, whole
from taxora._state_sheet import at_most, sheet, total
from taxora.release_scope import require_state_package
from .diagnostics import refuse

SIX = Decimal("0.000001")
ENTRY_CHOICES = {"entity": ("corporation", "S corporation", "partnership", "single member LLC"),
                 "method": ("gross receipts (N)", "property, payroll and sales (N1)", "common carrier (O)", "air carrier (P)", "air express carrier (R)")}
_PREFIX = {"partnership": "p", "single member LLC": "i", "S corporation": "s", "corporation": "c"}


def _add(l, prefix, first, last, column=""):
    return total(l, *(f"{prefix}{i}{column}" for i in range(first, last + 1)))


def _share(value, form):
    ratio = Decimal(str(value))
    if not 0 <= ratio <= 1:
        raise refuse('State TN Fae170 Schedules', 'n/a', f"{form}: the apportionment ratio is a decimal between 0 and 1, such as 0.250000.", f"{form}: the apportionment ratio is a decimal between 0 and 1, such as 0.250000.")
    return ratio


@sheet("TN", "FAE170 Schedules J, K and M",
       "p1 form 1065 line 23; p2 partner income items; p3 loss passed to a public reit; p5 partner expense items; p6 self employment earnings; "
       "p7 partner pension contributions; p8 income passed to a public reit; p9 loss on distributed asset; "
       "i1 schedule c; i2 schedule d; i3 schedule e; i4 schedule f; i5 form 4797; i6 other federal form; i8 self employment earnings; "
       "s1 form 1120s line 22; s2 shareholder income items; s4 shareholder expense items; s5 loss on distributed asset; "
       "c1 form 1120 line 28; c2a reit income; c2b reit dividends paid; c3 unrelated business income; c4 other federal form; c5 contribution carryover used; "
       "c6 capital loss carryover used; c8 contributions over federal limit; c9 capital loss not deducted; "
       "2 intangible expense to affiliate; 3 bonus depreciation not permitted; 4 gain on distributed asset; 5 tennessee excise tax deducted; "
       "6 gross premiums tax; 7 state bond interest; 8 percentage depletion; 9 donated property value over book; 10 excess rent; 11 pass through loss; "
       "12 five percent of gilti; 13 business interest deducted; 14 research deducted; 16 depreciation permitted; 17 excess gain from basis; "
       "18 dividends from 80 percent owned; 19 donations to school support; 20 expenses behind federal credits; 21 safe harbor lease; "
       "23 intangible expense form ie; 24 intangible income; 25 pass through income; 26 government grants; 27 gilti; 28a business interest allowed; "
       "29 research allowed; 33 deductions added back; 38 loss carryover; m8 nonbusiness earnings net; m9 nonbusiness earnings tennessee",
       signed="p1 p2 i1 i2 i3 i4 i5 i6 s1 s2 c1 c2a c3 c4 10 17 21 m8 m9", entity="corporation", apportionment_ratio="1")
def compute_schedule_j(l, entity, apportionment_ratio):
    """p, i, s and c are Schedules J1 to J4; plain numbers are Schedule J, k Schedule K and m Schedule M. Line 39 goes to Schedule B line 4."""
    require_state_package("TN")
    form = "FAE170 Schedule J"
    if entity not in _PREFIX:
        raise refuse('State TN Fae170 Schedules', 'n/a', f"{form}: choose the entity type.", f"{form}: choose the entity type.")
    used = _PREFIX[entity]
    if any(v for k, v in l.items() if k[0] in "pisc" and k[0] != used):
        raise refuse('State TN Fae170 Schedules', 'n/a', f"{form}: fill only the income schedule for a {entity}. Clear the others.", f"{form}: fill only the income schedule for a {entity}. Clear the others.")
    ratio = _share(apportionment_ratio, form)
    no_loss = ZERO
    if used == "p":
        l["p4"], l["p10"] = _add(l, "p", 1, 3), _add(l, "p", 5, 9)
        l["p11"] = income = l["p4"] - l["p10"]
        no_loss = l["p6"] + l["p7"]
    elif used == "i":
        l["i7"] = _add(l, "i", 1, 6)
        l["i9"] = income = l["i7"] - l["i8"]
        no_loss = l["i8"]
    elif used == "s":
        l["s3"], l["s6"] = l["s1"] + l["s2"], l["s4"] + l["s5"]
        l["s7"] = income = l["s3"] - l["s6"]
    else:
        l["c2c"] = l["c2a"] - l["c2b"]
        l["c7"] = l["c1"] + l["c2c"] + _add(l, "c", 3, 6)
        l["c10"] = l["c8"] + l["c9"]
        l["c11"] = income = l["c7"] - l["c10"]
    l["1"] = income
    l["15"] = _add(l, "", 2, 14)
    l["22"] = l["m8"]
    l["30"] = _add(l, "", 16, 27) + l["28a"] + l["29"]
    l["31"] = income + l["15"] - l["30"]
    l["32"] = max(ZERO, min(l["31"], Decimal(50000)))
    l["34"] = l["31"] - l["32"] + l["33"]
    l["35"] = ratio
    l["36"] = whole(l["34"] * ratio)
    l["m10"] = max(ZERO, min(l["m9"], 50000 - l["32"]))
    l["37"] = l["m11"] = l["m9"] - l["m10"]
    at_most(form, l, "38", max(ZERO, l["36"] + l["37"]), "the income on lines 36 and 37")
    l["39"] = l["36"] + l["37"] - l["38"]
    if l["31"] < 0:
        l["k1"], l["k2"], l["k3"] = l["31"], l["18"] + l["22"] + l["33"], no_loss
        l["k4"] = min(ZERO, l["k1"] + l["k2"] + l["k3"])
        l["k5"], l["k6"] = ratio, whole(l["k4"] * ratio)


_OWNED = ("land and buildings", "machinery", "vehicles", "inventories", "other tangible", "partnership property", "", "exempt inventory")


@sheet("TN", "FAE170 apportionment", "; ".join(f"{n}{c} {name} {where}" for n, name in enumerate(_OWNED, 1) if name for c, where in (
           ("a", "tennessee at start"), ("b", "tennessee at end"), ("c", "everywhere at start"), ("d", "everywhere at end")))
       + "; 12a annual rent tennessee; 12b annual rent everywhere; 15a payroll tennessee; 15b payroll everywhere; 16a receipts tennessee; "
       "16b receipts everywhere; n1a miles tennessee; n1b miles everywhere", method="gross receipts (N)")
def compute_apportionment(l, method):
    """The result is 18e for excise tax and 18f for franchise tax. O, P and R average miles with receipts; line 16 holds their receipts."""
    require_state_package("TN")
    form = "FAE170 apportionment"
    owned = [f"{n}{c}" for n in (1, 2, 3, 4, 5, 6, 8) for c in "abcd"] + ["12a", "12b", "15a", "15b"]
    if method not in ENTRY_CHOICES["method"]:
        raise refuse('State TN Fae170 Schedules', 'n/a', f"{form}: choose the method.", f"{form}: choose the method.")
    three = "(N1)" in method
    carrier = method[-3:] in ("(O)", "(P)", "(R)")
    if (any(l[n] for n in owned) and not three) or (l["n1b"] and not carrier):
        raise refuse('State TN Fae170 Schedules', 'n/a', f"{form}: the method chosen does not use property, payroll or miles that were entered. Clear them or change the method.", f"{form}: the method chosen does not use property, payroll or miles that were entered. Clear them or change the method.")

    def factor(name, words):
        inside, everywhere = l[name + "a"], l[name + "b"]
        if inside > everywhere:
            raise refuse('State TN Fae170 Schedules', 'n/a', f"{form}: Tennessee {words} cannot be more than {words} everywhere.", f"{form}: Tennessee {words} cannot be more than {words} everywhere.")
        if not everywhere:
            return None
        l[name + "r"] = (inside / everywhere).quantize(SIX)
        return l[name + "r"]

    def average(parts, weights=(1, 1, 3)):
        kept = [(part, weight) for part, weight in zip(parts, weights) if part is not None]
        if not kept:
            raise refuse('State TN Fae170 Schedules', 'n/a', f"{form}: enter an amount everywhere so the ratio can be figured.", f"{form}: enter an amount everywhere so the ratio can be figured.")
        return (sum(part * weight for part, weight in kept) / sum(weight for _, weight in kept)).quantize(SIX)

    if not three:
        parts = [factor("n1", "miles"), factor("16", "receipts")] if carrier else [factor("16", "receipts")]
        l["18e"] = l["18f"] = average(parts, (1, 1))
        return
    for c in "abcd":
        l["7" + c] = _add(l, "", 1, 6, c)
        l["9" + c] = l["7" + c] - l["8" + c]
        if l["9" + c] < 0:
            raise refuse('State TN Fae170 Schedules', '8', f"{form} line 8: exempt inventory cannot be more than the property on line 7.", f"{form} line 8: exempt inventory cannot be more than the property on line 7.")
    for c, (first, last) in (("a", "ab"), ("b", "cd")):
        l["12" + c] *= 8
        l["10" + c] = whole((l["7" + first] + l["7" + last]) / 2)
        l["11" + c] = whole((l["9" + first] + l["9" + last]) / 2)
        l["13" + c], l["14" + c] = l["10" + c] + l["12" + c], l["11" + c] + l["12" + c]
    payroll, receipts = factor("15", "payroll"), factor("16", "receipts")
    l["18e"] = average([factor("13", "property"), payroll, receipts])
    l["18f"] = average([factor("14", "property"), payroll, receipts])


@sheet("TN", "FAE170 Schedules D, E and T", "d1 gross premiums credit; d2 green energy credit; d3 brownfield credit; d4 broadband credit; d6 job tax credit; "
       "d7 additional annual job credit; d8 qualified production credit; d9 paid family leave credit; t1 industrial machinery cost; "
       "t4 machinery credit carryover; t6 franchise and excise tax before credits; t12 carryover reduction; t13 recapture; "
       "e1 prior overpayment; e2a first installment required; e2b first installment paid; e3a second installment required; e3b second installment paid; "
       "e4a third installment required; e4b third installment paid; e5a fourth installment required; e5b fourth installment paid; e6 extension payment",
       enhanced_machinery_credit=False)
def compute_schedules_d_e_t(l, enhanced_machinery_credit):
    """d10 goes to Schedule C line 9, e7 to line 11 and t13 to Schedule B line 6."""
    require_state_package("TN")
    form = "FAE170 Schedule T"
    if enhanced_machinery_credit:
        raise refuse('State TN Fae170 Schedules', 'n/a', f"{form}: an enhanced rate or limit needs the state's approval letter and is not supported.", f"{form}: an enhanced rate or limit needs the state's approval letter and is not supported.")
    l["t3"] = whole(l["t1"] / 100)
    l["t5"] = l["t3"] + l["t4"]
    l["t7"], l["t8"] = whole(l["t6"] / 2), l["t6"]
    l["t9"] = _add(l, "d", 1, 4) + l["d7"]
    l["t10"] = max(ZERO, l["t8"] - l["t9"])
    l["t11"] = l["d5"] = min(l["t5"], l["t7"], l["t10"])
    l["d10"] = min(_add(l, "d", 1, 9), l["t6"] + l["t13"])
    l["e7"] = l["e1"] + l["e6"] + _add(l, "e", 2, 5, "b")
