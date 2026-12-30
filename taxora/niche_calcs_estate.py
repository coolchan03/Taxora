"""Calculate adapters for the 2025 estate, gift and fiduciary niche screens.

These adapters only collect, validate and pass inputs to the existing reviewed
2025 engines in ``taxora``.  They add no rates, thresholds or line rules of
their own.  Simple amounts typed on the screen arrive in ``entries`` keyed by
the printed line id; list, prior-year and nested inputs arrive in ``answers``
under the keys documented on each adapter.

Every adapter raises ``ValueError`` (a ``DiagnosticError`` refusal) for a blank
or incomplete input set, and returns the engine result with printed line keys
where the engine provides them.
"""
from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP

from taxora.diagnostics import refuse


def _answers(form, answers):
    if answers is None:
        return {}
    if not isinstance(answers, dict):
        raise refuse(form, "Calculate", "Calculation answers must be a mapping.",
                     "Enter the calculation answers as name/value pairs.")
    return dict(answers)


def _entry(entries, line):
    if not isinstance(entries, dict):
        return None
    value = entries.get(line)
    if value is None:
        return None
    text = str(value).strip()
    return text if text else None


def _pick(entries, answers, line, key, default=None):
    value = _entry(entries, line)
    if value is not None:
        return value
    value = answers.get(key, default)
    if isinstance(value, str):
        value = value.strip()
        return value if value else default
    return value


def _cents(value):
    return (value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            if isinstance(value, Decimal) else value)


def _cents_map(values):
    return {key: _cents(value) for key, value in values.items()}


def _require(form, answers, keys, entries=None):
    missing = [key for key in keys if _pick(entries, answers, None, key) is None]
    if missing:
        raise refuse(form, "Calculate", f"Missing calculation input: {', '.join(missing)}.",
                     f"Enter {', '.join(missing)} before calculating.")


def _bool(form, key, value):
    if isinstance(value, bool):
        return value
    if value in (None, ""):
        return False
    if isinstance(value, str):
        text = value.strip().lower()
        if text in ("yes", "true", "1", "y"):
            return True
        if text in ("no", "false", "0", "n"):
            return False
    raise refuse(form, "Calculate", f"{key} must be yes or no.", f"Set {key} to yes or no.")


def _json_text(form, key, value, kind, noun):
    import json
    text = str(value).strip()
    if not text:
        return None
    try:
        parsed = json.loads(text)
    except (TypeError, ValueError):
        raise refuse(form, "Calculate", f"{key} must be a JSON {noun}.",
                     f"Enter {key} as a JSON {noun}.") from None
    if not isinstance(parsed, kind):
        raise refuse(form, "Calculate", f"{key} must be a JSON {noun}.",
                     f"Enter {key} as a JSON {noun}.")
    return parsed


def _mapping(form, key, value, *, required=False):
    if isinstance(value, str):
        value = _json_text(form, key, value, dict, "object")
    if value is None and not required:
        return {}
    if not isinstance(value, dict):
        raise refuse(form, "Calculate", f"{key} must be a mapping or JSON object.",
                     f"Enter {key} as a JSON object.")
    return value


def _sequence(form, key, value, *, required=False):
    if isinstance(value, str):
        value = _json_text(form, key, value, list, "list")
    if value is None and not required:
        return []
    if not isinstance(value, (list, tuple)):
        raise refuse(form, "Calculate", f"{key} must be a list or JSON list.",
                     f"Enter {key} as a JSON list.")
    return list(value)


