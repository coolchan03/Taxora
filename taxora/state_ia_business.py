"""Iowa 2025 IA 1120 (corporation), IA 1120S (S corporation) and IA 1065 (partnership) with their Schedules A, B, C, E and Iowa Schedule K.

Sources (pinned in data/ia-2025-sources-sha256.json): the three 2025 forms and their instructions from revenue.iowa.gov.
  Corporation tax: 5.5% of income up to $100,000; over that, 7.1% less $1,600. Pass-through entity tax (elected): 3.8% of Iowa-source items, and
  96.2% of it is the credit reported to owners. Business activity ratio (BAR): receipts in Iowa over receipts everywhere, six decimal places.
Readings: Part 4 of the pass-through returns is filled from Iowa Schedule K, where column b is the federal amount less the nonbusiness part
  entered. IA 1120 line 24 is the overpayment less the line 20 penalty (instructions); line 23 then has only lines 21 and 22.
Refused: unreviewed input, reserved lines, federal lines 1 and 2 that do not match Schedule K line 1, a loss carryforward above income, the capital
  loss carryback or refunds received on an original return, credits to next period above the overpayment, a line 20 penalty above the overpayment.
Entered, not computed: Schedule D, IA 124, IA 163, IA 4562A, IA 101, IA 103, IA 148, IA 2220, IA 200, Schedule CC and Schedules H, I, J and M.
Not built: annualized tax, IA 1120F, the K-1 forms and composite returns (PTE-C).
"""
from decimal import Decimal

from taxora._state_lines import Sheet, ZERO, form_lines, nonneg, ratio, signed, whole
from taxora.entry_state_tables import grid, rows
from taxora.release_scope import require_state_package
from .diagnostics import refuse

LOW_RATE, HIGH_RATE, BRACKET, HIGH_SUBTRACTION = Decimal("0.055"), Decimal("0.071"), Decimal(100000), Decimal(1600)
PTET_RATE, PTET_CREDIT = Decimal("0.038"), Decimal("0.962")
FOREIGN_DIVIDENDS = {"1": Decimal("0.5"), "2": Decimal("0.65"), "3": Decimal(1), "4": Decimal(1)}
_RECEIPTS = (("1a", "Sale of tangible personal property"), ("1b", "Services"), ("1c", "Transportation"), ("1d", "Telecommunication"),
             ("1e", "Radio and television broadcasts"), ("1f", "Printed and electronic media"), ("1g", "Utilities"), ("1h", "Financial activities"),
             ("2", "Net dividends"), ("3", "Exempt interest"), ("4", "Accounts receivable interest"), ("5", "Other interest"), ("6", "Rent"),
             ("7", "Royalties"), ("8", "Capital gain or loss"), ("9", "Ordinary gain or loss"), ("10", "Partnership gross receipts"), ("11", "Other"))
_AR = (("a", "Additions"), ("r", "Reductions"))
_PTE_MODS = (("4", "Interest expense (IA 163)"), ("6", "Expensing and depreciation (IA 4562A)"), ("7", "Tax-exempt interest and dividends"),
             ("11", "Federal securities interest and dividends"), ("12", "Nonconformity (IA 101)"), ("13", "Charitable contributions with Iowa credit"),
             ("14", "Modifications from Iowa K-1s"), ("15", "Other"))
_FIRST = ("Ordinary business income or loss", "Net rental real estate income or loss", "Other net rental income or loss")
_MIDDLE = ("Interest", "Dividends", "Royalties", "Net short-term capital gain or loss", "Net long-term capital gain or loss",
           "Net section 1231 gain or loss", "Other income or loss")
_DEDUCTIONS = ("Section 179 deduction", "Cash contributions", "Noncash contributions", "Investment interest expense", "Section 59(e)(2) expenditures",
               "Other deductions")


def _k_lines(names):
    return tuple((str(n), text) for n, text in enumerate(names + ("Iowa modifications (nonbusiness part only)",), 1))


