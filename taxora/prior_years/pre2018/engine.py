"""Form 1040 core for tax years 2010-2017: Form 1040, Schedules B, C, SE and the tax.

All year values and line layouts live in y2010.py..y2017.py, each transcribed from that
year's own pinned IRS PDFs (data/irs-2010-2017-pdf-sha256.json). Pre-2018 Form 1040 line
numbers differ from 2018+ (wages line 7, AGI line 37, standard deduction line 40,
exemptions line 42, taxable income line 43, tax line 44). Nothing here carries a value
from 2018 or later. Money is Decimal, rounded half up to cents.

Scope: calculation only (no print maps, no screens). Built: Form 1040, Schedules B, C,
SE, Schedule D (ordinary gain/loss; 28% and section 1250 worksheets refused), Form 8615
(ordinary tax routes; QDCGT/Schedule D/Schedule J routes refused), and the main credits
(EIC, child tax credit, additional child tax credit, education credits) through explicit
reviewed results from credits.py. Amounts from other forms (AMT, Schedule E, etc.) are
entered by the caller as reviewed line amounts. The result is never a complete return.
"""
from __future__ import annotations

import importlib
from decimal import Decimal, InvalidOperation, ROUND_CEILING, ROUND_HALF_UP

from . import y2010, y2011, y2012, y2013, y2014, y2015, y2016, y2017

D = Decimal
ZERO = D("0.00")
YEAR_DATA = {2017: y2017.DATA, 2016: y2016.DATA, 2015: y2015.DATA, 2014: y2014.DATA,
             2013: y2013.DATA, 2012: y2012.DATA, 2011: y2011.DATA, 2010: y2010.DATA}
YEARS = tuple(sorted(YEAR_DATA))
STATUSES = ("single", "mfj", "mfs", "hoh", "qss")
INCOME_SUM = ("7", "8a", "9a", "10", "11", "12", "13", "14", "15b", "16b", "17", "18", "19", "20b", "21")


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


def standard_deduction(year, status, *, boxes=0, dependent=False, earned_income="0",
                       spouse_itemizes_or_dual_status=False):
    """Standard Deduction chart/worksheet for that year. `boxes` counts age/blind boxes."""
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
        floor = cents(earned + rules["earned_add"]) if earned > rules["earned_over"] else rules["floor"]
        basic = min(floor, basic)
    return cents(basic + boxes * rules["additional"][status])


def exemption_deduction(year, status, agi, exemptions):
    """Deduction for exemptions (line 42), including the 2013-2017 phaseout.

    `exemptions` is the total number claimed on Form 1040 line 6d.
    """
    data = data_for(year)
    status = _status(status)
    if type(exemptions) is not int or exemptions < 0:
        raise PriorYearError("Exemptions must be a whole number of 0 or more.")
    income = money(agi, what="adjusted gross income")
    amount = cents(D(exemptions) * data["exemption"]["amount"])
    phaseout = data["exemption"]["phaseout"]
    if phaseout is None or amount == ZERO:
        return amount
    threshold = phaseout["threshold"][status]
    if income <= threshold:
        return amount
    excess = cents(income - threshold)
    full_range = phaseout["mfs_range"] if status == "mfs" else phaseout["range"]
    if excess > full_range:
        return ZERO
    step = phaseout["mfs_step"] if status == "mfs" else phaseout["step"]
    steps = (excess / step).to_integral_value(rounding=ROUND_CEILING)
    reduction = cents(amount * (phaseout["rate_pct"] / D("100")) * steps)
    return max(ZERO, cents(amount - reduction))


def tax(year, status, taxable_income):
    """Tax Table below $100,000, Tax Computation Worksheet at $100,000 or more."""
    data = data_for(year)
    status = _status(status)
    income = money(taxable_income, what="taxable income")
    if income < 100000:
        table = importlib.import_module(f"taxora.prior_years.pre2018.table_{year}").TABLE
        column = {"single": 2, "mfj": 3, "qss": 3, "mfs": 4, "hoh": 5}[status]
        for row in table:
            if row[0] <= income < row[1]:
                return cents(D(row[column]))
        raise PriorYearError("Taxable income is outside the tax table.")
    for over, rate, subtract in reversed(data["computation"]["mfj" if status == "qss" else status]):
        if income > over or (income == 100000 and over == 100000):
            return cents(income * rate / D("100") - subtract)
    raise PriorYearError("Taxable income is outside the worksheet.")


