"""Connect entry screens to their calculation modules.

A Calc names the printed lines that are read from the screen, the extra reviewed facts that are not printed boxes, and the
module function that figures the form. run() returns a result that Workspace.apply_calculation puts back on the screen.
Every refusal is the calculation module's own ValueError; nothing is changed when one is raised. Calculation modules are
imported only when run, so opening the app loads none of them.
"""
from dataclasses import dataclass

from taxora import (niche_calcs_estate as _nce, niche_calcs_exempt as _ncx,
                    niche_calcs_intl as _nci, niche_calcs_corp as _ncc,
                    niche_calcs_k2k3 as _nck, niche_calcs_k2k3_1065 as _nck1065)


@dataclass(frozen=True)
class Question:
    key: str
    label: str
    kind: str = "money"          # "money", "choice", "yesno" or "text"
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


def _form1120lm3(e, a):
    from taxora.form1120l_m3 import calculate
    return calculate(e, a)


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


def _form5329(e, a):
    from taxora.support_calcs import form5329
    return form5329(e, a)


def _form8859(e, a):
    from taxora.support_calcs import form8859
    return form8859(e, a)


def _form6781(e, a):
    from taxora.support_calcs import form6781
    return form6781(e, a)


def _form1040x(e, a):
    from taxora.support_calcs import form1040x
    return form1040x(e, a)


def _form1120x(e, a):
    from taxora.support_calcs import form1120x
    return form1120x(e, a)


def _form8995aa(e, a):
    from taxora.support_calcs import form8995aa
    return form8995aa(e, a)


def _form8995ad(e, a):
    from taxora.support_calcs import form8995ad
    return form8995ad(e, a)


def _form8825sa(e, a):
    from taxora.support_calcs import form8825sa
    return form8825sa(e, a)


def _form1120ssd(e, a):
    from taxora.support_calcs import form1120ssd
    return form1120ssd(e, a)


def _form1040sr(e, a):
    from taxora.support_calcs import form1040sr
    return form1040sr(e, a)


def _form1040es(e, a):
    from taxora.support_calcs import form1040es
    return form1040es(e, a)


def _form1040s1a(e, a):
    from taxora.support_calcs import form1040s1a
    return form1040s1a(e, a)


def _form1040sh(e, a):
    from taxora.support_calcs import form1040sh
    return form1040sh(e, a)


def _form1040sj(e, a):
    from taxora.support_calcs import form1040sj
    return form1040sj(e, a)


def _form1040sei(e, a):
    from taxora.support_calcs import form1040sei
    return form1040sei(e, a)


def _form1040v(e, a):
    from taxora.support_calcs import form1040v
    return form1040v(e, a)


def _form1045(e, a):
    from taxora.support_calcs import form1045
    return form1045(e, a)


def _form1139(e, a):
    from taxora.support_calcs import form1139
    return form1139(e, a)


def _form1120sn(e, a):
    from taxora.support_calcs import form1120sn
    return form1120sn(e, a)


def _form1040s(e, a):
    from taxora.support_calcs import form1040s
    return form1040s(e, a)


def _form8889(e, a):
    from taxora.support_calcs import form8889
    return form8889(e, a)


def _form8993(e, a):
    from taxora.support_calcs import form8993
    return form8993(e, a)


def _form7203(e, a):
    from taxora.support_calcs import form7203
    return form7203(e, a)


def _form8611(e, a):
    from taxora.support_calcs import form8611
    return form8611(e, a)


def _form4137(e, a):
    from taxora.support_calcs import form4137
    return form4137(e, a)


def _form8919(e, a):
    from taxora.support_calcs import form8919
    return form8919(e, a)


def _form8959(e, a):
    from taxora.support_calcs import form8959
    return form8959(e, a)


def _form4868(e, a):
    from taxora.support_calcs import form4868
    return form4868(e, a)


def _form2441(e, a):
    from taxora.support_calcs import form2441
    return form2441(e, a)

def _form1040ss(e, a):
    from taxora.support_calcs import form1040ss
    return form1040ss(e, a)


def _form1041es(e, a):
    from taxora.support_calcs import form1041es
    return form1041es(e, a)


def _form1041n(e, a):
    from taxora.support_calcs import form1041n
    return form1041n(e, a)


def _form1042(e, a):
    from taxora.support_calcs import form1042
    return form1042(e, a)


def _form8960(e, a):
    from taxora.support_calcs import form8960
    return form8960(e, a)


def _form1041sd(e, a):
    from taxora.support_calcs import form1041sd
    return form1041sd(e, a)


def _form8814(e, a):
    from taxora.support_calcs import form8814
    return form8814(e, a)


def _form8936(e, a):
    from taxora.support_calcs import form8936
    return form8936(e, a)


def _form8801(e, a):
    from taxora.support_calcs import form8801
    return form8801(e, a)


def _form8829(e, a):
    from taxora.support_calcs import form8829
    return form8829(e, a)

def _form1042(e, a):
    from taxora.support_calcs import form1042
    return form1042(e, a)


def _form1041(e, a):
    from taxora.support_calcs import form1041_rate_and_info
    return form1041_rate_and_info(e, a)


def _form8582(e, a):
    from taxora.support_calcs import form8582
    return form8582(e, a)


def _form8582cr(e, a):
    from taxora.support_calcs import form8582cr
    return form8582cr(e, a)


def _form8911(e, a):
    from taxora.support_calcs import form8911
    return form8911(e, a)


def _form8864(e, a):
    from taxora.support_calcs import form8864
    return form8864(e, a)

def _form8606(e, a):
    from taxora.support_calcs import form8606
    return form8606(e, a)


def _form8824(e, a):
    from taxora.support_calcs import form8824
    return form8824(e, a)


_RETURN_TYPES = ("990", "990-EZ", "990-PF", "990-T-401a", "990-T-trust", "990-T-corporation", "990-T-government",
                 "4720", "4720-individual", "1041-A", "5227", "6069", "8870")
_1040X_INPUT_LINES = ("1", "2", "4a", "4b", "6", "7", "10", "12", "13", "14", "15")
_1120X_INPUT_LINES = ("1", "2", "4", "5a", "5b", "5c", "5e", "5f", "5g")
_8995AA_INPUT_LINES = tuple(f"{line}.{col}" for line in ("2", "3", "4", "11", "12", "13", "16") for col in "ABC") \
    + ("5", "6", "7", "8", "9", "10", "17", "18", "19", "20", "21", "22", "23", "24")
_8995AD_INPUT_LINES = tuple(f"{line}.{col}" for line in ("2", "4") for col in "ABC")
_8825SA_INPUT_LINES = tuple(f"{row}.{col}" for row in tuple(str(n) for n in range(1, 21)) + ("30",) for col in "ABCD")
_1120SSD_COLUMNS = {"1a": "deh", "1b": "degh", "2": "degh", "3": "degh", "8a": "deh", "8b": "degh", "9": "degh", "10": "degh"}
_1120SSD_INPUT_LINES = tuple(
    f"{line}.{col}" if line in _1120SSD_COLUMNS else line
    for line in ("1a", "1b", "2", "3", "4", "5", "6", "7", "8a", "8b", "9", "10", "11", "12", "13", "14", "15",
                 "16", "17", "18", "19", "20", "21", "22", "23")
    for col in (_1120SSD_COLUMNS[line] if line in _1120SSD_COLUMNS else ("",)) if col != "" or line not in _1120SSD_COLUMNS)

_ES_INPUT_LINES = ("1", "2a", "2b", "5", "7", "9", "10", "11b", "13")
_S1A_INPUT_LINES = ("1", "2a", "2b", "2c", "2d", "4a", "4b", "4c", "5", "14a", "14b",
                    "22a.ii", "22a.iii", "22b.ii", "22b.iii")
_SH_INPUT_LINES = ("1", "3", "5", "7", "14", "15", "20")
_SJ_INPUT_LINES = ("1", "2a", "2b", "2c", "5", "9", "13", "19", "20", "21")
_SEI_INPUT_LINES = tuple(f"w{n}" for n in range(3, 27)) + tuple(f"cb{n}" for n in range(1, 13))
_1045_INPUT_LINES = ("1a", "1b", "1c", "33") + tuple(
    f"{line}.y{n}{side}" for line in
    ("10", "11", "12", "14", "16", "17", "18", "20", "21", "22", "25", "26", "27", "29")
    for n in (1, 2, 3) for side in "ab")
_1139_INPUT_LINES = ("1a", "1b", "1c", "1d", "29") + tuple(
    f"{line}.y{n}{side}" for line in
    ("11", "12", "14", "16", "17", "18", "20", "21", "24", "25")
    for n in (1, 2, 3) for side in "ab")
_SN_INPUT_LINES = ("7c", "w3", "w4", "w5", "w6", "w7", "w8", "w9")
_1040S_INPUT_LINES = ("1z", "2b", "3b", "4b", "5b", "6b", "7a", "8", "10", "12e", "13a", "13b",
                      "16", "17", "19", "20", "23", "25d", "26", "27a", "28", "29", "30", "31")
_8889_INPUT_LINES = ("2", "4", "9", "10", "14a", "14b", "15", "18", "19")
_8993_INPUT_LINES = ("1", "2a", "2b", "2c", "2d", "2e", "2f", "2g", "2h", "5",
                     "9a.A", "9a.B", "9a.C", "9b.A", "9b.B", "9b.C",
                     "10a.A", "10a.B", "10a.C", "10b.A", "10b.B", "10b.C",
                     "12.A", "12.B", "12.C", "13.A", "13.B", "13.C",
                     "14", "15", "16", "17", "22", "24")
_7203_INPUT_LINES = ("1", "2", "3j", "3l", "3m", "8b", "8c", "13")
_8611_INPUT_LINES = ("1", "2", "11", "w3", "w4", "w5", "w6", "w7", "w8", "w9")
_4137_INPUT_LINES = tuple(f"w{n}" for n in range(3, 23)) + ("5", "8")
_8919_INPUT_LINES = tuple(f"w{n}" for n in range(3, 28)) + ("cb1", "cb2", "cb3", "cb4", "cb5", "8")
_8959_INPUT_LINES = ("1", "2", "3", "8", "14", "19", "23")
_4868_INPUT_LINES = ("4", "5", "7", "cb1", "cb2")
_2441_INPUT_LINES = ("4", "5", "7", "9b", "10", "w15", "w16", "w17", "w18", "w19", "w20", "w21", "w22", "w23",
                     "w24", "w25", "w26", "12", "13", "14", "16", "17", "18", "19", "20", "21", "22",
                     "30", "31")

_1040SS_INPUT_LINES = ("3", "4", "5", "6a", "6b", "6c", "6d", "8", "9", "11a", "11b")
_1041ES_INPUT_LINES = ("1", "2", "3", "8", "10", "12", "15")
_1041N_INPUT_LINES = ("1a", "1b", "2a", "2b", "4", "6", "7", "8", "9")
_1042_INPUT_LINES = ("62a", "63a", "64a", "65a", "65b", "66", "67a", "67b", "70b")
_8960_INPUT_LINES = ("1", "2", "3", "4a", "4b", "4c", "5a", "5b", "5c", "5d", "6", "7", "8", "9a", "9b", "9c", "9d",
                     "10", "11", "12", "13", "14", "15", "16", "17", "18a", "18b", "18c", "19a", "19b", "19c", "20", "21")
