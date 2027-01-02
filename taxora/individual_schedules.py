"""Dependents, Schedule 8812, Schedule B and the age and blindness amounts for the 2025 Form 1040 filing copy.

Sources: f1040--2025.pdf (dependents rows 1-7), f1040s8--2025.pdf and f1040sb--2025.pdf. The credit is
figured by `schedule8812_limits` through `form1040_from_data`; this module checks what was entered and
places it in the printed boxes. Refused rather than guessed: more than ten dependents, a dependent who
is not a U.S. citizen, national or resident or has no Social Security number, a credit that was disallowed before (Form 8862), and a head of household whose
qualifying person is not a listed qualifying child who lived with them.

A child released by the other parent counts for the child tax credit and the credit for other dependents, but not for head of
household, the earned income credit or the child care credit. The signed Form 8332 is attached by hand.
"""
import re
import re
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from .corporate_filing import mail_problems
from .diagnostics import refuse
from .individual_payroll import cents, usd
from .individual_schedule_a import salt_limit
from .pdf_fill import Rows
from .schedule_1a_1040 import schedule_1a
from .social_security_taxable import taxable_benefits
from .text_fit import ssn_problems, too_wide
from .year_rules import RULES

YEAR_END = date(2025, 12, 31)
FACTS = ("lived_with_you", "lived_in_us", "student", "disabled", "qualifying_child",
         "us_citizen_national_or_resident", "ssn_valid_for_work")
DEPENDENT = {"first", "last", "ssn", "relationship", "birth_date", *FACTS}
FORM_8867 = ("not a paid preparer", "prepared by hand")
HOH_TESTS = ("unmarried_on_dec_31", "paid_over_half_of_home_costs")
TEXT_BOXES = (("first", 31), ("last", 35), ("ssn", 39), ("relationship", 43))  # Form 1040 w31-w46
CHECK_BOXES = {"lived_with_you": (16, 17, 18, 19), "lived_in_us": (21, 22, 23, 24),
               "student": (25, 27, 29, 31), "disabled": (26, 28, 30, 32),
               "ctc": (33, 35, 37, 39), "odc": (34, 36, 38, 40)}  # Form 1040 cb16-cb40
ROWS = 4  # dependents Form 1040 has room for; the rest go on a statement
MOST_DEPENDENTS = 10
PAYER_ROWS = {"interest_payers": ("interest", "line 1", 14, 331), "dividend_payers": ("dividends", "line 5", 15, 259)}


def _no(message, fix="Correct the return input."):
    return refuse("Form 1040", "filing copy", message, fix)


AGE_BLIND = ("born_before_1961_01_02", "blind", "ssn_valid_for_work")
AGE_BOXES = {"taxpayer": ("cb5", "cb6"), "spouse": ("cb7", "cb8")}  # Form 1040 line 12d


def check_age_blind(q):
    """{filer: answers} for line 12d, {} when nobody is 65 or over or blind."""
    given = q.get("age_blind", {})
    filers = {who for who in ("taxpayer", "spouse") if who in q}
    if given and (type(given) is not dict or set(given) != filers):
        raise _no("age_blind needs answers for exactly: " + ", ".join(sorted(filers)) + ".")
    for who, answers in given.items():
        if type(answers) is not dict or set(answers) != set(AGE_BLIND) \
                or any(type(value) is not bool for value in answers.values()):
            raise _no(f"age_blind {who}: answer true or false for " + ", ".join(AGE_BLIND) + ".")
    applies = any(a["born_before_1961_01_02"] or a["blind"] for a in given.values())
    if applies != (q["confirm"]["age_65_or_blind"] is True) or bool(given) != applies:
        raise _no("confirm age_65_or_blind must be true exactly when age_blind says a filer is 65 or over or blind.")
    return given


def extra_standard_deduction(q, filers):
    """The amount line 12e gains for each box checked on line 12d."""
    boxes = sum(a[fact] for a in filers.values() for fact in AGE_BLIND[:2])
    return boxes * RULES[2025]["additional_age_blind"][q["filing_status"]]