def qualified_dividends_tax(year, status, taxable_income, qualified_dividends, net_capital_gain):
    """Qualified Dividends and Capital Gain Tax Worksheet (Line 44)."""
    data = data_for(year)
    status = _status(status)
    income = money(taxable_income, what="taxable income")
    preferred = money(qualified_dividends, what="qualified dividends") + money(net_capital_gain, what="capital gain")
    ordinary = max(ZERO, income - preferred)
    zero = max(ZERO, min(income, data["zero_top"][status]) - min(ordinary, data["zero_top"][status]))
    preferential = min(income, preferred)
    rest = preferential - zero
    top = data["fifteen_top"]
    if top is None:
        fifteen = rest
        twenty = ZERO
    else:
        fifteen = min(rest, max(ZERO, min(income, top[status]) - ordinary - zero))
        twenty = rest - fifteen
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
    """Schedule C. `amounts` uses the form's line numbers; other expenses sum to line 48."""
    data = data_for(year)
    extra = data["schedule_c_extra"]
    other_line = "27" if "27" in extra else "27a"
    entry = {"1", "2", "6", "30", "35", "36", "37", "38", "39", "41", *_C_EXPENSES, *extra}
    entry.discard(other_line)
    unknown = set(amounts) - entry
    if unknown:
        raise PriorYearError(f"{year} Schedule C lines not enterable: {', '.join(sorted(unknown))}.")
    line = {k: money(amounts.get(k, 0), what=f"Schedule C line {k}") for k in entry}
    line["48"] = sum((money(a, what="Schedule C Part V") for _, a in other_expenses), ZERO)
    line[other_line] = line["48"]
    line["40"] = sum(line[k] for k in ("35", "36", "37", "38", "39"))
    line["42"] = line["40"] - line["41"]
    if line["42"] < 0:
        raise PriorYearError("Schedule C line 41 is larger than line 40.")
    line["3"] = line["1"] - line["2"]
    line["4"] = line["42"]
    line["5"] = line["3"] - line["4"]
    line["7"] = line["5"] + line["6"]
    line["28"] = sum(line[k] for k in (*_C_EXPENSES, other_line))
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
    """Schedule SE long form (Section B). Rates and limits come from that year's form."""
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
    line["10"] = cents(min(line["6"], line["9"]) * se["line10_rate_pct"] / D("100"))
    line["11"] = cents(line["6"] * se["line11_rate_pct"] / D("100"))
    line["12"] = line["10"] + line["11"]
    if se["line13_mode"] == "employer":
        # 2011-2012: 59.6% of line 10 plus one-half of line 11 (Schedule SE line 13).
        line["13"] = cents(line["10"] * D("0.596")) + cents(line["11"] * D("0.5"))
    else:
        line["13"] = cents(line["12"] * D("0.5"))
    line["tax_year"] = year
    return line


