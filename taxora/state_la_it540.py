"""Louisiana 2025 Form IT-540 (resident) lines 7-47 and Form IT-540B (nonresident and part-year resident) lines 7-49, with their schedules.

Sources (pinned in data/la-2025-sources-sha256.json): IT540WEB-BC-2025-F.pdf, IT540i-WEB-2025-Revised-7-26.pdf, it540b.pdf
(IT540B(2025)WEB-BC-F.pdf) and it540bi.pdf (IT540Bi-2025.pdf). Whole dollars. Joins the older line modules into one return:
  IT-540: 7 = Schedule E line 5; 8 standard deduction; 9D = 9B - 9C; 11 = 3% of line 10; 13-22 credits by priority; 23A-47 settlement.
  IT-540B: 7 and 8 from the NPR worksheet; 9 = 8 / 7, cut (not rounded) to two decimals of a percent, 0% to 100%; 11E = 11D x line 9;
  12 = 8 - 10 - 11E. Social security has no Louisiana column. There is no credit for taxes paid to other states and no Louisiana EIC line.
Coded credits and exemptions are entered with the code printed on the schedule. Entered: the interest and penalty worksheets,
Form R-19000A, Form R-6135 certificates, amounts of the coded credits.
Refused: unreviewed input, codes not printed on the schedule, duplicates of a code on Schedule E or the NPR worksheet, social security in the
Louisiana column, credits above and below the $25,000 income line on the wrong schedule, Form R-10606 claims above Louisiana income.
"""
from decimal import Decimal, ROUND_DOWN

from taxora.entry_state_tables import grid, record, rows
from taxora._state_lines import ZERO, count, nonneg, signed, whole
from taxora.release_scope import require_state_package
from taxora.state_la import STANDARD_DEDUCTION
from taxora.state_la_credits import (louisiana_credit_for_taxes_paid_to_other_states, nonrefundable_childcare_school_readiness,
                                     refundable_childcare_school_readiness)
from taxora.state_la_it540_lines23_40 import it540_lines_23_to_47, use_tax_worksheet
from .diagnostics import refuse

FEDERAL_STANDARD = {1: 15750, 3: 15750, 2: 31500, 5: 31500, 4: 23625}
EXEMPT_B = {f"{n:02d}E" for n in (1, 2, 3, 4, 5, 6, 8, 9, 10, 11, 13, 14, 16, 17, 18, 19, 20, 21, 22, 23, 24, 27, 28, 29, 32, 49)}
EXEMPT = EXEMPT_B | {"07E", "30E", "31E"}
CODES_C = {"100", "150", "155", "190", "199"}
CODES_F = {f"{n}F" for n in (52, 54, 58, 59, 65, 66, 67, 68, 70, 73, 76, 77, 78, 79, 80)}
CODES_I = {"50F", "51F"}
CODES_J = {str(n) for n in (202, 305, 310, 399, 412, 424, 454, 457, 458, 459, 460, 461, 462, 463, 464, 465, 466, 500, 502, 504, 506, 508, 510, 550, 599)}
CODES_J_TRANSFER = {str(n) for n in (251, 252, 253, 257, 258, 261, 262, 299)}
ADDBACKS = {"2a": "interest and dividends of other states", "2b": "START contributions recaptured", "2c": "START K12 contributions recaptured",
            "2d": "pass-through entity loss", "2e": "federal depreciation taken earlier as state bonus"}
FUNDS = {"2": "Military Family Assistance", "3": "Coastal Protection and Restoration", "4": "START Program", "5": "Wildlife Habitat",
         "6": "Cancer Advisory Board", "7": "Food Bank Association", "8": "Make-A-Wish", "9": "American Red Cross", "10": "National Guard Honor Guard",
         "11": "Dreams Come True", "12": "Sexual Trauma Awareness", "13": "Maddie's Footprints"}
NPR = {"1": "wages", "2": "taxable interest", "3": "dividends", "4": "business and farm", "5": "gains", "6": "IRAs, pensions, annuities",
       "7": "rents, partnerships, S corporations, trusts", "8": "social security (Federal column only)", "9": "other income",
       "11": "adjustments to income"}