_1041SD_INPUT_LINES = ("1", "2", "3", "5", "6", "7", "8", "9")
_8814_INPUT_LINES = ("1a", "1b", "2a", "2b", "3", "cb1")
_8936_INPUT_LINES = ("1a", "1b", "1c", "1d", "1e", "3a", "3b", "3c", "3d", "3e", "4", "5", "6", "10", "11", "12", "15", "16", "17", "18")
_8801_INPUT_LINES = ("1", "2", "12", "14", "16", "19", "20", "22", "23")
_8829_INPUT_LINES = ("1", "2", "8")

_1042_INPUT_LINES = ("62a", "63a", "64a", "65a", "65b", "66", "67a", "67b", "70b")
_1041_INPUT_LINES = ("1", "3", "4", "5", "6", "7", "8", "10", "11", "12", "14", "15", "16")
_8582_INPUT_LINES = ("1a", "1b", "1d", "2a", "2b", "2d", "3", "9", "10", "11")
_8582CR_INPUT_LINES = ("1a", "1b", "2a", "2b", "3a", "3b", "4a", "4b", "5", "6", "9", "10")
_8911_INPUT_LINES = ("1", "2", "3", "4", "5", "6a", "7")
_8864_INPUT_LINES = ("1", "2", "3", "4")

_8396_INPUT_LINES = ("1", "2", "4", "5", "6", "8")
_8615_INPUT_LINES = ("1", "4", "6", "7", "10")
_6252_INPUT_LINES = ("5", "6", "8", "9", "11", "12", "15", "21", "23", "25")
_461_INPUT_LINES = ("2", "3", "4", "5", "6", "8", "10", "11")
_990_INPUT_LINES = ()
_990EZ_INPUT_LINES = ()
_1041SI_INPUT_LINES = ("8", "11")
_1041SJ_INPUT_LINES = ("1", "2", "3")
_8606_INPUT_LINES = ("19", "20", "21", "22", "24", "25b", "25c")
_8824_INPUT_LINES = ("12", "13", "22")

def _form8396(e, a):
    from taxora.support_calcs import form8396
    return form8396(e, a)


def _form8615(e, a):
    from taxora.support_calcs import form8615
    return form8615(e, a)


def _form6252(e, a):
    from taxora.support_calcs import form6252
    return form6252(e, a)


def _form461(e, a):
    from taxora.support_calcs import form461
    return form461(e, a)


def _form990(e, a):
    from taxora.support_calcs import form990
    return form990(e, a)


def _form990ez(e, a):
    from taxora.support_calcs import form990ez
    return form990ez(e, a)


def _form1041si(e, a):
    from taxora.support_calcs import form1041si
    return form1041si(e, a)