def figure_1a(q, filers, agi, others):
    """Schedule 1-A, or None when it gives nothing. `others` holds the amounts for Parts II to IV."""
    able = {who: a["born_before_1961_01_02"] and a["ssn_valid_for_work"] for who, a in filers.items()}
    if not any(able.values()) and not others:
        return None
    done = schedule_1a(filing_status=q["filing_status"], line1=f"{agi:.2f}", line36a_eligible=able.get("taxpayer", False),
                       line36b_eligible=able.get("spouse", False), reviewed=True, **others)
    return done if others or Decimal(done["38"]) else None


def schedule_1a_values(q, done):
    """Schedule 1-A print values: Parts I and VI, and Part V for a senior."""
    name, ssn = header(q)
    out = {(1, "w1"): name, (1, "w2"): ssn, (1, "1"): done["1"], (1, "3"): done["3"]}
    out[2, "38"] = done["38"]
    if not done["claimed_parts"]["V_seniors"]:
        return out
    lines = ["31", "32", "33", "35", "37"]
    lines += ["34"] if Decimal(done["33"]) else []  # line 33 of zero skips to line 35
    lines += [line for line in ("36a", "36b") if Decimal(done[line])]
    out.update({(2, line): done[line] for line in lines})
    return out


RETIREMENT = {"ira", "pension", "social_security", "facts"}
RETIREMENT_FACTS = ("no_early_distribution_tax", "taxable_amounts_confirmed", "no_rollover_qcd_or_pso",
                    "no_lump_sum_election", "no_disability_pension_before_retirement_age")


def _whole_amount(value, name):
    if not re.fullmatch(r"\d{1,9}(\.\d{1,2})?", str(value)):
        raise _no(f"{name} must be an amount of zero or more, such as 1234.56.")
    return Decimal(str(value))


SPECIAL = {"rollovers", "charitable_ira_gifts", "public_safety_premiums"}  # entries of individual_rollovers


def retirement_lines(q, income, profit=Decimal(0), adjustments=Decimal(0), tax_exempt=Decimal(0)):
    """Form 1040 lines 4a to 6b as Decimals. A fully taxable distribution has no line 4a or 5a.

    taxable_amounts_confirmed: each taxable amount is right as entered, so Form 8606 and the simplified
    method were either not needed or done by hand. A disability pension before minimum retirement age is
    wages on line 1h (Publication 554, 2025), so it is refused.
    """
    zero = Decimal(0)
    if "retirement" not in q:
        return dict.fromkeys(("4a", "4b", "5a", "5b", "6a", "6b"), zero)
    given = q["retirement"]
    if type(given) is not dict or set(given) - RETIREMENT or "facts" not in given:
        raise _no("retirement takes only: " + ", ".join(sorted(RETIREMENT)) + " (facts is required).")
    facts = given["facts"]
    entered = {"no_early_distribution_tax": "early_withdrawals" in q, "no_rollover_qcd_or_pso": bool(SPECIAL & set(q))}
    expected = {f: not entered.get(f) for f in RETIREMENT_FACTS}
    wrong = [f for f in RETIREMENT_FACTS if type(facts) is not dict or facts.get(f) is not expected[f]]
    if wrong == ["no_early_distribution_tax"] and not expected[wrong[0]]:
        raise _no("retirement no_early_distribution_tax must be false when early_withdrawals is given.")
    if wrong == ["no_rollover_qcd_or_pso"] and not expected[wrong[0]]:
        raise _no("retirement no_rollover_qcd_or_pso must be false when rollovers, charitable_ira_gifts or public_safety_premiums is given.")
    if wrong or set(facts) != set(RETIREMENT_FACTS):
        raise _no("A filing copy needs these retirement facts true: " + ", ".join(wrong or RETIREMENT_FACTS) + ".",
                  "Early withdrawals go in the early_withdrawals entry. Otherwise the return needs a check box or a computation this printer does not produce.")
    out = {}
    for name, line in (("ira", "4"), ("pension", "5")):
        row = given.get(name, {"gross": "0", "taxable": "0"})
        if type(row) is not dict or set(row) != {"gross", "taxable"}:
            raise _no(f"retirement {name} needs gross and taxable.")
        gross, taxable = (_whole_amount(row[key], f"{name} {key}") for key in ("gross", "taxable"))
        if taxable > gross:
            raise _no(f"retirement {name}: taxable can't be more than gross.")
        if not gross or taxable != gross:
            out[line + "a"] = gross
        out[line + "b"] = taxable
    out["6a"] = _whole_amount(given.get("social_security", "0"), "social_security")
    other = profit + income["wages"] + income["interest"] + income["dividends"] + out["4b"] + out["5b"]
    out["6b"] = Decimal(taxable_benefits(f"{out['6a']:.2f}", "mfs_apart" if q["filing_status"] == "mfs" else q["filing_status"], f"{other:.2f}", adjustments=f"{tax_exempt:.2f}",
                                        schedule1_adjustments=f"{adjustments:.2f}"))
    return out


