"""California 2025 Form 540 (full-year resident): lines 7-115.

Sources (pinned in data/ca-2025-sources-sha256.json): 2025 Form 540 and the 2025 540 Personal Income Tax Booklet.
  7-11: $153 per personal, blind and senior exemption and $475 per dependent (claimed filers: the line 6 rules);
  17 = 13 - 14 + 16; 18 = larger of itemized and $5,706/$11,412, with the dependent worksheet; 31 = tax table to
  $100,000 (tax on the middle of each row: 51-150 is 100, and so on) and rate schedules X, Y, Z above;
  32 = AGI limitation worksheet ($6 per $2,500, $1,250 MFS); 46 = renter's credit $60/$120 (AGI limits $53,994 /
  $107,988); 62 = 1% of taxable income over $1,000,000; 47-115 as printed. Whole dollars, 50 cents up.
Refused: unreviewed input, part-year/nonresident (540NR), unknown status, negative amounts, line 98 above line 97,
a claimed dependent with blind/senior/dependent exemptions.
Entered, not computed: 13, 14, 16, itemized deductions, 34, 40-45, 61, 63, 71-77, 91, 92, 110, 112, 113 (unless form FTB 5805 is
given as ftb5805, state_ca_5805; section 453A interest on line 63 is then left out of its line 1). Lines 14,
16, 18, 40, 61 and 75-77 are computed when their schedules (state_ca_schedules) are filled in. Not built: Schedule S,
Schedule P Part III beyond the care credit, FTB 3800, 3803.
"""
from decimal import Decimal, ROUND_CEILING

from taxora import state_ca_schedules as sched
from taxora._state_lines import ZERO, count, gate_inputs, nonneg, signed, status, whole
from taxora.release_scope import require_state_package

_P = "California Form 540"
STATUSES = ("single", "mfj", "mfs", "hoh", "widowed")
_RATES = ("0.01", "0.02", "0.04", "0.06", "0.08", "0.093", "0.103", "0.113", "0.123")
_X = (0, 11079, 26264, 41452, 57542, 72724, 371479, 445771, 742953)
_Y = (0, 22158, 52528, 82904, 115084, 145448, 742958, 891542, 1485906)
_Z = (0, 22173, 52530, 67716, 83805, 98990, 505208, 606251, 1010417)


ENTRY_TABLES = sched.TABLES
ENTRY_CAPTIONS = sched.CAPTIONS


