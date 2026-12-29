"""Form 1040 core for tax years 2018-2023: Form 1040, Schedules 1-3, B, C, SE and the tax.

All year values and line layouts live in taxora/prior_years/yYYYY.py, each transcribed from
that year's own IRS PDFs (pinned in data/irs-2018-2023-pdf-sha256.json). Nothing here
carries a value from one year to another. Money is Decimal, rounded half up to cents.

Scope: calculation only (no print maps, no screens). Amounts from forms that are not built
for these years (credits, AMT, NIIT, QBI, EIC, ...) are entered by the caller as reviewed
line amounts. The result is never a complete return.
"""
from __future__ import annotations

import importlib
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from . import y2023, y2022, y2021, y2020, y2019, y2018

D = Decimal
ZERO = D("0.00")
YEAR_DATA = {2023: y2023.DATA, 2022: y2022.DATA, 2021: y2021.DATA, 2020: y2020.DATA, 2019: y2019.DATA, 2018: y2018.DATA}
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
    entry = {"1", "2", "6", "30", "35", "36", "37", "38", "39", "41", *_C_EXPENSES, *data["schedule_c_extra"]}
    unknown = set(amounts) - entry
    if unknown:
        raise PriorYearError(f"{year} Schedule C lines not enterable: {', '.join(sorted(unknown))}.")
    line = {k: money(amounts.get(k, 0), what=f"Schedule C line {k}") for k in entry}
    line["48"] = sum((money(a, what="Schedule C Part V") for _, a in other_expenses), ZERO)
    line["27a"] = line["48"]
    line["40"] = sum(line[k] for k in ("35", "36", "37", "38", "39"))
    line["42"] = line["40"] - line["41"]
    if line["42"] < 0:
        raise PriorYearError("Schedule C line 41 is larger than line 40.")
    line["3"] = line["1"] - line["2"]
    line["4"] = line["42"]
    line["5"] = line["3"] - line["4"]
    line["7"] = line["5"] + line["6"]
    line["28"] = sum(line[k] for k in (*_C_EXPENSES, "27a", *data["schedule_c_extra"]))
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
    line["10"] = cents(min(line["6"], line["9"]) * D("0.124"))
    line["11"] = cents(line["6"] * D("0.029"))
    line["12"] = line["10"] + line["11"]
    line["13"] = cents(line["12"] * D("0.5"))
    line["tax_year"] = year
    return line


