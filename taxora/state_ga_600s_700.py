"""Georgia 2025 Form 600S (S corporation) and Form 700 (partnership).

Sources (pinned in data/ga-2025-sources-sha256.json): 2025-600s.pdf (Rev. 09/11/25), 2025-700.pdf (Rev. 09/11/25), it611s.pdf (instructions).
  Income: federal total = ordinary, rental, portfolio, section 1231 and other income (guaranteed payments on Form 700); then additions and
  subtractions. Georgia net income = (total - income allocated everywhere) x gross receipts ratio (six decimals) + income allocated to Georgia.
  Schedule 1: 3 = 1 + 2; loss deduction by the 2018 and 80% rules of state_ga_form600.nol_schedule9; 6 = 3 - 4 - 5; 7 = 5.19% of 6.
  Form 600S also has the net worth tax (Schedules 2 and 3), shown in its own column of Schedule 4.
Readings: Schedule 1 line 1 is filled in only when the entity elects to pay the tax itself; income taxed to an S corporation at the federal level is
  line 2. One state without receipts typed has the ratio 1.000000.
Refused: unreviewed input, reserved lines, a loss or passive deduction without income, credits above the income tax, a balance due in one tax with an
  overpayment in the other, a credit to 2026 above the overpayment.
Entered, not computed: allocated income, line 2 of Schedule 1, passive and capital loss deduction, credits, penalties and interest.
Not built: Form 700 Schedule 4 (partner list), credit schedules 10 to 13, composite return IT-CR, 600S-CA; the IT-711 booklet was not read.
"""
from decimal import Decimal

from taxora._state_lines import Sheet, ZERO, form_lines, whole
from taxora.release_scope import require_state_package
from taxora.state_ga_form600 import RATE, RATIO, _net_worth, _pos, _ratio, _tax_due, nol_schedule9
from .diagnostics import refuse

_INCOME = ("1 Ordinary income or loss; 2 Net rental real estate income or loss; 3a Other gross rental income; 3b Other rental expenses; 4a Interest;"
           " 4b Dividends; 4c Royalties; 4d Net short-term capital gain or loss; 4e Net long-term capital gain or loss; 4f Other portfolio income or loss; ")
ENTRY_TABLES = {
    "s_income": form_lines(_INCOME + "5 Net section 1231 gain or loss; 6 Other income or loss"),
    "p_income": form_lines(_INCOME + "5 Guaranteed payments to partners; 6 Net section 1231 gain or loss; 7 Other income or loss"),
    "additions": form_lines("1 Municipal bond interest of other states; 2 Income taxes of other jurisdictions; 3 Expense of tax-exempt income;"
                            " 5 Intangible expenses and related interest; 6 Captive REIT expenses; 7 Other"),
    "subtractions": form_lines("1 Interest on United States obligations; 2 Exception to intangible expenses; 3 Exception to captive REIT expenses; 4 Other"),
    "net_worth_ratio": RATIO}
ENTRY_CAPTIONS = {"entity_election": "The entity elects to pay the tax", "additional_income": "Schedule 1 line 2: additional Georgia taxable income",
                  "additions": "Additions to federal income", "subtractions": "Subtractions from federal income",
                  "net_worth_ratio": "Schedule 2 net worth ratio (foreign corporations)"}


def _income(p, s, table, lines, losses, additions, subtractions, names, receipts, allocated):
    """Fill the income, additions, subtractions, apportionment and net income schedules named by `names`; returns Georgia net income."""
    total, add, less, ratio_, net = names
    t = Sheet(p, f"s{total}_")
    t.typed(table, "3a 3b 4a 4b 4c", "1 2 4d 4e 4f " + losses)
    t.total("3c", "3a -3b")
    a, b = Sheet(p, f"s{add}_"), Sheet(p, f"s{less}_")
    a.typed(additions, "1 2 3 5 6 7", label="addition line")
    a.total("8", "1:7")
    b.typed(subtractions, "1 2 3 4", label="subtraction line")
    b.total("5", "1:4")
    first = lines[0]
    t.total(str(first), "1 2 3c 4a 4b 4c 4d 4e 4f " + losses)
    t[f"s{total}_{first + 1}"], t[f"s{total}_{first + 3}"] = a("8"), b("5")
    t.total(str(first + 2), f"{first} {first + 1}")
    t.total(str(first + 4), f"{first + 2} -{first + 3}")
    n = Sheet(p, f"s{net}_")
    n[f"s{net}_1"] = t(str(first + 4))
    n.typed({"2": allocated[0], "6": allocated[1]}, "", "2 6")
    n.total("3", "1 -2")
    ga, everywhere = receipts
    share = Decimal(1)
    if ga is not None or everywhere is not None:
        share = _ratio("gross receipts", "" if ga is None else ga, "" if everywhere is None else everywhere)
        s.update({f"s{ratio_}_1a": _pos("receipts", ga), f"s{ratio_}_1b": _pos("receipts", everywhere), f"s{ratio_}_2": share})
    elif n("2") or n("6"):
        raise refuse('State GA 600S 700', 'n/a', f"{p}: income allocated in or out of Georgia needs the gross receipts.", f"{p}: income allocated in or out of Georgia needs the gross receipts.")
    n[f"s{net}_4"], n[f"s{net}_5"] = share, whole(n("3") * share)
    n.total("7", "5 6")
    for part in (t, a, b, n):
        s.update(part)
    return n("7")


