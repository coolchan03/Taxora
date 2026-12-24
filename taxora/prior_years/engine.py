"""Form 1040 core for tax years 2010-2023: Form 1040, Schedules 1-3, B, C, SE and the tax.

2010-2017 have no numbered schedules (their lines are all on Form 1040) and still have the personal
exemption: `form1040(2017, ..., exemptions=N)` figures line 42 with the Deduction for Exemptions Worksheet. A 2010-2017
itemized deduction is Schedule A line 29 after the overall limitation, entered by the caller.

All year values and line layouts live in taxora/prior_years/yYYYY.py, each transcribed from
that year's own IRS PDFs (pinned in data/irs-2018-2023-pdf-sha256.json). Nothing here
carries a value from one year to another. Money is Decimal, rounded half up to cents.

Scope: calculation only (no print maps, no screens). Amounts from forms that are not built
for these years (credits, AMT, NIIT, QBI, EIC, ...) are entered by the caller as reviewed
line amounts. The result is never a complete return.
"""
from __future__ import annotations

import importlib
from decimal import Decimal, InvalidOperation, ROUND_CEILING, ROUND_HALF_UP

from . import y2023, y2022, y2021, y2020, y2019, y2018, y2017, y2016, y2015, y2014, y2013, y2012, y2011, y2010

D = Decimal
ZERO = D("0.00")
YEAR_DATA = {2023: y2023.DATA, 2022: y2022.DATA, 2021: y2021.DATA, 2020: y2020.DATA, 2019: y2019.DATA, 2018: y2018.DATA,
             2017: y2017.DATA, 2016: y2016.DATA, 2015: y2015.DATA, 2014: y2014.DATA,
             2013: y2013.DATA, 2012: y2012.DATA, 2011: y2011.DATA,
             2010: y2010.DATA}
YEARS = tuple(sorted(YEAR_DATA))
STATUSES = ("single", "mfj", "mfs", "hoh", "qss")


class PriorYearError(ValueError):
    pass


def data_for(year):
    if type(year) is not int or year not in YEAR_DATA:
        raise PriorYearError(f"Tax year {year!r} is not built here; built years: {', '.join(map(str, YEARS))}.")
    return YEAR_DATA[year]


def money(value, *, signed=False, what="amount"):
    if isinstance(value, (bool, float)) or value is None:
        raise PriorYearError(f"{what}: give an exact amount as text, int or Decimal.")
    try:
        amount = D(str(value).replace(",", ""))
    except InvalidOperation:
        raise PriorYearError(f"{what}: {value!r} is not an amount.") from None
    if not amount.is_finite():
        raise PriorYearError(f"{what}: {value!r} is not an amount.")
    if amount < 0 and not signed:
        raise PriorYearError(f"{what}: enter a positive amount.")
    return cents(amount)


def cents(amount):
    return amount.quantize(D("0.01"), ROUND_HALF_UP)


def _status(status):
    if status not in STATUSES:
        raise PriorYearError(f"Filing status must be one of {', '.join(STATUSES)}.")
    return status


def _form(spec, entered, label):
    """Run one form's line totals. `spec` = {"entry": set, "signed": set, "totals": ((line, terms), ...)}."""
    lines = {}
    for line, value in (entered or {}).items():
        if line not in spec["entry"]:
            raise PriorYearError(f"{label} line {line} is not an entry line on this year's form "
                                 "(totals are computed; reserved lines take no amount).")
        lines[line] = money(value, signed=line in spec["signed"], what=f"{label} line {line}")
    for line, terms in spec["totals"]:
        total = ZERO
        for term in terms.split():
            sign = -1 if term.startswith("-") else 1
            total += sign * lines.get(term.lstrip("-"), ZERO)
        lines[line] = total
    return lines


def schedule(year, number, entered):
    """Schedule 1, 2, 3 (and 4, 5 for 2018) totals."""
    forms = data_for(year)["schedules"]
    if number not in forms:
        raise PriorYearError(f"{year} has no Schedule {number}.")
    return _form(forms[number], entered, f"{year} Schedule {number}")


