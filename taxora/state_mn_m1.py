"""Minnesota 2025 Form M1 (resident; part-year and nonresident with Schedule M1NR).

Sources (pinned in data/mn-2025-sources-sha256.json): m1-25.pdf and m1-inst-25.pdf. Whole dollars (instructions:
"Round the dollar amounts to the nearest dollar").
  Line 4 standard deduction: table by status and 65-or-older/blind boxes; AGI (line 1) above $238,950 ($119,475 married
  filing separately) reduces it (Worksheet A: 3% of the excess up to $330,300, plus 10% above $330,300, never more than
  80% of it; Worksheet B above $1,083,150 leaves 20%). Itemized deductions (Schedule M1SA) are entered instead.
  Line 5 exemptions: $5,200 per dependent, reduced 2% per $2,500 ($1,250 MFS) or part of it of AGI above $358,550 joint,
  $239,050 single, $298,800 head of household, $179,275 MFS; zero when the excess is above $122,500 ($61,250).
  3 = 1 + 2; 8 = 4 + 5 + 6 + 7; 9 = 3 - 8 (zero if not positive).
  10: line 9 under $86,800 uses the tax table ($100 rows at the midpoint; rows 0-20 and 20-100 as printed), else the
  rate schedules (5.35/6.80/7.85/9.85%). The formula reproduces the printed table rows (checked 2026-12-22).
  12 = 10 + 11; 13 = 12 (resident) or 12 x M1NR line 30; 15 = 13 + 14a + 14b; 17 = 15 - 16; 19 = 17 + 18; 23 = 20 + 21 + 22;
  24 and 26 are after the line 27 penalty.
  A person claimed as a dependent: standard deduction = earned income + $350 (at least $1,250), up to the usual amount; no exemptions.
The schedules are in state_mn_schedules; without one of them its total is entered.
Entered: AMT (unless Schedule M1MT is given, as m1mt; Schedule M1MTC then fills M1C line 18 when given as m1mtc),
other taxes on line 14a, Schedule M15 penalty (unless given as m15, state_mn_m15), line 28.
Refused: part-year or nonresident without Schedule M1NR, unreviewed input, unknown status, an amount both typed and computed, married
filing separately when the spouse itemizes without itemized input, credits a nonresident or a dependent cannot claim.
"""
from decimal import Decimal, ROUND_CEILING

from taxora import state_mn_schedules as mn
from taxora.entry_state_tables import grid
from taxora.release_scope import require_state_package
from taxora.whole_dollars import ZERO, amount, check_common, count, signed, whole

FEDERAL = {"a": "wages", "b": "IRA, pensions and annuities", "c": "unemployment", "d": "federal taxable income", "e": "Social Security benefits",
           "f": "taxable Social Security benefits"}
ENTRY_TABLES = {
    "federal": grid(tuple((k, f"Box {k.upper()}: {v}") for k, v in FEDERAL.items()), ("amount", "Amount")),
    "m1m": mn.M1M, "m1mb": mn.M1MB, "m1sa": mn.M1SA, "m1nr": mn.M1NR, "m1c": mn.M1C, "m1ref": mn.M1REF, "social_security": mn.SOCIAL_SECURITY,
    "child_credits": mn.CHILD_CREDITS, "renter": mn.RENT, "child_care": mn.CHILD_CARE, "marriage": mn.MARRIAGE, "other_states": mn.OTHER_STATES,
    "long_term_care": mn.LONG_TERM_CARE, "w2s": mn.W2S, "forms_1099": mn.FORMS_1099, "entities": mn.ENTITIES}
ENTRY_CAPTIONS = {
    "federal_agi": "Line 1: federal adjusted gross income", "additions": "Line 2, if not from Schedules M1M and M1MB",
    "itemized_deductions": "Line 4: itemized deductions, if not from Schedule M1SA", "state_refund": "Line 6: state income tax refund",
    "subtractions": "Line 7, if not from Schedules M1M and M1MB", "amt": "Line 11: alternative minimum tax (M1MT)",
    "other_taxes": "Line 14a: other taxes", "advance_ctc_repayment": "Line 14b, if not from Schedule M1CWFC",
    "nonrefundable_credits": "Line 16, if not from Schedule M1C", "nongame_contribution": "Line 18: Nongame Wildlife Fund",
    "withholding": "Line 20, if not from the withholding rows", "estimated_payments": "Line 21: estimated and extension payments",
    "refundable_credits": "Line 22, if not from Schedule M1REF", "penalty_m15": "Line 27: Schedule M15 penalty",
    "penalty_interest": "Line 28: penalty and interest", "apply_to_estimates": "Line 30: refund applied to 2026",
    "dependent_earned_income": "Earned income, when claimed as a dependent", "charitable_contributions": "Schedule M1M line 11: contributions when not itemizing",
    "military_credit_people": "Schedule M1C line 4: persons who qualify", "minnesota_gross_income": "Schedule M1NR: Minnesota gross income"}

