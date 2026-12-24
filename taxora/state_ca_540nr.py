"""California 2025 Form 540NR (part-year resident or nonresident): lines 7-125.

Sources (pinned in data/ca-2025-sources-sha256.json): 2025 Form 540NR and the 2025 540NR booklet (with Schedule CA (540NR)).
  7-11 as Form 540; 18 = larger of itemized and the standard deduction; 31 = tax on total taxable income (line 19)
  from the 2025 table or rate schedules; Schedule CA (540NR) Part IV: percentage = CA AGI / line 17 (four places, 0 to 1),
  line 4 = line 18 x percentage, line 35 = CA AGI - line 4, not below zero; 36 = line 31 / line 19 (four places);
  37 = 35 x 36; 38 = line 35 / line 19 (four places, not above 1); 39 = line 11 (after the AGI Limitation Worksheet) x 38;
  40 = 37 - 39; 51-55 credit worksheets (30% of line 31 less line 11 plus line 41, or 2% of line 19, prorated by line 38,
  limits $610 / $610 / $1,860; lines 51 and 52 cannot both be claimed); 61 = renter's credit by full months resident and
  renting (6-12 months); 72 = 1% of line 35 over $1,000,000. Whole dollars, 50 cents up.
Refused: unreviewed input, unknown status, negative amounts, CA AGI above line 17 is allowed but the percentage is capped
at 1, line 102 above line 101, both lines 51 and 52, a line 51 claim on a joint, HOH or surviving spouse return, a line 52
claim on other than MFS, line 53 with AGI above $98,652, renter's credit for married filing separately, a claimed
dependent with blind/senior/dependent exemptions.
Entered, not computed: 13, 14, 16, itemized deductions, California AGI (Schedule CA (540NR) Part II column E), 41, 50,
58-60, 71, 73, 81-87, 91, 102, 120, 122, 123. Eligibility for credits 51-53 and the renter's credit is the preparer's.
Schedule CA (540NR), FTB 3506 and FTB 3514 are computed when filled in (state_ca_schedules). Schedule P (540NR) Parts I-II
fill line 71 when given as amt_schedule (state_ca_540nr_p). Not built: FTB 3514 Worksheet 4 (part-year resident with no taxable income), the residency questions of Schedule CA Part I.
"""
from decimal import Decimal, ROUND_CEILING, ROUND_HALF_UP

from taxora import state_ca_schedules as sched
from taxora._state_lines import ZERO, count, gate_inputs, nonneg, signed, status, whole
from taxora.release_scope import require_state_package
from taxora.state_ca_540 import STATUSES, tax_on_taxable_income

_P = "California Form 540NR"
_FOUR = Decimal("0.0001")


ENTRY_TABLES = sched.NR_TABLES
ENTRY_CAPTIONS = {**sched.CAPTIONS, "ca_agi": "Line 32: California AGI (leave blank when Schedule CA column E is filled in)"}


def _ratio(top, bottom):
    if bottom <= 0:
        return ZERO
    return max(ZERO, (top / bottom).quantize(_FOUR, rounding=ROUND_HALF_UP))