def form706(entries, answers):
    """Form 706 return assembly.

    answers: gross_estate, deductions, part5_items and part2 (the reviewed
    structures required by form706_return.build_form706), plus optional
    exclusions, schedule_m, schedule_u, schedule_r and schedule_q.  There are
    no simple screen-input lines; the reviewed schedules are nested answers.
    """
    from taxora.form706_return import build_form706

    form = "Form 706"
    a = _answers(form, answers)
    _require(form, a, ("gross_estate", "deductions", "part5_items", "part2"))
    kwargs = {key: _mapping(form, key, a[key], required=True)
              for key in ("gross_estate", "deductions", "part5_items", "part2")}
    for key in ("exclusions", "schedule_m", "schedule_u", "schedule_r", "schedule_q"):
        if a.get(key) is not None:
            kwargs[key] = _mapping(form, key, a[key])
    result = build_form706(**kwargs, reviewed=True, tax_year=2025)
    # Part II lines 1-12 are on page 1 and lines 13-23a on page 2.  The map
    # reuses line numbers on Part V pages, so the adapter is registered with
    # page=1 and lines 13-23a remain in the returned result as unmapped keys.
    part2 = _cents_map(result["part2"])
    return {**part2, **{key: value for key, value in result.items() if key != "part2"}}


def form706gsd(entries, answers):
    """Form 706-GS(D) distribution return.

    answers: distributions (list of Form 706-GS(D-1) items), expenses (total
    allowable expenses used to figure line 4), payment_7004 and optional
    whole_dollars.  Screen line 8 (payment made with Form 7004) is also read.
    """
    from taxora.form706_gs_d import distribution_return

    form = "Form 706-GS(D)"
    a = _answers(form, answers)
    _require(form, a, ("distributions",))
    distributions = _sequence(form, "distributions", a.get("distributions"), required=True)
    return distribution_return(
        distributions=distributions, expenses=a.get("expenses", "0.00"),
        payment_7004=_pick(entries, a, "8", "payment_7004", "0.00"),
        whole_dollars=_bool(form, "whole_dollars", a.get("whole_dollars", False)),
        reviewed=True,
    )


def form706gsd1(entries, answers):
    """Form 706-GS(D-1) notification.

    answers: items (list of {description, date, value, and inclusion_ratio or
    fraction}), plus optional yes/no flags nonexplicit_trust,
    contributed_since_last, contributions_not_included and deemed_allocation.
    The screen has positional fields only, so all inputs are nested answers.
    """
    from taxora.form706_gs_d1 import notification

    form = "Form 706-GS(D-1)"
    a = _answers(form, answers)
    _require(form, a, ("items",))
    items = _sequence(form, "items", a.get("items"), required=True)
    flags = {key: _bool(form, key, a.get(key, False))
             for key in ("nonexplicit_trust", "contributed_since_last",
                         "contributions_not_included", "deemed_allocation")}
    return notification(items=items, reviewed=True, **flags)


_706GST_FLAGS = ("deemed_allocation", "unreported_contributions", "special_qtip",
                 "alternate_valuation", "contributions_since_last",
                 "unreported_terminations", "not_explicit_trust")


def form706gst(entries, answers):
    """Form 706-GS(T) single Schedule A.

    answers: termination_date, value_items, allocation_percent and
    inclusion_ratio; optional general_expenses, specific_expenses, payments,
    additional_schedules and the seven refused yes/no flags.  Screen line 8
    (payment made with Form 7004) is also read; the other inputs come from
    answers because Schedule A's page lines are positional or reused.
    """
    from taxora.form706_gs_t import schedule_a

    form = "Form 706-GS(T)"
    a = _answers(form, answers)
    _require(form, a, ("termination_date", "value_items", "allocation_percent", "inclusion_ratio"))
    value_items = _sequence(form, "value_items", a.get("value_items"), required=True)
    general = _sequence(form, "general_expenses", a.get("general_expenses"))
    specific = _sequence(form, "specific_expenses", a.get("specific_expenses"))
    flags = {key: _bool(form, key, a.get(key, False)) for key in _706GST_FLAGS}
    result = schedule_a(
        termination_date=a["termination_date"], value_items=value_items,
        general_expenses=general, specific_expenses=specific,
        allocation_percent=a["allocation_percent"], inclusion_ratio=a["inclusion_ratio"],
        payments=_pick(entries, a, "8", "payments", "0.00"),
        additional_schedules=a.get("additional_schedules", 0),
        reviewed=True, **flags,
    )
    lines = {
        "6a.1": result["part3_line6a1"], "7": result["part3_line7"],
        "8": result["part3_line8"], "9": result["part3_line9"], "10a": result["part3_line10a"],
    }
    return {**result, "lines": lines}