_KS = _k_lines(_FIRST + _MIDDLE + _DEDUCTIONS)
_KP = _k_lines(_FIRST + ("Guaranteed payments for services", "Guaranteed payments for capital") + _MIDDLE + _DEDUCTIONS)
_K_COLUMNS = (("a", "Federal amount"), ("n", "Nonbusiness part"))
_CREDIT = (("code", "Iowa credit code", "text"), ("certificate", "Certificate number", "text"), ("amount", "Amount"))
ENTRY_TABLES = {
    "corporation_modifications": grid((("3", "Capital loss"), ("4", "Contributions"), ("5", "Capital loss carryback (amended return)"),
                                       ("6", "Interest expense (IA 163)"), ("7", "GILTI"), ("8", "Expensing and depreciation (IA 4562A)"),
                                       ("9", "Tax-exempt interest and dividends"), ("14", "Federal securities interest and dividends"),
                                       ("15", "Nonconformity (IA 101)"), ("16", "Modifications from Iowa K-1s"),
                                       ("17", "Pre-2023 federal loss added back (IA 124)"), ("18", "Charitable contributions with Iowa credit"),
                                       ("19", "Other")), *_AR),
    "pass_through_modifications": grid(_PTE_MODS, *_AR),
    "foreign_dividends": form_lines("1 Less than 20% owned; 2 At least 20% owned; 3 Small business investment company; 4 Qualifying dividends"),
    "credits": form_lines("1 Fuel credit; 2 Nonrefundable credits (IA 148); 3 Refundable credits (IA 148); 4 Composite and PTET credits (Schedule CC)"),
    "payments": form_lines("a Credit from prior period; b First quarter; c Second quarter; d Third quarter; e Fourth quarter; f Other estimated;"
                           " 2 Voucher payment; 3 Other payments"),
    "receipts": grid(_RECEIPTS, ("a", "Iowa receipts"), ("b", "Receipts everywhere")),
    "s_items": grid(_KS, *_K_COLUMNS), "partnership_items": grid(_KP, *_K_COLUMNS),
    "credits_earned": rows(*_CREDIT, limit=4), "credits_from_others": rows(*_CREDIT, limit=4)}
ENTRY_CAPTIONS = {"corporation_modifications": "Schedule A additions and reductions", "pass_through_modifications": "Schedule A additions and reductions",
                  "foreign_dividends": "Schedule B foreign dividends", "credits": "Schedule C1 credits", "payments": "Schedule C payments",
                  "receipts": "Schedule E receipts", "s_items": "Iowa Schedule K, federal amounts", "partnership_items": "Iowa Schedule K, federal amounts",
                  "credits_earned": "Schedule B credits earned by the entity", "credits_from_others": "Schedule B credits from other K-1s",
                  "pl_86_272": "Protected by Public Law 86-272"}


def _corporate_tax(income):
    return whole(income * LOW_RATE if income <= BRACKET else income * HIGH_RATE - HIGH_SUBTRACTION)


def _bar(p, receipts):
    """Schedule E, keys e1aa ... e12b and e13 (percent); returns the ratio."""
    e = Sheet(p + " Schedule E", "e").columns(receipts, dict.fromkeys([n for n, _ in _RECEIPTS], "ab"), losses=("8", "9"))
    for c in "ab":
        e["e12" + c] = sum((v for k, v in e.items() if k.endswith(c)), ZERO)
    top, bottom = e["e12a"], e["e12b"]
    if not 0 <= top <= bottom:
        raise refuse('State IA Business', 'n/a', f"{p} Schedule E: Iowa receipts must be between zero and receipts everywhere.", f"{p} Schedule E: Iowa receipts must be between zero and receipts everywhere.")
    share = ratio(top, bottom, 6) if bottom else Decimal(1)
    e["e13"] = share * 100
    return e, share


def _payments(p, table):
    c = Sheet(p + " Schedule C", "c")
    c.typed(table, "a b c d e f 2 3", label="payment line")
    c.total("4", "a b c d e f 2 3")
    return c


def _refunds(p, amended, refunds):
    refunds = nonneg(p, "refunds and carryforwards", refunds)
    if refunds and not amended:
        raise refuse('State IA Business', 'n/a', f"{p}: refunds and carryforwards belong only on an amended return.", f"{p}: refunds and carryforwards belong only on an amended return.")
    return refunds


