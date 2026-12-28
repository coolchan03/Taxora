"""Idaho 2025 Forms 41 (corporation), 41S (S corporation) and 65 (partnership) with Form 42 (apportionment and combined reporting adjustments) and Form 44 (business credits), entered by line.

Sources (pinned, data/id-2025-sources-sha256.json): EFO00025, EFO00028, EFO00035 and EFO00029 with the instructions bound into them, and EFO00006. Printed there: tax 5.3%, at least $20 for each corporation; permanent
building fund tax $10 for each corporation, nonresident composite owner or nonresident member of an affected business entity (ABE); 1% of Idaho gross sales instead when Idaho sales are the only activity and do not
exceed $100,000; percentages with four decimals; the sales factor alone, or the average of the factors that apply when three-factor apportionment may be used; the foreign dividend exclusion 80% or 85% (water's edge).
Form 41 lines 39 and 40: the smallest of half the donation, 10% of the tax and $5,000 (line 40: $500 and the tax left after line 39 and the investment credit), then the ABE credit added under the same 10% and dollar limits.
Typed, not computed: the credits on Form 44, the credits of a composite or ABE return (the limits follow each owner), exempt members' shares, Form PTE-12 income, interest, penalties and fuel refunds.
"""
from decimal import Decimal

from taxora._state_business import one_of, over, read, reviewed_only, share, times, total
from taxora.entry_state_tables import grid, record
from taxora.release_scope import require_state_package
from taxora.state_id_schedules import CAPTIONS, ENTRY_COMMON, form_44 as _form_44
from taxora.whole_dollars import ZERO, amount, count
from .diagnostics import refuse

_ST = "Idaho"
S = lambda a, z: [str(i) for i in range(a, z + 1)]
_b = lambda text: tuple((k.strip(), f"Line {k.strip()}: {v.strip()}") for k, v in (x.split("=") for x in text.split(";")))
LINES_41 = _b("11=federal taxable income; 12=interest and dividends not taxed federally; 13=state and local income taxes; 14=net operating loss deducted; 15=dividends-received deduction; 16=bonus depreciation, addition; "
              "17=other additions; 19=foreign dividend gross-up; 20=Idaho municipal interest; 21=U.S. obligation interest; 22=expenses related to lines 20 and 21; 24=technological equipment donation; "
              "25=allocated income; 26=expenses related to line 25; 28=bonus depreciation, subtraction; 29=other subtractions; 35=income allocated to Idaho; 36a=net operating loss carryover; "
              "36b=net operating loss carryback; 46=fuels use tax; 47=sales or use tax; 48=recapture of the qualified investment exemption; 50=underpayment interest; 51=donation; 53=estimated payments; "
              "54=tax paid by an ABE; 55a=special fuels tax refund; 55b=gasoline tax refund; 56a=tax reimbursement incentive credit; 56b=claim of right credit; 59a=penalty; 59b=interest; 63b=apply to 2026; "
              "65=amended: earlier refunds; 66=amended: tax paid earlier")
_NEG_41 = ("11", "17", "29", "35")
_P1 = "ordinary income; net rental real estate income; other net rental income; portfolio income; other items; interest and dividends not taxed federally; state and local income taxes; bonus depreciation, addition; " \
      "other additions; Idaho municipal interest; U.S. obligation interest; expenses related to that interest; technological equipment donation; allocated income; expenses related to allocated income; " \
      "bonus depreciation, subtraction; other subtractions; income allocated to Idaho; ABE net operating loss carryover; composite return income, Form PTE-12; credit, educational entities; " \
      "credit, youth and rehabilitation facilities; business credits, when Form 44 is not entered here; recapture of credits, when Form 44 is not entered here; fuels use tax; sales or use tax; " \
      "recapture of the qualified investment exemption; underpayment interest; donation; estimated payments; tax paid by an ABE; special fuels tax refund; gasoline tax refund; tax reimbursement incentive credit; " \
      "penalty; interest; prior-year credit, when Form 44 is not entered here; apply to 2026; amended: earlier refunds; amended: tax paid earlier"
