"""Tax year 2026 entry screens: a Form 1040 wage/interest screen and one screen per 2026 calculator.

Kept apart from taxora.form_screens (the 2025 print-value screens). Each screen is a list of typed fields, a
``calculate`` function that hands them to the 2026 engine unchanged, and, where a visually checked 2026 map exists,
a review PDF. Nothing is computed here and nothing is defaulted from 2025: a blank money field is zero only for
optional amounts, and every screen needs the "reviewed" box (X). Results are a review copy, not for filing.

Entries are saved in the open client file as its 2026 draft (``Workspace.save_entries_2026``), apart from the 2025
return. Opened without a client (``entry-2026``), nothing is kept. The saved "1040names" screen fills the header of the
printed Form 1040 set.

Window: ``python -m taxora entry-2026`` (design-system/taxora: compact, keyboard-first, labelled fields).
Keys: Tab / Enter move between fields, Ctrl+Return calculates, Ctrl+S saves the entries, Ctrl+P makes the review PDF.
"""
import json
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path

from taxora import print_2026
from taxora.return_entry_screen import EntryField, EntrySection
from .diagnostics import refuse

YEAR = 2026
STATUSES = ("single", "mfj", "mfs", "hoh", "qss")
YES_NO = ("yes", "no")


@dataclass(frozen=True)
class Screen:
    key: str
    title: str
    fields: tuple          # (name, caption, kind, choices)
    run: object            # values dict -> result dict
    print_form: str = ""   # 2026 map for the review PDF, "" when there is none
    note: str = ""         # shown instead of the print button


def _money(name, caption):
    return (name, caption, "money", ())


def _choice(name, caption, choices):
    return (name, caption, "choice", tuple(choices))


def _text(name, caption):
    return (name, caption, "text", ())


REVIEWED = _choice("reviewed", "I have reviewed these entries (X)", ("X",))


def _clean(screen, values):
    """Blank money becomes "0"; amounts are checked here so a typo is named by its field."""
    unknown = set(values) - {f[0] for f in screen.fields}
    if unknown:
        raise refuse('Screens 2026', 'n/a', f"{screen.title}: unknown field(s) {sorted(unknown)}.", f"{screen.title}: unknown field(s) {sorted(unknown)}.")
    out = {}
    for name, caption, kind, choices in screen.fields:
        text = str(values.get(name) or "").strip()
        if kind == "money":
            try:
                number = Decimal(text or "0")
            except InvalidOperation:
                raise refuse('Screens 2026', 'n/a', f"{caption}: {text!r} is not an amount.", f"{caption}: {text!r} is not an amount.") from None
            if not number.is_finite() or number.as_tuple().exponent < -2:
                raise refuse('Screens 2026', 'n/a', f"{caption}: {text!r} is not an amount with at most two decimals.", f"{caption}: {text!r} is not an amount with at most two decimals.")
            out[name] = text or "0"
        elif kind == "choice":
            if text not in choices:
                raise refuse('Screens 2026', 'n/a', f"{caption}: choose one of {', '.join(choices)}.", f"{caption}: choose one of {', '.join(choices)}.")
            out[name] = text
        else:
            out[name] = text
    return out


def _f1040(v):
    from taxora.form1040_from_data import form1040_from_data
    lines = {k: v["l" + k] for k in ("1z", "2b", "3a", "3b", "4b", "5b", "6b", "12e", "13b", "25d", "26", "30")}
    hsa = []
    if v["hsa_coverage"] != "none":
        hsa = [{"months": [v["hsa_coverage"]] * 12, "line2": v["hsa_line2"], "line9_employer": v["hsa_line9"]}]
    return form1040_from_data(filing_status=v["filing_status"], lines=lines, itemized=False, hsa=hsa, tax_year=YEAR)


_PERSON = ("first", "last", "ssn", "relationship")


def _names(v):
    """Taxpayer, spouse, address and dependents for the Form 1040 header. Only what was typed is passed on."""
    from taxora.form1040_print_2026 import TAXPAYER_BOX, taxpayer_header
    title = SCREENS["1040names"].title
    captions = {f[0]: f[1] for f in SCREENS["1040names"].fields}
    for name in ("first", "last", "ssn"):
        if not v[name]:
            raise refuse(title, captions[name], f"{captions[name]} is blank.", f"Enter {captions[name].lower()}.")
    taxpayer = {k: v[k] for k in TAXPAYER_BOX if v[k]}
    people = []
    for n in range(1, 5):
        person = {k: v[f"d{n}_{k}"] for k in _PERSON if v[f"d{n}_{k}"]}
        if person and set(person) != set(_PERSON):
            missing = [captions[f"d{n}_{k}"] for k in _PERSON if k not in person]
            raise refuse(title, missing[0], f"Dependent {n} is not complete: {', '.join(missing)}.",
                         f"Complete dependent {n}, or clear the whole row.")
        if person:
            people.append(person)
    taxpayer.update(digital_assets=v["digital_assets"] == "yes", dependents=people)
    taxpayer_header(taxpayer, True)          # checks the number formats
    return {"tax_year": YEAR, "taxpayer": taxpayer}


def taxpayer_from(entries):
    """The Form 1040 header from the saved "1040names" screen, or None when nothing is saved there."""
    return calculate("1040names", entries)["taxpayer"] if entries else None


def entered(key, entries):
    """{box: text} of the boxes that hold something, without the "key:" prefix; an unknown screen or box is refused."""
    if key not in SCREENS:
        raise refuse("Screens 2026", str(key), f"There is no 2026 screen {key!r}.", "Choose a screen from the 2026 list.")
    known = {f[0] for f in SCREENS[key].fields}
    plain = {str(n).split(":", 1)[-1]: v for n, v in entries.items()}
    for name, text in plain.items():
        if name not in known or not isinstance(text, str):
            raise refuse(SCREENS[key].title, name, f"{name!r} is not a text entry of this screen.",
                         "Reload the 2026 screen and type the value again.")
    return {n: v.strip() for n, v in plain.items() if v.strip()}


MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December")


def _f8889(v):
    from taxora.form8889 import form8889_2026
    return form8889_2026(months=[v[f"m{n}"] for n in range(1, 13)], age_55_or_older=v["age_55"] == "yes",
                         married=v["married"] == "yes", dependent=v["dependent"] == "yes",
                         spouse_separate_hsa_family=v["split"] == "yes",
                         line6_share=v["share"] if v["split"] == "yes" and Decimal(v["share"]) else None,
                         line2=v["l2"], line4_archer_msa=v["l4"], line9_employer=v["l9"], line10_qhsa_funding=v["l10"],
                         line14a=v["l14a"], line14b=v["l14b"], line15=v["l15"], excepted_distributions=v["excepted"],
                         line18_last_month_rule=v["l18"], line19_qhsa_funding=v["l19"])


def _f8606(v):
    from taxora.form8606_part3_roth import traditional_ira
    return traditional_ira(nondeductible_contributions=v["l1"], prior_basis=v["l2"], late_contributions=v["l4"],
                           year_end_value=v["l6"], distributions=v["l7"], converted=v["l8"],
                           qualified_disaster_15b=v["l15b"], repayments_treated_as_rollovers=v["rep"], reviewed=True)


def _f8606r(v):
    from taxora.form8606_part3_roth import roth_distributions
    return dict(roth_distributions(line19=v["l19"], homebuyer_expenses=v["l20"],
                                   prior_homebuyer_distributions=v["prior"], roth_contribution_basis=v["l22"],
                                   conversion_basis=v["l24"], qualified_disaster_25b=v["l25b"],
                                   repayments_treated_as_rollovers=v["rep"], reviewed=True, tax_year=YEAR),
                tax_year=YEAR)


