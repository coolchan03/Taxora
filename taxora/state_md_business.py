"""Maryland 2025 Forms 500 (corporation income tax), 510 (pass-through entity tax for nonresident members) and 511 (pass-through entity election tax), entered by line.

Sources (pinned, data/md-2025-sources-sha256.json): Forms 500 (06/25), 510 and 511 (07/25) and the corporation instruction booklet. Printed rates: corporation 8.25%; nonresident individuals 6.50%
plus the 2.25% special tax and nonresident entities 8.25% (510); individual members 8.75% and entity members 8.25% (511). Single receipts factor rounded to six places (Schedule A); a special or
alternative factor may be typed. The pass-through instruction booklet was not found, so Forms 510 and 511 follow the lines and notes printed on the forms.
Typed, not computed: decoupling amounts (500DM), modifications by code letter, the NOL recapture, the distributable cash flow worksheet, interest and penalty (500UP).
Refused: business tax credits (Form 500CR must be filed electronically with the State), Schedule B member lists, and investment partnerships.
"""
from decimal import Decimal

from taxora._state_business import over, read, reviewed_only, rounded, share, times, total
from taxora.entry_state_tables import grid, record
from taxora.release_scope import require_state_package
from taxora.whole_dollars import ZERO, amount, signed
from .diagnostics import refuse

_b = lambda text: tuple((k.strip(), f"Line {k.strip()}: {v.strip()}") for k, v in (x.split("=") for x in text.split(";")))
INCOME = _b("1a=federal taxable income, Form 1120 line 28; 1b=special deductions; 2a=related party additions; 2b=decoupling additions; 3a=related party subtractions; 3b=dividends, foreign tax credit corporation; "
            "3c=dividends from related foreign corporations; 3d=decoupling subtractions; 5=adjusted federal NOL carryforward")
MODIFICATIONS = _b("7a=State and local income tax; 7b=other states' exempt interest and dividends; 7c=net operating loss modification recapture; 7d=domestic production activities deduction; "
                   "7e=captive REIT dividends paid; 7f=other additions; 8a=U.S. obligation income; 8b=other subtractions")
PAYMENTS = _b("15a=estimated tax and credit from last year; 15b=paid with extension; 15f=nonresident tax paid by pass-through entities; 15g=withheld on Form MW506NRS; 15h=paid with the original return (amended); "
              "17a=prior overpayment (amended); 18=interest and penalty; 20=applied to next year")
PAYMENTS_510 = _b("16a=estimated tax, Form 510/511D; 16b=paid with extension; 16c=credit from another pass-through entity; 16d=entity-level tax credit, nonresident shares; "
                  "16e=entity-level tax credit, resident shares; 16f=Form MW506NRS; 16g=paid with the original return (amended); 18a=prior overpayment (amended); 19=interest and penalty; 21=applied to next year")
PAYMENTS_511 = _b("13a=estimated tax, Form 510/511D; 13b=paid with extension; 13c=credit from another pass-through entity; 13d=Form MW506NRS; 13e=paid with the original return (amended); "
                  "15a=prior overpayment (amended); 16=interest and penalty; 18=applied to next year")
MEMBERS = _b("1a=resident individuals (number); 1b=nonresident individuals (number); 1c=nonresident entities, on Form 511 all entities (number); 1d=others (number)")
FACTORS = _b("1a=gross receipts; 1b=dividends; 1c=interest; 1d=gross rents; 1e=gross royalties; 1f=capital gain net income; 1g=other income; 2a=inventory; 2b=machinery and equipment; 2c=buildings; 2d=land; "
             "2e=other tangible assets; 2f=rent expense times eight; 3a=compensation of officers; 3b=other salaries and wages")
ENTRY_TABLES = {"income": record(*INCOME), "modifications": record(*MODIFICATIONS), "payments": record(*PAYMENTS), "payments_510": record(*PAYMENTS_510), "payments_511": record(*PAYMENTS_511),
                "members": record(*MEMBERS), "schedule_a": grid(FACTORS, ("within", "Within Maryland"), ("everywhere", "Within and without"))}
ENTRY_CAPTIONS = {"income": "Lines 1 to 5: federal income and adjustments", "modifications": "Lines 7 and 8: Maryland modifications", "payments": "Lines 15 to 20: payments", "payments_510": "Lines 16 to 21: payments",
                  "payments_511": "Lines 13 to 18: payments", "members": "Line 1: number of members", "schedule_a": "Schedule A: apportionment factor", "special_factor": "Special or alternative factor (0 to 1)",
                  "federal_income": "Line 2: income", "non_maryland_income": "Line 3a: non-Maryland income (separate accounting)", "cash_flow_limit": "Distributable cash flow limitation (blank if not used)",
                  "individual_percent": "Percent owned by the individual members", "entity_percent": "Percent owned by the entity members"}


