"""Massachusetts 2025 Form 1-NR/PY (nonresident or part-year resident): lines 3-59.

Sources (pinned in data/ma-2025-sources-sha256.json): 2025 Form 1-NR/PY, its instructions and the schedules of
state_ma_schedules.
  3 = days / 365 (four places); 12 = 5..11; 13g = income x inside days / (inside + outside days); 14g = Massachusetts income /
  (Massachusetts + other income), four places; 22 = exemptions x line 14g (nonresident) or line 3 (part-year);
  21, 23 floor at zero; tax, 8.5% and 12% income, long-term gain and surtax as on Form 1; 32 = 32a + 32b - 32c;
  No Tax Status and Limited Income Credit from Schedule NTS-L-NR/PY; 47 and 50 = the Form 1 credit x line 3.
A nonresident's Schedule Y lines 3, 6, 8, 9c, 10, 12, 15, 18a and 18b are typed in full and multiplied by line 14g.
Refused: unreviewed input, both a nonresident and a part-year resident in one year (Schedule R/NR), composite returns, a nonresident's
lines 34, 39, 47, 48 or 50, Schedule Y lines 11 and 16, line 32c without surtax, an amount both typed and computed.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora import state_ma_schedules as ma
from taxora._state_lines import ZERO, count, nonneg, signed, status, whole
from taxora.entry_state_tables import grid
from taxora.release_scope import require_state_package
from taxora.state_ma_form1 import STATUSES, _PERSONAL, detail_lines, tax_on_5_percent_income

_P = "Massachusetts Form 1-NR/PY"
DETAIL = {"37a": "Endangered Wildlife Conservation", "37b": "Organ Transplant", "37c": "HIV and Hepatitis Fund", "37d": "U.S. Olympic",
          "37e": "Military Family Relief", "37f": "Homeless Animal Prevention", "42a": "tax withheld, Forms W-2",
          "42b": "tax withheld, Forms 1099", "42c": "tax withheld, other forms"}
ENTRY_TABLES = {"details": grid(tuple((k, f"Line {k}: {v}") for k, v in DETAIL.items()), ("amount", "Amount")),
                "schedule_b": ma.SCHEDULE_B, "schedule_d": ma.SCHEDULE_D, "schedule_x": ma.SCHEDULE_X, "schedule_y": ma.SCHEDULE_Y,
                "schedule_cb": ma.SCHEDULE_CB, "other_states": ma.OTHER_STATE, "health": ma.HEALTH}
ENTRY_CHOICES = {"filing_status": STATUSES, "residency": ("nonresident", "part-year")}
ENTRY_CAPTIONS = {
    "resident_days": "Line 3: days as a Massachusetts resident", "federal_income": "Line a: total federal income",
    "federal_agi": "Line b: federal adjusted gross income", "medical_exemption": "Line 4e: medical and dental",
    "adoption_exemption": "Line 4f: adoption fee", "wages": "Line 5: wages", "pensions": "Line 6: taxable pensions",
    "bank_interest": "Line 7: Massachusetts bank interest", "business_income": "Line 8a: business income or loss",
    "farm_income": "Line 8b: farm income or loss", "rental_pte_income": "Line 9: rental, partnership, S corporation, trust income",
    "unemployment": "Line 10a: unemployment", "lottery": "Line 10b: Massachusetts lottery", "days_outside": "Line 13a: working days outside Massachusetts",
    "days_inside": "Line 13b: working days inside Massachusetts", "nonworking_days": "Line 13d: nonworking days",
    "apportioned_wages": "Line 13f: wages to apportion (the share is added to line 5)", "other_state_income": "Line 14e: income from outside Massachusetts",
    "retirement_paid": "Line 15a: Social Security, Medicare and retirement you paid", "spouse_retirement_paid": "Line 15b: spouse's",
    "rent_paid": "Line 18a: Massachusetts rent paid", "only_home_here": "Line 18: nonresident with no home elsewhere",
    "recapture": "Line 29: credit recapture", "installment_tax": "Line 30: tax on installment sales",
    "composite_tax": "Line 32c: composite tax paid for you", "unreported_income": "Schedule NTS-L line 7: income not on this return",
    "unreported_adjustments": "Schedule NTS-L line 9: other adjustments", "other_credits": "Line 35: Schedule CMS credits",
    "use_tax": "Line 38: use tax", "amended_overpayment": "Line 40: amended return only", "prior_overpayment": "Line 43: 2024 overpayment applied",
    "estimated_payments": "Line 44: estimated payments", "extension_payment": "Line 45: extension payment", "amended_paid": "Line 46: amended return only",
    "federal_eic": "Line 47b: federal earned income credit", "child_family_persons": "Line 50a: persons for the Child and Family Tax Credit",
    "other_refundable": "Line 51: other refundable credits", "excess_pfml": "Line 53: excess paid family leave withholding",
    "real_estate_withholding": "Line 54: withholding on real estate sales", "apply_to_estimates": "Line 57: applied to 2026",
    "optional_rate": "Use the optional 5.85% rate"}


def _ratio(top, bottom):
    return min(Decimal(1), (max(ZERO, top) / bottom).quantize(Decimal("0.0001"), ROUND_HALF_UP)) if bottom > 0 else ZERO


def compute_1nrpy(*, filing_status, residency, resident_days=0, federal_income="0", federal_agi="0", dependents=0, age_65_boxes=0,
                  blind_boxes=0, medical_exemption="0", adoption_exemption="0", wages="0", pensions="0", bank_interest="0",
                  business_income="0", farm_income="0", rental_pte_income="0", unemployment="0", lottery="0", days_outside=0,
                  days_inside=0, nonworking_days=0, apportioned_wages="0", other_state_income="0", retirement_paid="0",
                  spouse_retirement_paid="0", rent_paid="0", only_home_here=False, m2210=None, schedule_x=None, schedule_y=None, schedule_b=None,
                  schedule_d=None, recapture="0", installment_tax="0", composite_tax="0", unreported_income="0",
                  unreported_adjustments="0", other_states=(), other_credits="0", details=None, use_tax="0", health=None,
                  amended_overpayment="0", prior_overpayment="0", estimated_payments="0", extension_payment="0", amended_paid="0",
                  federal_eic="0", mfs_eic_exception=False, schedule_cb=None, child_family_persons=0, other_refundable="0",
                  excess_pfml="0", real_estate_withholding="0", apply_to_estimates="0", optional_rate=False, reviewed=False):
    require_state_package("MA")
    if not reviewed:
        raise ValueError(f"{_P} input must be reviewed.")
    status(_P, filing_status, STATUSES)
    if residency not in ("nonresident", "part-year"):
        raise ValueError(f"{_P} residency must be nonresident or part-year; both in one year needs Schedule R/NR, which is not built.")
    part = residency == "part-year"
    n = lambda label, v: nonneg(_P, "line " + label, v)
    days = count(_P, "line 3 days", resident_days, 365)
    if part != bool(days):
        raise ValueError(f"{_P} line 3 days are entered by part-year residents only.")
    if not part and (other_states or health or schedule_cb or child_family_persons or n("47b", federal_eic)):
        raise ValueError(f"{_P} lines 34, 39, 47, 48 and 50 are not for nonresidents.")
    people = 2 if filing_status == "mfj" else 1
    deps, rate, extra = count(_P, "line 4b dependents", dependents), Decimal("0.0585" if optional_rate else "0.05"), {}
    l = {"a": signed(federal_income), "b": signed(federal_agi), "3_days": Decimal(days), "3": _ratio(Decimal(days), Decimal(365)),
         "4a": Decimal(_PERSONAL[filing_status]), "4b": Decimal(1000 * deps),
         "4c": Decimal(1700 * count(_P, "line 4c boxes", age_65_boxes, people)),
         "4d": Decimal(2200 * count(_P, "line 4d boxes", blind_boxes, people)),
         "4e": n("4e", medical_exemption), "4f": n("4f", adoption_exemption)}
    l["4g"] = sum((l["4" + k] for k in "abcdef"), ZERO)
    outside, inside = count(_P, "line 13a", days_outside, 366), count(_P, "line 13b", days_inside, 366)
    share = n("13f", apportioned_wages)
    if share:
        if part or not outside + inside:
            raise ValueError(f"{_P} line 13 needs a nonresident's working days inside and outside Massachusetts.")
        l["13a"], l["13b"], l["13c"] = Decimal(outside), Decimal(inside), Decimal(outside + inside)
        l["13d"] = Decimal(count(_P, "line 13d", nonworking_days, 366))
        l["13e"], l["13f"] = _ratio(l["13b"], l["13c"]), share
        l["13g"] = whole(share * l["13e"])
    if schedule_x:
        extra["schedule_x"] = ma.schedule_x(amounts=schedule_x)
    l["5"], l["6"], l["7"] = n("5", wages) + l.get("13g", ZERO), n("6", pensions), n("7", bank_interest)
    l["8a"], l["8b"], l["9"] = signed(business_income), signed(farm_income), signed(rental_pte_income)
    l["8"] = l["8a"] + l["8b"]
    l["10a"], l["10b"] = n("10a", unemployment), n("10b", lottery)
    l["11"] = extra["schedule_x"]["7"] if schedule_x else ZERO
    l["12"] = sum((l[k] for k in ("5", "6", "7", "8", "9", "10a", "10b", "11")), ZERO)
    b = d = None
    if schedule_b or schedule_d:
        b, d, *_rest = ma.schedules_b_d(b=schedule_b, d=schedule_d, resident=False)
    if not part:
        l["14a"] = max(ZERO, l["12"])
        l["14c"] = b["7"] + b["13c"] + max(ZERO, d["13"]) if b else ZERO
        l["14d"], l["14e"] = l["14a"] + l["14c"], n("14e", other_state_income)
        l["14f"] = l["14d"] + l["14e"]
        l["14g"] = _ratio(l["14d"], l["14f"])
    elif n("14e", other_state_income):
        raise ValueError(f"{_P} line 14 is for nonresidents.")
    l["15a"], l["15b"] = min(n("15a", retirement_paid), Decimal(2000)), min(n("15b", spouse_retirement_paid), Decimal(2000))
    if l["15b"] and filing_status != "mfj":
        raise ValueError(f"{_P} line 15b is only for a joint return.")
    l["18a"] = n("18a", rent_paid)
    if l["18a"] and not part and not only_home_here:
        raise ValueError(f"{_P} line 18 is for a nonresident only when there is no home outside Massachusetts.")
    l["18"] = min(whole(l["18a"] / 2), Decimal(2000 if filing_status == "mfs" else 4000))
    adjustments = l["19"] = ZERO
    if schedule_y:
        y, adjustments = ma.schedule_y(amounts=schedule_y, ratio=None if part else l["14g"])
        extra["schedule_y"] = ma.finish_schedule_y(y, ZERO, resident=False)
        l["19"] = y["19"]
    l["20"] = l["15a"] + l["15b"] + l["18"] + l["19"]
    l["21"] = max(ZERO, l["12"] - l["20"])
    l["22a"] = l["4g"]
    l["22"] = whole(l["22a"] * (l["3"] if part else l["14g"]))
    l["23"] = max(ZERO, l["21"] - l["22"])
    l["24"] = l["28"] = i85 = i12 = gain = ZERO
    if b:
        excess = ZERO if filing_status == "mfs" else max(ZERO, l["22"] - l["21"])
        b, d, i85, i12 = ma.schedules_b_d(b=schedule_b, d=schedule_d, excess_exemptions=str(excess), rate=rate, resident=False)
        l["24"], gain, l["28"] = b["38"], d["21"], d["22"]
        extra["schedule_b"] = b
        if schedule_d:
            extra["schedule_d"] = d
    l["25"] = l["23"] + l["24"]
    l["26"] = whole(l["25"] * rate) if optional_rate else tax_on_5_percent_income(str(l["25"]))
    l["27a_income"], l["27b_income"] = i85, i12
    l["27a"], l["27b"] = whole(i85 * Decimal("0.085")), whole(i12 * Decimal("0.12"))
    l["27"] = l["27a"] + l["27b"]
    l["29"], l["30"] = n("29", recapture), n("30", installment_tax)
    l["32a"] = l["26"] + l["27"] + l["28"] + l["29"] + l["30"]
    extra["schedule_4"] = ma.surtax(l["23"], l["24"] + i85 + i12, gain)
    l["32b"], l["32c"] = extra["schedule_4"]["7"] if extra["schedule_4"] else ZERO, n("32c", composite_tax)
    if l["32c"] and (part or not l["32b"]):
        raise ValueError(f"{_P} line 32c is only for a nonresident with 4% surtax.")
    l["32"] = max(ZERO, l["32a"] + l["32b"] - l["32c"])
    nts, qualifies = ma.nts_nr(filing_status=filing_status, dependents=deps, line_12=l["12"], adjustments=adjustments,
                               line_5=b["35"] if b else ZERO, line_6=d["19"] if b else ZERO, tax=l["32"] - l["29"] - l["30"],
                               other_income=unreported_income, other_adjustments=unreported_adjustments)
    if qualifies or nts["17"]:
        extra["schedule_nts"] = nts
    l["31"], l["33"] = qualifies, nts["17"]
    if qualifies:
        l["32"] = l["29"] + l["30"]
    l["34"], l["35"] = ZERO, n("35", other_credits)
    if other_states:
        if l["32b"]:
            raise ValueError(f"{_P} line 34 with the 4% surtax needs the online Schedule OJC worksheet.")
        ojc = extra["schedule_ojc"] = ma.other_state_credit(
            states=other_states, limited_credit=l["33"], five=(l["12"], whole(l["23"] * rate)),
            short=(b["7"] + b["13c"], whole(l["24"] * rate) + l["27"]) if b else (ZERO, ZERO), long=(d["13"], l["28"]) if b else (ZERO, ZERO))
        l["34"] = ZERO if qualifies else ojc["total"]
    l["36"] = max(ZERO, l["32"] - l["33"] - l["34"] - l["35"])
    more = detail_lines(_P, details, DETAIL)
    l.update(more)
    l["37"], l["42"] = more.get("37", ZERO), more.get("42", ZERO)
    l["38"] = n("38", use_tax)
    l["39a"], l["39b"] = ma.health_penalty(**health) if health else (ZERO, ZERO)
    extra["schedule_hc"] = ma.health_lines(**health) if health else None
    l["39"], l["40"] = l["39a"] + l["39b"], n("40", amended_overpayment)
    l["41"] = sum((l[str(k)] for k in range(36, 41)), ZERO)
    for line, value in (("43", prior_overpayment), ("44", estimated_payments), ("45", extension_payment), ("46", amended_paid),
                        ("51", other_refundable), ("53", excess_pfml), ("54", real_estate_withholding)):
        l[line] = n(line, value)
    l["47b"] = n("47b", federal_eic)
    if l["47b"] and filing_status == "mfs" and not mfs_eic_exception:
        raise ValueError(f"{_P} line 47 is not allowed for married filing separately without the exception.")
    l["47c"] = whole(l["47b"] * Decimal("0.40"))
    l["47"], l["48"] = whole(l["47c"] * l["3"]), ZERO
    if schedule_cb:
        cb = extra["schedule_cb"] = ma.schedule_cb(filing_status=filing_status, five_percent_income=l["12"], agi_adjustments=adjustments,
                                                   b=b, d=d, line_20=ZERO, exemptions=l["4b"] + l["4c"] + l["4d"], **schedule_cb)
        l["48"] = cb["credit"]
    persons = count(_P, "line 50 persons", child_family_persons)
    if persons and filing_status == "mfs":
        raise ValueError(f"{_P} line 50 is not allowed for married filing separately.")
    l["50a"], l["50b"] = Decimal(persons), Decimal(440 * persons)
    l["50"] = whole(l["50b"] * l["3"])
    l["52"] = l["47"] + l["48"] + l["50"] + l["51"]
    l["55"] = sum((l[str(k)] for k in (42, 43, 44, 45, 46, 52, 53, 54)), ZERO)
    l["56"], l["59"] = max(ZERO, l["55"] - l["41"]), max(ZERO, l["41"] - l["55"])
    l["57"] = n("57", apply_to_estimates)
    if l["57"] > l["56"]:
        raise ValueError(f"{_P} line 57 cannot exceed the line 56 overpayment.")
    l["58"] = l["56"] - l["57"]
    if m2210 is not None:
        extra["m2210"] = _m2210(m2210, line1=l["32a"] + l["32b"],
                                line2=l["32c"] + l["33"] + l["34"] + l["35"] + l["52"], withholding=l["42"])
        l["m2210_penalty"] = extra["m2210"]["penalty"]
    l.update({k: v for k, v in extra.items() if v})
    return l


def _m2210(given, **lines):
    """Form M-2210 with its Part 1 lines 1 and 2 and the withholding from this return."""
    from taxora.state_ma_m2210 import compute_m2210
    given = {**given}
    if set(given) & set(lines):
        raise ValueError(f"{_P}: Form M-2210 takes its tax, credits and withholding from this return.")
    return compute_m2210(**lines, **given)


from taxora.entry_state_tables import record as _record, tuples as _tuples  # noqa: E402

_COLS4 = _record(("a", "Column A"), ("b", "Column B"), ("c", "Column C"), ("d", "Column D"))
ENTRY_TABLES = {**ENTRY_TABLES, "m2210": _record(
    ("prior_year_tax", "M-2210 line 5: 2024 tax after credits (blank with no full-year 2024 return)"),
    ("farmer", "Qualified farmer or fisherman", "bool"),
    ("estimated_payments", "Line 9: estimated tax paid for each installment", _COLS4),
    ("withheld", "Line 9: tax actually withheld for each installment", _COLS4),
    ("later_payments", "Payments after the due dates", _tuples(("date", "Date (YYYY-MM-DD)"), ("amount", "Amount"))),
    ("annualized_line31", "Line 8 from Part 3 line 31 (annualized)", _COLS4))}