def _form1041sj(e, a):
    from taxora.support_calcs import form1041sj
    return form1041sj(e, a)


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
    "4835": Calc(("1", "2b", "3b", "4a", "4c", "5b", "5d", "6", "8", "9", "10", "11", "12", "13", "14", "15", "16", "17",
                  "18", "19a", "19b", "20", "21", "22a", "22b", "23", "24", "25", "26", "27", "28", "29", "30a", "30b",
                  "30c", "30d", "30e", "30f", "30g"), _form4835,
                 scope="Figures lines 7, 31 and 32. Loss limitations are not applied."),
    "8868": Calc(("3a", "3b"), _form8868,
                 (Question("return_type", "Return being extended", "choice", _RETURN_TYPES),),
                 scope="Figures line 3c. Enter the printed return code yourself."),
    "4768": Calc(("1", "2"), _form4768,
                 (Question("form", "Estate tax return being extended", "choice", ("706", "706-A", "706-NA", "706-QDT")),),
                 scope="Figures Part IV line 3."),
    "5329": Calc(("1", "2", "5", "6", "9", "10", "11", "12", "15", "18", "19", "20", "23",
                  "26", "27", "28", "31", "34", "35", "36", "39", "42", "43", "44", "47", "50",
                  "52a", "52b", "53a", "53b"), _form5329,
                 (Question("ira_value", "Part III: value of all traditional IRAs on December 31, 2025 (including 2025 contributions made in 2026)"),
                  Question("roth_value", "Part IV: value of all Roth IRAs on December 31, 2025 (including 2025 contributions made in 2026)"),
                  Question("coverdell_value", "Part V: value of all Coverdell ESAs on December 31, 2025 (including 2025 contributions made in 2026)"),
                  Question("msa_value", "Part VI: value of all Archer MSAs on December 31, 2025"),
                  Question("hsa_value", "Part VII: value of all HSAs on December 31, 2025"),
                  Question("able_value", "Part VIII: value of the ABLE account on December 31, 2025")),
                 page=None, scope="Figures Parts I-IX that have entries. A part runs when any of its input lines is filled; blank lines in that part count as zero. The year-end account value is a reviewed answer for Parts III-VIII. Form 5329 is review only."),
    "8859": Calc(("1",), _form8859,
                 (Question("tax_before_credits", "Tax Liability Limit Worksheet line 1: tax before credits (Form 1040 line 18)"),
                  Question("other_credits_total", "Tax Liability Limit Worksheet line 2: total of the credits and adjustments listed there")),
                 scope="Figures lines 2, 3 and 4 from line 1 and the Tax Liability Limit Worksheet answers. The worksheet total on line 2 is a reviewed answer; the credit flows to Schedule 3 line 6h."),
    "6781": Calc(("2.b", "2.c", "4", "6"), _form6781,
                 (Question("box_d", "Net section 1256 contracts loss election (box D) checked?", "yesno"),),
                 scope="Figures Part I lines 3, 5, 6, 7, 8 and 9 from lines 2.b, 2.c, 4 and 6. Part II lines 10-13b and Part III rows stay manual."),
    "1040x": Calc(tuple(f"{line}.{col}" for line in _1040X_INPUT_LINES for col in ("A", "C"))
                  + ("16", "18", "22", "23"), _form1040x,
                  scope="Figures lines 17, 19, 20 and 21 from columns A and C typed on the screen. Columns B and C for lines 3, 5, 8 and 11 stay typed because the screen map has one widget per column value."),
    "1120x": Calc(tuple(f"{line}.{col}" for line in _1120X_INPUT_LINES for col in ("a", "c"))
                  + ("6", "8", "12", "12.credited"), _form1120x,
                  scope="Figures lines 7, 9, 10 and 11 from columns (a) and (c) typed on the screen. The line 12 refunded and estimated-tax split stays as typed and must add to line 11."),
    "8995aa": Calc(_8995AA_INPUT_LINES, _form8995aa,
                    (Question("filing_status", "Filing status for the threshold and phase-in range (or type lines 6 and 8 / 19 and 21)", "choice", ("single", "mfj", "hoh", "mfs", "qss")),),
                    page=None, scope="Figures Part I lines 6-13 from lines 2-5 and Part II lines 17 and 19-24 from lines 16 and 18. The threshold and phase-in range come from the reviewed filing status or typed lines; PTP line 17 must be typed or entered on line 16."),
    "8995ad": Calc(_8995AD_INPUT_LINES, _form8995ad, page=None,
                   scope="Figures lines 3, 5 and 6 for each column A-C from lines 2 and 4. The nine percent and 50 percent factors and the smaller-of rule are the printed 2025 Schedule D arithmetic."),
    "8825sa": Calc(_8825SA_INPUT_LINES, _form8825sa, page=None,
                   scope="Figures line 31 total expenses for each column 1-4 (screen columns A-D) from rows 1-20 and 30 typed on the screen."),
    "1120ssd": Calc(_1120SSD_INPUT_LINES, _form1120ssd,
                    (Question("schedule_b_line8", "Schedule B line 8 (only when Part III built-in gains applies)"),),
                    page=None, scope="Figures column (h) gain or loss for lines 1a-3 and 8a-10, the line 7 and line 15 totals, and Part III lines 18, 20-23 with the reviewed Schedule B line 8 answer. Lines 4-6 and 11-14 stay typed."),
    "1040sr": Calc(tuple(f"cb{n}" for n in range(1, 10)) + ("13a", "13b", "14", "21"), _form1040sr,
                   (Question("part1_box", "Part I box if it is not ticked on the screen (1 through 9)", "choice", tuple(str(n) for n in range(1, 10))),
                    Question("taxable_disability_income", "Line 11: your taxable disability income (boxes 2, 4, 5 or 9)"),
                    Question("spouse_taxable_disability_income", "Line 11: your spouse's taxable disability income (box 5, or the under-65 spouse in box 6)")),
                   page=None, scope="Figures Part III lines 10-22 from the Part I box, line 13a, 13b, 14 (AGI) and 21 (Credit Limit Worksheet amount) typed on the screen, plus the disability income facts. The credit flows to Schedule 3 line 6d."),
    "1040es": Calc(_ES_INPUT_LINES, _form1040es,
                   (Question("filing_status", "Filing status for the 2025 tax rate schedule", "choice", ("single", "mfj", "mfs", "hoh", "qss")),
                    Question("has_preferential_income", "Qualified dividends, net capital gain or a foreign exclusion applies on line 4?", "yesno"),
                    Question("farmer_or_fisherman", "At least two-thirds of gross income is from farming or fishing?", "yesno"),
                    Question("line4_tax", "Reviewed line 4 tax figure (only when line 4 has preferential income or a foreign exclusion)"),
                    Question("prior_year_tax", "2024 tax on line 12b (leave blank if there was no 2024 return or a short 2024 year)"),
                    Question("prior_year_agi", "2024 AGI for the 110% prior-year safe harbor check"),
                    Question("prior_year_overpayment_applied", "2024 overpayment applied to the first 2025 installment (line 15)"),
                    Question("other_line16_taxes", "Other taxes you expect to include on Form 1040 line 16 (part of line 6)")),
                   page=8, scope="Figures lines 1-15 of the 2025 Estimated Tax Worksheet. Pub. 505 Worksheets 2-5/2-6 need a reviewed line 4 tax answer; the annualized income method and more than the first overpayment installment stay manual."),
    "1040s1a": Calc(_S1A_INPUT_LINES, _form1040s1a,
                    (Question("filing_status", "Filing status for the Schedule 1-A thresholds", "choice", ("single", "mfj", "mfs", "hoh", "qss")),
                     Question("senior_self_eligible", "Line 36a: valid SSN and born before January 2, 1961?", "yesno"),
                     Question("senior_spouse_eligible", "Line 36b: spouse has a valid SSN and was born before January 2, 1961?", "yesno")),
                    page=None, scope="Figures lines 1-38 of Schedule 1-A from the screen entries and the reviewed eligibility facts. Line 4c uses the larger of 4a and 4b unless 4c is typed on the screen."),
    "1040sh": Calc(_SH_INPUT_LINES, _form1040sh,
                   (Question("line_a", "Line A: paid any one household employee cash wages of $2,800 or more?", "yesno"),
                    Question("line_b", "Line B: withheld federal income tax for a household employee?", "yesno"),
                    Question("line_c", "Line C: paid total cash wages of $1,000 or more in any quarter?", "yesno"),
                    Question("line9", "Line 9: paid total cash wages of $1,000 or more in any quarter?", "yesno"),
                    Question("line10", "Line 10: paid unemployment contributions to only one state?", "yesno"),
                    Question("line11", "Line 11: paid all state unemployment contributions by April 15, 2026?", "yesno"),
                    Question("line12", "Line 12: were all FUTA-taxable wages also taxable for state unemployment tax?", "yesno"),
                    Question("line27_required_1040", "Line 27: are you required to file Form 1040?", "yesno"),
                    Question("section_a_state", "Section A line 13: two-letter state code", "text"),
                    Question("state_rows", "Section B line 17 rows as JSON list (state, wages, rate, contributions)", "text"),
                    Question("late_contributions", "Worksheet 1: state contributions paid after the Form 1040 due date", "money"),
                    Question("credit_reduction_rows", "Worksheet 2 rows as JSON list (state, futa_wages)", "text")),
                   page=None, scope="Figures Schedule H lines 1-27. Section A uses line 13-15; Section B needs the line 17 state rows as JSON. Worksheet 2 covers credit-reduction states. Line 17 rows and the worksheets are review workpapers only."),
    "1040sj": Calc(_SJ_INPUT_LINES, _form1040sj,
                   (Question("filing_status", "Filing status for the 2022-2025 tax rate schedules", "choice", ("single", "mfj", "mfs", "hoh", "qss")),
                    Question("year_facts", "2022-2025 Schedule D Tax Worksheet facts as JSON object keyed by year (qualified_dividends, schedule_d_15, schedule_d_16, schedule_d_18, schedule_d_19, optional form_4952_4g, form_4952_4e, form_2555)", "text")),
                   page=None, scope="Figures Schedule J lines 1-23 using the printed 2022-2025 rate schedules. Prior-year lines 5, 9, 13, 19, 20 and 21 are reviewed entries. When line 2b or 2c is more than zero, year_facts is required for 2022-2025 and the Schedule D Tax Worksheet path is used, with one third of lines 2b and 2c allocated to each base year and the prior-year rate schedules."),
    "1040sei": Calc(_SEI_INPUT_LINES, _form1040sei,
                   tuple(Question(f"child_{n}_{fact}", f"Child {n}: {label}?", "yesno")
                         for n in (1, 2, 3)
                         for fact, label in (("younger", "younger than you (or your spouse if filing jointly)"),
                                             ("student", "under age 24 at the end of 2025 and a student"),
                                             ("disabled", "permanently and totally disabled during any part of 2025"))),
                   page=1, scope="Figures the lines 4a/4b check boxes for each child row from the four year-of-birth digits and the reviewed younger/student/disabled answers. The EIC amount itself stays on Form 1040 line 27a."),
    "1040v": Calc(("3",), _form1040v,
                  (Question("amount_due", "Form 1040 line 37 amount due (used only when line 3 is blank)"),),
                  page=1, scope="Validates and formats line 3. Uses the reviewed Form 1040 line 37 amount only when line 3 is blank."),
    "1045": Calc(_1045_INPUT_LINES, _form1045,
                 (Question("claimant", "Who can file: individual, estate or trust (leave blank to skip the eligibility check)", "choice", ("individual", "estate", "trust")),
                  Question("loss_year_end", "End of the loss year (YYYY-MM-DD)"),
                  Question("filing_date", "Form 1045 filing date (YYYY-MM-DD)"),
                  Question("original_return_filing_date", "2025 income tax return filing date (YYYY-MM-DD)"),
                  Question("nol_kind", "NOL type", "choice", ("farming", "insurance", "none")),
                  Question("section_965_year", "Section 965 year in the carryback period?", "yesno"),
                  Question("year_1_label", "Year 1 label (for example 2023)", "text"),
                  Question("year_2_label", "Year 2 label", "text"),
                  Question("year_3_label", "Year 3 label", "text"),
                  Question("direct_deposit_routing", "Line 34a routing number", "text"),
                  Question("direct_deposit_account", "Line 34c account number", "text"),
                  Question("direct_deposit_type", "Line 34b account type", "choice", ("checking", "savings")),
                  Question("letter_detail", "Reviewed letter/attachment workpaper as JSON object (attachments, details, optional claimant)", "text")),
                 page=None, scope="Figures lines 1-32 and 33 from the lettered claim lines 1a-1c, per-year before/after columns and line 33. Optional answers run the eligibility gate, direct deposit fields and lettered attachment workpaper; no filing-readiness claim."),
    "1139": Calc(_1139_INPUT_LINES, _form1139,
                 (Question("entity_type", "Entity type (leave blank to skip the eligibility check)", "choice", ("corporation", "s_corporation")),
                  Question("loss_year_end", "End of the loss year (YYYY-MM-DD)"),
                  Question("filing_date", "Form 1139 filing date (YYYY-MM-DD)"),
                  Question("original_return_filing_date", "Income tax return filing date (YYYY-MM-DD)"),
                  Question("nol_kind", "NOL type", "choice", ("farming", "insurance", "none")),
                  Question("section_965_year", "Section 965 year in the carryback period?", "yesno"),
                  Question("year_1_label", "Year 1 label (for example 2024)", "text"),
                  Question("year_2_label", "Year 2 label", "text"),
                  Question("year_3_label", "Year 3 label", "text"),
                  Question("direct_deposit_routing", "Line 30a routing number", "text"),
                  Question("direct_deposit_account", "Line 30c account number", "text"),
                  Question("direct_deposit_type", "Line 30b account type", "choice", ("checking", "savings")),
                  Question("letter_detail", "Reviewed letter/attachment workpaper as JSON object (attachments, details)", "text")),
                 page=None, scope="Figures lines 1-28 and 29 from the lettered claim lines 1a-1d, per-year before/after columns and line 29. Optional answers run the eligibility gate, direct deposit fields and lettered attachment workpaper; no filing-readiness claim."),
    "1120sn": Calc(_SN_INPUT_LINES, _form1120sn,
                   (Question("line_1a", "Line 1a: any foreign disregarded entity or foreign branch?", "yesno"),
                    Question("line_3", "Line 3: at least a 10% interest in another foreign partnership?", "yesno"),
                    Question("line_5", "Line 5: distribution from, grantor of, or transferor to a foreign trust?", "yesno"),
                    Question("line_6a", "Line 6a: foreign financial account interest or signature authority?", "yesno"),
                    Question("line_7a", "Line 7a: claiming the extraterritorial income exclusion?", "yesno"),
                    Question("line_8", "Line 8: specified domestic entity required to file Form 8938?", "yesno")),
                   page=None, scope="Checks Schedule N page 1 answers, counts and line 7c, and lists the forms or statements the answers call for. Counts and the country use the page 1 text boxes. The schedule is required when any answer is Yes or any count or line 7c is more than zero."),
    "1040s": Calc(_1040S_INPUT_LINES, _form1040s, page=None,
                   scope="Figures Form 1040-SR lines 9, 11a, 14, 15, 18, 21, 22, 24, 32, 33, 34 and 37 from the lines typed on pages 1-3. All 24 inputs are read; blank screen lines count as zero. Tax lines and payments stay as typed."),
    "8889": Calc(_8889_INPUT_LINES, _form8889,
                 (Question("months", "Coverage on the first day of each month, January to December, as 12 comma-separated words (self, family, none, medicare)", "text"),
                  Question("age_55_or_older", "Were you age 55 or older at the end of 2025?", "yesno"),
                  Question("married", "Were you married at the end of 2025?", "yesno"),
                  Question("dependent", "Can you be claimed as a dependent on someone else's return?", "yesno"),
                  Question("spouse_separate_hsa_family", "Do you and your spouse each have separate HSAs with family coverage?", "yesno"),
                  Question("line6_share", "Line 6 spouse share (only when the separate-HSA split is typed instead of the equal split)"),
                  Question("excepted_distributions", "Line 16 distributions that meet an exception to the 20% additional tax (line 17a)")),
                 scope="Figures Form 8889 Parts I-III from lines 2, 4, 9, 10, 14a, 14b, 15, 18 and 19 and the twelve reviewed monthly coverage entries. The line 1 check box and line 17a stay on the screen as typed."),
    "8993": Calc(_8993_INPUT_LINES, _form8993,
                 (Question("qbai", "Line 7a: reviewed qualified business asset investment (QBAI)"),
                  Question("partnership_qbai", "Line 7b: reviewed partnership QBAI"),
                  Question("section78_gilti_grossup", "Line 29: reviewed section 78 GILTI gross-up")),
                 scope="Figures Form 8993 lines 1-29 from the columns typed on the screen and the reviewed QBAI and section 78 gross-up answers. The source allocations remain reviewed workpaper inputs."),
    "7203": Calc(_7203_INPUT_LINES, _form7203,
                 (Question("k1", "Schedule K-1 (Form 1120-S) boxes as JSON (boxes 1-12 and 16; boxes 10, 12 and 16 keyed by code)", "text"),
                  Question("loans", "Shareholder loans as a JSON list of rows (loan_id, kind, 16, 17, 19, 21); at most three loans", "text"),
                  Question("carryover", "Part III line 35-46 carryover amounts as a JSON object", "text")),
                 page=None, scope="Figures Form 7203 Part I lines 1-15, Part II lines 16-34 for up to three loans (columns a-c and total d), and Part III lines 35-47 from the screen lines, K-1 boxes, loan rows and carryover. Line 25 ratios stay manual."),
    "8611": Calc(_8611_INPUT_LINES, _form8611,
                 (Question("building_id", "Building identifier from the workpaper (not printed on Form 8611)", "text"),
                  Question("recapture_year", "Recapture year of the compliance period (2 through 15)", "choice", tuple(str(n) for n in range(2, 16))),
                  Question("recapture_tax_year", "Calendar tax year of the recapture return"),
                  Question("prior_qualified_basis", "Reviewed prior-year qualified basis"),
                  Question("current_qualified_basis", "Reviewed current-year qualified basis"),
                  Question("post_first_year_additions", "Reviewed post-first-year additions to qualified basis"),
                  Question("taxable_disposition", "Was the building disposed of in a taxable transaction?", "yesno"),
                  Question("set_aside_breached", "Was the minimum set-aside breached?", "yesno"),
                  Question("tax_exempt_bond", "Is the building financed in whole or part with tax-exempt bonds?", "yesno"),
                  Question("prior_recapture", "Reviewed prior recapture on the building"),
                  Question("unused_credits", "Reviewed unused credits"),
                  Question("unused_basis_addition_credits", "Reviewed unused basis-addition credits"),
                  Question("interest_vintages", "Interest-vintage workpaper rows as a JSON list (blank for manual line 11 interest)", "text")),
                 scope="Figures Form 8611 lines 1-3 and 5, 7, 9-15 from lines 1, 2 and 11 and the reviewed building workpaper answers. Lines 4 and 6 are split across two boxes and stay manual; line 8 flow-through recapture and lines 16-17 (section 42(j)(5) partnerships) stay manual."),
    "4137": Calc(_4137_INPUT_LINES, _form4137,
                 (Question("government_tips_145_only", "Tips received as a federal employee in 2025 on which only the 1.45% Medicare tax was withheld (subtracted from line 6 for the line 10 comparison only)"),),
                 scope="Figures lines 2-13 from the line 1 employer rows (columns (c) and (d)) and lines 5 and 8. Row text stays on the screen."),
    "8919": Calc(_8919_INPUT_LINES, _form8919,
                 (Question("form4137_line10", "Form 4137 line 10, if Form 4137 is also filed (line 8 subtraction)"),),
                 scope="Figures lines 6 and 8-13 from the line 1 firm rows and line 8. Reason codes A, C, G and H and the 1099 check box are checked by the Form 8919 module."),
    "8959": Calc(_8959_INPUT_LINES, _form8959,
                 (Question("filing_status", "Filing status for the line 5, 9 and 15 thresholds", "choice", ("single", "mfj", "mfs", "hoh", "qss")),),
                 scope="Figures Form 8959 lines 1-24 from source lines 1, 2, 3, 8, 14, 19 and 23 and the reviewed filing status."),
    "4868": Calc(_4868_INPUT_LINES, _form4868,
                 (Question("tax_year_end", "Fiscal year ending date as YYYY-MM-DD (blank for calendar year 2025)", "text"),
                  Question("payment_confirmation", "Electronic payment confirmation number, if paid electronically", "text")),
                 scope="Figures line 6 from lines 4, 5 and 7. Line 7 stays as typed. The line 8 and 9 boxes come from the screen; the due dates and confirmation number are returned for review."),
    "2441": Calc(_2441_INPUT_LINES, _form2441,
                 (Question("married_filing_jointly", "Are you filing jointly?", "yesno"),
                  Question("married_filing_separately", "Are you filing separately? (the lines 19-21 rules are not built)", "yesno"),
                  Question("sole_prop_partnership", "Part III line 22: is any amount on line 12 or 13 from a sole proprietorship or partnership?", "yesno")),
                 page=None, scope="Figures Part II lines 3, 6, 8 and 9a-11 from the line 2 person rows and lines 4, 5, 7, 9b and 10, and Part III lines 15, 17 and 20-31 when benefits are entered. Line 30 is the line 30 entry, or the sum of the line 2 expenses when blank. Provider and person names, SSNs and check boxes stay as typed."),
    "1040ss": Calc(_1040SS_INPUT_LINES, _form1040ss,
                   (Question("filing_status", "Filing status", "choice", ("single", "mfj", "mfs", "hoh", "qss")),
                    Question("qualifying_children", "Qualifying children for the additional child tax credit (count)"),
                    Question("other_dependents", "Other dependents (count)"),
                    Question("modified_agi", "Modified AGI (line II-3)"),
                    Question("puerto_rico_resident", "Puerto Rico resident?", "yesno")),
                   scope="Figures Form 1040-SS lines from the Part I and Part II entries."),
    "1041es": Calc(_1041ES_INPUT_LINES, _form1041es,
                   (Question("entity", "Entity type", "choice", ("estate", "simple-trust", "trust")),
                    Question("capital_gain_tax", "Capital gain tax (line 5)"),
                    Question("has_capital_gain", "Has a capital gain?", "yesno"),
                    Question("prior_year_tax", "Prior-year tax"),
                    Question("prior_year_agi", "Prior-year AGI"),
                    Question("farmer_or_fisherman", "Farmer or fisherman?", "yesno")),
                   scope="Figures the Form 1041-ES estimated tax and required annual payment."),
    "1041n": Calc(_1041N_INPUT_LINES, _form1041n,
                   (Question("distributes_all_income", "Distributes all income?", "yesno"),
                    Question("capital", "Schedule D lines 1-9 (JSON)"),
                    Question("credits", "Credits"),
                    Question("payments", "Payments")),
                   scope="Figures Form 1041-N annualized tax and Schedule K."),
    "8960": Calc(_8960_INPUT_LINES, _form8960,
                 (Question("status", "Filing status", "choice", ("single", "mfj", "mfs", "hoh", "qss")),
                  Question("year", "Tax year")),
                 scope="Figures Form 8960 net investment income tax."),
    "8814": Calc(_8814_INPUT_LINES, _form8814,
                 (Question("more_than_one_form", "More than one Form 8814 attached?", "yesno"),),
                 scope="Figures Form 8814 child income election lines 1a-15."),
    "8936": Calc(_8936_INPUT_LINES, _form8936,
                 (Question("filing_status_2024", "2024 filing status", "choice", ("single", "mfj", "mfs", "hoh", "qss")),),
                 scope="Figures Form 8936 clean vehicle credit."),
    "8801": Calc(_8801_INPUT_LINES, _form8801,
                 (Question("status_2024", "2024 filing status", "choice", ("single", "mfj", "mfs", "hoh", "qss")),
                  Question("part3_required", "Part III required?", "yesno"),
                  Question("form_1040nr", "Form 1040-NR?", "yesno")),
                 scope="Figures Form 8801 prior-year minimum tax credit."),
    "8829": Calc(_8829_INPUT_LINES, _form8829,
                 scope="Figures Form 8829 home office deduction."),
    "8606": Calc(_8606_INPUT_LINES, _form8606,
                 (Question("tax_year", "Tax year"),),
                 scope="Figures Form 8606 Part III lines 19-25c."),
    "8824": Calc(_8824_INPUT_LINES, _form8824,
                 (Question("line22_character", "Line 22 character", "choice", ("1231", "capital")),),
                 scope="Figures Form 8824 Part III like-kind exchange."),
    "1042": Calc(_1042_INPUT_LINES, _form1042,
                 (Question("chapter3_months", "Chapter 3 months (JSON list)"),
                  Question("chapter4_months", "Chapter 4 months (JSON list)"),
                  Question("procurement_payments", "Procurement payments"),
                  Question("variance_explanation", "Variance explanation", "text")),
                 scope="Figures Form 1042 totals and balance due or overpayment."),
    "1041": Calc(_1041_INPUT_LINES, _form1041,
                 (Question("filing_status", "Filing status", "choice", ("single", "mfj", "mfs", "hoh", "qss")),),
                 scope="Figures Form 1041 information return, balance sheet and Schedule D worksheets."),
    "8582": Calc(_8582_INPUT_LINES, _form8582,
                 (Question("filing_status", "Filing status", "choice", ("single", "mfj", "mfs", "hoh", "qss")),
                  Question("lived_with_spouse", "Lived with spouse all year?", "yesno"),
                  Question("tax_year", "Tax year")),
                 scope="Figures Form 8582 passive activity loss limitation."),
    "8582cr": Calc(_8582CR_INPUT_LINES, _form8582cr,
                   (Question("filing_status", "Filing status", "choice", ("single", "mfj", "mfs", "hoh", "qss")),
                    Question("lived_with_spouse", "Lived with spouse all year?", "yesno")),
                   scope="Figures Form 8582-CR passive activity credit limitation."),
    "8911": Calc(_8911_INPUT_LINES, _form8911,
                 scope="Figures Form 8911 alternative fuel vehicle refueling property credit."),
    "8864": Calc(_8864_INPUT_LINES, _form8864,
                 (Question("cooperative_estate_or_trust", "Cooperative, estate or trust?", "yesno"),),
                 scope="Figures Form 8864 biodiesel and renewable diesel fuels credit."),
    "8396": Calc(_8396_INPUT_LINES, _form8396,
                 scope="Figures Form 8396 mortgage interest credit."),
    "8615": Calc(_8615_INPUT_LINES, _form8615,
                 (Question("parent_status", "Parent filing status", "choice", ("single", "mfj", "mfs", "hoh", "qss")),
                  Question("child_status", "Child filing status", "choice", ("single", "mfj", "mfs", "hoh", "qss"))),
                 scope="Figures Form 8615 kiddie tax."),
    "6252": Calc(_6252_INPUT_LINES, _form6252,
                 (Question("kind", "Kind of sale", "choice", ("capital_short", "capital_long", "business_long", "business_short_or_ordinary")),),
                 scope="Figures Form 6252 installment sale income."),
    "461": Calc(_461_INPUT_LINES, _form461,
                (Question("filing_status", "Filing status", "choice", ("single", "mfj", "mfs", "hoh", "qss")),),
                scope="Figures Form 461 excess business loss."),
    "990": Calc(_990_INPUT_LINES, _form990,
                scope="Figures Form 990 Schedule O explanations."),
    "990ez": Calc((), _ncx.form990ez_adapter,
        (Question("part1", "Part I inputs (JSON object: lines 1-4, 5a-5b, 6a-6d, 7a-7c, 8, 10-16, 20)", "text"),
         Question("beginning", "Part II column (A) beginning-of-year lines 22, 23, 24 and 26 (JSON object)", "text"),
         Question("end", "Part II column (B) end-of-year lines 22, 23, 24 and 26 (JSON object)", "text"),
         Question("program_expenses", "Part III lines 28a, 29a, 30a and 31a (JSON object, optional)", "text")),
        page=None, scope="Figures Form 990-EZ Part I, both columns of Part II and Part III line 32 from structured answers; Parts IV-VI and schedules stay separate."),
    "1041si": Calc(_1041SI_INPUT_LINES, _form1041si,
                   scope="Figures Form 1041 ESBT S-portion worksheet."),
    "1041sj": Calc(_1041SJ_INPUT_LINES, _form1041sj,
                   scope="Figures Form 1041 Schedule J Part I."),
}