def credit_impossible(q, income, children):
    """Whether the earned income credit is ruled out at any income.

    Without a qualifying child a filer must be under 65, and everyone needs earned income. Wages and a business are the
    only earned income here, because `retirement_lines` refuses a disability pension that counts as wages.
    """
    filers = check_age_blind(q)
    older = bool(filers) and all(a["born_before_1961_01_02"] for a in filers.values())
    return not children and older or not (income["wages"] or "business" in q)


ITEMS = ("medical", "state_income_tax", "sales_tax", "real_estate_tax", "personal_property_tax",
         "mortgage_interest_1098", "mortgage_average_balance", "cash_gifts", "gambling_losses",
         "mortgage_before_december_16_2017", "seller_interest")
SELLER = ("seller_name", "seller_id", "seller_address")
ITEM_FACTS = ("net_of_reimbursements", "mortgage_used_only_for_home", "gifts_to_public_charities_with_records",
              "no_gift_carryover")
NEWER_DEBT, OLDER_DEBT = Decimal(750000), Decimal(1000000)  # debt since and before December 16, 2017; half on a separate return


def mortgage_interest(have, status):
    """(line 8a, line 8b): the home mortgage interest allowed, by Table 1 of IRS Publication 936 (2025).

    Debt from before October 14, 1987 has no limit of its own. It counts here as debt from before December 16, 2017.
    """
    half = 2 if status == "mfs" else 1
    total, old = have["mortgage_average_balance"], have["mortgage_before_december_16_2017"]
    line6, line8 = min(OLDER_DEBT / half, old), NEWER_DEBT / half
    limit = line6 if old == total or line6 >= line8 else min(line8, line6 + total - old)
    reported, seller = have["mortgage_interest_1098"], have["seller_interest"]
    if total <= limit:
        return reported, seller
    share = (limit / total).quantize(Decimal("0.001"), ROUND_HALF_UP)        # line 14
    to_seller = (seller * share).quantize(Decimal(1), ROUND_HALF_UP)
    return ((reported + seller) * share).quantize(Decimal(1), ROUND_HALF_UP) - to_seller, to_seller


