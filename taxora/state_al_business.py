"""Alabama Form 20C (2025, corporation income tax, with Schedules A to E, AB, B-1 and BC), Forms 20S and 65 (2025, S corporation and partnership, with Schedules A, B, C, K and PC Part W)
and Forms CPT and PPT (2026 business privilege tax, figured on the 2025 balance sheet), entered by line.

Sources (pinned, data/al-2025-sources-sha256.json): the forms, schedules and instructions. Printed there: income tax 6.5%; .25% of Alabama sales instead (Schedule D-2, sales up to $100,000); a loss carries
forward 15 years; the federal income tax deduction is shared by Alabama income over total income (Schedule E); credits are used in the order of Schedule BC; the privilege tax rate table
.00025 to .00175; the maximum privilege tax ($15,000, $3,000,000 for financial institution groups and insurance companies, $500 for an electing family entity); no filing at $100 or less.
Readings: the forms state no rounding rule, so amounts are whole dollars; percentages are kept to four decimals (six as a fraction), the most the printed boxes take.
Typed, not computed: the credit allowable from each part of Schedule BC Section B and Schedule PC Parts A to V, Schedules KRCC-B, CP-B, OZ, P and EPT, penalties and interest, balance sheets.
Refused: separate accounting, the Alabama consolidated return (Form 20CC), a short privilege tax year.
"""
from decimal import Decimal

from taxora._state_business import exclusive, over, read, reviewed_only, share, times, total
from taxora.entry_state_tables import Box, grid, record, rows
from taxora.release_scope import require_state_package
from taxora.whole_dollars import ZERO, amount, signed
from .diagnostics import refuse

S = lambda a, z: [str(i) for i in range(a, z + 1)]
_b = lambda text: tuple((k.strip(), f"Line {k.strip()}: {v.strip()}") for k, v in (x.split("=") for x in text.split(";")))
LINES_20C = _b("1=federal taxable income; 2=federal net operating loss included in line 1; 11b=small business health insurance premiums; 16=LIFO reserve tax deferral; 20a=carryover from prior year; "
               "20b=estimated tax payments; 20c=composite and pass-through entity credits, Schedule CP-B; 20d=extension payment; 20e=payments prior to adjustment; 21a=credit to next year's estimated tax; "
               "21b=Penny Trust Fund; 21c=penalty due; 21d=interest due")
SCHEDULE_A = _b("1=state and local income taxes; 2=exempt interest from other states; 3=dividends from less-than-20%-owned companies; 4=pollution control depreciation; 5=foreclosure property income, REIT; "
                "6a=related members payments; 6b=related members exempt amount; 7=captive REIT dividends paid; 8=contributions with a state credit; 9=section 250 deduction; 10=other additions; "
                "12=refunds of income taxes; 13=U.S. obligation interest; 14=Alabama obligation interest; 15=Industrial Development Authority aid; 16=expenses with a federal credit; 17=section 78 dividends; "
                "18=dividends from non-U.S. corporations; 19=dividends from foreign sales corporations; 20=oil and gas depletion; 21=additional Alabama depreciation; 22=Tech Company gain exemption; "
                "23=section 951A income; 24=other deductions")
FIT = _b("1=separate federal taxable income; 2=consolidated positive taxable income; 4=consolidated federal income tax; 6=federal income tax to be apportioned; 8b=income excluded from Alabama income, besides Schedule A; "
         "11=refunds or adjustments")
SALES = _b("1=gross receipts from sales; 2=dividends; 3=interest; 4=rents; 5=royalties; 6=capital and ordinary gains; 7=other")
_AE = (("al", "Alabama"), ("everywhere", "Everywhere"))
MEMBER = (Box("fein", "1a FEIN", "text", True), Box("name", "1b name", "text", True), ("2", "2 intangible expense paid"), ("3", "3 interest expense paid"), Box("5a", "5a jurisdictions", "text", True),
          ("5b", "5b amount subject to apportionment"), Box("5c", "5c apportionment percentage", "text", True), ("5e", "5e income allocated"), ("6", "6 expense not added back, (b)(2) and (b)(4)"),
          ("7", "7 expense not added back, (b)(3)"), ("8a", "8a intangible receipts"), ("8b", "8b interest receipts"), ("9a", "9a receipts"), ("9b", "9b receipts"), ("9c", "9c receipts"), ("9d", "9d receipts"),
          ("12", "12 interest disallowed, section 163(j)"), ("13", "13 section 163(j) carryforward"))
CREDITS = tuple((k, f"Part {k}: {v}") for k, v in zip("ABCDEFGHIJKLMNOPQRSTU", ("Enterprise Zone", "Basic Skills Education", "Coal", "Full Employment Act", "Veterans Employment, employer", "Veterans Employment, start-up",
          "irrigation and reservoir", "Accountability Act", "2013 Historic Rehabilitation", "Career-Technical Dual Enrollment", "Investment (Jobs Act)", "Port", "Growing Alabama", "2017 Historic Rehabilitation",
          "Railroad Modernization", "Innovate Alabama", "Workforce Housing", "Employer Tax", "Childcare Facility", "Employer Provider", "Income Tax Capital"), strict=True))