# Niche federal 2025 adapters (imports at top; engines load only when run).

CALCS.update({
    "706": Calc((), _nce.form706,
        (Question("gross_estate", "Form 706 gross estate schedules (JSON object)", "text"),
         Question("deductions", "Form 706 deduction schedules j/k/l/o (JSON object)", "text"),
         Question("part5_items", "Form 706 Part V items 10/18/23 (JSON object)", "text"),
         Question("part2", "Form 706 Part II reviewed entries (JSON object)", "text"),
         Question("exclusions", "Optional exclusions (JSON object)", "text"),
         Question("schedule_m", "Optional Schedule M inputs (JSON object)", "text"),
         Question("schedule_u", "Optional Schedule U inputs (JSON object)", "text"),
         Question("schedule_r", "Optional Schedule R inputs (JSON object)", "text"),
         Question("schedule_q", "Optional Schedule Q inputs (JSON object)", "text")),
        page=1, scope="Assembles the reviewed 2025 Form 706 from the existing schedule engines; page 1 places Part II lines 1-12, lines 13-23a stay in the result."),
    "706gsd": Calc(("8",), _nce.form706gsd,
        (Question("distributions", "Distributions from Forms 706-GS(D-1) (JSON list)", "text"),
         Question("expenses", "Total allowable expenses used to figure line 4"),
         Question("payment_7004", "Payment made with Form 7004 (line 8)"),
         Question("whole_dollars", "Whole-dollar rounding on line 4?", "yesno")),
        scope="Figures lines 3-10a of Form 706-GS(D) from the reviewed distribution list; line 8 is also read from the screen."),
    "706gsd1": Calc((), _nce.form706gsd1,
        (Question("items", "Distributions to skip persons (JSON list)", "text"),
         Question("nonexplicit_trust", "Nonexplicit trust? (line 4)", "yesno"),
         Question("contributed_since_last", "Contribution since last filing? (line 5)", "yesno"),
         Question("contributions_not_included", "Contribution not included in ratio? (line 6)", "yesno"),
         Question("deemed_allocation", "Deemed allocation? (line 7)", "yesno")),
        scope="Figures Form 706-GS(D-1) columns (d) and (f) and the attachment list from the reviewed item list."),
    "706gst": Calc(("8",), _nce.form706gst,
        (Question("termination_date", "Termination date (YYYY-MM-DD)", "text"),
         Question("value_items", "Schedule A Part I line 7 property items (JSON list)", "text"),
         Question("general_expenses", "Schedule A Part II line 11 expense items (JSON list)", "text"),
         Question("specific_expenses", "Schedule A Part III line 17 expense items (JSON list)", "text"),
         Question("allocation_percent", "Part II line 15 allocation percentage"),
         Question("inclusion_ratio", "Part IV line 25 inclusion ratio (three decimals)"),
         Question("payments", "Payment made with Form 7004 (line 8)"),
         Question("additional_schedules", "Number of additional Schedules A (nonzero refuses)")),
        scope="Figures one Schedule A of Form 706-GS(T); page 1 places lines 6a1, 7, 8, 9 and 10a, and the remaining Schedule A lines stay in the result."),
    "706na": Calc(("2", "9", "10", "11", "14", "16"), _nce.form706na,
        (Question("date_of_death", "Date of death (YYYY-MM-DD)", "text"),
         Question("us_gross_estate", "U.S. gross estate"),
         Question("outside_gross_estate", "Outside gross estate"),
         Question("expenses", "Expenses, debts and losses"),
         Question("charitable_marital", "Charitable and marital deduction"),
         Question("state_death_tax_paid", "State death taxes paid"),
         Question("assets_subject_to_state_tax", "Assets subject to state death tax"),
         Question("specific_exemption", "Specific exemption"),
         Question("territory_citizen", "Section 2209 U.S. territory citizen?", "yesno"),
         Question("credit_used_on_gifts", "Credit used against gift tax"),
         Question("part2", "Part II credits (JSON object)", "text")),
        scope="Figures Part II lines 1-18a and Part IV from Form 706-NA; page 1 places Part II and Part IV stays in the result; screen lines 2, 9, 10, 11, 14 and 16 are also read."),
    "706sr": Calc(("1", "2", "3", "6"), _nce.form706sr,
        (Question("part2", "Part II inputs (JSON object)", "text"),
         Question("part3", "Part III inputs (JSON object)", "text"),
         Question("trust_allocations", "Part I line 9 column D allocations (JSON list)", "text")),
        scope="Figures Part I lines 4-11 from the reviewed Part II and Part III inputs; lines 1, 2, 3 and 6 are also read from the screen."),
    "709": Calc(("8", "10", "13", "18"), _nce.form709,
        (Question("gifts", "Gifts listed on Schedule A (JSON list)", "text"),
         Question("tax_year", "Tax year (2025 default; 2024 uses the pinned 2024 rules)", "choice", ("2025", "2024")),
         Question("split_eligibility", "Split-gift eligibility facts (JSON object, optional)", "text"),
         Question("prior_periods", "Prior periods for Schedule B (JSON list, optional)", "text"),
         Question("basic_exclusion", "Basic exclusion amount (optional)"),
         Question("dsue_spouses", "DSUE spouse allocations (JSON list, optional)", "text"),
         Question("restored_exclusion", "Restored exclusion (optional)"),
         Question("gst", "Schedule D GST inputs (JSON object, optional)", "text")),
        scope="Assembles Form 709 Part II lines 1-19 from the reviewed gift list and existing Schedule A-D engines; lines 8, 10, 13 and 18 are also read from the screen."),
    "709na": Calc(("2", "7", "8", "13"), _nce.form709na,
        (Question("gifts", "Gifts subject to U.S. gift tax (JSON list)", "text"),
         Question("tax_year", "Tax year (2025 default; 2024 uses the pinned 2024 rules)", "choice", ("2025", "2024"))),
        scope="Figures Form 709-NA Schedule A Part 4 and Part II lines 1-15a; lines 2, 7, 8 and 13 are also read from the screen. Tax year 2024 and 2025 are built."),
    "1041qft": Calc(("1a", "1b", "2a", "2b", "3", "4", "6", "7", "8", "9", "13", "15", "17", "18"), _nce.form1041qft,
        (Question("trusts", "QFT trust lines (JSON list, optional)", "text"),
         Question("name", "QFT name for a single-trust screen entry (optional)", "text"),
         Question("credited_to_next_year", "Line 21a amount credited to 2026")),
        scope="Figures Form 1041-QFT Part II lines 1a-21b from the screen lines or a composite trust list; line 21a is answers-only because it is not mapped."),
    "1041sd": Calc(("4", "5", "6", "11", "12", "13", "14", "15"), _nce.form1041sd,
        (Question("short_rows", "Part I transaction rows (JSON object, optional)", "text"),
         Question("long_rows", "Part II transaction rows (JSON object, optional)", "text"),
         Question("beneficiaries_17", "Line 17 column (1) beneficiary share"),
         Question("beneficiaries_18a", "Line 18a column (1) beneficiary share"),
         Question("unrecaptured_1250", "Line 18b columns 1 and 2 (JSON object)", "text"),
         Question("rate_28_gain", "Line 18c columns 1 and 2 (JSON object)", "text"),
         Question("part_v", "Part V inputs (JSON object, optional)", "text"),
         Question("carryover", "Capital Loss Carryover Worksheet inputs (JSON object, optional)", "text")),
        page=None, scope="Figures Schedule D (Form 1041) Parts I-IV and optional Part V and carryover worksheet; screen lines 4-6 and 11-15 are also read."),
    "1041sk1": Calc((), _nce.form1041sk1,
        (Question("beneficiaries", "Beneficiary distribution list (JSON list)", "text"),
         Question("classes", "DNI classes (JSON object)", "text"),
         Question("schedule_b_result", "Schedule B result (JSON object)", "text"),
         Question("schedule_b", "Or Schedule B input set (JSON object)", "text"),
         Question("charitable_deduction_in_dni", "Charitable deduction in DNI (optional)"),
         Question("schedule_g_line11", "Schedule G line 11 (optional)"),
         Question("line12", "Line 12 inputs (JSON object, optional)", "text")),
        scope="Figures Schedule K-1 (Form 1041) beneficiary boxes from Schedule B and DNI class inputs; the screen has positional fields only, so results stay structured."),
    "1041t": Calc(("1",), _nce.form1041t,
        (Question("estimated_payments_made", "Estimated tax payments made"),
         Question("beneficiaries", "Beneficiary allocations (JSON list)", "text"),
         Question("allocated_total", "Line 1 allocated total when the screen line is blank")),
        scope="Figures Form 1041-T lines 3 and 4 and allocates the estimated payments among beneficiaries; line 1 is also read from the screen."),
})

