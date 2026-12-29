"""Vermont 2025 Schedules IN-112 and IN-113 with their worksheets, for Form IN-111.

Official pinned sources (references/state-local/US-VT/2025/, SHA-256 in data/vt-2025-sources-sha256.json; tax.vermont.gov):
  IN-112-2025.pdf, IN-112-Instr-2025.pdf, IN-113-2025.pdf, IN-113-Instr-2025.pdf, IN-111-Instr-2025.pdf.
Rules read: IN-112 Part I line 19 = additions less subtractions. Medical deduction = medical less standard deduction and exemptions. Retirement exemption: all
  below $55,000 ($70,000 joint) of AGI, gone at $65,000 ($80,000), social security in full or other uncovered pensions up to $10,000. Military retirement: all
  up to $125,000, gone at $175,000. Part II: 72% of the federal care credit; $1,000 per child born 2019-2025 less $20 for each started $1,000 over $125,000;
  38% of the federal earned income credit (100% with no children); $250 veteran credit less $5 per full $100 over $25,000; part-year share = IN-113 14B / 14A.
  IN-113 line 35 = Vermont income / AGI as a percentage to four decimals, 0 to 100.
  Child care contribution 0.11% of Vermont self-employment income. Use tax by the estimate table or 6% of purchases.
Refused: refundable credits for a nonresident, military training pay over $2,000 or with AGI of $50,000 or more, negative entries.
Not built: Schedules IN-117, IN-119, IN-153, HS-122, HI-144 and RCC-146 (amounts are typed). Worksheet IN-152 is in
  taxora/state_vt_in152.py.
"""
from decimal import Decimal, ROUND_CEILING, ROUND_HALF_UP

from taxora._state_lines import ZERO, count, form_lines, nonneg, ratio, signed, whole
from taxora.entry_state_tables import grid, record
from taxora.release_scope import require_state_package
from .diagnostics import refuse

F = "Vermont"
ADDITIONS = form_lines("1 All tax-exempt state and local interest; 2 Vermont interest in line 1; 4 Bonus depreciation")
SUBTRACTIONS = form_lines(
    "7 U.S. obligation interest; 8 Capital gains exclusion, IN-153; 9 Prior years' bonus depreciation; 10 Taxable state refunds; "
    "14 Railroad retirement; 15 Vermont bond and note interest; 16a Student loan interest paid; 16b Student loan interest deducted federally")
WORKSHEETS = record(("medical", "Line 11: Schedule A line 4 medical"), ("medical_not_allowed", "Line 11: retirement community fees"),
                    ("social_security", "Line 12: taxable social security"), ("other_retirement", "Line 12: or pension without social security"),
                    ("military_retirement", "Line 13: taxable military retirement"))
CREDITS = record(("care_credit", "Line 1: federal Form 2441 line 11"), ("children", "Line 3: children born 2019-2025", "count"),
                 ("eic_children", "Line 5: Schedule EIC children", "count"), ("federal_eitc", "Line 6: federal earned income credit"),
                 ("veteran", "Lines 8-12: veteran", "bool"))
INCOME = (("1", "Wages"), ("2", "Taxable interest"), ("3", "Ordinary dividends"), ("4", "IRAs, pensions, annuities"), ("5", "Taxable social security"),
          ("6", "State refunds"), ("7", "Alimony received"), ("8", "Business income"), ("9", "Capital gain"), ("10", "Rents, partnerships, trusts"),
          ("11", "Farm income"), ("12", "Unemployment"), ("13", "Other income"), ("15", "IRA, SEP, SIMPLE"), ("16", "Student loan interest"),
          ("17", "Employee deductions"), ("18", "Self-employment deductions"), ("19", "Health savings account"), ("20", "Moving expenses"),
          ("21", "Early withdrawal penalty"), ("22", "Alimony paid"), ("24", "Educator expenses, tuition"), ("25", "Other adjustments"))
