"""Massachusetts 2025 Form 1 (full-year resident): lines 2-55.

Sources (pinned in data/ma-2025-sources-sha256.json): 2025 Form 1 and the 2025 Form 1 instructions (marked
"Revised August 4, 2026"; a revision of the 2025 booklet).
  2: $4,400 single/MFS, $6,800 HOH, $8,800 joint; $1,000 per dependent, $1,700 per age-65 and $2,200 per blind box;
  10 = 3..9; 11 = up to $2,000 each; 14 = half of rent, up to $4,000 ($2,000 MFS); 17, 19 floor at zero;
  21 = 19 + 20; 22 = tax table to $24,000 (tax at 5% of the middle of each $50 row, $1 for $10-50, zero under
  $10), 5% above; 23 = 8.5% and 12% income; 4% surtax on taxable income over $1,083,150;
  No Tax Status (line 27): AGI worksheet line 7 not above $8,000 single, $14,400 HOH or $16,400 joint plus $1,000
  per dependent (none for MFS); Limited Income Credit (29): AGI up to $14,000 single, $25,200 HOH or $28,700 joint
  plus $1,750 per dependent; tax less 10% of AGI above the No Tax Status amount; 43 = 40% of federal EIC;
  46 = $440 per qualifying person (not MFS); 37, 48, 51, 52-55 as printed. Whole dollars, 50 cents up.
Refused: unreviewed input, part-year/nonresident (Form 1-NR/PY), unknown status, negative amounts (line 10 losses
in lines 6, 7 excepted), exemptions above line 17 when there is other taxable income typed without Schedules B and D, an amount
both typed and computed, EIC on MFS without the exception, line 53 above line 52.
Schedules B, D, X, Y, CB, the 4% Surtax schedule, the other-state credit and the health care penalty are in
state_ma_schedules; without them their totals are entered. The Massachusetts AGI is computed when it is left blank.
optional_rate: the voluntary 5.85% rate on lines 21 and Schedule D line 21.
Entered: 6, 7, 25, 26, 31 (Schedule CMS), 34, 36, 38-42, 47, 49, 50. Penalties and interest are not built.
"""
from decimal import Decimal

from taxora import state_ma_schedules as ma
from taxora._state_lines import ZERO, count, gate_inputs, nonneg, signed, status, whole
from taxora.entry_state_tables import grid
from taxora.release_scope import require_state_package

_P = "Massachusetts Form 1"
STATUSES = ("single", "mfj", "mfs", "hoh")
_PERSONAL = {"single": 4400, "mfs": 4400, "hoh": 6800, "mfj": 8800}
_NTS = {"single": (8000, 0, 14000, 0), "hoh": (14400, 1000, 25200, 1750), "mfj": (16400, 1000, 28700, 1750)}