_N_41S = [*S(13, 17), *S(19, 22), *S(24, 26), *S(28, 30), "32", "33", "39", "40", "42", "45", "46", "47", *S(52, 55), "57", "58", "60", "61", "62a", "62b", "63", "66a", "66b", "67", "70b", "72", "73"]


def _to_65(line):
    """The Form 65 number of a Form 41S line (Form 65 has no minimum tax and no underpayment interest line)."""
    n, tail = int("".join(c for c in line if c.isdigit())), "".join(c for c in line if not c.isdigit())
    return f"{n - (2 if n <= 49 else 3 if n <= 56 else 4)}{tail}"


LINES_41S = tuple((n, f"Line {n}: {v.strip()}") for n, v in zip(_N_41S, _P1.split(";"), strict=True))
LINES_65 = tuple((_to_65(n), f"Line {_to_65(n)}: {v.strip()}") for n, v in zip(_N_41S, _P1.split(";"), strict=True) if n != "57")
_NEG_41S = ("13", "14", "15", "16", "17", "22", "33", "39")
FACTOR_42 = _b("1=beginning inventories; 2=beginning real and tangible property; 3=ending inventories; 4=ending real and tangible property; 7=rented property, 8 times the rents; 10=gross sales less returns (total only); "
               "11=sales to Idaho purchasers (Idaho only); 12=Idaho throwback sales (Idaho only); 13=sales of services; 14=other business receipts; 18=wages and salaries")
COMBINED_42 = _b("1=unitary foreign subsidiaries (worldwide only); 2=unitary subsidiaries not on the federal return; 3=foreign corporations taxed federally (water's edge only); 4=intercompany transactions eliminated; "
                 "5=other additions; 7=nonunitary subsidiaries on the federal return; 8a=foreign dividends (water's edge only); 9=intercompany dividends; 10=intercompany transactions included; 11=other subtractions")
_BUSINESS = ("form_44", "recapture_44", "prior_credit_44")
ENTRY_TABLES = {"lines_41": record(*LINES_41), "lines_41s": record(*LINES_41S), "lines_65": record(*LINES_65), "factors_42": grid(FACTOR_42, ("total", "Total"), ("idaho", "Idaho")),
                "combined_42": record(*COMBINED_42), **{k: ENTRY_COMMON[k] for k in _BUSINESS}}
ENTRY_CHOICES = {"return_type": (("regular", "Regular"), ("composite", "Composite"), ("abe", "Affected business entity (ABE)")),
                 "filing_method": (("", "Not a multinational group"), ("waters_edge", "Water's edge"), ("worldwide", "Worldwide"))}
ENTRY_CAPTIONS = {"lines_41": "Form 41 lines", "lines_41s": "Form 41S lines", "lines_65": "Form 65 lines", "factors_42": "Form 42 Part I: apportionment", "combined_42": "Form 42 Part II: combined reporting",
                  **{k: CAPTIONS[k] for k in _BUSINESS}, "return_type": "Return type", "filing_method": "Form 42 Part II filing method", "three_factor": "Uses three-factor apportionment",
                  "spreadsheets_filed": "Water's-edge spreadsheets filed (85% dividend exclusion)", "corporations": "Corporations that owe the $10 building fund tax",
                  "minimum_tax_corporations": "Corporations that owe the $20 minimum tax", "idaho_gross_sales": "1% election: Idaho gross sales", "education_donations": "Donations to Idaho educational entities",
                  "education_abe": "Educational entity credit from an ABE", "youth_donations": "Donations to youth and rehabilitation facilities", "youth_abe": "Youth facility credit from an ABE",
                  "nonresident_members": "Nonresident owners in the composite or ABE return", "exempt_income": "ABE: exempt members' share of income", "exempt_credits": "ABE: exempt members' share of credits",
                  "exempt_recapture": "ABE: exempt members' share of recapture", "owes_minimum_tax": "Owes the $20 minimum tax", "inactive": "Inactive or nameholder corporation",
                  "passive_income": "Idaho excess net passive income", "taxable_income": "Idaho taxable income (passive income tax)", "built_in_gain": "Idaho net recognized built-in gain",
                  "c_corporation_credits": "Credits from years as a C corporation"}