def form706na(entries, answers):
    """Form 706-NA nonresident estate tax.

    answers: date_of_death and us_gross_estate (required), plus optional
    outside_gross_estate, expenses, charitable_marital, state_death_tax_paid,
    assets_subject_to_state_tax, specific_exemption, territory_citizen,
    credit_used_on_gifts and part2 credits.  Screen line 2 (taxable gifts) and
    lines 9, 10, 11, 14 and 16 (Part II credits and payments) are also read.
    """
    from taxora.form706na import nonresident_estate_tax

    form = "Form 706-NA"
    a = _answers(form, answers)
    _require(form, a, ("date_of_death", "us_gross_estate"))
    part2 = dict(_mapping(form, "part2", a.get("part2")))
    for line in ("9", "10", "11", "14", "16"):
        value = _entry(entries, line)
        if value is not None:
            part2[line] = value
    return nonresident_estate_tax(
        date_of_death=a["date_of_death"], us_gross_estate=a["us_gross_estate"],
        outside_gross_estate=a.get("outside_gross_estate", "0"),
        expenses=a.get("expenses", "0"),
        charitable_marital=a.get("charitable_marital", "0"),
        state_death_tax_paid=a.get("state_death_tax_paid", "0"),
        assets_subject_to_state_tax=a.get("assets_subject_to_state_tax", "0"),
        gifts=_pick(entries, a, "2", "gifts", "0"),
        specific_exemption=a.get("specific_exemption", "0"),
        territory_citizen=_bool(form, "territory_citizen", a.get("territory_citizen", False)),
        credit_used_on_gifts=a.get("credit_used_on_gifts", "0"),
        part2=part2, reviewed=True,
    )


def form706sr(entries, answers):
    """Schedule R (Form 706) GST exemption and tax.

    answers: part2, part3, trust_allocations and optional line1, line2, line3
    and line6; screen lines 1, 2, 3 and 6 are also read.
    """
    from taxora.form706_schedule_r import schedule_r

    form = "Schedule R (Form 706)"
    a = _answers(form, answers)
    _require(form, a, ("part2", "part3", "trust_allocations"))
    values = {}
    for line, key in (("1", "line1"), ("2", "line2"), ("3", "line3"), ("6", "line6")):
        value = _pick(entries, a, line, key)
        if value is None:
            raise refuse(form, line, f"Missing Schedule R line {line} amount.",
                         f"Enter line {line} or include {key} in the calculation answers.")
        values[key] = value
    result = schedule_r(
        line1=values["line1"], line2=values["line2"], line3=values["line3"], line6=values["line6"],
        part2=_mapping(form, "part2", a["part2"], required=True),
        part3=_mapping(form, "part3", a["part3"], required=True),
        trust_allocations=_sequence(form, "trust_allocations", a["trust_allocations"], required=True),
        reviewed=True,
    )
    # Part I lines 4, 5, 7, 8, 10 and 11 are on page 1; Parts II and III have
    # their own numbered columns on page 2/3 and stay as structured results.
    return {**result, "lines": dict(result["part1"])}


def form706sr1(entries, answers):
    """Schedule R-1 (Form 706), GST tax on a direct skip from a trust.

    answers: items (required) are the column (iii) estate tax values of the property
    interests subject to the direct skip, and an optional property_bears_tax true/false
    answer (default true). Screen lines 3, 5 and 7 are also read; answers keys line3,
    line5 and line7 are used when the screen line is blank. The engine computes Part II
    lines 2-9 on page 2; nothing is computed for the Part I identity fields.
    """
    from taxora.form706_schedule_r1 import schedule_r1

    form = "Schedule R-1 (Form 706)"
    a = _answers(form, answers)
    if "items" not in a:
        raise refuse(form, "1", "Schedule R-1 needs the property interests in column (iii) as answers['items'].",
                     "Give the estate tax values of the property interests subject to the direct skip in items.")
    items = _sequence(form, "items", a.get("items"), required=True)
    if not items:
        raise refuse(form, "1", "At least one property interest in column (iii) is required.",
                     "Enter the estate tax value of each property interest subject to the direct skip.")
    line3 = _pick(entries, a, "3", "line3", "0")
    line5 = _pick(entries, a, "5", "line5", "0")
    line7 = _pick(entries, a, "7", "line7", "0")
    bears = a.get("property_bears_tax", True)
    if bears in (None, ""):
        bears = True
    return schedule_r1(items=items, line3=line3, line5=line5, line7=line7,
                       property_bears_tax=_bool(form, "property_bears_tax", bears), reviewed=True)


