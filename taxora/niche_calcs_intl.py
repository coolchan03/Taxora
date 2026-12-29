"""Calculate adapters for international niche 2025 federal form screens.

Each adapter has the ``form_calcs.Calc.run`` signature
``(entries: dict[str, str], answers: dict) -> dict``. It validates the
screen lines it reads, takes lists and reviewed workpaper requests through
``answers``, and calls the existing 2025 calculation engine. Blank or
incomplete input raises ValueError; nothing here decides filing readiness.
"""
from __future__ import annotations

import datetime
import json
from decimal import Decimal

from taxora.diagnostics import refuse


# ---------------------------------------------------------------------------
# Shared input helpers
# ---------------------------------------------------------------------------

def _json_value(value, label):
    if isinstance(value, str):
        try:
            return json.loads(value)
        except ValueError:
            raise refuse("Niche international", "n/a",
                         f"{label} is not valid JSON.", f"Enter {label} as JSON.") from None
    return value


def _mapping(value, label):
    value = _json_value(value, label)
    if not isinstance(value, dict):
        raise refuse("Niche international", "n/a",
                     f"{label} must be a JSON object.", f"Enter {label} as a JSON object.")
    return value


def _boolean(value, label):
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in ("yes", "true", "1", "y"):
            return True
        if lowered in ("no", "false", "0", "n"):
            return False
    raise refuse("Niche international", "n/a",
                 f"{label} needs a yes or no answer.", f"Answer {label} yes or no.")


def _whole(value, label, *, low=0, high=1000000):
    if isinstance(value, bool):
        raise refuse("Niche international", "n/a",
                     f"{label} must be a whole number.", f"Enter {label} as a whole number.")
    try:
        number = int(value)
    except (TypeError, ValueError):
        raise refuse("Niche international", "n/a",
                     f"{label} must be a whole number.", f"Enter {label} as a whole number.") from None
    if str(number) != str(value).strip() and not isinstance(value, (int,)):
        if not (isinstance(value, str) and value.strip().lstrip("+-").isdigit()):
            raise refuse("Niche international", "n/a",
                         f"{label} must be a whole number.", f"Enter {label} as a whole number.")
    if not low <= number <= high:
        raise refuse("Niche international", "n/a",
                     f"{label} must be from {low} to {high}.", f"Correct {label}.")
    return number


def _given(entries, keys):
    return any(key in (entries or {}) and str((entries or {})[key]).strip() != "" for key in keys)


def _pick(*values):
    for value in values:
        if value is not None:
            return value
    return None


def _worksheet_request(answers, label, *, control=()):
    """A reviewed workpaper request from answers['request'] or the answers object itself."""
    if not isinstance(answers, dict) or not answers:
        raise refuse(label, "n/a", f"Enter the reviewed {label} request in answers.",
                     f"Enter the reviewed {label} JSON request.")
    raw = answers.get("request")
    if raw is None:
        raw = {key: value for key, value in answers.items() if key not in control}
    request = _mapping(raw, f"{label} request")
    if not request:
        raise refuse(label, "n/a", f"The {label} request is empty.",
                     f"Enter the reviewed {label} JSON request.")
    request = dict(request)
    if request.get("reviewed") in (False, "no", "false", "0"):
        raise refuse(label, "reviewed", f"The {label} request is not reviewed.",
                     "Review the request and set reviewed to true.")
    request["reviewed"] = True
    return request


def _workpaper_digest(request):
    from taxora.individual_payroll import digest
    return digest(request)


def _engine_request(answers, label, allowed, required=()):
    """Read a reviewed engine keyword-argument mapping from answers['request'] or answers."""
    if not isinstance(answers, dict) or not answers:
        raise refuse(label, "n/a", f"Enter the {label} inputs in answers.",
                     f"Enter the {label} reviewed inputs.")
    raw = answers.get("request") if "request" in answers else answers
    request = dict(_mapping(raw, f"{label} inputs"))
    unknown = set(request) - set(allowed)
    if unknown:
        raise refuse(label, "n/a",
                     f"Unknown {label} input key(s): {', '.join(sorted(unknown))}.",
                     "Use the input keys this form supports.")
    missing = [key for key in required if key not in request]
    if missing:
        raise refuse(label, "n/a",
                     f"Missing {label} input(s): {', '.join(missing)}.",
                     "Supply every required input key.")
    return request


# ---------------------------------------------------------------------------
# Form 1040-NR and its schedules
# ---------------------------------------------------------------------------

_1040NR_INCOME = ("1a", "1b", "1c", "1d", "1e", "1f", "1g", "1h", "2b", "3b", "4b", "5b", "7a", "8", "10")
_1040NR_LINES = ("12", "13a", "13c", "17", "19", "20", "23b", "23c", "25a", "25b", "25c", "25e",
                 "25f", "25g", "26", "28", "29", "30", "31")