def _f5695(v):
    from taxora.form5695_residential_energy import carryforward_2026
    return carryforward_2026(carryforward_from_2025=v["l1"], limit_line2=v["l2"], reviewed=True)


def _f8880(v):
    from taxora.form8880_savers_credit import savers_credit
    persons = {"a": {"iras": v["a1"], "deferrals": v["a2"], "eligible": v["a_eligible"] == "yes"}}
    line4 = {"a": v["a4"]}
    if v["filing_status"] == "mfj":
        persons["b"] = {"iras": v["b1"], "deferrals": v["b2"], "eligible": v["b_eligible"] == "yes"}
        line4["b"] = v["b4"]
    r = savers_credit(filing_status=v["filing_status"], persons=persons, line4=line4, line8_agi=v["l8"],
                      form1040_line18=v["l18"], schedule3_credits=v["s3"], reviewed=True, tax_year=YEAR)
    r = dict(r, tax_year=YEAR)
    r["line8"], r["line12"] = Decimal(v["l8"]), r["credit"]
    r.pop("line6", None)
    return r


def _f6252(v):
    from taxora.form6252 import form6252
    return form6252(kind=v["kind"], year_of_sale=v["year_of_sale"] == "yes", line5=v["l5"], line6=v["l6"],
                    line8=v["l8"], line9=v["l9"], line11=v["l11"], line12=v["l12"], line15=v["l15"],
                    line21=v["l21"], line23=v["l23"], line25=v["l25"], tax_year=YEAR)


def _f4684a(v):
    from taxora.form4684_section_a import event, summary
    one = event(properties=[{"basis": v["basis"], "reimbursement": v["reimbursement"], "fmv_before": v["before"],
                             "fmv_after": v["after"]}], federally_declared=v["declared"] == "yes",
                qualified_disaster=v["qualified"] == "yes")
    total = summary([one], agi=v["agi"], reviewed=True, tax_year=YEAR)
    column = {f"{k[4:]}A": x for k, x in one["cols"][0].items()}
    lines = dict(column, **{k: one["line" + k] for k in ("10", "11", "12")},
                 **{k[4:]: x for k, x in total.items() if k.startswith("line")})
    return {"tax_year": YEAR, "lines": lines, "net_gain_to_schedule_d": total.get("net_gain", Decimal("0.00"))}


def _f4684b(v):
    from taxora.form4684_section_b import casualty, part2
    one = casualty([{"reviewed": True, "held": v["held"], "kind": v["use"], "basis": v["basis"],
                     "reimbursement": v["reimbursement"], "fmv_before": v["before"], "fmv_after": v["after"],
                     "totally_destroyed": v["destroyed"] == "yes"}])
    r = part2([one], line33=v["l33"], tax_year=YEAR)
    column = {f"{k}A": x for k, x in one["properties"][0].items()}
    lines = dict(column, **{"28": one["line28"]}, **{k: x for k, x in r["lines"].items() if "_" not in k and k != "30c"})
    lines.update({"30A": r["lines"]["30b_i"], "30B": r["lines"]["30b_ii"], "30C": r["lines"]["30c"],
                  "35A": r["lines"]["35b_i"], "35B": r["lines"]["35b_ii"]})
    return dict(r, lines=lines)


def _f8824(v):
    from taxora.form8824_part3 import part3
    return part3(fmv_other_given=v["l12"], basis_other_given=v["l13"], cash_received=v["cash_in"],
                 fmv_other_received=v["other_in"], liabilities_assumed_by_other=v["debt_out"],
                 liabilities_assumed_by_you=v["debt_in"], cash_paid=v["cash_out"], exchange_expenses=v["expenses"],
                 basis_like_kind_given=v["basis"], fmv_like_kind_received=v["l16"],
                 section_1245_recapture=v["recapture"], line22_character=v["character"], reviewed=True,
                 tax_year=YEAR)


def _f4137(v):
    from taxora.form4137_unreported_tips import unreported_tips
    r = unreported_tips([{"received": v["received"], "reported": v["reported"]}], tips_under_20=v["l5"],
                        social_security_wages=v["l8"], reviewed=True, tax_year=YEAR)
    return dict(r, tax_year=YEAR)


def _f8919(v):
    from taxora.form8919_uncollected import uncollected_tax
    firm = {"reason_code": v["code"], "wages": v["wages"], "determination_date": v["date"],
            "form_1099_received": v["f1099"] == "yes"}
    r = uncollected_tax([firm], other_ss_wages=v["l8"], form4137_line10=v["f4137"], reviewed=True, tax_year=YEAR)
    return dict(r, tax_year=YEAR)


def _f8959(v):
    from taxora.form8959 import FIELDS, form8959
    return dict(form8959(v["filing_status"], tax_year=YEAR, **{k: v[k] for k in FIELDS}), tax_year=YEAR)


def _f4952(v):
    from taxora.form4952 import investment_interest
    keys = ("1", "2", "4a", "4b", "4d", "net_capital_gain", "4g", "5")
    r = investment_interest(entries={k: v["l" + k] for k in keys}, reviewed=True, tax_year=YEAR)
    return {"tax_year": YEAR, "lines": {k: x for k, x in r.items() if k[0].isdigit()}}


def _f8396(v):
    from taxora.form8396_mortgage_interest_credit import mortgage_interest_credit
    return dict(mortgage_interest_credit(interest_paid=v["l1"], credit_rate_percent=v["rate"],
                                         credit_limit_line8=v["l8"], carry_2023=v["c2023"],
                                         carry_2024=v["c2024"], carry_2025=v["c2025"], reviewed=True,
                                         tax_year=YEAR), tax_year=YEAR)


def _f8859(v):
    from taxora.form8859_dc_homebuyer import dc_homebuyer_credit
    return dict(dc_homebuyer_credit(carryforward_from_2025=v["l1"], tax_before_credits=v["tax"],
                                    other_credits_total=v["other"], reviewed=True, tax_year=YEAR), tax_year=YEAR)


def _f1065(v):
    from taxora import business_2026 as b
    return b.form1065_page1({k: v["l" + k] for k in b.F1065}, reviewed=True)


def _f1120s(v):
    from taxora import business_2026 as b
    return b.form1120s_page1({k: v["l" + k] for k in b.F1120S}, reviewed=True)


def _f1120h(v):
    from taxora import business_2026 as b
    return b.form1120h({k: v["l" + k] for k in b.F1120H}, timeshare=v["timeshare"] == "yes",
                       qualifies=v["qualifies"] == "yes", reviewed=True)



def _flat_lines(result):
    """Lines mapping for a form result whose keys are lineN / lineNx."""
    return {k[4:]: v for k, v in result.items() if k.startswith("line") and not isinstance(v, (list, tuple, dict))}


def _csv_amounts(text):
    return [part.strip() for part in str(text or "").split(",") if part.strip()]


def _f2441(v):
    from taxora.form2441_dependent_care import credit
    mfj = v["filing_status"] == "mfj"
    r = credit(expenses_by_person=[v["expenses"]], earned_income=v["earned"],
               spouse_earned_income=v["spouse_earned"] if mfj else "0", married_filing_jointly=mfj,
               agi=v["agi"], qualifying_persons=int(v["persons"]), tax_liability_limit=v["tax_limit"],
               worksheet_a_9b=v["l9b"], reviewed=True, tax_year=YEAR)
    return dict(r, tax_year=YEAR, lines=_flat_lines(r))