def form706spc(entries, answers):
    """Schedule PC (Form 706), protective claim for refund record (no tax computation).

    answers: identity (required; decedent_name, decedent_ssn, fiduciary_name,
    date_of_death, number_of_claims, optional address, telephone, same_fiduciary,
    prior_filed), claim_type (protective, partial or final), claims (required list of
    line 12 rows), and amount_in_contest, prior_filing_date, claim_amount and
    other_filings as the claim type requires. The screen map is positional, so every
    input comes from the answers; the result records line 7 in lines['7'] and computes
    no tax.
    """
    from taxora.form706_schedule_pc import schedule_pc

    form = "Schedule PC (Form 706)"
    a = _answers(form, answers)
    _require(form, a, ("identity", "claim_type", "claims"))
    result = schedule_pc(
        identity=_mapping(form, "identity", a["identity"], required=True),
        claim_type=a["claim_type"],
        claims=_sequence(form, "claims", a["claims"], required=True),
        amount_in_contest=a.get("amount_in_contest"),
        prior_filing_date=a.get("prior_filing_date"),
        claim_amount=a.get("claim_amount"),
        other_filings=_sequence(form, "other_filings", a.get("other_filings")),
        reviewed=True,
    )
    return result


def form706sp(entries, answers):
    """Schedule P (Form 706), Credit for Certain Foreign Taxes.

    Screen lines name, ssn, 1.1-1.14, 2-5 and 6-9 supply the printed boxes. Answers may
    instead give identity {decedent_name, decedent_ssn}, countries (list) and the text
    or amount keys tax_name, country_name, authority, citizenship and line6-line9.
    The engine figures lines 10 and 11 on page 1.
    """
    from taxora.form706_schedule_p import schedule_p

    form = "Schedule P (Form 706)"
    a = _answers(form, answers)
    identity = dict(_mapping(form, "identity", a["identity"], required=True)) \
        if a.get("identity") is not None else {}
    for line, key in (("name", "decedent_name"), ("ssn", "decedent_ssn")):
        value = _entry(entries, line)
        if value is not None:
            identity[key] = value
    rows = [_entry(entries, f"1.{i}") for i in range(1, 15)]
    rows = [row for row in rows if row is not None]
    if not rows:
        if a.get("countries") is None:
            raise refuse(form, "1", "Schedule P needs at least one foreign country on line 1.",
                         "Enter the country on line 1 or include countries in the answers.")
        rows = _sequence(form, "countries", a["countries"], required=True)
    return schedule_p(
        identity=identity,
        countries=rows,
        tax_name=_pick(entries, a, "2", "tax_name"),
        country_name=_pick(entries, a, "3", "country_name"),
        authority=_pick(entries, a, "4", "authority"),
        citizenship=_pick(entries, a, "5", "citizenship"),
        line6=_pick(entries, a, "6", "line6"),
        line7=_pick(entries, a, "7", "line7"),
        line8=_pick(entries, a, "8", "line8"),
        line9=_pick(entries, a, "9", "line9"),
        reviewed=True,
    )