_E = _ncx.ENTRY_LINES
CALCS.update({
    "990": Calc(_E["990"], _ncx.form990_adapter,
        (Question("revenue", "Part VIII revenue lines (JSON object)", "text"),
         Question("expenses", "Part IX expense lines (JSON object)", "text"),
         Question("beginning", "Part X beginning balance sheet (JSON object)", "text"),
         Question("end", "Part X end balance sheet (JSON object)", "text"),
         Question("net_assets_style", "Net assets presentation", "choice", ("fasb", "other")),
         Question("all_columns", "Section 501(c)(3) or (c)(4): complete all Part IX columns?", "yesno")),
        page=None, scope="Figures Form 990 Parts I, VIII, IX, X and XI from structured answers; Parts III-VII, XII and Schedules A-R stay separate."),
    "990ezb": Calc(_E["990ezb"], _ncx.form990ezb_adapter,
        (Question("organization", "Organization type", "choice", ("501c3", "4947a1", "private-foundation", "527", "other")),
         Question("contributions", "Contributions (JSON array)", "text"),
         Question("meets_third_support_test", "Meets 33 1/3% support test?", "yesno"),
         Question("line_1h", "Total contributions (line 1h)")),
        page=None, scope="Figures the Schedule B (Form 990-EZ) contributors to list from answers; names are listed for named organization types."),
    "990pf": Calc(_E["990pf"], _ncx.form990pf_adapter,
        (Question("part5", "Part V inputs (JSON object)", "text"),
         Question("part9", "Part IX inputs (JSON object)", "text"),
         Question("part10", "Part X inputs (JSON object)", "text"),
         Question("part11", "Part XI inputs (JSON object)", "text")),
        page=None, scope="Figures the supplied Form 990-PF Parts V, IX, X and XI; other parts and schedules stay separate."),
    "990sa": Calc(_E["990sa"], _ncx.form990sa_adapter,
        (Question("part2", "Part II support schedule inputs (JSON object)", "text"),
         Question("part3", "Part III support schedule inputs (JSON object)", "text")),
        page=None, scope="Figures Schedule A (Form 990) Part II or Part III support tests from structured answers; Parts I, IV-VI stay separate."),
    "990sc": Calc(_E["990sc"], _ncx.form990sc_adapter,
        (Question("limits", "Part II-A limits inputs (JSON object)", "text"),
         Question("averaging", "Part II-A four-year averaging inputs (JSON object)", "text")),
        page=None, scope="Figures Schedule C (Form 990) Part II-A limits and four-year averaging; Parts I, II-B, III and IV stay separate."),
    "990sd": Calc(_E["990sd"], _ncx.form990sd_adapter,
        (Question("part5", "Part V inputs (JSON object)", "text"),
         Question("part6", "Part VI inputs (JSON object)", "text"),
         Question("part11", "Part XI inputs (JSON object)", "text"),
         Question("part12", "Part XII inputs (JSON object)", "text")),
        page=None, scope="Figures the supplied Schedule D (Form 990) Parts V, VI, XI or XII; information parts stay separate."),
    "990se": Calc(_E["990se"], _ncx.form990se_adapter,
        (Question("answers", "Yes/No answers for all Schedule E lines (JSON object)", "text"),
         Question("explanations", "Part II explanations (JSON object)", "text")),
        page=None, scope="Validates Schedule E (Form 990) Yes/No answers and Part II explanation triggers."),
    "990sf": Calc(_E["990sf"], _ncx.form990sf_adapter,
        (Question("part1", "Part I inputs (JSON object)", "text"),
         Question("part2", "Part II inputs (JSON object)", "text"),
         Question("part3", "Part III inputs (JSON object)", "text"),
         Question("part4", "Part IV answers (JSON object)", "text")),
        page=None, scope="Figures the supplied Schedule F (Form 990) Parts I-IV; Part V text stays with answers."),
    "990sg": Calc(_E["990sg"], _ncx.form990sg_adapter,
        (Question("part2", "Part II fundraising columns (JSON object)", "text"),
         Question("part3", "Part III gaming columns (JSON object)", "text")),
        page=None, scope="Figures Schedule G (Form 990) Part II fundraising or Part III gaming columns."),
    "990sh": Calc(_E["990sh"], _ncx.form990sh_adapter,
        (Question("part1_line7", "Part I line 7 rows (JSON object)", "text"),
         Question("part2", "Part II rows (JSON object)", "text"),
         Question("part3_line7", "Part III line 7 inputs (JSON object)", "text")),
        page=None, scope="Figures Schedule H (Form 990) Part I line 7, Part II or Part III line 7."),
    "990si": Calc(_E["990si"], _ncx.form990si_adapter,
        (Question("part2", "Part II recipients and tie inputs (JSON object)", "text"),
         Question("part3", "Part III assistance rows and tie inputs (JSON object)", "text")),
        page=None, scope="Figures Schedule I (Form 990) Part II or Part III totals and thresholds."),
    "990sj": Calc(_E["990sj"], _ncx.form990sj_adapter,
        (Question("part2", "Part II compensation rows (JSON object)", "text"),
         Question("part1_and_3", "Part I answers and Part III explanations (JSON object)", "text")),
        page=None, scope="Figures Schedule J (Form 990) Part II rows or validates Parts I and III answers."),
    "990sk": Calc(_E["990sk"], _ncx.form990sk_adapter,
        (Question("part2", "Part II bond proceeds inputs (JSON object)", "text"),
         Question("part3", "Part III private business use inputs (JSON object)", "text")),
        page=None, scope="Figures Schedule K (Form 990) Part II proceeds or Part III private business use percentages."),
    "990sl": Calc(_E["990sl"], _ncx.form990sl_adapter,
        (Question("schedule_l", "Parts I and II inputs (JSON object)", "text"),
         Question("part3", "Part III grants inputs (JSON object)", "text"),
         Question("part4", "Part IV persons inputs (JSON object)", "text")),
        page=None, scope="Figures the supplied Schedule L (Form 990) Parts I-IV."),
    "990sm": Calc(_E["990sm"], _ncx.form990sm_adapter,
        (Question("rows", "Schedule M rows (JSON object)", "text"),
         Question("part8_line_1g", "Form 990 Part VIII line 1g noncash amount"),
         Question("line29", "Number of Forms 8283 received", "text"),
         Question("line30a", "Holding arrangement? (line 30a)", "yesno"),
         Question("line30b_described", "Line 30b description in Part II? (optional)", "text"),
         Question("line31", "Gift acceptance policy? (line 31)", "yesno"),
         Question("line32a", "Third parties? (line 32a)", "yesno"),
         Question("line32b_described", "Line 32b description in Part II? (optional)", "text"),
         Question("line33_described", "Line 33 description in Part II? (optional)", "text")),
        page=None, scope="Figures Schedule M (Form 990) noncash contribution rows and column (c) tie."),
    "990sn": Calc(_E["990sn"], _ncx.form990sn_adapter,
        (Question("part4_line31", "Part IV line 31 (liquidation, dissolution or significant disposition)?", "yesno"),
         Question("part4_line32", "Part IV line 32 (disposition of 25% or more of assets)?", "yesno"),
         Question("part1", "Schedule N Part I (JSON object or blank)", "text"),
         Question("part2", "Schedule N Part II (JSON object or blank)", "text"),
         Question("distributed_all_assets", "Part I: all assets distributed? (blank if Part I not used)", "text"),
         Question("part10_eoy_total_assets", "Form 990 Part X end-of-year total assets"),
         Question("part10_eoy_total_liabilities", "Form 990 Part X end-of-year total liabilities")),
        page=None, scope="Validates Schedule N (Form 990) answers and Part X zero-balance tie; asset rows stay manual."),
    "990so": Calc(_E["990so"], _ncx.form990so_adapter,
        (Question("entries", "Schedule O explanations: JSON object or reference/text pairs", "text"),
         Question("required", "Required references (JSON array, optional)", "text"),
         Question("name", "Organization name (optional)", "text"),
         Question("ein", "EIN (optional)", "text"),
         Question("amended_return", "Amended return box checked?", "yesno")),
        page=None, scope="Builds Schedule O (Form 990) narrative and PDF field values from explanations."),
    "990t": Calc(_E["990t"], _ncx.form990t_adapter,
        (Question("entity", "Entity type", "choice", ("corporation", "trust")),
         Question("schedules", "Schedule A results or raw inputs (JSON array)", "text")),
        page=None, scope="Figures Form 990-T Parts I-III from Schedule A results or raw Schedule A inputs and screen lines 5a-6k."),
    "990tsa": Calc(_E["990tsa"], _ncx.form990tsa_adapter,
        (Question("part1", "Part I inputs (JSON object)", "text"),
         Question("cogs", "Part III cost of goods sold (JSON object)", "text"),
         Question("rents", "Part IV rents (JSON object)", "text"),
         Question("debt_financed", "Part V debt-financed income (JSON object)", "text"),
         Question("part2", "Part II deductions (JSON object)", "text"),
         Question("nol_carryover", "Post-2017 NOL carryover for this trade or business")),
        page=None, scope="Figures Schedule A (Form 990-T) Parts I-V from reviewed answers."),
    "4720": Calc(_E["4720"], _ncx.form4720_adapter,
        (Question("filer", "Who files?", "choice", ("organization", "person")),
         Question("schedules", "Schedules A-O inputs (JSON object)", "text"),
         Question("premiums_tax", "Part I line 8 tax on premiums (organization)"),
         Question("crt_ubti_tax", "Part I line 11 trust unrelated business income tax (organization)"),
         Question("person_shares", "Part II shares (JSON object, person filer)", "text"),
         Question("payments", "Payments")),
        page=None, scope="Figures Form 4720 initial excise taxes, Part I-III totals from supplied schedules; second-tier taxes are not computed."),
    "5227": Calc(_E["5227"], _ncx.form5227_adapter,
        (Question("kind", "Type of split-interest trust", "choice", ("lead", "annuity", "unitrust", "pooled", "other")),
         Question("income", "Additional Part I income lines (JSON object, optional)", "text"),
         Question("distributable", "Part II distributable income inputs (JSON object, section 664 only)", "text"),
         Question("principal", "Part III-A principal inputs (JSON object)", "text"),
         Question("set_aside", "Part III-B set-aside inputs (JSON object)", "text"),
         Question("balance_sheet", "Part IV balance sheet inputs (JSON object)", "text"),
         Question("annuity", "Part V annuity inputs (JSON object)", "text"),
         Question("unitrust", "Part VI unitrust inputs (JSON object)", "text"),
         Question("days", "Short tax year days", "text")),
        page=1, scope="Figures Form 5227 Parts I-VI and Schedule A Part I; use screen lines for Part I and answers for Section 664 details."),
})

