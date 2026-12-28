"""Idaho 2025 Form 43 (part-year residents, nonresidents and residents on active military duty), lines 7-81, with Forms 39NR and 44.

Sources (pinned in data/id-2025-sources-sha256.json): EFO00091 (Form 43, 03-02-2026) with its instructions, EFO00087 (39NR), EFO00006 (44).
  20 = 7..19; 26 = 21..25; 27 = 20 - 26; 31 = 28 + 29 - 30 by column; 37 = larger of 35 and 36; 38 = 31B / 31A, four decimals, 0 to 100%;
  39 = 37 x 38; 41 = 31B - 39 - 40, not below zero; 42 = 5.3% above $4,811 ($9,622 joint, HOH, surviving spouse);
  46 = smaller of $17.08 x Idaho months x children and the tax left after lines 43, 44, 45 and a part-year resident's line 63;
  52 = $10; 63 for part-year residents is limited to line 42 - 43, none for nonresidents; 74 = 71 + 72 - 73; 75 = 70 - 62 - 72.
Refused: unreviewed input, unknown status or residency, a nonresident's credit for other states' tax, home credit or food credit, line 73 above 71 + 72.
"""
from decimal import Decimal

from taxora.entry_state_tables import grid
from taxora._state_lines import ZERO, count, nonneg, signed, status, whole
from taxora.release_scope import require_state_package
from taxora.state_id_40 import STATUSES, standard_deduction, tax_worksheet
from taxora.state_id_schedules import (CAPTIONS, ENTRY_39NR, ENTRY_COMMON, adjustments_39nr, food_credit, gift_credits, home_credit,
                                       other_state_39nr, ratio)
from taxora import state_id_schedules as _forms
from .diagnostics import refuse

_P = "Idaho Form 43"
RESIDENCY = ("part_year", "nonresident", "military_resident", "military_nonresident")
INCOME = {"7": "wages", "8": "taxable interest", "9": "dividends", "10": "alimony received", "11": "business income", "12": "capital gain or loss", "13": "other gains or losses",
          "14": "IRA distributions", "15": "pensions and annuities", "16": "rents, partnerships, S corporations, trusts", "17": "farm income", "18": "unemployment", "19": "other income",
          "21": "IRA, HSA and 501(c)(18)(D) deductions", "22": "moving expenses, alimony paid, student loan interest", "23": "self-employment tax, health insurance and plans",
          "24": "early withdrawal penalty", "25": "other deductions"}
DONATIONS = {"54": "Nongame Wildlife", "55": "Children's Trust", "56": "Special Olympics", "57": "Guard and Reserve Family", "58": "American Red Cross", "59": "Veterans Support",
             "60": "Food Bank", "61": "Opportunity Scholarship"}
PAYMENTS = {"65": "fuels tax refund", "66": "Idaho withholding", "67": "estimated payments and 2024 credit", "68": "paid by entity, withheld or ABE", "69": "Tax Reimbursement Incentive and Claim of Right",
            "72": "penalty and interest", "76": "apply to 2026", "79": "refunds from the original return (amended)", "80": "tax paid with the original return (amended)"}
_g = lambda names: grid(tuple((k, f"Line {k}: {v}") for k, v in names.items()), ("amount", "Amount"))
ENTRY_TABLES = {"income": _g(INCOME), "donations": _g(DONATIONS), "payments": _g(PAYMENTS), **ENTRY_39NR, **ENTRY_COMMON}
ENTRY_CHOICES = {"filing_status": STATUSES, "residency": RESIDENCY}
ENTRY_CAPTIONS = {**CAPTIONS, "income": "Lines 7-25: Idaho income and adjustments", "federal_agi": "Line 28 column A: federal adjusted gross income", "months": "Months lived in Idaho",
                  "spouse_months": "Spouse's months lived in Idaho", "boxes": "Line 32: age 65 and blind boxes", "itemized": "Line 33: itemized deductions", "itemized_salt": "Line 34: state and local taxes in line 33",
                  "qbi_and_1a": "Line 40: qualified business income and Schedule 1-A deductions", "children": "Line 46: qualifying children", "fuels_tax": "Line 48: fuels tax",
                  "use_tax": "Line 49: sales or use tax", "qie_recapture": "Line 51: QIE recapture (49ER)", "building_fund_exempt": "Line 52: exempt from the $10 tax", "amended": "Amended return"}