def _f2441b(v):
    from taxora.form2441_dependent_care import benefits
    mfj = v["filing_status"] == "mfj"
    r = benefits(received=v["received"], carryover_used=v["carryover_used"], forfeited_or_carried=v["forfeited"],
                 qualified_expenses=v["qualified"], earned_income=v["earned"],
                 spouse_earned_income=v["spouse_earned"] if mfj else "0", plan_maximum=v["plan_max"],
                 sole_prop_partnership_amount=v["sole_prop"], qualifying_persons=int(v["persons"]),
                 married_filing_jointly=mfj, reviewed=True, tax_year=YEAR)
    lines = {"12": v["received"], "13": v["carryover_used"], "14": v["forfeited"], "16": v["qualified"],
             "18": v["earned"], "19": v["spouse_earned"] if mfj else v["earned"], "22": v["sole_prop"]}
    lines.update(_flat_lines(r))
    return dict(r, tax_year=YEAR, lines=lines)


def _f461(v):
    from taxora.form461_2026 import excess_business_loss_2026
    r = excess_business_loss_2026(filing_status=v["filing_status"],
                                  lines={k: v["l" + k] for k in ("2", "3", "4", "5", "6", "8", "10", "11")},
                                  reviewed=True)
    return dict(r, lines={k: val for k, val in r["lines"].items()})


def _f4835(v):
    from taxora.farm_rental_4835 import INCOME_LINES, EXPENSE_LINES, farm_rental_4835
    income = {"1": v["i1"], "2b": v["i2b"], "3b": v["i3b"], "4c": v["i4c"], "5b": v["i5b"], "5d": v["i5d"], "6": v["i6"]}
    expenses = {k: v["e" + k] for k in EXPENSE_LINES}
    r = farm_rental_4835(income=income, expenses=expenses, tax_year=YEAR)
    lines = dict(income, **expenses, **{k: r["line" + k] for k in ("7", "31", "32")})
    return dict(r, lines=lines)


def _f4970(v):
    from taxora.form4970 import calculate
    years = ("2021", "2022", "2023", "2024", "2025")
    income = {y: v["t" + y] for y in years}
    ranked = sorted(years, key=lambda y: (__import__("decimal").Decimal(income[y]), y))
    middle = ranked[1:4]
    rec = {y: {"tax_with_distribution": v["w" + y], "tax_without_distribution": v["wo" + y],
               "credit_adjustment": v["c" + y], "amt_adjustment": v["a" + y], "reviewed": True} for y in middle}
    r = calculate(distribution=v["distribution"], pre_age21_exclusion=v["pre_age21"], trust_tax=v["trust_tax"],
                  tax_exempt_interest=v["tax_exempt"], throwback_distributions=_csv_amounts(v["throwback"]),
                  taxable_income_by_year=income, reviewed_tax_by_year=rec, reviewed=True, tax_year=YEAR)
    lines = {k: val for k, val in r["lines"].items() if not isinstance(val, (list, dict))}
    lines["13"] = " ".join(income[y] for y in years)
    return dict(r, lines=lines)


def _f5329(v):
    from taxora.form5329 import part1, part3, part10, part11, schedule2_lines_2026
    r = {}
    r.update(part1({"1": v["p1_1"], "2": v["p1_2"]}))
    r.update(part3({"9": v["p3_9"], "10": v["p3_10"], "11": v["p3_11"], "12": v["p3_12"],
                    "15": v["p3_15"], "ira_value": v["p3_ira_value"]}))
    r.update(part10({"56": v["p10_56"], "57": v["p10_57"], "59": v["p10_59"],
                     "trump_account_value": v["p10_value"]}))
    r.update(part11({"62": v["p11_62"]}))
    lines = {k: val for k, val in r.items()}
    for key, val in (("1", v["p1_1"]), ("2", v["p1_2"]), ("57", v["p10_57"]), ("59", v["p10_59"]), ("62", v["p11_62"])):
        if val not in ("", "0", "0.00"):
            lines[key] = val
    return {"tax_year": YEAR, "lines": lines, "schedule2": schedule2_lines_2026(r)}


def _f8582(v):
    from taxora.form8582 import form8582
    r = form8582(filing_status=v["filing_status"], magi=v["magi"], rental_income=v["rental_income"],
                 rental_loss=v["rental_loss"], rental_prior=v["rental_prior"], other_income=v["other_income"],
                 other_loss=v["other_loss"], other_prior=v["other_prior"],
                 lived_with_spouse=v["lived_with_spouse"] == "yes", prior_crd=v["prior_crd"], tax_year=YEAR)
    lines = {k[4:]: val for k, val in r.items() if k.startswith("line")}
    return dict(r, lines=lines)


def _f8801(v):
    from taxora.form8801_prior_year_minimum_tax import credit
    r = credit(status_2024=v["status_2024"], line1=v["l1"], line2=v["l2"], line3=v["l3"], line12=v["l12"],
               line14=v["l14"], line16=v["l16"], line19=v["l19"], line20=v["l20"], line22=v["l22"],
               line23=v["l23"], reviewed=True, tax_year=YEAR)
    return dict(r, lines=_flat_lines(r))


def _f8829(v):
    from taxora.form8829_home_office import home_office
    r = home_office(area_business=v["area_business"], area_total=v["area_total"], line8=v["l8"],
                    home_basis=v["home_basis"], land_value=v["land_value"], reviewed=True, tax_year=YEAR)
    return dict(r, lines=_flat_lines(r))


def _f8839(v):
    from taxora.form8839_adoption import adoption_credit
    child = {"expenses": v["expenses"], "prior": v["prior"], "special_needs": v["special_needs"] == "yes",
             "foreign": v["foreign"] == "yes", "status": v["status"]}
    if v["final_2026"] == "yes":
        child["final_2026"] = True
    r = adoption_credit([child], magi=v["magi"], prior_carryforward=v["prior_carryforward"],
                        line18_1040=v["line18_1040"], credit_limit_deductions=v["limit_deductions"],
                        reviewed=True, tax_year=YEAR)
    lines = _flat_lines(r)
    lines.update({k[4:]: val for k, val in r["children"][0].items()})
    if "18" in lines:
        lines["18a"] = lines.pop("18")
    lines["18b"] = r[f"carryforward_to_{YEAR + 1}"]
    return dict(r, lines=lines)


def _f8839b(v):
    from taxora.form8839_adoption import employer_benefits
    child = {"employer_benefits": v["benefits"], "prior": v["prior"],
             "special_needs": v["special_needs"] == "yes", "foreign": v["foreign"] == "yes", "status": v["status"]}
    if v["final_2026"] == "yes":
        child["final_2026"] = True
    r = employer_benefits([child], magi=v["magi"], employer_plan=v["employer_plan"] == "yes",
                          reviewed=True, tax_year=YEAR)
    lines = {"23": r["line23"], "26": r["line26"], "27": r["line27"], "30": r["line30"], "31": r["line31"]}
    lines.update({k[4:]: val for k, val in r["children"][0].items()})
    return dict(r, lines=lines)


def _f8941(v):
    from taxora.form8941_small_employer_health import credit
    r = credit(shop_yes=v["shop_yes"] == "yes", prior_credit_year=v["prior_credit_year"] == "yes",
               employees=int(v["employees"]), total_hours=v["hours"], total_wages=v["wages"],
               premiums_paid=v["premiums_paid"], premiums_average=v["premiums_average"],
               tax_exempt=v["tax_exempt"] == "yes", state_subsidies=v["state_subsidies"],
               other_entity_credit=v["other_credit"], payroll_taxes=v["payroll_taxes"] or None,
               allocation=v["allocation"] == "yes", reviewed=True, tax_year=YEAR)
    return dict(r, lines=_flat_lines(r))


