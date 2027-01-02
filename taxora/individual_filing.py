"""Drafts and approved filing copies of a simple 2025 Form 1040.

Built: single, married filing jointly or head of household; W-2 wages, IRA and
pension income, social security, interest and dividends with Schedule B, up to
ten dependents with Schedule 8812, the earned income credit with Schedule EIC,
one sole proprietorship (Schedules C, SE, 1 and 2 and Forms 4562, 8829 and 8995 or 8995-A),
stock and fund sales (Schedule D and Form 8949), up to three rental properties (Schedule E and Form 8582),
the child care and education credits (Forms 2441 and 8863 and Schedule 3),
the saver's credit (Form 8880), a health savings account for each spouse (Form 8889),
income up to $500,000 (Forms 8959 and 8960), early IRA and pension withdrawals (Form 5329),
Marketplace health insurance (Form 8962), home energy credits (Form 5695), foreign tax of up to $300 ($600 joint) without Form 1116,
IRA basis and Roth conversions (Form 8606), household employees (Schedule H),
Schedule K-1 income without losses (Schedule E page 2 and Form 7203),
unemployment pay and other Schedule 1 income, tax-exempt interest,
standard deduction with the age and blindness amounts, Schedule 1-A for seniors, tips, overtime and car loan interest,
or Schedule A, Tax Table and qualified dividend worksheet, withholding and
estimated payments, refund by direct deposit to one account. Every other fact is confirmed absent or the return is refused.
Source: f1040--2025.pdf (standard deduction amounts are printed beside line 12e).
"""
import json
import re
from decimal import Decimal
from hashlib import sha256
from io import BytesIO

from pypdf import PdfReader, PdfWriter

from . import individual_adjustments as personal, individual_business as business, individual_eic as eic, individual_filing_credits as extras
from . import individual_filing_1a as additional, individual_filing_savings as savings
from . import individual_claimed as claimed, individual_early as early, individual_exchange as exchange, individual_extra_payments as extra_payments, individual_farm as farming, individual_farm_rental as cropshare, individual_gifts as gifts, individual_head as head, individual_high_income as high, individual_home_energy as energy, individual_household as household, individual_ira_basis as basis, individual_kiddie as kiddie, individual_k1 as passthrough, individual_marketplace as marketplace, individual_other_income as misc, individual_qbi as limited, individual_rental as rental, individual_rollovers as rollovers
from . import individual_sales as sales, individual_schedules as schedules, individual_status as statuses, individual_adoption as adopting, individual_child_election as election, individual_uncollected as unpaid, individual_unreported_tips as untold
from .business_attachments import _keys as box_keys
from .corporate_filing import _stamped_page, mail_problems
from .diagnostics import refuse
from .eic_2025 import LIMIT as EIC_LIMIT
from .filing_approval import signed
from .form1040_from_data import form1040_from_data
from .form1040_pdf import _convert, default_template_dir
from .form1065_pdf import _append_statements, _statement_lines
from .print_set import build_return_set
from .text_fit import ssn_problems, too_wide

STANDARD_DEDUCTION = {"single": "15750", "mfj": "31500", "hoh": "23625", "mfs": "15750", "qss": "31500"}
STATUS_BOX = {"single": "cb8", "mfj": "cb10", "hoh": "cb9", "mfs": "cb12", "qss": "cb11"}
# Each must be answered False; True means the return needs something this printer does not do.
# The ones in ANSWERED_BY may be True when the named entry gives the facts.
CONFIRM_NOT = ("age_65_or_blind", "claimed_as_dependent", "has_dependents", "itemizes", "foreign_accounts",
               "claims_earned_income_credit", "other_income", "other_adjustments_or_credits",
               "tips_overtime_or_car_loan_deduction", "marketplace_insurance", "household_employment",
               "tax_exempt_interest", "dependent_care_or_employer_hsa", "deceased", "identity_protection_pin",
               "nonresident_or_dual_status_alien", "main_home_outside_us")
ANSWERED_BY = {"has_dependents": ("dependents",), "age_65_or_blind": ("age_blind",), "itemizes": ("itemized",),
               "claims_earned_income_credit": ("earned_income_credit",), "tips_overtime_or_car_loan_deduction": additional.ENTRIES,
               "tax_exempt_interest": ("tax_exempt",), "identity_protection_pin": ("identity_pins",),
               "foreign_accounts": ("foreign_accounts",), "marketplace_insurance": ("marketplace",),
               "household_employment": ("household",), "claimed_as_dependent": ("claimed_by_another",)}
SCHEDULE_B_LIMIT = Decimal("1500")
# Box widths in points, from the pinned 2025 Form 1040.
WIDTHS = {"first": 215, "last": 214, "street": 381, "apt": 48, "city": 294, "state": 63, "zip": 70,
          "occupation": 101}