STATUSES = ("single", "mfj", "widowed", "mfs", "hoh")
# status: (table base, step per 65/blind box, most boxes)
STANDARD = {"single": (14950, 2000, 2), "mfj": (29900, 1550, 4), "widowed": (29900, 1550, 2),
            "mfs": (14950, 1550, 4), "hoh": (22500, 2000, 2)}
BRACKETS = {"single": (32570, 106990, 198630), "mfj": (47620, 189180, 330410), "widowed": (47620, 189180, 330410),
            "mfs": (23810, 94590, 165205), "hoh": (40100, 161130, 264050)}
EXEMPTION_THRESHOLD = {"mfj": 358550, "widowed": 358550, "single": 239050, "hoh": 298800, "mfs": 179275}


def _status(filing_status):
    if filing_status not in STATUSES:
        raise ValueError("Minnesota M1 filing status must be one of " + ", ".join(STATUSES) + ".")


def standard_deduction(filing_status, federal_agi, age_or_blind_boxes=0, dependent_earned_income=None):
    require_state_package("MN")
    _status(filing_status)
    base, step, most = STANDARD[filing_status]
    n = count("Minnesota M1", "65 or older or blind boxes", age_or_blind_boxes, most)
    table = Decimal(base + step * n)
    if dependent_earned_income is not None:
        earned = amount("Minnesota M1", "dependent's earned income", dependent_earned_income)
        table = min(earned + 350 if earned > 900 else Decimal(1250), Decimal(14950 + step * n))
    agi = signed(federal_agi)
    half = filing_status == "mfs"
    start, second = (119475, 165150) if half else (238950, 330300)
    cap = 45675 if half else 91350
    if agi <= start:
        return table
    if agi > 1083150:
        return table - whole(table * Decimal("0.8"))
    step2 = min(agi - start, Decimal(cap))
    step6 = whole(step2 * Decimal("0.03")) + whole(max(ZERO, agi - second) * Decimal("0.10"))
    return table - min(step6, whole(table * Decimal("0.8")))


def dependent_exemptions(filing_status, federal_agi, dependents):
    require_state_package("MN")
    _status(filing_status)
    full = Decimal(5200 * count("Minnesota M1", "dependents", dependents))
    excess = signed(federal_agi) - EXEMPTION_THRESHOLD[filing_status]
    if excess <= 0:
        return full
    mfs = filing_status == "mfs"
    if excess > (61250 if mfs else 122500):
        return ZERO
    steps = (excess / (1250 if mfs else 2500)).to_integral_value(rounding=ROUND_CEILING)
    return full - whole(full * steps * Decimal("0.02"))


def tax(filing_status, taxable_income):
    """Line 10."""
    require_state_package("MN")
    _status(filing_status)
    t = amount("Minnesota M1", "line 9", taxable_income)
    if t < 86800:
        if t < 100:
            return Decimal(0 if t < 20 else 3)
        t = t // 100 * 100 + 50
    a, b, c = BRACKETS[filing_status]
    out = min(t, Decimal(a)) * Decimal("0.0535")
    out += min(max(ZERO, t - a), Decimal(b - a)) * Decimal("0.068")
    out += min(max(ZERO, t - b), Decimal(c - b)) * Decimal("0.0785")
    out += max(ZERO, t - c) * Decimal("0.0985")
    return whole(out)


def _one(line, typed, computed):
    if computed is None:
        return typed
    if typed:
        raise ValueError(f"Minnesota M1 line {line} is computed; clear the typed amount.")
    return computed