def _f1040sb(v):
    from taxora.schedule_b import schedule_b
    interest = [("Bank", v["interest"])] if v["interest"] not in ("", "0", "0.00") else []
    dividends = [("Fund", v["dividends"])] if v["dividends"] not in ("", "0", "0.00") else []
    part3 = {"7a": v["p7a"] == "yes", "8": v["p8"] == "yes"}
    if part3["7a"]:
        part3["7b"] = v["p7b"] == "yes"
    r = schedule_b(interest=interest, excludable=v["excludable"], dividends=dividends, part3=part3, year=YEAR)
    lines = {k[4:]: val for k, val in r.items() if k.startswith("line")}
    return dict(r, lines=lines)


def _f1040sc(v):
    from taxora.schedule_c import EXPENSE_LINES_BY_YEAR, schedule_c
    expense_lines = EXPENSE_LINES_BY_YEAR[YEAR]
    expenses = {k: v["e" + k] for k in expense_lines}
    r = schedule_c(gross_receipts=v["gross_receipts"], returns=v["returns"], other_income=v["other_income"],
                   cogs=v["cogs"], expenses=expenses, line27a=v["l27a"], other_expenses=[], home_office=v["home_office"],
                   vehicle=None, form8829=v["home_office"] not in ("", "0", "0.00", "0.0"),
                   tax_year=YEAR)
    lines = {"1": v["gross_receipts"], "2": v["returns"], "6": v["other_income"], "30": v["home_office"]}
    lines.update(expenses)
    lines.update({k[4:]: val for k, val in r.items() if k.startswith("line")})
    return dict(r, lines=lines)


def _f1040se(v):
    from taxora.schedule_e import EXPENSE_LINES_BY_YEAR, schedule_e_part1
    expense_lines = EXPENSE_LINES_BY_YEAR[YEAR]
    expenses = {k: v["e" + k] for k in expense_lines + ("19",)}
    p = {"name": "Rental", "rents": v["rents"], "royalties": v["royalties"], "expenses": expenses,
         "prior_unallowed": v["prior_unallowed"], "line22": v["l22"]}
    r = schedule_e_part1([p], tax_year=YEAR)
    lines = {"3": v["rents"], "4": v["royalties"]}
    lines.update(expenses)
    lines.update({k[4:]: val for k, val in r["properties"][0].items() if k.startswith("line")})
    lines.update({k[4:]: val for k, val in r.items() if k.startswith("line")})
    return dict(r, lines=lines)


def _f1040sf(v):
    from taxora.schedule_f import INCOME_LINES, EXPENSE_LINES_BY_YEAR, compute_cash_method
    income = {k: v["i" + k] for k in INCOME_LINES}
    expenses = {k: v["e" + k] for k in EXPENSE_LINES_BY_YEAR[YEAR]}
    r = compute_cash_method(income=income, expenses=expenses, tax_year=YEAR)
    lines = dict(income, **expenses)
    lines.update({k: val for k, val in r["lines"].items()})
    return dict(r, lines=lines)


def _f4972(v):
    from taxora.form4972 import figure
    r = figure(entire_balance=v["entire_balance"] == "yes", rolled_over=v["rolled_over"] == "yes",
               born_before_1936_qualifies=v["born_before_1936"] == "yes", used_before=v["used_before"] == "yes",
               reviewed=True, use_10_year=v["use_10_year"] == "yes", capital_gain=v["capital_gain"],
               ordinary=v["ordinary"], death_benefit_exclusion=v["exclusion"], annuity_value=v["annuity"],
               estate_tax=v["estate_tax"], tax_year=YEAR)
    return dict(r, lines={k: val for k, val in r["lines"].items() if not isinstance(val, (list, dict))})


def _f6781(v):
    from taxora.form6781_section1256 import form6781
    r = form6781(contracts=[{"loss": v["contract_loss"], "gain": v["contract_gain"]}],
                 form_1099b_adjustment=v["adjustment"], box_d=v["box_d"] == "yes", carryback=v["carryback"],
                 reviewed=True, tax_year=YEAR)
    lines = {"2": r["line2_loss"] if r["line2_loss"] else r["line2_gain"], "3": r["line3"], "5": r["line5"],
             "6": r["line6"], "7": r["line7"], "8": r["line8"], "9": r["line9"]}
    return dict(r, lines=lines)


def _f1120(v):
    from taxora.form1120_chain import compute
    from taxora.form1120_chain import INCOME_FIELDS, DEDUCTION_FIELDS
    amounts = {k: v["a_" + k] for k in INCOME_FIELDS + DEDUCTION_FIELDS}
    r = compute(gross_receipts=v["gross_receipts"], returns_allowances=v["returns_allowances"],
                cost_of_goods_sold=v["cogs"], nol_deduction=v["nol"], special_deductions=v["special"],
                payments=v["payments"], tax_year=YEAR, **amounts)
    return r

def _page1(keys):
    return tuple(_money("l" + k, f"Line {k}") for k in keys.split())


def _m(*pairs):
    return tuple(_money(n, c) for n, c in pairs)


_PROPERTY = _m(("basis", "Cost or adjusted basis"), ("reimbursement", "Insurance or reimbursement"),
               ("before", "Fair market value before"), ("after", "Fair market value after"))

