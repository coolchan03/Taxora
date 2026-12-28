"""South Carolina 2025 SC1120 (C corporation), SC1120S (S corporation) and SC1065 (partnership).

Sources (pinned in data/sc-2025-sources-sha256.json): SC1120 (Rev. 7/2/25), SC1120S (Rev. 6/17/25), SC1065 (Rev. 6/18/25, instructions included).
  Income tax is 5% of South Carolina income; the electing entity's active trade or business income is taxed at 3% (Form I-435).
  License fee of corporations: .001 of capital and paid in surplus plus $15, at least $25.
  Multi-state businesses: allocated income is taken out, the rest is multiplied by the sales, gross receipts or special ratio, and South Carolina's
  allocated income is added back. SC1065 withholds 5% on income of nonresident partners that is not exempt.
Readings: "percentages to four digits to the right of the decimal" is a percent such as 33.3333%. Schedule K deductions are typed as positive amounts;
  they are stored negative on SC1065 because its columns are plain sums. Schedule H-2 lines 2 and 5 are Schedule F lines 8 and 7.
  An S corporation's income is all taxed to its shareholders unless another amount is typed. The SC1120 instructions posted are for 2026 and were not used.
Refused: unreviewed input, credits above the tax, license fee credit above the fee, more overpayment applied than there is, an overpayment moved
  both ways between income tax and license fee, exempt income above the partners' income.
Entered, not computed: Schedules SC1120TC and SC1040TC, Form I-435 income, interest and penalties, deferred tax interest.
Not built: annual report (Schedule D), consolidated schedules J and M, Schedules L and N, SC1120S-WH, K-1s.
"""
from decimal import Decimal

from taxora._state_lines import Sheet, ZERO, form_lines, nonneg, ratio, signed, whole
from taxora.entry_state_tables import grid, rows
from taxora.release_scope import require_state_package
from .diagnostics import refuse

RATE, ACTIVE_RATE = Decimal("0.05"), Decimal("0.03")
FEE_RATE, FEE_BASE, FEE_MINIMUM = Decimal("0.001"), Decimal(15), Decimal(25)
METHODS = ("one state", "sales", "gross receipts", "section 12-6-2310")
_ALLOCATED = (("gross", "Gross amount"), ("expenses", "Related expenses"), ("sc", "Net amount allocated to South Carolina"))
_KC = (("1", "Ordinary business income or loss"), ("2", "Net rental real estate income or loss"), ("3", "Other net rental income or loss"))
_KS = _KC + (("4", "Interest"), ("5", "Dividends"), ("6", "Royalties"), ("7", "Net short-term capital gain or loss"),
             ("8", "Net long-term capital gain or loss"), ("9", "Net section 1231 gain or loss"), ("10", "Other income or loss"),
             ("11", "Section 179 deduction"), ("12a", "Contributions"), ("12b", "Investment interest expense"),
             ("12c", "Section 59(e)(2) expenditures"), ("12d", "Other deductions"))
_KP = _KC + (("4", "Guaranteed payments"), ("5", "Interest"), ("6", "Dividends"), ("7", "Royalties"), ("8", "Net short-term capital gain or loss"),
             ("9", "Net long-term capital gain or loss"), ("10", "Net section 1231 gain or loss"), ("11", "Other income or loss"),
             ("12", "Section 179 deduction"), ("13a", "Contributions"), ("13b", "Investment interest expense"),
             ("13c", "Section 59(e)(2) expenditures"), ("13d", "Other deductions"))
