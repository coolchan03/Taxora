"""Reviewed 2025 Form 706 estate workpaper and bounded tax computation.

The calculation is limited to reviewed estate inputs, an explicit reviewed
Line 7 gift-tax worksheet amount, and Part VI Sections C-D portability
arithmetic. GST tax, historic gift workpapers, and valuation remain outside it.
"""

from collections.abc import Mapping
from datetime import date
from decimal import ROUND_HALF_UP

from taxora.diagnostics import DiagnosticError, make
from taxora.money import amount as format_amount, money
from taxora.source_registry import require_verified


_FORM_706_SOURCE = require_verified("f706", 2025)
_FORM_706_INSTRUCTIONS = require_verified("i706", 2025)
SOURCE_EVIDENCE = {
    "form706": {"url": _FORM_706_SOURCE.url, "sha256": _FORM_706_SOURCE.sha256},
    "form706_instructions": {"url": _FORM_706_INSTRUCTIONS.url,
                              "sha256": _FORM_706_INSTRUCTIONS.sha256},
}
CENT = money("0.01")
ZERO = money("0.00")
BASIC_EXCLUSION_2025 = money("13990000.00")


class Form706DiagnosticError(DiagnosticError):
    """Structured refusal for unsupported or inconsistent Form 706 inputs."""


GROSS_ESTATE_CATEGORIES = (
    "real_estate", "stocks_and_bonds", "cash", "insurance", "joint_property",
    "business_interests", "transfers", "annuities", "trusts", "other_property",
)
DEDUCTION_CATEGORIES = (
    "debts", "mortgages", "funeral_expenses", "administration_expenses",
    "charitable_deduction", "marital_deduction", "other_deductions",
)


def _refused(line, message, fix):
    raise Form706DiagnosticError(make("blocker", "Form 706", line, message, fix))


def _amount(line, value):
    if value is None:
        _refused(line, f"Missing Form 706 amount for {line}.",
                 "Enter a reviewed dollar amount; enter zero explicitly when applicable.")
    try:
        amount = money(value)
    except (TypeError, ValueError) as exc:
        _refused(line, f"Invalid Form 706 amount: {exc}",
                 "Enter a valid reviewed dollar amount.")
    if amount < 0:
        _refused(line, "Form 706 amounts cannot be negative.",
                 "Reconcile the reviewed estate schedule before calculating the return.")
    return amount


def _category_totals(line, categories, values):
    if not isinstance(values, Mapping) or set(values) != set(categories):
        _refused(line, f"Form 706 {line} must contain exactly the reviewed categories.",
                 "Provide every reviewed category and enter zero explicitly where applicable.")
    result = {category: _amount(f"{line} {category}", values[category])
              for category in categories}
    return result, sum(result.values(), money("0"))


PORTABILITY_REVIEW_FIELDS = frozenset({
    "cumulative_gifts_taxed", "qdot", "filing_eligibility_confirmed",
    "eligible_decedent_confirmed",
})
PRIOR_DSUE_REVIEW_FIELDS = frozenset({
    "decedent_date_of_death", "decedent_was_surviving_spouse_confirmed",
    "all_elected_prior_spouses_included", "spouses",
})
PRIOR_DSUE_SPOUSE_FIELDS = frozenset({
    "name", "date_of_death", "portability_election", "dsue_received", "uses",
})
PRIOR_DSUE_USE_FIELDS = frozenset({"gift_date", "amount"})