_ONLY = {"10": "total", "11": "idaho", "12": "idaho"}


def _factor(entered, three):
    entered = entered or {}
    if set(entered) - {k for k, _ in FACTOR_42} or any(set(v) - {"total", "idaho"} for v in entered.values()):
        raise refuse('State ID Business', 'n/a', "Idaho Form 42: unknown line or column.", "Idaho Form 42: unknown line or column.")
    a = {}
    for k, _ in FACTOR_42:
        for c in ("total", "idaho"):
            v = amount(_ST, f"Form 42 line {k}", str(entered.get(k, {}).get(c) or "0"))
            if _ONLY.get(k, c) == c:
                a[f"{k}_{c}"] = v
            elif v:
                raise refuse('State ID Business', 'see message', f"Idaho Form 42 line {k} has no {c} column.", f"Idaho Form 42 line {k} has no {c} column.")
    for c in ("total", "idaho"):
        a[f"5_{c}"] = total(a, [f"{n}_{c}" for n in S(1, 4)])
        a[f"6_{c}"] = times(a[f"5_{c}"], "0.5")
        a[f"8_{c}"] = a[f"6_{c}"] + a[f"7_{c}"]
        a[f"15_{c}"] = total(a, [f"{n}_{c}" for n in S(10, 14)])
    used = []
    for line, base in (("9", "8"), ("16", "15"), ("19", "18")):
        if a[f"{base}_total"] or a[f"{base}_idaho"]:
            a[line] = share(_ST, f"Form 42 line {line}", a[f"{base}_idaho"], a[f"{base}_total"], 6) * 100
            used.append(a[line])
    if not three and "16" not in a:
        raise refuse('State ID Business', 'n/a', "Idaho Form 42: enter the sales; the sales factor is the default method.", "Idaho Form 42: enter the sales; the sales factor is the default method.")
    a["20"] = sum(used, ZERO) if three else a["16"]
    a["21"] = (a["20"] / len(used)).quantize(Decimal("0.0001")) if three else a["20"]
    return a


def _combined(entered, method, spreadsheets):
    one_of(_ST, "filing method", method, ("", "waters_edge", "worldwide"))
    if not any(str(v or "0") != "0" for v in (entered or {}).values()):
        return {}
    if not method:
        raise refuse('State ID Business', 'n/a', "Idaho Form 42 Part II: choose water's edge or worldwide.", "Idaho Form 42 Part II: choose water's edge or worldwide.")
    c = read(_ST, entered, COMBINED_42, ("1", "2", "3", "4", "5", "7", "10", "11"))
    for line in ("1",) if method == "waters_edge" else ("3", "8a"):
        if c.pop(line):
            raise refuse('State ID Business', 'see message', f"Idaho Form 42 Part II line {line} does not apply to this filing method.", f"Idaho Form 42 Part II line {line} does not apply to this filing method.")
    if method == "waters_edge":
        c["8b"] = Decimal(85 if spreadsheets else 80)
        c["8c"] = times(c["8a"], c["8b"] / 100)
    c["6"], c["12"] = total(c, S(1, 5)), total(c, ("7", "8c", "9", "10", "11"))
    side = "e" if method == "waters_edge" else "w"
    return {f"p{k}" + ("" if k in ("8a", "8b", "8c") else f"_{side}"): v for k, v in c.items()}


def _business(out, credits, recapture, prior):
    if not (credits or recapture or prior):
        return {}
    out["form_44"] = _form_44(credits, recapture, prior)
    return out["form_44"]


def _use(out, line, value, label):
    if out.get(line) and value:
        raise refuse('State ID Business', 'see message', f"Idaho line {line}: enter {label} or the amount, not both.", f"Idaho line {line}: enter {label} or the amount, not both.")
    out[line] = out.get(line, ZERO) + value