ENTRY_TABLES = {
    "c_adjustments": form_lines("1 Taxes on income; 2 Federal net operating loss; 3 Other addition; 4 Other addition; 5 Other additions (schedule);"
                                " 7 Interest on United States obligations; 8 Other deduction; 9 Other deduction; 10 Other deductions (schedule)"),
    "s_adjustments": form_lines("1 Taxes on income; 2 Excess net passive income; 3 Built-in gains taxed federally; 4 Other addition; 5 Other addition;"
                                " 6 Other additions (schedule); 8 Deduction; 9 Deduction; 10 Deduction; 11 Deduction; 12 Deduction;"
                                " 13 Other deductions (schedule)"),
    "c_allocated": grid((("1", "Interest"), ("2", "Dividends"), ("3", "Rents"), ("4", "Gains on real property"), ("5", "Gains on intangibles"),
                         ("6", "Investment income")), *_ALLOCATED),
    "s_allocated": rows(("description", "Allocated income", "text"), *_ALLOCATED, limit=6),
    "s_schedule_k": grid(_KS, ("b", "Federal Schedule K"), ("c", "South Carolina adjustment"), ("f", "Allocated or apportioned to SC")),
    "p_schedule_k": grid(_KP, ("a", "Federal Schedule K"), ("b", "South Carolina adjustment"), ("d", "Allocated to SC"), ("e", "Allocated to other states"))}
ENTRY_CAPTIONS = {"c_adjustments": "Schedule A and B adjustments", "s_adjustments": "Schedule A and B adjustments", "c_allocated": "Schedule F allocated income",
                  "s_allocated": "Schedule F allocated income", "s_schedule_k": "Schedule SC-K worksheet", "p_schedule_k": "Schedule SC-K",
                  "apportionment_method": "Multi-state ratio", "income_overpayment_to_license": "Income tax overpayment used for the license fee",
                  "license_overpayment_to_income": "License fee overpayment used for the income tax"}
ENTRY_CHOICES = {"apportionment_method": METHODS}


def _apportion(p, s, net, capital, method, sc, everywhere, principal_place_in_sc, columns):
    """Schedules E to H from the Schedule F columns; returns (line 4 income, license fee base). `columns` is {row: (gross, expenses, sc)}."""
    sc, everywhere = nonneg(p, "ratio amount", sc), nonneg(p, "ratio amount", everywhere)
    if method not in METHODS:
        raise refuse('State SC Business', 'n/a', f"{p} ratio must be one of " + ", ".join(METHODS) + ".", f"{p} ratio must be one of " + ", ".join(METHODS) + ".")
    if method == METHODS[0]:
        if sc or everywhere or columns:
            raise refuse('State SC Business', 'n/a', f"{p}: choose a multi-state ratio to allocate or apportion income.", f"{p}: choose a multi-state ratio to allocate or apportion income.")
        return net, capital
    allocated = to_sc = ZERO
    for row, (gross, expenses, own) in columns.items():
        s[f"f{row}g"], s[f"f{row}x"] = signed(gross), nonneg(p, "Schedule F expenses", expenses)
        s[f"f{row}n"], s[f"f{row}s"] = s[f"f{row}g"] - s[f"f{row}x"], signed(own)
        allocated, to_sc = allocated + s[f"f{row}n"], to_sc + s[f"f{row}s"]
    s["fall"], s["fsc"] = allocated, to_sc
    if method == "gross receipts":
        s["h21"], s["h22"], s["h24"], s["h25"] = sc, to_sc, everywhere, allocated
        s["h23"], s["h26"] = sc - to_sc, everywhere - allocated
        top, bottom, line = s["h23"], s["h26"], "h27"
    else:
        h = "h1" if method == "sales" else "h3"
        s[h + "1"], s[h + "2"] = sc, everywhere
        top, bottom, line = sc, everywhere, h + "3"
    if top > bottom or top < 0:
        raise refuse('State SC Business', 'n/a', f"{p}: the South Carolina amount cannot be more than the amount everywhere.", f"{p}: the South Carolina amount cannot be more than the amount everywhere.")
    share = ratio(top, bottom, 6) if bottom else Decimal(bool(principal_place_in_sc))
    s[line] = share * 100
    s["g1"], s["g2"], s["g3"], s["g5"] = net, allocated, net - allocated, to_sc
    s["g4"] = whole(s["g3"] * share)
    s["g6"] = s["g4"] + to_sc
    s["e1"], s["e2"] = capital, whole(capital * share)
    return s["g6"], s["e2"]