_NON = lambda *more: (*more, ("a", "(A) income everywhere"), ("b", "(B) income in Alabama"), ("c", "(C) expense everywhere"), ("d", "(D) expense in Alabama"))
LINES_20S = _b("1a=gross receipts; 1b=returns and allowances; 2=cost of goods sold; 4=net gain, Form 4797; 5=other income; 7=officers' compensation; 8=salaries and wages; 9=repairs; 10=bad debts; 11=rents; "
               "12=taxes and licenses; 13=interest; 14=depreciation; 15=depletion; 16=advertising; 17=pension and profit-sharing plans; 18=employee benefit programs; 19=energy efficient buildings; "
               "20=other deductions; 30=small business health insurance premiums; 32=tax on passive income, LIFO recapture or built-in gains; 35a=estimated tax and 2024 overpayment; 35b=extension payments; "
               "35c=prior payments; 36a=credit to 2026 estimated tax; 36b=penalty and interest")
LINES_65 = _b("1a=gross receipts; 1b=returns and allowances; 2=cost of goods sold; 4=income from other partnerships, Schedule P; 5=net farm profit; 6=net gain, Form 4797; 7=other income; 9=salaries and wages; "
              "10=guaranteed payments; 11=repairs; 12=bad debts; 13=rent; 14=taxes and licenses; 15=interest; 16a=depreciation; 16b=depreciation reported elsewhere; 17=depletion; 18=retirement plans; "
              "19=employee benefit programs; 20=energy efficient buildings; 21=other deductions; 31=small business health insurance premiums")
A_20S = _b("1=state and local income taxes; 2=related members expenses, Schedule PAB; 3=other additions; 4=nondeductible federal depreciation; 5=contributions with a state credit; 7=expenses with a federal credit; "
           "8=refunds of income taxes; 9=Industrial Development Authority aid; 10=other deductions; 11=Economic Stimulus Act adjustments")
A_65 = _b("1=related members expenses, Schedule PAB; 2=nondeductible federal depreciation; 3=other additions; 4=state income taxes; 5=contributions with a state credit; 7=expenses with a federal credit; "
          "8=Economic Stimulus Act adjustments; 9=other deductions")
K_20S = _b("2=net rental real estate income; 3a=other gross rental income; 3b=other rental expenses; 4=interest; 5=dividends; 6=royalties; 7a=capital gain; 7b=Opportunity Zone investment; 7c=Tech Company gain exemption; "
           "8=section 1231 gain; 9=other income; 11=section 179 deduction; 12a=contributions; 12b=investment interest; 13=other deductions; 14=oil and gas depletion; 15=casualty losses; 16=U.S. taxes paid; "
           "18a=tax-exempt interest; 18b=other tax-exempt income; 18c=nondeductible expenses; 19=distributions; 20a=investment income; 20b=investment expenses; 20c=other items; 22=composite payment; "
           "23=repayment of shareholder loans; 24=dividends from earnings and profits; 25=Electing Pass-Through Entity Tax")
K_65 = _b("2=net rental real estate income; 3a=other gross rental income; 3b=other rental expenses; 4=guaranteed payments; 5=interest; 6=dividends; 7=royalties; 8a=capital gain; 8b=Opportunity Zone investment; "
          "8c=Tech Company gain exemption; 9=section 1231 gain; 10=other income; 12=section 179 deduction; 13a=contributions; 13b=investment interest; 14=other deductions; 15=oil and gas depletion; "
          "16=casualty losses; 18a=tax-exempt interest; 18b=other tax-exempt income; 18c=nondeductible expenses; 19a=distributions of cash; 19b=distributions of property; 20a=investment income; "
          "20b=investment expenses; 20c=other items; 22=composite payment; 23=Electing Pass-Through Entity Tax")
PC = _b("1=total credits allowable, Parts A to V; o2=2017 Historic Rehabilitation, Part O line 2; p1=Railroad Modernization, Part P line 1; 3a=Basic Skills Education used; 3b=Coal used; "
        "3c=Dual Enrollment used; 3d=Investment used; 3e=Port used; 3f=Growing Alabama used; 3g=2017 Historic Rehabilitation used; 3h=Railroad Modernization used; 3i=Innovate Alabama used; "
        "3j=Workforce Housing used; 3k=Employer Tax used; 3l=Childcare Facility used; 3m=Employer Provider used; 3n=Income Tax Capital used")
CPT = _b("1=capital stock and paid in capital; 2=retained earnings; 3=related party debt over lines 1 and 2; 4=compensation over $500,000")
CPT_B = _b("2=equity investments in other taxpayers; 3=financial institutions, investments over 50%; 4=unamortized goodwill; 5=post-retirement benefits; 6=financial institutions, net worth over 6%; "
           "11=pre-2000 Alabama bonds; 12=pollution control devices; 13=reclamation reserves; 14=low income housing; 17a=federal taxable income apportioned to Alabama; 19=enterprise zone credit")
PPT = _b("1=S corporation capital stock and paid in capital; 2=S corporation retained earnings; 3=S corporation related party debt; 4=S corporation compensation over $500,000; 6=LLE capital accounts; "
         "7=LLE compensation over $500,000; 8=LLE related party debt; 12=disregarded entity assets minus liabilities; 13=disregarded entity related party debt; 14=disregarded entity compensation over $500,000")
PPT_B = _b("2=equity investments in other taxpayers; 3=unamortized goodwill; 4=post-retirement benefits; 9=pre-2000 Alabama bonds; 10=pollution control devices; 11=reclamation reserves; 12=low income housing; "
           "16a=federal taxable income apportioned to Alabama; 18=enterprise zone credit")