def compute_ia1120(*, federal_income="0", corporation_modifications=None, foreign_dividends=None, nonbusiness_income="0", receipts=None,
                   iowa_nonbusiness_income="0", loss_carryforward=0, pl_86_272=False, credits=None, payments=None, amended=False,
                   refunds_and_carryforwards=0, estimated_tax_penalty=0, filing_and_payment_penalties=0, interest=0, credit_to_next_period=0,
                   reviewed=False):
    require_state_package("IA")
    p = "Iowa IA 1120"
    if not reviewed:
        raise refuse('State IA Business', 'n/a', f"{p} input must be reviewed.", f"{p} input must be reviewed.")
    both = dict.fromkeys(("3", "4", "6", "8", "15", "16", "19"), "ar")
    a = Sheet(p + " Schedule A", "a").columns(corporation_modifications, {**both, "5": "r", "7": "r", "14": "r", "9": "a", "17": "a", "18": "a"})
    if a("5r") and not amended:
        raise refuse('State IA Business', 'n/a', f"{p}: the capital loss carryback belongs only on an amended return.", f"{p}: the capital loss carryback belongs only on an amended return.")
    b = Sheet(p + " Schedule B", "b").typed(foreign_dividends, "1 2 3 4", label="dividend line")
    for n, share in FOREIGN_DIVIDENDS.items():
        if "b" + n in b:
            b[f"b{n}x"] = whole(b(n) * share)
    b["b5"] = a["a13r"] = sum((b(n + "x") for n in "1234"), ZERO)
    for c in "ar":
        a["a20" + c] = sum((v for k, v in a.items() if k.endswith(c)), ZERO)
    e, share = _bar(p, receipts)
    c1 = Sheet(p + " Schedule C1", "d").typed(credits, "1 2 3 4", label="credit line")
    c1.total("5", "1:4")
    c2 = _payments(p, payments)
    s = Sheet(p)
    s["1"], s["2"], s["4"], s["6"] = signed(federal_income), a["a20a"], a["a20r"], signed(nonbusiness_income)
    s.total("3", "1 2")
    s.total("5", "3 -4")
    s.total("7", "5 -6")
    s["8"], s["9"], s["10"] = share * 100, whole(s["7"] * share), signed(iowa_nonbusiness_income)
    s.total("11", "9 10")
    s["12"] = nonneg(p, "line 12", loss_carryforward)
    if s["12"] > max(s["11"], ZERO):
        raise refuse('State IA Business', '12', f"{p} line 12 cannot be more than the income on line 11.", f"{p} line 12 cannot be more than the income on line 11.")
    s.total("13", "11 -12", least=0)
    s["14"] = ZERO if pl_86_272 else _corporate_tax(s["13"])
    if c1("2") > s["14"]:
        raise refuse('State IA Business', 'n/a', f"{p}: nonrefundable credits cannot be more than the tax.", f"{p}: nonrefundable credits cannot be more than the tax.")
    s["15"], s["16"] = c1["d5"], c2["c4"]
    s.total("17", "15 16")
    s["17a"] = _refunds(p, amended, refunds_and_carryforwards)
    s.total("17b", "17 -17a")
    s.total("18", "14 -17b")
    if not amended:
        del s["17a"], s["17b"]
    for line, amount in (("20", estimated_tax_penalty), ("21", filing_and_payment_penalties), ("22", interest), ("25", credit_to_next_period)):
        s[line] = nonneg(p, "line " + line, amount)
    s["19"] = max(s["18"], ZERO)
    s["23"], s["24"] = s["19"] + s["20"] + s["21"] + s["22"], ZERO
    if s["18"] < 0:
        s["24"], s["23"] = -s["18"] - s["20"], s["21"] + s["22"]
        if s["24"] < 0:
            raise refuse('State IA Business', '20', f"{p}: the line 20 penalty is more than the overpayment; the form does not say how to show this.", f"{p}: the line 20 penalty is more than the overpayment; the form does not say how to show this.")
    if s["25"] > s["24"]:
        raise refuse('State IA Business', '25', f"{p} line 25 cannot be more than the overpayment.", f"{p} line 25 cannot be more than the overpayment.")
    s.total("26", "24 -25")
    return {**s, **a, **b, **c1, **c2, **e}