def _check_mortgage(given, have, status):
    total = have["mortgage_average_balance"]
    if (have["mortgage_interest_1098"] or have["seller_interest"]) and not total:
        raise _no("mortgage_average_balance is needed with mortgage interest.")
    if have["mortgage_before_december_16_2017"] > total:
        raise _no("mortgage_before_december_16_2017 can't be more than mortgage_average_balance.")
    most = NEWER_DEBT / (2 if status == "mfs" else 1)
    if total > most and "mortgage_before_december_16_2017" not in given:
        raise _no(f"Mortgage debt over ${most:,.0f} limits the interest by when each loan was taken out. Give "
                  "mortgage_before_december_16_2017, the part of the average balance from loans taken out before "
                  "December 16, 2017.", "Enter 0 if every loan is newer.")
    if not have["seller_interest"]:
        if set(SELLER) & set(given):
            raise _no("seller_interest is needed with the seller's name, number and address.")
        return
    if set(SELLER) - set(given):
        raise _no("seller_interest needs " + ", ".join(SELLER) + ".")
    if type(given["seller_id"]) is not str or not re.fullmatch(r"\d{3}-\d{2}-\d{4}|\d{2}-\d{7}", given["seller_id"]):
        raise _no("seller_id must be an SSN like 123-45-6789 or an EIN like 12-3456789.")
    texts = {name: given[name] for name in SELLER}
    if any(type(v) is not str or not v.strip() for v in texts.values()):
        raise _no("seller_interest needs " + ", ".join(SELLER) + ".")
    wrong = mail_problems(None, texts) + too_wide([("seller_name", _payee(given)[0], 240), ("seller_address", _payee(given)[1], 240)], 9)
    if wrong:
        raise _no("; ".join(wrong) + ".")


def _payee(given):
    """The two lines beside line 8b: who received interest that no Form 1098 reports."""
    return f"{given['seller_name'].strip()}, {given['seller_id']}", given["seller_address"].strip()


def figure_a(q, agi, standard):
    """Schedule A lines as Decimals, or None for the standard deduction.

    mortgage_used_only_for_home: every loan bought, built or improved a main or second home.
    """
    if "itemized" not in q:
        return None
    given = q["itemized"]
    if q["confirm"]["itemizes"] is not True:
        raise _no("confirm itemizes must be true exactly when itemized is given.")
    if type(given) is not dict or set(given) - {*ITEMS, *SELLER, "facts"}:
        raise _no("itemized takes only: " + ", ".join((*ITEMS, *SELLER, "facts")) + ".",
                  "Other itemized deductions need forms or statements this printer does not produce.")
    facts = given.get("facts")
    wrong = [f for f in ITEM_FACTS if type(facts) is not dict or facts.get(f) is not True]
    if wrong or set(facts) != set(ITEM_FACTS):
        raise _no("A filing copy needs these itemized facts true: " + ", ".join(wrong or ITEM_FACTS) + ".")
    have = {key: _whole_amount(given.get(key, "0"), key) for key in ITEMS}
    if "state_income_tax" in given and "sales_tax" in given:
        raise _no("Give only one of state_income_tax and sales_tax.")
    _check_mortgage(given, have, q["filing_status"])
    if have["cash_gifts"] > agi * Decimal("0.60"):
        raise _no("Cash gifts over 60% of income leave a carryover, which is not figured here.")
    winnings = _whole_amount((q.get("other_income") or {}).get("gambling_winnings", "0"), "gambling_winnings")
    if have["gambling_losses"] > winnings:
        raise _no("Gambling losses can't be more than the gambling winnings on the return.", "Enter no more than the winnings.")
    from .individual_gifts import figure as donated
    out = {"1": have["medical"], "2": agi, "3": (agi * Decimal("0.075")).quantize(Decimal(1), ROUND_HALF_UP)}
    out["4"] = max(Decimal(0), out["1"] - out["3"])
    out["5a"] = have["state_income_tax"] + have["sales_tax"]
    out["5b"], out["5c"] = have["real_estate_tax"], have["personal_property_tax"]
    out["5d"] = out["5a"] + out["5b"] + out["5c"]
    limit, _ = salt_limit(q["filing_status"], cents(f"{agi:.2f}"))
    out["5e"] = out["7"] = min(out["5d"], Decimal(usd(limit)))
    out["8a"], out["8b"] = mortgage_interest(have, q["filing_status"])
    out["8e"] = out["10"] = out["8a"] + out["8b"]
    out["11"], out["12"] = have["cash_gifts"], donated(q, agi, have["cash_gifts"])
    out["14"], out["16"] = out["11"] + out["12"], have["gambling_losses"]
    out["17"] = out["4"] + out["7"] + out["10"] + out["14"] + out["16"]
    if out["17"] <= standard:
        raise _no("The itemized deductions are not more than the standard deduction.",
                  "Leave out itemized to use the standard deduction.")
    return out