def tax_on_taxable_income(*, filing_status, taxable_income):
    require_state_package("CA")
    status(_P, filing_status, STATUSES)
    t = nonneg(_P, "line 19", taxable_income)
    if t <= 100000:
        x = Decimal((int(t) + 49) // 100 * 100) if t > 50 else ZERO
    else:
        x = t
    bounds = _Y if filing_status in ("mfj", "widowed") else _Z if filing_status == "hoh" else _X
    total = ZERO
    for i, low in enumerate(bounds):
        top = bounds[i + 1] if i + 1 < len(bounds) else x
        total += max(ZERO, min(x, Decimal(top)) - low) * Decimal(_RATES[i])
    return whole(total)


def compute_540(*, filing_status, federal_agi, subtractions="0", additions="0", itemized="0", claimed_dependent=False,
                spouse_claimed_too=False, earned_income="0", blind=0, senior=0, dependents=0, schedule_g_tax="0",
                care_credit="0", other_credits="0", paid_rent_qualifies=False, amt="0", other_taxes="0",
                withholding="0", estimated_payments="0", other_withholding="0", film_credit="0", eitc="0",
                young_child_credit="0", foster_youth_credit="0", use_tax="0", isr_penalty="0",
                apply_to_estimates="0", contributions="0", penalties="0", underpayment_penalty="0", ftb5805=None, income_schedule=None,
                itemized_schedule=None, care_inputs=None, eitc_inputs=None, amt_inputs=None,
                part_year_or_nonresident=False, reviewed=False):
    require_state_package("CA")
    gate_inputs(_P, reviewed, part_year_or_nonresident)
    status(_P, filing_status, STATUSES)
    n = lambda label, v: nonneg(_P, "line " + label, v)
    joint = filing_status in ("mfj", "widowed")
    people = 2 if filing_status == "mfj" else 1
    blind = count(_P, "line 8", blind, people)
    senior = count(_P, "line 9", senior, people)
    deps = count(_P, "line 10", dependents)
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
                                                     typed=(subtractions, additions, itemized))
    l["13"], l["14"], l["16"] = n("13", federal_agi), n("14", subtractions), n("16", additions)
    l["15"] = signed(str(l["13"] - l["14"]))
    l["17"] = l["15"] + l["16"]
    standard = Decimal(5706 if filing_status in ("single", "mfs") else 11412)
    if claimed_dependent:
        standard = min(standard, max(n("18 earned income", earned_income), Decimal(1350)))
    l["18"] = max(n("18 itemized", itemized), standard)
    if itemized_schedule is not None:
        l["schedule_ca"]["D30"] = l["18"]
    l["19"] = max(ZERO, l["17"] - l["18"])
    l["31"] = tax_on_taxable_income(filing_status=filing_status, taxable_income=str(l["19"]))
    threshold = 504411 if joint else 378310 if filing_status == "hoh" else 252203
    l["32"] = l["11"]
    if l["13"] > threshold:
        steps = ((l["13"] - threshold) / (1250 if filing_status == "mfs" else 2500)).to_integral_value(ROUND_CEILING)
        cut = 6 * steps
        l["32"] = (max(ZERO, l["7"] + l["8"] + l["9"] - cut * (personal + blind + senior))
                   + max(ZERO, l["10"] - cut * deps))
    l["33"] = max(ZERO, l["31"] - l["32"])
    l["34"] = n("34", schedule_g_tax)
    l["35"] = l["33"] + l["34"]
    if amt_inputs is not None:
        sched.not_both(_P, "61", amt, amt_inputs)
        block = l.get("schedule_ca", {})
        used = l["18"] != standard or (itemized_schedule is not None and l["18"] == block["D29"])
        if used and itemized_schedule is None:
            raise ValueError(f"{_P} Schedule P needs the Schedule CA itemized deductions when the return itemizes.")
        l["schedule_p"] = sched.schedule_p(
            filing_status=filing_status, itemized_used=used, deduction_line_18=l["18"], taxable_before_floor=l["17"] - l["18"],
            itemized_limit=block.get("Dlimit", ZERO), regular_tax_line_31=l["31"], **amt_inputs)
        amt = str(l["schedule_p"]["26"])
    if care_inputs is not None:
        sched.not_both(_P, "40", care_credit, care_inputs)
        l["ftb_3506"] = sched.care_credit_3506(filing_status=filing_status, federal_agi=federal_agi, **care_inputs)
        care_credit = l["ftb_3506"]["12"]
        if amt_inputs is not None:                          # Schedule P Part III: this credit reduces excess tax only
            care_credit = min(care_credit, max(ZERO, l["35"] - l["schedule_p"]["24"]))
        care_credit = str(care_credit)
    if eitc_inputs is not None:
        for line, typed in (("75", eitc), ("76", young_child_credit), ("77", foster_youth_credit)):
            sched.not_both(_P, line, typed, eitc_inputs)
        block = l["ftb_3514"] = sched.eitc_3514(filing_status=filing_status, federal_agi=federal_agi, **eitc_inputs)
        eitc, young_child_credit, foster_youth_credit = str(block["20"]), str(block["28"]), str(block["39"])
    l["40"], l["43-45"] = n("40", care_credit), n("43-45", other_credits)
    l["46"] = ZERO
    limit = 53994 if filing_status in ("single", "mfs") else 107988
    if paid_rent_qualifies and l["17"] <= limit:
        if filing_status == "mfs":
            raise ValueError(f"{_P} the renter's credit for married filing separately depends on both spouses.")
        l["46"] = Decimal(60 if filing_status == "single" else 120)
    l["47"] = l["40"] + l["43-45"] + l["46"]
    l["48"] = max(ZERO, l["35"] - l["47"])
    l["61"], l["63"] = n("61", amt), n("63", other_taxes)
    l["62"] = whole(max(ZERO, l["19"] - 1000000) * Decimal("0.01"))
    l["64"] = l["48"] + l["61"] + l["62"] + l["63"]
    for line, value in (("71", withholding), ("72", estimated_payments), ("73", other_withholding),
                        ("74", film_credit), ("75", eitc), ("76", young_child_credit), ("77", foster_youth_credit),
                        ("91", use_tax), ("92", isr_penalty), ("110", contributions), ("112", penalties),
                        ("113", underpayment_penalty)):
        l[line] = n(line, value)
    if ftb5805 is not None:
        from taxora.state_ca_5805 import compute_5805
        given = dict(ftb5805)
        if l["113"] or {"line1", "line3", "agi_over_million", "separate"} & set(given):
            raise ValueError(f"{_P}: form FTB 5805 takes lines 1 and 3, the AGI test and the filing status from Form 540 and "
                             "fills line 113; clear the typed penalty.")
        l["ftb_5805"] = compute_5805(line1=str(l["48"] + l["61"] + l["62"]), line3=str(l["71"] + l["73"]),
                                     agi_over_million=l["17"] >= (500000 if filing_status == "mfs" else 1000000),
                                     separate=filing_status == "mfs", **given)
        l["113"] = l["ftb_5805"]["penalty"]
    l["78"] = sum((l[k] for k in ("71", "72", "73", "74", "75", "76", "77")), ZERO)
    l["93"], l["94"] = max(ZERO, l["78"] - l["91"]), max(ZERO, l["91"] - l["78"])
    l["95"], l["96"] = max(ZERO, l["93"] - l["92"]), max(ZERO, l["92"] - l["93"])
    l["97"], l["100"] = max(ZERO, l["95"] - l["64"]), max(ZERO, l["64"] - l["95"])
    l["98"] = n("98", apply_to_estimates)
    if l["98"] > l["97"]:
        raise ValueError(f"{_P} line 98 cannot exceed line 97.")
    l["99"] = l["97"] - l["98"]
    extra = l["110"] + l["112"] + l["113"]
    net = l["99"] - extra - l["94"] - l["96"] - l["100"]
    l["115"], l["114"] = max(ZERO, net), max(ZERO, -net)
    l["111"] = max(ZERO, l["94"] + l["96"] + l["100"] + l["110"] - l["99"])
    return l


from taxora.entry_state_tables import record as _record, tuples as _tuples  # noqa: E402

_COLS4 = _record(("a", "Column A"), ("b", "Column B"), ("c", "Column C"), ("d", "Column D"))
ENTRY_TABLES = {**globals().get("ENTRY_TABLES", {}), "ftb5805": _record(
    ("prior_year_tax", "FTB 5805 line 5: 2024 tax (blank with no full-year 2024 return)"),
    ("prior_agi_over_limit", "2024 California AGI over $150,000 ($75,000 separate)", "bool"),
    ("short_method", "Short method", _record(("estimated_payments", "Estimated tax paid"), ("days_paid_early", "Days the underpayment was paid before April 15, 2026", "count"))),
    ("regular_method", "Worksheet II, regular method", _record(
        ("estimated_payments", "Line 2: estimated tax paid in each period", _COLS4),
        ("withheld", "Withholding actually withheld in each period", _COLS4),
        ("subsequent_payments", "Payments after the due dates", _tuples(("date", "Date (YYYY-MM-DD)"), ("amount", "Amount"))),
        ("annualized_line1", "Line 1 from the annualized schedule", _COLS4))))}