def standard_deduction(year, status, *, boxes=0, dependent=False, earned_income="0",
                       spouse_itemizes_or_dual_status=False):
    """Standard Deduction chart and Worksheet for Dependents. `boxes` counts born-before/blind boxes."""
    rules = data_for(year)["deduction"]
    status = _status(status)
    limit = 4 if status in ("mfj", "mfs") else 2
    if type(boxes) is not int or not 0 <= boxes <= limit:
        raise PriorYearError(f"Age/blindness boxes must be 0 to {limit} for {status}.")
    if spouse_itemizes_or_dual_status:
        return ZERO
    basic = rules["basic"][status]
    if dependent:
        earned = money(earned_income, what="earned income")
        floor = earned + rules["earned_add"] if earned > rules["earned_over"] else rules["floor"]
        basic = min(cents(floor), basic)
    return cents(basic + boxes * rules["additional"][status])


def tax(year, status, taxable_income):
    """Tax Table below $100,000, Tax Computation Worksheet at $100,000 or more."""
    data = data_for(year)
    status = _status(status)
    income = money(taxable_income, what="taxable income")
    if income < 100000:
        table = importlib.import_module(f"taxora.prior_years.table_{year}").TABLE
        column = {"single": 2, "mfj": 3, "qss": 3, "mfs": 4, "hoh": 5}[status]
        for row in table:
            if row[0] <= income < row[1]:
                return cents(D(row[column]))
    for over, rate, subtract in reversed(data["computation"]["mfj" if status == "qss" else status]):
        if income > over or (income == 100000 and over == 100000):
            return cents(income * D(rate) / 100 - D(subtract))
    raise PriorYearError("Taxable income is outside the worksheet.")


def exemption_deduction(year, status, line38, count):
    """Deduction for Exemptions Worksheet (2013-2017 i1040gi, line 42); 2010-2012 have no phase-out."""
    ex = data_for(year).get("exemptions")
    if ex is None:
        raise PriorYearError(f"{year} has no personal exemption.")
    status = _status(status)
    line2 = ex["amount"] * count
    line3 = money(line38, signed=True, what="Form 1040 line 38")
    if ex["threshold"] is None or line3 <= ex["threshold"][status]:      # 2010-2012: no phase-out
        return cents(line2)
    line5 = line3 - ex["threshold"][status]
    if line5 > ex["range"][status]:
        return ZERO
    line6 = (line5 / ex["step"][status]).to_integral_value(rounding=ROUND_CEILING)
    line8 = cents(line2 * line6 * D("0.02"))
    return cents(line2 - line8)


def qualified_dividends_tax(year, status, taxable_income, qualified_dividends, net_capital_gain):
    """Qualified Dividends and Capital Gain Tax Worksheet."""
    data = data_for(year)
    status = _status(status)
    income = money(taxable_income, what="taxable income")
    preferred = money(qualified_dividends, what="qualified dividends") + money(net_capital_gain, what="capital gain")
    ordinary = max(ZERO, income - preferred)
    zero = max(ZERO, min(income, data["zero_top"][status]) - min(ordinary, data["zero_top"][status]))
    preferential = min(income, preferred)
    rest = preferential - zero
    if data["fifteen_top"] is None:      # 2010-2012: no 20% rate, so everything above the 0% amount is at 15%
        fifteen = rest
    else:
        fifteen = min(rest, max(ZERO, min(income, data["fifteen_top"][status]) - ordinary - zero))
    twenty = preferential - zero - fifteen
    figured = cents(fifteen * D("0.15")) + cents(twenty * D("0.20")) + tax(year, status, ordinary)
    return min(figured, tax(year, status, income))


def schedule_b(year, interest, dividends, *, excludable_savings_bond="0", foreign_account=None,
               foreign_trust=None):
    """Schedule B. `interest` and `dividends` are (payer, amount) pairs."""
    data_for(year)

    def rows(items):
        out = []
        for payer, amount in items:
            if not str(payer).strip():
                raise PriorYearError("Schedule B: every amount needs a payer name.")
            out.append((str(payer).strip(), money(amount, signed=True, what="Schedule B amount")))
        return out

    line1, line5 = rows(interest), rows(dividends)
    line2 = sum((a for _, a in line1), ZERO)
    line3 = money(excludable_savings_bond, what="Schedule B line 3")
    line4 = line2 - line3
    line6 = sum((a for _, a in line5), ZERO)
    if line4 < 0 or line6 < 0:
        raise PriorYearError("Schedule B totals cannot be negative.")
    part3 = line4 > 1500 or line6 > 1500 or bool(foreign_account) or bool(foreign_trust)
    if part3 and (type(foreign_account) is not bool or type(foreign_trust) is not bool):
        raise PriorYearError("Schedule B Part III: answer both the foreign account and foreign trust questions.")
    return {"tax_year": year, "1": line1, "2": line2, "3": line3, "4": line4, "5": line5, "6": line6,
            "7a": foreign_account, "8": foreign_trust, "part3_required": part3,
            "required": line4 > 1500 or line6 > 1500 or bool(line3) or bool(foreign_account) or bool(foreign_trust)}