def _factor_line(out, line, factors, three):
    if factors:
        out["form_42"] = {**out.get("form_42", {}), **_factor(factors, three)}
    elif three:
        raise refuse('State ID Business', 'n/a', "Idaho: three-factor apportionment needs Form 42.", "Idaho: three-factor apportionment needs Form 42.")
    out[line] = out["form_42"]["21"] if factors else Decimal(100)


def _settle(out, n):
    """Tax due to the amended return; n(offset) names the line `offset` lines after the tax due line."""
    owed, paid = out[n(-6)], out[n(-1)]
    out[n(0)] = over(owed, paid)
    out[n(1)] = out[n(1) + "a"] + out[n(1) + "b"]
    out[n(3)] = over(out[n(0)] + out[n(1)], out[n(2)])
    out[n(4)] = over(paid, owed)
    if out[n(5) + "b"] > out[n(4)]:
        raise refuse('State ID Business', 'see message', f"Idaho line {n(5)}: the amount applied to 2026 cannot be more than the overpayment.", f"Idaho line {n(5)}: the amount applied to 2026 cannot be more than the overpayment.")
    out[n(5) + "a"] = out[n(4)] - out[n(5) + "b"]
    if out[n(7)] or out[n(8)]:
        out[n(6)] = out[n(3)] or -out[n(4)]
        out[n(9)] = out[n(6)] + out[n(7)] - out[n(8)]


def compute_id41(*, lines_41=None, factors_42=None, three_factor=False, combined_42=None, filing_method="", spreadsheets_filed=False, corporations=1, minimum_tax_corporations=1, idaho_gross_sales="0",
                 education_donations="0", education_abe="0", youth_donations="0", youth_abe="0", form_44=None, recapture_44=None, prior_credit_44=None, reviewed=False):
    require_state_package("ID")
    reviewed_only(_ST, "Form 41", reviewed)
    out = read(_ST, lines_41, LINES_41, _NEG_41)
    owing, least = count(_ST, "corporations", corporations, 9999), 20 * count(_ST, "minimum tax corporations", minimum_tax_corporations, 9999)
    two = _combined(combined_42, filing_method, spreadsheets_filed)
    if two:
        out["form_42"], side = two, "e" if filing_method == "waters_edge" else "w"
        _use(out, "17", two[f"p6_{side}"], "Form 42 Part II")
        _use(out, "29", two[f"p12_{side}"], "Form 42 Part II")
    out["18"] = total(out, S(11, 17))
    out["23"], out["27"] = out["20"] + out["21"] - out["22"], out["25"] - out["26"]
    out["30"] = total(out, ("19", "23", "24", "27", "28", "29"))
    out["31"] = out["32"] = out["18"] - out["30"]
    out["36"] = out["36a"] + out["36b"]
    sales = amount(_ST, "Idaho gross sales", str(idaho_gross_sales or "0"))
    if sales:
        if sales > 100000 or factors_42 or out["35"] or out["36"]:
            raise refuse('State ID Business', 'n/a', "Idaho 1% election: Idaho gross sales cannot exceed $100,000, and no apportionment factor, allocated income or loss is entered with it.", "Idaho 1% election: Idaho gross sales cannot exceed $100,000, and no apportionment factor, allocated income or loss is entered with it.")
        out["38"] = max(times(sales, "0.01"), Decimal(least))
    else:
        _factor_line(out, "33", factors_42, three_factor)
        out["34"] = times(out["32"], out["33"] / 100)
        out["37"] = out["34"] + out["35"] - out["36"]
        if out["36"] and out["36"] > max(out["34"] + out["35"], ZERO):
            raise refuse('State ID Business', '36', "Idaho line 36: enter only the loss used this year; it cannot be more than the Idaho income.", "Idaho line 36: enter only the loss used this year; it cannot be more than the Idaho income.")
        out["38"] = max(times(max(out["37"], ZERO), "0.053"), Decimal(least))
    business = _business(out, form_44, recapture_44, prior_credit_44)
    money = lambda label, v: amount(_ST, label, str(v or "0"))
    tenth, cap = times(out["38"], "0.1"), lambda gift, abe, most, room: min(min(times(gift, "0.5"), room) + abe, most)
    most = min(tenth, Decimal(5000))
    out["39"] = cap(money("educational donations", education_donations), money("educational credit from an ABE", education_abe), most, most)
    most = min(tenth, Decimal(500))
    out["40"] = cap(money("youth facility donations", youth_donations), money("youth facility credit from an ABE", youth_abe), most, max(ZERO, min(most, out["38"] - out["39"] - business.get("1", ZERO))))
    out["41"] = business.get("10", ZERO)
    out["42"] = total(out, ("39", "40", "41"))
    out["43"] = over(out["38"], out["42"])
    out["44"], out["45"], out["60"] = Decimal(10 * owing), business.get("r6", ZERO), business.get("p5", ZERO)
    out["49"] = total(out, S(43, 48))
    out["52"] = total(out, ("49", "50", "51"))
    out["55"], out["56"] = out["55a"] + out["55b"], out["56a"] + out["56b"]
    out["57"] = total(out, S(53, 56))
    _settle(out, lambda i: str(58 + i))
    return out