def compute_m1(*, filing_status, federal_agi, additions="0", itemized_deductions=None, age_or_blind_boxes=0,
               dependents=0, state_refund="0", subtractions="0", amt="0", other_taxes="0", advance_ctc_repayment="0",
               nonrefundable_credits="0", nongame_contribution="0", withholding="0", estimated_payments="0",
               refundable_credits="0", penalty_m15="0", penalty_interest="0", apply_to_estimates="0", federal=None,
               m1m=None, charitable_contributions="0", social_security=None, m1mb=None, m1sa=None, m1nr=None, minnesota_gross_income=None,
               m1c=None, military_credit_people=0, marriage=None, long_term_care=None, other_states=(), m1ref=None, child_credits=None,
               renter=None, child_care=None, w2s=(), forms_1099=(), entities=(), spouse_itemizes=False, claimed_as_dependent=False,
               dependent_earned_income=None, part_year_or_nonresident=False, full_year_nonresident=False, m1mt=None, m1mtc=None, m15=None,
               reviewed=False):
    require_state_package("MN")
    check_common("Minnesota M1", reviewed=reviewed, part_year_or_nonresident=part_year_or_nonresident and not m1nr,
                 filing_status=filing_status, statuses=STATUSES)
    if m1nr and not part_year_or_nonresident:
        raise ValueError("Minnesota M1: Schedule M1NR is for part-year residents and nonresidents only.")
    if claimed_as_dependent and dependent_earned_income is None:
        raise ValueError("Minnesota M1: a person claimed as a dependent needs the earned income for the standard deduction.")
    if claimed_as_dependent and (dependents or child_credits or renter):
        raise ValueError("Minnesota M1: a person claimed as a dependent has no exemptions, child credits or renter's credit.")
    a = lambda label, v: amount("Minnesota M1", label, v)
    itemized = a("line 4", itemized_deductions) if itemized_deductions is not None else None
    l, extra, agi = {"1": signed(federal_agi)}, {}, str(signed(federal_agi))
    if m1sa:
        if itemized is not None:
            raise ValueError("Minnesota M1 line 4 is computed; clear the typed amount.")
        extra["schedule_m1sa"] = mn.schedule_m1sa(m1sa, filing_status=filing_status, federal_agi=agi)
        itemized = extra["schedule_m1sa"]["27"]
    if spouse_itemizes and filing_status == "mfs" and itemized is None:
        raise ValueError("Minnesota M1 no standard deduction when the separate-filing spouse itemizes.")
    unknown = sorted(set(federal or {}) - set(FEDERAL))
    if unknown:
        raise ValueError(f"Minnesota M1 has no federal box {unknown[0]}.")
    l.update({"box_" + k: a("box " + k, v.get("amount") or "0") for k, v in (federal or {}).items()})
    added = taken = None
    if m1m or social_security or a("contributions", charitable_contributions):
        s = extra["schedule_m1m"] = mn.schedule_m1m(m1m, charitable=charitable_contributions, itemized=itemized is not None,
                                                    social_security=social_security, filing_status=filing_status, federal_agi=agi)
        added, taken = s["10"], s["40"]
    if m1mb:
        s = extra["schedule_m1mb"] = mn.schedule_m1mb(m1mb)
        added, taken = (added or ZERO) + s["9"], (taken or ZERO) + s["22"]
    l["2"] = _one("2", a("line 2", additions), added)
    l["3"] = l["1"] + l["2"]
    l["4"] = itemized if itemized is not None else standard_deduction(
        filing_status, agi, age_or_blind_boxes, dependent_earned_income if claimed_as_dependent else None)
    l["5"] = dependent_exemptions(filing_status, agi, dependents)
    l["6"], l["7"] = a("line 6", state_refund), _one("7", a("line 7", subtractions), taken)
    l["8"] = l["4"] + l["5"] + l["6"] + l["7"]
    l["9"] = max(ZERO, l["3"] - l["8"])
    l["10"] = tax(filing_status, str(l["9"]))
    computed_amt = None
    if m1mt is not None:
        from taxora.state_mn_m1mt import compute_m1mt
        given = dict(m1mt)
        if "1" in dict(given.get("lines") or {}) or {"filing_status", "m1_line10", "reviewed"} & set(given):
            raise ValueError("Minnesota M1: Schedule M1MT takes line 1, line 28 and the filing status from Form M1.")
        lines = dict(given.pop("lines", None) or {}, **{"1": str(l["1"])})
        extra["schedule_m1mt"] = compute_m1mt(filing_status=filing_status, lines=lines, m1_line10=str(l["10"]),
                                              reviewed=True, **given)
        computed_amt = extra["schedule_m1mt"]["29"]
    l["11"] = _one("11", a("line 11", amt), computed_amt)
    l["12"] = l["10"] + l["11"]
    l["13"], ratio, full_ratio = l["12"], None, None
    if m1nr:
        if minnesota_gross_income is None:
            raise ValueError("Minnesota Schedule M1NR needs the Minnesota gross income ($14,950 filing requirement).")
        nr = extra["schedule_m1nr"] = mn.schedule_m1nr(m1nr, minnesota_gross_income=minnesota_gross_income)
        full_ratio, ratio = nr.pop("ratio_full"), nr["30"]
        l["13a"], l["13b"], nr["31"] = nr["28"], nr["29"], l["12"]
        l["13"] = nr["32"] = whole(ratio * l["12"])
    if full_year_nonresident and (child_credits or renter or other_states):
        raise ValueError("Minnesota M1: the child, renter's and other-state credits are not for full-year nonresidents.")
    c = None
    if m1c or marriage or long_term_care or military_credit_people or other_states or m1mtc:
        wed = care = ZERO
        if marriage:
            if filing_status != "mfj":
                raise ValueError("Minnesota Schedule M1MA is only for a joint return.")
            extra["schedule_m1ma"], wed = mn.schedule_m1ma(marriage, taxable_income=l["9"], tax_line_10=l["10"], ratio=ratio)
        if long_term_care:
            extra["schedule_m1lti"], care = mn.schedule_m1lti(
                long_term_care, ratio=ratio, medical_deduction=str(extra["schedule_m1sa"]["4"]) if m1sa else "0")
        if military_credit_people and m1m and m1m.get("25", {}).get("amount", "0") not in ("", "0"):
            raise ValueError("Minnesota Schedule M1C line 4 is not allowed with the military pension subtraction.")
        c = mn.schedule_m1c(m1c, marriage=wed, long_term_care=care, military=mn.military_credit(military_credit_people, agi, ratio))
        before, total = c["1"] + c["2"] + sum((c[str(k)] for k in range(4, 10)), ZERO), ZERO
        m = extra.get("schedule_m1m") or {"1": ZERO, "2": ZERO, "14": ZERO}
        base = l["1"] + m["1"] + m["2"] - m["14"]
        if m1nr:
            base = nr["22_B"] + nr["24_B"] + nr["28"] - sum((nr[f"{k}_B"] for k in range(10, 15)), ZERO)
        if len(other_states) > 3:
            raise ValueError("Minnesota M1 takes up to three Schedules M1CR.")
        for i, row in enumerate(other_states, 1):
            extra[f"schedule_m1cr_{i}"], credit = mn.schedule_m1cr(
                **{"state": "", **row}, base=base, tax_after_credits=l["13"] - before, line_4a=l["13"], line_4b=before, part_year=bool(m1nr))
            total += credit
        extra["schedule_m1c"] = mn.finish_m1c(c, total)
        if m1mtc is not None:
            from taxora.state_mn_m1mt import compute_m1mtc
            given = dict(m1mtc)
            if c["18"]:
                raise ValueError("Minnesota Schedule M1C line 18 is computed from Schedule M1MTC; clear the typed amount.")
            if "schedule_m1mt" not in extra or set(given) - {"prior", "prior_nr_percent"}:
                raise ValueError("Minnesota M1: Schedule M1MTC needs Schedule M1MT (m1mt) and takes only prior and "
                                 "prior_nr_percent; the rest comes from this return.")
            extra["schedule_m1mtc"] = compute_m1mtc(
                m1mt_2025=extra["schedule_m1mt"], nr_percent_2025=ratio,
                m1c_1_16d=str(sum((c[str(k)] for k in (*range(1, 16), "16d")), ZERO)), m1c_17=str(c["17"]),
                reviewed=True, **given)
            c["18"] = extra["schedule_m1mtc"]["28"]
            c["19"] += c["18"]
    l["14a"], repay = a("line 14a", other_taxes), None
    r, credits = None, {}
    if child_credits:
        low = full_ratio if m1nr else None
        s, credits["child_credits"], repay = mn.schedule_m1cwfc(federal_agi=agi, filing_status=filing_status, part_year_ratio=low, **child_credits)
        extra["schedule_m1cwfc"] = s
        credits.update(children=child_credits.get("children", 0), older_children=child_credits.get("older_children", 0))
    if renter:
        extra["schedule_m1rent"], credits["rent"] = mn.schedule_m1rent(
            federal_agi=agi, filing_status=filing_status, dependents=int(dependents), part_year=bool(m1nr), **renter)
    if child_care:
        extra["schedule_m1cd"], credits["child_care"] = mn.schedule_m1cd(
            federal_agi=agi, filing_status=filing_status, part_year_or_nonresident=bool(m1nr), **child_care)
        credits["persons"] = child_care.get("persons", 1)
    if m1ref or credits:
        r = extra["schedule_m1ref"] = mn.schedule_m1ref(m1ref, **credits)
    l["14b"] = _one("14b", a("line 14b", advance_ctc_repayment), repay)
    l["15"] = l["13"] + l["14a"] + l["14b"]
    l["16"] = _one("16", a("line 16", nonrefundable_credits), c["19"] if c else None)
    l["17"] = max(ZERO, l["15"] - l["16"])
    l["18"] = a("line 18", nongame_contribution)
    l["19"] = l["17"] + l["18"]
    if w2s or forms_1099 or entities:
        extra["schedule_m1w"] = mn.schedule_m1w(w2s=w2s, forms_1099=forms_1099, entities=entities)
    l["20"] = _one("20", a("line 20", withholding), extra["schedule_m1w"]["4"] if "schedule_m1w" in extra else None)
    l["21"] = a("line 21", estimated_payments)
    l["22"] = _one("22", a("line 22", refundable_credits), r["14"] if r else None)
    l["23"] = l["20"] + l["21"] + l["22"]
    l["27"], l["28"] = a("line 27", penalty_m15), a("line 28", penalty_interest)
    if m15 is not None:
        from taxora.state_mn_m15 import compute_m15
        given = dict(m15)
        if {"m1_line17", "m1_lines_20_22"} & set(given):
            raise ValueError("Minnesota M1: Schedule M15 takes lines 1 and 2 from Form M1.")
        extra["schedule_m15"] = compute_m15(m1_line17=str(l["17"]), m1_lines_20_22=str(l["20"] + l["22"]), **given)
        l["27"] = _one("27", l["27"], extra["schedule_m15"]["penalty"])
    net = l["23"] - l["19"] - l["27"]
    l["24"], l["26"], l["30"] = max(ZERO, net), max(ZERO, -net), a("line 30", apply_to_estimates)
    if l["30"] > l["24"]:
        raise ValueError("Minnesota M1 line 30 cannot exceed the line 24 refund.")
    if l["30"]:
        l["29"] = l["24"] - l["30"]
    l.update(extra)
    return l