def form1040nr(entries, answers):
    from taxora.form1040nr_chain import compute_income
    from taxora.form1040nr_return import schedule_nec, tax_lines
    from taxora.form1040nr_schedule_a import schedule_a
    from taxora.form1040nr_schedule_p import schedule_p

    entries = entries or {}
    answers = answers or {}
    if not isinstance(entries, dict) or not isinstance(answers, dict):
        raise refuse("Form 1040NR", "n/a", "Form 1040-NR inputs are invalid.", "Re-enter the form.")
    if not (_given(entries, _1040NR_INCOME) or _given(entries, _1040NR_LINES)):
        raise refuse("Form 1040NR", "n/a", "Enter the Form 1040-NR income and tax lines first.",
                     "Enter at least the income lines, then calculate.")
    filing_status = answers.get("filing_status")
    if not isinstance(filing_status, str) or not filing_status.strip():
        raise refuse("Form 1040NR", "n/a", "Choose filing_status for Form 1040-NR.",
                     "Answer filing_status with single, mfs or qss.")
    eci_split = answers.get("eci_split")
    if eci_split is None:
        raise refuse("Form 1040NR", "n/a",
                     "Supply answers['eci_split'] with the effectively connected portion of each "
                     "income item.",
                     "Give taxable_interest, ordinary_dividends, ira_taxable, pensions_taxable, "
                     "capital_gain and schedule1_line8 in eci_split.")
    eci_split = _mapping(eci_split, "Form 1040-NR eci_split")

    schedule_oi = answers.get("schedule_oi")
    if schedule_oi is not None:
        schedule_oi = _mapping(schedule_oi, "Form 1040-NR schedule_oi")
    schedule_p_result = answers.get("schedule_p")
    if schedule_p_result is None and isinstance(answers.get("schedule_p_inputs"), dict):
        p_in = _mapping(answers["schedule_p_inputs"], "Form 1040-NR schedule_p_inputs")
        schedule_p_result = schedule_p(part1_rows=p_in.get("part1_rows"),
                                       part2_interests=p_in.get("part2_interests"), reviewed=True)
    elif schedule_p_result is not None:
        schedule_p_result = _mapping(schedule_p_result, "Form 1040-NR schedule_p")
    schedule_p_inputs = answers.get("schedule_p_inputs")
    if schedule_p_inputs is not None:
        schedule_p_inputs = _mapping(schedule_p_inputs, "Form 1040-NR schedule_p_inputs")

    nec = answers.get("nec")
    if nec is None and isinstance(answers.get("nec_inputs"), dict):
        nec_in = _mapping(answers["nec_inputs"], "Form 1040-NR nec_inputs")
        nec = schedule_nec(
            rows=_mapping(nec_in["rows"], "Schedule NEC rows") if nec_in.get("rows") is not None else None,
            column_d_rate=nec_in.get("column_d_rate"),
            social_security_benefits=nec_in.get("social_security_benefits", "0.00"),
            canada_gambling=_mapping(nec_in["canada_gambling"], "Schedule NEC canada_gambling")
            if nec_in.get("canada_gambling") is not None else None,
            capital_rows=_json_value(nec_in["capital_rows"], "Schedule NEC capital_rows")
            if nec_in.get("capital_rows") is not None else None,
            days_in_us=nec_in.get("days_in_us"),
            schedule_oi=nec_in.get("schedule_oi"),
        )
    elif nec is not None:
        nec = _mapping(nec, "Form 1040-NR nec")

    if _given(entries, ("1k",)):
        treaty = entries["1k"]
    else:
        treaty = None if schedule_oi is not None else "0"
    income = compute_income(
        w2_wages=entries.get("1a"), household_wages=entries.get("1b"),
        unreported_tips=entries.get("1c"), medicaid_waiver=entries.get("1d"),
        dependent_care=entries.get("1e"), adoption_benefits=entries.get("1f"),
        form_8919_wages=entries.get("1g"), other_earned=entries.get("1h"),
        treaty_exempt_1k=treaty, reserved_line_6="0",
        taxable_interest=entries.get("2b"), ordinary_dividends=entries.get("3b"),
        ira_taxable=entries.get("4b"), pensions_taxable=entries.get("5b"),
        capital_gain=entries.get("7a"), schedule1_line8=entries.get("8"),
        adjustments_line10=entries.get("10"), eci_split=eci_split,
        qualified_dividends_3a=entries.get("3a") if _given(entries, ("3a",)) else None,
        schedule_oi=schedule_oi, schedule_p=schedule_p_result,
        schedule_p_inputs=schedule_p_inputs,
    )

    schedule_a_result = answers.get("schedule_a")
    if schedule_a_result is None and isinstance(answers.get("schedule_a_inputs"), dict):
        a_in = _mapping(answers["schedule_a_inputs"], "Schedule A (Form 1040-NR) inputs")
        schedule_a_result = schedule_a(
            filing_status=filing_status, line11b=income["11a"],
            entries=_mapping(a_in.get("entries", {}), "Schedule A entries"),
            other_items=tuple(tuple(item) for item in _json_value(a_in.get("other_items", []),
                                                                    "Schedule A other_items")),
            reviewed=True)
    elif schedule_a_result is not None:
        schedule_a_result = _mapping(schedule_a_result, "Schedule A (Form 1040-NR) result")

    eci_cg = answers.get("eci_net_capital_gain")
    if eci_cg is None:
        p_lines = income.get("schedule_p_lines") or {}
        eci_cg = str(p_lines["net_capital_gain"]) if "net_capital_gain" in p_lines else "0.00"
    tax = tax_lines(
        income=income, filing_status=filing_status,
        lines={key: entries[key] for key in _1040NR_LINES if key in entries},
        nec=nec, eci_qualified_dividends=answers.get("eci_qualified_dividends", "0.00"),
        eci_net_capital_gain=eci_cg, line35a=answers.get("line35a", "0.00"),
        line36=answers.get("line36", "0.00"), schedule_a=schedule_a_result,
        india_student=_boolean(answers.get("india_student", False), "india_student"),
    )
    printed = {key: income[key] for key in ("1a", "1b", "1c", "1d", "1e", "1f", "1g", "1h",
                                            "1k", "1z", "9", "10", "11a", "11b") if key in income}
    printed.update({key: value for key, value in tax.items() if key in _1040NR_LINES or
                    key in ("11b", "14", "15", "16", "18", "21", "22", "23a", "23d", "24", "25d",
                            "32", "33", "34", "35a", "36", "37")})
    if "16_method" in tax:
        printed["16_method"] = tax["16_method"]
    return printed


def form1040nra(entries, answers):
    from taxora.form1040nr_schedule_a import schedule_a

    entries = entries or {}
    answers = answers or {}
    if not _given(entries, ("1a", "2", "3", "4", "6")):
        raise refuse("Form 1040NRA", "n/a", "Enter the Schedule A (Form 1040-NR) lines first.",
                     "Enter lines 1a, 2, 3, 4 and 6, then calculate.")
    status = answers.get("filing_status")
    line11b = answers.get("line11b")
    if status is None or line11b is None:
        raise refuse("Form 1040NRA", "n/a",
                     "Supply answers filing_status and line11b (Form 1040-NR line 11b).",
                     "Answer filing_status and line11b.")
    other = _json_value(answers.get("other_items", []), "Schedule A other_items")
    if not isinstance(other, (list, tuple)):
        raise refuse("Form 1040NRA", "n/a", "other_items must be a list of [label, amount] pairs.",
                     "Give other_items as a JSON list of [label, amount] pairs.")
    pairs = []
    for item in other:
        if not isinstance(item, (list, tuple)) or len(item) != 2:
            raise refuse("Form 1040NRA", "7", "Each other item must be [label, amount].",
                         "Give each line 7 item as a two-item list.")
        pairs.append((item[0], item[1]))
    return schedule_a(filing_status=status, line11b=line11b,
                      entries={key: entries[key] for key in ("1a", "2", "3", "4", "6")
                               if key in entries},
                      other_items=tuple(pairs), reviewed=True)