AGI_LIMIT = Decimal("500000")  # the state and local tax limit shrinks above this
INCOME = ("wages", "medicare_wages", "interest", "dividends", "qualified_dividends", "section_199a_dividends")
PAYMENTS = ("w2_withholding", "form1099_withholding", "estimated_payments")
PARTS = {"filing_status", "taxpayer", "spouse", "address", "digital_assets", "confirm", "income", "payments"}
OPTIONAL = {"dependents", "claims", "interest_payers", "dividend_payers", "foreign_trust", "foreign_accounts", "foreign_tax", "marketplace", "age_blind",
            "retirement", "early_withdrawals", "itemized", "donated_goods", "earned_income_credit", "direct_deposit", "business", "second_business", "business_deduction", "capital_gains", "depreciation",
            "adjustments", "ira_deduction", "ira_basis", "rentals", "child_care", "education", "savers_credit", "hsa", "second_hsa", "high_income", "home_energy", "home_person", "household", "k1_income", "payroll_taxes_withheld", "released_children", "rollovers", "charitable_ira_gifts", "public_safety_premiums", "excess_social_security", "extension_payment", "claimed_by_another", "farm", "farm_rental", "unreported_tips", "uncollected_tax_wages", "adoption", "child_income", "installment_sales", "land_exchange", "other_income", "separate", "surviving_spouse", "tax_exempt", "identity_pins",
            *additional.ENTRIES}
PERSON = ("first", "last", "ssn", "occupation")
PERSON_BOXES = {"taxpayer": (("w14", "first"), ("w15", "last"), ("w16", "ssn")),
                "spouse": (("w17", "first"), ("w18", "last"), ("w19", "ssn"))}
ADDRESS_BOXES = (("w20", "street"), ("w21", "apt"), ("w22", "city"), ("w23", "state"), ("w24", "zip"))


def _no(message, fix="Correct the return input."):
    return refuse("Form 1040", "filing copy", message, fix)


def _money(value, name):
    text = str(value)
    if not re.fullmatch(r"\d{1,9}(\.\d{1,2})?", text):
        raise _no(f"{name} must be an amount of zero or more, such as 1234.56.")
    return Decimal(text)