IN113 = grid(INCOME, ("federal", "A Federal"), ("vermont", "B Vermont portion"))
MILITARY = record(("active_duty", "Active duty pay outside Vermont"), ("training", "Guard and Reserve training pay in Vermont"),
                  ("loan_repayment", "Student loan repayment in AGI"))
PURCHASES = record(("estimate", "1a: use the estimate table", "bool"), ("under_1000", "2a: items under $1,000"), ("over_1000", "3a: items of $1,000 or more"),
                   ("tax_paid", "3d: sales tax paid to other states"))


def _cents(top, bottom):
    return min(Decimal(1), ratio(max(ZERO, top), Decimal(bottom), 2))


def modifications(*, agi, joint, additions, subtractions, worksheets, standard_and_exemptions):
    """Schedule IN-112 Part I."""
    require_state_package("VT")
    s, form = {}, F + " IN-112"
    for table, values in ((ADDITIONS, additions), (SUBTRACTIONS, subtractions)):
        allowed = [b.name for b in table.boxes]
        for line in values:
            if line not in allowed:
                raise refuse('State VT Schedules', 'see message', f"{form} Part I has no typed line {line}.", f"{form} Part I has no typed line {line}.")
        s.update({line: nonneg(form, "line " + line, values.get(line) or "0") for line in allowed})
    s["3"] = s["1"] - s["2"]
    if s["3"] < 0:
        raise refuse('State VT Schedules', '2', f"{form} line 2 cannot be more than line 1.", f"{form} line 2 cannot be more than line 1.")
    s["6"] = s["3"] + s["4"]
    n = lambda k: nonneg(form, k.replace("_", " "), worksheets.get(k) or "0")
    s["11"] = max(ZERO, n("medical") - n("medical_not_allowed") - standard_and_exemptions)
    security, other = n("social_security"), n("other_retirement")
    if security and other:
        raise refuse('State VT Schedules', '12', f"{form} line 12: elect social security or the other retirement income, not both.", f"{form} line 12: elect social security or the other retirement income, not both.")
    top = 80000 if joint else 65000
    share = Decimal(1) if agi < top - 10000 else _cents(top - agi, 10000)
    s["12"] = whole((security or min(other, Decimal(10000))) * share)
    s["13"] = whole(n("military_retirement") * (Decimal(1) if agi <= 125000 else _cents(175000 - agi, 50000)))
    s["16c"] = ZERO if agi > (200000 if joint else 120000) else max(ZERO, s["16a"] - s["16b"])
    s["18"] = sum((s[k] for k in ("7", "8", "9", "10", "11", "12", "13", "14", "15", "16c")), ZERO)
    s["19"] = s["6"] - s["18"]
    return s