def form1040(year, status, *, lines=None, schedules=None, schedule_b_result=None, schedule_c_results=(),
             schedule_se_results=(), boxes=0, dependent=False, earned_income="0",
             spouse_itemizes_or_dual_status=False, itemized_deductions=None, schedule_d=None,
             form8615_not_required=None, unemployment_exclusion_reviewed=False,
             unemployment_spouse=None):
    """Assemble Form 1040 and its schedules.

    `lines` holds entered Form 1040 lines and `schedules` {number: {line: amount}}, both with that
    year's line numbers. `schedule_d` = {"net_capital_gain": smaller of lines 15 and 16 (not below
    zero), "line_18_or_19_positive": bool}; leave None when Schedule D is not filed. For 2018-2021
    a positive line 18 or 19 requires Schedule D lines 15, 16, 18 and 19 in `schedule_d` (keys
    `line_15`, `line_16`, `line_18`, `line_19`, plus optional `form_4952_4g` and `form_4952_4e`);
    the Schedule D Tax Worksheet then figures the tax. Other years still refuse that path.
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
    if schedule_c_results:
        number, key = roles["business_income"]
        feed(schedules.setdefault(number, {}), key,
             sum((c["31"] for c in schedule_c_results), ZERO), "Schedule C")
        farm_free = sum((c["31"] for c in schedule_c_results), ZERO)
        if cents(farm_free * D("0.9235")) >= 400 and not schedule_se_results:
            raise PriorYearError("Schedule C profit requires Schedule SE.")
    if schedule_se_results:
        for role, key, source in (("se_tax", "12", "Schedule SE line 12"), ("se_half", "13", "Schedule SE line 13")):
            number, target = roles[role]
            feed(schedules.setdefault(number, {}), target,
                 sum((s[key] for s in schedule_se_results), ZERO), source)
    results = {n: _form(data["schedules"][n], schedules.get(n), f"{year} Schedule {n}")
               for n in data["schedules"]}

    exclusion_detail = None
    rules_uce = data.get("unemployment_exclusion")
    if rules_uce and not unemployment_exclusion_reviewed and results.get(1, {}).get("7", ZERO) > 0:
        s1 = results[1]
        spec_uce = data["form1040"]

        def _entered_line(key):
            if key not in lines:
                return ZERO
            return money(lines[key], signed=key in spec_uce["signed"], what=f"Form 1040 line {key}")

        # Worksheet lines 1-6: modified AGI is determined without regard to
        # section 85, so Schedule 1 line 7 (unemployment) is left out.
        w1 = sum(_entered_line(k) for k in ("1", "2b", "3b", "4b", "5b", "6b", "7"))
        w2 = sum((s1.get(k, ZERO) for k in ("1", "2a", "3", "4", "5", "6")), ZERO)
        w3 = s1.get("8", ZERO)
        w4 = w1 + w2 + w3
        w5 = s1.get("22", ZERO) + _entered_line("10b")
        w6 = w4 - w5
        threshold = rules_uce["agi_threshold"]
        each_max = rules_uce["each_spouse_max"]
        unemployment = s1["7"]
        excluded = ZERO
        w8 = w9 = ZERO
        if w6 < threshold:
            if status == "mfj":
                if unemployment_spouse is None:
                    if unemployment <= each_max:
                        spouse_paid = ZERO
                        own_paid = unemployment
                    else:
                        raise PriorYearError(
                            "2020 unemployment compensation: Schedule 1 line 7 is over $10,200 on a joint "
                            "return. Pass unemployment_spouse (the spouse's 2020 unemployment compensation) "
                            "so each spouse's $10,200 exclusion limit can be applied.")
                else:
                    spouse_paid = money(unemployment_spouse, what="spouse unemployment compensation")
                    if spouse_paid > unemployment:
                        raise PriorYearError("Spouse unemployment compensation cannot be more than the total "
                                             "on Schedule 1 line 7.")
                    own_paid = unemployment - spouse_paid
            else:
                if unemployment_spouse is not None:
                    raise PriorYearError("unemployment_spouse is only for a joint return; Schedule 1 line 7 is "
                                         "the taxpayer's own unemployment compensation.")
                spouse_paid = ZERO
                own_paid = unemployment
            w8 = min(own_paid, each_max)
            w9 = min(spouse_paid, each_max)
            excluded = w8 + w9
            # Worksheet line 11: line 3 less the exclusion goes on Schedule 1 line 8.
            schedules.setdefault(1, {})["8"] = str(w3 - excluded)
            results[1] = _form(data["schedules"][1], schedules[1], f"{year} Schedule 1")
        exclusion_detail = {
            "line1": w1, "line2": w2, "line3": w3, "line4": w4, "line5": w5,
            "modified_agi": w6, "threshold": threshold, "taxpayer_unemployment": w8,
            "spouse_unemployment": w9, "excluded": excluded,
            "schedule1_line7": unemployment, "schedule1_line8_after": w3 - excluded,
            "source": rules_uce["source"],
        }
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
    total(spec["before_tax"])
    if dependent and form8615_not_required is not True:
        lines_note = "A dependent may need Form 8615 (not built for this year); confirm form8615_not_required."
        raise PriorYearError(lines_note)
    taxable = lines[roles["taxable"]]
    qualified = lines.get(roles["qualified_dividends"], ZERO)
    if qualified > lines.get(roles["dividends"], ZERO):
        raise PriorYearError("Qualified dividends exceed ordinary dividends.")
    use_sdtw = False
    schedule_d_tax_trace = None
    if schedule_d is None:
        number, key = roles["capital_gain"]
        value = lines.get(key, ZERO) if number is None else results[number].get(key, ZERO)
        if value < 0:
            raise PriorYearError("A capital loss requires Schedule D figures.")
        gain = value
    else:
        positive = schedule_d.get("line_18_or_19_positive")
        if positive is True and year in (2018, 2019, 2020, 2021):
            missing = [key for key in ("line_15", "line_16", "line_18", "line_19") if key not in schedule_d]
            if missing:
                raise PriorYearError("Schedule D Tax Worksheet for 2018-2021 needs Schedule D lines 15, "
                                     "16, 18 and 19 in schedule_d (line_15, line_16, line_18, line_19).")
            sd15 = money(schedule_d["line_15"], signed=True, what="Schedule D line 15")
            sd16 = money(schedule_d["line_16"], signed=True, what="Schedule D line 16")
            sd18 = money(schedule_d["line_18"], what="Schedule D line 18")
            sd19 = money(schedule_d["line_19"], what="Schedule D line 19")
            f4952_4g = money(schedule_d.get("form_4952_4g", 0), what="Form 4952 line 4g")
            f4952_4e = money(schedule_d.get("form_4952_4e", 0), what="Form 4952 line 4e")
            if "net_capital_gain" in schedule_d:
                gain = money(schedule_d["net_capital_gain"], what="Schedule D net capital gain")
            else:
                gain = max(ZERO, min(sd15, sd16))
            use_sdtw = True
        elif positive is not False:
            raise PriorYearError("28% rate or unrecaptured section 1250 gain needs the Schedule D Tax "
                                 "Worksheet, not built for this year.")
        else:
            sd15 = sd16 = sd18 = sd19 = f4952_4g = f4952_4e = ZERO
            gain = money(schedule_d.get("net_capital_gain"), what="Schedule D net capital gain")
    if use_sdtw:
        from taxora.schedule_d_tax_worksheet import schedule_d_tax
        tax_cents, schedule_d_tax_trace = schedule_d_tax(
            int((max(ZERO, taxable) * 100).to_integral_value()),
            int((qualified * 100).to_integral_value()),
            int((sd15 * 100).to_integral_value()), int((sd16 * 100).to_integral_value()),
            int((sd18 * 100).to_integral_value()), int((sd19 * 100).to_integral_value()),
            status, f4952_4g=int((f4952_4g * 100).to_integral_value()),
            f4952_4e=int((f4952_4e * 100).to_integral_value()), tax_year=year)
        lines[roles["tax"]] = cents(D(tax_cents) / D(100))
    elif qualified or gain:
        lines[roles["tax"]] = qualified_dividends_tax(year, status, max(ZERO, taxable), qualified, gain)
    else:
        lines[roles["tax"]] = tax(year, status, taxable)
    total(spec["after_tax"])
    result = {"tax_year": year, "filing_status": status, "lines": lines, "schedules": results,
              "return_complete": False,
              "scope": "Form 1040 core only; other forms' amounts are caller-reviewed entries."}
    if schedule_d_tax_trace is not None:
        result["schedule_d_tax_worksheet"] = schedule_d_tax_trace
    if exclusion_detail is not None:
        result["unemployment_exclusion"] = exclusion_detail
    return result