PAID = _b("6=privilege tax previously paid; 8=penalty; 9=interest")
_text = lambda k, label: Box(k, label, "text", True)
ENTRY_TABLES = {
    "lines_20c": record(*LINES_20C), "schedule_a": record(*SCHEDULE_A), "federal_tax": record(*FIT), "sales": grid(SALES, *_AE), "related_members": rows(*MEMBER, limit=4),
    "losses": rows(_text("loss_year_end", "(1) loss year end, MM/DD/YYYY"), ("loss", "(2) Alabama net operating loss"), ("used_prior", "(3) used before this year"), ("used_now", "(4) used this year"),
                   _text("acquired_from", "(6) acquired from (name)"), _text("acquired_fein", "Schedule B-1: FEIN"), limit=15),
    "nonbusiness": rows(*_NON(_text("item", "Item")), limit=5), "credits": grid(CREDITS, ("available", "(2) credit available"), ("allowable", "(3) credit allowable")),
    "prior_credits": rows(_text("credit", "(1) credit"), _text("generated", "(2) year generated, MM/DD/YYYY"), ("amount", "(3) amount of credit"), ("used_before", "(4) used before this period"),
                          ("allowable", "(6) allowable, if limited"), limit=10),
    "lines_20s": record(*LINES_20S), "lines_65": record(*LINES_65), "schedule_a_20s": record(*A_20S), "schedule_a_65": record(*A_65), "schedule_k": record(*K_20S), "schedule_k_65": record(*K_65),
    "nonbusiness_ordinary": rows(*_NON(_text("item", "Lines 1a to 1c, item")), limit=3), "nonbusiness_separate": rows(*_NON(_text("item", "Lines 1e to 1g, item")), limit=3), "schedule_pc": record(*PC),
    "net_worth_cpt": record(*CPT), "net_worth_ppt": record(*PPT), "exclusions_cpt": record(*CPT_B), "exclusions_ppt": record(*PPT_B), "payments": record(*PAID)}
ENTRY_CHOICES = {"entity": ("c_corporation", "financial_institution_group", "insurance_company"), "part": ("s_corporation", "limited_liability_entity", "disregarded_entity")}
ENTRY_CAPTIONS = {
    "lines_20c": "Form 20C page 1", "schedule_a": "Schedule A: reconciliation adjustments", "federal_tax": "Schedule E: federal income tax deduction", "sales": "Apportionment factor: sales",
    "related_members": "Schedule AB: related members", "losses": "Schedule B: net operating losses", "nonbusiness": "Schedule C: nonbusiness income", "credits": "Schedule BC Section C: current credits",
    "prior_credits": "Schedule BC Section D: credits carried forward", "railroad_certificate": "Schedule BC line O1a: received certificate", "percentage_of_sales": "Schedule D-2: tax on .25% of Alabama sales",
    "lines_20s": "Form 20S page 1", "lines_65": "Form 65 page 1", "schedule_a_20s": "Schedule A: reconciliation adjustments", "schedule_a_65": "Schedule A: reconciliation adjustments",
    "schedule_k": "Schedule K: federal amounts", "schedule_k_65": "Schedule K: federal amounts", "nonbusiness_ordinary": "Schedule B: nonseparately stated items",
    "nonbusiness_separate": "Schedule B: separately stated items", "schedule_pc": "Schedule PC Part W: credits", "net_worth_cpt": "Part A: net worth", "net_worth_ppt": "Part A: net worth",
    "exclusions_cpt": "Part B: exclusions, deductions and credit", "exclusions_ppt": "Part B: exclusions, deductions and credit", "payments": "Page 1: payments, penalty and interest",
    "apportionment_percent": "Apportionment factor (percent)", "entity": "Type of taxpayer", "part": "Type of entity", "family_entity": "Electing family limited liability entity"}
FEE = ((2500000, "0.00175"), (500000, "0.00150"), (200000, "0.00125"), (1, "0.00100"))
_ST = "Alabama"


def _pct(fraction):
    return (fraction * 100).quantize(Decimal("0.0001"))


def _percent(label, value):
    p = Decimal(str(value or "0"))
    if not p.is_finite() or not 0 <= p <= 100 or p != round(p, 4):
        raise refuse('State AL Business', 'n/a', f"Alabama {label} must be a percentage from 0 to 100 with up to four decimals.", f"Alabama {label} must be a percentage from 0 to 100 with up to four decimals.")
    return p


def _factor(sales, key):
    """The sales factor schedule (20C Schedule D-1, 20S and 65 Schedule C); without entries the factor is 100%."""
    if not sales:
        return Decimal(1), None
    unknown = set(sales) - {k for k, _ in SALES}
    if unknown:
        raise refuse('State AL Business', 'n/a', "Alabama sales: no such line: " + ", ".join(sorted(unknown)) + ".", "Alabama sales: no such line: " + ", ".join(sorted(unknown)) + ".")
    out = {f"{k}_{c}": amount(_ST, f"sales line {k}", str(sales.get(k, {}).get(c) or "0")) for k, _ in SALES for c, _ in _AE}
    for c, _ in _AE:
        out[f"8_{c}"] = total(out, [f"{k}_{c}" for k in S(1, 7)])
    fraction = share(_ST, key, out["8_al"], out["8_everywhere"], 6)
    out["9"] = _pct(fraction)
    return fraction, out