def schedule_a_values(q, lines):
    """Schedule A print values; lines with nothing entered stay blank."""
    name, ssn = header(q)
    out = {(1, "w1"): name, (1, "w2"): ssn}
    shown = set(lines) if lines["1"] else set(lines) - {"1", "2", "3", "4"}
    out.update({(1, line): f"{lines[line]:.2f}" for line in shown if lines[line] or line in ("4", "17")})
    if lines["16"]:
        out[1, "w5"] = "Gambling losses"
    if lines["8b"]:
        out[1, "w4"] = Rows("\n".join(_payee(q["itemized"])))
    if "sales_tax" in q["itemized"]:
        out[1, "cb1"] = "X"
    return out


def _age(value):
    try:
        born = date.fromisoformat(value)
    except (TypeError, ValueError):
        raise _no("A dependent's birth_date must be a date as YYYY-MM-DD.") from None
    if born > YEAR_END or born.year < 1900:
        raise _no("A dependent's birth_date is not possible for a 2025 return.")
    return YEAR_END.year - born.year


def check_dependents(q):
    """The dependents as `form1040_from_data` takes them, [] without any."""
    people = q.get("dependents", [])
    claimed = (q["confirm"] if type(q["confirm"]) is dict else {}).get("has_dependents")
    if type(people) is not list or bool(people) != (claimed is True):
        raise _no("confirm has_dependents must be true exactly when dependents are listed.")
    hoh = q["filing_status"] == "hoh"
    claims = q.get("claims")
    if not people and not hoh:
        if claims is not None:
            raise _no("claims is only for a return with dependents or a head of household.")
        return []
    if len(people) > MOST_DEPENDENTS:
        raise _no("A return here takes up to ten dependents.", "Prepare a return with more by hand.")
    wanted = {"filer_ssns_valid_for_work", "no_form_8862", "form_8867", *(HOH_TESTS if hoh else ())}
    if type(claims) is not dict or set(claims) != wanted:
        raise _no("claims must answer exactly: " + ", ".join(sorted(wanted)) + ".")
    if claims["form_8867"] not in FORM_8867:
        raise _no("claims form_8867 must be 'not a paid preparer' or 'prepared by hand'.",
                  "A paid preparer attaches Form 8867 for these claims; Taxora does not print it here.")
    if claims["no_form_8862"] is not True:
        raise _no("A credit that was disallowed before needs Form 8862, which is not printed.")
    if claims["filer_ssns_valid_for_work"] is not True:
        raise _no("The child tax credit needs a filer whose SSN is valid for work; other cases are not figured here.")
    out, problems = [], []
    for n, person in enumerate(people, 1):
        if type(person) is not dict or set(person) - {"form_8332"} != DEPENDENT:
            raise _no(f"Dependent {n} needs exactly: " + ", ".join(sorted(DEPENDENT)) + "; and form_8332 for a child released by the other parent.")
        if any(type(person[fact]) is not bool for fact in FACTS):
            raise _no(f"Dependent {n}: answer true or false for " + ", ".join(FACTS) + ".")
        text = {key: person[key] for key in ("first", "last", "relationship")}
        problems += [f"dependent {n} {key} is missing" for key, value in text.items()
                     if not isinstance(value, str) or not value.strip()]
        problems += [f"dependent {n} {p}" for p in mail_problems(None, text)]
        problems += too_wide([(f"dependent {n} {key}", value, 106) for key, value in text.items()], 8)
        age = _age(person["birth_date"])
        released = person.get("form_8332", False)
        if type(released) is not bool:
            raise _no(f"Dependent {n}: form_8332 must be true or false.")
        if released and (person["lived_with_you"] or not person["qualifying_child"]):
            raise _no(f"Dependent {n}: form_8332 is only for a qualifying child who lived mainly with the other parent.", "Correct the answers about the child.")
        if person["us_citizen_national_or_resident"] is not True:
            raise _no(f"Dependent {n} is not a U.S. citizen, national or resident; that case is not figured here.")
        if person["lived_in_us"] and not person["lived_with_you"]:
            raise _no(f"Dependent {n}: lived_in_us is the second half of 'lived with you', so both must be true.")
        out.append({"age_at_year_end": age, "qualifying_child": person["qualifying_child"],
                    "us_citizen_national_or_resident": True,
                    "tin": "valid_ssn" if person["ssn_valid_for_work"] else "other_ssn"})
    problems += ssn_problems({who: p.get("ssn") for who, p in
                              [(w, q[w]) for w in ("taxpayer", "spouse") if w in q]
                              + [(f"dependent {n}", p) for n, p in enumerate(people, 1)]})
    if problems:
        raise _no("; ".join(problems) + ".")
    if hoh:
        if any(claims[test] is not True for test in HOH_TESTS):
            raise _no("Head of household needs these true: " + ", ".join(HOH_TESTS) + ".")
    if any(p["qualifying_child"] and not p["lived_with_you"] and not p.get("form_8332") for p in people):
        raise _no("A qualifying child who did not live with the filer needs the other parent's signed Form 8332.",
                  "With the signed form in hand, answer Yes to it (form_8332). Otherwise the child can't be claimed.")
    return out