def form1040nrn(entries, answers):
    from taxora.form1040nr_return import schedule_nec

    answers = answers or {}
    if not isinstance(answers, dict):
        raise refuse("Form 1040NRN", "n/a", "Schedule NEC inputs are invalid.", "Re-enter the schedule.")
    rows = _mapping(answers["rows"], "Schedule NEC rows") if answers.get("rows") is not None else None
    ss = answers.get("social_security_benefits")
    capital_rows = _json_value(answers["capital_rows"], "Schedule NEC capital_rows") \
        if answers.get("capital_rows") is not None else None
    canada = _mapping(answers["canada_gambling"], "Schedule NEC canada_gambling") \
        if answers.get("canada_gambling") is not None else None
    oi = _mapping(answers["schedule_oi"], "Schedule NEC schedule_oi") \
        if answers.get("schedule_oi") is not None else None
    if not any(value is not None and value != "" for value in
               (rows, ss, capital_rows, canada, oi, answers.get("column_d_rate"),
                answers.get("days_in_us"))):
        raise refuse("Form 1040NRN", "n/a",
                     "Enter Schedule NEC inputs in answers (rows, social security, capital rows or Schedule OI).",
                     "Supply the Schedule NEC JSON inputs, then calculate.")
    result = schedule_nec(
        rows=rows, column_d_rate=answers.get("column_d_rate"),
        social_security_benefits=ss if ss is not None else "0.00",
        canada_gambling=canada, capital_rows=capital_rows,
        days_in_us=answers.get("days_in_us"), schedule_oi=oi)
    lines = {"15": result["15"], "18": result["18"]}
    return {"lines": lines, "details": result}


def _oi_date_pair(value):
    if isinstance(value, (list, tuple)) and len(value) == 2:
        try:
            return tuple(datetime.date.fromisoformat(str(item)) for item in value)
        except ValueError:
            pass
    raise refuse("Form 1040NRO", "G", "Each stay must be [entered, departed] as YYYY-MM-DD dates.",
                 "Enter each stay's two dates.")


def form1040nro(entries, answers):
    from taxora.form1040nr_schedule_oi import schedule_oi

    answers = answers or {}
    if not isinstance(answers, dict) or not answers:
        raise refuse("Form 1040NRO", "n/a", "Enter Schedule OI answers, stays, days and treaty rows.",
                     "Supply the Schedule OI JSON answers, then calculate.")
    oi_answers = answers.get("answers")
    if oi_answers is None:
        raise refuse("Form 1040NRO", "n/a", "Supply answers['answers'] for Schedule OI items A-M.",
                     "Give the Schedule OI item answers as a JSON object in answers['answers'].")
    oi_answers = _mapping(oi_answers, "Schedule OI answers")
    raw_stays = answers.get("stays")
    if isinstance(raw_stays, str):
        stays = raw_stays.strip().lower()
    elif isinstance(raw_stays, (list, tuple)):
        stays = [_oi_date_pair(pair) for pair in raw_stays]
    else:
        stays = raw_stays
    raw_days = answers.get("days_present")
    if raw_days is None:
        raise refuse("Form 1040NRO", "H", "Supply answers['days_present'] for 2023, 2024 and 2025.",
                     "Give the three day counts.")
    raw_days = _mapping(raw_days, "Schedule OI days_present")
    days_present = {int(year): _whole(count, f"{year} days present", high=366)
                    for year, count in raw_days.items()}
    raw_treaty = _json_value(answers.get("treaty_rows", []), "Schedule OI treaty_rows")
    if not isinstance(raw_treaty, (list, tuple)):
        raise refuse("Form 1040NRO", "L", "treaty_rows must be a list.",
                     "Give treaty_rows as a JSON list.")
    treaty_rows = []
    for row in raw_treaty:
        row = dict(_mapping(row, "Schedule OI treaty row"))
        if "months" in row:
            row["months"] = _whole(row["months"], "Treaty months", high=12)
        treaty_rows.append(row)
    return schedule_oi(answers=oi_answers, stays=stays, days_present=days_present,
                       treaty_rows=treaty_rows, m1=_boolean(answers.get("m1", False), "m1"),
                       m2=_boolean(answers.get("m2", False), "m2"), reviewed=True)


def form1040nrp(entries, answers):
    from taxora.form1040nr_schedule_p import schedule_p

    answers = answers or {}
    if not isinstance(answers, dict) or not answers:
        raise refuse("Form 1040NRP", "n/a", "Enter Schedule P Part I rows and Part II interests.",
                     "Supply part1_rows and part2_interests in answers.")
    rows = _json_value(answers.get("part1_rows"), "Schedule P part1_rows")
    if not isinstance(rows, (list, tuple)) or not rows:
        raise refuse("Form 1040NRP", "n/a", "part1_rows must list one to four Part I rows.",
                     "Give the Part I rows as a JSON list.")
    interests = answers.get("part2_interests")
    if interests is not None:
        interests = _json_value(interests, "Schedule P part2_interests")
        if not isinstance(interests, (list, tuple)):
            raise refuse("Form 1040NRP", "n/a", "part2_interests must be a list.",
                         "Give Part II interests as a JSON list.")
    return schedule_p(part1_rows=list(rows), part2_interests=interests, reviewed=True)


# ---------------------------------------------------------------------------
# Forms 8804, 8804 Schedule A, and 8805
# ---------------------------------------------------------------------------