_coded = lambda limit: rows(("code", "Code"), ("amount", "Amount"), limit=limit)
_money = lambda names, head: grid(tuple((k, f"{head} line {k.upper()}: {v}") for k, v in names.items()), ("amount", "Amount"))
_SHARED = {
    "child_care": record(("federal_credit", "Federal child care credit (Schedule 3, line 2)"), ("prior_child", "Child care credit carried from 2020-2024"),
                         ("prior_school", "School readiness credit carried from 2020-2024"), ("star5", "Children at a five-star center", "count"),
                         ("star4", "Four-star", "count"), ("star3", "Three-star", "count"), ("star2", "Two-star", "count"),
                         ("earned", "Your earned income (federal AGI of $25,000 or less)"), ("spouse_earned", "Spouse's earned income"),
                         ("expense1", "Qualified expenses, first child"), ("expense2", "Qualified expenses, second child"),
                         ("expense3", "Qualified expenses, other children")),
    "schedule_c": _coded(4), "schedule_f": _coded(5), "schedule_i": _coded(5), "schedule_j": _coded(6), "schedule_j_transferable": _coded(4),
    "schedule_f_musical": grid((("6", "Schedule F line 6: musical and theatrical (62F)"), ("7", "Line 7"), ("8", "Line 8")), ("amount", "Amount")),
    "donations": _money(FUNDS, "Donation schedule"),
    "payments": record(("withholding", "Louisiana tax withheld"), ("carried_from_2024", "Credit carried forward from 2024"),
                       ("composite", "Composite partnership payment (IT-540B only)"), ("estimated", "Estimated payments"), ("extension", "Extension payment")),
    "amounts_due": record(("underpayment_penalty", "Underpayment penalty (Form R-210R)"), ("credit_to_2026", "Credit to 2026"),
                          ("military", "Additional donation: military families"), ("coastal", "Additional donation: coastal"),
                          ("food_bank", "Additional donation: food banks"), ("interest", "Interest worksheet line 5"),
                          ("late_filing", "Delinquent filing penalty worksheet line 3"), ("late_payment", "Delinquent payment penalty worksheet line 7"))}
ENTRY_TABLES = {
    **_SHARED, "addbacks": _money(ADDBACKS, "Schedule E"), "exempt_income": _coded(7),
    "other_states": rows(("state", "State"), ("net_tax_paid", "Net income tax paid"), ("la_income", "Louisiana income taxed there"), limit=7),
    "npr": grid(tuple((k, f"NPR line {k}: {v}") for k, v in NPR.items()), ("federal", "Federal"), ("louisiana", "Louisiana"))}
ENTRY_CHOICES = {"filing_status": (1, 2, 3, 4, 5)}
ENTRY_CAPTIONS = {"filing_status": "Filing status (1 single, 2 joint, 3 separate, 4 head of household, 5 surviving spouse)",
                  "federal_agi": "Schedule E line 1: federal AGI", "federal_itemized": "Federal itemized deductions (Schedule A line 17)",
                  "federal_medical": "Federal medical deduction (Schedule A line 4)", "federal_eic": "Federal earned income credit",
                  "use_tax_purchases": "Purchases subject to use tax", "road_usage_fee": "Electric and hybrid vehicle fee (Form R-19000A)",
                  "no_federal_return": "Not required to file a federal return", "exempt_income": "Exempt income with code (01E to 49E)"}


def _n(form, label, value):
    return nonneg(form, label, value or "0")


def _coded_rows(form, first, entered, allowed, unique=False):
    out, seen = {}, set()
    for i, row in enumerate(entered or [], first):
        code = str(row.get("code", "")).strip().upper()
        code = code.zfill(3) if code.endswith("E") else code
        if code not in allowed or unique and code in seen:
            raise refuse('State LA It540', 'see message', f"{form} line {i}: code {code or '(blank)'} is not printed on the schedule or is entered twice.", f"{form} line {i}: code {code or '(blank)'} is not printed on the schedule or is entered twice.")
        seen.add(code)
        out[str(i)] = (code, _n(form, f"line {i}", row.get("amount")))
    return out