SCREENS = {s.key: s for s in (
    Screen("1065", "Form 1065 page 1 (2026)",
           _page1("1a 1b 2 4 5 6 7 9 10 11 12 13 14 15 16a 16b 17 18 19 20 21 24 25 26 27 29 30") + (REVIEWED,),
           _f1065, "1065"),
    Screen("1120s", "Form 1120-S page 1 (2026)",
           _page1("1a 1b 2 4 5 7 8 9 10 11 12 13 14 15 16 17 18 19 20 23a 23b 24a 24b 24c 24d 25") + (REVIEWED,),
           _f1120s, "1120s"),
    Screen("1120h", "Form 1120-H (2026)",
           _page1("1 2 3 4 5 6 7 9 10 11 12 13 14 15 21 23a 23b 23c 23d 23e 23f")
           + (_choice("timeshare", "Timeshare association", YES_NO),
              _choice("qualifies", "Meets the 60% and 90% tests", YES_NO), REVIEWED), _f1120h, "1120h"),
    Screen("1040", "Form 1040 (2026)", (_choice("filing_status", "Filing status", STATUSES),) + _m(
        ("l1z", "Line 1z wages"), ("l2b", "Line 2b taxable interest"), ("l3a", "Line 3a qualified dividends"),
        ("l3b", "Line 3b ordinary dividends"), ("l4b", "Line 4b taxable IRA distributions"),
        ("l5b", "Line 5b taxable pensions"), ("l6b", "Line 6b taxable social security"),
        ("l12e", "Line 12e standard deduction"), ("l13b", "Schedule 1-A total"), ("l25d", "Line 25d withholding"),
        ("l26", "Line 26 estimated payments"), ("l30", "Line 30")) + (
        _choice("hsa_coverage", "HSA: full-year coverage (none if no HSA)", ("none", "self", "family")),)
        + _m(("hsa_line2", "Form 8889 line 2 your contributions"), ("hsa_line9", "Form 8889 line 9 employer")),
        _f1040, "1040"),
    Screen("1040names", "Form 1040 names, address and dependents (2026)", (
        _text("first", "Your first name and middle initial"), _text("last", "Your last name"),
        _text("ssn", "Your social security number"),
        _text("spouse_first", "Spouse's first name and middle initial"), _text("spouse_last", "Spouse's last name"),
        _text("spouse_ssn", "Spouse's social security number"),
        _text("street", "Home address (number and street)"), _text("apt", "Apartment number"),
        _text("city", "City, town or post office"), _text("state", "State"), _text("zip", "ZIP code"),
        _choice("digital_assets", "Digital assets question on page 1", YES_NO)) + tuple(
        _text(f"d{n}_{k}", f"Dependent {n} {c}") for n in range(1, 5) for k, c in (
            ("first", "first name"), ("last", "last name"), ("ssn", "social security number"),
            ("relationship", "relationship to you"))), _names,
        note="These print at the top of the Form 1040 set when they are saved in a client."),
    Screen("8889", "Form 8889 health savings account (one person)", tuple(
        _choice(f"m{n}", f"HDHP coverage on {name} 1", ("none", "self", "family", "medicare"))
        for n, name in enumerate(MONTHS, 1)) + (
        _choice("age_55", "Age 55 or older at the end of 2026", ("no", "yes")),
        _choice("married", "Married at the end of 2026", ("no", "yes")),
        _choice("dependent", "Someone else can claim you as a dependent", ("no", "yes")),
        _choice("split", "You and your spouse have separate HSAs and family coverage", ("no", "yes"))) + _m(
        ("share", "Line 6 your agreed share (blank for an equal split)"), ("l2", "Line 2 your contributions"),
        ("l4", "Line 4 Archer MSA contributions"), ("l9", "Line 9 employer contributions"),
        ("l10", "Line 10 qualified funding distributions"), ("l14a", "Line 14a distributions"),
        ("l14b", "Line 14b rolled over or withdrawn"), ("l15", "Line 15 medical expenses paid"),
        ("excepted", "Part of line 16 that meets an exception (checks line 17a)"),
        ("l18", "Line 18 last-month rule"), ("l19", "Line 19 funding distribution")) + (REVIEWED,), _f8889, "8889"),
    Screen("8606", "Form 8606 Parts I and II", _m(
        ("l1", "Line 1 nondeductible contributions"), ("l2", "Line 2 total basis"),
        ("l4", "Line 4 contributions made in 2027"), ("l6", "Line 6 year-end value"), ("l7", "Line 7 distributions"),
        ("l8", "Line 8 converted"), ("l15b", "Line 15b disaster"), ("rep", "Repayments treated as rollovers"))
        + (REVIEWED,), _f8606, "8606"),
    Screen("8606r", "Form 8606 Part III (Roth)", _m(
        ("l19", "Line 19 distributions"), ("l20", "Line 20 homebuyer expenses"),
        ("prior", "Prior homebuyer distributions"), ("l22", "Line 22 contribution basis"),
        ("l24", "Line 24 conversion basis"), ("l25b", "Line 25b disaster"),
        ("rep", "Repayments treated as rollovers")) + (REVIEWED,), _f8606r, "8606"),
    Screen("5695", "Form 5695 carryforward", _m(("l1", "Line 1 carryforward from 2025"),
                                                 ("l2", "Line 2 limit worksheet")) + (REVIEWED,), _f5695, "5695"),
    Screen("8880", "Form 8880 saver's credit", (_choice("filing_status", "Filing status", STATUSES),) + _m(
        ("a1", "Line 1 IRA/ABLE (you)"), ("a2", "Line 2 deferrals (you)"), ("a4", "Line 4 distributions (you)"),
        ("b1", "Line 1 (spouse)"), ("b2", "Line 2 (spouse)"), ("b4", "Line 4 (spouse)"), ("l8", "Line 8 AGI"),
        ("l18", "Form 1040 line 18"), ("s3", "Schedule 3 lines 1-3, 6d, 6l")) + (
        _choice("a_eligible", "You are eligible", YES_NO), _choice("b_eligible", "Spouse is eligible", YES_NO),
        REVIEWED), _f8880, "8880"),
    Screen("6252", "Form 6252 installment sale", (
        _choice("kind", "Kind of gain", ("capital_short", "capital_long", "business_long",
                                         "business_short_or_ordinary")),
        _choice("year_of_sale", "2026 is the year of sale", YES_NO)) + _m(
        ("l5", "Line 5 selling price"), ("l6", "Line 6 debt assumed"), ("l8", "Line 8 basis"),
        ("l9", "Line 9 depreciation"), ("l11", "Line 11 expenses of sale"), ("l12", "Line 12 recapture"),
        ("l15", "Line 15 excluded home gain"), ("l21", "Line 21 payments this year"),
        ("l23", "Line 23 payments in prior years"), ("l25", "Line 25 ordinary recapture part")) + (REVIEWED,),
        _f6252, "6252"),
    Screen("4684a", "Form 4684 Section A (one property)", _PROPERTY + _m(("agi", "Adjusted gross income")) + (
        _choice("declared", "Federally or state-declared disaster", YES_NO),
        _choice("qualified", "Qualified disaster loss", YES_NO), REVIEWED), _f4684a, "4684"),
    Screen("4684b", "Form 4684 Section B (one property)", _PROPERTY + _m(("l33", "Line 33 from Form 4797")) + (
        _choice("held", "Held", ("short", "long")), _choice("use", "Use", ("business", "income_producing")),
        _choice("destroyed", "Totally destroyed or stolen", YES_NO), REVIEWED), _f4684b, "4684"),
    Screen("8824", "Form 8824 Part III", _m(
        ("l12", "Line 12 other property given up (FMV)"), ("l13", "Line 13 its basis"), ("cash_in", "Cash received"),
        ("other_in", "Other property received"), ("debt_out", "Your debt assumed by other party"),
        ("debt_in", "Debt you assumed"), ("cash_out", "Cash paid"), ("expenses", "Exchange expenses"),
        ("basis", "Basis of like-kind property given"), ("l16", "Line 16 like-kind FMV received"),
        ("recapture", "Section 1245 recapture")) + (
        _choice("character", "Line 22 character", ("1231", "capital")), REVIEWED), _f8824, "8824"),
    Screen("4137", "Form 4137 (one employer)", _m(
        ("received", "Tips received"), ("reported", "Tips reported to employer"),
        ("l5", "Line 5 months under $20"), ("l8", "Line 8 social security wages")) + (REVIEWED,), _f4137, "4137"),
    Screen("8919", "Form 8919 (one firm)", (_choice("code", "Reason code", ("A", "C", "G", "H")),
        _text("date", "Determination date (MM/DD/YYYY, codes A and C)"),
        _choice("f1099", "Form 1099 received", YES_NO)) + _m(
        ("wages", "Column (f) wages"), ("l8", "Other social security wages"), ("f4137", "Form 4137 line 10"))
        + (REVIEWED,), _f8919, "8919"),
    Screen("8959", "Form 8959 Additional Medicare Tax", (_choice("filing_status", "Filing status", STATUSES),) + _m(
        ("medicare_wages", "Medicare wages"), ("unreported_tips", "Unreported tips"),
        ("form8919_wages", "Form 8919 wages"), ("se_income", "Schedule SE line 6"),
        ("rrta_compensation", "RRTA compensation"), ("medicare_withheld", "Medicare tax withheld"),
        ("rrta_additional_withheld", "RRTA additional tax withheld")) + (REVIEWED,), _f8959, "8959"),
    Screen("4952", "Form 4952 investment interest", _m(
        ("l1", "Line 1 interest paid"), ("l2", "Line 2 carryover from 2025"), ("l4a", "Line 4a investment income"),
        ("l4b", "Line 4b qualified dividends"), ("l4d", "Line 4d net gain"),
        ("lnet_capital_gain", "Net capital gain from those dispositions"), ("l4g", "Line 4g election"),
        ("l5", "Line 5 expenses")) + (REVIEWED,), _f4952, "4952"),
    Screen("8396", "Form 8396 mortgage interest credit", _m(
        ("l1", "Line 1 interest paid")) + (_text("rate", "Line 2 certificate credit rate (percent)"),) + _m(
        ("l8", "Line 8 credit limit worksheet"), ("c2023", "2023 carryforward"), ("c2024", "2024 carryforward"),
        ("c2025", "2025 carryforward")) + (REVIEWED,), _f8396),
    Screen("8859", "Form 8859 DC homebuyer carryforward", _m(
        ("l1", "Line 1 carryforward from 2025"), ("tax", "Form 1040 line 18"),
        ("other", "Other credits (worksheet line 2)")) + (REVIEWED,), _f8859),
)}

