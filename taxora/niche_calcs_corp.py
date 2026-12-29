"""Calculate adapters for corporate, individual and international niche screens (2025).

Each adapter accepts the entry-screen values {field line: text} and the Calculate
answers.  It calls the existing reviewed 2025 engine and returns the engine result
with a ``lines`` mapping for printed line ids where the map makes that safe.
Nothing here decides filing eligibility, qualification or a tax rule: reviewed
facts and lists are supplied as answers (a JSON string is accepted for nested
values) and the engine's own refusals are kept.

Adapter answer keys
-------------------
1120c   engine keyword arguments from form1120c.cooperative_return.  ``income``
        and ``total_assets`` are required (page 1 lines 1c, 2, 5-9, 11-23 are
        read from the screen; line 1c fills line 1a only when the answers give
        no 1a/1b).
1120l   engine keyword arguments from form1120l.life_company_return;
        ``reserves`` is required.  Page 1 income lines 1, 3a, 3b, 5, 7 and
        deduction line 9 are read from the screen.
1120pc  engine keyword arguments from form1120pc.property_casualty_return.
        Page 1 lines are tax/page 1 lines, so all Schedule A/B inputs are
        answers.
1120rei engine keyword arguments from form1120reit.reit_return; ``income``
        and ``source_of_income`` are required.  Page 1 income lines 1-7 and
        deduction line 9 are read from the screen.
1120ric engine keyword arguments from form1120ric.ric_return; ``income`` is
        required.  Page 1 income lines 1-7 and deduction lines 9, 20-22 are
        read from the screen.
4626    determined_previously, fpmg, years, part_ii (form4626.corporate_amt).
3468    one or more sections: part_ii, manufacturing, facility, totals,
        rehabilitation, each a JSON object of that engine function's keyword
        arguments.  A flat part_ii object is also accepted at top level.
4136    request/data: reviewed form4136.compute() input (activities list plus
        review flags).
1118    request/data: reviewed form1118.compute() input.
4970    throwback_distributions, taxable_income_by_year, reviewed_tax_by_year
        (required; JSON); page 1 lines 1, 2, 4, 6 are read from the screen.
4972    Part I answers entire_balance, rolled_over, born_before_1936_qualifies,
        used_before, use_10_year (required yes/no); page 1 lines 6, 8, 9, 11,
        18 are read from the screen.
6198    workpaper: reviewed loss_limitations.calculate() request (JSON) and
        activity_id when more than one activity has a Form 6198 result.
172     estate/trust mode (default): page 1 lines 1, 2, 3, 6, 7, 11, 12, 16,
        17, 23 and optional estate/trust addbacks in answers; or
        workpaper/mode=individual_workpaper: reviewed individual_nol.calculate()
        request.  Page 1 line 1 fills taxable_income when answers omit it.
8082    request: reviewed form8082_aar.prepare() request (JSON), or the request
        itself as the answers object.
8282    original_received, disposed and three yes/no exception answers.
8892    gift_tax_709, gift_tax_709na, gst_709, gst_709na.
8978    request: reviewed form8978.prepare() request (JSON), or the request
        itself as the answers object.

Limits: these are review calculations, not filing admissions.  Nested workpaper
engines keep their documented scope limits; the screen map supplies only the
named printed lines and positional inputs remain answers.
"""
from __future__ import annotations

import json
from decimal import Decimal

from taxora.diagnostics import refuse
from taxora.individual_payroll import digest
from taxora import form_screens


FORM_ENTRIES = {
    "1120c": ("1c", "2", "5", "6", "7", "8", "9", "11", "12", "13", "14", "15", "16", "17",
              "18", "19", "20", "21", "22", "23"),
    "1120l": ("1", "3a", "3b", "5", "7", "9"),
    "1120pc": (),
    "1120rei": ("1", "2", "3", "4", "5", "6", "7", "9"),
    "1120ric": ("1", "2", "3", "4", "5", "6", "7", "9", "20", "21", "22"),
    "4626": (),
    "3468": (),
    "4136": (),
    "1118": (),
    "4970": ("1", "2", "4", "6"),
    "4972": ("6", "8", "9", "11", "18"),
    "6198": (),
    "172": ("1", "2", "3", "6", "7", "11", "12", "16", "17", "23"),
    "8082": (),
    "8282": (),
    "8892": (),
    "8978": (),
}


def _answers(answers, form):
    if answers is None:
        return {}
    if not isinstance(answers, dict):
        raise refuse(form, "Calculate", "Calculate answers must be an object.",
                     "Pass the reviewed answers as a JSON object.")
    return dict(answers)