_C_EXPENSES = ("8", "9", "10", "11", "12", "13", "14", "15", "16a", "16b", "17", "18", "19", "20a", "20b",
               "21", "22", "23", "24a", "24b", "25", "26")


def schedule_c(year, amounts, *, other_expenses=(), materially_participated=True, all_at_risk=None):
    """Schedule C. `amounts` uses the form's line numbers; line 24b is the deductible meals amount."""
    data = data_for(year)
    receipts = data.get("schedule_c_receipts")      # 2011: lines 1a-1c add up to line 1d in place of line 1
    first = set(receipts[:-1]) if receipts else {"1"}
    entry = {*first, "2", "6", "30", "35", "36", "37", "38", "39", "41", *_C_EXPENSES, *data["schedule_c_extra"]}
    unknown = set(amounts) - entry
    if unknown:
        raise PriorYearError(f"{year} Schedule C lines not enterable: {', '.join(sorted(unknown))}.")
    line = {k: money(amounts.get(k, 0), what=f"Schedule C line {k}") for k in entry}
    line["48"] = sum((money(a, what="Schedule C Part V") for _, a in other_expenses), ZERO)
    other = data.get("schedule_c_other_line", "27a")      # 2010: line 27 (no line 27b yet)
    line[other] = line["48"]
    line["40"] = sum(line[k] for k in ("35", "36", "37", "38", "39"))
    line["42"] = line["40"] - line["41"]
    if line["42"] < 0:
        raise PriorYearError("Schedule C line 41 is larger than line 40.")
    if receipts:
        line[receipts[-1]] = sum(line[k] for k in receipts[:-1])
    line["3"] = line[receipts[-1] if receipts else "1"] - line["2"]
    line["4"] = line["42"]
    line["5"] = line["3"] - line["4"]
    line["7"] = line["5"] + line["6"]
    line["28"] = sum(line[k] for k in (*_C_EXPENSES, other, *data["schedule_c_extra"]))
    line["29"] = line["7"] - line["28"]
    line["31"] = line["29"] - line["30"]
    if line["30"] and line["30"] > max(ZERO, line["29"]):
        raise PriorYearError("Schedule C line 30 cannot exceed the tentative profit on line 29.")
    if line["31"] < 0:
        if materially_participated is not True:
            raise PriorYearError("A loss without material participation needs Form 8582, not built for this year.")
        if all_at_risk is not True:
            raise PriorYearError("A loss needs line 32a (all investment at risk); line 32b needs Form 6198, "
                                 "not built for this year.")
    line["tax_year"] = year
    return line