_4835_INCOME = ("1", "2b", "3b", "4c", "5b", "5d", "6")
_4835_EXPENSES = ("8", "9", "10", "11", "12", "13", "14", "15", "16", "17", "18", "19a", "19b", "20", "21",
                  "22a", "22b", "23", "24", "25", "26", "27", "28", "29", "30a", "30b", "30c", "30d", "30e",
                  "30f", "30g")
_SC_EXPENSES = ("8", "9", "10", "11", "12", "13", "14", "15", "16a", "16b", "16c", "17", "18", "19", "20a",
                "20b", "21", "22", "23", "24a", "24b", "25", "26")
_SE_EXPENSES = ("5", "6", "7", "8", "9", "10", "11", "12", "13a", "13b", "14", "15", "16", "17", "18", "19")
_SF_INCOME = ("1a", "1b", "2", "3a", "3b", "4a", "4b", "5a", "5b", "5c", "6a", "6b", "6d", "7", "8")
_SF_EXPENSES = tuple(str(n) for n in range(10, 21)) + ("21a", "21b", "21c") + tuple(str(n) for n in range(22, 32)) + tuple(
    "32" + c for c in "abcdef")
_1120_AMOUNTS = ("dividends", "interest", "gross_rents", "gross_royalties", "capital_gain_net_income",
                 "gain_4797", "other_income", "officer_compensation", "salaries", "repairs", "bad_debts", "rents",
                 "taxes_licenses", "interest_expense", "charitable_contributions", "depreciation", "depletion",
                 "advertising", "pension_plans", "employee_benefits", "energy_efficient_buildings",
                 "other_deductions")
_YEARS_4970 = ("2021", "2022", "2023", "2024", "2025")

SCREENS.update({s.key: s for s in (
    Screen("2441", "Form 2441 child and dependent care credit (2026)", (
        _choice("filing_status", "Filing status", ("single", "mfj")),
        _choice("persons", "Qualifying persons", ("1", "2")),
    ) + _m(("expenses", "Line 2(d) qualified expenses"), ("earned", "Line 4 earned income"),
           ("spouse_earned", "Line 5 spouse's earned income"), ("agi", "Line 7 AGI"),
           ("tax_limit", "Line 10 credit limit worksheet"), ("l9b", "Line 9b 2025 expenses paid in 2026"))
        + (REVIEWED,), _f2441, "2441"),
    Screen("2441b", "Form 2441 dependent care benefits (2026)", (
        _choice("filing_status", "Filing status", ("single", "mfj")),
        _choice("persons", "Qualifying persons", ("1", "2")),
    ) + _m(("received", "Line 12 benefits received"), ("carryover_used", "Line 13 grace period carryover"),
           ("forfeited", "Line 14 forfeited or carried forward"), ("qualified", "Line 16 qualified expenses"),
           ("earned", "Line 18 earned income"), ("spouse_earned", "Line 19 spouse's earned income"),
           ("plan_max", "Line 21 plan maximum"), ("sole_prop", "Line 22 sole proprietorship or partnership"))
        + (REVIEWED,), _f2441b, "2441"),
    Screen("461", "Form 461 limitation on business losses (2026)", (
        _choice("filing_status", "Filing status", STATUSES),) + _m(
        ("l2", "Line 2"), ("l3", "Line 3"), ("l4", "Line 4"), ("l5", "Line 5"), ("l6", "Line 6"),
        ("l8", "Line 8"), ("l10", "Line 10"), ("l11", "Line 11")) + (REVIEWED,), _f461, "461"),
    Screen("4835", "Form 4835 farm rental income and expenses (2026)", (
        tuple(_money("i" + k, f"Line {k}") for k in _4835_INCOME)
        + tuple(_money("e" + k, f"Line {k}") for k in _4835_EXPENSES) + (REVIEWED,)), _f4835, "4835"),
    Screen("4970", "Form 4970 accumulation distributions (2026)",
        (_text("throwback", "Throwback-year distributions (comma separated)"),) + _m(
        ("distribution", "Line 1 accumulation distribution"), ("pre_age21", "Line 2 pre-age-21 exclusion"),
        ("trust_tax", "Line 4 trust tax"), ("tax_exempt", "Line 6 tax-exempt interest"))
        + tuple(_money("t" + y, f"Line 13 taxable income {y}") for y in _YEARS_4970)
        + tuple(x for y in _YEARS_4970 for x in (
            _money("w" + y, f"{y} tax with distribution"), _money("wo" + y, f"{y} tax without distribution"),
            _money("c" + y, f"{y} credit adjustment"), _money("a" + y, f"{y} AMT adjustment")))
        + (REVIEWED,), _f4970, "4970"),
    Screen("5329", "Form 5329 additional taxes (2026)", _m(
        ("p1_1", "Line 1 early distribution"), ("p1_2", "Line 2 exception"),
        ("p3_9", "Line 9 excess contributions"), ("p3_10", "Line 10 withdrawn"), ("p3_11", "Line 11 recharacterized"),
        ("p3_12", "Line 12 other"), ("p3_15", "Line 15 prior-year excess"), ("p3_ira_value", "Line 16 IRA value"),
        ("p10_56", "Line 56 Trump account excess"), ("p10_57", "Line 57 excess contributions"),
        ("p10_59", "Line 59 withdrawn"), ("p10_value", "Line 60 account value"), ("p11_62", "Line 62 distributed"))
        + (REVIEWED,), _f5329, "5329"),
    Screen("8582", "Form 8582 passive activity loss limitations (2026)", (
        _choice("filing_status", "Filing status", STATUSES),
        _choice("lived_with_spouse", "MFS lived with spouse", YES_NO),
    ) + _m(("magi", "Line 5 modified AGI"), ("rental_income", "Rental real estate income"),
           ("rental_loss", "Rental real estate loss"), ("rental_prior", "Prior unallowed rental loss"),
           ("other_income", "Other passive income"), ("other_loss", "Other passive loss"),
           ("other_prior", "Prior unallowed other loss"), ("prior_crd", "Prior unallowed CRD"))
        + (REVIEWED,), _f8582, "8582"),
    Screen("8801", "Form 8801 credit for prior year minimum tax (2026)", (
        _choice("status_2024", "2025 filing status", ("single", "mfj", "mfs", "hoh", "qss", "estate_trust")),) + _m(
        ("l1", "Line 1 adjusted net minimum tax"), ("l2", "Line 2"), ("l3", "Line 3 NOL deduction"),
        ("l12", "Line 12 regular tax"), ("l14", "Line 14 other credits"), ("l16", "Line 16 prior minimum tax"),
        ("l19", "Line 19"), ("l20", "Line 20"), ("l22", "Line 22 tax liability limit"), ("l23", "Line 23 credits"))
        + (REVIEWED,), _f8801, "8801"),
    Screen("8829", "Form 8829 expenses for business use of home (2026)", _m(
        ("area_business", "Line 1 business area"), ("area_total", "Line 2 total area"),
        ("l8", "Line 8 business income"), ("home_basis", "Line 37 home basis"), ("land_value", "Line 38 land value"))
        + (REVIEWED,), _f8829, "8829"),
    Screen("8839", "Form 8839 adoption credit (2026)", (
        _choice("special_needs", "Special needs child", YES_NO),
        _choice("final_2026", "Adoption final in 2026", YES_NO),
        _choice("foreign", "Foreign child", YES_NO),
        _text("status", "Finality status (final_2026_or_earlier)"),
    ) + _m(("expenses", "Line 5 qualified expenses"), ("prior", "Line 3 prior-year expenses"),
           ("magi", "Line 7 MAGI"), ("prior_carryforward", "Prior-year carryforward"),
           ("line18_1040", "Credit Limit Worksheet line 2 (Form 1040 line 18)"),
           ("limit_deductions", "Credit Limit Worksheet line 3")) + (REVIEWED,), _f8839, "8839"),
    Screen("8839b", "Form 8839 employer adoption benefits (2026)", (
        _choice("special_needs", "Special needs child", YES_NO),
        _choice("final_2026", "Adoption final in 2026", YES_NO),
        _choice("foreign", "Foreign child", YES_NO),
        _choice("employer_plan", "Employer has a qualified plan", YES_NO),
        _text("status", "Finality status (final_2026_or_earlier)"),
    ) + _m(("benefits", "Line 22 employer benefits"), ("prior", "Line 20 prior-year benefits"),
           ("magi", "Line 25 MAGI")) + (REVIEWED,), _f8839b, "8839"),
    Screen("8941", "Form 8941 small employer health credit (2026)", (
        _choice("shop_yes", "SHOP marketplace coverage", YES_NO),
        _choice("prior_credit_year", "Credit claimed in an earlier year", ("no", "yes")),
        _choice("tax_exempt", "Tax-exempt employer", YES_NO),
        _choice("allocation", "Cooperative or estate/trust allocation", ("no", "yes")),
    ) + _m(("employees", "Line 1 number of employees"), ("hours", "Total hours of service"),
           ("wages", "Total wages"), ("premiums_paid", "Line 4 premiums paid"),
           ("premiums_average", "Line 5 average premiums"), ("state_subsidies", "Line 10 state subsidies"),
           ("other_credit", "Line 15 other entity credit"), ("payroll_taxes", "Line 19 payroll taxes"))
        + (REVIEWED,), _f8941, "8941"),
    Screen("1040sb", "Schedule B interest and dividends (2026)", (
        _text("interest_name", "Interest payer (one)"), _choice("p7a", "Part III 7a foreign accounts", YES_NO),
        _choice("p7b", "Part III 7b FinCEN 114", YES_NO), _choice("p8", "Part III 8 foreign trusts", YES_NO),
    ) + _m(("interest", "Line 2 taxable interest total"), ("excludable", "Line 3 excludable interest"),
           ("dividends", "Line 6 ordinary dividends total")) + (REVIEWED,), _f1040sb, "1040sb"),
    Screen("1040sc", "Schedule C profit or loss from business (2026)", (
        _m(("gross_receipts", "Line 1 gross receipts"), ("returns", "Line 2 returns and allowances"),
           ("other_income", "Line 6 other income"), ("cogs", "Line 4 cost of goods sold"),
           ("l27a", "Line 27a Form 7205 deduction"), ("home_office", "Line 30 home office expenses"))
        + tuple(_money("e" + k, f"Line {k}") for k in _SC_EXPENSES) + (REVIEWED,)), _f1040sc, "1040sc"),
    Screen("1040se", "Schedule E Part I rental real estate (2026)", (
        _m(("rents", "Line 3 rents received"), ("royalties", "Line 4 royalties received"),
           ("prior_unallowed", "Prior unallowed loss"), ("l22", "Line 22 allowed loss"))
        + tuple(_money("e" + k, f"Line {k}") for k in _SE_EXPENSES) + (REVIEWED,)), _f1040se, "1040se"),
    Screen("1040sf", "Schedule F farm income (cash method, 2026)", (
        tuple(_money("i" + k, f"Line {k}") for k in _SF_INCOME)
        + tuple(_money("e" + k, f"Line {k}") for k in _SF_EXPENSES) + (REVIEWED,)), _f1040sf, "1040sf"),
    Screen("4972", "Form 4972 lump-sum distributions (2026)", (
        _choice("entire_balance", "Entire balance received", YES_NO),
        _choice("rolled_over", "Rolled over", ("no", "yes")),
        _choice("born_before_1936", "Born before January 2, 1936", ("yes", "no")),
        _choice("used_before", "Form 4972 used before", ("no", "yes")),
        _choice("use_10_year", "Use the 10-year tax option", ("yes", "no")),
    ) + _m(("capital_gain", "Line 6 capital gain"), ("ordinary", "Line 8 ordinary income"),
           ("exclusion", "Line 9 death benefit exclusion"), ("annuity", "Line 11 annuity value"),
           ("estate_tax", "Line 18 estate tax")) + (REVIEWED,), _f4972),
    Screen("6781", "Form 6781 section 1256 contracts (2026)", (
        _choice("box_d", "Box D carryback", ("no", "yes")),) + _m(
        ("contract_loss", "Line 2 loss"), ("contract_gain", "Line 2 gain"), ("adjustment", "Line 4 1099-B adjustment"),
        ("carryback", "Line 6 carryback")) + (REVIEWED,), _f6781),
    Screen("1120", "Form 1120 page 1 (2026, provisional)", (
        _m(("gross_receipts", "Line 1a gross receipts"), ("returns_allowances", "Line 1b returns and allowances"),
           ("cogs", "Line 2 cost of goods sold"), ("nol", "Line 29a NOL deduction"),
           ("special", "Line 29b special deductions"), ("payments", "Line 33 total payments"))
        + tuple(_money("a_" + k, f"Amount {k.replace('_', ' ')}") for k in _1120_AMOUNTS)
        + (REVIEWED,)), _f1120),
)})