CALCS.update({
    "1040nr": Calc(("1a", "1b", "1c", "1d", "1e", "1f", "1g", "1h", "1k", "2b", "3b", "4b", "5b", "7a", "8", "10",
                     "12", "13a", "13c", "17", "19", "20", "23b", "23c", "25a", "25b", "25c", "25e", "25f", "25g",
                     "26", "28", "29", "30", "31"), _nci.form1040nr,
        (Question("filing_status", "Filing status", "choice", ("single", "mfs", "qss")),
         Question("eci_split", "Effectively connected portions JSON object (taxable_interest, ordinary_dividends, ira_taxable, pensions_taxable, capital_gain, schedule1_line8)", "text"),
         Question("schedule_oi", "Optional Schedule OI result JSON (with line_1k)", "text"),
         Question("nec_inputs", "Optional Schedule NEC inputs JSON", "text"),
         Question("schedule_a_inputs", "Optional Schedule A inputs JSON {entries, other_items}", "text"),
         Question("schedule_p", "Optional Schedule P result JSON", "text"),
         Question("schedule_p_inputs", "Optional Schedule P return inputs JSON", "text"),
         Question("eci_qualified_dividends", "ECI qualified dividends", "money"),
         Question("eci_net_capital_gain", "ECI net capital gain", "money"),
         Question("line35a", "Line 35a refunded", "money"),
         Question("line36", "Line 36 applied to 2026 estimated tax", "money"),
         Question("india_student", "Eligible India student standard deduction?", "yesno")),
        page=None, scope="Figures Form 1040-NR lines 1a-1z and 9-38; ECI split and Schedule A/NEC/OI/P inputs come from answers JSON. W-2 and withholding lines remain entered separately."),
    "1040nra": Calc(("1a", "2", "3", "4", "6"), _nci.form1040nra,
        (Question("filing_status", "Filing status", "choice", ("single", "qss", "mfs")),
         Question("line11b", "Form 1040-NR line 11b", "money"),
         Question("other_items", "Line 7 items JSON list of [label, amount]", "text")),
        scope="Figures Schedule A (Form 1040-NR) lines 1a-8."),
    "1040nrn": Calc((), _nci.form1040nrn,
        (Question("rows", "Schedule NEC rows JSON {line: {a|b|c|d: amount}}", "text"),
         Question("social_security_benefits", "Total U.S. social security benefits", "money"),
         Question("capital_rows", "Line 16 capital rows JSON list", "text"),
         Question("days_in_us", "Days in the United States in 2025", "text"),
         Question("column_d_rate", "Column (d) rate as a decimal", "text"),
         Question("schedule_oi", "Schedule OI result JSON", "text"),
         Question("canada_gambling", "Canada gambling winnings/losses JSON", "text")),
        page=1, scope="Figures Schedule NEC; line 15 and line 18 print. Rows and column details are supplied as JSON."),
    "1040nro": Calc((), _nci.form1040nro,
        (Question("answers", "Schedule OI items A-M JSON object", "text"),
         Question("stays", "Stays JSON list or canada/mexico", "text"),
         Question("days_present", "Days present JSON {2023,2024,2025}", "text"),
         Question("treaty_rows", "Treaty rows JSON list", "text"),
         Question("m1", "Item M1", "yesno"), Question("m2", "Item M2", "yesno")),
        page=None, scope="Figures Schedule OI from answers JSON; the screen map has no named line fields."),
    "1040nrp": Calc((), _nci.form1040nrp,
        (Question("part1_rows", "Part I rows JSON list of {a,b,c,d1,d2,e,f}", "text"),
         Question("part2_interests", "Part II interests JSON list of line dicts", "text")),
        page=None, scope="Figures Schedule P (Form 1040-NR) Part I and Part II from answers JSON."),
    "8804": Calc((), _nci.form8804,
        (Question("request", "Reviewed Form 8804 workpaper request JSON", "text"),),
        page=None, scope="Review-only 2025 Form 8804 Part III from a reviewed workpaper request; answers use Form 8804 lines 4a-15."),
    "8804sa": Calc((), _nci.form8804sa,
        (Question("request", "Reviewed Schedule A (Form 8804) workpaper request JSON", "text"),
         Question("annualized", "Use Part V/VI annualized method?", "yesno")),
        page=None, scope="Figures Schedule A (Form 8804) lines 1-13 and 44-65, or Part V/VI when annualized is yes."),
    "8805": Calc((), _nci.form8805,
        (Question("request", "Reviewed Form 8804 workpaper request JSON", "text"),
         Question("partnership", "Partnership identity JSON", "text"),
         Question("partners", "Partner identities JSON list", "text")),
        page=None, scope="Builds each foreign partner's Form 8805 statement (Rev. November 2019) from a Form 8804 request plus identity JSON."),
    "8621": Calc(("6a", "6b", "7a", "7b", "8b", "8c", "10a", "10b", "11", "13a", "13b", "14a", "15a", "15f"), _nci.form8621,
        (Question("method", "Part to figure", "choice", ("qef", "mark_to_market", "section_1291")),
         Question("disposed", "Mark-to-market: disposed?", "yesno"),
         Question("holding_start", "Section 1291 holding start YYYY-MM-DD", "text"),
         Question("event_date", "Section 1291 event date YYYY-MM-DD", "text"),
         Question("first_pfic_year", "First PFIC year", "text"),
         Question("prior_distributions", "Preceding distributions JSON list", "text"),
         Question("foreign_taxes", "Foreign taxes by year JSON object", "text"),
         Question("interest", "Section 6621 interest by year JSON object", "text"),
         Question("value", "FMV if not entered on screen", "money"),
         Question("basis", "Basis if not entered on screen", "money"),
         Question("unreversed_inclusions", "Unreversed inclusions if not entered", "money")),
        page=None, scope="Figures Form 8621 Part III QEF, Part IV mark-to-market, or Part V section 1291 lines 15a-16f."),
    "8840": Calc((), _nci.form8840,
        (Question("days_2025", "Days present in 2025", "text"),
         Question("days_2024", "Days present in 2024", "text"),
         Question("days_2023", "Days present in 2023", "text"),
         Question("green_card_or_application", "Line 6 green card or application?", "yesno"),
         Question("foreign_tax_home", "Line 7 foreign tax home?", "yesno"),
         Question("closer_connection_reviewed", "Line 8 closer connection reviewed?", "yesno")),
        page=None, scope="Figures the Form 8840 substantial presence and closer connection result from answers."),
    "8843": Calc((), _nci.form8843,
        (Question("category", "Category", "choice", ("teacher_trainee", "student", "athlete", "medical")),
         Question("days_2025", "Days present in 2025", "text"),
         Question("excluded_days", "Days sought to be excluded", "text"),
         Question("exempt_years_prior", "Prior exempt years", "text"),
         Question("exception_met", "Exception met?", "yesno"),
         Question("applied_for_residence", "Applied for residence?", "yesno")),
        page=None, scope="Figures Form 8843 excluded days and line 8/12 consequences from answers."),
    "8854": Calc(("25",), _nci.form8854,
        (Question("expatriation_date", "Expatriation date YYYY-MM-DD", "text"),
         Question("net_tax_5_years", "Five years of net income tax JSON list", "text"),
         Question("net_worth", "Net worth (line 25 if blank on screen)", "money"),
         Question("certifies_compliance", "Certifies compliance?", "yesno"),
         Question("dual_citizen_or_minor_exception", "Dual citizen or minor exception?", "yesno")),
        page=None, scope="Figures the Form 8854 covered-expatriate test only."),
    "5471": Calc(("6a", "6b", "8a", "8b", "9", "20", "23a", "23b", "23c", "1", "2a", "2b", "8", "9a", "9b", "21", "23"), _nci.form5471,
        (Question("method", "Part to figure", "choice", ("categories", "schedule_c", "schedule_f")),
         Question("held_after", "Stock held after (%)", "text"),
         Question("held_before", "Stock held before (%)", "text"),
         Question("acquired_alone", "Stock acquired alone (%)", "text"),
         Question("control_percent", "Control percent", "text"),
         Question("officer_or_director", "Officer or director?", "yesno"),
         Question("us_person_reportable_acquisition", "U.S. person reportable acquisition?", "yesno"),
         Question("section_953c_or_became_us_person", "Section 953(c) or became U.S. person?", "yesno"),
         Question("sfc_last_day", "SFC on last day?", "yesno"),
         Question("cfc_last_day", "CFC on last day?", "yesno"),
         Question("foreign_controlled", "Foreign controlled?", "yesno"),
         Question("owns_958a_stock", "Owns section 958(a) stock?", "yesno"),
         Question("related", "Related person?", "yesno"),
         Question("entries", "Schedule lines JSON object", "text")),
        page=None, scope="Filer categories from answers; Schedule C/F arithmetic from screen lines or answers['entries']. Safe unique lines print; full results stay under schedule_c/schedule_f."),
    "8865": Calc(("4", "6", "9", "20"), _nci.form8865,
        (Question("method", "Part to figure", "choice", ("categories", "schedule_b", "schedules_m", "schedule_n")),
         Question("interest", "Interest (%)", "text"),
         Question("us_ten_percent_total", "U.S. 10% total (%)", "text"),
         Question("interest_after_contribution", "Interest after contribution (%)", "text"),
         Question("value_contributed_12_months", "Value contributed in 12 months", "money"),
         Question("direct_before", "Direct interest before (%)", "text"),
         Question("direct_after", "Direct interest after (%)", "text"),
         Question("another_category1_filer", "Another Category 1 filer?", "yesno"),
         Question("contributed_section_721", "Section 721 contribution?", "yesno"),
         Question("direct_at_last_event", "Direct interest at last event (%)", "text"),
         Question("entries", "Schedule B lines JSON object", "text"),
         Question("m1", "Schedule M-1 lines JSON object", "text"),
         Question("m2", "Schedule M-2 lines JSON object", "text"),
         Question("columns", "Schedule N columns JSON object", "text")),
        page=None, scope="Filer categories; Schedule B, M-1/M-2 or N arithmetic. Full results stay under the matching nested key; Schedule B lines print where mapped."),
    "1120f": Calc((), _nci.form1120f,
        (Question("trade_or_business", "Was there a U.S. trade or business?", "yesno"),
         Question("section_i", "Section I rows JSON", "text"),
         Question("treaty_country", "Treaty country", "text"),
         Question("income", "Section II income JSON", "text"),
         Question("deductions", "Section II deductions JSON", "text"),
         Question("dividends", "Schedule C dividends JSON", "text"),
         Question("debt_financed_deduction", "Debt-financed dividend deduction", "money"),
         Question("utility_dividends_paid_deduction", "Utility dividends paid deduction", "money"),
         Question("dividend_limit", "Limited dividends-received deduction", "money"),
         Question("nol_pre_2018", "Pre-2018 NOL carryover", "money"),
         Question("nol_post_2017", "Post-2017 NOL carryover", "money"),
         Question("tax", "Schedule J tax JSON", "text"),
         Question("camt", "Corporate alternative minimum tax", "money"),
         Question("credits", "Schedule J credits JSON", "text"),
         Question("other_taxes", "Schedule J other taxes JSON", "text"),
         Question("branch", "Section III branch JSON", "text"),
         Question("installment_1062", "Section 1062 installment", "money"),
         Question("payments", "Payments JSON", "text"),
         Question("partnership_withholding", "Withholding from Forms 8288-A/8805", "money"),
         Question("schedule_w_line_3", "Schedule W line 3", "money"),
         Question("penalty", "Estimated tax penalty", "money")),
        page=1, scope="Figures Form 1120-F page 1 lines 1-8b; Section I-III, Schedule J and Schedule W details remain in the result. All inputs are reviewed JSON answers."),
    "1120fsc": Calc((), _nci.form1120fsc,
        (Question("column_a", "Column (a) lines JSON", "text"),
         Question("column_b", "Column (b) lines JSON", "text"),
         Question("c_corporation_share", "C corporation share (0 to 1)", "text"),
         Question("nonforeign", "Nonforeign lines JSON", "text"),
         Question("payments", "Payments lines JSON", "text"),
         Question("total_tax", "Total tax", "money"),
         Question("small_fsc", "Small FSC?", "yesno"),
         Question("nontaxable_b", "Nontaxable income", "money"),
         Question("nol", "NOL deduction", "money"),
         Question("dividends_deduction", "Dividends-received deduction", "money")),
        page=1, scope="Figures Form 1120-FSC page 1 and Section II lines 16-20; page 1 lines print, Section II stays in section_ii_lines. All inputs are reviewed JSON answers."),
    "1120icd": Calc(("1", "2", "4", "6a", "6b"), _nci.form1120icd,
        (Question("method", "Part to figure", "choice", ("taxable_income", "excess_receipts", "deemed_distributions")),
         Question("export_receipts", "Qualified export receipts", "money"),
         Question("days_in_year", "Days in the tax year", "text"),
         Question("income_attributable", "Income on excess receipts", "money"),
         Question("group_share", "Group share", "money"),
         Question("entries", "Schedule J entries JSON", "text"),
         Question("taxable_income_line7", "Taxable income line 7", "money"),
         Question("excess_income", "Excess receipts income", "money"),
         Question("c_corporation_percent", "C corporation percentage", "text")),
        page=1, scope="Figures Form 1120-IC-DISC page 1 taxable income and lines 3/5/6c/7. Excess receipts and deemed distributions return JSON only; they are not written to page-1 lines."),
    "8288": Calc(("6",), _nci.form8288,
        (Question("kind", "Withholding type", "choice", ("1445a", "1445e", "1446f")),
         Question("transfer_date", "Transfer date YYYY-MM-DD", "text"),
         Question("amount_realized", "Amount subject to withholding if not on line 6", "money"),
         Question("residence_by_individuals", "Residence by individuals?", "yesno"),
         Question("entity_rate", "Entity rate", "choice", ("0.10", "0.15", "0.21")),
         Question("certificate_amount", "Certificate amount", "money")),
        page=1, scope="Figures Form 8288 withholding. Section 1445(a) lines 6-8 print where mapped; 1445(e)/1446(f) withholding stays in the result."),
})