def _put(rows_in, out, total=ZERO):
    for line, (code, amount) in rows_in.items():
        out[line], out[line + "code"] = amount, "code:" + code.rstrip("EF")
        total += amount
    return total


def _stars(care):
    return {s: count("Louisiana star rating", s + "-star children", care.get("star" + s, 0) or 0, 20) for s in "2345"}


def _return(form, l, first, status, agi, *, child_care, schedule_c, schedule_f, schedule_f_musical, schedule_i, schedule_j, schedule_j_transferable,
            donations, payments, amounts_due, use_tax_purchases, road_usage_fee, other_state=(ZERO, ZERO), eic=ZERO, no_federal_return=False):
    """Credits by priority and the settlement. `first` is the tax line (11 or 13); the IT-540B has no EIC line."""
    b, care, out = first == 13, child_care or {}, {}
    tax = l[str(first)]
    c = {} if b else {"1a": other_state[0], "1b": other_state[1]}
    c_total = _put(_coded_rows(form + " Schedule C", 1 if b else 2, schedule_c, CODES_C), c, ZERO if b else other_state[1])
    c["5" if b else "6"] = l[str(first + 1)] = c_total
    after = l[str(first + 2)] = ZERO if no_federal_return else max(ZERO, tax - c_total)
    n = first + 3                                                                     # 14 on IT-540, 16 on IT-540B
    l[str(n)] = l[f"{n}a"] = l[f"{n}b"] = l[str(n + 1)] = ZERO
    expenses = [care[k] for k in ("expense1", "expense2", "expense3") if care.get(k)]
    if expenses:
        if agi > 25000:
            raise refuse('State LA It540', 'n/a', f"{form}: the refundable child care credit needs federal AGI of $25,000 or less.", f"{form}: the refundable child care credit needs federal AGI of $25,000 or less.")
        w = refundable_childcare_school_readiness(
            federal_agi=int(max(ZERO, agi)), joint_return=status == 2, taxpayer_earned_income=care.get("earned", "0") or "0",
            spouse_earned_income=care.get("spouse_earned", "0") or "0", expenses_by_dependent=expenses, qualified_star_counts=_stars(care),
            eligibility_reviewed=True, star_evidence_reviewed=True)["worksheet"]
        l[f"{n}a"], l[f"{n}b"] = whole(Decimal(w["line14a_qualified_expenses"])), whole(Decimal(w["line14b_allowable_expenses"]))
        l[str(n)] = whole(Decimal(w["line11_refundable_childcare_credit"]))
        l[str(n + 1)] = whole(l[str(n)] * sum((v * Decimal(s) for s, v in zip(("0.5", "1", "1.5", "2"), _stars(care).values())), ZERO))
    f = {}
    f_total = _put(_coded_rows(form + " Schedule F", 1, schedule_f, CODES_F), f)
    for k in ("6", "7", "8"):
        f[k] = _n(form, "Schedule F line " + k, (schedule_f_musical or {}).get(k, {}).get("amount"))
        f_total += f[k]
    f["9"] = f_total
    if not b:
        l["16"] = whole(eic * Decimal("0.05"))
    m = 17 if not b else 18
    l[str(m)] = f_total
    total = l[str(m + 1)] = l[str(n)] + l[str(n + 1)] + f_total + (ZERO if b else l["16"])
    left = l[str(m + 2)] = max(ZERO, after - total)
    l[str(m + 3)] = max(ZERO, total - after)
    j, nonref = {}, [care.get(k) for k in ("federal_credit", "prior_child", "prior_school")]
    if any(nonref) and not expenses:
        if agi <= 25000:
            raise refuse('State LA It540', 'n/a', f"{form}: the nonrefundable child care credit needs federal AGI above $25,000.", f"{form}: the nonrefundable child care credit needs federal AGI above $25,000.")
        credit, prior_child, prior_school = (_n(form, "child care credit", v) for v in nonref)
        claimed = left > 0 and (credit > 0 or prior_child > 0) or credit > 0
        w = nonrefundable_childcare_school_readiness(
            federal_agi=int(agi), federal_childcare_credit=str(credit), childcare_eligibility_reviewed=True, claimed_louisiana_childcare_credit=claimed,
            qualified_star_counts=_stars(care), star_evidence_reviewed=True, prior_childcare_carryforward=str(prior_child),
            prior_school_readiness_carryforward=str(prior_school), tax_available=str(left))
        s = w["schedule_j"]
        j = {"1": credit, "2": whole(Decimal(s["2_current_childcare"])), "3": whole(Decimal(s["3_childcare_carryforward"])),
             "4": whole(Decimal(s["4_current_school_readiness"])), "5": whole(Decimal(s["5_school_readiness_carryforward"]))}
        out["child_care_carryforward"] = w["carryforward_to_2026"]
    j_total = sum((v for k, v in j.items() if k != "1"), ZERO)
    j_total = _put(_coded_rows(form + " Schedule J", 6, schedule_j, CODES_J), j, j_total)
    j["16"] = j_total = _put(_coded_rows(form + " Schedule J", 12, schedule_j_transferable, CODES_J_TRANSFER), j, j_total)
    l[str(m + 4)] = min(j_total, left)
    l[str(m + 5)] = left - l[str(m + 4)]
    i = {}
    i["6"] = i_total = _put(_coded_rows(form + " Schedule I", 1, schedule_i, CODES_I), i)
    unknown = sorted(set(donations or {}) - set(FUNDS))
    if unknown:
        raise refuse('State LA It540', 'see message', f"{form} donation schedule has no line {unknown[0]}.", f"{form} donation schedule has no line {unknown[0]}.")
    d = {k: _n(form, "donation line " + k, (donations or {}).get(k, {}).get("amount")) for k in FUNDS}
    d["14"] = sum(d.values(), ZERO)
    pay = {k: _n(form, k, (payments or {}).get(k)) for k in ("withholding", "carried_from_2024", "composite", "estimated", "extension")}
    due = {k: _n(form, k, (amounts_due or {}).get(k)) for k in
           ("underpayment_penalty", "credit_to_2026", "military", "coastal", "food_bank", "interest", "late_filing", "late_payment")}
    if pay["composite"] and not b:
        raise refuse('State LA It540', 'n/a', f"{form} has no composite partnership payment line.", f"{form} has no composite partnership payment line.")
    use, fee = whole(use_tax_worksheet(taxable_purchases=_n(form, "use tax purchases", use_tax_purchases), reviewed=True)), _n(form, "road usage fee", road_usage_fee)
    paid = l[str(m + 3)] + i_total + sum(pay.values(), ZERO)
    over = paid > l[str(m + 5)] + use + fee
    s = it540_lines_23_to_47(
        line20=l[str(m + 3)], line22=l[str(m + 5)], line23a=use, line23b=fee, line26=i_total, line27=pay["withholding"], line28=pay["carried_from_2024"],
        line29=pay["composite"] + pay["estimated"], line30=pay["extension"], line33=due["underpayment_penalty"] if over else ZERO, line35=d["14"],
        line37=due["credit_to_2026"], line40=due["military"], line41=due["coastal"], line42=due["food_bank"], line43=due["interest"],
        line44=due["late_filing"], line45=due["late_payment"], line46=ZERO if over else due["underpayment_penalty"], reviewed=True)
    for k, v in s.items():
        if k[:2].isdigit():
            number = int(k[:2])
            l[(str(number + (0 if not b else 1 if number < 30 else 2)) + k[2:]).lower()] = whole(v)
    if b:
        l["30"], l["31"] = pay["composite"], pay["estimated"]
    d["1"] = l[str(36 if b else 34)]
    for name, part in (("schedule_c", c), ("schedule_d", d), ("schedule_f", f), ("schedule_i", i), ("schedule_j", j)):
        if any(v for v in part.values() if not isinstance(v, str)):
            out[name] = part
    return {**l, **out}