def refundable_credits(credits, *, agi, vermont_income=None, total_income=None):
    """Schedule IN-112 Part II; give the IN-113 line 14 amounts for a part-year resident."""
    require_state_package("VT")
    form = F + " IN-112 Part II"
    n = lambda k: nonneg(form, k.replace("_", " "), credits.get(k) or "0")
    s = {"1": n("care_credit"), "3": count(form, "line 3", credits.get("children") or 0), "5": count(form, "line 5", credits.get("eic_children") or 0),
         "6": n("federal_eitc")}
    s["2"] = whole(s["1"] * Decimal("0.72"))
    per_child = max(ZERO, 1000 - 20 * max(ZERO, ((agi - 125000) / 1000).to_integral_value(ROUND_CEILING)))
    s["4"] = s["3"] * per_child
    s["7"] = whole(s["6"] * Decimal("0.38")) if s["5"] else s["6"]
    s["12"] = max(ZERO, 250 - 5 * (max(ZERO, agi - 25000) // 100)) if credits.get("veteran") else ZERO
    s["13"] = s["17"] = s["2"] + s["4"] + s["7"] + s["12"]
    if total_income is not None:
        s["14"], s["15"] = nonneg(form, "line 14", str(vermont_income)), nonneg(form, "line 15", str(total_income))
        s["16"] = (ratio(vermont_income, total_income, 6, cap=True) * 100).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
        s["17"] = whole(s["13"] * s["16"] / 100)
    return s


def income_adjustment(*, agi, columns=None, military=None):
    """Schedule IN-113; line 35 is a percentage."""
    require_state_package("VT")
    form, s = F + " IN-113", {}
    if columns:
        names = [k for k, _ in INCOME]
        if set(columns) - set(names):
            raise refuse('State VT Schedules', 'see message', f"{form} has no entry line {sorted(set(columns) - set(names))[0]}.", f"{form} has no entry line {sorted(set(columns) - set(names))[0]}.")
        for letter, key in (("A", "federal"), ("B", "vermont")):
            for line in names:
                v = (columns.get(line) or {}).get(key) or "0"
                s[line + letter] = signed(v) if line in ("8", "9", "10", "11", "13") else nonneg(form, "line " + line + letter, v)
            s["14" + letter] = sum((s[str(i) + letter] for i in range(1, 14)), ZERO)
            s["26" + letter] = sum((s[k + letter] for k in names if int(k) > 14), ZERO)
        s["27"], s["28"] = s["14A"] - s["26A"], s["14B"] - s["26B"]
        if s["27"] != agi:
            raise refuse('State VT Schedules', '27', f"{form} line 27 must equal IN-111 line 1: {s['27']} is not {agi}.", f"{form} line 27 must equal IN-111 line 1: {s['27']} is not {agi}.")
        s["29"] = s["31"] = s["27"] - s["28"]
    s["30"], s["31"] = agi, s.get("31", ZERO)
    pay = {k: nonneg(form, "line 32 " + k, (military or {}).get(k) or "0") for k in ("active_duty", "training", "loan_repayment")}
    if pay["training"] and (pay["training"] > 2000 or agi >= 50000):
        raise refuse('State VT Schedules', '32', f"{form} line 32: training pay is limited to $2,000 and to an AGI under $50,000.", f"{form} line 32: training pay is limited to $2,000 and to an AGI under $50,000.")
    s["32"] = sum(pay.values(), ZERO)
    s["33"] = s["31"] + s["32"]
    s["34"] = s["30"] - s["33"]
    s["35"] = (ZERO if s["34"] < 0 else Decimal(100) if s["30"] <= 0
                else ratio(s["34"], s["30"], 6, cap=True) * 100).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    return s


def child_care_contribution(self_employment, outside="0"):
    """IN-111 line 21 worksheet."""
    require_state_package("VT")
    a, b = nonneg(F, "Schedule SE line 6", self_employment), nonneg(F, "self-employment outside Vermont", outside)
    if b > a:
        raise refuse('State VT Schedules', '21', "Vermont IN-111 line 21: income earned outside Vermont cannot be more than Schedule SE line 6.", "Vermont IN-111 line 21: income earned outside Vermont cannot be more than Schedule SE line 6.")
    return whole((a - b) * Decimal("0.0011"))


def use_tax(agi, purchases):
    """IN-111 line 22 worksheet."""
    require_state_package("VT")
    n = lambda k: nonneg(F, "use tax " + k, purchases.get(k) or "0")
    if purchases.get("estimate"):
        if n("under_1000"):
            raise refuse('State VT Schedules', '22', "Vermont IN-111 line 22: use the estimate table or the purchase records, not both.", "Vermont IN-111 line 22: use the estimate table or the purchase records, not both.")
        if agi > 100000:
            small = min(Decimal(150), whole(agi * Decimal("0.0005")))
        else:                                            # $10 at $20,001 and $5 more for each $10,000
            small = ZERO if agi <= 20000 else Decimal(5) * (agi / 10000).to_integral_value(ROUND_CEILING) - 5
    else:
        small = whole(n("under_1000") * Decimal("0.06"))
    return max(ZERO, small + whole(n("over_1000") * Decimal("0.06")) - n("tax_paid"))