def _pass_through(p, names, items, line_1, line_2, modifications, receipts, iowa_nonbusiness, deduction):
    """Schedules A, E and K and Part 4, whose lines run in Schedule K order from line 3. `deduction` is the section 179 line."""
    last = len(names)                                   # the modifications line
    k = Sheet(p + " Schedule K", "k")
    typed = Sheet(p + " Schedule K").columns(items, {**dict.fromkeys([str(n) for n in range(1, last)], "an"), str(last): "n"},
                                             losses=[str(n) for n in range(1, last + 1)])
    a = Sheet(p + " Schedule A", "a").columns(modifications, {**dict.fromkeys(("4", "6", "12", "14", "15"), "ar"), "7": "a", "13": "a", "11": "r"})
    for c in "ar":
        a["a16" + c] = sum((v for key, v in a.items() if key.endswith(c)), ZERO)
    e, share = _bar(p, receipts)
    typed[f"{last}a"] = a["a16a"] - a["a16r"]
    for n in range(1, last + 1):
        if f"{n}a" in typed or f"{n}n" in typed:
            k[f"k{n}a"], k[f"k{n}b"] = typed(f"{n}a"), typed(f"{n}a") - typed(f"{n}n")
            k[f"k{n}c"], k[f"k{n}d"] = share * 100, whole(k[f"k{n}b"] * share)
    for c in "abd":
        k["kin" + c] = sum((k(f"{n}{c}") for n in range(1, deduction)), ZERO)
        k["kde" + c] = sum((k(f"{n}{c}") for n in range(deduction, last)), ZERO)
        k["kba" + c] = k["kin" + c] - k["kde" + c]
    s = Sheet(p)
    if signed(line_1) or signed(line_2):
        s["1"], s["2"] = signed(line_1), signed(line_2)
        if s["1"] - s["2"] != k("1a"):
            raise refuse('State IA Business', '1', f"{p}: federal line 1 less line 2 must equal ordinary business income on Schedule K.", f"{p}: federal line 1 less line 2 must equal ordinary business income on Schedule K.")
    lines = [["1"], ["2"], ["3"]] + ([["4", "5"]] if deduction == 13 else [])
    lines += [[str(n)] for n in range(len(sum(lines, [])) + 1, deduction)]
    n = 3
    for group in lines:
        s[str(n)] = sum((k(g + "a") for g in group), ZERO)
        n += 1
    out = iter(range(n, n + 20))
    line = lambda: str(next(out))
    s[line()], s[line()] = k["kina"], k(f"{deduction}a")
    s[line()] = k["kdea"] - k(f"{deduction}a")
    s[line()], s[line()] = k["kdea"], k["kbaa"]
    s[line()], s[line()], s[line()] = a["a16a"], a["a16r"], typed[f"{last}a"]
    s[line()] = allsource = k["kbaa"] + typed[f"{last}a"]
    subject = k["kbab"] + k(f"{last}b")
    s[line()], s[line()], s[line()] = allsource - subject, subject, share * 100
    s[line()] = apportioned = whole(subject * share)
    allocated = signed(iowa_nonbusiness)
    s[line()] = allocated
    s[line()] = apportioned + allocated
    k[f"k{last + 1}"] = allocated
    return s, k, a, e, share, apportioned + allocated


def _entity_tax(p, elected, source, franchise_credit):
    franchise_credit = nonneg(p, "franchise tax credit", franchise_credit)
    if franchise_credit and not elected:
        raise refuse('State IA Business', 'n/a', f"{p}: the franchise tax credit needs the pass-through entity tax election.", f"{p}: the franchise tax credit needs the pass-through entity tax election.")
    gross = whole(max(source, ZERO) * PTET_RATE) if elected else ZERO
    return gross, franchise_credit, max(gross - franchise_credit, ZERO)


def _reported_credits(p, earned, others):
    b, total = {}, ZERO
    for first, table in ((1, earned), (5, others)):
        table = table or []
        if len(table) > 4:
            raise refuse('State IA Business', 'n/a', f"{p} Schedule B has four lines in each part.", f"{p} Schedule B has four lines in each part.")
        for n, row in enumerate(table, first):
            for name in ("code", "certificate"):
                if row.get(name):
                    b[f"b{n}{name}"] = str(row[name])
            b[f"b{n}"] = nonneg(p, "credit", row.get("amount", 0))
            total += b[f"b{n}"]
    b["b9"] = total
    return b


def _settle(p, s, first, tax, credits, payments, amended, refunds, amounts, credit_to_next):
    """Total tax line to the refund line. `first` is the total tax line number."""
    s[str(first)], s[str(first + 1)], s[str(first + 2)] = tax, nonneg(p, "composite and PTET credits", credits), payments
    refunds, paid = _refunds(p, amended, refunds), payments
    if amended:
        s[f"{first + 2}a"], s[f"{first + 2}b"] = refunds, payments - refunds
        paid = payments - refunds
    s[str(first + 3)] = total = tax - s[str(first + 1)] - paid
    for n, amount in enumerate(amounts, first + 4):
        s[str(n)] = nonneg(p, f"line {n}", amount)
        total += s[str(n)]
    s[str(first + 8)], s[str(first + 9)] = total, max(-total, ZERO)
    s[str(first + 10)] = nonneg(p, "credit to next period", credit_to_next)
    if s[str(first + 10)] > s[str(first + 9)]:
        raise refuse('State IA Business', 'n/a', f"{p}: the credit to next period cannot be more than the overpayment.", f"{p}: the credit to next period cannot be more than the overpayment.")
    s[str(first + 11)] = s[str(first + 9)] - s[str(first + 10)]