def dependent_boxes(q, trace):
    """{(1, map key): text} for the dependents rows of Form 1040."""
    out = {}
    if len(q.get("dependents", [])) > ROWS:
        out[1, "cb20"] = "X"  # more than four dependents
    for n, (person, line) in enumerate(list(zip(q.get("dependents", []), trace))[:ROWS]):
        for key, first in TEXT_BOXES:
            out[1, f"w{first + n}"] = person[key].replace("-", "") if key == "ssn" else person[key].strip()
        ticked = {**person, "ctc": line == "line 4", "odc": line == "line 6"}
        out.update({(1, f"cb{boxes[n]}"): "X" for key, boxes in CHECK_BOXES.items() if ticked[key]})
    return out


def dependent_statement(q, trace):
    """[(text, answer)] rows for the dependents Form 1040 has no room for, asking what its dependents section asks."""
    rows = []
    for n, (person, line) in enumerate(list(zip(q.get("dependents", []), trace))[ROWS:], ROWS + 1):
        yes = lambda key: "Yes" if person[key] else "No"
        rows += [(f"Dependent {n}: {person['first'].strip()} {person['last'].strip()}", ""), ("  (3) SSN", person["ssn"]),
                 (f"  (4) Relationship: {person['relationship'].strip()}", ""),
                 ("  (5)(a) Lived with you more than half of 2025", yes("lived_with_you")),
                 ("  (5)(b) And in the U.S.", yes("lived_in_us")), ("  (6) Full-time student", yes("student")),
                 ("  (6) Permanently and totally disabled", yes("disabled")),
                 ("  (7) Child tax credit", "Yes" if line == "line 4" else "No"),
                 ("  (7) Credit for other dependents", "Yes" if line == "line 6" else "No"), ("", "")]
    return rows


def header(q):
    """(name as shown on the return, first filer's SSN) for the attached schedules."""
    names = [f"{q[who]['first'].strip()} {q[who]['last'].strip()}" for who in ("taxpayer", "spouse") if who in q]
    digits = q["taxpayer"]["ssn"].replace("-", "")
    return " & ".join(names), f"{digits[:3]}-{digits[3:5]}-{digits[5:]}"


WITHHELD_FACTS = ("no_additional_medicare_tax_withheld_or_owed", "no_railroad_retirement_tax",
                  "no_social_security_withheld_over_the_yearly_limit")