def _entity(label, x, kind, factors, three, members, exempt, tables, federal=ZERO, owes_least=False, inactive=False):
    """Forms 41S and 65 in Form 41S line numbers."""
    one_of(_ST, "return type", kind, ("regular", "composite", "abe"))
    members = count(_ST, "nonresident owners", members, 99999)
    out, (gone_income, gone_credit, gone_recapture) = dict(x), [amount(_ST, "exempt members' share", str(v or "0")) for v in exempt]
    out["18"] = total(out, S(13, 17))
    out["23"] = total(out, S(18, 22))
    out["27"], out["31"] = out["24"] + out["25"] - out["26"], out["29"] - out["30"]
    out["34"] = total(out, ("27", "28", "31", "32", "33"))
    out["35"] = out["36"] = out["23"] - out["34"]
    _factor_line(out, "37", factors, three)
    out["38"] = times(out["36"], out["37"] / 100)
    if kind != "abe" and (out["40"] or gone_income or gone_credit or gone_recapture):
        raise refuse('State ID Business', 'n/a', f"Idaho {label}: a loss carryover and exempt members' shares belong to an ABE return only.", f"Idaho {label}: a loss carryover and exempt members' shares belong to an ABE return only.")
    if kind != "composite" and out["42"]:
        raise refuse('State ID Business', 'n/a', f"Idaho {label}: Form PTE-12 income belongs to a composite return only.", f"Idaho {label}: Form PTE-12 income belongs to a composite return only.")
    if kind == "regular" and members:
        raise refuse('State ID Business', 'n/a', f"Idaho {label}: nonresident owners are counted on a composite or ABE return only.", f"Idaho {label}: nonresident owners are counted on a composite or ABE return only.")
    if kind == "composite" and not members:
        raise refuse('State ID Business', 'n/a', f"Idaho {label}: a composite return needs its nonresident owners.", f"Idaho {label}: a composite return needs its nonresident owners.")
    if kind == "abe":
        if out["40"] > max(out["38"] + out["39"], ZERO):
            raise refuse('State ID Business', 'n/a', f"Idaho {label}: enter only the loss used this year; it cannot be more than the Idaho income.", f"Idaho {label}: enter only the loss used this year; it cannot be more than the Idaho income.")
        out["43"] = out["38"] + out["39"] - out["40"] - gone_income
    out["44"] = times(max(out["43"] if kind == "abe" else out["42"], ZERO), "0.053")
    business = _business(out, *tables)
    if business:
        if kind == "composite" and (business["10"] or business["r6"]):
            raise refuse('State ID Business', 'n/a', f"Idaho {label}: on a composite return type the owners' shares of Form 44, not the form itself.", f"Idaho {label}: on a composite return type the owners' shares of Form 44, not the form itself.")
        for line, key in (("47", "10"), ("52", "r6"), ("67", "p5")):
            _use(out, line, business[key], "Form 44")
    if kind == "regular" and any(out[k] for k in ("45", "46", "47", "52")):
        raise refuse('State ID Business', 'n/a', f"Idaho {label}: on a regular return the credits pass through to the owners.", f"Idaho {label}: on a regular return the credits pass through to the owners.")
    if gone_credit > total(out, ("45", "46", "47")) or gone_recapture > out["52"]:
        raise refuse('State ID Business', 'n/a', f"Idaho {label}: exempt members' shares cannot be more than the credits or the recapture.", f"Idaho {label}: exempt members' shares cannot be more than the credits or the recapture.")
    out["48"] = total(out, ("45", "46", "47")) - gone_credit
    out["49"] = over(out["44"], out["48"])
    out["50"] = federal if federal > 0 else Decimal(20 if owes_least else 0)
    out["51"] = Decimal(10 * (members if kind != "regular" else 1 if federal > 0 or inactive else 0))
    out["56"] = total(out, S(49, 55)) - gone_recapture
    out["59"] = total(out, ("56", "57", "58"))
    out["62"] = out["62a"] + out["62b"]
    out["64"] = total(out, S(60, 63))
    _settle(out, lambda i: str(65 + i))
    return out