def _json_value(value, form, label):
    if isinstance(value, str):
        text = value.strip()
        if text[:1] in ("{", "["):
            try:
                return json.loads(text)
            except ValueError:
                raise refuse(form, "Calculate", f"{label} is not valid JSON.",
                             f"Correct the JSON in {label}.") from None
    return value


def _block(answers, key, form, *, required=False):
    if key not in answers or answers.get(key) in (None, ""):
        if required:
            raise refuse(form, "Calculate", f"{label(key)} is required.",
                         f"Enter {label(key)} in the Calculate answers.")
        return None
    value = _json_value(answers[key], form, label(key))
    if not isinstance(value, dict):
        raise refuse(form, "Calculate", f"{label(key)} must be an object.",
                     f"Enter {label(key)} as a JSON object.")
    return dict(value)


def _array(answers, key, form, *, required=False):
    if key not in answers or answers.get(key) in (None, ""):
        if required:
            raise refuse(form, "Calculate", f"{label(key)} is required.",
                         f"Enter {label(key)} in the Calculate answers.")
        return None
    value = _json_value(answers[key], form, label(key))
    if not isinstance(value, list):
        raise refuse(form, "Calculate", f"{label(key)} must be a list.",
                     f"Enter {label(key)} as a JSON list.")
    return value


def _money_text(answers, key, form, default=None):
    value = answers.get(key, default)
    if value is None:
        return None
    return value


def _flag(answers, key, form, *, default=None, required=False):
    if key not in answers or answers.get(key) in (None, ""):
        if default is not None:
            return default
        if required:
            raise refuse(form, "Calculate", f"{label(key)} is required.",
                         f"Answer {label(key)} yes or no.")
        return None
    value = answers[key]
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        low = value.strip().lower()
        if low in ("yes", "true", "1"):
            return True
        if low in ("no", "false", "0"):
            return False
    raise refuse(form, "Calculate", f"{label(key)} must be yes or no.",
                 f"Answer {label(key)} yes or no.")


def label(key):
    return key.replace("_", " ")


def _allowed(answers, allowed, form):
    extra = sorted(set(answers) - set(allowed))
    if extra:
        raise refuse(form, "Calculate", f"Unknown Calculate answer(s): {', '.join(extra)}.",
                     "Remove the unknown answer keys or correct their names.")


def _has_screen_input(entries):
    return any(str(v).strip() for v in (entries or {}).values())


def _text_entry(entries, line):
    value = (entries or {}).get(line)
    if value is None:
        return None
    value = str(value).strip()
    return value or None


def _screen_lines(form, values):
    """Scalar result values that print_from_calc can place without refusing."""
    out = {}
    for key, value in (values or {}).items():
        key = str(key)
        if value is None or isinstance(value, bool) or isinstance(value, (list, dict, tuple, set)):
            continue
        if isinstance(value, Decimal) and value.as_tuple().exponent < -2:
            if not (form_screens.is_text_line(form, key) or form_screens.is_ratio_line(form, key)):
                continue
        out[key] = value
    return out


def _with_lines(raw, form, values):
    result = dict(raw) if isinstance(raw, dict) else {"value": raw}
    result["lines"] = _screen_lines(form, values)
    return result


# ---------------------------------------------------------------------------
# Form 1120-C
# ---------------------------------------------------------------------------

_1120C_ALLOWED = ("income", "deductions", "section_521", "schedule_h", "schedule_c",
                  "other_inclusions", "nol_pre_2018", "nol_post_2017", "total_assets",
                  "schedule_g", "camt", "tax", "credits", "other_taxes", "deferred",
                  "installment_1062", "payments", "penalty")


def form1120c(entries, answers):
    from taxora.form1120c import cooperative_return
    form = "1120-C"
    a = _answers(answers, form)
    _allowed(a, _1120C_ALLOWED, form)
    entries = entries or {}
    if not _has_screen_input(entries) and not a:
        raise refuse(form, "Calculate", "Enter the cooperative's income or reviewed answers.",
                     "Enter the page 1 amounts and the total assets answer.")
    income = _block(a, "income", form) or {}
    deductions = _block(a, "deductions", form) or {}
    one_c = _text_entry(entries, "1c")
    if one_c is not None and "1a" not in income and "1b" not in income:
        income["1a"] = one_c
        income["1b"] = "0"
    for line in ("2", "5", "6", "7", "8", "9"):
        value = _text_entry(entries, line)
        if value is not None:
            income[line] = value
    for number in range(11, 24):
        line = str(number)
        value = _text_entry(entries, line)
        if value is not None:
            deductions[line] = value
    if "total_assets" not in a or a["total_assets"] in (None, ""):
        raise refuse(form, "Calculate", "total assets are required to test the Schedule G filing threshold.",
                     "Enter total_assets in the Calculate answers.")
    kwargs = {"income": income, "deductions": deductions, "total_assets": a["total_assets"]}
    for key in ("section_521",):
        kwargs[key] = _flag(a, key, form, default=False)
    for key in ("schedule_h", "schedule_c", "schedule_g", "tax", "credits", "other_taxes",
                "deferred", "payments"):
        block = _block(a, key, form)
        if block is not None:
            kwargs[key] = block
    for key in ("other_inclusions", "nol_pre_2018", "nol_post_2017", "camt", "installment_1062",
                "penalty"):
        if key in a and a[key] not in (None, ""):
            kwargs[key] = a[key]
    raw = cooperative_return(**kwargs, reviewed=True)
    return _with_lines(raw, "1120c", raw["page1"])