def _checked(q):
    """Validate the input; return (income, payments, dependents, Schedule B payers,
    retirement lines, adjusted gross income, business or None,
    capital gains or None)."""
    if type(q) is not dict or set(q) - PARTS - OPTIONAL:
        raise _no("The return has unknown parts.", "Use only: " + ", ".join(sorted(PARTS | OPTIONAL)) + ".")
    missing = sorted(PARTS - {"spouse"} - set(q))
    if missing:
        raise _no("The return is missing: " + ", ".join(missing) + ".")
    status = q["filing_status"]
    if not isinstance(status, str) or status not in STANDARD_DEDUCTION:
        raise _no("filing_status must be single, mfj, mfs, hoh or qss.")
    if (status == "mfj") != ("spouse" in q):
        raise _no("Give spouse exactly when the return is joint.")
    if type(q["address"]) is dict and type(q["taxpayer"]) is dict:
        statuses.check(q, OPTIONAL)
    confirm = q["confirm"]
    unanswered = [name for name in CONFIRM_NOT if type(confirm) is not dict or confirm.get(name) is not False
                  and not (confirm.get(name) is True and any(q.get(entry) for entry in ANSWERED_BY.get(name, ())))]
    if unanswered or set(confirm) - set(CONFIRM_NOT):
        raise _no("A filing copy needs these answered false: " + ", ".join(unanswered or sorted(confirm)) + ".",
                  "A return where one of these is true needs forms this printer does not produce.")
    if (claimed.ENTRY in q) != confirm["claimed_as_dependent"]:
        raise _no("confirm claimed_as_dependent must be true exactly when claimed_by_another is given.")
    claimed.check(q)
    farming.check_beside(q)
    cropshare.check_beside(q)
    if any(name in q for name in additional.ENTRIES) != confirm["tips_overtime_or_car_loan_deduction"]:
        raise _no("confirm tips_overtime_or_car_loan_deduction must be true exactly when tips, tips_by_employer, overtime or car_loans is given.")
    if type(q["digital_assets"]) is not bool:
        raise _no("digital_assets must be true or false.")
    problems = []
    for who in ("taxpayer", "spouse"):
        if who not in q:
            continue
        person = q[who]
        if type(person) is not dict or set(person) - set(PERSON):
            raise _no(f"{who} takes only: " + ", ".join(PERSON) + ".")
        problems += [f"{who} {name} is missing" for name in PERSON
                     if not isinstance(person.get(name), str) or not person[name].strip()]
        text = {k: v for k, v in person.items() if k != "ssn"}
        problems += [f"{who} {p}" for p in mail_problems(None, text)]
        problems += too_wide([(f"{who} {k}", v, WIDTHS[k]) for k, v in text.items()], 10)
    address = q["address"]
    if type(address) is not dict or set(address) - {name for _, name in ADDRESS_BOXES} - {"apt"}:
        raise _no("address takes only street, apt, city, state and zip.")
    problems += [f"address {name} is missing" for name in ("street", "city", "state", "zip")
                 if not isinstance(address.get(name), str) or not address[name].strip()]
    problems += mail_problems(None, address)
    problems += too_wide([(f"address {k}", v, WIDTHS[k]) for k, v in address.items()], 10)
    problems += ssn_problems({who: q[who].get("ssn") for who in ("taxpayer", "spouse") if who in q})
    if problems:
        raise _no("; ".join(problems) + ".")
    amounts = []
    for part, names in (("income", INCOME), ("payments", PAYMENTS)):
        given = q[part]
        if type(given) is not dict or set(given) - set(names):
            raise _no(f"{part} takes only: " + ", ".join(names) + ". Others are not printed: "
                      + ", ".join(sorted(set(given) - set(names))) + ".")
        amounts.append({name: _money(given.get(name, "0"), name) for name in names})
    income, payments = amounts
    if "medicare_wages" not in q["income"]:
        raise _no("medicare_wages (W-2 box 5) is missing.")
    told = untold.figure(q, income["medicare_wages"])
    if told:
        income["wages"] += told["income"]      # line 1z from here on; lines 1a and 1c are set apart when printed
    bare = unpaid.figure(q, income["medicare_wages"])
    if bare:
        income["wages"] += bare["income"]
    dependents = schedules.check_dependents(q)
    head.check(q)
    children = len(dependents) + len(head.children(q))
    # Below these limits the filer may be owed an earned income credit.
    trade = business.figure(q, income)
    profit, adjustments = (trade["profit"], trade["adjustments"]) if trade else (Decimal(0), Decimal(0))
    gains = sales.figure(q)
    gain = gains["line7"] if gains else Decimal(0)
    plain = schedules.retirement_lines(q, income)
    other = profit + gain + income["wages"] + income["interest"] + income["dividends"] + plain["4b"] + plain["5b"]
    unusual, tax_exempt = misc.figure(q), misc.tax_exempt(q)
    if savings.hsa_income(q):
        unusual = {**unusual, "8f": savings.hsa_income(q)}
    elected = election.figure(q)
    if elected and elected["income"]:
        unusual = {**unusual, "8z": elected["income"]}
    other += sum(unusual.values())
    k1 = passthrough.figure(q, income, gains)
    share = k1["net"] if k1 else Decimal(0)
    other += share
    farm = farming.figure(q, income)
    other += farm["profit"] if farm else Decimal(0)
    work = trade or farm or (k1["work"] if k1 else None)
    if work and not trade:
        adjustments = work["adjustments"]
    rent = rental.figure(q, other - sum(personal.plain(q).values(), trade["adjustments"] - trade["half"] if trade else Decimal(0)))
    rent = cropshare.figure(q) or rent                          # never both
    net_rent = rent["net"] if rent else Decimal(0)
    other += net_rent
    extra = personal.figure(q, income, other, work)
    adjustments += sum(extra.values())
    retired = schedules.retirement_lines(q, income, profit + gain + net_rent + share + (farm["profit"] if farm else 0) + sum(unusual.values()), adjustments, tax_exempt)
    total = other + retired["6b"]
    interest = personal.student_loan(q, total, adjustments)
    if interest:
        extra["21"] = interest
        adjustments += interest
    agi = total - adjustments
    if agi < 0:
        raise _no("The business, farm or rental loss is more than the other income, which may leave a net operating loss.",
                  "Prepare the net operating loss by hand.")
    if agi < EIC_LIMIT[status == "mfj"][min(children, 3)] \
            and "earned_income_credit" not in q and claimed.ENTRY not in q and statuses.may_claim_eic(q) and not schedules.credit_impossible(q, income, children):
        raise _no("Income this low may qualify for the earned income credit.",
                  "Add the earned_income_credit entry, which also settles that no credit is due.")
    schedules.account_values(q)
    payers = schedules.check_payers(q, income, SCHEDULE_B_LIMIT)
    if income["qualified_dividends"] > income["dividends"]:
        raise _no("qualified dividends can't be more than dividends.")
    claimed.check_unearned(q, total, income["wages"] + profit + (farm["profit"] if farm else 0))
    if total > AGI_LIMIT:
        raise _no("Income over $500,000 is not figured here.", "Prepare the return by hand.")
    return income, payments, dependents, payers, retired, agi, trade, gains, extra, rent, unusual, tax_exempt, k1, farm, told, bare


def compute(q):
    """Every printed Form 1040 amount for a simple return."""
    return _figured(q)[0]


def _child_credit_limit(given, schedule3, line, result, dependents, boxes):
    """What the child tax credit takes before the credit on Schedule 3 ``line``.

    With a qualifying child, claiming that credit brings in Schedule 8812 Credit Limit Worksheet B. It doesn't depend on the amount
    claimed, so any amount shows its line 14."""
    trial = form1040_from_data(**given, schedule3={**schedule3, line: "0.01"})["trace"].get("schedule8812") if dependents else None
    sheet_b = trial["credit_limit_worksheet_b"] if trial else None
    if not sheet_b:
        return Decimal(result["form1040"]["19"])
    if boxes is None and "7" not in sheet_b["skipped_lines"]:
        raise _no(*schedules.NEEDS_BOXES)
    return Decimal(sheet_b["limit_for_8396_8839_5695_8859"])