def schedule_se(year, *, line_1a="0", line_1b="0", line_2="0", line_5a="0", line_8a="0", line_8b="0",
                line_8c="0", optional_method=False, gross_farm_income="0", gross_nonfarm_income="0",
                nonfarm_prior_years_400=False, nonfarm_years_used_before=0):
    """Schedule SE long form (2018/2019 Section B; the short form gives the same tax)."""
    se = data_for(year)["se"]
    a1 = money(line_1a, signed=True, what="SE line 1a")
    b1 = money(line_1b, what="SE line 1b")
    a2 = money(line_2, signed=True, what="SE line 2")
    church = money(line_5a, what="SE line 5a")
    gross_farm = money(gross_farm_income, signed=True, what="gross farm income")
    gross_nonfarm = money(gross_nonfarm_income, signed=True, what="gross nonfarm income")
    if optional_method not in (False, "farm", "nonfarm", "both"):
        raise PriorYearError('SE optional method must be False, "farm", "nonfarm" or "both".')
    two_thirds = lambda gross: max(ZERO, cents(gross * 2 / 3))
    farm_used = optional_method in ("farm", "both")
    nonfarm_used = optional_method in ("nonfarm", "both")
    line = {"1a": a1, "1b": b1, "2": a2, "15": ZERO, "17": ZERO}
    if farm_used:
        if not (gross_farm <= se["farm_gross_limit"] or a1 < se["profit_limit"]):
            raise PriorYearError("The farm optional method is not allowed for these farm amounts.")
        line["15"] = min(two_thirds(gross_farm), se["optional_max"])
    if nonfarm_used:
        if not (a2 < se["profit_limit"] and a2 < cents(gross_nonfarm * D("0.72189"))
                and nonfarm_prior_years_400 is True and nonfarm_years_used_before < 5):
            raise PriorYearError("The nonfarm optional method is not allowed for these facts.")
        line["17"] = min(two_thirds(gross_nonfarm), se["optional_max"] - line["15"])
    line["3"] = (ZERO if farm_used else a1 - b1) + (ZERO if nonfarm_used else a2)
    line["4a"] = cents(line["3"] * D("0.9235")) if line["3"] > 0 else line["3"]
    line["4b"] = line["15"] + line["17"]
    line["4c"] = line["4a"] + line["4b"]
    line["5a"] = church
    line["5b"] = cents(church * D("0.9235"))
    if line["5b"] < 100:
        line["5b"] = ZERO
    stop = False
    if line["4c"] < 400:
        if line["5b"]:
            line["4c"] = ZERO
        else:
            stop = True
    line["6"] = ZERO if stop else line["4c"] + line["5b"]
    line["7"] = se["wage_base"]
    for key, value in (("8a", line_8a), ("8b", line_8b), ("8c", line_8c)):
        line[key] = money(value, what=f"SE line {key}")
    line["8d"] = line["8a"] + line["8b"] + line["8c"]
    line["9"] = max(ZERO, line["7"] - line["8d"])
    # 2011 and 2012: the social security part is 10.4%, and line 13 is 59.6% of line 10 plus half of line 11.
    line["10"] = cents(min(line["6"], line["9"]) * D(se.get("ss_rate", "0.124")))
    line["11"] = cents(line["6"] * D("0.029"))
    line["12"] = line["10"] + line["11"]
    if se.get("employer_equivalent"):
        line["13"] = cents(line["10"] * D("0.596") + line["11"] * D("0.5"))
    else:
        line["13"] = cents(line["12"] * D("0.5"))
    line["tax_year"] = year
    return line