def compute_prior_dsue(prior_dsue_review):
    """Compute 2025 Form 706 Part VI Section D lines 1-4."""
    if (not isinstance(prior_dsue_review, Mapping)
            or set(prior_dsue_review) != PRIOR_DSUE_REVIEW_FIELDS):
        _refused("Part VI Section D", "Prior-spouse DSUE review is incomplete.",
                 "Provide the decedent's death date, all-spouse completeness confirmation, and prior-spouse records.")
    if (type(prior_dsue_review["all_elected_prior_spouses_included"]) is not bool
            or not prior_dsue_review["all_elected_prior_spouses_included"]):
        _refused("Part VI Section D", "The prior-spouse history must include every deceased spouse after 2010 and every DSUE portability election.",
                 "Review all prior marriages and include each post-2010 deceased spouse so the last-deceased-spouse limitation is applied correctly.")
    if (type(prior_dsue_review["decedent_was_surviving_spouse_confirmed"]) is not bool
            or not prior_dsue_review["decedent_was_surviving_spouse_confirmed"]):
        _refused("Part VI Section D", "Section D requires confirmation that this decedent was a surviving spouse.",
                 "Confirm the decedent's marital and prior-spouse history before reporting DSUE received.")
    try:
        decedent_death = date.fromisoformat(prior_dsue_review["decedent_date_of_death"])
    except (TypeError, ValueError):
        _refused("Part VI Section D", "The decedent's date of death must be a valid ISO calendar date.",
                 "Enter the decedent's date of death as YYYY-MM-DD.")
    raw_spouses = prior_dsue_review["spouses"]
    if not isinstance(raw_spouses, list) or not raw_spouses or len(raw_spouses) > 50:
        _refused("Part VI Section D", "Prior-spouse history must contain 1 to 50 reviewed deceased-spouse records.",
                 "Include each post-2010 deceased spouse in the reviewed history.")
    spouses = []
    names = set()
    for index, raw in enumerate(raw_spouses, 1):
        line = f"Part VI Section D spouse {index}"
        if not isinstance(raw, Mapping) or set(raw) != PRIOR_DSUE_SPOUSE_FIELDS:
            _refused(line, "Prior-spouse record must contain the exact reviewed identity, election, DSUE, and use fields.",
                     "Provide name, date of death, portability-election status, DSUE received, and DSUE-use events.")
        name = raw["name"]
        if not isinstance(name, str) or not name.strip() or name.strip().casefold() in names:
            _refused(line, "Prior-spouse names must be nonblank and unique in this history.",
                     "Use a unique reviewed name or identifier for each deceased spouse.")
        names.add(name.strip().casefold())
        try:
            spouse_death = date.fromisoformat(raw["date_of_death"])
        except (TypeError, ValueError):
            _refused(f"{line} column B", "Prior-spouse date of death must be a valid ISO calendar date.",
                     "Enter the date of death as YYYY-MM-DD.")
        if spouse_death <= date(2010, 12, 31) or spouse_death >= decedent_death:
            _refused(f"{line} column B", "Section D covers spouses who died after 2010 and before this decedent.",
                     "Confirm the spouse's date of death and include only post-2010 deaths before this decedent.")
        if type(raw["portability_election"]) is not bool:
            _refused(f"{line} column C", "Prior-spouse portability election must be a reviewed yes/no value.",
                     "Confirm whether the prior spouse's executor elected portability.")
        received = _amount(f"{line} column D", raw["dsue_received"])
        if not raw["portability_election"] and received != ZERO:
            _refused(f"{line} column D", "A prior spouse without a portability election cannot provide DSUE.",
                     "Enter zero DSUE when the prior spouse's estate did not elect portability.")
        raw_uses = raw["uses"]
        if not isinstance(raw_uses, list) or len(raw_uses) > 100:
            _refused(f"{line} column E", "DSUE-use history must be a list of at most 100 reviewed gift events.",
                     "Provide each lifetime gift that used this spouse's DSUE, with its date and amount.")
        uses = []
        used_total = ZERO
        for use_index, use in enumerate(raw_uses, 1):
            if not isinstance(use, Mapping) or set(use) != PRIOR_DSUE_USE_FIELDS:
                _refused(f"{line} column E event {use_index}", "DSUE-use event is malformed.",
                         "Provide the gift date and DSUE amount applied for each Form 709 use.")
            try:
                gift_date = date.fromisoformat(use["gift_date"])
            except (TypeError, ValueError):
                _refused(f"{line} column F", "DSUE-use date must be a valid ISO calendar date.",
                         "Enter each gift date as YYYY-MM-DD.")
            amount = _amount(f"{line} column E event {use_index}", use["amount"])
            if gift_date < spouse_death or gift_date >= decedent_death:
                _refused(f"{line} column E event {use_index}", "DSUE may only be used after that spouse died and before this decedent died.",
                         "Reconcile each DSUE use to the lifetime gift date and spouse-death chronology.")
            if not raw["portability_election"] and amount > ZERO:
                _refused(f"{line} column E", "DSUE cannot be used from a spouse whose estate did not elect portability.",
                         "Remove the unsupported DSUE use or correct the reviewed portability-election status.")
            uses.append((gift_date, amount))
            used_total += amount
        if used_total > received:
            _refused(f"{line} column E", "DSUE applied to lifetime gifts cannot exceed DSUE received.",
                     "Reconcile the Form 709 DSUE use history to the prior spouse's reported DSUE amount.")
        spouses.append({"name": name.strip(), "date_of_death": spouse_death,
                        "portability_election": raw["portability_election"],
                        "dsue_received": received, "dsue_applied": used_total,
                        "uses": uses, "remaining_dsue": received - used_total})
    spouses.sort(key=lambda spouse: spouse["date_of_death"])
    if len({spouse["date_of_death"] for spouse in spouses}) != len(spouses):
        _refused("Part VI Section D", "Prior-spouse dates of death must uniquely identify the order of deceased spouses.",
                 "Reconcile the dates of death before determining the last deceased spouse.")
    for index, spouse in enumerate(spouses[:-1]):
        next_death = spouses[index + 1]["date_of_death"]
        if any(gift_date >= next_death for gift_date, _ in spouse["uses"]):
            _refused("Part VI Section D column E", "DSUE from an earlier spouse cannot be applied after a subsequent spouse died.",
                     "Remove post-death uses of an earlier spouse's DSUE and recalculate the Form 709 history.")
    rows = []
    for spouse in spouses:
        rows.append({
            "A": spouse["name"], "B": spouse["date_of_death"].isoformat(),
            "C": spouse["portability_election"], "D": spouse["dsue_received"],
            "E": spouse["dsue_applied"],
            "F": sorted({gift_date.year for gift_date, amount in spouse["uses"] if amount > ZERO}),
            "G": spouse["remaining_dsue"],
        })
    last_spouse = spouses[-1]
    prior_applied = sum((spouse["dsue_applied"] for spouse in spouses[:-1]), ZERO)
    total_dsue = prior_applied + last_spouse["dsue_received"]
    return {"section_d": {"1": rows[-1], "2": rows[:-1],
                          "3": prior_applied, "4": total_dsue},
            "return_complete": False}