def _figured(q):
    """(Form 1040 lines, Schedule 8812 result or None, Schedule B payers, Schedule 1-A result or None,
    Schedule A lines or None, earned income credit or None, business and sales schedules)."""
    income, payments, dependents, payers, retired, agi, trade, gains, extra, rent, unusual, tax_exempt, k1, farm, told, bare = _checked(q)
    partner = farm or (k1["work"] if k1 else None)
    work = trade or partner  # who has self-employment earnings
    filers = schedules.check_age_blind(q)
    seniors = schedules.figure_1a(q, filers, agi, additional.inputs(q, income["wages"]))
    if seniors:
        additional.check_result(q, seniors)
    earned = income["wages"] + sum(one["profit"] - one["half"] for one in (trade, farm) if one)
    deduction = claimed.standard(q, Decimal(STANDARD_DEDUCTION[q["filing_status"]]), earned) + schedules.extra_standard_deduction(q, filers)
    if "donated_goods" in q and "itemized" not in q:
        raise _no("donated_goods needs the itemized entry too.")
    itemized = schedules.figure_a(q, agi, Decimal(-1) if statuses.spouse_itemizes(q) else deduction)
    if itemized:
        deduction = itemized["17"]
    rich = high.figure(q, income, trade or farm, gains, rent, itemized, agi, k1, work)
    earned_income = income["wages"] + max(work["profit"] - work["half"] - work["sep"] if work else Decimal(0), Decimal(0))
    untaxed = rollovers.figure(q)
    nondeductible = basis.figure(q, retired, earned_income, untaxed["ira"] if untaxed else Decimal(0))
    # A conversion doesn't owe the additional tax on early withdrawals.
    soon = early.figure(q, {**retired, "4b": retired["4b"] - nondeductible["conversion"]} if nondeductible else retired)
    over = savings.hsa_excess(q)
    if soon and over:
        soon = {**soon, "direct": False}       # Form 5329 is attached anyway
    penalty = (soon["tax"] if soon else 0) + sum(Decimal(lines["49"]) for lines in over.values())
    extra_taxes = {**high.taxes(rich), **({"8": f"{penalty:.2f}"} if penalty else {}), **savings.hsa_tax(q)}
    if told:
        extra_taxes["5"] = f"{told['tax']:.2f}"
    if bare:
        extra_taxes["6"] = f"{bare['tax']:.2f}"
    staff = household.figure(q)
    extra_taxes.update(household.tax(staff))
    market = marketplace.figure(q, agi, tax_exempt, retired, dependents or [])
    owed_back, refundable = marketplace.repayment(market), marketplace.credit(market)
    withheld = payments["w2_withholding"] + payments["form1099_withholding"] + high.withheld(rich)
    adopted = adopting.figure(q, agi)
    entered = {"1z": income["wages"], "2b": income["interest"], "3a": income["qualified_dividends"],
               "3b": income["dividends"], "4b": retired["4b"], "5b": retired["5b"], "6b": retired["6b"],
               "12e": deduction, "13b": seniors["38"] if seniors else 0, "25d": withheld,
               "26": payments["estimated_payments"], "30": adopted["line13"] if adopted else 0}
    credits = {"filer_tins": ["valid_ssn"] * (2 if "spouse" in q else 1), "dependents": dependents} if dependents else None
    boxes = schedules.payroll_withheld(q, income)
    if credits:
        credits["ss_medicare_withheld"] = f"{boxes or 0:.2f}"
    if credits and trade:
        credits["business_profit"] = f"{trade['profit']:.2f}"
    elif credits and partner:
        credits["farm_profit" if farm else "business_profit"] = f"{partner['profit']:.2f}"
    amt = {"schedule1a_line37": seniors["37"]} if seniors else {}
    depreciated = (trade["equipment"]["yearly"] if trade and trade["equipment"] else 0) + (rent["most_amt"] if rent else 0) + (k1["amt"] if k1 else 0)
    if depreciated:
        amt["other_adjustments"] = {"2l": f"{depreciated:.2f}"}  # the most it could be
    engine = business.engine_inputs(trade, limited.inputs(q, trade))
    if partner:
        engine["schedule_se"] = partner["se"]
    two = bool(trade) and len(trade["parts"]) > 1
    if k1 and k1["qbi"]:
        engine["qbi"] = {"trades": [*engine.get("qbi", {}).get("trades", []), *({"qbi": row["qbi"]} for row in k1["qbi"])]}
    if farm:
        engine["qbi"] = {"trades": [{"qbi": row["qbi"]} for row in farm["qbi"]]}
    engine.update(limited.dividends(income, engine))
    schedule_e = (rent["net"] if rent else Decimal(0)) + (k1["net"] if k1 else Decimal(0))
    if extra:
        part2 = {**engine.get("schedule1", {}).get("part2", {}), **{line: f"{v:.2f}" for line, v in extra.items()}}
        engine["schedule1"] = {"part2": part2}
    part1 = {line: f"{v:.2f}" for line, v in {**unusual, **({"5": schedule_e} if rent or k1 else {}), **({"3": trade["profit"]} if two else {}), **({"6": farm["profit"]} if farm else {})}.items()}
    if part1:
        engine.setdefault("schedule1", {})["part1"] = part1
    given = dict(filing_status=q["filing_status"], itemized=bool(itemized), child_credits=credits, education=extras.education(q),
                                schedule2={**extra_taxes, **({"4": trade["se"]["lines"]["12"]} if two and not trade["se"]["stop"] else {}), **({"1a": f"{owed_back:.2f}"} if owed_back else {})} or None,
                                eic=eic.inputs(q, income, work, gains, rent, tax_exempt + (k1["passive"] if k1 else 0)), **engine,
                                capital={"schedule_d": gains["input"], **({f"line{n}_other": f"{gains['installment'][kind]:.2f}" for n, kind in ((4, "short"), (11, "long"))} if gains["installment"] else {})} if gains else None,
                                schedule_a_line7=f"{itemized['7']:.2f}" if itemized else None,
                                amt=amt or None,
                                lines={line: f"{Decimal(v):.2f}" for line, v in entered.items()})
    paid = {line: f"{v:.2f}" for line, v in ({"9": refundable} | extra_payments.figure(q, income["medicare_wages"], 2025)).items() if v}
    result = form1040_from_data(**given, schedule3=dict(paid) or None)
    childs = None
    if claimed.has_parent(q):
        childs = kiddie.figure(q, result["form1040"], income, extra.get("18", Decimal(0)), [what for what, there in (
            ("itemized deductions", itemized), ("capital gains", gains), ("a business", trade), ("a farm", farm), ("Schedule K-1 income", k1)) if there])
        if childs["line18"] is not None:
            given["overrides"] = {"16": f"{childs['line18']:.2f}"}
            result = form1040_from_data(**given, schedule3=dict(paid) or None)
    elected = election.figure(q)
    if elected:
        given["overrides"] = {"16": f"{Decimal(result['form1040']['16']) + elected['tax']:.2f}"}
        result = form1040_from_data(**given, schedule3=dict(paid) or None)
    # Each credit is limited by the tax less the credits before it, so each needs another pass.
    tax, schedule3 = Decimal(result["form1040"]["18"]), dict(paid)
    abroad = misc.foreign_tax(q, income, Decimal(result["form1040"]["16"]) + owed_back)
    if abroad:
        schedule3["1"] = f"{abroad:.2f}"
        result = form1040_from_data(**given, schedule3=schedule3)
    care = extras.child_care(q, income, work, agi, tax - abroad)
    if care and care["credit"]:
        schedule3["2"] = f"{care['credit']:.2f}"
        result = form1040_from_data(**given, schedule3=schedule3)
    studies = result["trace"].get("form8863")
    earlier = abroad + sum(Decimal(v) for v in (schedule3.get("2", 0), studies["line_candidates"]["schedule3.3"] if studies else 0))
    saved = savings.saver(q, agi, tax, earlier)
    if saved:
        schedule3["4"] = f"{saved['credit']:.2f}"
        result = form1040_from_data(**given, schedule3=schedule3)
    home, better, green = energy.entered(q), None, None
    if home:
        earlier += saved["credit"] if saved else 0
        better = energy.improvements(home, tax, earlier)
        if better:
            earlier += better["line32"]
            schedule3["5b"] = f"{better['line32']:.2f}"
            result = form1040_from_data(**given, schedule3=schedule3)
        if energy.has_clean(home):
            if adopted:
                raise _no("Solar, wind, geothermal and battery credits (Form 5695 Part I) are not figured together with the adoption credit.",
                          "Prepare this return by hand.")
            child = _child_credit_limit(given, schedule3, "5a", result, dependents, boxes)
            green = energy.clean(home, tax, earlier, child)
            if green["line15"]:
                schedule3["5a"] = f"{green['line15']:.2f}"
        result = form1040_from_data(**given, schedule3=dict(schedule3) or None)
    if adopted:
        before = sum(Decimal(schedule3.get(line, 0)) for line in ("1", "2", "4", "5b")) + Decimal(studies["line_candidates"]["schedule3.3"] if studies else 0)
        adopted = adopting.limited(adopted, tax, before, _child_credit_limit(given, schedule3, "6c", result, dependents, boxes))
        if adopted["line18"]:
            schedule3["6c"] = f"{adopted['line18']:.2f}"
        elif not adopted["line13"]:
            raise _no("The adoption credit on this return comes to nothing.", "Remove adoption, and keep the carryforward for 2026.")
        result = form1040_from_data(**given, schedule3=dict(schedule3) or None)
    if boxes is None and (result["trace"].get("schedule8812") or {}).get("part_ii_b_used"):
        raise _no(*schedules.NEEDS_BOXES)
    lines = dict(result["form1040"])
    earned = result["trace"].get("eic")
    if earned:
        eic.check_claim(q, earned)
    self_employment_tax = Decimal(work["se"]["lines"]["12"]) if work else 0
    other_taxes = self_employment_tax + sum(Decimal(tax) for tax in extra_taxes.values())
    if Decimal(lines.get("17", "0")) != owed_back or Decimal(lines.get("23", "0")) != other_taxes:
        raise _no("This return owes, or may owe, additional taxes that need Schedule 2 lines this printer does not produce.")
    money = lambda v: f"{Decimal(v):.2f}"
    lines.update({"1a": money(income["wages"] - sum(one["income"] for one in (told, bare) if one)), **({"1g": money(bare["income"])} if bare else {}), **({"1c": money(told["income"])} if told else {}), "2a": money(tax_exempt),
                  **{line: money(retired[line]) for line in ("4a", "5a", "6a") if line in retired},
                  "11b": lines["11a"], "25a": money(payments["w2_withholding"]),
                  "25b": money(payments["form1099_withholding"]), "25c": money(high.withheld(rich)),
                  "35a": lines["34"], "36": "0.00"})
    qbi = result["trace"].get("qbi")
    if qbi:
        if two and qbi["form"] != "8995":
            raise _no("With this income, two businesses need Form 8995-A with more than one column.", "Prepare Form 8995-A by hand.")
        limited.check(q, trade, qbi)
        if k1 and k1["qbi"] and qbi["form"] != "8995":
            raise _no("With this income, Schedule K-1 business income needs Form 8995-A for more than one owner's figures.",
                      "Prepare Form 8995-A by hand.")
    attached = business.print_values(q, trade, qbi) if trade else limited.print_values(q, None, qbi) if qbi else {}
    if farm:
        if qbi and qbi["form"] != "8995":
            raise _no("With this income, a farm needs Form 8995-A.", "Prepare Form 8995-A by hand.")
        attached.update(farming.work_values(q, farm, money(lines["10"])))
        if qbi:
            attached["8995"].update(passthrough.form_8995_rows(farm, 0))
            attached["8995"].update({(1, line): qbi["line_candidates"][line] for line in ("2", "4", "5")})
            attached["8995"][1, "16"] = qbi["line_candidates"]["16"].lstrip("-")       # the form prints the parentheses
    elif partner:
        attached.update(passthrough.work_values(q, partner, money(lines["10"])))
    if k1 and k1["qbi"]:
        attached["8995"].update(passthrough.form_8995_rows(k1, len(trade["parts"]) if trade else 0))
        attached["8995"].update({(1, line): qbi["line_candidates"][line] for line in ("2", "4", "5")})
    if rich:
        attached.update(high.print_values(q, rich))
    if over or soon and not soon["direct"]:
        attached["5329"] = early.print_values(q, soon, over)
    if staff:
        attached["1040sh"] = household.print_values(q, staff)
    if elected:
        sheets = election.print_values(q, elected)
        attached["8814"] = sheets if len(sheets) > 1 else sheets[0]
    if childs:
        attached["8615"] = kiddie.print_values(q, childs)
    swap = exchange.figure(q)
    if swap:
        attached["8824"] = exchange.print_values(q, swap)
    if nondeductible:
        attached["8606"] = nondeductible["sheets"]
    if extra_taxes:
        name, ssn = schedules.header(q)
        sheet = attached.setdefault("1040s2", {(1, "w1"): name, (1, "w2"): ssn})
        sheet.update({(2 if line == "17c" else 1, line): tax for line, tax in extra_taxes.items()})
        if told:
            sheet[1, "7"] = extra_taxes["5"]
            sheets = untold.print_values(q, told)
            attached["4137"] = sheets if len(sheets) > 1 else sheets[0]
        if bare:
            sheet[1, "7"] = extra_taxes["6"]
            sheets = unpaid.print_values(q, bare)
            attached["8919"] = sheets if len(sheets) > 1 else sheets[0]
        if "17c" in extra_taxes:
            sheet[2, "18"] = extra_taxes["17c"]
        sheet[2, "21"] = money(other_taxes)
        if soon and soon["direct"]:
            sheet[1, "cb12"] = "X"  # Form 5329 is not required
    if owed_back:
        name, ssn = schedules.header(q)
        sheet = attached.setdefault("1040s2", {(1, "w1"): name, (1, "w2"): ssn})
        sheet.update({(1, line): money(owed_back) for line in ("1a", "1z", "w4")})  # w4 is line 3
    if market:
        attached["8962"] = marketplace.print_values(q, market)
    if extra or rent or unusual or k1 or farm:
        name, ssn = schedules.header(q)
        sheet = attached.setdefault("1040s1", {(1, "w1"): name, (1, "w2"): ssn})
    if extra:
        sheet.update({(2, line): money(v) for line, v in extra.items()})
        sheet[2, "26"] = money(lines["10"])
    if farm:
        sheet[1, "6"] = money(farm["profit"])
    if rent or unusual or k1 or farm:
        sheet.update({**misc.sheet_values(unusual), (1, "10"): money(lines["8"])})
        if "8z" in unusual:
            sheet[1, "w7"] = "Form 8814"
    if rent or k1:
        sheet[1, "5"] = money(schedule_e)
    if rent and cropshare.ENTRY in q:
        attached.update({"4835": cropshare.form_4835(q, rent, 2025), "1040se": cropshare.schedule_e(q, rent, 2025)})
    elif rent:
        sheets = rental.print_values(q, rent)
        if "4562" in sheets and "4562" in attached:
            sheets["4562"] = [attached["4562"], *sheets["4562"]]  # one for each activity
        attached.update(sheets)
    if k1:
        attached["1040se"] = {**passthrough.schedule_e(q, k1, rent["net"] if rent else Decimal(0)), **attached.get("1040se", {})}
        basis_forms = passthrough.form_7203(q, k1)
        if basis_forms:
            attached["7203"] = basis_forms
    accounts = [savings.hsa_values(q, owner, done) for owner, done in savings.hsas(q)]
    if accounts:
        attached["8889"] = accounts if len(accounts) > 1 else accounts[0]
    if home:
        attached["5695"] = energy.print_values(q, home, better, green)
    printed_credits = {line: schedule3[line] for line in ("1", "5a", "5b", "6c") if line in schedule3}
    if adopted:
        attached["8839"] = adopting.print_values(q, adopted)
        if "6c" in printed_credits:
            printed_credits["7"] = printed_credits["6c"]
    if care and care["credit"] or studies or saved or paid or printed_credits:
        name, ssn = schedules.header(q)
        attached["1040s3"] = {(1, "w1"): name, (1, "w2"): ssn}
    if care and care["credit"] or studies or saved or printed_credits:
        attached["1040s3"][1, "8"] = money(lines["20"])
        attached["1040s3"].update({(1, line): amount for line, amount in printed_credits.items()})
    if paid:
        attached["1040s3"].update({(1, line): v for line, v in paid.items()})
        attached["1040s3"][1, "15"] = money(sum(map(Decimal, paid.values())))
    if care:
        if care["credit"]:
            attached["1040s3"][1, "2"] = schedule3["2"]
        attached["2441"] = extras.care_values(q, care)
    if studies:
        attached["1040s3"][1, "3"] = money(studies["line_candidates"]["schedule3.3"])
        attached["8863"] = extras.education_values(q, studies)
    if saved:
        attached["1040s3"][1, "4"] = schedule3["4"]
        attached["8880"] = savings.saver_values(q, saved)
    if gains:
        attached.update(sales.print_values(q, gains))
    if untaxed:
        attached.setdefault("1040", {}).update(untaxed["boxes"])
    return lines, result["trace"].get("schedule8812"), payers, seniors, itemized, earned, attached