def _nonbusiness(entered, marks, limit):
    if len(entered or ()) > limit:
        raise refuse('State AL Business', 'n/a', f"Alabama nonbusiness income: at most {limit} rows.", f"Alabama nonbusiness income: at most {limit} rows.")
    out, sums = {}, {c: ZERO for c in "abcdef"}
    for mark, row in zip(marks, entered or ()):
        v = {c: signed(str(row.get(c) or "0")) for c in "ab"} | {c: amount(_ST, "nonbusiness expense", str(row.get(c) or "0")) for c in "cd"}
        v["e"], v["f"] = v["a"] - v["c"], v["b"] - v["d"]
        out[f"{mark}_item"] = str(row.get("item") or "")
        for c in v:
            out[f"{mark}_{c}"], sums[c] = v[c], sums[c] + v[c]
    return out, sums


def _add_back(members):
    if len(members) > 4:
        raise refuse('State AL Business', 'n/a', "Alabama Schedule AB: at most four related members.", "Alabama Schedule AB: at most four related members.")
    out = {}
    for i, row in enumerate(members, 1):
        v = {k: amount(_ST, f"Schedule AB line {k}", str(row.get(k) or "0")) for k in ("2", "3", "5b", "5e", "6", "7", "8a", "8b", "9a", "9b", "9c", "9d", "12", "13")}
        v["4"] = v["2"] + v["3"]
        pct = _percent("Schedule AB line 5c", row.get("5c"))
        v["5d"] = times(v["5b"], pct / 100)
        v["5f"] = v["5d"] + v["5e"]
        v["10b"] = v["7"] if max(v[f"9{c}"] for c in "abcd") > max(v["8a"], v["8b"]) else ZERO
        v["11"] = min(max(v["5f"], v["6"], v["10b"]), v["4"])
        if v["5b"] + v["5e"] > v["4"] or max(v["6"], v["7"]) > v["4"] or v["12"] > v["3"]:
            raise refuse('State AL Business', 'n/a', "Alabama Schedule AB: exempt and disallowed amounts cannot be more than the expense paid to that member.", "Alabama Schedule AB: exempt and disallowed amounts cannot be more than the expense paid to that member.")
        v["12a"] = times(v["12"], v["11"] / v["4"]) if v["4"] else ZERO
        v["12b"] = v["12"] - v["12a"]
        out.update({f"{k}_{i}": x for k, x in v.items()}, **{f"1a_{i}": str(row.get("fein") or ""), f"1b_{i}": str(row.get("name") or ""), f"5a_{i}": str(row.get("5a") or ""), f"5c_{i}": pct})
    each = lambda k: total(out, [f"{k}_{i}" for i in range(1, 5)])
    out["14"] = each("4") - each("12") + each("13")
    out["15"] = each("11") - each("12a")
    return out


def _losses(entered):
    if len(entered) > 15:
        raise refuse('State AL Business', 'n/a', "Alabama Schedule B: at most 15 loss years.", "Alabama Schedule B: at most 15 loss years.")
    out, acquired = {"13": ZERO}, {}
    for i, row in enumerate(entered, 1):
        end = str(row.get("loss_year_end") or "")
        if not end[-4:].isdigit() or not 2010 <= int(end[-4:]) <= 2025:
            raise refuse('State AL Business', 'n/a', "Alabama Schedule B: a loss year end is entered as MM/DD/YYYY and carries forward 15 years (2010 to 2025).", "Alabama Schedule B: a loss year end is entered as MM/DD/YYYY and carries forward 15 years (2010 to 2025).")
        loss, prior, now = (amount(_ST, "net operating loss", str(row.get(k) or "0")) for k in ("loss", "used_prior", "used_now"))
        if prior + now > loss:
            raise refuse('State AL Business', 'n/a', "Alabama Schedule B: the loss used cannot be more than the loss.", "Alabama Schedule B: the loss used cannot be more than the loss.")
        out.update({f"r{i}_1": end, f"r{i}_2": loss, f"r{i}_3": prior, f"r{i}_4": now, f"r{i}_5": loss - prior - now})
        out["13"] += now
        if row.get("acquired_from"):
            out[f"r{i}_6"] = "X"
            n = len(acquired) // 4 + 1
            acquired.update({f"r{n}_a": str(row["acquired_from"]), f"r{n}_b": str(row.get("acquired_fein") or ""), f"r{n}_c": end, f"r{n}_d": loss - prior})
    return out, acquired