def _itemized(form, l, line, status, federal_itemized, federal_medical):
    l[line + "a"], l[line + "b"] = _n(form, "federal itemized deductions", federal_itemized), _n(form, "medical deduction", federal_medical)
    if l[line + "b"] > l[line + "a"]:
        raise refuse('State LA It540', 'n/a', f"{form}: the medical deduction is part of the federal itemized deductions, so it cannot be larger.", f"{form}: the medical deduction is part of the federal itemized deductions, so it cannot be larger.")
    l[line + "c"] = Decimal(FEDERAL_STANDARD[status]) if l[line + "a"] else ZERO
    l[line + "d"] = max(ZERO, l[line + "b"] - l[line + "c"])
    return l[line + "d"]


def _check(form, filing_status, reviewed):
    require_state_package("LA")
    if not reviewed:
        raise refuse('State LA It540', 'n/a', f"{form} input must be reviewed.", f"{form} input must be reviewed.")
    if filing_status not in STANDARD_DEDUCTION:
        raise refuse('State LA It540', 'n/a', f"{form} filing status must be 1 through 5.", f"{form} filing status must be 1 through 5.")


def compute_it540(*, filing_status, federal_agi="0", addbacks=None, exempt_income=None, federal_itemized="0", federal_medical="0", other_states=None,
                  federal_eic="0", no_federal_return=False, child_care=None, schedule_c=None, schedule_f=None, schedule_f_musical=None, schedule_i=None,
                  schedule_j=None, schedule_j_transferable=None, donations=None, payments=None, amounts_due=None, use_tax_purchases="0",
                  road_usage_fee="0", reviewed=False):
    require_state_package("LA")
    form = "Louisiana Form IT-540"
    _check(form, filing_status, reviewed)
    agi = signed(federal_agi)
    unknown = sorted(set(addbacks or {}) - set(ADDBACKS))
    if unknown:
        raise refuse('State LA It540', 'see message', f"{form} Schedule E has no add-back line {unknown[0]}.", f"{form} Schedule E has no add-back line {unknown[0]}.")
    e = {"1": abs(agi), **{k: _n(form, "Schedule E line " + k, (addbacks or {}).get(k, {}).get("amount")) for k in ADDBACKS}}
    e["3"] = agi + sum((e[k] for k in ADDBACKS), ZERO)
    exempt = _coded_rows(form + " Schedule E", 1, exempt_income, EXEMPT, unique=True)
    e["4h"] = _put({"4" + "abcdefg"[int(k) - 1]: v for k, v in exempt.items()}, e)
    if e["4h"] > max(ZERO, agi):
        raise refuse('State LA It540', 'n/a', f"{form} Schedule E: exempt income must be included in federal AGI.", f"{form} Schedule E: exempt income must be included in federal AGI.")
    e["5"] = max(ZERO, e["3"] - e["4h"])
    l = {"7": e["5"], "8": Decimal(STANDARD_DEDUCTION[filing_status])}
    l["10"] = max(ZERO, l["7"] - l["8"] - _itemized(form, l, "9", filing_status, federal_itemized, federal_medical))
    l["11"] = whole(l["10"] * Decimal("0.03"))
    claims = [{"state": r.get("state", ""), "net_tax_paid": r.get("net_tax_paid") or "0", "la_income_attributable": r.get("la_income") or "0",
               **dict.fromkeys(("tax_paid_reviewed", "withholding_excluded_reviewed", "other_state_return_filed_reviewed", "qualifying_state_reviewed",
                                "source_records_reviewed"), True)} for r in other_states or []]
    credit = louisiana_credit_for_taxes_paid_to_other_states(claims=claims, louisiana_tax_liability=str(l["11"]), total_louisiana_taxable_income=str(l["7"]))
    other = (sum((_n(form, "tax paid", c["net_tax_paid"]) for c in claims), ZERO), whole(Decimal(credit["schedule_c_line1b_candidate"])))
    result = _return(form, l, 11, filing_status, agi, child_care=child_care, schedule_c=schedule_c, schedule_f=schedule_f,
                     schedule_f_musical=schedule_f_musical, schedule_i=schedule_i, schedule_j=schedule_j, schedule_j_transferable=schedule_j_transferable,
                     donations=donations, payments=payments, amounts_due=amounts_due, use_tax_purchases=use_tax_purchases, road_usage_fee=road_usage_fee,
                     other_state=other, eic=_n(form, "federal earned income credit", federal_eic), no_federal_return=no_federal_return)
    if e["4h"] or agi < 0 or any(e[k] for k in ADDBACKS):
        result["schedule_e"] = e
    return result