def compute_ia1120s(*, federal_line_1="0", federal_line_2="0", s_items=None, pass_through_modifications=None, receipts=None, iowa_nonbusiness_income="0",
                    built_in_gains=0, excess_passive_income=0, loss_carryforward=0, credit_carryforward=0, ptet_election=False, franchise_tax_credit=0,
                    audit_tax=0, composite_and_ptet_credits=0, payments=None, amended=False, refunds_and_carryforwards=0, interest=0,
                    late_payment_penalty=0, late_filing_penalty=0, estimated_tax_penalty=0, credit_to_next_period=0, credits_earned=None,
                    credits_from_others=None, composite_tax_paid=0, reviewed=False):
    require_state_package("IA")
    p = "Iowa IA 1120S"
    if not reviewed:
        raise refuse('State IA Business', 'n/a', f"{p} input must be reviewed.", f"{p} input must be reviewed.")
    s, k, a, e, share, source = _pass_through(p, _KS, s_items, federal_line_1, federal_line_2, pass_through_modifications, receipts,
                                              iowa_nonbusiness_income, 11)
    for line, amount in (("28", built_in_gains), ("29", excess_passive_income), ("33", loss_carryforward), ("36", credit_carryforward), ("41", audit_tax)):
        s[line] = nonneg(p, "line " + line, amount)
    s.total("30", "28 29")
    s["31"], s["32"] = share * 100, whole(s["30"] * share)
    s.total("34", "32 -33", least=0)
    s["35"] = _corporate_tax(s["34"])
    s.total("37", "35 -36", least=0)
    s["38"], s["39"], s["40"] = _entity_tax(p, ptet_election, source, franchise_tax_credit)
    c = _payments(p, payments)
    _settle(p, s, 42, s["37"] + s["40"] + s["41"], composite_and_ptet_credits, c["c4"], amended, refunds_and_carryforwards,
            (interest, late_payment_penalty, late_filing_penalty, estimated_tax_penalty), credit_to_next_period)
    k["k19"], k["k20"] = nonneg(p, "composite tax", composite_tax_paid), whole(s["40"] * PTET_CREDIT)
    return {**s, **a, **_reported_credits(p, credits_earned, credits_from_others), **c, **e, **k}


def compute_ia1065(*, federal_line_1="0", federal_line_2="0", partnership_items=None, pass_through_modifications=None, receipts=None,
                   iowa_nonbusiness_income="0", ptet_election=False, franchise_tax_credit=0, audit_tax=0, composite_and_ptet_credits=0, payments=None,
                   amended=False, refunds_and_carryforwards=0, interest=0, late_payment_penalty=0, late_filing_penalty=0, estimated_tax_penalty=0,
                   credit_to_next_period=0, credits_earned=None, credits_from_others=None, composite_tax_paid=0, reviewed=False):
    require_state_package("IA")
    p = "Iowa IA 1065"
    if not reviewed:
        raise refuse('State IA Business', 'n/a', f"{p} input must be reviewed.", f"{p} input must be reviewed.")
    s, k, a, e, share, source = _pass_through(p, _KP, partnership_items, federal_line_1, federal_line_2, pass_through_modifications, receipts,
                                              iowa_nonbusiness_income, 13)
    s["29"], s["30"], s["31"] = _entity_tax(p, ptet_election, source, franchise_tax_credit)
    s["32"] = nonneg(p, "line 32", audit_tax)
    c = _payments(p, payments)
    _settle(p, s, 33, s["31"] + s["32"], composite_and_ptet_credits, c["c4"], amended, refunds_and_carryforwards,
            (interest, late_payment_penalty, late_filing_penalty, estimated_tax_penalty), credit_to_next_period)
    k["k21"], k["k22"] = nonneg(p, "composite tax", composite_tax_paid), whole(s["31"] * PTET_CREDIT)
    return {**s, **a, **_reported_credits(p, credits_earned, credits_from_others), **c, **e, **k}