def _add_business_screens():
    from taxora.business_screens_2026 import screens
    made, order = screens(Screen, REVIEWED), {}
    for key, screen in SCREENS.items():
        order[key] = screen
        order.update((s.key, s) for s in made if key in ("1065", "1120s") and s.key.startswith(key))
    SCREENS.clear()
    SCREENS.update(order)


_add_business_screens()


def _printed_line(caption):
    """The line number a caption names ("Line 1z wages" -> "1z"), else "-" (the entry has no printed line)."""
    words = caption.split()
    return words[1] if len(words) > 1 and words[0] == "Line" else "-"


def sections_for(key):
    screen = SCREENS[key]
    negative_ok = {"se_income", "l1", "l2", "l3", "l4", "l5", "l6", "l8", "l10", "l11",
                   "adjustment", "rental_loss", "other_loss", "rental_prior", "other_prior", "e32f"}
    fields = tuple(EntryField(f"{key}:{n}", c, screen.title, _printed_line(c), kind=k, choices=ch,
                              required=k == "choice" and "" not in ch,
                              allow_negative=bool(screen.note) or n == "se_income" or n.endswith("_loss") or n in negative_ok)
                   for n, c, k, ch in screen.fields)
    return (EntrySection(key, screen.title, fields),)


def calculate(key, values):
    """values: {field name (with or without the "key:" prefix): text}. Returns the engine's result."""
    screen = SCREENS[key]
    plain = {n.split(":", 1)[-1]: v for n, v in values.items()}
    return screen.run(_clean(screen, plain))


def review_pdf(key, result, folder=print_2026.REFERENCE_DIR, *, taxpayer=None):
    """(pdf bytes, manifest) for a screen's result; refuses a screen with no checked 2026 map.

    ``taxpayer`` (see ``taxpayer_from``) fills the header of the Form 1040 set; other screens don't use it.
    """
    screen = SCREENS[key]
    if not screen.print_form:
        raise refuse('Screens 2026', 'n/a', f"{screen.title} has no checked 2026 print map; copy the results onto the official form.", f"{screen.title} has no checked 2026 print map; copy the results onto the official form.")
    if key == "1040":
        from taxora.form1040_print_2026 import build
        if result.get("filing_status") in ("single", "hoh", "qss") and any(
                k.startswith("spouse_") for k in taxpayer or {}):
            raise refuse("Form 1040", "Spouse", "The names screen has a spouse, but the filing status has none.",
                         "Clear the spouse boxes on the names screen, or correct the filing status.")
        return build(result, folder, taxpayer=taxpayer)
    return print_2026.calculation_review(screen.print_form, result, folder)