# ---------------------------------------------------------------------------
# Form 1120-L
# ---------------------------------------------------------------------------

_1120L_ALLOWED = ("income", "deductions", "investment", "esop_interest_exclusion", "dividends",
                  "debt_financed_deduction", "other_special", "dividend_limit", "reserves",
                  "tax_exempt_interest", "policy_cash_value_increase", "schedule_g",
                  "nol_pre_2018", "nol_post_2017", "surplus_inclusion", "tax", "camt",
                  "credits", "other_taxes", "deferred", "installment_1062", "payments", "penalty")
_1120L_BLOCKS = ("income", "deductions", "investment", "dividends", "other_special", "reserves",
                 "schedule_g", "tax", "credits", "other_taxes", "deferred", "payments")
_1120L_TEXT = ("esop_interest_exclusion", "debt_financed_deduction", "dividend_limit",
               "tax_exempt_interest", "policy_cash_value_increase", "nol_pre_2018",
               "nol_post_2017", "surplus_inclusion", "camt", "installment_1062", "penalty")


def form1120l(entries, answers):
    from taxora.form1120l import life_company_return
    form = "1120-L"
    a = _answers(answers, form)
    _allowed(a, _1120L_ALLOWED, form)
    entries = entries or {}
    if not _has_screen_input(entries) and not a:
        raise refuse(form, "Calculate", "Enter the life insurance company's income and reserves.",
                     "Enter the page 1 amounts and the reserves answer.")
    kwargs = {}
    for key in _1120L_BLOCKS:
        if key == "reserves":
            kwargs["reserves"] = _block(a, "reserves", form, required=True)
            continue
        block = _block(a, key, form)
        if block is not None:
            kwargs[key] = block
    if "income" not in kwargs:
        kwargs["income"] = {}
    if "deductions" not in kwargs:
        kwargs["deductions"] = {}
    for line in ("1", "3a", "3b", "5", "7"):
        value = _text_entry(entries, line)
        if value is not None:
            kwargs["income"][line] = value
    value = _text_entry(entries, "9")
    if value is not None:
        kwargs["deductions"]["9"] = value
    for key in _1120L_TEXT:
        if key in a and a[key] not in (None, ""):
            kwargs[key] = a[key]
    raw = life_company_return(**kwargs, reviewed=True)
    return _with_lines(raw, "1120l", raw["page1"])


# ---------------------------------------------------------------------------
# Form 1120-PC
# ---------------------------------------------------------------------------

_1120PC_ALLOWED = ("election_831b", "premiums", "losses", "policy_cash_value_increase",
                   "dividends", "dividends_subject", "debt_financed", "section250",
                   "dividend_limit", "interest", "income", "deductions", "section833",
                   "special_accounts_deduction", "nol_carryover", "investment",
                   "investment_deductions", "invested_assets", "tax", "reciprocal_tax", "camt",
                   "credits", "foreign_tax", "phc_tax", "other_taxes", "installment_1062",
                   "payments", "penalty")
_1120PC_BLOCKS = ("premiums", "losses", "dividends", "dividends_subject", "debt_financed",
                  "interest", "income", "deductions", "section833", "investment",
                  "investment_deductions", "invested_assets", "tax", "credits", "other_taxes",
                  "payments")
_1120PC_TEXT = ("policy_cash_value_increase", "section250", "dividend_limit",
                "special_accounts_deduction", "nol_carryover", "reciprocal_tax", "camt",
                "foreign_tax", "phc_tax", "installment_1062", "penalty")