def payroll_withheld(q, income):
    """W-2 boxes 4 and 6 together, for Schedule 8812 line 21; None when they are needed but not given."""
    wages = income["medicare_wages"]
    if "payroll_taxes_withheld" not in q:
        return None if wages else Decimal(0)
    given = q["payroll_taxes_withheld"]
    if type(given) is not dict or set(given) != {"social_security", "medicare", "facts"}:
        raise _no("payroll_taxes_withheld needs exactly: facts, medicare, social_security.")
    facts = given["facts"]
    wrong = [fact for fact in WITHHELD_FACTS if type(facts) is not dict or facts.get(fact) is not True]
    if wrong or set(facts) != set(WITHHELD_FACTS):
        raise _no("payroll_taxes_withheld needs these facts true: " + ", ".join(wrong or WITHHELD_FACTS) + ".",
                  "Otherwise the Schedule 8812 instructions' worksheet is needed. Prepare it by hand.")
    social, medicare = (_whole_amount(given[name], f"payroll_taxes_withheld {name}") for name in ("social_security", "medicare"))
    if abs(medicare - wages * Decimal("0.0145")) > 1:
        raise _no("payroll_taxes_withheld medicare is not 1.45% of medicare_wages.", "Check boxes 5 and 6 of every W-2.")
    if social > wages * Decimal("0.062") + 1:
        raise _no("payroll_taxes_withheld social_security is more than 6.2% of medicare_wages.", "Check boxes 4 and 5 of every W-2.")
    return social + medicare


NEEDS_BOXES = ("Three or more children and little earned income need W-2 boxes 4 and 6 (Schedule 8812 Part II-B).",
               "Add the payroll_taxes_withheld entry.")


def schedule_8812(q, result):
    """Schedule 8812 print values from the figured credit."""
    lines, skipped = result["lines"], set(result["skipped_lines"])
    name, ssn = header(q)
    out = {(1, "w1"): name, (1, "w2"): ssn, (1, "cb2"): "X"}  # line 12: line 8 is more than line 11
    out.update({(1, line): str(lines[line]) for line in ("1", "3", "4", "5", "6", "7", "8", "9", "10", "11",
                                                       "12", "13", "14")})
    out[2, "16a"] = lines["16a"]
    if not Decimal(lines["16a"]):
        return out
    out[2, "w1"], out[2, "16b"] = str(lines["4"]), lines["16b"]
    if "17" in skipped:
        return out
    out.update({(2, line): lines[line] for line in ("17", "18a", "20", "27")})
    if "19" in skipped:
        out[2, "cb1"] = "X"
    else:
        out[2, "cb2"], out[2, "19"] = "X", lines["19"]
    if result["part_ii_b_used"]:
        out.update({(2, str(line)): lines[str(line)] for line in range(21, 27)})
    out[2, "cb4" if Decimal(lines["16b"]) >= 5100 else "cb3"] = "X"
    return out


ACCOUNT_FACTS = ("no_foreign_trust_distribution_or_transfer", "under_the_form_8938_limits", "all_foreign_income_is_entered")
COUNTRY_BOXES = (("w61", 252), ("w62", 396))  # Schedule B line 7b and the line under it, with their widths


def account_values(q):
    """Schedule B Part III when there was a foreign account, {} without the entry.

    Line 7a asks whether FinCEN Form 114 is required; line 7b then names the countries. Form 8938 is not printed.
    """
    if "foreign_accounts" not in q:
        return {}
    given = q["foreign_accounts"]
    if q["confirm"]["foreign_accounts"] is not True:
        raise _no("confirm foreign_accounts must be true exactly when the foreign_accounts entry is given.")
    if type(given) is not dict or set(given) - {"countries"} != {"fbar_required", "facts"}:
        raise _no("foreign_accounts needs exactly: facts, fbar_required; and countries when fbar_required is true.")
    facts = given["facts"]
    wrong = [fact for fact in ACCOUNT_FACTS if type(facts) is not dict or facts.get(fact) is not True]
    if wrong or set(facts) != set(ACCOUNT_FACTS):
        raise _no("foreign_accounts needs these facts true: " + ", ".join(wrong or ACCOUNT_FACTS) + ".",
                  "A foreign trust can need Form 3520, and larger accounts Form 8938, which are not printed.")
    required, text = given["fbar_required"], given.get("countries", "")
    if type(required) is not bool:
        raise _no("foreign_accounts fbar_required must be true or false.")
    if type(text) is not str or bool(text.strip()) != required:
        raise _no("foreign_accounts countries must name each country exactly when fbar_required is true.")
    out = {(1, "cb1"): "X", (1, "cb3" if required else "cb4"): "X", (1, "cb6"): "X"}
    left = [f"{name.strip()}," for name in text.split(",") if name.strip()]
    problems = mail_problems(None, {f"country {n}": name for n, name in enumerate(left, 1)})
    if problems:
        raise _no("foreign_accounts: " + "; ".join(problems) + ".")
    if left:
        left[-1] = left[-1][:-1]
    for box, size in COUNTRY_BOXES:
        line = []
        while left and not too_wide([("countries", " ".join([*line, left[0]]), size)], 9):
            line.append(left.pop(0))
        if line:
            out[1, box] = " ".join(line)
    if left:
        raise _no("foreign_accounts countries don't fit on Schedule B line 7b, and a statement is not printed.")
    return out