def compute_540nr(*, filing_status, federal_agi, ca_agi=None, subtractions="0", additions="0", itemized="0",
                  claimed_dependent=False, spouse_claimed_too=False, earned_income="0", blind=0, senior=0,
                  dependents=0, schedule_g_tax="0", care_credit="0", joint_custody_credit=False,
                  dependent_parent_credit=False, senior_hoh_credit=False, other_credits="0", renter_months=0,
                  amt="0", other_taxes="0", withholding="0", estimated_payments="0", other_withholding="0",
                  film_credit="0", eitc="0", young_child_credit="0", foster_youth_credit="0", isr_penalty="0",
                  apply_to_estimates="0", contributions="0", penalties="0", underpayment_penalty="0", income_schedule=None,
                  itemized_schedule=None, care_inputs=None, eitc_inputs=None, amt_schedule=None, reviewed=False):
    require_state_package("CA")
    gate_inputs(_P, reviewed, False)
    status(_P, filing_status, STATUSES)
    n = lambda label, v: nonneg(_P, "line " + label, v)
    joint = filing_status in ("mfj", "widowed")
    blind = count(_P, "line 8", blind, 2 if filing_status == "mfj" else 1)
    senior = count(_P, "line 9", senior, 2 if filing_status == "mfj" else 1)
    deps = count(_P, "line 10", dependents)
    months = count(_P, "line 61 months", renter_months, 12)
    personal = 2 if joint else 1
    if claimed_dependent:
        if blind or senior or deps:
            raise ValueError(f"{_P} a claimed dependent cannot take blind, senior or dependent exemptions.")
        personal = 1 if filing_status == "mfj" and not spouse_claimed_too else 0
    l = {"7": Decimal(153 * personal), "8": Decimal(153 * blind), "9": Decimal(153 * senior),
         "10": Decimal(475 * deps)}
    l["11"] = l["7"] + l["8"] + l["9"] + l["10"]
    subtractions, additions, itemized = sched.attach(_P, l, filing_status=filing_status, federal_agi=federal_agi,
                                                     income_schedule=income_schedule, itemized_schedule=itemized_schedule,
                                                     typed=(subtractions, additions, itemized), nonresident=True)
    l["13"], l["14"], l["16"] = n("13", federal_agi), n("14", subtractions), n("16", additions)
    l["15"] = signed(str(l["13"] - l["14"]))
    l["17"] = l["15"] + l["16"]
    standard = Decimal(5706 if filing_status in ("single", "mfs") else 11412)
    if claimed_dependent:
        standard = min(standard, max(n("18 earned income", earned_income), Decimal(1350)))
    l["18"] = max(n("18 itemized", itemized), standard)
    l["19"] = max(ZERO, l["17"] - l["18"])
    l["31"] = tax_on_taxable_income(filing_status=filing_status, taxable_income=str(l["19"]))
    if income_schedule is not None:
        if ca_agi is not None and signed(ca_agi) != l["schedule_ca"]["27_E"]:
            raise ValueError(f"{_P} line 32 must equal Schedule CA line 27 column E.")
        ca_agi = str(l["schedule_ca"]["27_E"])
    if ca_agi is None:
        raise ValueError(f"{_P} line 32 California AGI is needed (or Schedule CA column E).")
    l["32"] = signed(ca_agi)
    l["CA-IV-3"] = min(Decimal(1), _ratio(l["32"], l["17"]))
    l["CA-IV-4"] = whole(l["18"] * l["CA-IV-3"])
    l["35"] = max(ZERO, l["32"] - l["CA-IV-4"])
    l["36"] = _ratio(l["31"], l["19"])
    l["37"] = whole(l["35"] * l["36"])
    l["38"] = min(Decimal(1), _ratio(l["35"], l["19"]))
    threshold = 504411 if joint else 378310 if filing_status == "hoh" else 252203
    exemption = l["11"]
    if l["13"] > threshold:
        steps = ((l["13"] - threshold) / (1250 if filing_status == "mfs" else 2500)).to_integral_value(ROUND_CEILING)
        cut = 6 * steps
        exemption = (max(ZERO, l["7"] + l["8"] + l["9"] - cut * (personal + blind + senior))
                     + max(ZERO, l["10"] - cut * deps))
    l["39"] = whole(exemption * l["38"])
    if income_schedule is not None or itemized_schedule is not None:
        l["schedule_ca"].update({"D30": l["18"], "T1": l["32"], "T2": l["18"], "T3": l["CA-IV-3"], "T4": l["CA-IV-4"], "T5": l["35"]})
    if care_inputs is not None:
        sched.not_both(_P, "50", care_credit, care_inputs)
        l["ftb_3506"] = sched.care_credit_3506(filing_status=filing_status, federal_agi=federal_agi, **care_inputs)
        care_credit = str(l["ftb_3506"]["12"])
    if eitc_inputs is not None:
        for line, typed in (("85", eitc), ("86", young_child_credit), ("87", foster_youth_credit)):
            sched.not_both(_P, line, typed, eitc_inputs)
        if l["19"] <= 0:
            raise ValueError(f"{_P} FTB 3514 Worksheet 4 (line 19 is zero) is not supported; enter lines 85-87.")
        block = l["ftb_3514"] = sched.eitc_3514(filing_status=filing_status, federal_agi=federal_agi,
                                                percent_line_38=l["38"], **eitc_inputs)
        eitc, young_child_credit, foster_youth_credit = str(block["22"]), str(block["30"]), str(block["41"])
    l["40"] = max(ZERO, l["37"] - l["39"])
    l["41"] = n("41", schedule_g_tax)
    l["42"] = l["40"] + l["41"]
    l["50"] = n("50", care_credit)
    if joint_custody_credit and dependent_parent_credit:
        raise ValueError(f"{_P} lines 51 and 52 cannot both be claimed.")
    if joint_custody_credit and filing_status not in ("single", "mfs"):
        raise ValueError(f"{_P} line 51 is not allowed for this filing status.")
    if dependent_parent_credit and filing_status != "mfs":
        raise ValueError(f"{_P} line 52 is allowed only for married filing separately.")
    if senior_hoh_credit and l["13"] > 98652:
        raise ValueError(f"{_P} line 53 is not allowed with AGI above $98,652.")
    shared = whole(max(ZERO, l["31"] - exemption + l["41"]) * Decimal("0.30"))
    l["51"] = min(Decimal(610), shared) if joint_custody_credit else ZERO
    l["52"] = min(Decimal(610), shared) if dependent_parent_credit else ZERO
    l["53"] = min(Decimal(1860), whole(l["19"] * Decimal("0.02"))) if senior_hoh_credit else ZERO
    l["54"] = l["38"] if l["51"] or l["52"] or l["53"] else ZERO
    l["55"] = (min(Decimal(610), whole(l["51"] * l["54"])) + min(Decimal(610), whole(l["52"] * l["54"]))
               + min(Decimal(1860), whole(l["53"] * l["54"])))
    l["58-60"] = n("58-60", other_credits)
    l["61"] = ZERO
    limit = 53994 if filing_status in ("single", "mfs") else 107988
    if months >= 6 and l["17"] <= limit and not claimed_dependent:
        if filing_status == "mfs":
            raise ValueError(f"{_P} the renter's credit for married filing separately depends on both spouses.")
        l["61"] = Decimal((months * 5) * (1 if filing_status == "single" else 2))
    elif months >= 6 and claimed_dependent:
        raise ValueError(f"{_P} the renter's credit for a claimed dependent depends on where they lived; not built.")
    l["62"] = l["50"] + l["55"] + l["58-60"] + l["61"]
    l["63"] = max(ZERO, l["42"] - l["62"])
    l["71"], l["73"] = n("71", amt), n("73", other_taxes)
    if amt_schedule is not None:
        if l["71"]:
            raise ValueError(f"{_P} line 71 is computed from Schedule P (540NR); clear the typed amount.")
        from taxora.state_ca_540nr_p import compute_540nr_p
        given = {**amt_schedule}
        p1, p2 = dict(given.pop("part1", None) or {}), dict(given.pop("part2", None) or {})
        if {"1", "15"} & set(p1) or {"25", "44"} & set(p2) or {"filing_status", "itemized", "reviewed"} & set(given):
            raise ValueError(f"{_P}: Schedule P (540NR) takes lines 1, 15, 25 and 44 and the filing status from Form 540NR.")
        itemized_used = l["18"] > standard
        if not itemized_used:
            p1["1"] = str(l["18"])
        p1["15"], p2["25"], p2["44"] = str(l["19"]), str(l["32"]), str(l["37"])
        l["schedule_p_540nr"] = compute_540nr_p(filing_status=filing_status, itemized=itemized_used, part1=p1, part2=p2,
                                                reviewed=True, **given)
        l["71"] = l["schedule_p_540nr"]["45"]
    l["72"] = whole(max(ZERO, l["35"] - 1000000) * Decimal("0.01"))
    l["74"] = l["63"] + l["71"] + l["72"] + l["73"]
    for line, value in (("81", withholding), ("82", estimated_payments), ("83", other_withholding),
                        ("84", film_credit), ("85", eitc), ("86", young_child_credit), ("87", foster_youth_credit),
                        ("91", isr_penalty), ("120", contributions), ("122", penalties), ("123", underpayment_penalty)):
        l[line] = n(line, value)
    l["88"] = sum((l[str(k)] for k in range(81, 88)), ZERO)
    l["92"], l["93"] = max(ZERO, l["88"] - l["91"]), max(ZERO, l["91"] - l["88"])
    l["101"], l["104"] = max(ZERO, l["92"] - l["74"]), max(ZERO, l["74"] - l["92"])
    l["102"] = n("102", apply_to_estimates)
    if l["102"] > l["101"]:
        raise ValueError(f"{_P} line 102 cannot exceed line 101.")
    l["103"] = l["101"] - l["102"]
    net = l["103"] - l["120"] - l["93"] - l["104"] - l["122"] - l["123"]
    l["125"], l["124"] = max(ZERO, net), max(ZERO, -net)
    l["121"] = max(ZERO, l["93"] + l["104"] + l["120"] - l["103"])
    return l


from taxora.entry_state_tables import record as _record  # noqa: E402
from taxora.state_ca_540nr_p import PART1 as _P1, PART2 as _P2  # noqa: E402

ENTRY_TABLES = {**globals().get("ENTRY_TABLES", {}), "amt_schedule": _record(
    ("part1", "Schedule P (540NR) Part I", _record(*((k, f"Line {k}") for k in _P1 if k not in ("1", "15")))),
    ("part2", "Schedule P (540NR) Part II", _record(*((k, f"Line {k}") for k in _P2 if k not in ("25", "44")))),
    ("child_under_24", "Child under 24 (exemption limit)", "bool"))}