def form1120pc(entries, answers):
    from taxora.form1120pc import property_casualty_return
    form = "1120-PC"
    a = _answers(answers, form)
    _allowed(a, _1120PC_ALLOWED, form)
    if not a:
        raise refuse(form, "Calculate", "Enter the property and casualty company's reviewed Schedule A or B answers.",
                     "Enter the JSON answers required by Form 1120-PC.")
    election = _flag(a, "election_831b", form, default=False)
    kwargs = {"election_831b": election}
    for key in _1120PC_BLOCKS:
        block = _block(a, key, form)
        if block is not None:
            kwargs[key] = block
    if not election and ("premiums" not in kwargs or "losses" not in kwargs):
        raise refuse(form, "Calculate", "Schedule A needs premiums and losses objects.",
                     "Enter premiums and losses in the Calculate answers.")
    if election and not any(k in kwargs for k in ("interest", "investment", "investment_deductions")):
        raise refuse(form, "Calculate", "Schedule B needs the investment income or deduction answers.",
                     "Enter interest, investment or investment_deductions.")
    for key in _1120PC_TEXT:
        if key in a and a[key] not in (None, ""):
            kwargs[key] = a[key]
    raw = property_casualty_return(**kwargs, reviewed=True)
    return _with_lines(raw, "1120pc", raw["page1"])


# ---------------------------------------------------------------------------
# Form 1120-REIT
# ---------------------------------------------------------------------------

_1120REIT_ALLOWED = ("income", "deductions", "dividends", "limited_dividend_deduction",
                     "foreclosure", "source_of_income", "prohibited", "nol_pre_2018",
                     "nol_post_2017", "tax", "credits", "other_taxes", "deferred",
                     "installment_1062", "payments", "penalty")
_1120REIT_BLOCKS = ("income", "deductions", "dividends", "foreclosure", "source_of_income",
                    "prohibited", "tax", "credits", "other_taxes", "payments")
_1120REIT_TEXT = ("limited_dividend_deduction", "nol_pre_2018", "nol_post_2017", "deferred",
                  "installment_1062", "penalty")


def form1120reit(entries, answers):
    from taxora.form1120reit import reit_return
    form = "1120-REIT"
    a = _answers(answers, form)
    _allowed(a, _1120REIT_ALLOWED, form)
    entries = entries or {}
    if not _has_screen_input(entries) and not a:
        raise refuse(form, "Calculate", "Enter the REIT's income and source-of-income answers.",
                     "Enter page 1 income and source_of_income.")
    income = _block(a, "income", form)
    if income is None:
        income = {}
        if not _has_screen_input(entries):
            raise refuse(form, "Calculate", "income is required.",
                         "Enter income in the Calculate answers or on page 1.")
    for line in ("1", "2", "3", "4", "5", "6", "7"):
        value = _text_entry(entries, line)
        if value is not None:
            income[line] = value
    kwargs = {"income": income}
    for key in _1120REIT_BLOCKS:
        if key == "income":
            continue
        block = _block(a, key, form)
        if block is not None:
            kwargs[key] = block
    if "source_of_income" not in kwargs:
        raise refuse(form, "Calculate", "source_of_income is required.",
                     "Enter source_of_income in the Calculate answers.")
    deductions = kwargs.setdefault("deductions", {})
    value = _text_entry(entries, "9")
    if value is not None:
        deductions["9"] = value
    for key in _1120REIT_TEXT:
        if key in a and a[key] not in (None, ""):
            kwargs[key] = a[key]
    raw = reit_return(**kwargs, reviewed=True)
    return _with_lines(raw, "1120rei", raw["part_i"])


# ---------------------------------------------------------------------------
# Form 1120-RIC
# ---------------------------------------------------------------------------

_1120RIC_ALLOWED = ("income", "deductions", "ordinary_dividends", "capital_gain_dividends",
                    "net_capital_gain", "exempt_interest", "tax", "credits", "other_taxes",
                    "deferred", "payments", "penalty")
_1120RIC_BLOCKS = ("income", "deductions", "ordinary_dividends", "capital_gain_dividends",
                   "exempt_interest", "tax", "credits", "other_taxes", "payments")
_1120RIC_TEXT = ("net_capital_gain", "deferred", "penalty")


def form1120ric(entries, answers):
    from taxora.form1120ric import ric_return
    form = "1120-RIC"
    a = _answers(answers, form)
    _allowed(a, _1120RIC_ALLOWED, form)
    entries = entries or {}
    if not _has_screen_input(entries) and not a:
        raise refuse(form, "Calculate", "Enter the RIC's income and related reviewed answers.",
                     "Enter page 1 income or the Calculate answers.")
    income = _block(a, "income", form)
    if income is None:
        if not _has_screen_input(entries):
            raise refuse(form, "Calculate", "income is required.",
                         "Enter income in the Calculate answers or on page 1.")
        income = {}
    for line in ("1", "2", "3", "4", "5", "6", "7"):
        value = _text_entry(entries, line)
        if value is not None:
            income[line] = value
    kwargs = {"income": income}
    for key in _1120RIC_BLOCKS:
        if key == "income":
            continue
        block = _block(a, key, form)
        if block is not None:
            kwargs[key] = block
    deductions = kwargs.setdefault("deductions", {})
    for line in ("9", "20", "21", "22"):
        value = _text_entry(entries, line)
        if value is not None:
            deductions[line] = value
    for key in _1120RIC_TEXT:
        if key in a and a[key] not in (None, ""):
            kwargs[key] = a[key]
    raw = ric_return(**kwargs, reviewed=True)
    return _with_lines(raw, "1120ric", raw["part_i"])