def _tax(p, s, net_income, election, additional, older, newer, passive, loss_schedule):
    one = Sheet(p, "s1_")
    one["s1_1"] = net_income if election else ZERO
    one.typed({"2": additional}, "", "2")
    one.total("3", "1 2")
    n = nol_schedule9(current_income=int(one("3")), pre_2018_available=older, post_2017_available=newer, reviewed=True)
    if n["1"] or n["2"] < 0:
        lines = {"1": n["1"], "2": n["2"], "3": n["4"], "4": n["6"]} if loss_schedule == 9 else n        # Form 700 has one loss line
        s.update({f"s{loss_schedule}_{k}": v for k, v in lines.items()})
    one["s1_4"], one["s1_5"] = n["5"], _pos("Schedule 1 line 5", passive)
    if one("5") > max(one("3") - one("4"), ZERO):
        raise refuse('State GA 600S 700', '5', f"{p} Schedule 1 line 5 cannot be more than the income left after line 4.", f"{p} Schedule 1 line 5 cannot be more than the income left after line 4.")
    one.total("6", "3 -4 -5")
    one["s1_7"] = whole(max(one("6"), ZERO) * RATE)
    s.update(one)
    return one("7")


def compute_600s(*, s_income=None, additions=None, subtractions=None, gross_receipts_georgia=None, gross_receipts_everywhere=None,
                 allocated_everywhere="0", allocated_to_georgia="0", entity_election=False, additional_income="0", pre_2018_nol=0, post_2017_nol=0,
                 passive_capital_loss_deduction=0, capital_stock=0, paid_in_surplus=0, retained_earnings=0, foreign_corporation=False,
                 net_worth_ratio=None, payments_income=0, payments_net_worth=0, credits=0, withholding_income=0, refundable_credits_income=0,
                 interest_due=0, estimated_penalty=0, other_penalty=0, credit_to_2026=0, reviewed=False):
    require_state_package("GA")
    p = "Georgia Form 600S"
    if not reviewed:
        raise refuse('State GA 600S 700', 'n/a', f"{p} input must be reviewed.", f"{p} input must be reviewed.")
    s = {}
    net = _income(p, s, s_income, (7,), "5 6", additions, subtractions, (6, 7, 8, 9, 5), (gross_receipts_georgia, gross_receipts_everywhere),
                  (allocated_everywhere, allocated_to_georgia))
    tax = _tax(p, s, net, entity_election, additional_income, pre_2018_nol, post_2017_nol, passive_capital_loss_deduction, 10)
    worth, share = _net_worth(capital_stock, paid_in_surplus, retained_earnings, foreign_corporation, net_worth_ratio)
    due = _tax_due(tax, worth["7"], payments_income, payments_net_worth, credits, withholding_income, 0, refundable_credits_income, 0,
                   interest_due, estimated_penalty, other_penalty, credit_to_2026)
    for name, lines in (("s2", share), ("s3", worth), ("s4", due)):
        s.update({f"{name}_{k}": v for k, v in lines.items()})
    return s


def compute_700(*, p_income=None, additions=None, subtractions=None, gross_receipts_georgia=None, gross_receipts_everywhere=None,
                allocated_everywhere="0", allocated_to_georgia="0", entity_election=False, additional_income="0", post_2017_nol=0,
                passive_capital_loss_deduction=0, payments=0, credits=0, withholding=0, refundable_credits=0, interest_due=0, estimated_penalty=0,
                other_penalty=0, credit_to_2026=0, reviewed=False):
    require_state_package("GA")
    p = "Georgia Form 700"
    if not reviewed:
        raise refuse('State GA 600S 700', 'n/a', f"{p} input must be reviewed.", f"{p} input must be reviewed.")
    s = {}
    net = _income(p, s, p_income, (8,), "5 6 7", additions, subtractions, (8, 5, 6, 7, 2), (gross_receipts_georgia, gross_receipts_everywhere),
                  (allocated_everywhere, allocated_to_georgia))
    tax = _tax(p, s, net, entity_election, additional_income, 0, post_2017_nol, passive_capital_loss_deduction, 9)
    due = _tax_due(tax, ZERO, payments, 0, credits, withholding, 0, refundable_credits, 0, interest_due, estimated_penalty, other_penalty, credit_to_2026)
    s.update({"s3_" + k.removesuffix("c"): due[k] for k in ("1c", "2c", "3c", "4c", "5c", "6c", "7c", "8c", "9c", "10c", "11")})
    s["s3_12"], s["s3_13"] = due["12credit"], due["12"]
    return s