def form709(entries, answers):
    """Form 709 gift tax return.

    answers: gifts (required) and optional split_eligibility, prior_periods,
    basic_exclusion, dsue_spouses, restored_exclusion and gst.  Screen lines 8
    (prior credits), 10 (specific exemption), 13 (foreign credit) and 18 (tax
    prepaid) are also read.
    """
    from taxora.form709_return import build_form709

    form = "Form 709"
    a = _answers(form, answers)
    _require(form, a, ("gifts",))
    gifts = _sequence(form, "gifts", a.get("gifts"), required=True)
    kwargs = {}
    for key in ("split_eligibility", "prior_periods", "basic_exclusion", "dsue_spouses",
                "restored_exclusion", "gst"):
        if key in a and a[key] is not None:
            kwargs[key] = a[key]
    for line, key, default in (("8", "prior_credits", "0"),
                               ("10", "specific_exemption", "0"),
                               ("13", "foreign_credit", "0"),
                               ("18", "prepaid", "0")):
        kwargs[key] = _pick(entries, a, line, key, default)
    tax_year = a.get("tax_year", 2025)
    if isinstance(tax_year, str) and tax_year.strip():
        try:
            tax_year = int(tax_year.strip())
        except ValueError:
            raise refuse(form, "Tax year", "Form 709 tax_year must be 2024 or 2025.",
                         "Set tax_year to 2024 or 2025.") from None
    if type(tax_year) is not int or tax_year not in (2024, 2025):
        raise refuse(form, "Tax year", "Form 709 is built for tax years 2024 and 2025.",
                     "Set tax_year to 2024 or 2025.")
    result = build_form709(gifts=gifts, reviewed=True, tax_year=tax_year, **kwargs)
    # gift_tax keeps the exact product of the printed rate (for example
    # 345800.0000); the screen prints dollar lines to cents.
    part2 = {key: (value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                   if isinstance(value, Decimal) else value)
             for key, value in result["part2"].items()}
    return {**part2, **{key: value for key, value in result.items() if key != "part2"}}


def form709na(entries, answers):
    """Form 709-NA nonresident gift tax.

    answers: gifts (required) and optional prior_taxable_gifts, other_credits,
    foreign_tax_credit and prepaid; screen lines 2, 7, 8 and 13 are also read.
    """
    from taxora.form709na import gift_tax_return

    form = "Form 709-NA"
    a = _answers(form, answers)
    _require(form, a, ("gifts",))
    gifts = _sequence(form, "gifts", a.get("gifts"), required=True)
    if not gifts:
        raise refuse(form, "Schedule A", "At least one gift is required.",
                     "Enter the gifts subject to U.S. gift tax.")
    tax_year = a.get("tax_year", 2025)
    if isinstance(tax_year, str) and tax_year.strip():
        try:
            tax_year = int(tax_year.strip())
        except ValueError:
            raise refuse(form, "Tax year", "Form 709-NA tax_year must be 2024 or 2025.",
                         "Set tax_year to 2024 or 2025.") from None
    if type(tax_year) is not int or tax_year not in (2024, 2025):
        raise refuse(form, "Tax year", "Form 709-NA is built for tax years 2024 and 2025.",
                     "Set tax_year to 2024 or 2025.")
    return gift_tax_return(
        gifts=gifts, reviewed=True, tax_year=tax_year,
        prior_taxable_gifts=_pick(entries, a, "2", "prior_taxable_gifts", "0"),
        other_credits=_pick(entries, a, "7", "other_credits", "0"),
        foreign_tax_credit=_pick(entries, a, "8", "foreign_tax_credit", "0"),
        prepaid=_pick(entries, a, "13", "prepaid", "0"),
    )


_QFT_TRUST_LINES = ("1a", "1b", "2a", "2b", "3", "4", "6", "7", "8", "9")


def form1041qft(entries, answers):
    """Form 1041-QFT qualified funeral trust return.

    answers: trusts (list of per-trust line dicts).  When trusts is absent, one
    trust is built from screen lines 1a, 1b, 2a, 2b, 3, 4, 6, 7, 8 and 9.
    Optional totals credits (line 13), niit (15), payments (17),
    elective_payment (18) and credited_to_next_year (21a) come from the screen
    or answers; screen line 21a is not mapped, so that one is answers only.
    """
    from taxora.form1041qft import qft_return

    form = "Form 1041-QFT"
    a = _answers(form, answers)
    if a.get("trusts") is not None:
        trusts = _sequence(form, "trusts", a["trusts"], required=True)
    else:
        one = {line: _entry(entries, line) for line in _QFT_TRUST_LINES
               if _entry(entries, line) is not None}
        if not one:
            raise refuse(form, "1a", "No QFT income or deduction was entered.",
                         "Enter the QFT lines on the screen or give the trusts in the answers.")
        if a.get("name") is not None:
            one["name"] = a["name"]
        trusts = [one]
    return qft_return(
        trusts=trusts, reviewed=True,
        credits=_pick(entries, a, "13", "credits", "0.00"),
        niit=_pick(entries, a, "15", "niit", "0.00"),
        payments=_pick(entries, a, "17", "payments", "0.00"),
        elective_payment=_pick(entries, a, "18", "elective_payment", "0.00"),
        credited_to_next_year=a.get("credited_to_next_year", "0.00"),
    )