# ---------------------------------------------------------------------------
# Form 4626
# ---------------------------------------------------------------------------

def form4626(entries, answers):
    from taxora.form4626 import corporate_amt
    form = "4626"
    a = _answers(answers, form)
    _allowed(a, ("determined_previously", "fpmg", "years", "part_ii"), form)
    if not a:
        raise refuse(form, "Calculate", "Answer the Part I applicability questions and enter Part II.",
                     "Enter determined_previously, fpmg and the Part I/II answers.")
    determined = _flag(a, "determined_previously", form, required=True)
    fpmg = _flag(a, "fpmg", form, required=True)
    years = _array(a, "years", form, required=not determined)
    part_ii = _block(a, "part_ii", form, required=determined)
    if not determined and years is None:
        raise refuse(form, "Calculate", "Part I years are required.",
                     "Enter one to three preceding years.")
    raw = corporate_amt(determined_previously=determined, fpmg=fpmg, years=years, part_ii=part_ii,
                        reviewed=True)
    values = raw.get("part_ii") or raw.get("part_i") or {}
    return _with_lines(raw, form, values)


# ---------------------------------------------------------------------------
# Form 3468
# ---------------------------------------------------------------------------

_3468_SECTIONS = ("part_ii", "manufacturing", "facility", "totals", "rehabilitation")
_3468_ARGS = {
    "manufacturing": ("advanced_energy", "advanced_energy_rate", "chips", "cooperative_48c",
                      "cooperative_48d"),
    "facility": ("basis", "base_rate", "domestic_rate", "community_rate", "low_income_rate",
                 "capacity_kw", "allocated_kw", "chp_factor", "cap_kw", "cap_per_kw"),
    "totals": ("credits", "bond_fraction", "elective_factor", "cooperative"),
    "rehabilitation": ("expenditures", "certified_historic", "cooperative"),
}


def form3468(entries, answers):
    from taxora import form3468 as engine
    form = "3468"
    a = _answers(answers, form)
    if not a:
        raise refuse(form, "Calculate", "Enter at least one Form 3468 section as JSON answers.",
                     "Give part_ii, manufacturing, facility, totals or rehabilitation.")
    sections = [k for k in _3468_SECTIONS if k in a]
    out = {}
    if sections:
        _allowed(a, sections, form)
        for name in sections:
            block = _block(a, name, form, required=True)
            if not block:
                raise refuse(form, "Calculate", f"{name} cannot be empty.",
                             f"Enter the {name} answers.")
            if name == "part_ii":
                out[name] = engine.part_ii(block, reviewed=True)
            else:
                _allowed(block, _3468_ARGS[name], form)
                out[name] = getattr(engine, name)(**block, reviewed=True)
    else:
        # A flat Part II object is accepted directly.
        out["part_ii"] = engine.part_ii(a, reviewed=True)
    result = {"sections": out}
    if "part_ii" in out:
        result["lines"] = _screen_lines(form, out["part_ii"]["lines"])
    return result


# ---------------------------------------------------------------------------
# Form 4136
# ---------------------------------------------------------------------------

def form4136(entries, answers):
    from taxora.form4136 import compute
    form = "4136"
    a = _answers(answers, form)
    if "request" in a:
        _allowed(a, ("request",), form)
        data = _json_value(a["request"], form, "request")
    elif "data" in a:
        _allowed(a, ("data",), form)
        data = _json_value(a["data"], form, "data")
    else:
        data = a
    if not isinstance(data, dict) or not data:
        raise refuse(form, "Calculate", "Enter the reviewed Form 4136 fuel activity data.",
                     "Give the request object with activities and review answers.")
    if not isinstance(data.get("activities"), list) or not data["activities"]:
        raise refuse(form, "Calculate", "At least one reviewed fuel activity is required.",
                     "Enter the activities list.")
    main, activities = compute(data)
    return {"form": "4136", "main": main, "activities": activities}


# ---------------------------------------------------------------------------
# Form 1118
# ---------------------------------------------------------------------------