def figure(q):
    """{form: {(page, map key): text}} for Form 1040 and the schedules this return needs."""
    lines, credit, payers, seniors, itemized, earned, attached = _figured(q)
    page = _convert("1040", lines, 2025)
    page.update(_header_values(q))
    page.update(misc.direct_deposit(q, lines))
    page.update(misc.pin_values(q))
    page.update(attached.pop("1040", {}))
    out = {"1040": page, **attached}
    if credit:
        page.update(schedules.dependent_boxes(q, credit["dependents"]))
        if Decimal(credit["lines"]["12"]):  # line 12 says to stop when income leaves no credit
            out["1040s8"] = schedules.schedule_8812(q, credit)
    if election.ENTRY in q:
        page[2, "cb9"] = "X"  # line 16, box 1: Form 8814
    for who, answers in q.get("age_blind", {}).items():
        page.update({(2, box): "X" for box, fact in zip(schedules.AGE_BOXES[who], schedules.AGE_BLIND) if answers[fact]})
    if itemized:
        out["1040sa"] = schedules.schedule_a_values(q, itemized)
        goods = gifts.form_8283(q)
        if goods:
            out["8283"] = goods
    if seniors:
        out["1040s1a"] = {**schedules.schedule_1a_values(q, seniors), **additional.values(q, seniors)}
    listed = eic.schedule_eic(q, earned) if earned and q["confirm"]["claims_earned_income_credit"] else None
    if listed:
        out["1040sei"] = listed
    if payers or "foreign_accounts" in q:
        out["1040sb"] = schedules.schedule_b(q, payers, box_keys("1040sb"))
    return out