def _license(p, s, first, base, credit, extension, from_income, interest, penalty, to_estimated, to_income):
    """Part II of both corporate returns, whose first line is `first`."""
    n = lambda k: str(first + k)
    s[n(0)], s[n(1)], s[n(2)] = base, max(whole(base * FEE_RATE + FEE_BASE), FEE_MINIMUM), nonneg(p, "license fee credit", credit)
    if s[n(2)] > s[n(1)]:
        raise refuse('State SC Business', 'n/a', f"{p}: the license fee credit cannot be more than the fee.", f"{p}: the license fee credit cannot be more than the fee.")
    s[n(3)] = s[n(1)] - s[n(2)]
    s[n(4) + "a"], s[n(4) + "b"] = nonneg(p, "license fee payment", extension), from_income
    s[n(5)] = s[n(4) + "a"] + from_income
    s[n(6)] = max(s[n(3)] - s[n(5)], ZERO)
    s[n(7) + "a"], s[n(7) + "b"] = nonneg(p, "interest", interest), nonneg(p, "penalty", penalty)
    s[n(7)] = s[n(7) + "a"] + s[n(7) + "b"]
    s[n(8)] = s[n(6)] + s[n(7)]
    _applied(p, s, n(9), s[n(5)] - s[n(3)], to_estimated, to_income)


def _applied(p, s, line, overpaid, to_estimated, to_other):
    s[line] = max(overpaid, ZERO)
    s[line + "a"], s[line + "b"] = nonneg(p, "overpayment applied", to_estimated), to_other
    s[line + "c"] = s[line] - s[line + "a"] - to_other
    if s[line + "c"] < 0:
        raise refuse('State SC Business', 'see message', f"{p}: more of the overpayment on line {line} is applied than there is.", f"{p}: more of the overpayment on line {line} is applied than there is.")


def _moved(p, to_license, to_income):
    a, b = nonneg(p, "overpayment applied", to_license), nonneg(p, "overpayment applied", to_income)
    if a and b:
        raise refuse('State SC Business', 'n/a', f"{p}: move an overpayment between income tax and license fee in one direction only.", f"{p}: move an overpayment between income tax and license fee in one direction only.")
    return a, b