def form1118(entries, answers):
    from taxora.form1118 import compute
    form = "1118"
    a = _answers(answers, form)
    if "request" in a:
        _allowed(a, ("request",), form)
        data = _json_value(a["request"], form, "request")
    elif "data" in a:
        _allowed(a, ("data",), form)
        data = _json_value(a["data"], form, "data")
    else:
        data = a
    if not isinstance(data, dict) or not data:
        raise refuse(form, "Calculate", "Enter the reviewed Form 1118 Schedule A and B request.",
                     "Give the request object with categories, Schedule A rows and U.S. tax.")
    if isinstance(data.get("schedule_a_rows"), str):
        data = dict(data)
        data["schedule_a_rows"] = _json_value(data["schedule_a_rows"], form, "schedule_a_rows")
    return compute(data)


# ---------------------------------------------------------------------------
# Form 4970
# ---------------------------------------------------------------------------

_4970_ALLOWED = ("distribution", "pre_age21_exclusion", "trust_tax", "tax_exempt_interest",
                 "throwback_distributions", "taxable_income_by_year", "reviewed_tax_by_year",
                 "tax_year")


def form4970(entries, answers):
    from taxora.form4970 import calculate
    form = "4970"
    a = _answers(answers, form)
    _allowed(a, _4970_ALLOWED, form)
    entries = entries or {}
    if not _has_screen_input(entries) and not a:
        raise refuse(form, "Calculate", "Enter the accumulation distribution and prior-year inputs.",
                     "Enter page 1 lines 1, 2, 4, 6 and the throwback answers.")
    values = {}
    for line, key in (("1", "distribution"), ("2", "pre_age21_exclusion"), ("4", "trust_tax"),
                      ("6", "tax_exempt_interest")):
        value = _text_entry(entries, line) or _money_text(a, key, form)
        if value is not None:
            values[key] = value
    values.setdefault("pre_age21_exclusion", "0")
    values.setdefault("tax_exempt_interest", "0")
    if values.get("distribution") is None or values.get("trust_tax") is None:
        raise refuse(form, "Calculate", "Form 4970 line 1 distribution and line 4 trust tax are required.",
                     "Enter lines 1 and 4 on the screen or in the answers.")
    throwback = _array(a, "throwback_distributions", form, required=True)
    taxable = _block(a, "taxable_income_by_year", form, required=True)
    reviewed_tax = _block(a, "reviewed_tax_by_year", form, required=True)
    if throwback is None or taxable is None or reviewed_tax is None:
        raise refuse(form, "Calculate", "Throwback and reviewed prior-year tax inputs are required.",
                     "Enter throwback_distributions, taxable_income_by_year and reviewed_tax_by_year.")
    kwargs = {"throwback_distributions": throwback, "taxable_income_by_year": taxable,
              "reviewed_tax_by_year": reviewed_tax, "reviewed": True}
    if a.get("tax_year") not in (None, ""):
        try:
            kwargs["tax_year"] = int(a["tax_year"])
        except (TypeError, ValueError):
            raise refuse(form, "Calculate", "tax_year must be 2025 or 2026.",
                         "Enter 2025 or 2026.") from None
    raw = calculate(**values, **kwargs)
    scalar_lines = {k: v for k, v in raw["lines"].items()
                    if not isinstance(v, list) and k not in ("14", "15", "16", "17", "18", "19",
                                                              "20", "21", "22", "23")}
    result = {"schema": raw["schema"], "tax_year": raw["tax_year"],
              "lines": _screen_lines(form, scalar_lines),
              "year_columns": {k: v for k, v in raw["lines"].items() if isinstance(v, list)},
              "schedule_g_line8_candidate": raw["schedule_g_line8_candidate"],
              "reviewed_for_filing": False}
    return result


# ---------------------------------------------------------------------------
# Form 4972
# ---------------------------------------------------------------------------

_4972_FLAGS = ("entire_balance", "rolled_over", "born_before_1936_qualifies", "used_before",
               "use_10_year")
_4972_MONEY = (("6", "capital_gain"), ("8", "ordinary"), ("9", "death_benefit_exclusion"),
               ("11", "annuity_value"), ("18", "estate_tax"))
_4972_ALLOWED = _4972_FLAGS + tuple(k for _, k in _4972_MONEY) + ("tax_year",)