def compute_it540b(*, filing_status, npr=None, addbacks=None, exempt_income=None, federal_itemized="0", federal_medical="0", no_federal_return=False,
                   child_care=None, schedule_c=None, schedule_f=None, schedule_f_musical=None, schedule_i=None, schedule_j=None,
                   schedule_j_transferable=None, donations=None, payments=None, amounts_due=None, use_tax_purchases="0", road_usage_fee="0", reviewed=False):
    require_state_package("LA")
    form = "Louisiana Form IT-540B"
    _check(form, filing_status, reviewed)
    unknown = sorted(set(npr or {}) - set(NPR)) + sorted(set(addbacks or {}) - set(ADDBACKS))
    if unknown:
        raise refuse('State LA It540', 'see message', f"{form} NPR worksheet has no entry line {unknown[0]}.", f"{form} NPR worksheet has no entry line {unknown[0]}.")
    w = {}
    for side in ("federal", "louisiana"):
        for k in NPR:
            w[f"{k}_{side}"] = signed((npr or {}).get(k, {}).get(side) or "0")
    if w["8_louisiana"]:
        raise refuse('State LA It540', '8', f"{form}: Louisiana does not tax social security, so NPR line 8 has no Louisiana amount.", f"{form}: Louisiana does not tax social security, so NPR line 8 has no Louisiana amount.")
    del w["8_louisiana"]
    for side in ("federal", "louisiana"):
        w["10_" + side] = sum((w.get(f"{k}_{side}", ZERO) for k in NPR if k != "11"), ZERO)
        w["12_" + side] = w["10_" + side] - w["11_" + side]
    for line, k in zip(("13", "14", "15", "16", "17"), ADDBACKS):
        w[line] = _n(form, "NPR line " + line, (addbacks or {}).get(k, {}).get("amount"))
    w["18"] = w["12_louisiana"] + sum((w[k] for k in ("13", "14", "15", "16", "17")), ZERO)
    exempt = _coded_rows(form + " NPR line 19", 1, exempt_income, EXEMPT_B, unique=True)
    if len(exempt) > 6:
        raise refuse('State LA It540', 'n/a', f"{form}: the NPR worksheet has six exempt income lines.", f"{form}: the NPR worksheet has six exempt income lines.")
    w["20"] = _put({"19" + "abcdef"[int(k) - 1]: v for k, v in exempt.items()}, w)
    if w["20"] > max(ZERO, w["12_louisiana"]):
        raise refuse('State LA It540', '12', f"{form}: exempt income must be included in the Louisiana column of NPR line 12.", f"{form}: exempt income must be included in the Louisiana column of NPR line 12.")
    w["21"] = max(ZERO, w["18"] - w["20"])
    l = {"7": max(ZERO, w["12_federal"]), "8": w["21"], "10": Decimal(STANDARD_DEDUCTION[filing_status])}
    ratio = Decimal(1) if l["8"] >= l["7"] else (l["8"] / l["7"]).quantize(Decimal("0.0001"), ROUND_DOWN)
    l["9"] = (ratio * 100).quantize(Decimal("0.01"))
    l["11e"] = whole(_itemized(form, l, "11", filing_status, federal_itemized, federal_medical) * ratio)
    l["12"] = max(ZERO, l["8"] - l["10"] - l["11e"])
    l["13"] = whole(l["12"] * Decimal("0.03"))
    return {**_return(form, l, 13, filing_status, w["12_federal"], child_care=child_care, schedule_c=schedule_c, schedule_f=schedule_f,
                      schedule_f_musical=schedule_f_musical, schedule_i=schedule_i, schedule_j=schedule_j, schedule_j_transferable=schedule_j_transferable,
                      donations=donations, payments=payments, amounts_due=amounts_due, use_tax_purchases=use_tax_purchases,
                      road_usage_fee=road_usage_fee, no_federal_return=no_federal_return), "npr_worksheet": w}
