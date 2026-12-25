"""Connect entry screens to their calculation modules.

A Calc names the printed lines that are read from the screen, the extra reviewed facts that are not printed boxes, and the
module function that figures the form. run() returns a result that Workspace.apply_calculation puts back on the screen.
Every refusal is the calculation module's own ValueError; nothing is changed when one is raised. Calculation modules are
imported only when run, so opening the app loads none of them.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Question:
    key: str
    label: str
    kind: str = "money"          # "money", "choice" or "yesno"
    choices: tuple = ()


@dataclass(frozen=True)
class Calc:
    entry: tuple                 # printed line ids read from the screen, all on `page`
    run: object                  # run(entries {line: text}, answers {key: value}) -> result
    questions: tuple = ()
    page: int = 1                # page of the entry and result lines
    scope: str = ""


def _form4952(e, a):
    from taxora.form4952 import investment_interest
    if a.get("net_capital_gain"):
        e["net_capital_gain"] = a["net_capital_gain"]
    return investment_interest(entries=e, reviewed=True)


def _form1120pol(e, a):
    from taxora.form1120pol import DEDUCTIONS, INCOME, political_return
    pick = lambda keys: {k: e[k] for k in keys if k in e}
    return political_return(kind=a.get("kind") or None, income=pick(INCOME), deductions=pick(DEDUCTIONS),
                            credits=pick(("21a", "21b", "21c")), payments=pick(("23a", "23b", "23c", "23d")),
                            net_investment_income=a.get("net_investment_income") or None,
                            exempt_function_spent=a.get("exempt_function_spent") or None, reviewed=True)


def _form1120sf(e, a):
    from taxora.form1120sf import settlement_fund_return
    return settlement_fund_return(entries=e, reviewed=True)


def _form1120nd(e, a):
    from taxora.form1120nd import fund_return
    return fund_return(entries=e, reviewed=True)


def _form706a(e, a):
    from taxora.form706a import additional_estate_tax
    return additional_estate_tax(entries=e, replacement_cost=a.get("replacement_cost") or None,
                                 standing_timber=a.get("standing_timber") == "yes", reviewed=True)


def _form706qdt(e, a):
    from taxora.form706_qdt import qdot_return
    return qdot_return(entries=e, reviewed=True)


def _form4835(e, a):
    from taxora.farm_rental_4835 import EXPENSE_LINES, INCOME_LINES, farm_rental_4835
    return farm_rental_4835(income={k: v for k, v in e.items() if k in INCOME_LINES},
                            expenses={k: v for k, v in e.items() if k in EXPENSE_LINES})


def _form8868(e, a):
    from taxora.extension_forms import TAX_CODES, form8868
    kind = a.get("return_type")
    result = form8868(return_type=kind, tentative_tax=e.get("3a", "0"), payments=e.get("3b", "0"), reviewed=True)
    if kind not in TAX_CODES:          # lines 3a-3c are left blank for these returns
        result = {"code": result["code"]}
    return result


def _form4768(e, a):
    from taxora.extension_forms import form4768_payment
    return form4768_payment(form=a.get("form"), estimated_tax=e.get("1", "0"), cash_shortage=e.get("2", "0"),
                            reviewed=True)


_RETURN_TYPES = ("990", "990-EZ", "990-PF", "990-T-401a", "990-T-trust", "990-T-corporation", "990-T-government",
                 "4720", "4720-individual", "1041-A", "5227", "6069", "8870")

CALCS = {
    "4952": Calc(("1", "2", "4a", "4b", "4d", "4g", "5"), _form4952,
                 (Question("net_capital_gain", "Net capital gain from dispositions of investment property (for line 4e)"),),
                 scope="Figures lines 3, 4c, 4e, 4f, 4h, 6, 7 and 8."),
    "1120pol": Calc(("1", "2", "3", "4", "5", "6", "7", "9", "10", "11", "12", "13", "14", "15", "21a", "21b", "21c",
                     "23a", "23b", "23c", "23d"), _form1120pol,
                    (Question("kind", "Kind of organization", "choice", ("political", "newsletter", "501c")),
                     Question("net_investment_income", "Section 501(c) only: net investment income (line 17a)"),
                     Question("exempt_function_spent", "Section 501(c) only: exempt function expenditures (line 17b)")),
                    scope="Figures the totals, taxable income, tax and balance on page 1. Calendar year 2025 only."),
    "1120sf": Calc(("1", "2", "3", "4", "5", "7", "8", "9", "10", "11", "12", "16a", "16b", "16c", "16e", "17"),
                   _form1120sf, scope="Figures page 1. Schedules D and L are not built."),
    "1120nd": Calc(("1", "2", "3", "5", "6", "7", "8", "11", "13b", "14a", "14b", "14c", "14e", "14f", "15"),
                   _form1120nd, scope="Figures Part I on page 1. Part II (self-dealing) and Schedules L and M are not built."),
    "706a": Calc(("1a", "1b", "2a", "2b", "3a", "3b", "6", "9", "12", "13", "20"), _form706a,
                 (Question("replacement_cost", "Replacement property cost (Schedule B total), blank if none"),
                  Question("standing_timber", "Standing timber on qualified woodland?", "yesno")),
                 page=None, scope="Figures Part II. Schedules A to C are not listed item by item."),
    "706qdt": Calc(("1", "2", "4", "6", "7", "10", "11", "13"), _form706qdt,
                   scope="Figures Part III. Lines 10 and 11 are your attached recomputations."),
    "4835": Calc(("1", "2b", "3b", "4c", "5b", "5d", "6", "8", "9", "10", "11", "12", "13", "14", "15", "16", "17",
                  "18", "19a", "19b", "20", "21", "22a", "22b", "23", "24", "25", "26", "27", "28", "29", "30a", "30b",
                  "30c", "30d", "30e", "30f", "30g"), _form4835,
                 scope="Figures lines 7, 31 and 32. Loss limitations are not applied."),
    "8868": Calc(("3a", "3b"), _form8868,
                 (Question("return_type", "Return being extended", "choice", _RETURN_TYPES),),
                 scope="Figures line 3c. Enter the printed return code yourself."),
    "4768": Calc(("1", "2"), _form4768,
                 (Question("form", "Estate tax return being extended", "choice", ("706", "706-A", "706-NA", "706-QDT")),),
                 scope="Figures Part IV line 3."),
}


def run(form, screen_values, answers, *, reviewed):
    """Figure a form from its screen values {field name: text}. Returns (result, page for apply_calculation)."""
    from taxora.diagnostics import refuse
    from taxora.form_screens import TITLES
    title = TITLES.get(form, str(form))
    calc = CALCS.get(form)
    if calc is None:
        raise refuse(title, "Calculate", f"{title} has no connected calculation.",
                     "Open a screen that shows a Calculate button, or enter the result by hand.")
    if reviewed is not True:
        raise refuse(title, "Review", "Review the entries and confirm before calculating.",
                     "Tick the box that confirms you checked the entries, then calculate again.")
    entries = {}
    for name, text in screen_values.items():
        _, page, line = name.split(":", 2)
        if line in calc.entry and (calc.page is None or page == f"p{calc.page}") and str(text).strip():
            entries[line] = str(text).strip()
    return calc.run(entries, dict(answers)), calc.page