from taxora.entry_state_tables import record as _record  # noqa: E402
from taxora.state_mn_m1mt import ADDS as _ADDS, MTC_PRIOR as _PRIOR, SUBS as _SUBS  # noqa: E402

_COLS4 = _record(("a", "Column A"), ("b", "Column B"), ("c", "Column C"), ("d", "Column D"))
ENTRY_TABLES = {**globals().get("ENTRY_TABLES", {}),
    "m1mt": _record(("lines", "Schedule M1MT lines", _record(*((k, f"Line {k}") for k in _ADDS + _SUBS if k != "1"))),
                    ("m1m_line1", "Line 5 worksheet: Schedule M1M line 1"), ("m1m_line2", "Line 5 worksheet: Schedule M1M line 2"),
                    ("form6251_2g_non_mn", "Line 5 worksheet: federal Form 6251 line 2g, non-Minnesota part")),
    "m1mtc": _record(("prior", "Schedule M1MTC, 2024 lines", _record(*((k, f"Line {k}") for k in _PRIOR))),
                     ("prior_nr_percent", "2024 Schedule M1NR line 30 as a fraction (nonresidents)")),
    "m15": _record(("prior_year_tax", "M15 line 5: 2024 tax (blank with no full-year 2024 return)"),
                   ("prior_agi_over_150000", "2024 federal AGI over $150,000", "bool"), ("farmer", "Farmer or commercial fisherman", "bool"),
                   ("short_method", "Optional short method", _record(("estimated_payments", "Estimated tax paid"), ("days_paid_early", "Days the underpayment was paid before April 15, 2026", "count"))),
                   ("regular_method", "Regular method", _record(("credits", "Line 14: credits for each period", _COLS4),
                                                                ("paid", "Line 17: date each underpayment was paid (YYYY-MM-DD)", _COLS4),
                                                                ("annualized_line13", "Line 13 from the annualized worksheet", _COLS4))))}