def _statements(q):
    """[(title, lines)] of the statement pages that follow the forms."""
    if len(q.get("dependents", [])) <= schedules.ROWS:
        return []
    return [("Form 1040, page 1, Dependents", _statement_lines(schedules.dependent_statement(q, _figured(q)[1]["dependents"])))]


def digest(q):
    content = {"input": q, "lines": compute(q)}
    plain = lambda values: sorted((f"p{page}:{key}", text) for (page, key), text in values.items())
    attached = {form: [plain(sheet) for sheet in values] if type(values) is list else plain(values)
                for form, values in figure(q).items() if form != "1040"}
    if attached:
        content["attached"] = attached
    raw = json.dumps(content, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)
    return sha256(raw.encode("utf-8")).hexdigest()


def approve(q, *, reviewer, date, digest):
    signed(reviewer, date)
    if digest != globals()["digest"](q):
        raise _no("The return has changed since it was reviewed.", "Review the current draft and approve its digest.")
    return {"form": "1040", "tax_year": 2025, "reviewer": reviewer.strip(), "date": date, "digest": digest}


def check(approval, q):
    if type(approval) is not dict or approval.get("form") != "1040" or approval.get("tax_year") != 2025:
        raise _no("This is not an approval of this return.", "Approve this return and pass that approval.")
    signed(approval.get("reviewer"), approval.get("date"))
    if approval.get("digest") != digest(q):
        raise _no("The return has changed since it was approved.", "Review it again and record a new approval.")