def client_pdf(key, values, saved, folder=print_2026.REFERENCE_DIR):
    """The review PDF of a screen with what the client file adds to it.

    ``saved(key)`` gives the saved entries of another screen. They fill the Form 1040 header, and they turn page 1 of
    Form 1065 or 1120-S into the whole set once any of its other screens is saved.
    """
    from taxora import business_screens_2026 as business
    if key in business.NAME and any(saved(key + suffix) for suffix in business.suffixes()):
        from taxora.business_return_2026 import build_pdf
        plain = entered(key, values)
        return build_pdf(key, business.package(key, lambda k: plain if k == key else saved(k)), folder)
    return review_pdf(key, calculate(key, values), folder,
                      taxpayer=taxpayer_from(saved("1040names")) if key == "1040" else None)


def describe(result):
    """The result as readable text."""
    shown = {k: v for k, v in result.items() if k not in ("trace", "sources")}
    return json.dumps(shown, indent=2, default=str)


def run_window(mode="Light", *, parent=None, workspace=None):
    """Open the 2026 entry window (Tk).

    With a ``workspace`` the window belongs to the client open at that moment: each screen starts from the saved
    entries, and they are saved on Ctrl+S, on leaving a screen, before printing and on closing.
    """
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    from taxora.ui.return_entry_screen import ReturnEntryScreen
    from taxora.ui_theme import apply_theme, palette as ui_palette

    store = workspace._need_store() if workspace is not None else None
    root = tk.Tk() if parent is None else tk.Toplevel(parent)
    client = f" - {store.client['display_name']}" if store is not None else ""
    root.title(f"Taxora 2026 entry{client} - review only, not for filing")
    root.geometry("1100x720")
    if parent is None:
        apply_theme(root, mode)
    colors = ui_palette(mode)
    keys = list(SCREENS)
    state = {"key": None, "screen": None, "result": None}

    left = ttk.Frame(root)
    left.pack(side=tk.LEFT, fill=tk.Y, padx=8, pady=8)
    ttk.Label(left, text="2026 screens").pack(anchor="w")
    listing = tk.Listbox(left, width=34, exportselection=False, activestyle="dotbox")
    for key in keys:
        listing.insert(tk.END, SCREENS[key].title)
    listing.pack(fill=tk.Y, expand=True)

    right = ttk.Frame(root)
    right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=8, pady=8)
    bar = ttk.Frame(right)
    bar.pack(fill=tk.X)
    status = ttk.Label(right, text="Choose a screen.", wraplength=700, justify="left")
    status.pack(fill=tk.X, pady=4)
    output = tk.Text(right, height=12, wrap="word", state="disabled")
    output.pack(side=tk.BOTTOM, fill=tk.X)
    canvas = tk.Canvas(right, highlightthickness=0)
    scroll = ttk.Scrollbar(right, orient=tk.VERTICAL, command=canvas.yview)
    canvas.configure(yscrollcommand=scroll.set)
    scroll.pack(side=tk.RIGHT, fill=tk.Y)
    canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    host = ttk.Frame(canvas)
    inner = canvas.create_window((0, 0), window=host, anchor="nw")
    canvas.bind("<Configure>", lambda e: canvas.itemconfigure(inner, width=e.width))
    host.bind("<Configure>", lambda _e: canvas.configure(scrollregion=canvas.bbox("all")))

    def show(text, message):
        output.configure(state="normal")
        output.delete("1.0", tk.END)
        output.insert("1.0", text)
        output.configure(state="disabled")
        status.configure(text=message)

    def keep(_event=None):
        """Save the shown screen in the client file. False when it was not saved."""
        if state["screen"] is None:
            return True
        if store is None:
            status.configure(text="No client is open here, so entries are not kept. Open 2026 entry from a client to save.")
            return False
        try:
            if workspace.store is not store:
                raise refuse("2026 entry", "Client", "The client this window belongs to was closed.",
                             "Open that client again, then open 2026 entry.")
            revision = workspace.save_entries_2026(state["key"], state["screen"].values())
        except Exception as exc:  # shown to the user; the typed values stay on the screen
            status.configure(text=f"Entries not saved: {exc}")
            return False
        status.configure(text=f"Entries saved in the client file (2026 revision {revision}).")
        return True

    def pick(_event=None):
        selected = listing.curselection()
        if not selected or keys[selected[0]] == state["key"]:
            return
        if store is not None and not keep():
            listing.selection_clear(0, tk.END)
            listing.selection_set(keys.index(state["key"]))
            return
        state.update(key=keys[selected[0]], result=None)
        if state["screen"] is not None:
            state["screen"].destroy()
        state["screen"] = ReturnEntryScreen(host, tax_year=YEAR, sections=sections_for(state["key"]),
                                            values=saved(state["key"]), palette=colors,
                                            on_change=lambda: state.update(result=None))
        state["screen"].pack(fill=tk.BOTH, expand=True)
        show("", "Enter the amounts, then Calculate (Ctrl+Enter).")

    def saved(key):
        if store is None:
            return {}
        return {f"{key}:{name}": text for name, text in workspace.entries_2026(key).items()}

    def compute(_event=None):
        if state["screen"] is None:
            return "break"
        try:
            state["result"] = calculate(state["key"], state["screen"].values())
        except Exception as exc:  # every engine refusal is shown to the user, never swallowed
            state["result"] = None
            show("", f"Not calculated: {exc}")
        else:
            show(describe(state["result"]), "Calculated. Review copy only, not for filing.")
        return "break"

    def make_pdf(_event=None):
        if state["result"] is None:
            show("", "Calculate first: a changed entry needs a new calculation.")
            return "break"
        try:
            if store is not None and not keep():
                return "break"
            data, manifest = client_pdf(state["key"], state["screen"].values(),
                                         workspace.entries_2026 if store is not None else lambda _key: {})
            target = filedialog.asksaveasfilename(parent=root, defaultextension=".pdf", filetypes=[("PDF", "*.pdf")])
            if target:
                Path(target).write_bytes(data)
                left = len(manifest.get("omitted", ())) + len(manifest.get("open_items", ()))
                status.configure(text=f"Saved review copy to {target}"
                                 + (f". Its first page lists {left} documents or answers still missing." if left else ""))
        except Exception as exc:
            status.configure(text=f"Not saved: {exc}")
        return "break"

    ttk.Button(bar, text="Calculate (Ctrl+Enter)", command=compute).pack(side=tk.LEFT, padx=(0, 8))
    if store is not None:
        ttk.Button(bar, text="Save entries (Ctrl+S)", command=keep).pack(side=tk.LEFT, padx=(0, 8))
    ttk.Button(bar, text="Make review PDF (Ctrl+P)", command=make_pdf).pack(side=tk.LEFT)
    listing.bind("<<ListboxSelect>>", pick)
    root.bind("<Control-Return>", compute)
    root.bind("<Control-s>", lambda _event: (keep(), "break")[1])
    root.bind("<Control-p>", make_pdf)

    def leave():
        if store is None or keep() or messagebox.askokcancel(
                "2026 entry", f"{status.cget('text')}\n\nClose without saving this screen?", parent=root):
            root.destroy()
            return True
        return False

    root.protocol("WM_DELETE_WINDOW", leave)
    listing.focus_set()
    listing.selection_set(0)
    pick()
    root.leave = leave
    if parent is None:
        root.mainloop()
    return root