def form8804(entries, answers):
    from taxora.form8804 import calculate

    request = _worksheet_request(answers, "Form 8804")
    return calculate(request, _workpaper_digest(request))


def form8804sa(entries, answers):
    from taxora.form8804_schedule_a import annualized, calculate

    request = _worksheet_request(answers, "Schedule A (Form 8804)",
                                 control=("annualized", "method"))
    use_annual = answers.get("annualized")
    if isinstance(use_annual, str):
        use_annual = use_annual.strip().lower() in ("yes", "true", "1")
    if use_annual is None:
        use_annual = "annualization_option" in request or "periods" in request
    digest = _workpaper_digest(request)
    if use_annual:
        result = dict(annualized(request, digest))
        result["line_43_amounts"] = result.pop("line_43")
        return {**result, "lines": {}}
    result = calculate(request, digest)
    lines = {"1": result.get("line_1")}
    if result.get("line_2") is not None:
        lines["2"] = result["line_2"]
    if "line_3" in result:
        lines["3"] = result["line_3"]
    if "line_65_penalty" in result:
        lines["65"] = result["line_65_penalty"]
    return {**result, "lines": {key: value for key, value in lines.items() if value is not None}}


def form8805(entries, answers):
    from taxora.form8804 import calculate as form8804_calculate
    from taxora.form8805_print import statements

    if not isinstance(answers, dict) or not answers:
        raise refuse("Form 8805", "n/a",
                     "Supply the Form 8804 request, partnership identity and partner identity in answers.",
                     "Give request, partnership and partners, then calculate.")
    if answers.get("request") is None:
        raise refuse("Form 8805", "n/a",
                     "Supply answers['request'] (the reviewed Form 8804 request).",
                     "Give the Form 8804 request under request.")
    request = _worksheet_request(answers, "Form 8805")
    partnership = _mapping(answers.get("partnership"), "Form 8805 partnership")
    partners = _json_value(answers.get("partners"), "Form 8805 partners")
    if not isinstance(partners, (list, tuple)) or not partners:
        raise refuse("Form 8805", "n/a", "Supply partners as a nonempty list of identity objects.",
                     "Give the partner identity for each Form 8804 partner.")
    result = form8804_calculate(request, _workpaper_digest(request))
    return statements(result, partnership, list(partners))


# ---------------------------------------------------------------------------
# Form 8621
# ---------------------------------------------------------------------------

def form8621(entries, answers):
    from taxora.form8621 import mark_to_market, qef, section_1291

    entries = entries or {}
    answers = answers or {}
    if not isinstance(entries, dict) or not isinstance(answers, dict):
        raise refuse("Form 8621", "n/a", "Form 8621 inputs are invalid.", "Re-enter the form.")
    method = answers.get("method")
    if method is None:
        qef_used = _given(entries, ("6a", "6b", "7a", "7b", "8b", "8c"))
        mtm_used = _given(entries, ("10a", "10b", "11", "13a", "13b", "14a"))
        s1291_used = _given(entries, ("15a", "15f"))
        used = sum((qef_used, mtm_used, s1291_used))
        if used > 1:
            raise refuse("Form 8621", "n/a",
                         "Entries cover more than one Form 8621 part; say method in answers.",
                         "Set method to qef, mark_to_market or section_1291.")
        if qef_used:
            method = "qef"
        elif mtm_used:
            method = "mark_to_market"
        elif s1291_used:
            method = "section_1291"
    if method not in ("qef", "mark_to_market", "section_1291"):
        raise refuse("Form 8621", "n/a",
                     "Enter Form 8621 lines or choose method (qef, mark_to_market or section_1291).",
                     "Enter the applicable part, then calculate.")

    if method == "qef":
        ordinary = _pick(entries.get("6a"), answers.get("ordinary"))
        capital_gain = _pick(entries.get("7a"), answers.get("capital_gain"))
        if ordinary is None or capital_gain is None:
            raise refuse("Form 8621", "6a", "QEF needs ordinary earnings (6a) and net capital gain (7a).",
                         "Enter lines 6a and 7a.")
        return qef(ordinary=ordinary, capital_gain=capital_gain, reviewed=True,
                   ordinary_951=_pick(entries.get("6b"), answers.get("ordinary_951"), "0"),
                   capital_951=_pick(entries.get("7b"), answers.get("capital_951"), "0"),
                   distributions=_pick(entries.get("8b"), answers.get("distributions"), "0"),
                   transferred=_pick(entries.get("8c"), answers.get("transferred"), "0"))

    if method == "mark_to_market":
        disposed = answers.get("disposed")
        if disposed is None:
            disposed = _given(entries, ("13a", "13b", "14a"))
        else:
            disposed = _boolean(disposed, "disposed")
        if disposed:
            value = _pick(entries.get("13a"), answers.get("value"))
            basis = _pick(entries.get("13b"), answers.get("basis"))
            unreversed = _pick(entries.get("14a"), answers.get("unreversed_inclusions"))
            missing = [name for name, val in (("value (13a)", value), ("basis (13b)", basis),
                                              ("unreversed inclusions (14a)", unreversed)) if val is None]
        else:
            value = _pick(entries.get("10a"), answers.get("value"))
            basis = _pick(entries.get("10b"), answers.get("basis"))
            unreversed = _pick(entries.get("11"), answers.get("unreversed_inclusions"))
            missing = [name for name, val in (("value (10a)", value), ("basis (10b)", basis),
                                              ("unreversed inclusions (11)", unreversed)) if val is None]
        if missing:
            raise refuse("Form 8621", "10a", "Mark-to-market needs " + ", ".join(missing) + ".",
                         "Enter the fair market value, basis and unreversed inclusions.")
        return mark_to_market(value=value, basis=basis, unreversed_inclusions=unreversed,
                              reviewed=True, disposed=disposed)

    holding_start = answers.get("holding_start")
    event_date = answers.get("event_date")
    first_year = answers.get("first_pfic_year")
    if holding_start is None or event_date is None or first_year is None:
        raise refuse("Form 8621", "16a",
                     "Section 1291 needs holding_start, event_date and first_pfic_year in answers.",
                     "Supply the three dates/year answers.")
    prior = answers.get("prior_distributions", [])
    prior = _json_value(prior, "prior_distributions")
    if not isinstance(prior, (list, tuple)):
        raise refuse("Form 8621", "15b", "prior_distributions must be a list.",
                     "Give the preceding year totals as a JSON list.")
    foreign = answers.get("foreign_taxes")
    if foreign is not None:
        foreign = {int(year): value for year, value in
                   _mapping(foreign, "foreign_taxes").items()}
    interest = answers.get("interest")
    if interest is not None:
        interest = {int(year): value for year, value in
                    _mapping(interest, "interest").items()}
    return section_1291(holding_start=holding_start, event_date=event_date,
                        first_pfic_year=_whole(first_year, "first_pfic_year", low=1980, high=2025),
                        reviewed=True,
                        distributions=_pick(entries.get("15a"), answers.get("distributions"), "0"),
                        prior_distributions=list(prior),
                        gain=_pick(entries.get("15f"), answers.get("gain"), "0"),
                        foreign_taxes=foreign, interest=interest)