def compute_sc1120(*, federal_taxable_income="0", c_adjustments=None, net_operating_loss=0, foreign_trade_deferred_tax=0, credit_carryover=0,
                   credits_earned=0, credits_lost=0, disc_interest=0, foreign_trade_interest=0, withholding=0, estimated_payments=0,
                   extension_payment=0, ammonia_credit=0, milk_credit=0, interest=0, late_penalty=0, declaration_penalty=0, credit_to_2026=0,
                   income_overpayment_to_license=0, capital_and_surplus=0, license_credit=0, license_extension_payment=0, license_interest=0,
                   license_penalty=0, license_credit_to_2026=0, license_overpayment_to_income=0, apportionment_method="one state", ratio_sc=0,
                   ratio_everywhere=0, principal_place_in_sc=True, c_allocated=None, reviewed=False):
    require_state_package("SC")
    p = "South Carolina SC1120"
    if not reviewed:
        raise refuse('State SC Business', 'n/a', f"{p} input must be reviewed.", f"{p} input must be reviewed.")
    a = Sheet(p + " Schedule A and B", "a").typed(c_adjustments, "1 2 3 4 5 7 8 9 10")
    a.total("6", "1:5")
    a.total("11", "7:10")
    a.total("12", "6 -11")
    s = Sheet(p)
    s["1"], s["2"] = signed(federal_taxable_income), a["a12"]
    s.total("3", "1 2")
    columns = {}
    for line, row in (c_allocated or dict()).items():
        if str(line) not in "123456" or set(row) - {"gross", "expenses", "sc"}:
            raise refuse('State SC Business', '1', f"{p} Schedule F has lines 1 to 6 with gross amount, expenses and South Carolina amount.", f"{p} Schedule F has lines 1 to 6 with gross amount, expenses and South Carolina amount.")
        columns[str(line)] = [row.get(k, 0) for k in ("gross", "expenses", "sc")]
    s["4"], base = _apportion(p, s, s["3"], nonneg(p, "capital", capital_and_surplus), apportionment_method, ratio_sc, ratio_everywhere,
                              principal_place_in_sc, columns)
    s["5"] = nonneg(p, "line 5", net_operating_loss)
    if s["5"] > max(s["4"], ZERO):
        raise refuse('State SC Business', '5', f"{p} line 5 cannot be more than the income on line 4.", f"{p} line 5 cannot be more than the income on line 4.")
    s.total("6", "4 -5")
    s["7"], s["8"] = whole(max(s["6"], ZERO) * RATE), nonneg(p, "line 8", foreign_trade_deferred_tax)
    if s["8"] > s["7"]:
        raise refuse('State SC Business', '8', f"{p} line 8 cannot be more than the tax.", f"{p} line 8 cannot be more than the tax.")
    s.total("9", "7 -8")
    c = Sheet(p + " Schedule C", "c")
    c["c1"], c["c2"], c["c4"], c["c6"] = nonneg(p, "credits", credit_carryover), nonneg(p, "credits", credits_earned), s["9"], nonneg(p, "credits", credits_lost)
    c.total("3", "1 2")
    c["c5"] = s["10"] = min(c["c3"], c["c4"])
    c.total("7", "3 -5 -6")
    if c["c7"] < 0:
        raise refuse('State SC Business', 'n/a', f"{p}: more credits are lost than remain.", f"{p}: more credits are lost than remain.")
    s.total("11", "9 -10")
    s["12a"], s["12b"] = nonneg(p, "line 12", disc_interest), nonneg(p, "line 12", foreign_trade_interest)
    s.total("12", "12a 12b")
    s.total("13", "11 12")
    to_license, to_income = _moved(p, income_overpayment_to_license, license_overpayment_to_income)
    for line, v in (("14a", withholding), ("14b", estimated_payments), ("14c", extension_payment), ("14d", to_income), ("14e", ammonia_credit),
                    ("14f", milk_credit), ("17a", interest), ("17b", late_penalty), ("17c", declaration_penalty)):
        s[line] = nonneg(p, "line " + line, str(v))
    s.total("15", "14a 14b 14c 14d 14e 14f")
    s.total("16", "13 -15", least=0)
    s.total("17", "17a 17b 17c")
    s.total("18", "16 17")
    _applied(p, s, "19", s["15"] - s["13"], credit_to_2026, to_license)
    _license(p, s, 20, base, license_credit, license_extension_payment, to_license, license_interest, license_penalty, license_credit_to_2026, to_income)
    s.total("30", "18 28")
    return {**s, **a, **c}