def _schedule_a(out, entered, special):
    """The apportionment factor to six places, or None for a unistate return."""
    special = Decimal(str(special)) if str(special or "") else None
    if special is not None and (not 0 <= special <= 1 or special != rounded(special, 6)):
        raise refuse('State MD Business', 'n/a', "Maryland special factor must be 0 to 1 with six decimals.", "Maryland special factor must be 0 to 1 with six decimals.")
    if not entered:
        if special is not None:
            raise refuse('State MD Business', 'n/a', "Maryland: complete Schedule A with a special factor.", "Maryland: complete Schedule A with a special factor.")
        return None
    names = [k for k, _ in FACTORS]
    if set(entered) - set(names):
        raise refuse('State MD Business', 'n/a', "Maryland Schedule A: unknown line.", "Maryland Schedule A: unknown line.")
    a = {f"{k}_{c}": amount("Maryland", "Schedule A", str(entered.get(k, {}).get(c) or "0")) for k in names for c in ("within", "everywhere")}
    for group, letters, last in (("1", "abcdefg", "h"), ("2", "abcdef", "g"), ("3", "ab", "c")):
        for c in ("within", "everywhere"):
            a[f"{group}{last}_{c}"] = total(a, [f"{group}{x}_{c}" for x in letters])
        if a[f"{group}{last}_everywhere"]:
            a[f"{group}{last}_factor"] = share("Maryland", "Schedule A factor", a[f"{group}{last}_within"], a[f"{group}{last}_everywhere"], 6)
    if special is None and "1h_factor" not in a:
        raise refuse('State MD Business', 'n/a', "Maryland Schedule A: receipts within and without Maryland are needed.", "Maryland Schedule A: receipts within and without Maryland are needed.")
    a["4"] = a["1h_factor"] if special is None else special
    out["schedule_a"] = a
    return a["4"]


def compute_md500(*, income=None, modifications=None, schedule_a=None, special_factor="", payments=None, reviewed=False):
    require_state_package("MD")
    reviewed_only("Maryland", "Form 500", reviewed)
    out = read("Maryland", income, INCOME, ("1a",))
    out.update(read("Maryland", modifications, MODIFICATIONS))
    out.update(read("Maryland", payments, PAYMENTS))
    out["1c"] = out["1a"] - out["1b"]
    out["2c"], out["3e"] = total(out, ("2a", "2b")), total(out, ("3a", "3b", "3c", "3d"))
    out["4"] = out["1c"] + out["2c"] - out["3e"]
    out["6"] = out["4"] if out["4"] <= 0 else over(out["4"], out["5"])
    out["7g"], out["8c"] = total(out, ["7" + c for c in "abcdef"]), total(out, ("8a", "8b"))
    out["9"] = out["7g"] - out["8c"]
    out["10"] = out["13"] = out["6"] + out["9"]
    factor = _schedule_a(out, schedule_a, special_factor)
    if factor is not None and factor < 1:
        out["11"] = factor
        out["12"] = out["13"] = times(out["10"], factor)
    out["14"] = times(max(out["13"], ZERO), "0.0825")
    out["15i"] = total(out, ("15a", "15b", "15f", "15g", "15h"))
    out["16"], out["17"] = over(out["14"], out["15i"]), over(out["15i"], out["14"])
    out["19"] = over(out["14"] + out["17a"] + out["18"], out["15i"])
    _refund(out, "17", "17a", "18", "20", "21")
    out["23"] = max(-out["6"], ZERO)
    out["24"] = out["9"] if out["6"] < 0 < out["9"] else ZERO
    return out


def _refund(out, overpaid, prior, interest, applied, refund):
    left = over(out[overpaid], out[prior] + out[interest])
    if out[applied] > left:
        raise refuse('State MD Business', 'see message', f"Maryland line {applied} cannot be more than the overpayment left after earlier refunds, interest and penalty.", f"Maryland line {applied} cannot be more than the overpayment left after earlier refunds, interest and penalty.")
    out[refund] = left - out[applied]