def _credits(liability, current, prior, railroad_certificate):
    unknown = set(current or {}) - {k for k, _ in CREDITS}
    if unknown or len(prior or ()) > 10:
        raise refuse('State AL Business', 'n/a', "Alabama Schedule BC: an unknown credit part, or more than ten carryforward rows.", "Alabama Schedule BC: an unknown credit part, or more than ten carryforward rows.")
    out, left = {"a": liability, "c5": ZERO, "d7": ZERO}, liability
    excess = {}
    for k, _ in CREDITS:
        row = (current or {}).get(k) or {}
        have, may = (amount(_ST, f"Schedule BC Part {k}", str(row.get(c) or "0")) for c in ("available", "allowable"))
        if k in "JMP" and may > min(times(liability, "0.50"), Decimal(500000) if k == "J" else liability):
            raise refuse('State AL Business', 'n/a', f"Alabama Schedule BC Part {k}: the credit is limited to half of the tax" + (" and $500,000." if k == "J" else "."), f"Alabama Schedule BC Part {k}: the credit is limited to half of the tax" + (" and $500,000." if k == "J" else "."))
        if have and k not in "JMP":
            raise refuse('State AL Business', 'n/a', f"Alabama Schedule BC Part {k}: column 2 is only for Parts J, M and P.", f"Alabama Schedule BC Part {k}: column 2 is only for Parts J, M and P.")
        if k in "JMP" and may > have:
            raise refuse('State AL Business', 'n/a', f"Alabama Schedule BC Part {k}: the credit allowable cannot be more than the credit available.", f"Alabama Schedule BC Part {k}: the credit allowable cannot be more than the credit available.")
        excess[k] = ZERO
        if not have and not may:
            continue
        used = min(may, left)
        excess[k] = may - used
        out.update({f"{k.lower()}_{c}": v for c, v in zip("34567", (may, left, used, left - used, excess[k]))})
        if have:
            out[f"{k.lower()}_2"] = have
        if k not in "BDEFNORST":                                                    # those credits have no carryforward column
            out[f"{k.lower()}_8"] = (have - may if have else ZERO) + excess[k]
        left -= used
        out["c5"] += used
    for i, row in enumerate(prior or (), 1):
        made, before = (amount(_ST, "Schedule BC Section D", str(row.get(k) or "0")) for k in ("amount", "used_before"))
        if before > made:
            raise refuse('State AL Business', 'n/a', "Alabama Schedule BC Section D: the credit used before cannot be more than the credit.", "Alabama Schedule BC Section D: the credit used before cannot be more than the credit.")
        may = min(made - before, amount(_ST, "Schedule BC Section D column 6", str(row["allowable"]))) if row.get("allowable") else made - before
        used = min(may, left)
        left -= used
        out["d7"] += used
        out.update({f"r{i}_1": str(row.get("credit") or ""), f"r{i}_2": str(row.get("generated") or ""), **{f"r{i}_{c}": v for c, v in zip("3456789", (made, before, made - before, may, used, made - before - used, left))}})
    out["e1"], out["e2"] = out["c5"], out["d7"]
    out["e3"] = out["e1"] + out["e2"]
    out["f1"], out["f2"], out["f3"], out["f4"] = excess["N"], excess["O"] if railroad_certificate else ZERO, excess["S"], excess["T"]
    out["f5"] = total(out, ("f1", "f2", "f3", "f4"))
    return out


def _federal_tax(entered, line10, line4, a):
    e = read(_ST, entered, FIT)
    e["8b"] += total(a, ("13", "14", "17", "18", "19"))
    if e["1"] or e["2"] or e["4"]:
        if e["6"]:
            raise refuse('State AL Business', '1', "Alabama Schedule E: enter lines 1, 2 and 4 (consolidated federal return) or line 6, not both.", "Alabama Schedule E: enter lines 1, 2 and 4 (consolidated federal return) or line 6, not both.")
        part = share(_ST, "Schedule E line 3", e["1"], e["2"], 6)
        e["3"], e["5"] = _pct(part), times(e["4"], part)
        e["6"] = e["5"]
    e["7"], e["8a"] = line10, line4
    e["8c"] = e["8a"] + e["8b"]
    part = min(share(_ST, "Schedule E line 9", e["7"], e["8c"], 6, limit=False), Decimal(1)) if e["7"] > 0 and e["8c"] > 0 else ZERO
    e["9"], e["10"] = _pct(part), times(e["6"], part)
    e["12"] = e["10"] - e["11"]
    return e