def compute_portability(*, estate_tax, portability_review):
    """Compute 2025 Form 706 Part VI Section C lines 1-10."""
    if not isinstance(portability_review, Mapping) or set(portability_review) != PORTABILITY_REVIEW_FIELDS:
        _refused("Part VI", "Portability requires reviewed cumulative gifts, QDOT, filing, and decedent-eligibility facts.",
                 "Provide the four required reviewed Part VI facts before calculating portable DSUE.")
    for field in ("qdot", "filing_eligibility_confirmed", "eligible_decedent_confirmed"):
        if type(portability_review[field]) is not bool:
            _refused("Part VI", f"Portability review field {field} must be a reviewed yes/no value.",
                     "Confirm each Part VI eligibility question with a true or false value.")
    if not portability_review["filing_eligibility_confirmed"]:
        _refused("Part VI", "A portability election requires a timely filing or approved late-election relief.",
                 "Confirm the return is timely or that late-election relief applies before electing portability.")
    if not portability_review["eligible_decedent_confirmed"]:
        _refused("Part VI", "The reviewed decedent facts do not establish eligibility for a portability election.",
                 "Complete the decedent and surviving-spouse eligibility review before electing portability.")
    cumulative_gifts = _amount("Part VI line 2 cumulative gifts taxed",
                               portability_review["cumulative_gifts_taxed"])
    if cumulative_gifts > estate_tax["4"]:
        _refused("Part VI line 2", "Lifetime gifts on which tax was paid or payable cannot exceed Form 706 line 4 adjusted taxable gifts.",
                 "Reconcile the Part VI gift-tax worksheet amount to the cumulative adjusted taxable gifts on Part II line 4.")
    line1 = estate_tax["9d"]
    line2 = cumulative_gifts
    line3 = line1 + line2
    line4 = estate_tax["10"]
    line5 = (line4 / money("0.40")).quantize(CENT)
    line6 = line3 - line5
    line7 = estate_tax["5"]
    line8 = max(line6 - line7, ZERO)
    line9 = estate_tax["9a"]
    line10 = min(line8, line9)
    return {
        "section_c": {"1": line1, "2": line2, "3": line3, "4": line4,
                      "5": line5, "6": line6, "7": line7, "8": line8,
                      "9": line9, "10": line10},
        "dsue_amount": line10,
        "qdot": portability_review["qdot"],
        "dsue_preliminary": portability_review["qdot"],
        "return_complete": False,
    }