def form1040(year, status, *, lines=None, schedule_b_result=None, schedule_c_results=(),
             schedule_se_results=(), exemptions=1, boxes=0, dependent=False, earned_income="0",
             spouse_itemizes_or_dual_status=False, itemized_deductions=None,
             form8615_not_required=None, schedule_d_result=None, form8615=None,
             eic=None, child_tax_credit=None, additional_child_tax_credit=None, education_credits=None):
    """Assemble pre-2018 Form 1040 from entered lines and the B, C, SE results.

    `lines` uses that year's printed Form 1040 line numbers. The engine figures lines 22,
    36, 37, 38, 40, 41, 42, 43, 44, the after-tax credit/other-tax/payment totals and the
    overpayment (73 or 75) or amount owed (76 or 78). Those computed lines cannot also be
    entered. AMT, other taxes and other payments are caller-reviewed entries.

    Optional reviewed results:
    - ``schedule_d_result``: output of schedule_d.schedule_d(); feeds Form 1040 line 13 and
      the QDCGT worksheet uses its ``qdcgt_capital_gain`` (smaller of lines 15 and 16).
    - ``form8615``: facts for form8615.form8615(), excluding child_taxable_income (the engine
      supplies its computed taxable income) and optionally tax_year/child_status. When Form
      8615 applies, line 18 replaces the regular tax; a stopped form uses the regular tax.
    - ``eic``, ``child_tax_credit``, ``additional_child_tax_credit``, ``education_credits``:
      outputs from credits.py. Their printed ``line_candidates`` are fed into the year's
      credit or payment lines, refusing duplicates. The caller must compute the child tax
      credit and education credits in the correct order (their worksheets take reviewed
      line 8 / other credit amounts); the engine applies the printed total and floors tax
      after credits at zero.
    """
    data = data_for(year)
    status = _status(status)
    spec = data["form1040"]
    at = data["after_tax"]
    lines = dict(lines or {})
    for result in (*schedule_c_results, *schedule_se_results, *filter(None, [schedule_b_result])):
        if result.get("tax_year") != year:
            raise PriorYearError("A schedule computed for another year cannot be used.")
    add_line = at["tax_add"][-1]
    add_entries = tuple(k for k in at["tax_add"] if k != add_line)
    computed = {spec["lines"][key] for key in ("income", "adjustments", "agi", "agi_line2", "deduction",
                                               "after_deduction", "exemptions", "taxable", "tax")}
    computed |= {add_line, at["credits_total"], at["after_credits"], at["total_tax"],
                 at["payments_total"], at["overpaid"], at["owed"]}
    allowed = set(spec["income"]) | set(spec["adjustments"]) | set(add_entries)
    allowed |= set(at["credit_lines"]) | set(at["other_tax"]) | set(at["payments"]) | set(at["noncomputed"])
    unknown = set(lines) - allowed
    if unknown:
        key = sorted(unknown)[0]
        if key in computed:
            raise PriorYearError(f"Form 1040 line {key} is figured by the engine; do not also enter it.")
        raise PriorYearError(f"Form 1040 line {key} is not an entry line for this engine." if key not in computed
                             else f"Form 1040 line {key} is computed; do not enter it.")

    def feed(target, key, value, source):
        if key in target:
            raise PriorYearError(f"Line {key} is computed from {source}; do not also enter it.")
        target[key] = value

    if schedule_b_result:
        feed(lines, "8a", schedule_b_result["4"], "Schedule B")
        feed(lines, "9a", schedule_b_result["6"], "Schedule B")
    if schedule_c_results:
        profit = sum((c["31"] for c in schedule_c_results), ZERO)
        feed(lines, "12", profit, "Schedule C")
        if cents(profit * D("0.9235")) >= 400 and not schedule_se_results:
            raise PriorYearError("Schedule C profit requires Schedule SE.")
    if schedule_se_results:
        se_tax_line = "56" if year <= 2013 else "57"
        feed(lines, se_tax_line, sum((s["12"] for s in schedule_se_results), ZERO), "Schedule SE line 12")
        feed(lines, "27", sum((s["13"] for s in schedule_se_results), ZERO), "Schedule SE line 13")
    if schedule_d_result is not None:
        if not isinstance(schedule_d_result, dict) or schedule_d_result.get("tax_year") != year:
            raise PriorYearError("A Schedule D result computed for another year cannot be used.")
        if "filing_status" in schedule_d_result and schedule_d_result["filing_status"] != status:
            raise PriorYearError("A Schedule D result computed for another filing status cannot be used.")
        if "form1040_line13" not in schedule_d_result:
            raise PriorYearError("The Schedule D result has no Form 1040 line 13 amount.")
        feed(lines, "13", schedule_d_result["form1040_line13"], "Schedule D line 21 or 16")
    for label, result in (("EIC", eic), ("Child tax credit", child_tax_credit),
                          ("Additional child tax credit", additional_child_tax_credit),
                          ("Education credits", education_credits)):
        if result is None:
            continue
        if not isinstance(result, dict) or "line_candidates" not in result:
            raise PriorYearError(f"{label} must be the result of the matching credits.py function.")
        if result.get("tax_year") != year:
            raise PriorYearError(f"A {label} result computed for another year cannot be used.")
        if "filing_status" in result and result["filing_status"] != status:
            raise PriorYearError(f"A {label} result computed for another filing status cannot be used.")
        for key, value in result["line_candidates"].items():
            if key not in allowed:
                raise PriorYearError(f"{label} line {key} is not a credit or payment line for {year}.")
            feed(lines, key, money(value, what=f"{label} line {key}"), label)

    entered = {}
    signed = spec["signed"]
    for key, value in lines.items():
        entered[key] = money(value, signed=key in signed, what=f"Form 1040 line {key}")
    out = dict(entered)
    income = sum((out.get(k, ZERO) for k in INCOME_SUM), ZERO)
    out[spec["lines"]["income"]] = cents(income)
    adjustments = sum((out.get(k, ZERO) for k in spec["adjustments"]), ZERO)
    out[spec["lines"]["adjustments"]] = cents(adjustments)
    agi = cents(income - adjustments)
    out[spec["lines"]["agi"]] = agi
    out[spec["lines"]["agi_line2"]] = agi
    standard = standard_deduction(year, status, boxes=boxes, dependent=dependent, earned_income=earned_income,
                                  spouse_itemizes_or_dual_status=spouse_itemizes_or_dual_status)
    out[spec["lines"]["deduction"]] = (standard if itemized_deductions is None
                                       else money(itemized_deductions, what="itemized deductions"))
    after_deduction = cents(agi - out[spec["lines"]["deduction"]])
    out[spec["lines"]["after_deduction"]] = after_deduction
    out[spec["lines"]["exemptions"]] = exemption_deduction(year, status, agi, exemptions)
    taxable = max(ZERO, cents(after_deduction - out[spec["lines"]["exemptions"]]))
    out[spec["lines"]["taxable"]] = taxable
    qualified = out.get("9b", ZERO)
    if qualified > out.get("9a", ZERO):
        raise PriorYearError("Qualified dividends exceed ordinary dividends.")
    if schedule_d_result is not None:
        preferred_gain = money(schedule_d_result.get("qdcgt_capital_gain", "0"),
                               what="Schedule D QDCGT capital gain")
    else:
        preferred_gain = max(ZERO, out.get("13", ZERO))
    form8615_result = None
    if form8615 is not None:
        if not isinstance(form8615, dict):
            raise PriorYearError("form8615 facts must be a mapping.")
        facts = dict(form8615)
        if "child_taxable_income" in facts:
            raise PriorYearError("Do not enter child_taxable_income; the engine supplies Form 8615 line 4 from the child's taxable income.")
        if "tax_year" in facts and facts["tax_year"] != year:
            raise PriorYearError("Form 8615 facts must be for the same tax year.")
        facts.setdefault("tax_year", year)
        if "child_status" in facts and facts["child_status"] != status:
            raise PriorYearError("Form 8615 child_status must match the Form 1040 filing status.")
        facts.setdefault("child_status", status)
        allowed_8615 = {"tax_year", "parent_status", "child_status", "unearned_income",
                        "parent_taxable_income", "parent_tax", "other_children_line5",
                        "child_itemized", "itemized_investment_expenses", "checked_qdcgt",
                        "checked_schedule_d", "checked_schedule_j", "form_2555"}
        unknown_8615 = sorted(set(facts) - allowed_8615)
        if unknown_8615:
            raise PriorYearError(f"Form 8615 facts: unknown field {unknown_8615[0]!r}.")
        facts["child_taxable_income"] = taxable
        facts["checked_qdcgt"] = bool(facts.get("checked_qdcgt")) or bool(qualified or preferred_gain)
        from .form8615 import form8615 as _form8615
        form8615_result = _form8615(**facts)
        if form8615_result["tax"] is not None:
            out[spec["lines"]["tax"]] = form8615_result["tax"]
        else:
            if qualified or preferred_gain:
                out[spec["lines"]["tax"]] = qualified_dividends_tax(year, status, taxable, qualified, preferred_gain)
            else:
                out[spec["lines"]["tax"]] = tax(year, status, taxable)
    else:
        if dependent and form8615_not_required is not True:
            raise PriorYearError("A dependent may need Form 8615; supply reviewed form8615 facts or confirm form8615_not_required.")
        if qualified or preferred_gain:
            out[spec["lines"]["tax"]] = qualified_dividends_tax(year, status, taxable, qualified, preferred_gain)
        else:
            out[spec["lines"]["tax"]] = tax(year, status, taxable)

    pre_credit = out[spec["lines"]["tax"]] + sum((out.get(k, ZERO) for k in add_entries), ZERO)
    out[add_line] = cents(pre_credit)
    credits = sum((out.get(k, ZERO) for k in at["credit_lines"]), ZERO)
    out[at["credits_total"]] = cents(credits)
    out[at["after_credits"]] = max(ZERO, cents(pre_credit - credits))
    other_taxes = sum((out.get(k, ZERO) for k in at["other_tax"]), ZERO)
    total_tax = cents(out[at["after_credits"]] + other_taxes)
    out[at["total_tax"]] = total_tax
    payments = sum((out.get(k, ZERO) for k in at["payments"]), ZERO)
    out[at["payments_total"]] = cents(payments)
    out[at["overpaid"]] = max(ZERO, cents(payments - total_tax))
    out[at["owed"]] = max(ZERO, cents(total_tax - payments))
    return {"tax_year": year, "filing_status": status, "lines": out,
            "schedule_b": schedule_b_result, "schedule_c": list(schedule_c_results),
            "schedule_se": list(schedule_se_results), "schedule_d": schedule_d_result,
            "form8615": form8615_result, "eic": eic, "child_tax_credit": child_tax_credit,
            "additional_child_tax_credit": additional_child_tax_credit,
            "education_credits": education_credits, "return_complete": False,
            "scope": "Pre-2018 Form 1040 core with Schedules B, C, SE and D, Form 8615 and the main credits; "
                     "other forms' amounts are caller-reviewed entries."}