def form1040(year, status, *, lines=None, schedules=None, schedule_b_result=None, schedule_c_results=(),
             schedule_se_results=(), boxes=0, dependent=False, earned_income="0",
             spouse_itemizes_or_dual_status=False, itemized_deductions=None, schedule_d=None,
             form8615_not_required=None, unemployment_exclusion_reviewed=False, exemptions=None):
    """Assemble Form 1040 and its schedules.

    `lines` holds entered Form 1040 lines and `schedules` {number: {line: amount}}, both with that
    year's line numbers. `schedule_d` = {"net_capital_gain": smaller of lines 15 and 16 (not below
    zero), "line_18_or_19_positive": bool}; leave None when Schedule D is not filed.
    """
    data = data_for(year)
    status = _status(status)
    roles = data["roles"]
    lines = dict(lines or {})
    schedules = {n: dict(v) for n, v in (schedules or {}).items()}
    unknown = set(schedules) - set(data["schedules"])
    if unknown:
        raise PriorYearError(f"{year} has no Schedule {sorted(unknown)[0]}.")
    for result in (*schedule_c_results, *schedule_se_results, *filter(None, [schedule_b_result])):
        if result.get("tax_year") != year:
            raise PriorYearError("A schedule computed for another year cannot be used.")

    def feed(target, key, value, source):
        if key in target:
            raise PriorYearError(f"Line {key} is computed from {source}; do not also enter it.")
        target[key] = value

    if schedule_b_result:
        for role, key in (("interest", "4"), ("dividends", "6")):
            feed(lines, roles[role], schedule_b_result[key], "Schedule B")
    def target_of(number):
        return lines if number is None else schedules.setdefault(number, {})

    ex = data.get("exemptions")
    if (ex is None) != (exemptions is None):
        raise PriorYearError(f"{year}: give the number of exemptions (Form 1040 line 6d) for a year with a "
                             "personal exemption, and only then.")
    if ex is not None and (type(exemptions) is not int or not 0 <= exemptions <= 99):
        raise PriorYearError("The number of exemptions is a whole number from 0 to 99.")
    if schedule_c_results:
        number, key = roles["business_income"]
        feed(target_of(number), key,
             sum((c["31"] for c in schedule_c_results), ZERO), "Schedule C")
        farm_free = sum((c["31"] for c in schedule_c_results), ZERO)
        if cents(farm_free * D("0.9235")) >= 400 and not schedule_se_results:
            raise PriorYearError("Schedule C profit requires Schedule SE.")
    if schedule_se_results:
        for role, key, source in (("se_tax", "12", "Schedule SE line 12"), ("se_half", "13", "Schedule SE line 13")):
            number, target = roles[role]
            feed(target_of(number), target,
                 sum((s[key] for s in schedule_se_results), ZERO), source)
    if data.get("unemployment_exclusion") and not unemployment_exclusion_reviewed:
        if money(schedules.get(1, {}).get("7", 0), what="unemployment") > 0:
            raise PriorYearError("2020 unemployment compensation: the exclusion enacted in March 2021 is not "
                                 "in the pinned instructions. Figure it, then pass unemployment_exclusion_reviewed.")
    results = {n: _form(data["schedules"][n], schedules.get(n), f"{year} Schedule {n}")
               for n in data["schedules"]}
    for number, key, target in data["carry"]:
        value = results[number][key]
        if value:
            feed(lines, target, value, f"Schedule {number} line {key}")
        else:
            if target in lines:
                raise PriorYearError(f"Line {target} comes from Schedule {number}; enter it there.")
            lines[target] = ZERO

    spec = data["form1040"]
    computed = {name for name, *_ in spec["before_deduction"] + spec["before_tax"] + spec["after_tax"]}
    computed |= {roles["deduction"], roles["tax"]}
    if ex is not None:
        computed.add(ex["line"])
    carried = {target for _, _, target in data["carry"]}
    for key in list(lines):
        if key not in carried and (key in computed or key not in spec["entry"]):
            raise PriorYearError(f"Form 1040 line {key} is not an entry line for {year}.")
        lines[key] = money(lines[key], signed=key in spec["signed"] or key in carried, what=f"Form 1040 line {key}")
    charity = roles.get("charity")
    if charity and lines.get(charity, ZERO):
        if itemized_deductions is not None:
            raise PriorYearError("The non-itemizer charitable deduction is not allowed when itemizing.")
        if lines[charity] > data["charity_limit"][status]:
            raise PriorYearError(f"Line {charity} is limited to {data['charity_limit'][status]} for {status}.")

    def total(rows):
        for name, terms, floor in rows:
            value = ZERO
            for term in terms.split():
                value += (-1 if term.startswith("-") else 1) * lines.get(term.lstrip("-"), ZERO)
            lines[name] = max(ZERO, value) if floor else value

    total(spec["before_deduction"])
    standard = standard_deduction(year, status, boxes=boxes, dependent=dependent, earned_income=earned_income,
                                  spouse_itemizes_or_dual_status=spouse_itemizes_or_dual_status)
    lines[roles["deduction"]] = (standard if itemized_deductions is None
                                 else money(itemized_deductions, what="itemized deductions"))
    if ex is not None:
        lines[ex["line"]] = exemption_deduction(year, status, lines[spec["before_deduction"][-1][0]], exemptions)
    total(spec["before_tax"])
    if dependent and form8615_not_required is not True:
        lines_note = "A dependent may need Form 8615 (not built for this year); confirm form8615_not_required."
        raise PriorYearError(lines_note)
    taxable = lines[roles["taxable"]]
    qualified = lines.get(roles["qualified_dividends"], ZERO)
    if qualified > lines.get(roles["dividends"], ZERO):
        raise PriorYearError("Qualified dividends exceed ordinary dividends.")
    if schedule_d is None:
        number, key = roles["capital_gain"]
        value = lines.get(key, ZERO) if number is None else results[number].get(key, ZERO)
        if value < 0:
            raise PriorYearError("A capital loss requires Schedule D figures.")
        gain = value
    else:
        if schedule_d.get("line_18_or_19_positive") is not False:
            raise PriorYearError("28% rate or unrecaptured section 1250 gain needs the Schedule D Tax "
                                 "Worksheet, not built for this year.")
        gain = money(schedule_d.get("net_capital_gain"), what="Schedule D net capital gain")
    if qualified or gain:
        lines[roles["tax"]] = qualified_dividends_tax(year, status, max(ZERO, taxable), qualified, gain)
    else:
        lines[roles["tax"]] = tax(year, status, taxable)
    total(spec["after_tax"])
    return {"tax_year": year, "filing_status": status, "lines": lines, "schedules": results,
            "return_complete": False,
            "scope": "Form 1040 core only; other forms' amounts are caller-reviewed entries."}