def _table(name, table, allowed, read):
    unknown = sorted(set(table or {}) - set(allowed))
    if unknown:
        raise refuse('State ID Form43', 'see message', f"{_P} {name} has no line {unknown[0]}.", f"{_P} {name} has no line {unknown[0]}.")
    return {k: read(k, (table or {}).get(k, {}).get("amount") or "0") for k in allowed}


def compute_id43(*, filing_status, residency, federal_agi, income=None, months=0, spouse_months=0, boxes=0, claimed_as_dependent=False, earned_income="0", itemized="0",
                 itemized_salt="0", additions_39nr=None, subtractions_39nr=None, retirement=None, child_care=None, energy=None, form_cg=None, qbi_and_1a="0",
                 other_states=None, gifts=None, form_44=None, recapture_44=None, prior_credit_44=None, children=0, fuels_tax="0", use_tax="0",
                 qie_recapture="0", building_fund_exempt=False, donations=None, food_people=None, home_members=0, payments=None, amended=False, reviewed=False):
    require_state_package("ID")
    if not reviewed:
        raise refuse('State ID Form43', 'n/a', f"{_P} input must be reviewed.", f"{_P} input must be reviewed.")
    status(_P, filing_status, STATUSES)
    if residency not in RESIDENCY:
        raise refuse('State ID Form43', 'n/a', f"{_P} residency must be one of {', '.join(RESIDENCY)}.", f"{_P} residency must be one of {', '.join(RESIDENCY)}.")
    n = lambda k, v: nonneg(_P, "line " + k, v)
    typed = lambda k, v: n(k, v) if int(k) > 19 or k in ("7", "8", "9", "10", "14", "15", "18") else signed(v)
    l, out = _table("income", income, INCOME, typed), {}
    l["20"], l["26"] = sum((l[str(k)] for k in range(7, 20)), ZERO), sum((l[str(k)] for k in range(21, 26)), ZERO)
    l["27"] = l["28b"] = l["20"] - l["26"]
    l["28a"] = signed(federal_agi)
    cg = out["form_cg"] = _forms.form_cg(form_cg) if form_cg else None
    nr = adjustments_39nr(additions_39nr, subtractions_39nr, status=filing_status, retirement=retirement, care=child_care, energy=energy, cg=cg["11"] if cg else ZERO)
    for c in "ab":
        l["29" + c], l["30" + c] = nr["a5_" + c], nr["b27_" + c]
        l["31" + c] = l["28" + c] + l["29" + c] - l["30" + c]
    l["33"], l["34"] = n("33", itemized), n("34", itemized_salt)
    l["35"] = max(ZERO, l["33"] - l["34"])
    l["36"] = standard_deduction(filing_status=filing_status, boxes=boxes, claimed_as_dependent=claimed_as_dependent, earned_income=earned_income)
    l["37"] = max(l["35"], l["36"])
    share = ratio(l["31b"], l["31a"])
    l["38"], l["39"], l["40"] = share * 100, whole(l["37"] * share), n("40", qbi_and_1a)
    l["41"] = max(ZERO, l["31b"] - l["39"] - l["40"])
    l["42"] = tax = tax_worksheet(filing_status=filing_status, taxable_income=str(l["41"]))
    outsider = residency in ("nonresident", "military_nonresident")
    if outsider and (other_states or home_members or food_people):
        raise refuse('State ID Form43', 'n/a', f"{_P}: nonresidents cannot claim the other states', home or food credit.", f"{_P}: nonresidents cannot claim the other states', home or food credit.")
    if residency == "part_year" and home_members:
        raise refuse('State ID Form43', '64', f"{_P} line 64 is for Idaho residents only.", f"{_P} line 64 is for Idaho residents only.")
    military = residency == "military_resident"
    copies = [other_state_39nr(row, tax=tax, income=l["31b"], military=military) for row in other_states or []]
    if len(copies) > 3:
        raise refuse('State ID Form43', 'n/a', f"{_P} takes at most three other states here.", f"{_P} takes at most three other states here.")
    l["43"] = min(tax, sum((c["d7" if military else "c10"] for c in copies), ZERO))
    business = _forms.form_44(form_44, recapture_44, prior_credit_44)
    if form_44 or recapture_44 or prior_credit_44:
        out["form_44"] = business
    given = gift_credits(gifts, joint=filing_status == "mfj", tax=tax, other_state=l["43"], investment=business["1"])
    l["44"], l["45"] = given["4"], business["10"]
    if claimed_as_dependent and food_people:
        raise refuse('State ID Form43', '63', f"{_P} line 63 food tax credit is not allowed to a claimed dependent.", f"{_P} line 63 food tax credit is not allowed to a claimed dependent.")
    l["63"] = food_credit(food_people)
    if residency == "part_year":
        l["63"] = min(l["63"], tax - l["43"])
    lived = count(_P, "months in Idaho", months, 12)
    l["6_months"], l["6_spouse_months"] = Decimal(lived), Decimal(count(_P, "spouse's months in Idaho", spouse_months, 12))
    if l["6_spouse_months"] and filing_status != "mfj":
        raise refuse('State ID Form43', 'n/a', f"{_P}: spouse's months are for joint returns.", f"{_P}: spouse's months are for joint returns.")
    child = whole(Decimal("17.08") * lived * count(_P, "qualifying children", children, 20)) if lived < 12 else Decimal(205 * count(_P, "qualifying children", children, 20))
    left = tax - l["43"] - l["44"] - l["45"] - (l["63"] if residency == "part_year" else ZERO)
    l["46"] = min(child, max(ZERO, left))
    l["47"] = max(ZERO, tax - l["43"] - l["44"] - l["45"] - l["46"])
    l["48"], l["49"], l["50"], l["51"] = n("48", fuels_tax), n("49", use_tax), business["r6"], n("51", qie_recapture)
    ten = ZERO if building_fund_exempt else Decimal(10)
    l["53"] = l["47"] + l["48"] + l["49"] + l["50"] + l["51"] + ten
    l.update(_table("donations", donations, DONATIONS, n))
    l["62"] = l["53"] + sum((l[k] for k in DONATIONS), ZERO)
    l["64"] = home_credit(home_members, nr["b11_a"] or nr["b11_b"])
    l.update(_table("payments", payments, PAYMENTS, n))
    l["70"] = sum((l[str(k)] for k in range(63, 70)), ZERO)
    l["71"], l["73"] = max(ZERO, l["62"] - l["70"]), business["p5"]
    if l["73"] > l["71"] + l["72"]:
        raise refuse('State ID Form43', '73', f"{_P} line 73 cannot exceed lines 71 plus 72.", f"{_P} line 73 cannot exceed lines 71 plus 72.")
    net = l["62"] + l["72"] - l["70"]
    l["74"], l["75"] = max(ZERO, net - l["73"]), max(ZERO, -net)
    l["76_apply"] = l.pop("76")
    if l["76_apply"] > l["75"]:
        raise refuse('State ID Form43', '76', f"{_P} line 76 cannot exceed the line 75 overpayment.", f"{_P} line 76 cannot exceed the line 75 overpayment.")
    l["76_refund"] = l["75"] - l["76_apply"]
    if amended:
        l["78"] = l["74"] - l["75"]
        l["81"] = l["78"] + l["79"] - l["80"]
    elif l["79"] or l["80"]:
        raise refuse('State ID Form43', '79', f"{_P} lines 79 and 80 are for amended returns.", f"{_P} lines 79 and 80 are for amended returns.")
    first = copies[0] if copies else {}
    out["form_39nr"] = {**nr, **first, **{"e" + k: v for k, v in given.items()}, "f4": l["64"]}
    out.update({f"form_39nr_{k}": c for k, c in enumerate(copies[1:], 2)})
    return {**l, **{k: v for k, v in out.items() if v}}