# ---------------------------------------------------------------------------
# Forms 8840, 8843 and 8854
# ---------------------------------------------------------------------------

def form8840(entries, answers):
    from taxora.form8840 import closer_connection

    if not isinstance(answers, dict) or not answers:
        raise refuse("Form 8840", "n/a", "Enter the 2023-2025 day counts and line 6-8 answers.",
                     "Supply days_2025, days_2024, days_2023 and the three yes/no answers.")
    needed = ("days_2025", "days_2024", "days_2023", "green_card_or_application",
              "foreign_tax_home", "closer_connection_reviewed")
    missing = [key for key in needed if key not in answers]
    if missing:
        raise refuse("Form 8840", "n/a", "Missing Form 8840 answers: " + ", ".join(missing) + ".",
                     "Answer every listed item for the closer connection test.")
    return closer_connection(
        days_2025=_whole(answers["days_2025"], "days_2025", high=365),
        days_2024=_whole(answers["days_2024"], "days_2024", high=366),
        days_2023=_whole(answers["days_2023"], "days_2023", high=365),
        green_card_or_application=_boolean(answers["green_card_or_application"], "line 6"),
        foreign_tax_home=_boolean(answers["foreign_tax_home"], "line 7"),
        closer_connection_reviewed=_boolean(answers["closer_connection_reviewed"], "line 8"),
        reviewed=True)


def form8843(entries, answers):
    from taxora.form8843 import statement

    if not isinstance(answers, dict) or not answers:
        raise refuse("Form 8843", "n/a", "Enter the category, days present and excluded days.",
                     "Supply category, days_2025 and excluded_days in answers.")
    missing = [key for key in ("category", "days_2025", "excluded_days") if key not in answers]
    if missing:
        raise refuse("Form 8843", "n/a", "Missing Form 8843 answers: " + ", ".join(missing) + ".",
                     "Answer category, days_2025 and excluded_days.")
    return statement(
        category=answers["category"],
        days_2025=_whole(answers["days_2025"], "days_2025", high=365),
        excluded_days=_whole(answers["excluded_days"], "excluded_days", high=365),
        reviewed=True,
        exempt_years_prior=_whole(answers.get("exempt_years_prior", 0), "exempt_years_prior", high=200),
        exception_met=_boolean(answers.get("exception_met", False), "exception_met"),
        applied_for_residence=_boolean(answers.get("applied_for_residence", False),
                                       "applied_for_residence"))


def form8854(entries, answers):
    from taxora.form8854_covered import covered_expatriate

    entries = entries or {}
    answers = answers or {}
    if not isinstance(answers, dict):
        raise refuse("Form 8854", "n/a", "Form 8854 inputs are invalid.", "Re-enter the form.")
    net_worth = answers.get("net_worth")
    if net_worth is None and _given(entries, ("25",)):
        net_worth = entries["25"]
    taxes = answers.get("net_tax_5_years")
    taxes = _json_value(taxes, "net_tax_5_years")
    needed = {"expatriation_date": answers.get("expatriation_date"),
              "net_tax_5_years": taxes, "net_worth": net_worth,
              "certifies_compliance": answers.get("certifies_compliance")}
    missing = [key for key, value in needed.items() if value is None]
    if missing:
        raise refuse("Form 8854", "n/a", "Missing Form 8854 answers: " + ", ".join(missing) + ".",
                     "Supply the expatriation date, five years of net tax, net worth and certification.")
    return covered_expatriate(
        expatriation_date=answers["expatriation_date"], net_tax_5_years=taxes, net_worth=net_worth,
        certifies_compliance=_boolean(answers["certifies_compliance"], "certifies_compliance"),
        dual_citizen_or_minor_exception=_boolean(
            answers.get("dual_citizen_or_minor_exception", False), "dual_citizen_or_minor_exception"),
        reviewed=True)


# ---------------------------------------------------------------------------
# Forms 5471 and 8865
# ---------------------------------------------------------------------------

_5471_C_KEYS = ("1a", "1b", "2", "4", "5", "6a", "6b", "7", "8a", "8b", "9", "11", "12a", "12b",
                "13", "14", "15", "16", "17", "20", "21a", "21b", "23a", "23b", "23c")
_5471_F_KEYS = ("1", "2a", "2b", "3", "4", "5", "6", "7", "8", "9a", "9b", "10a", "10b", "11",
                "12a", "12b", "12c", "12d", "13", "15", "16", "17", "18", "19", "20a", "20b",
                "21", "22", "23")
_5471_CATEGORY_FLAGS = ("officer_or_director", "us_person_reportable_acquisition",
                        "section_953c_or_became_us_person", "sfc_last_day", "cfc_last_day",
                        "foreign_controlled", "owns_958a_stock", "related")