def compute(*, tax_year, gross_estate, deductions, adjusted_taxable_gifts,
            portability_election=False, gst_tax=False, valuation_method=None,
            tax_review=None, portability_review=None, prior_dsue_review=None,
            line7_review=None):
    """Compute reviewed 2025 Form 706 estate, tax, and supported history workpapers."""
    if tax_year != 2025:
        _refused("tax year", "Only the reviewed 2025 Form 706 rules are supported.",
                 "Select tax year 2025 or complete a source review for another year.")
    if type(portability_election) is not bool:
        _refused("portability", "Form 706 portability election must be an explicit yes/no value.",
                 "Confirm whether the executor elects or opts out of portability.")
    if portability_election and tax_review is None:
        _refused("Part VI", "Portability requires the reviewed Form 706 Part II tax calculation.",
                 "Provide the complete reviewed Part II tax inputs before calculating portable DSUE.")
    if not portability_election and portability_review is not None:
        _refused("Part VI", "Portability review facts cannot be supplied when the estate opts out.",
                 "Elect portability or omit the Part VI election review.")
    if prior_dsue_review is not None and tax_review is None:
        _refused("Part VI Section D", "Prior-spouse DSUE history must route through reviewed Part II tax lines.",
                 "Provide the complete Form 706 Part II tax review with the Section D record.")
    if gst_tax:
        _refused("GST tax", "Generation-skipping transfer tax is outside this workpaper.",
                 "Complete the GST tax schedules before filing Form 706.")
    if valuation_method not in (None, "reviewed_fair_market_value"):
        _refused("valuation", "The selected Form 706 valuation method is unsupported.",
                 "Provide reviewed fair-market-value amounts or complete the alternate-valuation review.")
    estate, gross_total = _category_totals("gross estate", GROSS_ESTATE_CATEGORIES, gross_estate)
    deduction_values, deduction_total = _category_totals("deductions", DEDUCTION_CATEGORIES, deductions)
    gifts = _amount("adjusted taxable gifts", adjusted_taxable_gifts)
    line7_workpaper = None
    if line7_review is not None:
        line7_workpaper = compute_line7_history(
            line7_review, expected_adjusted_taxable_gifts=gifts, tax_year=tax_year)
        if not isinstance(tax_review, Mapping):
            _refused("Line 7 worksheet", "Calculated Line 7 history requires the reviewed Form 706 Part II record.",
                     "Provide all required Form 706 tax-review amounts with the Line 7 history.")
        tax_review = dict(tax_review)
        tax_review["gift_tax_payable"] = format_amount(line7_workpaper["line7"])
    taxable_estate = max(gross_total - deduction_total, money("0"))
    result = {
        "tax_year": tax_year,
        "gross_estate": estate,
        "gross_estate_total": gross_total,
        "deductions": deduction_values,
        "deductions_total": deduction_total,
        "adjusted_taxable_gifts": gifts,
        "taxable_estate": taxable_estate,
        "taxable_base_before_credits": taxable_estate + gifts,
        "return_complete": False,
    }
    prior_dsue = None
    if prior_dsue_review is not None:
        prior_dsue = compute_prior_dsue(prior_dsue_review)
        reported_dsue = _amount("Part II line 9b", tax_review.get("dsue_amount")
                                if isinstance(tax_review, Mapping) else None)
        if reported_dsue != prior_dsue["section_d"]["4"]:
            _refused("Part II line 9b", "DSUE on Part II line 9b does not equal the reviewed Section D line 4 amount.",
                     "Reconcile the predeceased-spouse DSUE history to Part VI Section D line 4.")
        result["prior_dsue"] = prior_dsue
    if tax_review is not None:
        estate_tax = compute_tax(
            gross_estate=format(gross_total, "f"),
            deductions=format(deduction_total, "f"),
            adjusted_taxable_gifts=format(gifts, "f"),
            tax_review=tax_review,
        )
        result["estate_tax"] = estate_tax
        if portability_election:
            if line7_workpaper is not None:
                if not isinstance(portability_review, Mapping):
                    _refused("Part VI", "Line 7 history requires the reviewed portability eligibility record.",
                             "Provide cumulative gifts taxed, QDOT status, filing eligibility, and decedent eligibility.")
                portability_review = dict(portability_review)
                if "cumulative_gifts_taxed" in portability_review and _amount(
                        "Part VI line 2 cumulative gifts taxed",
                        portability_review["cumulative_gifts_taxed"]) != line7_workpaper["cumulative_taxable_gifts_taxed"]:
                    _refused("Part VI line 2", "Reviewed cumulative gifts on which tax was payable disagree with Line 7 worksheet Part B.",
                             "Reconcile the portability review to the calculated Form 706 Line 7 gift history.")
                portability_review["cumulative_gifts_taxed"] = format_amount(
                    line7_workpaper["cumulative_taxable_gifts_taxed"])
            result["portability"] = compute_portability(
                estate_tax=estate_tax, portability_review=portability_review)
    if line7_workpaper is not None:
        result["line7_workpaper"] = line7_workpaper
    return result