def compute_al20c(*, lines_20c=None, schedule_a=None, related_members=(), nonbusiness=(), sales=None, percentage_of_sales=False, federal_tax=None, losses=(), credits=None, prior_credits=(),
                  railroad_certificate=False, reviewed=False):
    require_state_package("AL")
    reviewed_only(_ST, "Form 20C", reviewed)
    out = read(_ST, lines_20c, LINES_20C, ("1",))
    a = read(_ST, schedule_a, SCHEDULE_A)
    if related_members:
        exclusive(_ST, "Schedule A line 6", a["6a"] + a["6b"], related_members)
        out["schedule_ab"] = ab = _add_back(related_members)
        a["6a"], a["6b"] = ab["14"], ab["15"]
    if a["6b"] > a["6a"]:
        raise refuse('State AL Business', '6b', "Alabama Schedule A line 6b cannot be more than line 6a.", "Alabama Schedule A line 6b cannot be more than line 6a.")
    a["6c"] = a["6a"] - a["6b"]
    a["11"], a["25"] = total(a, S(1, 5) + ["6c"] + S(7, 10)), total(a, S(12, 24))
    a["26"] = a["11"] - a["25"]
    out["schedule_a"] = a
    out["3"] = a["26"]
    out["4"] = total(out, ("1", "2", "3"))
    if percentage_of_sales:                                                         # filing status 3: Schedule D-2 replaces lines 5 to 14
        d2 = {c: total({k: amount(_ST, "sales", str((v or {}).get(c) or "0")) for k, v in (sales or {}).items()}, sales or {}) for c, _ in _AE}
        if set(sales or {}) - {"1"} or not 0 < d2["al"] <= min(d2["everywhere"], Decimal(100000)):
            raise refuse('State AL Business', '1', "Alabama Schedule D-2: only sales (line 1) are entered, with Alabama sales of $100,000 or less.", "Alabama Schedule D-2: only sales (line 1) are entered, with Alabama sales of $100,000 or less.")
        if nonbusiness or losses or federal_tax or out["11b"] or out["16"]:
            raise refuse('State AL Business', '11b', "Alabama Schedule D-2: nonbusiness income, losses, the federal tax deduction and lines 11b and 16 do not apply.", "Alabama Schedule D-2: nonbusiness income, losses, the federal tax deduction and lines 11b and 16 do not apply.")
        out["schedule_d2"] = {"1_al": d2["al"], "1_everywhere": d2["everywhere"], "2": times(d2["al"], "0.0025")}
        out["15"] = out["schedule_d2"]["2"]
    else:
        factor, d1 = _factor(sales, "Schedule D-1")
        c, sums = _nonbusiness(nonbusiness, ("1a", "1b", "1c", "1d", "1e"), 5)
        if nonbusiness:
            if d1 is None:
                raise refuse('State AL Business', 'n/a', "Alabama Schedule C is only for a multistate corporation; enter the sales on Schedule D-1.", "Alabama Schedule C is only for a multistate corporation; enter the sales on Schedule D-1.")
            c["2_e"], c["2_f"] = sums["e"], sums["f"]
            out["schedule_c"] = c
        out["5"], out["9"] = -sums["e"], sums["f"]
        out["6"] = out["4"] + out["5"]
        out["7"] = _pct(factor)
        if d1:
            out["schedule_d1"] = d1
        out["8"] = times(out["6"], factor)
        out["10"] = out["8"] + out["9"]
        if federal_tax:
            out["schedule_e"] = _federal_tax(federal_tax, out["10"], out["4"], a)
            out["11a"] = out["schedule_e"]["12"]
        else:
            out["11a"] = ZERO
        out["12"] = out["10"] - out["11a"] - out["11b"]
        out["13"] = ZERO
        if losses:
            out["schedule_b"], acquired = _losses(losses)
            out["13"] = out["schedule_b"]["13"]
            if acquired:
                out["schedule_b1"] = acquired
        if out["13"] > max(out["12"], ZERO):
            raise refuse('State AL Business', '13', "Alabama Form 20C line 13: the net operating loss used cannot be more than line 12.", "Alabama Form 20C line 13: the net operating loss used cannot be more than line 12.")
        out["14"] = out["12"] - out["13"]
        out["15"] = times(max(out["14"], ZERO), "0.065")
    if out["16"] > out["15"]:
        raise refuse('State AL Business', '16', "Alabama Form 20C line 16 cannot be more than line 15.", "Alabama Form 20C line 16 cannot be more than line 15.")
    out["17"] = out["15"] - out["16"]
    out["18"] = out["20f"] = ZERO
    if credits or prior_credits:
        out["schedule_bc"] = bc = _credits(out["17"], credits, prior_credits, railroad_certificate)
        out["18"], out["20f"] = bc["e3"], bc["f5"]
    out["19"] = out["17"] - out["18"]
    out["20g"], out["21e"] = total(out, ["20" + c for c in "abcdef"]), total(out, ["21" + c for c in "abcd"])
    out["22"] = out["19"] - out["20g"] + out["21e"]
    if out["21a"] + out["21b"] > over(out["20g"], out["19"] + out["21c"] + out["21d"]):
        raise refuse('State AL Business', '21a', "Alabama Form 20C lines 21a and 21b cannot be more than the overpayment.", "Alabama Form 20C lines 21a and 21b cannot be more than the overpayment.")
    return out


def _k(entered, boxes, factor, apportioned, plain, negative):
    """Schedule K: federal amount (a), factor (b) and apportioned amount (c); `plain` lines go straight to column c."""
    v = read(_ST, entered, boxes, negative)
    out = {}
    for k, x in v.items():
        if k in plain:
            out[f"{k}_c"] = x
        else:
            out[f"{k}_a"], out[f"{k}_c"] = x, times(x, factor) if k in apportioned else x
            if k in apportioned:
                out[f"{k}_b"] = _pct(factor)
    return out


def _entity(form, out, a_boxes, a_last, schedule_a, ordinary, separate, sales, names):
    """Lines from the federal ordinary income to the Alabama ordinary income; `names` are the line numbers of that block in order."""
    federal, rec, adjusted, everywhere, base, pct, here, alabama, health, income = names
    a = read(_ST, schedule_a, a_boxes)
    adds, subs = [k for k, _ in a_boxes if int(k) <= 5], [k for k, _ in a_boxes if int(k) >= 7]
    a["6"], a[str(int(a_last) - 1)] = total(a, adds), total(a, subs)
    a[a_last] = a["6"] - a[str(int(a_last) - 1)]
    out["schedule_a"], out[rec] = a, a[a_last]
    out[adjusted] = out[federal] + out[rec]
    factor, c = _factor(sales, f"{form} Schedule C")
    b, one = _nonbusiness(ordinary, ("1a", "1b", "1c"), 3)
    b2, two = _nonbusiness(separate, ("1e", "1f", "1g"), 3)
    if ordinary or separate:
        if c is None:
            raise refuse('State AL Business', 'n/a', f"Alabama {form} Schedule B is only for an entity with sales outside Alabama; enter Schedule C.", f"Alabama {form} Schedule B is only for an entity with sales outside Alabama; enter Schedule C.")
        out["schedule_b"] = {**b, **{f"1d_{k}": v for k, v in one.items()}, **b2, **{f"1h_{k}": v for k, v in two.items()}}
    if c:
        out["schedule_c"] = c
    out[everywhere], out[alabama] = -one["e"], one["f"]
    out[base] = out[adjusted] + out[everywhere]
    out[pct] = _pct(factor)
    out[here] = times(out[base], factor)
    out[income] = out[here] + out[alabama] - out[health]
    return factor, two