def form5471(entries, answers):
    from taxora.form5471 import categories, schedule_c, schedule_f

    entries = entries or {}
    answers = answers or {}
    if not isinstance(entries, dict) or not isinstance(answers, dict):
        raise refuse("Form 5471", "n/a", "Form 5471 inputs are invalid.", "Re-enter the form.")
    method = answers.get("method")
    if method is None:
        c_used = _given(entries, _5471_C_KEYS)
        f_used = _given(entries, _5471_F_KEYS)
        if c_used and f_used:
            raise refuse("Form 5471", "n/a",
                         "Entries cover both Schedule C and Schedule F; choose method in answers.",
                         "Set method to schedule_c, schedule_f or categories.")
        if c_used:
            method = "schedule_c"
        elif f_used:
            method = "schedule_f"
        else:
            method = "categories"

    if method == "categories":
        needed = ("held_after", "held_before", "acquired_alone", "control_percent")
        missing = [key for key in needed if answers.get(key) is None]
        if missing:
            raise refuse("Form 5471", "n/a",
                         "Enter stock percentage answers: " + ", ".join(missing) + ".",
                         "Supply the four percentage inputs for the filer category test.")
        return categories(
            held_after=answers["held_after"], held_before=answers["held_before"],
            acquired_alone=answers["acquired_alone"], control_percent=answers["control_percent"],
            **{flag: _boolean(answers.get(flag, False), flag) for flag in _5471_CATEGORY_FLAGS},
            reviewed=True)

    if method not in ("schedule_c", "schedule_f"):
        raise refuse("Form 5471", "n/a", "Unknown Form 5471 method.",
                     "Use categories, schedule_c or schedule_f.")
    allowed = set(_5471_C_KEYS if method == "schedule_c" else _5471_F_KEYS)
    given = answers.get("entries")
    if given is not None:
        given = _mapping(given, "Form 5471 schedule entries")
        unknown = set(given) - allowed
        if unknown:
            raise refuse("Form 5471", "n/a",
                         "Unknown line(s) for this schedule: " + ", ".join(sorted(unknown)) + ".",
                         "Remove lines that are not entries on the selected schedule.")
    else:
        given = {key: value for key, value in entries.items() if key in allowed}
    if not _given(given, allowed):
        raise refuse("Form 5471", "n/a",
                     "Enter the schedule lines or supply answers['entries'] first.",
                     "Enter at least one line of the selected schedule.")
    if method == "schedule_c":
        result = schedule_c(given, reviewed=True)
        safe = ("6a", "6b", "8a", "8b", "9", "20", "23a", "23b", "23c")
        return {"schedule_c": result,
                "lines": {key: result["lines"][key] for key in safe if key in result["lines"]}}
    result = schedule_f(given, reviewed=True)
    safe = ("1", "2a", "2b", "8", "9a", "9b", "21", "23")
    return {"schedule_f": result,
            "lines": {key: result["lines"][key] for key in safe if key in result["lines"]}}


_8865_CATEGORY_KEYS = ("interest", "us_ten_percent_total", "interest_after_contribution",
                       "value_contributed_12_months", "direct_before", "direct_after")
_8865_CATEGORY_FLAGS = ("another_category1_filer", "contributed_section_721")
_8865_B_KEYS = ("1a", "1b", "2", "4", "5", "6", "7", "9", "10", "11", "12", "13", "14", "15",
                "16a", "16b", "17", "18", "19", "20")
_8865_M1_KEYS = ("1", "2", "3", "4", "6", "7")
_8865_M2_KEYS = ("1", "2a", "2b", "3", "4", "6a", "6b", "7")


def form8865(entries, answers):
    from taxora.form8865 import categories, schedule_b, schedule_n, schedules_m

    entries = entries or {}
    answers = answers or {}
    if not isinstance(entries, dict) or not isinstance(answers, dict):
        raise refuse("Form 8865", "n/a", "Form 8865 inputs are invalid.", "Re-enter the form.")
    method = answers.get("method")
    if method is None:
        if _given(entries, _8865_B_KEYS):
            method = "schedule_b"
        elif "m1" in answers or "m2" in answers:
            method = "schedules_m"
        elif "columns" in answers:
            method = "schedule_n"
        elif any(key in answers for key in _8865_CATEGORY_KEYS):
            method = "categories"
    if method not in ("categories", "schedule_b", "schedules_m", "schedule_n"):
        raise refuse("Form 8865", "n/a",
                     "Enter Form 8865 entries or choose method (categories, schedule_b, "
                     "schedules_m or schedule_n) in answers.",
                     "Supply the Form 8865 applicable-schedule inputs.")

    if method == "categories":
        missing = [key for key in _8865_CATEGORY_KEYS if answers.get(key) is None]
        if missing:
            raise refuse("Form 8865", "n/a",
                         "Missing Form 8865 category answers: " + ", ".join(missing) + ".",
                         "Supply the interest percentages and contribution answers.")
        kwargs = {flag: _boolean(answers.get(flag, False), flag) for flag in _8865_CATEGORY_FLAGS}
        if answers.get("direct_at_last_event") is not None:
            kwargs["direct_at_last_event"] = answers["direct_at_last_event"]
        return categories(
            interest=answers["interest"], us_ten_percent_total=answers["us_ten_percent_total"],
            interest_after_contribution=answers["interest_after_contribution"],
            value_contributed_12_months=answers["value_contributed_12_months"],
            direct_before=answers["direct_before"], direct_after=answers["direct_after"],
            reviewed=True, **kwargs)

    if method == "schedule_b":
        given = answers.get("entries")
        if given is not None:
            given = _mapping(given, "Form 8865 Schedule B entries")
            unknown = set(given) - set(_8865_B_KEYS)
            if unknown:
                raise refuse("Form 8865", "n/a",
                             "Unknown Schedule B line(s): " + ", ".join(sorted(unknown)) + ".",
                             "Remove lines that are not Schedule B entries.")
        else:
            given = {key: value for key, value in entries.items() if key in _8865_B_KEYS}
        if not _given(given, _8865_B_KEYS):
            raise refuse("Form 8865", "n/a",
                         "Enter Schedule B lines or supply answers['entries'] first.",
                         "Enter at least one Schedule B line.")
        return schedule_b(given, reviewed=True)

    if method == "schedules_m":
        m1 = _mapping(answers.get("m1", {}), "Form 8865 Schedule M-1")
        m2 = _mapping(answers.get("m2", {}), "Form 8865 Schedule M-2")
        unknown = (set(m1) - set(_8865_M1_KEYS)) | (set(m2) - set(_8865_M2_KEYS))
        if unknown:
            raise refuse("Form 8865", "n/a",
                         "Unknown Schedule M line(s): " + ", ".join(sorted(unknown)) + ".",
                         "Remove lines that are not Schedule M-1/M-2 entries.")
        if not m1 and not m2:
            raise refuse("Form 8865", "n/a", "Supply m1 and/or m2 line mappings in answers.",
                         "Enter at least one Schedule M line.")
        return schedules_m(m1, m2, reviewed=True)

    columns = _mapping(answers.get("columns"), "Form 8865 Schedule N columns")
    if not columns:
        raise refuse("Form 8865", "n/a", "Supply Schedule N columns a-d in answers['columns'].",
                     "Enter at least one Schedule N column.")
    return schedule_n(columns, reviewed=True)