TAX_REVIEW_FIELDS = frozenset({
    "gift_tax_payable", "state_death_tax_deduction", "dsue_amount", "restored_exclusion_amount",
    "applicable_credit_adjustment", "foreign_death_tax_credit",
    "prior_transfer_credit", "pre1977_gift_tax_credit",
    "canadian_protocol_credit", "prior_payments",
})


UNIFIED_RATE_TABLE = (
    (money("0"), money("0"), money("0.18")),
    (money("10000"), money("1800"), money("0.20")),
    (money("20000"), money("3800"), money("0.22")),
    (money("40000"), money("8200"), money("0.24")),
    (money("60000"), money("13000"), money("0.26")),
    (money("80000"), money("18200"), money("0.28")),
    (money("100000"), money("23800"), money("0.30")),
    (money("150000"), money("38800"), money("0.32")),
    (money("250000"), money("70800"), money("0.34")),
    (money("500000"), money("155800"), money("0.37")),
    (money("750000"), money("248300"), money("0.39")),
    (money("1000000"), money("345800"), money("0.40")),
)


def unified_rate_tax(amount):
    """2025 Form 706 Table A—Unified Rate Schedule."""
    for threshold, base_tax, rate in reversed(UNIFIED_RATE_TABLE):
        if amount >= threshold:
            return (base_tax + rate * (amount - threshold)).quantize(CENT)
    return ZERO


_BASIC_EXCLUSION_BY_YEAR = {
    "1978": money("134000"), "1979": money("147333"),
    "1980": money("161563"), "1981": money("175625"),
    "1982": money("225000"), "1983": money("275000"),
    "1984": money("325000"), "1985": money("400000"),
    "1986": money("500000"),
    **{str(year): money("600000") for year in range(1987, 1998)},
    "1998": money("625000"), "1999": money("650000"),
    "2000": money("675000"), "2001": money("675000"),
    **{str(year): money("1000000") for year in range(2002, 2011)},
    "2011": money("5000000"), "2012": money("5120000"),
    "2013": money("5250000"), "2014": money("5340000"),
    "2015": money("5430000"), "2016": money("5450000"),
    "2017": money("5490000"), "2018": money("11180000"),
    "2019": money("11400000"), "2020": money("11580000"),
    "2021": money("11700000"), "2022": money("12060000"),
    "2023": money("12920000"), "2024": money("13610000"),
    "2025": money("13990000"),
}
_BASIC_EXCLUSION_BY_PERIOD = {
    "1977-Q1-Q2": money("30000"), "1977-Q3-Q4": money("120667"),
}
for _gift_year in range(1978, 1982):
    for _quarter in range(1, 5):
        _BASIC_EXCLUSION_BY_PERIOD[f"{_gift_year}-Q{_quarter}"] = (
            _BASIC_EXCLUSION_BY_YEAR[str(_gift_year)])