def compute_sc1120s(*, s_schedule_k=None, s_adjustments=None, active_trade_income=0, income_taxed_to_shareholders=None, credits=0, withholding=0,
                    estimated_payments=0, extension_payment=0, ammonia_credit=0, milk_credit=0, interest=0, late_penalty=0, declaration_penalty=0,
                    credit_to_2026=0, income_overpayment_to_license=0, capital_and_surplus=0, license_credit=0, license_extension_payment=0,
                    license_interest=0, license_penalty=0, license_credit_to_2026=0, license_overpayment_to_income=0,
                    apportionment_method="one state", ratio_sc=0, ratio_everywhere=0, principal_place_in_sc=True, s_allocated=(), reviewed=False):
    require_state_package("SC")
    p = "South Carolina SC1120S"
    if not reviewed:
        raise refuse('State SC Business', 'n/a', f"{p} input must be reviewed.", f"{p} input must be reviewed.")
    income = [k for k, _ in _KS[:10]]
    k = Sheet(p + " Schedule SC-K", "k")
    for line, row in (s_schedule_k or dict()).items():
        line = str(line)
        if line not in dict(_KS) or set(row) - {"b", "c", "f"}:
            raise refuse('State SC Business', 'see message', f"{p} Schedule SC-K has no typed line {line} or column.", f"{p} Schedule SC-K has no typed line {line} or column.")
        k[f"k{line}b"] = signed(row.get("b", 0)) if line in income else nonneg(p, "Schedule K deduction", row.get("b", 0))
        k[f"k{line}c"], k[f"k{line}f"] = signed(row.get("c", 0)), signed(row.get("f", 0))
        k[f"k{line}d"] = k[f"k{line}b"] + k[f"k{line}c"]
        k[f"k{line}e"] = k[f"k{line}d"] - k[f"k{line}f"]
    a = Sheet(p + " Schedule A and B", "a").typed(s_adjustments, "1 2 3 4 5 6 8 9 10 11 12 13")
    a.total("7", "1:6")
    a.total("14", "8:13")
    a.total("15", "7 -14")
    s = Sheet(p)
    s["1"] = sum((k(f"{line}b") * (1 if line in income else -1) for line, _ in _KS), ZERO)
    s["2"] = a["a15"]
    s.total("3", "1 2")
    if len(s_allocated or ()) > 6:
        raise refuse('State SC Business', 'n/a', f"{p} Schedule F has 6 lines.", f"{p} Schedule F has 6 lines.")
    columns = {str(n): [row.get(q, 0) for q in ("gross", "expenses", "sc")] for n, row in enumerate(s_allocated or (), 1)}
    s["4"], base = _apportion(p, s, s["3"], nonneg(p, "capital", capital_and_surplus), apportionment_method, ratio_sc, ratio_everywhere,
                              principal_place_in_sc, columns)
    s["5"] = nonneg(p, "line 5", active_trade_income)
    if s["5"] > max(s["4"], ZERO):
        raise refuse('State SC Business', '5', f"{p} line 5 cannot be more than the income on line 4.", f"{p} line 5 cannot be more than the income on line 4.")
    s["6"] = whole(s["5"] * ACTIVE_RATE)
    s["7"] = s["4"] - s["5"] if income_taxed_to_shareholders in (None, "") else signed(income_taxed_to_shareholders)
    s.total("8", "4 -5 -7")
    if s["8"] < 0:
        raise refuse('State SC Business', '7', f"{p} line 7 cannot be more than the income left after line 5.", f"{p} line 7 cannot be more than the income left after line 5.")
    s["9"] = whole(s["8"] * RATE)
    s.total("10", "6 9")
    s["11"] = nonneg(p, "line 11", credits)
    if s["11"] > s["10"]:
        raise refuse('State SC Business', '11', f"{p} line 11 cannot be more than the tax.", f"{p} line 11 cannot be more than the tax.")
    s.total("12", "10 -11")
    to_license, to_income = _moved(p, income_overpayment_to_license, license_overpayment_to_income)
    for line, v in (("13a", withholding), ("13b", estimated_payments), ("13c", extension_payment), ("13d", to_income), ("13e", ammonia_credit),
                    ("13f", milk_credit), ("16a", interest), ("16b", late_penalty), ("16c", declaration_penalty)):
        s[line] = nonneg(p, "line " + line, str(v))
    s.total("14", "13a 13b 13c 13d 13e 13f")
    s.total("15", "12 -14", least=0)
    s.total("16", "16a 16b 16c")
    s.total("17", "15 16")
    _applied(p, s, "18", s["14"] - s["12"], credit_to_2026, to_license)
    _license(p, s, 19, base, license_credit, license_extension_payment, to_license, license_interest, license_penalty, license_credit_to_2026, to_income)
    s.total("29", "17 27")
    return {**s, **a, **k}