def compute_id41s(*, return_type="regular", lines_41s=None, factors_42=None, three_factor=False, nonresident_members=0, exempt_income="0", exempt_credits="0", exempt_recapture="0", owes_minimum_tax=True, inactive=False,
                  passive_income="0", taxable_income="0", built_in_gain="0", c_corporation_credits="0", form_44=None, recapture_44=None, prior_credit_44=None, reviewed=False):
    require_state_package("ID")
    reviewed_only(_ST, "Form 41S", reviewed)
    passive, income, gain, credit = (amount(_ST, n, str(v or "0")) for n, v in (("passive income", passive_income), ("taxable income", taxable_income), ("built-in gain", built_in_gain), ("C corporation credits", c_corporation_credits)))
    tax = times(min(passive, income), "0.053") + times(gain, "0.053")
    if credit > (max(tax, Decimal(20)) if tax else ZERO):
        raise refuse('State ID Business', '50', "Idaho Form 41S line 50: C corporation credits cannot be more than the tax on passive income and built-in gains.", "Idaho Form 41S line 50: C corporation credits cannot be more than the tax on passive income and built-in gains.")
    x = read(_ST, lines_41s, LINES_41S, _NEG_41S)
    out = _entity("Form 41S", x, return_type, factors_42, three_factor, nonresident_members, (exempt_income, exempt_credits, exempt_recapture), (form_44, recapture_44, prior_credit_44),
                  max(tax, Decimal(20)) if tax else ZERO, owes_minimum_tax, inactive)
    if credit:
        for line in ("50", "56", "59"):
            out[line] -= credit
        _settle(out, lambda i: str(65 + i))
    return out


def compute_id65(*, return_type="regular", lines_65=None, factors_42=None, three_factor=False, nonresident_members=0, exempt_income="0", exempt_credits="0", exempt_recapture="0",
                 form_44=None, recapture_44=None, prior_credit_44=None, reviewed=False):
    require_state_package("ID")
    reviewed_only(_ST, "Form 65", reviewed)
    x = read(_ST, lines_65, LINES_65, [_to_65(k) for k in _NEG_41S])
    x = {n: x.get(_to_65(n), ZERO) if n != "57" else ZERO for n in _N_41S}
    out = _entity("Form 65", x, return_type, factors_42, three_factor, nonresident_members, (exempt_income, exempt_credits, exempt_recapture), (form_44, recapture_44, prior_credit_44))
    return {(k if isinstance(v, dict) else _to_65(k)): v for k, v in out.items() if k not in ("50", "57")}