_BASIC_EXCLUSION_BY_PERIOD.update({
    year: exclusion for year, exclusion in _BASIC_EXCLUSION_BY_YEAR.items()
    if int(year) >= 1982
})


def _taxable_gift_amount_for_tax(tax):
    """Invert the IRS Taxable Gift Amount Table for a tax amount."""
    tax = max(tax, ZERO)
    for index, (_, base_tax, rate) in enumerate(UNIFIED_RATE_TABLE):
        upper_tax = (UNIFIED_RATE_TABLE[index + 1][1]
                     if index + 1 < len(UNIFIED_RATE_TABLE) else None)
        if upper_tax is None or tax <= upper_tax:
            threshold = UNIFIED_RATE_TABLE[index][0]
            amount = threshold + (tax - base_tax) / rate
            return max(amount, ZERO).quantize(CENT, rounding=ROUND_HALF_UP)
    return ZERO


def compute_line7_history(review, *, expected_adjusted_taxable_gifts, tax_year):
    """Compute the supported 2025 Line 7 worksheet from reviewed gift history."""
    if not isinstance(review, Mapping) or set(review) != {
            "pre1977_specific_exemption", "pre1977_taxable_gifts",
            "special_gift_tax_adjustments_confirmed_zero", "periods"}:
        _refused("Line 7 worksheet", "Line 7 history requires the pre-1977 exclusion/gift amounts, the special-gift adjustment confirmation, and reviewed gift periods.",
                 "Provide all four worksheet fields, entering zero explicitly where applicable.")
    if (type(review["special_gift_tax_adjustments_confirmed_zero"]) is not bool
            or not review["special_gift_tax_adjustments_confirmed_zero"]):
        _refused("Line 7 worksheet", "The Line 7 workpaper does not calculate special treatment of split gifts or spouse-paid gift tax.",
                 "Confirm those Part B adjustments are zero or use a completed reviewed special split-gift workpaper.")
    specific_exemption = _amount(
        "Line 7 worksheet pre-1977 specific exemption",
        review["pre1977_specific_exemption"])
    pre1977_gifts = _amount("Line 7 worksheet pre-1977 taxable gifts",
                            review["pre1977_taxable_gifts"])
    if specific_exemption > money("30000"):
        _refused("Line 7 worksheet", "The pre-1977 specific exemption cannot exceed $30,000.",
                 "Reconcile the exemption to the amount allowed on pre-1977 gift returns.")
    periods = review["periods"]
    if not isinstance(periods, list) or len(periods) > len(_BASIC_EXCLUSION_BY_PERIOD):
        _refused("Line 7 worksheet", "Line 7 history has too many period records.",
                 "Enter each post-1976 period with taxable gifts, applied DSUE/restored exclusion, and no duplicate periods.")
    prior_gifts = pre1977_gifts
    prior_cumulative_tax = unified_rate_tax(pre1977_gifts)
    post1977_gifts = ZERO
    credit_used_prior = ZERO
    line7_total = ZERO
    taxable_gifts_taxed = ZERO
    rows = []
    seen = set()
    previous_order = -1
    order = {period: index for index, period in enumerate(_BASIC_EXCLUSION_BY_PERIOD)}
    for index, raw in enumerate(periods, 1):
        line = f"Line 7 worksheet period {index}"
        if not isinstance(raw, Mapping) or set(raw) != {
                "period", "taxable_gifts", "dsue_restored_exclusion_applied"}:
            _refused(line, "Gift-period record is malformed.",
                     "Provide period, taxable_gifts, and dsue_restored_exclusion_applied.")
        period = raw["period"]
        if not isinstance(period, str) or period not in order or int(period[:4]) > tax_year:
            _refused(line, "Gift period is outside the supported 1977-2025 exclusion table.",
                     "Use 1977 half-year periods, 1978-1981 calendar quarters, or calendar years from 1982 through the decedent's year of death.")
        if period in seen or order[period] <= previous_order:
            _refused(line, "Gift periods must be unique and ordered from earliest to latest.",
                     "Sort the reviewed periods chronologically and combine any duplicate period amounts.")
        seen.add(period)
        previous_order = order[period]
        gifts = _amount(f"{line} taxable gifts", raw["taxable_gifts"])
        applied_exclusion = _amount(
            f"{line} DSUE/restored exclusion applied",
            raw["dsue_restored_exclusion_applied"])
        cumulative_gifts = prior_gifts + gifts
        post1977_gifts += gifts
        tax_cumulative = unified_rate_tax(cumulative_gifts)
        tax_prior = prior_cumulative_tax
        tax_period_gifts = tax_cumulative - tax_prior
        basic_exclusion = _BASIC_EXCLUSION_BY_PERIOD[period]
        applicable_credit = max(
            unified_rate_tax(basic_exclusion + applied_exclusion)
            - min((specific_exemption * money("0.20")).quantize(
                CENT, rounding="ROUND_HALF_UP"), money("6000")), ZERO)
        credit_available = max(applicable_credit - credit_used_prior, ZERO)
        credit_used = min(tax_period_gifts, credit_available)
        tax_payable = tax_period_gifts - credit_used
        tax_after_period = tax_cumulative - tax_payable
        cumulative_gifts_not_taxed = _taxable_gift_amount_for_tax(tax_after_period)
        gifts_taxed = (cumulative_gifts - cumulative_gifts_not_taxed
                       if tax_payable > ZERO else ZERO)
        rows.append({
            "a": period, "b": gifts, "c": prior_gifts, "d": cumulative_gifts,
            "e": tax_prior, "f": tax_cumulative, "g": tax_period_gifts,
            "h": applied_exclusion, "i": basic_exclusion,
            "j": basic_exclusion + applied_exclusion, "k": applicable_credit,
            "l": credit_used_prior, "m": credit_available, "n": credit_used,
            "o": tax_payable, "p": tax_after_period,
            "q": cumulative_gifts_not_taxed, "r": gifts_taxed,
        })
        line7_total += tax_payable
        taxable_gifts_taxed += gifts_taxed
        credit_used_prior += credit_used
        prior_gifts = cumulative_gifts
        prior_cumulative_tax = tax_cumulative
    if post1977_gifts != expected_adjusted_taxable_gifts:
        _refused("Line 7 worksheet", "Reviewed Line 7 gift history does not reconcile to Form 706 adjusted taxable gifts on line 4.",
                 "Reconcile the period totals to Worksheet TG and Form 706 line 4, including gifts excluded from adjusted taxable gifts.")
    return {"part_a": rows, "line7": line7_total,
            "cumulative_taxable_gifts_taxed": taxable_gifts_taxed,
            "pre1977_specific_exemption": specific_exemption,
            "pre1977_taxable_gifts": pre1977_gifts,
            "special_gift_tax_adjustments_confirmed_zero": True,
            "return_complete": False}