def tax_on_5_percent_income(taxable_income):
    require_state_package("MA")
    t = nonneg(_P, "line 21", taxable_income)
    if t > 24000:
        return whole(t * Decimal("0.05"))
    if t < 10:
        return ZERO
    if t <= 50:
        return Decimal(1)
    return whole(((int(t) - 1) // 50 * 50 + Decimal(25)) * Decimal("0.05"))


def no_tax_status_and_limit(*, filing_status, ma_agi, dependents=0):
    """Return (qualifies for No Tax Status, the NTS amount, the limited income ceiling)."""
    require_state_package("MA")
    status(_P, filing_status, STATUSES)
    d = count(_P, "dependents", dependents)
    if filing_status == "mfs":
        return False, None, None
    base, per, ceiling, per_ceiling = _NTS[filing_status]
    floor = Decimal(base + per * d)
    return signed(ma_agi) <= floor, floor, Decimal(ceiling + per_ceiling * d)


DETAIL = {"33a": "Endangered Wildlife Conservation", "33b": "Organ Transplant", "33c": "HIV and Hepatitis Fund", "33d": "U.S. Olympic",
          "33e": "Military Family Relief", "33f": "Homeless Animal Prevention", "38a": "tax withheld, Forms W-2",
          "38b": "tax withheld, Forms 1099", "38c": "tax withheld, other forms"}
ENTRY_TABLES = {"details": grid(tuple((k, f"Line {k}: {v}") for k, v in DETAIL.items()), ("amount", "Amount")),
                "schedule_b": ma.SCHEDULE_B, "schedule_d": ma.SCHEDULE_D, "schedule_x": ma.SCHEDULE_X, "schedule_y": ma.SCHEDULE_Y,
                "schedule_cb": ma.SCHEDULE_CB, "other_states": ma.OTHER_STATE, "health": ma.HEALTH}
ENTRY_CAPTIONS = {
    "federal_income": "Line a: total federal income", "federal_agi": "Line b: federal adjusted gross income",
    "ma_agi": "Massachusetts AGI (blank: computed)", "wages": "Line 3: wages", "pensions": "Line 4: taxable pensions",
    "bank_interest": "Line 5: Massachusetts bank interest", "business_income": "Line 6a: business income or loss",
    "farm_income": "Line 6b: farm income or loss", "rental_pte_income": "Line 7: rental, partnership, S corporation, trust income",
    "unemployment": "Line 8a: unemployment", "lottery": "Line 8b: Massachusetts lottery", "other_income": "Line 9, if not from Schedule X",
    "retirement_paid": "Line 11a: Social Security, Medicare and retirement you paid", "spouse_retirement_paid": "Line 11b: spouse's",
    "rent_paid": "Line 14a: rent paid", "other_deductions": "Line 15, if not from Schedule Y",
    "interest_dividends": "Line 20, if not from Schedule B", "income_8_5": "Line 23a income, if not from Schedule B",
    "income_12": "Line 23b income, if not from Schedule B", "long_term_gain_income": "Taxable long-term gain, if not from Schedule D",
    "long_term_gain_tax": "Line 24, if not from Schedule D", "other_state_credit": "Line 30, if not from the rows below",
    "circuit_breaker": "Line 44, if not from Schedule CB", "health_penalty": "Line 35, if not from the worksheet",
    "contributions": "Line 33 total, if not typed by fund", "withholding": "Line 38 total, if not typed by form",
    "optional_rate": "Use the optional 5.85% rate", "child_family_persons": "Line 46a: persons for the Child and Family Tax Credit"}
ENTRY_CHOICES = {"filing_status": STATUSES}


def _one(name, line, typed, computed):
    """The computed amount; refused when the same line is also typed."""
    if computed is None:
        return typed
    if typed:
        raise ValueError(f"{name} line {line} is computed; clear the typed amount.")
    return computed


def detail_lines(name, details, known):
    """Typed detail lines with their totals: {"33a": ..., "33": total}. Used by Form 1 and Form 1-NR/PY."""
    require_state_package("MA")
    unknown = sorted(set(details or {}) - set(known))
    if unknown:
        raise ValueError(f"{name} has no entry line {unknown[0]}.")
    out = {k: nonneg(name, "line " + k, v.get("amount", "0")) for k, v in (details or {}).items()}
    totals = {}
    for k, v in out.items():
        totals[k[:2]] = totals.get(k[:2], ZERO) + v
    return {**out, **totals}


def compute_ma1(*, filing_status, ma_agi=None, wages="0", pensions="0", bank_interest="0", business_income="0",
                farm_income="0", rental_pte_income="0", unemployment="0", lottery="0", other_income="0",
                retirement_paid="0", spouse_retirement_paid="0", rent_paid="0", other_deductions="0", dependents=0,
                age_65_boxes=0, blind_boxes=0, medical_exemption="0", adoption_exemption="0",
                interest_dividends="0", income_8_5="0", income_12="0", long_term_gain_income="0",
                long_term_gain_tax="0", recapture="0", installment_tax="0", other_state_credit="0",
                other_credits="0", contributions="0", use_tax="0", health_penalty="0", amended_overpayment="0",
                withholding="0", prior_overpayment="0", estimated_payments="0", extension_payment="0",
                amended_paid="0", federal_eic="0", mfs_eic_exception=False, circuit_breaker="0",
                child_family_persons=0, other_refundable="0", excess_pfml="0", real_estate_withholding="0",
                apply_to_estimates="0", details=None, schedule_b=None, schedule_d=None, schedule_x=None, schedule_y=None,
                schedule_cb=None, other_states=(), health=None, m2210=None, optional_rate=False, federal_income="0", federal_agi="0", part_year_or_nonresident=False, reviewed=False):
    require_state_package("MA")
    gate_inputs(_P, reviewed, part_year_or_nonresident)
    status(_P, filing_status, STATUSES)
    n = lambda label, v: nonneg(_P, "line " + label, v)
    people = 2 if filing_status == "mfj" else 1
    deps = count(_P, "line 2b dependents", dependents)
    l = {"a": signed(federal_income), "b": signed(federal_agi), "2a": Decimal(_PERSONAL[filing_status]), "2b": Decimal(1000 * deps),
         "2c": Decimal(1700 * count(_P, "line 2c boxes", age_65_boxes, people)),
         "2d": Decimal(2200 * count(_P, "line 2d boxes", blind_boxes, people)),
         "2e": n("2e", medical_exemption), "2f": n("2f", adoption_exemption)}
    l["2g"] = sum((l[k] for k in ("2a", "2b", "2c", "2d", "2e", "2f")), ZERO)
    l["3"], l["4"], l["5"] = n("3", wages), n("4", pensions), n("5", bank_interest)
    l["6a"], l["6b"], l["7"] = signed(business_income), signed(farm_income), signed(rental_pte_income)
    extra, one = {}, lambda line, typed, computed: _one(_P, line, typed, computed)
    if schedule_x:
        extra["schedule_x"] = ma.schedule_x(amounts=schedule_x)
    l["8a"], l["8b"] = n("8a", unemployment), n("8b", lottery)
    l["9"] = one("9", n("9", other_income), extra["schedule_x"]["7"] if schedule_x else None)
    rate = Decimal("0.0585" if optional_rate else "0.05")
    l["10"] = sum((l[k] for k in ("3", "4", "5", "6a", "6b", "7", "8a", "8b", "9")), ZERO)
    l["11a"] = min(n("11a", retirement_paid), Decimal(2000))
    l["11b"] = min(n("11b", spouse_retirement_paid), Decimal(2000))
    if l["11b"] and filing_status != "mfj":
        raise ValueError(f"{_P} line 11b is only for a joint return.")
    l["14"] = min(whole(n("14a", rent_paid) / 2), Decimal(2000 if filing_status == "mfs" else 4000))
    y, adjustments = ma.schedule_y(amounts=schedule_y) if schedule_y else (None, ZERO)
    b = d = None
    if schedule_b or schedule_d:                           # without the exemptions first: AGI does not depend on them
        b, d, *_rest = ma.schedules_b_d(b=schedule_b, d=schedule_d)
    typed_20 = n("20", interest_dividends)
    agi = max(ZERO, max(ZERO, l["10"]) - adjustments) + (b["35"] + d["19"] if b else typed_20)
    agi = agi if ma_agi is None else signed(ma_agi)
    l["15"] = one("15", n("15", other_deductions), ma.finish_schedule_y(y, agi)["19"] if y else None)
    if y:
        extra["schedule_y"] = y
    l["16"] = l["11a"] + l["11b"] + l["14"] + l["15"]
    l["17"] = max(ZERO, l["10"] - l["16"])
    l["18"] = l["2g"]
    l["19"] = max(ZERO, l["17"] - l["18"])
    l["20"] = typed_20
    i85, i12, ltcg = n("23a", income_8_5), n("23b", income_12), n("24 income", long_term_gain_income)
    l["24"] = n("24", long_term_gain_tax)
    if b:
        excess = ZERO if filing_status == "mfs" else max(ZERO, l["18"] - l["17"])
        b, d, by_85, by_12 = ma.schedules_b_d(b=schedule_b, d=schedule_d, excess_exemptions=str(excess), rate=rate)
        l["20"], i85, i12 = one("20", l["20"], b["38"]), one("23a", i85, by_85), one("23b", i12, by_12)
        ltcg, l["24"] = one("24", ltcg, d["21"]), one("24", l["24"], d["22"])
        extra.update({k: v for k, v, used in (("schedule_b", b, schedule_b or d["12"] or d["14"]), ("schedule_d", d, schedule_d)) if used})
    elif l["18"] > l["17"] and (l["20"] or i85 or i12 or ltcg or l["24"]):
        raise ValueError(f"{_P} excess exemptions against other income are not supported.")
    l["21"] = l["19"] + l["20"]
    l["22"] = whole(l["21"] * rate) if optional_rate else tax_on_5_percent_income(str(l["21"]))
    l["23a_income"], l["23b_income"] = i85, i12
    l["23a"], l["23b"] = whole(i85 * Decimal("0.085")), whole(i12 * Decimal("0.12"))
    l["23"] = whole(i85 * Decimal("0.085")) + whole(i12 * Decimal("0.12"))
    l["25"], l["26"] = n("25", recapture), n("26", installment_tax)
    l["28a"] = l["22"] + l["23"] + l["24"] + l["25"] + l["26"]
    extra["schedule_4"] = ma.surtax(l["19"], l["20"] + i85 + i12, ltcg)
    l["28b"] = extra["schedule_4"]["7"] if extra["schedule_4"] else ZERO
    l["28"] = l["28a"] + l["28b"]
    qualifies, floor, ceiling = no_tax_status_and_limit(filing_status=filing_status, ma_agi=str(agi), dependents=deps)
    l["27"] = qualifies
    l["29"], l["30"], l["31"] = ZERO, n("30", other_state_credit), n("31", other_credits)
    if qualifies:
        l["28"] = l["25"] + l["26"]
        l["30"] = ZERO
    elif floor is not None and agi <= ceiling:
        base = l["28"] - l["25"] - l["26"]
        l["29"] = max(ZERO, base - whole((agi - floor) * Decimal("0.10")))
    if other_states:
        if l["28b"]:
            raise ValueError(f"{_P} line 30 with the 4% surtax needs the online Schedule OJC worksheet; enter the credit.")
        ojc = extra["schedule_ojc"] = ma.other_state_credit(
            states=other_states, limited_credit=l["29"], five=(l["10"], whole(l["19"] * rate)),
            short=(b["7"] + b["13c"], whole(l["20"] * rate) + l["23"]) if b else (l["20"], whole(l["20"] * rate)),
            long=(d["13"], l["24"]) if d else (ltcg, l["24"]))
        l["30"] = ZERO if qualifies else one("30", l["30"], ojc["total"])
    people_hc = ma.health_penalty(**health) if health else None
    if schedule_cb:
        cb = extra["schedule_cb"] = ma.schedule_cb(filing_status=filing_status, five_percent_income=l["10"], agi_adjustments=adjustments,
                                                   b=b, d=d, line_20=l["20"], exemptions=l["2b"] + l["2c"] + l["2d"], **schedule_cb)
    more = detail_lines(_P, details, DETAIL)
    l["32"] = max(ZERO, l["28"] - l["29"] - l["30"] - l["31"])
    for line, value in (("33", contributions), ("34", use_tax), ("35", health_penalty),
                        ("36", amended_overpayment)):
        l[line] = one(line, n(line, value), more.get(line))
    if people_hc:
        l["35"] = one("35", l["35"], sum(people_hc))
        l["35a"], l["35b"] = people_hc
        extra["schedule_hc"] = ma.health_lines(**health)
    l["37"] = l["32"] + l["33"] + l["34"] + l["35"] + l["36"]
    for line, value in (("38", withholding), ("39", prior_overpayment), ("40", estimated_payments),
                        ("41", extension_payment), ("42", amended_paid), ("44", circuit_breaker),
                        ("47", other_refundable), ("49", excess_pfml), ("50", real_estate_withholding)):
        l[line] = one(line, n(line, value), more.get(line))
    if schedule_cb:
        l["44"] = one("44", l["44"], cb["credit"])
    l.update({k: v for k, v in more.items() if len(k) == 3})
    eic = n("43b", federal_eic)
    if eic and filing_status == "mfs" and not mfs_eic_exception:
        raise ValueError(f"{_P} line 43 is not allowed for married filing separately without the exception.")
    l["14a"], l["43b"], l["46a"] = n("14a", rent_paid), eic, Decimal(child_family_persons)
    l["43"] = whole(eic * Decimal("0.40"))
    persons = count(_P, "line 46 persons", child_family_persons)
    if persons and filing_status == "mfs":
        raise ValueError(f"{_P} line 46 is not allowed for married filing separately.")
    l["46"] = Decimal(440 * persons)
    l["48"] = l["43"] + l["44"] + l["46"] + l["47"]
    l["51"] = sum((l[k] for k in ("38", "39", "40", "41", "42", "48", "49", "50")), ZERO)
    l["52"], l["55"] = max(ZERO, l["51"] - l["37"]), max(ZERO, l["37"] - l["51"])
    l["53"] = n("53", apply_to_estimates)
    if l["53"] > l["52"]:
        raise ValueError(f"{_P} line 53 cannot exceed the line 52 overpayment.")
    l["54"] = l["52"] - l["53"]
    if m2210 is not None:
        extra["m2210"] = _m2210(m2210, line1=l["28"], line2=l["29"] + l["30"] + l["31"] + l["48"], withholding=l["38"])
        l["m2210_penalty"] = extra["m2210"]["penalty"]
    l["ma_agi"] = agi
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