_F = _ncc.FORM_ENTRIES
CALCS.update({
    "1120c": Calc(_F["1120c"], _ncc.form1120c,
        (Question("total_assets", "Total assets (Schedule G threshold test)"),
         Question("schedule_c", "Schedule C workpaper (JSON)"),
         Question("schedule_g", "Schedule G columns (JSON)"),
         Question("schedule_h", "Schedule H lines (JSON)"),
         Question("tax", "Schedule J tax lines (JSON)"),
         Question("credits", "Schedule J credits (JSON)"),
         Question("payments", "Payments (JSON)")),
        page=1, scope="Figures page 1 from screen lines and JSON answers; page 2 tax/refund lines remain returned but are not auto-filled on page 1."),
    "1120l": Calc(_F["1120l"], _ncc.form1120l,
        (Question("reserves", "Schedule F beginning and end reserves (JSON object)"),
         Question("dividends", "Schedule A dividends (JSON)"),
         Question("tax", "Schedule K tax lines (JSON)"),
         Question("credits", "Schedule K credits (JSON)"),
         Question("payments", "Payments (JSON)")),
        page=1, scope="Figures Form 1120-L from page 1 entries and required reserves/Schedule JSON answers."),
    "1120pc": Calc(_F["1120pc"], _ncc.form1120pc,
        (Question("election_831b", "Section 831(b) election?", "yesno"),
         Question("premiums", "Schedule A premiums (JSON object)"),
         Question("losses", "Schedule A losses (JSON object)"),
         Question("income", "Schedule A income (JSON)"),
         Question("deductions", "Schedule A deductions (JSON)"),
         Question("dividends", "Schedule C dividends (JSON)"),
         Question("interest", "Schedule E interest (JSON)"),
         Question("tax", "Page 1 tax lines (JSON)"),
         Question("credits", "Credits (JSON)"),
         Question("payments", "Payments (JSON)")),
        page=1, scope="Figures Form 1120-PC from reviewed JSON answers; page 1 mapped lines are returned."),
    "1120rei": Calc(_F["1120rei"], _ncc.form1120reit,
        (Question("source_of_income", "Source-of-income and REIT qualification answers (JSON object)"),
         Question("dividends", "Dividends paid (JSON)"),
         Question("tax", "Schedule J tax lines (JSON)"),
         Question("credits", "Schedule J credits (JSON)"),
         Question("payments", "Payments (JSON)")),
        page=1, scope="Figures Form 1120-REIT from page 1 entries and required source_of_income JSON answers."),
    "1120ric": Calc(_F["1120ric"], _ncc.form1120ric,
        (Question("ordinary_dividends", "Schedule A ordinary dividends (JSON)"),
         Question("capital_gain_dividends", "Schedule A capital gain dividends (JSON)"),
         Question("tax", "Schedule J tax lines (JSON)"),
         Question("credits", "Schedule J credits (JSON)"),
         Question("payments", "Payments (JSON)")),
        page=1, scope="Figures Form 1120-RIC from page 1 entries and Schedule A/J JSON answers."),
    "4626": Calc((), _ncc.form4626,
        (Question("determined_previously", "Already determined to be an applicable corporation?", "yesno"),
         Question("fpmg", "Part I financial statement FPMG test applies?", "yesno"),
         Question("years", "Part I preceding years (JSON list)"),
         Question("part_ii", "Part II alternative minimum tax inputs (JSON object)")),
        page=1, scope="Figures Form 4626 Part I/II through the existing engine; remaining parts stay answer-only."),
    "3468": Calc((), _ncc.form3468,
        (Question("part_ii", "Part II entries (JSON object)"),
         Question("manufacturing", "Parts III/IV manufacturing credit answers (JSON)"),
         Question("facility", "Part V/VI facility credit answers (JSON)"),
         Question("totals", "Part V/VI totals answers (JSON)"),
         Question("rehabilitation", "Part VII rehabilitation answers (JSON)")),
        page=2, scope="Figures requested Form 3468 sections from JSON answers; only Part II lines map automatically to page 2."),
    "4136": Calc((), _ncc.form4136,
        (Question("request", "Reviewed Form 4136 request with activities and review answers (JSON)", "text"),),
        page=1, scope="Calls form4136.compute; the Form 4136 map is positional-only, so results stay in the returned object."),
    "1118": Calc((), _ncc.form1118,
        (Question("request", "Reviewed Form 1118 Schedule A/B request (JSON)", "text"),),
        page=1, scope="Calls form1118.compute; the Form 1118 map is mostly positional, so results stay in the returned object."),
    "4970": Calc(_F["4970"], _ncc.form4970,
        (Question("throwback_distributions", "Schedule J Part IV throwback distributions (JSON list)", "text"),
         Question("taxable_income_by_year", "Reviewed taxable income by year 2020-2024 (JSON object)", "text"),
         Question("reviewed_tax_by_year", "Reviewed historical tax inputs for the middle three years (JSON object)", "text")),
        page=1, scope="Figures Form 4970 scalar lines from page 1 entries and reviewed prior-year JSON; year columns stay in year_columns."),
    "4972": Calc(_F["4972"], _ncc.form4972,
        (Question("entire_balance", "Entire balance received?", "yesno"),
         Question("rolled_over", "Any amount rolled over?", "yesno"),
         Question("born_before_1936_qualifies", "Born before January 2, 1936 (or 5-year test met)?", "yesno"),
         Question("used_before", "Form 4972 used before?", "yesno"),
         Question("use_10_year", "Use the 10-year tax option?", "yesno")),
        page=1, scope="Figures Form 4972 from page 1 entries and Part I answers; four-decimal ratio line 20 stays manual."),
    "6198": Calc((), _ncc.form6198,
        (Question("workpaper", "Reviewed Form 6198/8582 loss-limitation workpaper request (JSON)", "text"),
         Question("activity_id", "Activity ID for the Form 6198 result (when not unique)", "text")),
        page=1, scope="Extracts one activity's Form 6198 lines from loss_limitations.calculate; no filing admission."),
    "172": Calc(_F["172"], _ncc.form172,
        (Question("mode", "Mode", "choice", ("estate_trust", "individual_workpaper")),
         Question("workpaper", "Reviewed individual NOL workpaper request (JSON; individual_workpaper mode)", "text"),
         Question("charitable_deduction", "Estate/trust: Form 1041 charitable deduction added to line 1"),
         Question("income_distribution_deduction", "Estate/trust: Form 1041 income distribution deduction"),
         Question("exemption", "Estate/trust: Form 1041 exemption")),
        page=1, scope="Estate/trust Form 172 Part I from screen lines and answers; or individual NOL workpaper via individual_nol.calculate; limits disclosed in module."),
    "8082": Calc((), _ncc.form8082,
        (Question("request", "Reviewed Form 8082 BBA AAR request (JSON)", "text"),),
        page=1, scope="Calls form8082_aar.prepare; Form 8082 map is positional-only so results stay in the returned object."),
    "8282": Calc((), _ncc.form8282,
        (Question("original_received", "Date original donee received property (YYYY-MM-DD)", "text"),
         Question("disposed", "Date disposed (YYYY-MM-DD)", "text"),
         Question("charitable_deduction_property", "Charitable deduction property?", "yesno"),
         Question("value_stated_500_or_less", "Value stated $500 or less on Form 8283?", "yesno"),
         Question("consumed_for_exempt_purpose", "Consumed or distributed for exempt purpose?", "yesno")),
        page=1, scope="Answers the Form 8282 filing-requirement question; due date returned; map is positional-only."),
    "8892": Calc((), _ncc.form8892,
        (Question("gift_tax_709", "Form 709 gift tax (line 2)"),
         Question("gift_tax_709na", "Form 709-NA gift tax (line 3)"),
         Question("gst_709", "Form 709 GST tax (line 4)"),
         Question("gst_709na", "Form 709-NA GST tax (line 5)")),
        page=1, scope="Figures the Form 8892 payment total; map is positional-only."),
    "8978": Calc((), _ncc.form8978,
        (Question("request", "Reviewed Form 8978 request (JSON)", "text"),),
        page=1, scope="Calls form8978.prepare; lines 14, 16 and 18 map to page 1."),
    "706sr1": Calc(("3", "5", "7"), _nce.form706sr1,
        (Question("items", "Part II property items as JSON list of {description, value} (column (iii))", "text"),
         Question("line3", "Line 3: total from additional Parts II attached"),
         Question("property_bears_tax", "Does the property bear the GST tax? (yes uses 40% of line 8 per i706 page 52)", "yesno")),
        page=2, scope="Figures Schedule R-1 Part II lines 2-9 on page 2 from the item values and screen lines 3, 5 and 7; Part I identity fields are not computed."),
    "706sp": Calc(_nce.ENTRY_LINES["706sp"], _nce.form706sp,
        page=1, scope="Figures Schedule P (Form 706) Part III lines 10-11 from the screen lines; name, SSN, line 1 country boxes and lines 2-9 are screen inputs. A separate copy is filed for each foreign country."),
    "706spc": Calc((), _nce.form706spc,
        (Question("identity", "Part I identity fields (JSON object)", "text"),
         Question("claim_type", "Claim type: protective, partial or final", "choice", ("protective", "partial", "final")),
         Question("line7", "Line 7: total deductions claimed on Form 706"),
         Question("line8", "Line 8: additional deductions claimed"),
         Question("line9", "Line 9: total deductions claimed"),
         Question("claims", "Part II line 12 claim rows (JSON list)", "text"),
         Question("line13", "Part III line 13 prior Schedule PC/Form 843 rows (JSON list, optional)", "text")),
        scope="Records and validates Schedule PC (Form 706) protective claim fields from answers. Computes no tax."),
    "1120fm3": Calc(("4", "5a", "5b", "5c", "5d", "6", "7a", "7b", "8", "9", "w6"), _nci.form1120fm3,
        (Question("part1", "Part I lines JSON object (optional, for lines not on the screen)", "text"),
         Question("part2", "Part II detail rows JSON object (line -> {a,b,c,d,e}, including optional line 27)", "text"),
         Question("part3", "Part III detail rows JSON object (line -> {a,b,c,d,e})", "text"),
         Question("line10", "Line 10 (alternative to the screen field w6)", "money"),
         Question("form1120f_line29", "Form 1120-F page 5 line 29 (printed line 28 column (e) tie)", "money")),
        page=None, scope="Figures Part I line 11, Part II lines 25-28 and Part III line 33 from screen lines 4-9, w6 and reviewed JSON rows. Page 1 lines 4-9 and 11, Part II/III detail rows and totals write back to their mapped screen fields on pages 1-4; line 10 stays in the screen input field w6."),
    "1120lm3": Calc(("4a", "5a", "5b", "6a", "6b", "7a", "7b", "7c", "8", "9", "10a", "10b", "10c"), _form1120lm3,
        (Question("part1", "Part I lines JSON object (optional, for lines not on the screen)", "text"),
         Question("part2", "Part II detail rows JSON object (line -> {a,b,c,d}, including optional 28, 29b, 29c)", "text"),
         Question("part3", "Part III detail rows JSON object (line -> {a,b,c,d})", "text"),
         Question("form1120l_line20", "Form 1120-L page 1 line 20 (printed line 30 column (d) tie)", "money")),
        page=None, scope="Figures Part I line 11, Part II lines 26-30 and Part III line 40 from screen lines 4a-10c and reviewed JSON rows. Page 1 lines 4a-10c and 11, Part II rows/totals and Part III rows/totals write back to their mapped screen fields on pages 1-3. Mixed-group line 29a needs preparer review."),
    "1120sk2": Calc(_nck.ENTRY_LINES["1120sk2"], _nck.form1120sk2,
        (Question("part2", "Part II rows as JSON list", "text"),
         Question("part3", "Part III sections as JSON object", "text"),
         Question("part4", "Part IV distributions as JSON object", "text"),
         Question("part5", "Part V section 951 inclusions as JSON object", "text"),
         Question("part6", "Part VI PFIC as JSON object", "text"),
         Question("part7", "Part VII section 960 as JSON object", "text"),
         Question("category_code", "Category code for the FTC category income", "text")),
        page=None, scope="Figures Schedule K-2 (Form 1120-S) Parts II-VII from reviewed answer JSON; the map is positional-only. Section 951/951A/960 computations behind Parts V-VII stay reviewed inputs."),
    "1120sk3": Calc(_nck.ENTRY_LINES["1120sk3"], _nck.form1120sk3,
        (Question("shares", "Shareholders' shares as JSON object {id: {numerator, denominator}}", "text"),
         Question("part2", "Part II rows as JSON list", "text"),
         Question("part3", "Part III sections as JSON object", "text"),
         Question("part4", "Part IV distributions as JSON object", "text"),
         Question("part5", "Part V section 951 inclusions as JSON object", "text"),
         Question("part6", "Part VI PFIC as JSON object", "text"),
         Question("part7", "Part VII section 960 as JSON object", "text"),
         Question("special", "Special allocations as JSON object keyed by part (optional)", "text"),
         Question("pfic_as_to_shareholder", "PFIC yes/no answer per shareholder as JSON object (optional)", "text"),
         Question("category_code", "Category code for the FTC category income", "text")),
        page=None, scope="Figures Schedule K-2 and each shareholder's Schedule K-3 (Form 1120-S) from reviewed answer JSON; shares are required."),
    "8865sk2": Calc(_nck.ENTRY_LINES["8865sk2"], _nck.form8865sk2,
        (Question("part2", "Part II rows as JSON list", "text"),
         Question("part3", "Part III sections as JSON object", "text"),
         Question("part4", "Part IV FDII sections as JSON object", "text"),
         Question("part5", "Part V distributions as JSON object", "text"),
         Question("part6", "Part VI inclusions as JSON object", "text"),
         Question("part7", "Part VII PFIC as JSON object", "text"),
         Question("part8", "Part VIII BEAT as JSON object", "text"),
         Question("category_code", "Category code for the FTC category income", "text")),
        page=9, scope="Figures Schedule K-2 (Form 8865) Parts II-VIII from reviewed answer JSON; named page-9 lines 2a-8 are also read from the screen when present."),
    "8865sk3": Calc(_nck.ENTRY_LINES["8865sk3"], _nck.form8865sk3,
        (Question("shares", "Partners' shares as JSON object {id: {numerator, denominator}}", "text"),
         Question("part2", "Part II rows as JSON list", "text"),
         Question("part3", "Part III sections as JSON object", "text"),
         Question("part4", "Part IV FDII sections as JSON object", "text"),
         Question("part5", "Part V distributions as JSON object", "text"),
         Question("part6", "Part VI inclusions as JSON object", "text"),
         Question("part7", "Part VII PFIC as JSON object", "text"),
         Question("part8", "Part VIII BEAT as JSON object", "text"),
         Question("special", "Special allocations as JSON object keyed by part (optional)", "text"),
         Question("options", "Partner kinds, PFIC answers, partner QBAI and partner info as JSON object (optional)", "text"),
         Question("category_code", "Category code for the FTC category income", "text")),
        page=10, scope="Figures Schedule K-2 and each partner's Schedule K-3 (Form 8865) from reviewed answer JSON; shares are required."),
    "1065sk2": Calc((), _nck1065.form1065sk2,
        (Question("parts", "Schedule K-2 parts JSON object (part7 through part12)", "text"),),
        page=None, scope="Figures K-2 Part VII PFIC, Part VIII section 960 totals, Part IX BEAT, Part X foreign partner, Part XI 871(m) and Part XII QDD from reviewed JSON answers; the map is positional-only."),
    "1065sk3": Calc((), _nck1065.form1065sk3,
        (Question("parts", "Schedule K-3 parts JSON object (part5, part6, deemed_paid, part7 through part13)", "text"),),
        page=None, scope="Figures K-3 remaining Parts V-XIII from reviewed JSON answers; the map is positional-only and other K-3 parts keep their separate modules."),
})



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