def _entity(form, members, federal_income, non_maryland_income, schedule_a, special_factor, payments, boxes, needs_allocation):
    out = read("Maryland", members, MEMBERS)
    out["1e"] = total(out, ("1a", "1b", "1c", "1d"))
    out.update(read("Maryland", payments, boxes))
    out["2"] = out["4"] = signed(str(federal_income or "0"))
    factor = _schedule_a(out, schedule_a, special_factor)
    elsewhere = signed(str(non_maryland_income or "0"))
    if factor is not None and elsewhere:
        raise refuse('State MD Business', '3a', f"Maryland Form {form}: use line 3a (separate accounting) or line 3b (apportionment factor), not both.", f"Maryland Form {form}: use line 3a (separate accounting) or line 3b (apportionment factor), not both.")
    if needs_allocation(out) and elsewhere:
        out["3a"] = elsewhere
        out["4"] = out["2"] - elsewhere
    elif needs_allocation(out) and factor is not None and factor < 1:
        out["3b"] = factor or Decimal("0.000001")
        out["4"] = times(out["2"], out["3b"])
    return out


def _percent(label, value, members):
    value = Decimal(str(value or "0"))
    if not 0 <= value <= 100 or value != rounded(value, 4) or bool(value) != bool(members):
        raise refuse('State MD Business', '1', f"Maryland {label}: enter 0 to 100 with up to four decimals, and only with members of that kind on line 1.", f"Maryland {label}: enter 0 to 100 with up to four decimals, and only with members of that kind on line 1.")
    return value


def compute_md510(*, members=None, federal_income="0", non_maryland_income="0", schedule_a=None, special_factor="", individual_percent="0", entity_percent="0", cash_flow_limit="", payments_510=None,
                  reviewed=False):
    require_state_package("MD")
    reviewed_only("Maryland", "Form 510", reviewed)
    out = _entity("510", members, federal_income, non_maryland_income, schedule_a, special_factor, payments_510, PAYMENTS_510, lambda o: o["1b"] or o["1c"])
    people, entities = _percent("line 5", individual_percent, out["1b"]), _percent("line 10", entity_percent, out["1c"])
    if people + entities > 100:
        raise refuse('State MD Business', '5', "Maryland lines 5 and 10 cannot total more than 100%.", "Maryland lines 5 and 10 cannot total more than 100%.")
    if people < 100:                                      # the form leaves 100% blank
        out["5"] = people
    if entities < 100:
        out["10"] = entities
    out["6"], out["11"] = times(out["4"], people / 100), times(out["4"], entities / 100)
    taxed, taxed_entities = max(out["6"], ZERO), max(out["11"], ZERO)
    out["7"], out["8"], out["12"] = times(taxed, "0.065"), times(taxed, "0.0225"), times(taxed_entities, "0.0825")
    out["9"] = out["7"] + out["8"]
    out["13"] = out["15"] = out["9"] + out["12"]
    if str(cash_flow_limit or ""):
        out["14"] = amount("Maryland", "line 14", str(cash_flow_limit))
        out["15"] = min(out["13"], out["14"])
    out["16h"] = total(out, ["16" + c for c in "abcdefg"])
    out["17"], out["18"] = over(out["15"], out["16h"]), over(out["16h"], out["15"])
    out["20"] = over(out["15"] + out["18a"] + out["19"], out["16h"])
    _refund(out, "18", "18a", "19", "21", "22")
    return out


def compute_md511(*, members=None, federal_income="0", non_maryland_income="0", schedule_a=None, special_factor="", individual_percent="0", entity_percent="0", cash_flow_limit="", payments_511=None,
                  reviewed=False):
    require_state_package("MD")
    reviewed_only("Maryland", "Form 511", reviewed)
    out = _entity("511", members, federal_income, non_maryland_income, schedule_a, special_factor, payments_511, PAYMENTS_511, lambda o: True)
    out["5a"], out["5b"] = _percent("line 5a", individual_percent, out["1a"] + out["1b"]), _percent("line 5b", entity_percent, out["1c"])
    out["5c"] = out["5a"] + out["5b"]
    if out["5c"] > 100:
        raise refuse('State MD Business', '5c', "Maryland line 5c cannot be more than 100%.", "Maryland line 5c cannot be more than 100%.")
    out["6"], out["8"] = times(out["4"], out["5a"] / 100), times(out["4"], out["5b"] / 100)
    out["7"], out["9"] = times(max(out["6"], ZERO), "0.0875"), times(max(out["8"], ZERO), "0.0825")
    out["10"] = out["12"] = out["7"] + out["9"]
    if str(cash_flow_limit or ""):
        out["11"] = amount("Maryland", "line 11", str(cash_flow_limit))
        out["12"] = min(out["10"], out["11"])
    out["13f"] = total(out, ["13" + c for c in "abcde"])
    out["14"], out["15"] = over(out["12"], out["13f"]), over(out["13f"], out["12"])
    out["17"] = over(out["12"] + out["15a"] + out["16"], out["13f"])
    _refund(out, "15", "15a", "16", "18", "19")
    return out