def form4972(entries, answers):
    from taxora.form4972 import figure
    form = "4972"
    a = _answers(answers, form)
    _allowed(a, _4972_ALLOWED, form)
    entries = entries or {}
    if not _has_screen_input(entries) and not a:
        raise refuse(form, "Calculate", "Enter the lump-sum distribution answers and Part II amounts.",
                     "Answer the Part I yes/no questions and enter lines 6, 8, 9, 11 or 18.")
    flags = {key: _flag(a, key, form, required=True) for key in _4972_FLAGS}
    values = {}
    for line, key in _4972_MONEY:
        value = _text_entry(entries, line) or _money_text(a, key, form)
        values[key] = "0" if value is None else value
    tax_year = a.get("tax_year", 2025)
    if tax_year not in (2025, 2026, "2025", "2026"):
        raise refuse(form, "Calculate", "tax_year must be 2025 or 2026.",
                     "Enter 2025 or 2026.")
    raw = figure(**flags, **values, reviewed=True, tax_year=int(tax_year))
    return {"lines": _screen_lines(form, raw["lines"]), "tax_year": raw["tax_year"],
            "sources": raw["sources"]}


# ---------------------------------------------------------------------------
# Form 6198 (reviewed loss-limitation workpaper)
# ---------------------------------------------------------------------------

def form6198(entries, answers):
    from taxora.loss_limitations import calculate
    form = "6198"
    a = _answers(answers, form)
    selection = a.get("activity_id")
    if "workpaper" in a:
        _allowed(a, ("workpaper", "activity_id"), form)
        q = _json_value(a["workpaper"], form, "workpaper")
    elif "schema" in a:
        q = dict(a)
        selection = q.pop("activity_id", selection) if "activity_id" in q else selection
    else:
        q = {}
    if not isinstance(q, dict) or not q:
        raise refuse(form, "Calculate", "Enter the reviewed loss-limitation workpaper request.",
                     "Pass workpaper (the loss_limitations.py request JSON) and activity_id.")
    raw = calculate(q, digest(q))
    activities = raw.get("activities") if isinstance(raw, dict) else None
    if not isinstance(activities, dict) or not activities:
        raise refuse(form, "Calculate", "The workpaper did not return any activities to place on Form 6198.",
                     "Review the loss-limitation workpaper diagnostics.")
    chosen_id = selection
    if chosen_id is None:
        candidates = [key for key, row in activities.items()
                      if isinstance(row, dict) and isinstance(row.get("form6198"), dict)
                      and row.get("form6198")]
        if len(candidates) != 1:
            raise refuse(form, "Calculate", "Give activity_id to choose the Form 6198 activity.",
                         "Supply activity_id when no single activity has a Form 6198 result.")
        chosen_id = candidates[0]
    if chosen_id not in activities or not isinstance(activities[chosen_id], dict):
        raise refuse(form, "Calculate", f"Activity {chosen_id!r} is not in the workpaper result.",
                     "Use an activity_id from the workpaper.")
    form_value = activities[chosen_id].get("form6198")
    if not isinstance(form_value, dict) or not form_value:
        raise refuse(form, "Calculate", "No Form 6198 at-risk limitation result was produced for that activity.",
                     "Choose an activity with a reviewed simplified at-risk computation.")
    return {"lines": _screen_lines(form, form_value), "activity_id": chosen_id,
            "summary": raw.get("summary"), "workpaper": raw}


# ---------------------------------------------------------------------------
# Form 172
# ---------------------------------------------------------------------------

_172_ALLOWED = ("mode", "workpaper", "taxable_income", "charitable_deduction",
                "income_distribution_deduction", "exemption", "nonbusiness_capital_losses",
                "nonbusiness_capital_gains", "nonbusiness_deductions", "nonbusiness_income",
                "business_capital_losses", "business_capital_gains", "schedule_d_net_loss",
                "section_1202_exclusion", "nol_from_other_years")
_172_ENTRY_MAP = (("2", "nonbusiness_capital_losses"), ("3", "nonbusiness_capital_gains"),
                  ("6", "nonbusiness_deductions"), ("7", "nonbusiness_income"),
                  ("11", "business_capital_losses"), ("12", "business_capital_gains"),
                  ("16", "schedule_d_net_loss"), ("17", "section_1202_exclusion"),
                  ("23", "nol_from_other_years"))