def before_mailing(q):
    """What to sign and attach, in words. Form 1040 page 1 asks for Forms W-2, and for Forms 1099-R and W-2G with tax withheld."""
    papers = [*(["the Forms W-2"] if Decimal(str(q["income"].get("wages", "0"))) else []),
              *(["each Form 1099-R or W-2G that shows federal tax withheld"] if Decimal(str(q["payments"].get("form1099_withholding", "0"))) else []),
              *(f"the other parent's signed Form 8332 for {p['first'].strip()} {p['last'].strip()}" for p in q.get("dependents", []) if p.get("form_8332"))]
    sign = "Both filers sign and date it by hand." if "spouse" in q else "Sign and date it by hand."
    unsure = " " + additional.SEVERAL_JOBS_NOTE if "tips_by_employer" in q else ""
    return sign + (" Attach " + "; ".join(papers) + "." if papers else "") + unsure


def _header_values(q):
    """{(page, map key): text} for the name, address, status, digital asset and occupation boxes."""
    out = {(1, STATUS_BOX[q["filing_status"]]): "X", (1, "cb14" if q["digital_assets"] else "cb15"): "X",
           (1, "cb5"): "X"}   # main home in the U.S. for more than half of 2025
    for who, slots in PERSON_BOXES.items():
        for key, name in slots if who in q else ():
            value = str(q[who][name]).strip()
            out[(1, key)] = value.replace("-", "") if name == "ssn" else value
    for key, name in ADDRESS_BOXES:
        if str(q["address"].get(name, "")).strip():
            out[(1, key)] = str(q["address"][name]).strip()
    for who, key in (("taxpayer", "w8"), ("spouse", "w10")):
        if str(q.get(who, {}).get("occupation", "")).strip():
            out[(2, key)] = q[who]["occupation"].strip()
    return {**out, **statuses.header_values(q), **head.header_values(q), **claimed.boxes(q)}