def compute_al20s(*, lines_20s=None, schedule_a_20s=None, nonbusiness_ordinary=(), nonbusiness_separate=(), sales=None, schedule_k=None, schedule_pc=None, reviewed=False):
    require_state_package("AL")
    reviewed_only(_ST, "Form 20S", reviewed)
    out = read(_ST, lines_20s, LINES_20S, ("4", "5"))
    out["1c"] = out["1a"] - out["1b"]
    out["3"] = out["1c"] - out["2"]
    out["6"], out["21"] = total(out, S(3, 5)), total(out, S(7, 20))
    out["22"] = out["6"] - out["21"]
    factor, two = _entity("Form 20S", out, A_20S, "13", schedule_a_20s, nonbusiness_ordinary, nonbusiness_separate, sales, ("22", "23", "24", "25", "26", "27", "28", "29", "30", "31"))
    w = read(_ST, schedule_pc, PC)
    used = ["3" + c for c in "abcdefghijklmn"]
    w["2"], w["4"] = out["32"], total(w, used)
    o2, p1 = w.pop("o2"), w.pop("p1")
    if w["4"] > min(out["32"], w["1"]) or w["3g"] > o2 or w["3h"] > p1:
        raise refuse('State AL Business', '32', "Alabama Schedule PC Part W: the credits used cannot be more than the tax on line 32 or the credits allowable.", "Alabama Schedule PC Part W: the credits used cannot be more than the tax on line 32 or the credits allowable.")
    w["5"], w["6"], w["7"] = w["1"] - w["4"], o2 - w["3g"], p1 - w["3h"]
    w["8"] = w["6"] + w["7"]
    if w["8"] > w["5"]:
        raise refuse('State AL Business', '1', "Alabama Schedule PC Part W line 1 must include Parts O and P.", "Alabama Schedule PC Part W line 1 must include Parts O and P.")
    w["9"] = w["5"] - w["8"]
    if schedule_pc:
        out["schedule_pc"] = w
    out["33"], out["35d"] = w["4"], w["8"]
    out["34"] = out["32"] - out["33"]
    out["35e"], out["36c"] = total(out, ("35a", "35b", "35c", "35d")), out["36a"] + out["36b"]
    out["37"] = out["34"] - out["35e"] + out["36c"]
    if out["36a"] > over(out["35e"], out["34"] + out["36b"]):
        raise refuse('State AL Business', '36a', "Alabama Form 20S line 36a cannot be more than the overpayment.", "Alabama Form 20S line 36a cannot be more than the overpayment.")
    shared = {"2", "3a", "3b", "4", "5", "6", "7a", "7b", "7c", "8", "9", *S(11, 11), "12a", "12b", *S(13, 15), "18a", "18b", "18c", "19", "20a", "20b", "20c"}
    k = _k(schedule_k, K_20S, factor, shared, ("16", "22", "25"), ("2", "3a", "7a", "7b", "8", "9", "20c"))
    for c in "ac":
        k[f"3c_{c}"] = k[f"3a_{c}"] - k[f"3b_{c}"]
        k[f"7d_{c}"] = k[f"7a_{c}"] + k[f"7b_{c}"] - k[f"7c_{c}"]
    k.update({"1_c": out["31"], "10_c": two["b"], "17_c": two["d"], "21_c": w["9"]})
    out["schedule_k"] = k
    return out


def compute_al65(*, lines_65=None, schedule_a_65=None, nonbusiness_ordinary=(), nonbusiness_separate=(), sales=None, schedule_k_65=None, schedule_pc=None, reviewed=False):
    require_state_package("AL")
    reviewed_only(_ST, "Form 65", reviewed)
    out = read(_ST, lines_65, LINES_65, ("4", "5", "6", "7"))
    out["1c"] = out["1a"] - out["1b"]
    out["3"] = out["1c"] - out["2"]
    out["8"] = total(out, S(3, 7))
    if out["16b"] > out["16a"]:
        raise refuse('State AL Business', '16b', "Alabama Form 65 line 16b cannot be more than line 16a.", "Alabama Form 65 line 16b cannot be more than line 16a.")
    out["16c"] = out["16a"] - out["16b"]
    out["22"] = total(out, S(9, 15) + ["16c"] + S(17, 21))
    out["23"] = out["8"] - out["22"]
    factor, two = _entity("Form 65", out, A_65, "11", schedule_a_65, nonbusiness_ordinary, nonbusiness_separate, sales, ("23", "24", "25", "26", "27", "28", "29", "30", "31", "32"))
    w = read(_ST, schedule_pc, PC)
    if any(w[k] for k in w if k[0] == "3"):
        raise refuse('State AL Business', '3a', "Alabama Schedule PC Part W lines 3a to 3n are only for Form 20S.", "Alabama Schedule PC Part W lines 3a to 3n are only for Form 20S.")
    out["33"], out["34"] = w["o2"], w["p1"]
    if out["33"] + out["34"] > w["1"]:
        raise refuse('State AL Business', '1', "Alabama Schedule PC Part W line 1 must include Parts O and P.", "Alabama Schedule PC Part W line 1 must include Parts O and P.")
    if schedule_pc:
        out["schedule_pc"] = {"1": w["1"], "5": w["1"], "6": w["o2"], "7": w["p1"], "8": w["o2"] + w["p1"], "9": w["1"] - w["o2"] - w["p1"]}
    shared = {k for k, _ in K_65} - {"22", "23"}
    k = _k(schedule_k_65, K_65, factor, shared, ("22", "23"), ("2", "3a", "8a", "8b", "9", "10", "20c"))
    for c in "ac":
        k[f"3c_{c}"] = k[f"3a_{c}"] - k[f"3b_{c}"]
        k[f"8d_{c}"] = k[f"8a_{c}"] + k[f"8b_{c}"] - k[f"8c_{c}"]
    k.update({"1_c": out["32"], "11_c": two["b"], "17_c": two["d"], "21_c": w["1"] - w["o2"] - w["p1"]})
    out["schedule_k"] = k
    return out