def form172(entries, answers):
    from taxora.form1041_nol import form172_part1_estate_trust
    from taxora import individual_nol
    form = "172"
    a = _answers(answers, form)
    entries = entries or {}
    workpaper_mode = ("workpaper" in a or a.get("mode") == "individual_workpaper"
                      or a.get("schema") == "taxora/reviewed-individual-nol/1")
    if workpaper_mode:
        if "workpaper" in a:
            _allowed(a, ("mode", "workpaper"), form)
            q = _json_value(a["workpaper"], form, "workpaper")
        else:
            q = dict(a)
            q.pop("mode", None)
        if not isinstance(q, dict) or not q:
            raise refuse(form, "Calculate", "Enter the reviewed individual NOL workpaper request.",
                         "Pass workpaper (the individual_nol.py request JSON).")
        raw = individual_nol.calculate(q, digest(q))
        candidates = raw.get("line_candidates") or {}
        return {**raw, "lines": _screen_lines(form, candidates)}
    if not _has_screen_input(entries) and not a:
        raise refuse(form, "Calculate", "Enter the Form 172 Part I amounts or a reviewed NOL workpaper.",
                     "Enter the screen amounts; or use mode individual_workpaper with workpaper.")
    _allowed(a, _172_ALLOWED, form)
    kwargs = {}
    if "taxable_income" in a and a["taxable_income"] not in (None, ""):
        kwargs["taxable_income"] = a["taxable_income"]
    for key in ("charitable_deduction", "income_distribution_deduction", "exemption"):
        if key in a and a[key] not in (None, ""):
            kwargs[key] = a[key]
    if "taxable_income" not in kwargs:
        one = _text_entry(entries, "1")
        if one is None:
            raise refuse(form, "Calculate", "Form 172 line 1 taxable income is required.",
                         "Enter line 1 on the screen or taxable_income in the answers.")
        kwargs["taxable_income"] = one
    for line, key in _172_ENTRY_MAP:
        value = _text_entry(entries, line)
        if value is not None:
            kwargs[key] = value
        elif key in a and a[key] not in (None, ""):
            kwargs[key] = a[key]
    raw = form172_part1_estate_trust(**kwargs)
    lines = {k: v for k, v in raw.items() if k != "nol"}
    return {"lines": _screen_lines(form, lines), "nol": raw["nol"]}


# ---------------------------------------------------------------------------
# Form 8082
# ---------------------------------------------------------------------------

def form8082(entries, answers):
    from taxora.form8082_aar import prepare
    form = "8082"
    a = _answers(answers, form)
    if "request" in a:
        _allowed(a, ("request",), form)
        q = _json_value(a["request"], form, "request")
    else:
        q = a
    if not isinstance(q, dict) or not q:
        raise refuse(form, "Calculate", "Enter the reviewed BBA AAR/Form 8082 request.",
                     "Pass request (the form8082_aar.py request JSON).")
    return prepare(q, digest(q))


# ---------------------------------------------------------------------------
# Form 8282
# ---------------------------------------------------------------------------

def form8282(entries, answers):
    from taxora.form8282 import filing_requirement
    form = "8282"
    a = _answers(answers, form)
    _allowed(a, ("original_received", "disposed", "charitable_deduction_property",
                 "value_stated_500_or_less", "consumed_for_exempt_purpose"), form)
    if not a:
        raise refuse(form, "Calculate", "Enter the receipt and disposition dates and the three exception answers.",
                     "Answer the Form 8282 questions.")
    for key in ("original_received", "disposed"):
        if not a.get(key):
            raise refuse(form, "Calculate", f"{label(key)} is required.",
                         f"Enter {label(key)} as YYYY-MM-DD.")
    flags = {key: _flag(a, key, form, required=True)
             for key in ("charitable_deduction_property", "value_stated_500_or_less",
                         "consumed_for_exempt_purpose")}
    return filing_requirement(original_received=a["original_received"], disposed=a["disposed"],
                              reviewed=True, **flags)


# ---------------------------------------------------------------------------
# Form 8892
# ---------------------------------------------------------------------------

_8892_KEYS = ("gift_tax_709", "gift_tax_709na", "gst_709", "gst_709na")


def form8892(entries, answers):
    from taxora.extension_forms import form8892_payment
    form = "8892"
    a = _answers(answers, form)
    _allowed(a, _8892_KEYS, form)
    if not any(k in a and a[k] not in (None, "") for k in _8892_KEYS):
        raise refuse(form, "Calculate", "Enter at least one gift or GST tax amount from Form 709 or 709-NA.",
                     "Enter the line 2-5 amounts in the Calculate answers.")
    kwargs = {k: a[k] for k in _8892_KEYS if k in a and a[k] not in (None, "")}
    return form8892_payment(reviewed=True, **kwargs)


# ---------------------------------------------------------------------------
# Form 8978
# ---------------------------------------------------------------------------

def form8978(entries, answers):
    from taxora.form8978 import prepare
    form = "8978"
    a = _answers(answers, form)
    if "request" in a:
        _allowed(a, ("request",), form)
        q = _json_value(a["request"], form, "request")
    else:
        q = a
    if not isinstance(q, dict) or not q:
        raise refuse(form, "Calculate", "Enter the reviewed Form 8978 request.",
                     "Pass request (the form8978.py request JSON).")
    return prepare(q, digest(q))