def check_payers(q, income, limit):
    """{entry: [(name, Decimal)]} for Schedule B, {} when the return doesn't need Parts I and II."""
    given = {key: q[key] for key in PAYER_ROWS if key in q}
    for entry, (amount, _, _, _) in PAYER_ROWS.items():
        if income[amount] > limit and entry not in given:
            raise _no(f"Taxable {amount} over $1,500 needs Schedule B: list {entry}.")
    if not given:
        if "foreign_trust" in q:
            raise _no("foreign_trust is only for a return with Schedule B.")
        return {}
    if q.get("foreign_trust") is not False:
        raise _no("Schedule B line 8 needs foreign_trust answered false.",
                  "A return with a foreign trust can need Form 3520, which is not printed.")
    out = {}
    for entry, (amount, line, rows, box) in PAYER_ROWS.items():
        listed = given.get(entry, [])
        if type(listed) is not list or len(listed) > rows:
            raise _no(f"Schedule B {line} holds {rows} payers in {entry}.")
        out[entry] = []
        for row in listed:
            if type(row) is not dict or set(row) != {"name", "amount"} or not isinstance(row["name"], str) \
                    or not row["name"].strip() or not re.fullmatch(r"\d{1,9}(\.\d{1,2})?", str(row["amount"])):
                raise _no(f"Each of {entry} needs a name and an amount of zero or more.")
            problems = mail_problems(row["name"], {}) + too_wide([("name", row["name"], box)], 8)
            if problems:
                raise _no(f"{entry}: " + "; ".join(problems) + ".")
            out[entry].append((row["name"].strip(), Decimal(str(row["amount"]))))
        if sum((value for _, value in out[entry]), Decimal(0)) != income[amount]:
            raise _no(f"{entry} do not add up to the {amount} on the return.")
    return out


def schedule_b(q, payers, keys):
    """Schedule B print values. ``keys`` maps (page, box number) to the field map's key."""
    from .schedule_b import schedule_b as figure

    accounts = account_values(q)
    if not payers:
        name, ssn = header(q)
        return {(1, "w1"): name, (1, "w2"): ssn, **accounts}
    interest, dividends = ([(payer, f"{amount:.2f}") for payer, amount in payers[entry]]
                           for entry in ("interest_payers", "dividend_payers"))
    done = figure(interest=interest, excludable="0", dividends=dividends,
                  part3={"7a": False, "8": False})
    name, ssn = header(q)
    out = {(1, "w1"): name, (1, "w2"): ssn, (1, "2"): done["line2"], (1, "4"): done["line4"],
           (1, "6"): done["line6"]}
    for entry, first in (("interest_payers", 3), ("dividend_payers", 34)):
        for n, (payer, amount) in enumerate(payers[entry]):
            out[1, keys[1, first + 2 * n]] = payer
            out[1, keys[1, first + 2 * n + 1]] = f"{amount:.2f}"
    if accounts:
        out.update(accounts)
    elif done["part3_required"]:
        out[1, "cb2"] = out[1, "cb6"] = "X"  # lines 7a and 8: No
    return out