def compute_sc1065(*, p_schedule_k=None, receipts_everywhere=0, receipts_sc=0, active_trade_income=0, credits=0, income_exempt_from_withholding="0",
                   withholding=0, extension_payment=0, estimated_payments=0, credit_to_2026=0, penalties=0, interest=0, reviewed=False):
    require_state_package("SC")
    p = "South Carolina SC1065"
    if not reviewed:
        raise refuse('State SC Business', 'n/a', f"{p} input must be reviewed.", f"{p} input must be reviewed.")
    k = Sheet(p + " Schedule SC-K", "k")
    names = [line for line, _ in _KP]
    for line, row in (p_schedule_k or dict()).items():
        line = str(line)
        if line not in names or set(row) - set("abde"):
            raise refuse('State SC Business', 'see message', f"{p} Schedule SC-K has no typed line {line} or column.", f"{p} Schedule SC-K has no typed line {line} or column.")
        deduction = names.index(line) >= 11
        for c in "abde":
            k[f"k{line}{c}"] = -nonneg(p, "Schedule K deduction", row.get(c, 0)) if deduction and c != "b" else signed(row.get(c, 0))
        k[f"k{line}c"] = k[f"k{line}a"] + k[f"k{line}b"]
        k[f"k{line}f"] = k[f"k{line}c"] - k[f"k{line}d"] - k[f"k{line}e"]
    for c in "abcdef":
        k["k14" + c] = sum((k(line + c) for line in names), ZERO)
    k["k15"], k["k16"], k["k17"] = k["k14a"], k["k14d"], k["k14f"]
    total, own = nonneg(p, "receipts", receipts_everywhere), nonneg(p, "receipts", receipts_sc)
    if own > total:
        raise refuse('State SC Business', 'n/a', f"{p}: South Carolina receipts cannot be more than total receipts.", f"{p}: South Carolina receipts cannot be more than total receipts.")
    share = ratio(own, total, 6) if total else Decimal(1)
    if total:
        k["k18a"], k["k18b"] = total, own
    k["k19"], k["k20"] = share * 100, whole(k["k17"] * share)
    k["k21"] = k["k16"] + k["k20"]
    s = Sheet(p)
    s["1"], s["2"], s["4"] = k["k21"], nonneg(p, "line 2", active_trade_income), nonneg(p, "line 4", credits)
    if s["2"] > max(s["1"], ZERO):
        raise refuse('State SC Business', '2', f"{p} line 2 cannot be more than the income on line 1.", f"{p} line 2 cannot be more than the income on line 1.")
    s["3"] = whole(s["2"] * ACTIVE_RATE)
    if s["4"] > s["3"]:
        raise refuse('State SC Business', '4', f"{p} line 4 cannot be more than the active trade or business tax.", f"{p} line 4 cannot be more than the active trade or business tax.")
    s.total("5", "3 -4")
    s.total("6", "1 -2")
    s["7"] = signed(income_exempt_from_withholding)
    s.total("8", "6 -7")
    if s["7"] and s["8"] < 0 <= s["6"]:
        raise refuse('State SC Business', '7', f"{p} line 7 cannot be more than line 6.", f"{p} line 7 cannot be more than line 6.")
    s["9"] = whole(max(s["8"], ZERO) * RATE)
    s.total("10", "5 9")
    s["11"], s["12"], s["13"] = (nonneg(p, "payment", v) for v in (withholding, extension_payment, estimated_payments))
    s.total("15", "11 12 13")
    s.total("16", "15 -10", least=0)
    s["17"] = nonneg(p, "line 17", credit_to_2026)
    if s["17"] > s["16"]:
        raise refuse('State SC Business', '17', f"{p} line 17 cannot be more than the overpayment.", f"{p} line 17 cannot be more than the overpayment.")
    s.total("18", "16 -17")
    s.total("19", "10 -15", least=0)
    s["20"] = nonneg(p, "penalties", penalties) + nonneg(p, "interest", interest)
    s.total("21", "19 20")
    return {**s, **k}