def _privilege(out, percent, first, deductions, income, credit, maximum):
    """Part B from the net worth subject to apportionment to the tax due, then page 1. Line names follow one another from `first` (net worth subject to apportionment)."""
    n = lambda i: str(int(first) + i)
    b = out["computation"]
    pct = _percent("apportionment factor", percent)
    b[n(1)], b[n(2)] = pct, times(b[first], pct / 100)
    last = int(deductions[-1])
    b[str(last + 1)] = total(b, deductions)
    b[str(last + 2)] = over(b[n(2)], b[str(last + 1)])
    rate = next((Decimal(r) for start, r in FEE if b[income] >= start), Decimal("0.00025"))
    b[income[:-1] + "b"] = rate
    gross = str(int(income[:-1]) + 1)
    b[gross] = times(b[str(last + 2)], rate)
    due = str(int(credit) + 1)
    b[due] = min(over(b[gross], b[credit]), Decimal(maximum))
    out["5"] = b[due]
    out["filing_required"] = b[due] > 100
    out["7"] = out["5"] - out["6"]
    out["10"] = total(out, ("7", "8", "9"))
    out["11"], out["12"] = max(out["10"], ZERO), max(-out["10"], ZERO)
    return out


def compute_al_cpt(*, entity="c_corporation", net_worth_cpt=None, exclusions_cpt=None, apportionment_percent="100", payments=None, reviewed=False):
    require_state_package("AL")
    reviewed_only(_ST, "Form CPT", reviewed)
    if entity not in ENTRY_CHOICES["entity"]:
        raise refuse('State AL Business', 'n/a', "Alabama Form CPT: choose the type of taxpayer.", "Alabama Form CPT: choose the type of taxpayer.")
    out = read(_ST, payments, PAID)
    worth, b = read(_ST, net_worth_cpt, CPT), read(_ST, exclusions_cpt, CPT_B, ("17a",))
    if entity != "financial_institution_group" and (b["3"] or b["6"]):
        raise refuse('State AL Business', '3', "Alabama Form CPT Part B lines 3 and 6 are only for financial institutions.", "Alabama Form CPT Part B lines 3 and 6 are only for financial institutions.")
    worth["5"] = b["1"] = total(worth, S(1, 4))
    out["net_worth"], out["computation"] = worth, b
    b["7"] = total(b, S(2, 6))
    b["8"] = over(b["1"], b["7"])
    return _privilege(out, apportionment_percent, "8", S(11, 14), "17a", "19", 15000 if entity == "c_corporation" else 3000000)


def compute_al_ppt(*, part="s_corporation", family_entity=False, net_worth_ppt=None, exclusions_ppt=None, apportionment_percent="100", payments=None, reviewed=False):
    require_state_package("AL")
    reviewed_only(_ST, "Form PPT", reviewed)
    if part not in ENTRY_CHOICES["part"] or (family_entity and part == "s_corporation"):
        raise refuse('State AL Business', 'n/a', "Alabama Form PPT: choose the type of entity; the family election is only for a limited liability entity.", "Alabama Form PPT: choose the type of entity; the family election is only for a limited liability entity.")
    out = read(_ST, payments, PAID)
    worth, b = read(_ST, net_worth_ppt, PPT), read(_ST, exclusions_ppt, PPT_B, ("16a",))
    groups = {"s_corporation": (S(1, 4), "5"), "limited_liability_entity": (S(6, 8), "9"), "disregarded_entity": (S(12, 14), "15")}
    mine, last = groups[part]
    if any(worth[k] for k in worth if k not in mine):
        raise refuse('State AL Business', 'n/a', "Alabama Form PPT Part A: enter only the lines of the chosen type of entity.", "Alabama Form PPT Part A: enter only the lines of the chosen type of entity.")
    worth = {k: worth[k] for k in mine}
    worth[last] = b["1"] = total(worth, mine)
    out["net_worth"], out["computation"] = worth, b
    b["5"] = total(b, S(2, 4))
    b["6"] = over(b["1"], b["5"])
    b["13"] = times(max(b["16a"], ZERO), "0.30")
    return _privilege(out, apportionment_percent, "6", S(9, 13), "16a", "18", 500 if family_entity else 15000)