# ---------------------------------------------------------------------------
# Forms 1120-F, 1120-FSC and 1120-IC-DISC
# ---------------------------------------------------------------------------

_1120F_KEYS = ("trade_or_business", "section_i", "treaty_country", "income", "deductions",
               "dividends", "debt_financed_deduction", "utility_dividends_paid_deduction",
               "dividend_limit", "nol_pre_2018", "nol_post_2017", "tax", "camt", "credits",
               "other_taxes", "branch", "installment_1062", "payments", "partnership_withholding",
               "schedule_w_line_3", "penalty")
_1120F_DICTS = ("section_i", "income", "deductions", "dividends", "tax", "credits", "other_taxes",
                "branch", "payments")


def form1120f(entries, answers):
    from taxora.form1120f import foreign_corporation_return

    if not isinstance(answers, dict) or not answers:
        raise refuse("Form 1120F", "n/a", "Enter the Form 1120-F reviewed inputs in answers.",
                     "Supply trade_or_business and the applicable Section I-III inputs.")
    request = _engine_request(answers, "Form 1120-F", _1120F_KEYS, required=("trade_or_business",))
    request["trade_or_business"] = _boolean(request["trade_or_business"], "trade_or_business")
    for key in _1120F_DICTS:
        if key in request and request[key] is not None:
            request[key] = _mapping(request[key], f"Form 1120-F {key}")
    result = foreign_corporation_return(reviewed=True, **request)
    return {**result, "lines": result["page1"]}


_1120FM3_SCREEN_LINES = ("4", "5a", "5b", "5c", "5d", "6", "7a", "7b", "8", "9")
_1120FM3_ANSWER_KEYS = ("part1", "part2", "part3", "line10", "form1120f_line29")


def form1120fm3(entries, answers):
    """Schedule M-3 (Form 1120-F) reconciliation totals.

    Page 1 screen lines 4, 5a-5d, 6, 7a, 7b, 8 and 9 are read from entries.
    Line 10 is read from answers['line10'], answers['part1']['10'] or the page
    1 screen field w6; line 11 (screen field w7) is computed.  answers['part2']
    and answers['part3'] are JSON objects of printed row numbers to {a,b,c,d,e}
    columns (see taxora.form1120f_m3).  answers['part1'] may also hold Part I
    lines.  Optional answers['form1120f_line29'] checks the printed line 28
    column (e) tie.  The result's lines mapping uses the printed line and column
    keys of the checked field map: page 1 lines 4 through 9 and 11, Part II
    rows and totals as line.column (lower-case a-e), and Part III rows and
    totals as line.COLUMN (upper-case A-E).  Part I line 10 keeps screen key w6
    because form_calcs reads that key as an entry line.
    """
    from taxora.form1120f_m3 import reconcile

    form = "Schedule M-3 (Form 1120-F)"
    entries = entries or {}
    answers = answers or {}
    if not isinstance(entries, dict) or not isinstance(answers, dict):
        raise refuse(form, "Calculate", f"{form} inputs are invalid.", "Re-enter the form.")
    extra = sorted(set(answers) - set(_1120FM3_ANSWER_KEYS))
    if extra:
        raise refuse(form, "Calculate",
                     "Unknown Calculate answer(s): " + ", ".join(extra) + ".",
                     "Remove the unknown answer keys or correct their names.")
    part1 = {}
    for line in _1120FM3_SCREEN_LINES:
        value = entries.get(line)
        if value is not None and str(value).strip() != "":
            part1[line] = str(value).strip()
    if answers.get("part1") is not None:
        for line, value in _mapping(answers["part1"], f"{form} part1").items():
            key = str(line)
            if key in part1 and str(part1[key]).strip() != str(value).strip():
                raise refuse(form, f"Part I line {key}",
                             f"Part I line {key} is entered both on the screen and in answers['part1'] with different amounts.",
                             "Enter the line once, or make both amounts equal.")
            part1[key] = value
    line10 = []
    if part1.get("10") not in (None, ""):
        line10.append(str(part1["10"]).strip())
    if answers.get("line10") not in (None, ""):
        line10.append(str(answers["line10"]).strip())
    for field in ("w6", "10"):
        value = entries.get(field)
        if value is not None and str(value).strip() != "":
            line10.append(str(value).strip())
    if len(set(line10)) > 1:
        raise refuse(form, "Part I line 10",
                     "Part I line 10 is given more than once with different amounts.",
                     "Enter line 10 once, or make the screen field, line10 and part1['10'] equal.")
    if line10:
        part1["10"] = line10[0]
    part2 = _mapping(answers["part2"], f"{form} part2") if answers.get("part2") is not None else None
    part3 = _mapping(answers["part3"], f"{form} part3") if answers.get("part3") is not None else None
    return reconcile(
        part1=part1, part2=part2, part3=part3, reviewed=True,
        form1120f_line29=answers.get("form1120f_line29"),
    )


_1120FSC_KEYS = ("column_a", "column_b", "c_corporation_share", "nonforeign", "payments",
                 "total_tax", "small_fsc", "nontaxable_b", "nol", "dividends_deduction")
_1120FSC_REQUIRED = ("column_a", "column_b", "c_corporation_share", "nonforeign", "payments",
                     "total_tax")