def build_pdf(q, template_dir, *, approval=None):
    """Form 1040 and its schedules: stamped unless ``approval`` matches this exact return."""
    values = figure(q)
    if approval is not None:
        check(approval, q)
    pdf, made = build_return_set("1040", values, template_dir, required=sorted(set(values) - {"1040"}))
    spare = [row["first_page"] - 1 for row in made["forms"] if row["form"] == "8863" and row["instance"] > 1]
    spare += [row["first_page"] + n for row in made["forms"] if row["form"] == "6252" for n in range(3)]  # its instructions
    spare += [row["first_page"] + n for row in made["forms"] if row["form"] == "4835" for n in range(2)]
    if spare:  # another student adds only page 2
        writer = PdfWriter(clone_from=PdfReader(BytesIO(pdf)))
        for number in sorted(spare, reverse=True):
            del writer.pages[number]
        out = BytesIO()
        writer.write(out)
        pdf = out.getvalue()
    statements = _statements(q)
    if statements:
        writer = PdfWriter(clone_from=PdfReader(BytesIO(pdf)))
        name, ssn = schedules.header(q)
        _append_statements(writer, f"{name}   SSN {ssn}", statements, filing=True, heading="2025 Form 1040 statement")
        out = BytesIO()
        writer.write(out)
        pdf = out.getvalue()
    if approval is not None:
        return pdf
    writer = PdfWriter(clone_from=PdfReader(BytesIO(pdf)))
    for page in writer.pages:
        page.merge_page(_stamped_page(page.mediabox.width, page.mediabox.height))
    out = BytesIO()
    writer.write(out)
    return out.getvalue()