def compute_tax(*, gross_estate, deductions, adjusted_taxable_gifts, tax_review):
    """Compute bounded 2025 Form 706 Part II lines with reviewed Line 7."""
    gross = _amount("gross estate", gross_estate)
    deductions_amount = _amount("deductions", deductions)
    gifts = _amount("adjusted taxable gifts", adjusted_taxable_gifts)
    if not isinstance(tax_review, Mapping) or set(tax_review) != TAX_REVIEW_FIELDS:
        _refused("Part II", "Form 706 tax review must provide every supported deduction, exclusion, credit, and payment amount.",
                 "Provide all ten reviewed Form 706 Part II tax-review amounts, including the Line 7 worksheet result; enter zero explicitly when applicable.")
    values = {name: _amount(f"Part II {name}", tax_review[name])
              for name in TAX_REVIEW_FIELDS}
    if values["applicable_credit_adjustment"] > money("6000"):
        _refused("10", "The Form 706 applicable-credit adjustment cannot exceed $6,000.",
                 "Enter the reviewed adjustment allowed on Form 706 line 10, capped at $6,000.")
    taxable_before_state_tax = max(gross - deductions_amount, ZERO)
    state_tax_deduction = values["state_death_tax_deduction"]
    if state_tax_deduction > taxable_before_state_tax:
        _refused("3b", "State death tax deduction cannot exceed the taxable estate before that deduction.",
                 "Reconcile the state death tax deduction to Form 706 line 3a.")
    l = {"1": gross,
         "2": deductions_amount,
         "3a": taxable_before_state_tax,
         "3b": state_tax_deduction,
         "4": gifts,
         "7": values["gift_tax_payable"],
         "9a": BASIC_EXCLUSION_2025,
         "9b": values["dsue_amount"],
         "9c": values["restored_exclusion_amount"],
         "10": values["applicable_credit_adjustment"],
         "13": values["foreign_death_tax_credit"],
         "14": values["prior_transfer_credit"],
         "15": values["pre1977_gift_tax_credit"],
         "16": values["canadian_protocol_credit"],
         "19": ZERO,
         "21": values["prior_payments"]}
    l["3c"] = l["3a"] - l["3b"]
    l["5"] = l["3c"] + l["4"]
    l["6"] = unified_rate_tax(l["5"])
    if l["7"] > l["6"]:
        _refused("7", "Reviewed Form 706 line 7 cannot exceed line 6 tax on the cumulative taxable base.",
                 "Reconcile adjusted taxable gifts and the official Line 7 worksheet against Form 706 lines 5 and 6.")
    l["8"] = max(l["6"] - l["7"], ZERO)
    l["9d"] = l["9a"] + l["9b"] + l["9c"]
    l["9e"] = unified_rate_tax(l["9d"])
    l["11"] = max(l["9e"] - l["10"], ZERO)
    l["12"] = max(l["8"] - l["11"], ZERO)
    l["17"] = l["13"] + l["14"] + l["15"] + l["16"]
    l["18"] = max(l["12"] - l["17"], ZERO)
    l["20"] = l["18"] + l["19"]
    l["22"] = max(l["20"] - l["21"], ZERO)
    l["23a"] = max(l["21"] - l["20"], ZERO)
    return {line: amount for line, amount in l.items()}