def form1120fsc(entries, answers):
    from taxora.form1120fsc import prepare

    request = _engine_request(answers, "Form 1120-FSC", _1120FSC_KEYS, required=_1120FSC_REQUIRED)
    for key in ("column_a", "column_b", "nonforeign", "payments"):
        request[key] = _mapping(request[key], f"Form 1120-FSC {key}")
    request["small_fsc"] = _boolean(request.get("small_fsc", False), "small_fsc")
    result = prepare(reviewed=True, **request)
    return {**result, "lines": result["page1"], "section_ii_lines": result["lines"]}


_1120ICD_PAGE1 = ("1", "2", "4", "6a", "6b")
_1120ICD_PART1 = ("1", "2", "3", "4", "10", "11", "14", "17a", "17b")


def form1120icd(entries, answers):
    from taxora.form1120icdisc import deemed_distributions, excess_receipts, taxable_income

    entries = entries or {}
    answers = answers or {}
    if not isinstance(entries, dict) or not isinstance(answers, dict):
        raise refuse("Form 1120ICD", "n/a", "Form 1120-IC-DISC inputs are invalid.", "Re-enter the form.")
    method = answers.get("method")
    if method is None:
        if _given(entries, _1120ICD_PAGE1):
            method = "taxable_income"
        elif answers.get("export_receipts") is not None:
            method = "excess_receipts"
        elif answers.get("taxable_income_line7") is not None or "entries" in answers:
            method = "deemed_distributions"
    if method not in ("taxable_income", "excess_receipts", "deemed_distributions"):
        raise refuse("Form 1120ICD", "n/a",
                     "Enter page 1 lines or choose method (taxable_income, excess_receipts or "
                     "deemed_distributions) in answers.",
                     "Enter the IC-DISC inputs for the part you need.")

    if method == "taxable_income":
        given = answers.get("entries")
        if given is not None:
            given = _mapping(given, "Form 1120-IC-DISC entries")
            unknown = set(given) - set(_1120ICD_PAGE1)
            if unknown:
                raise refuse("Form 1120ICD", "n/a",
                             "Unknown page 1 line(s): " + ", ".join(sorted(unknown)) + ".",
                             "Remove lines that are not page 1 entries.")
        else:
            given = {key: value for key, value in entries.items() if key in _1120ICD_PAGE1}
        if not _given(given, _1120ICD_PAGE1):
            raise refuse("Form 1120ICD", "n/a", "Enter page 1 lines 1, 2, 4, 6a or 6b first.",
                         "Enter the page 1 gross income and deduction lines.")
        return taxable_income(given, reviewed=True)

    if method == "excess_receipts":
        needed = ("export_receipts", "days_in_year", "income_attributable")
        missing = [key for key in needed if answers.get(key) is None]
        if missing:
            raise refuse("Form 1120ICD", "n/a",
                         "Missing excess-receipts answers: " + ", ".join(missing) + ".",
                         "Supply export_receipts, days_in_year and income_attributable.")
        result = excess_receipts(
            export_receipts=answers["export_receipts"],
            days_in_year=_whole(answers["days_in_year"], "days_in_year", low=1, high=366),
            income_attributable=answers["income_attributable"], reviewed=True,
            group_share=answers.get("group_share", "10000000"))
        return {"part_ii": result, "lines": {}}

    needed = ("taxable_income_line7", "excess_income", "c_corporation_percent")
    missing = [key for key in needed if answers.get(key) is None]
    if missing:
        raise refuse("Form 1120ICD", "n/a",
                     "Missing deemed-distribution answers: " + ", ".join(missing) + ".",
                     "Supply the Schedule J inputs and the C corporation percentage.")
    given = answers.get("entries")
    if given is not None:
        given = _mapping(given, "Form 1120-IC-DISC entries")
        unknown = set(given) - set(_1120ICD_PART1)
        if unknown:
            raise refuse("Form 1120ICD", "n/a",
                         "Unknown Schedule J line(s): " + ", ".join(sorted(unknown)) + ".",
                         "Remove lines that are not Schedule J entries.")
    else:
        given = {key: value for key, value in entries.items() if key in _1120ICD_PART1}
    if not _given(given, _1120ICD_PART1):
        raise refuse("Form 1120ICD", "n/a", "Supply at least one Schedule J entry line.",
                     "Enter the Schedule J entries in answers['entries'].")
    result = deemed_distributions(
        given, taxable_income_line7=answers["taxable_income_line7"],
        excess_income=answers["excess_income"],
        c_corporation_percent=answers["c_corporation_percent"], reviewed=True)
    return {"schedule_j": result, "lines": {}}


# ---------------------------------------------------------------------------
# Form 8288
# ---------------------------------------------------------------------------

def form8288(entries, answers):
    from taxora.form8288 import withholding
    from taxora.money import money

    entries = entries or {}
    answers = answers or {}
    if not isinstance(entries, dict) or not isinstance(answers, dict):
        raise refuse("Form 8288", "n/a", "Form 8288 inputs are invalid.", "Re-enter the form.")
    kind = answers.get("kind", "1445a")
    raw_amount = entries.get("6") if _given(entries, ("6",)) else answers.get("amount_realized")
    transfer_date = answers.get("transfer_date")
    if raw_amount is None or transfer_date is None:
        raise refuse("Form 8288", "6",
                     "Enter the amount subject to withholding (line 6) and transfer_date in answers.",
                     "Enter line 6 and the transfer date, then calculate.")
    result = withholding(
        kind=kind, amount_realized=raw_amount, transfer_date=transfer_date, reviewed=True,
        residence_by_individuals=_boolean(answers.get("residence_by_individuals", False),
                                          "residence_by_individuals"),
        entity_rate=answers.get("entity_rate"),
        certificate_amount=answers.get("certificate_amount"))
    base = money(str(raw_amount))
    lines = {}
    if result["line"] in ("7a", "7b", "7c"):
        lines = {"6": f"{base:.2f}", result["line"]: f"{result['tax']:.2f}",
                 "8": f"{result['tax']:.2f}"}
    return {**result, "lines": lines}