def form1041sd(entries, answers):
    """Schedule D (Form 1041) Parts I-IV and optional Part V.

    answers: short_rows, long_rows, short_amounts, long_amounts,
    short_carryover, long_carryover, beneficiaries_17, beneficiaries_18a,
    unrecaptured_1250 and rate_28_gain for schedule_d; optional part_v (a
    mapping of part_v keyword arguments) adds lines 21-45; optional carryover
    (line23_before_floor and exemption) adds the Capital Loss Carryover
    Worksheet result.  Screen lines 4, 5, 6, 11, 12, 13, 14 and 15 are also
    read for the amounts and carryovers.
    """
    from taxora.form1041_schedule_d import capital_loss_carryover, part_v, schedule_d

    form = "Schedule D (Form 1041)"
    a = _answers(form, answers)
    short_rows = _mapping(form, "short_rows", a.get("short_rows"))
    long_rows = _mapping(form, "long_rows", a.get("long_rows"))
    short_amounts = dict(_mapping(form, "short_amounts", a.get("short_amounts")))
    long_amounts = dict(_mapping(form, "long_amounts", a.get("long_amounts")))
    for line in ("4", "5"):
        value = _entry(entries, line)
        if value is not None:
            short_amounts[line] = value
    for line in ("11", "12", "13", "14"):
        value = _entry(entries, line)
        if value is not None:
            long_amounts[line] = value
    short_carryover = _pick(entries, a, "6", "short_carryover", "0.00")
    long_carryover = _pick(entries, a, "15", "long_carryover", "0.00")
    supplied = any(value not in ({}, "0.00") for value in
                   (short_rows, long_rows, short_amounts, long_amounts,
                    short_carryover, long_carryover))
    supplied = supplied or any(a.get(key) not in (None, "", "0.00", {}) for key in
                               ("beneficiaries_17", "beneficiaries_18a",
                                "unrecaptured_1250", "rate_28_gain"))
    if not supplied:
        raise refuse(form, "Calculate", "No Schedule D (Form 1041) inputs were entered.",
                     "Enter the short-term or long-term transaction totals.")
    kwargs = {}
    if "beneficiaries_17" in a:
        kwargs["beneficiaries_17"] = a["beneficiaries_17"]
    if "beneficiaries_18a" in a:
        kwargs["beneficiaries_18a"] = a["beneficiaries_18a"]
    if a.get("unrecaptured_1250") is not None:
        kwargs["unrecaptured_1250"] = _mapping(form, "unrecaptured_1250", a["unrecaptured_1250"])
    if a.get("rate_28_gain") is not None:
        kwargs["rate_28_gain"] = _mapping(form, "rate_28_gain", a["rate_28_gain"])
    result = schedule_d(
        short_rows=short_rows, long_rows=long_rows,
        short_amounts=short_amounts, long_amounts=long_amounts,
        short_carryover=short_carryover, long_carryover=long_carryover,
        **kwargs,
    )
    result = {key: (value if isinstance(value, dict) else _cents(value))
              for key, value in result.items()}
    if a.get("part_v") is not None:
        pv_kwargs = _mapping(form, "part_v", a["part_v"], required=True)
        result = {**result, **_cents_map(part_v(**pv_kwargs))}
    if a.get("carryover") is not None:
        c_kwargs = _mapping(form, "carryover", a["carryover"], required=True)
        result = {**result, "capital_loss_carryover": capital_loss_carryover(
            schedule_d_result=result, **c_kwargs)}
    return result


