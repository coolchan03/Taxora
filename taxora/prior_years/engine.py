"""Form 1040 core for tax years 2010-2023: Form 1040, Schedules 1-3, A, D, E and Form 6251 (2018-2023), B, C, SE
and the tax.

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


SCHEDULE_A_ENTRIES = ("1", "5a", "5b", "5c", "6", "8a", "8b", "8c", "9", "11", "12", "13", "15", "16")


def schedule_a(year, status, agi, entered=None, *, mortgage_insurance_premiums="0", sales_tax_elected=False,
               gift_limits_reviewed=False, elect_to_itemize=False):
    """Schedule A (2018-2023): itemized deductions, line 17 to the Form 1040 deduction line.

    `agi` is Form 1040's AGI line. `entered` holds lines 1, 5a-5c, 6, 8a-8c, 9 (from Form 4952),
    11-13, 15 (from Form 4684) and 16, each already limited as the instructions say (home mortgage
    interest over the debt limit, charity over the AGI limits in Pub. 526). Gifts (line 14) over 20%
    of AGI need `gift_limits_reviewed`, since the instructions send those to Pub. 526.
    Line 8d (2018-2021) is figured from `mortgage_insurance_premiums` with the Mortgage Insurance
    Premiums Deduction Worksheet.
    """
    rules = data_for(year).get("schedule_a")
    if rules is None:
        raise PriorYearError(f"Schedule A for {year} is not built; enter the itemized deduction instead.")
    status = _status(status)
    entered = dict(entered or {})
    unknown = set(entered) - set(SCHEDULE_A_ENTRIES)
    if unknown:
        raise PriorYearError(f"{year} Schedule A line {sorted(unknown)[0]} is not an entry line.")
    line = {k: money(entered.get(k, 0), what=f"Schedule A line {k}") for k in SCHEDULE_A_ENTRIES}
    line["2"] = money(agi, signed=True, what="AGI")
    line["3"] = cents(max(ZERO, line["2"]) * rules["medical_rate"])
    line["4"] = max(ZERO, line["1"] - line["3"])
    line["5d"] = line["5a"] + line["5b"] + line["5c"]
    line["5e"] = cents(min(line["5d"], rules["salt_cap_mfs"] if status == "mfs" else rules["salt_cap"]))
    line["7"] = line["5e"] + line["6"]
    premiums = money(mortgage_insurance_premiums, what="mortgage insurance premiums")
    worksheet = None
    if not rules["mortgage_insurance"]:
        if premiums:
            raise PriorYearError(f"{year} Schedule A line 8d is reserved; mortgage insurance premiums aren't deductible.")
        line["8d"] = ZERO
    else:
        mfs = status == "mfs"
        threshold, step, span = (D(50000), D(500), D(5000)) if mfs else (D(100000), D(1000), D(10000))
        worksheet = {"1": premiums, "2": line["2"], "3": threshold}
        if line["2"] > threshold:
            over = line["2"] - threshold
            worksheet["4"] = (over / step).to_integral_value(ROUND_CEILING) * step
            worksheet["5"] = min(D(1), worksheet["4"] / span)
            worksheet["6"] = cents(premiums * worksheet["5"])
            worksheet["7"] = premiums - worksheet["6"]
        else:
            worksheet["7"] = premiums
        line["8d"] = worksheet["7"]
    line["8e"] = line["8a"] + line["8b"] + line["8c"] + line["8d"]
    line["10"] = line["8e"] + line["9"]
    line["14"] = line["11"] + line["12"] + line["13"]
    if line["14"] > cents(max(ZERO, line["2"]) * D("0.20")) and not gift_limits_reviewed:
        raise PriorYearError("Gifts to charity are more than 20% of AGI: apply the Pub. 526 limits to lines 11-13, "
                             "then pass gift_limits_reviewed=True.")
    line["17"] = line["4"] + line["7"] + line["10"] + line["14"] + line["15"] + line["16"]
    line["18"] = bool(elect_to_itemize)
    line["5a_sales_tax"] = bool(sales_tax_elected)
    result = {"tax_year": year, "filing_status": status, **line}
    if worksheet is not None:
        result["mortgage_insurance_worksheet"] = worksheet
    return result


_SD_COLUMNS = ("1a", "1b", "2", "3", "8a", "8b", "9", "10")
_SD_SIGNED = ("4", "5", "11", "12")
_SD_POSITIVE = ("6", "13", "14", "18", "19")


def schedule_d(year, status, entered=None):
    """Schedule D (2018-2023), Parts I-III.

    Lines 1a-3 and 8a-10 take {"d": proceeds, "e": cost, "g": adjustment} (column h = d - e + g;
    1a and 8a have no adjustment). Lines 4, 5, 11 and 12 take the gain or (loss); 13 the capital gain
    distributions; 6 and 14 the carryovers as positive amounts; 18 and 19 the 28% Rate Gain and
    Unrecaptured Section 1250 Gain Worksheet amounts.
    """
    rules = data_for(year).get("schedule_d")
    if rules is None:
        raise PriorYearError(f"Schedule D for {year} is not built; enter the Form 1040 amounts instead.")
    status = _status(status)
    entered = dict(entered or {})
    unknown = set(entered) - set(_SD_COLUMNS + _SD_SIGNED + _SD_POSITIVE)
    if unknown:
        raise PriorYearError(f"{year} Schedule D line {sorted(unknown)[0]} is not an entry line.")
    line, columns = {}, {}
    for key in _SD_COLUMNS:
        row = dict(entered.get(key) or {})
        if set(row) - {"d", "e", "g"}:
            raise PriorYearError(f"Schedule D line {key} takes columns d, e and g.")
        d, e, g = (money(row.get(c, 0), signed=c == "g", what=f"Schedule D line {key} ({c})") for c in "deg")
        if key in ("1a", "8a") and g:
            raise PriorYearError(f"Schedule D line {key} is for transactions with no adjustments.")
        columns[key] = {"d": d, "e": e, "g": g}
        line[key] = d - e + g
    for key in _SD_SIGNED:
        line[key] = money(entered.get(key, 0), signed=True, what=f"Schedule D line {key}")
    for key in _SD_POSITIVE:
        line[key] = money(entered.get(key, 0), what=f"Schedule D line {key}")
    line["7"] = sum((line[k] for k in ("1a", "1b", "2", "3", "4", "5")), ZERO) - line["6"]
    line["15"] = sum((line[k] for k in ("8a", "8b", "9", "10", "11", "12", "13")), ZERO) - line["14"]
    line["16"] = line["7"] + line["15"]
    line["17"] = line["15"] > 0 and line["16"] > 0
    if not line["17"] and (line["18"] or line["19"]):
        raise PriorYearError("Lines 18 and 19 are filled only when lines 15 and 16 are both gains.")
    limit = rules["loss_limit_mfs"] if status == "mfs" else rules["loss_limit"]
    line["21"] = cents(max(line["16"], -limit)) if line["16"] < 0 else ZERO
    line["to_form_1040"] = line["16"] if line["16"] > 0 else line["21"]
    return {"tax_year": year, "filing_status": status, "columns": columns, **line}


def schedule_d_tax_worksheet(year, status, taxable_income, qualified_dividends, sd, form4952_4g="0",
                             form4952_4e="0"):
    """Schedule D Tax Worksheet (i1040sd 2019-2023 lines 1-47; 2018's lines 18a-18c are lines 18-20 here)."""
    data = data_for(year)
    status = _status(status)
    w = {1: money(taxable_income, what="taxable income"), 2: money(qualified_dividends, what="qualified dividends"),
         3: money(form4952_4g, what="Form 4952 line 4g"), 4: money(form4952_4e, what="Form 4952 line 4e")}
    w[5] = max(ZERO, w[3] - w[4])
    w[6] = max(ZERO, w[2] - w[5])
    w[7] = min(sd["15"], sd["16"]) if sd is not None and sd["17"] else ZERO
    w[8] = min(w[3], w[4])
    w[9] = max(ZERO, w[7] - w[8])
    w[10] = w[6] + w[9]
    w[11] = (sd["18"] + sd["19"]) if sd is not None else ZERO
    w[12] = min(w[9], w[11])
    w[13] = w[10] - w[12]
    w[14] = max(ZERO, w[1] - w[13])
    w[15] = data["zero_top"][status]
    w[16] = min(w[1], w[15])
    w[17] = min(w[14], w[16])
    w[18] = max(ZERO, w[1] - w[10])
    w[19] = min(w[1], data["schedule_d"]["worksheet_bracket"][status])
    w[20] = min(w[14], w[19])
    w[21] = max(w[18], w[20])
    w[22] = w[16] - w[17]
    for k in range(23, 44):
        w[k] = ZERO
    if w[1] != w[16]:
        w[23] = min(w[1], w[13])
        w[24] = w[22]
        w[25] = max(ZERO, w[23] - w[24])
        w[26] = data["fifteen_top"][status]
        w[27] = min(w[1], w[26])
        w[28] = w[21] + w[22]
        w[29] = max(ZERO, w[27] - w[28])
        w[30] = min(w[25], w[29])
        w[31] = cents(w[30] * D("0.15"))
        w[32] = w[24] + w[30]
        if w[1] != w[32]:
            w[33] = w[23] - w[32]
            w[34] = cents(w[33] * D("0.20"))
            if sd is not None and sd["19"]:
                w[35] = min(w[9], sd["19"])
                w[36] = w[10] + w[21]
                w[37] = w[1]
                w[38] = max(ZERO, w[36] - w[37])
                w[39] = max(ZERO, w[35] - w[38])
                w[40] = cents(w[39] * D("0.25"))
            if sd is not None and sd["18"]:
                w[41] = w[21] + w[22] + w[30] + w[33] + w[39]
                w[42] = w[1] - w[41]
                w[43] = cents(w[42] * D("0.28"))
    w[44] = tax(year, status, w[21])
    w[45] = w[31] + w[34] + w[40] + w[43] + w[44]
    w[46] = tax(year, status, w[1])
    w[47] = min(w[45], w[46])
    return {str(k): v for k, v in w.items()}


_SE_PROPERTY = ("3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13", "14", "15", "16", "17", "18", "19", "22")
_SE_PART2 = ("g", "h", "i", "j", "k")
_SE_PART3 = ("c", "d", "e", "f")


def schedule_e(year, properties=(), partnerships=(), estates=(), remics=(), *, line40="0"):
    """Schedule E (2018-2023) Parts I-V.

    `properties`: one dict per property with lines 3-19 and, for a rental loss, line 22 (the loss
    allowed after Form 8582, as a positive amount; enter the whole loss when nothing limits it).
    `partnerships`: line 28 rows with columns g (passive loss allowed), h (passive income),
    i (nonpassive loss), j (section 179 deduction) and k (nonpassive income), all positive.
    `estates`: line 33 rows with c (passive deduction or loss allowed), d (passive income),
    e (deduction or loss from K-1) and f (other income from K-1), all positive.
    `remics`: line 38 rows with d (taxable income or net loss, signed) and e (income).
    `line40`: net farm rental income or (loss) from Form 4835.
    """
    rules = data_for(year).get("schedule_e")
    if rules is None:
        raise PriorYearError(f"Schedule E for {year} is not built; enter its total instead.")
    rows = []
    for n, entered in enumerate(properties, 1):
        entered = dict(entered)
        if set(entered) - set(_SE_PROPERTY):
            raise PriorYearError(f"Schedule E property {n}: line {sorted(set(entered) - set(_SE_PROPERTY))[0]} "
                                 "is not an entry line.")
        row = {k: money(entered.get(k, 0), what=f"Schedule E property {n} line {k}") for k in _SE_PROPERTY}
        row["20"] = sum((row[str(k)] for k in range(5, 20)), ZERO)
        row["21"] = row["3"] + row["4"] - row["20"]
        rental_loss = row["21"] < 0 and row["3"] > 0
        if rental_loss:
            if "22" not in entered:
                raise PriorYearError(f"Schedule E property {n} has a rental loss: enter line 22, the loss allowed "
                                     "after Form 8582 (the whole loss when it isn't limited).")
            if row["22"] > -row["21"]:
                raise PriorYearError(f"Schedule E property {n} line 22 is more than the loss on line 21.")
        elif row["22"]:
            raise PriorYearError(f"Schedule E property {n} line 22 is only for a rental real estate loss.")
        row["rental_loss"] = rental_loss
        rows.append(row)
    out = {"properties": rows,
           "23a": sum((r["3"] for r in rows), ZERO), "23b": sum((r["4"] for r in rows), ZERO),
           "23c": sum((r["12"] for r in rows), ZERO), "23d": sum((r["18"] for r in rows), ZERO),
           "23e": sum((r["20"] for r in rows), ZERO)}
    out["24"] = sum((r["21"] for r in rows if r["21"] > 0), ZERO)
    out["25"] = (sum((r["21"] for r in rows if r["21"] < 0 and not r["rental_loss"]), ZERO)
                 - sum((r["22"] for r in rows if r["rental_loss"]), ZERO))
    out["26"] = out["24"] + out["25"]

    def columns(entries, names, label):
        table = []
        for n, entered in enumerate(entries, 1):
            entered = dict(entered)
            if set(entered) - set(names):
                raise PriorYearError(f"Schedule E {label} row {n} takes columns {', '.join(names)}.")
            table.append({c: money(entered.get(c, 0), signed=(label == "line 38" and c == "d"),
                                   what=f"Schedule E {label} row {n} column {c}") for c in names})
        return table, {c: sum((r[c] for r in table), ZERO) for c in names}
    out["28"], t28 = columns(partnerships, _SE_PART2, "line 28")
    out["29a"] = {"h": t28["h"], "k": t28["k"]}
    out["29b"] = {"g": t28["g"], "i": t28["i"], "j": t28["j"]}
    out["30"] = t28["h"] + t28["k"]
    out["31"] = -(t28["g"] + t28["i"] + t28["j"])
    out["32"] = out["30"] + out["31"]
    out["33"], t33 = columns(estates, _SE_PART3, "line 33")
    out["35"] = t33["d"] + t33["f"]
    out["36"] = -(t33["c"] + t33["e"])
    out["37"] = out["35"] + out["36"]
    out["38"], t38 = columns(remics, ("d", "e"), "line 38")
    out["39"] = t38["d"] + t38["e"]
    out["40"] = money(line40, signed=True, what="Schedule E line 40")
    out["41"] = out["26"] + out["32"] + out["37"] + out["39"] + out["40"]
    return {"tax_year": year, **out}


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


FORM6251_KEYS = ("adjustments", "taxes_line2a", "part3_inputs", "child_under_24_rule")


def form1040(year, status, *, form6251=None, **kwargs):
    """Form 1040 (see `_form1040`). With `form6251` (2018-2023), Form 6251 is figured from the
    finished return and its line 11 goes to Schedule 2 (line 1; 2018: line 45).

    `form6251` = {"adjustments": {line: positive amount} for lines 2b-2t and 3 (2b, 2f and 2s are
    subtracted by the form), "taxes_line2a": only when the itemized deduction was entered without
    Schedule A, "part3_inputs": the Part III lines 13, 14, 20, 27 and Schedule D Tax Worksheet
    line 10 when they are refigured for the AMT (otherwise taken from the regular-tax worksheet),
    "child_under_24_rule": True for a 2018-2019 child whose exemption is limited (not built)}.
    """
    first = _form1040(year, status, **kwargs)
    if form6251 is None:
        return first
    from taxora import amt_6251
    data = data_for(year)
    rules = data.get("amt")
    if rules is None:
        raise PriorYearError(f"Form 6251 for {year} is not built; enter the AMT on its line instead.")
    form6251 = dict(form6251)
    if set(form6251) - set(FORM6251_KEYS):
        raise PriorYearError(f"form6251 takes {', '.join(FORM6251_KEYS)}.")
    if form6251.get("child_under_24_rule"):
        if rules["child_rule"]:
            raise PriorYearError(f"The {year} Form 6251 child exemption limit (line 5 instructions) is not built.")
        raise PriorYearError(f"{year} Form 6251 has no child exemption limit.")
    lines, results, roles = first["lines"], first["schedules"], data["roles"]
    spec = data["form1040"]
    status = first["filing_status"]
    amt_number, amt_line = rules["line11_to"]
    if (kwargs.get("schedules") or {}).get(amt_number, {}).get(amt_line) is not None:
        raise PriorYearError(f"Schedule {amt_number} line {amt_line} is figured by Form 6251; do not also enter it.")
    taxable_name, taxable_terms, _ = spec["before_tax"][-1]
    if lines[roles["taxable"]] > 0:
        line1 = lines[roles["taxable"]]
    else:
        line1 = sum(((-1 if t.startswith("-") else 1) * lines.get(t.lstrip("-"), ZERO)
                     for t in taxable_terms.split()), ZERO)
    sa = kwargs.get("schedule_a_result")
    if "taxes_line2a" in form6251:
        if sa is not None or kwargs.get("itemized_deductions") is None:
            raise PriorYearError("Line 2a comes from Schedule A line 7 or the standard deduction; enter it only "
                                 "with an itemized deduction entered without Schedule A.")
        line2a = money(form6251["taxes_line2a"], what="Form 6251 line 2a")
    elif sa is not None:
        line2a = sa["7"]
    elif kwargs.get("itemized_deductions") is not None:
        raise PriorYearError("An itemized deduction entered without Schedule A needs form6251 taxes_line2a.")
    else:
        line2a = lines[roles["deduction"]]
    add_number, add_line = rules["line10_add"]
    sub_number, sub_line = rules["line10_subtract"]
    line10 = lines[roles["tax"]] + results[add_number].get(add_line, ZERO) - results[sub_number].get(sub_line, ZERO)
    if line10 < 0:
        if not rules["line10_floor"]:
            raise PriorYearError("Form 6251 line 10 is below zero.")
        line10 = ZERO
    worksheet = first.get("schedule_d_tax_worksheet")
    qdcgt = first.get("qdcgt")
    gain = qdcgt["3"] if qdcgt else (worksheet["7"] if worksheet else ZERO)
    qualified = lines.get(roles["qualified_dividends"], ZERO)
    part3_inputs = form6251.get("part3_inputs")
    if part3_inputs is None and (qualified or gain or worksheet):
        if worksheet is not None:
            sd = kwargs.get("schedule_d_result")
            part3_inputs = {"line13": worksheet["13"], "line14": sd["19"] if sd else ZERO, "line20": worksheet["14"],
                            "line27": worksheet["21"], "sdtw_line10": worksheet["10"]}
        else:
            part3_inputs = {"line13": qdcgt["4"], "line14": ZERO, "line20": qdcgt["5"], "line27": qdcgt["5"]}
    def text(value):     # amt_6251 takes exact amounts as text
        return f"{cents(D(value)):.2f}" if isinstance(value, (D, int)) else value
    adjustments = {k: text(v) for k, v in (form6251.get("adjustments") or {}).items()}
    try:
        amt = amt_6251.amt_tcja(year, filing_status=status, line1=text(line1), taxes_line2a=text(line2a),
                                other_adjustments=adjustments, regular_tax=text(line10),
                                net_capital_gain=text(gain if part3_inputs else ZERO),
                                qualified_dividends=text(qualified if part3_inputs else ZERO),
                                part3_inputs=part3_inputs and {k: text(v) for k, v in part3_inputs.items()})
    except ValueError as error:
        if isinstance(error, PriorYearError):
            raise
        raise PriorYearError(f"Form 6251: {error}") from None
    line11 = D(amt["line11"])
    if line11:
        schedules = {n: dict(v) for n, v in (kwargs.get("schedules") or {}).items()}
        schedules.setdefault(amt_number, {})[amt_line] = line11
        result = _form1040(year, status, **{**kwargs, "schedules": schedules})
    else:
        result = first
    result["form6251"] = amt
    return result


def _form1040(year, status, *, lines=None, schedules=None, schedule_b_result=None, schedule_c_results=(),
             schedule_se_results=(), boxes=0, dependent=False, earned_income="0",
             spouse_itemizes_or_dual_status=False, itemized_deductions=None, schedule_d=None,
             form8615_not_required=None, unemployment_exclusion_reviewed=False, exemptions=None,
             schedule_a_result=None, schedule_d_result=None, form4952=None, schedule_e_result=None):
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
    if schedule_e_result is not None:
        if schedule_e_result.get("tax_year") != year:
            raise PriorYearError("A Schedule E computed for another year cannot be used.")
        number, key = data["schedule_e"]["to"]
        feed(target_of(number), key, schedule_e_result["41"], "Schedule E line 41")
    if schedule_d_result is not None:
        if schedule_d is not None:
            raise PriorYearError("Give schedule_d_result or the schedule_d figures, not both.")
        if schedule_d_result.get("tax_year") != year or schedule_d_result.get("filing_status") != status:
            raise PriorYearError("A Schedule D computed for another year or filing status cannot be used.")
        number, key = roles["capital_gain"]
        feed(target_of(number), key, schedule_d_result["to_form_1040"], "Schedule D")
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
    if schedule_a_result is not None:
        if itemized_deductions is not None:
            raise PriorYearError("Give Schedule A or the itemized deduction amount, not both.")
        if schedule_a_result.get("tax_year") != year or schedule_a_result.get("filing_status") != status:
            raise PriorYearError("A Schedule A computed for another year or filing status cannot be used.")
        agi_line = spec["before_deduction"][-1][0]
        if schedule_a_result["2"] != lines[agi_line]:
            raise PriorYearError(f"Schedule A line 2 must equal Form 1040 line {agi_line} ({lines[agi_line]}).")
        if schedule_a_result["17"] < standard and not schedule_a_result["18"]:
            raise PriorYearError("Itemized deductions are less than the standard deduction; check Schedule A line 18 "
                                 "(elect_to_itemize) to itemize anyway.")
        lines[roles["deduction"]] = schedule_a_result["17"]
    else:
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
    f4952 = {k: money((form4952 or {}).get(k, 0), what=f"Form 4952 line {k}") for k in ("4e", "4g")}
    if set(form4952 or {}) - {"4e", "4g"}:
        raise PriorYearError("form4952 takes lines 4e and 4g.")
    sdr = schedule_d_result
    if (sdr is not None and sdr["17"] and (sdr["18"] or sdr["19"])) or f4952["4g"]:
        if data.get("schedule_d") is None:
            raise PriorYearError(f"The Schedule D Tax Worksheet for {year} is not built.")
        worksheet = schedule_d_tax_worksheet(year, status, max(ZERO, taxable), qualified, sdr,
                                             form4952_4g=f4952["4g"], form4952_4e=f4952["4e"])
        lines[roles["tax"]] = worksheet["47"] if taxable > 0 else ZERO
        total(spec["after_tax"])
        return {"tax_year": year, "filing_status": status, "lines": lines, "schedules": results,
                "schedule_d_tax_worksheet": worksheet, "return_complete": False,
                "scope": "Form 1040 core only; other forms' amounts are caller-reviewed entries."}
    if sdr is not None:
        gain = min(sdr["15"], sdr["16"]) if sdr["17"] else ZERO
    elif schedule_d is None:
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
    qdcgt = None
    if qualified or gain:
        lines[roles["tax"]] = qualified_dividends_tax(year, status, max(ZERO, taxable), qualified, gain)
        preferred = qualified + gain
        qdcgt = {"1": max(ZERO, taxable), "2": qualified, "3": gain, "4": preferred,
                 "5": max(ZERO, max(ZERO, taxable) - preferred)}
    else:
        lines[roles["tax"]] = tax(year, status, taxable)
    total(spec["after_tax"])
    return {"tax_year": year, "filing_status": status, "lines": lines, "schedules": results,
            **({"qdcgt": qdcgt} if qdcgt else {}), "return_complete": False,
            "scope": "Form 1040 core only; other forms' amounts are caller-reviewed entries."}