def review_record(record):
    """Validate and calculate a reviewed Form 706 record."""
    required={"tax_year","gross_estate","deductions","adjusted_taxable_gifts",
              "portability_election","gst_tax","valuation_method"}
    allowed_fields = {
        frozenset(required), frozenset(required | {"tax_review"}),
        frozenset(required | {"portability_review"}),
        frozenset(required | {"tax_review", "portability_review"}),
        frozenset(required | {"prior_dsue_review"}),
        frozenset(required | {"tax_review", "prior_dsue_review"}),
        frozenset(required | {"portability_review", "prior_dsue_review"}),
        frozenset(required | {"tax_review", "portability_review", "prior_dsue_review"}),
        frozenset(required | {"line7_review"}),
        frozenset(required | {"tax_review", "line7_review"}),
        frozenset(required | {"portability_review", "line7_review"}),
        frozenset(required | {"tax_review", "portability_review", "line7_review"}),
        frozenset(required | {"prior_dsue_review", "line7_review"}),
        frozenset(required | {"tax_review", "prior_dsue_review", "line7_review"}),
        frozenset(required | {"portability_review", "prior_dsue_review", "line7_review"}),
        frozenset(required | {"tax_review", "portability_review", "prior_dsue_review", "line7_review"}),
    }
    if not isinstance(record, dict) or frozenset(record) not in allowed_fields:
        raise Form706DiagnosticError(make("blocker", "Form 706", "review record",
            "Form 706 review requires all bounded estate-workpaper fields.",
            "Provide estate categories, deductions, gifts, and explicit unsupported-feature controls."))
    return compute(**record)