def form1041sk1(entries, answers):
    """Schedule K-1 (Form 1041) beneficiary shares.

    answers: beneficiaries, classes and either schedule_b_result or schedule_b
    (keyword arguments for form1041_chain.schedule_b); optional
    charitable_deduction_in_dni, schedule_g_line11 and line12 (keyword arguments
    for form1041_k1.line12_tax_exempt_interest).  The screen has positional
    fields only, so inputs are nested answers.
    """
    from taxora.form1041_chain import schedule_b
    from taxora.form1041_k1 import beneficiary_shares, line12_tax_exempt_interest

    form = "Schedule K-1 (Form 1041)"
    a = _answers(form, answers)
    _require(form, a, ("beneficiaries", "classes"))
    beneficiaries = _sequence(form, "beneficiaries", a["beneficiaries"], required=True)
    classes = _mapping(form, "classes", a["classes"], required=True)
    schedule_b_result = a.get("schedule_b_result")
    if schedule_b_result is None:
        if a.get("schedule_b") is None:
            raise refuse(form, "Calculate", "Missing schedule_b_result or schedule_b inputs.",
                         "Enter Schedule B results or the Schedule B input set.")
        sb_kwargs = _mapping(form, "schedule_b", a["schedule_b"], required=True)
        schedule_b_result = schedule_b(**sb_kwargs)
    else:
        schedule_b_result = _mapping(form, "schedule_b_result", schedule_b_result, required=True)
    kwargs = {}
    if a.get("charitable_deduction_in_dni") is not None:
        kwargs["charitable_deduction_in_dni"] = a["charitable_deduction_in_dni"]
    if a.get("schedule_g_line11") is not None:
        kwargs["schedule_g_line11"] = a["schedule_g_line11"]
    result = beneficiary_shares(schedule_b_result=schedule_b_result, classes=classes,
                                beneficiaries=beneficiaries, **kwargs)
    if a.get("line12") is not None:
        l12_kwargs = _mapping(form, "line12", a["line12"], required=True)
        result = {**result, "line12": line12_tax_exempt_interest(**l12_kwargs)}
    return result


def form1041t(entries, answers):
    """Form 1041-T allocation of estimated tax payments.

    answers: estimated_payments_made and beneficiaries (required), plus
    allocated_total when screen line 1 is blank.  Screen line 1 is also read.
    """
    from taxora.form1041t import allocation

    form = "Form 1041-T"
    a = _answers(form, answers)
    _require(form, a, ("estimated_payments_made", "beneficiaries"))
    allocated = _pick(entries, a, "1", "allocated_total")
    if allocated is None:
        raise refuse(form, "1", "Missing line 1 allocated total.",
                     "Enter line 1 on the screen or include allocated_total in the answers.")
    beneficiaries = _sequence(form, "beneficiaries", a["beneficiaries"], required=True)
    return allocation(allocated_total=allocated,
                      estimated_payments_made=a["estimated_payments_made"],
                      beneficiaries=beneficiaries, reviewed=True)


# Printed screen lines read from the screen by each adapter.  Kept here so the
# registration in taxora.form_calcs and the tests use the same tuple.
ENTRY_LINES = {
    "706": (),
    "706gsd": ("8",),
    "706gsd1": (),
    "706gst": ("8",),
    "706na": ("2", "9", "10", "11", "14", "16"),
    "706sr": ("1", "2", "3", "6"),
    "706sr1": ("3", "5", "7"),
    "706sp": ("name", "ssn", "1.1", "1.2", "1.3", "1.4", "1.5", "1.6", "1.7",
               "1.8", "1.9", "1.10", "1.11", "1.12", "1.13", "1.14",
               "2", "3", "4", "5", "6", "7", "8", "9"),
    "706spc": (),
    "709": ("8", "10", "13", "18"),
    "709na": ("2", "7", "8", "13"),
    "1041qft": ("1a", "1b", "2a", "2b", "3", "4", "6", "7", "8", "9",
                "13", "15", "17", "18"),
    "1041sd": ("4", "5", "6", "11", "12", "13", "14", "15"),
    "1041sk1": (),
    "1041t": ("1",),
}
