"""New York 2025 corporation franchise tax returns CT-3 and CT-3-S, and the IT-204-LL filing fee.

Sources (pinned in data/ny-2025-sources-sha256.json): ct3_2025.pdf, ct3i_2025.pdf (tax rates schedule, line instructions), ct3s_2025.pdf,
ct3si_2025.pdf (fixed dollar minimum tax schedule), it204lli_2025.pdf (fee tables).
  Apportionment (CT-3 Part 6, CT-3-S Part 3): 57 = lines 1-56 by column; 58 = 57A / 57B to six decimals.
  CT-3 Part 3: 3 = 1 + 2; 5 = 3 - 4; 7 = 5 - 6; 9 = 7 - 8; 11 = 9 + 10; 13 = 11 + 12; 15 = 13 x 14; 17 = 15 - 16; 19 = 17 - 18; 20 = 19 x the
    rate: 7.25% of the whole base when it is over $5,000,000, 6.5% otherwise, 4.875% emerging technology, 0% manufacturer.
  CT-3 Part 4: column C = the average of A and B; 3 = 1 - 2; 5 = 3 + 4; 7 = 5 - 6; 9 = 7 - 8; 11 = 9 + 10; 13 = 11 x 12; 15 = 0.1875% of 13, or 0%.
  CT-3 Part 2: 1c from the receipts table; 2 = the largest of 1a, 1b, 1c; 4 = 2 - 3; 10 = 4 + 8 + 9; then the balance due or overpayment.
  CT-3-S Part 2: 23 from the receipts table; 27 = 23 + 24 - 26, not below 23; 31 = 28 + 29 or 30; 45 = 31 + 40 + 41 + 42 + 44.
  Short periods: receipts x 12 / months; the fixed dollar minimum is cut 50% (six months or less) or 25% (over six to nine months);
    business capital x months / 12.
  IT-204-LL: LLC and LLP fee $25 to $4,500, regular partnership $500 to $4,500 from $1,000,000 of prior-year New York source gross income.
Readings: line 19 of a loss year gives no tax; the short-period cut is taken on line 11 of Part 4 (the business capital line).
Refused: Part 3 line 8 above line 7, loss deductions above the income they reduce, credits taking the tax below line 1c unless the caller
  confirms one of the credits that may do so, a small business taxpayer over $390,000 of entire net income, no-receipts returns, a line 44
  New York amount (the form prints 0), overpayment uses above the overpayment.
Entered, not computed: amounts from CT-3.1 to CT-3.4, CT-225 and credit claim forms, penalties and interest.
Not built: CT-3-A combined returns, CT-3-M (the MTA surcharge), CT-34-SH, REIT and RIC minimum tax table, DISC returns.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, count, form_lines, nonneg, ratio, signed, whole
from taxora.entry_state_tables import grid, record, rows
from taxora.release_scope import require_state_package
from .diagnostics import refuse

RECEIPTS = tuple(tuple(x.strip().split(" ", 1)) for x in (
    "1 Sales of tangible personal property;2 Sales of electricity;3 Net gains, sales of real property;4 Rentals of real and tangible property;"
    "5 Royalties from patents, copyrights and similar;6 Closed-circuit and cable TV event rights;7 Digital products and services;"
    "9 Interest, loans secured by real property;10 Net gains, loans secured by real property;11 Interest, loans not secured by real property;"
    "12 Net gains, loans not secured by real property;13 Interest, federal debt;15 Interest, New York State and local debt;"
    "16 Net gains, federal and New York debt;17 Interest, other states' debt;18 Net gains, other states' debt;"
    "19 Interest, asset-backed and other agency debt;20 Net gains, agency or asset-backed, sold on an exchange;"
    "21 Net gains, other asset-backed securities;22 Interest, corporate bonds;23 Net gains, corporate bonds through a broker;"
    "24 Net gains, other corporate bonds;25 Net interest, reverse repurchase agreements;26 Net interest, federal funds;"
    "27 Net income, sales of commodities;28 Marked to market net gains;29 Interest, other financial instruments;"
    "30 Net gains and other income, other instruments;31 Brokerage commissions;32 Margin interest;33 Underwriting advisory fees;"
    "34 Primary spread of selling concessions;35 Account maintenance fees;36 Management or advisory fees;37 Interest, affiliated corporation;"
    "38 Credit card interest, fees and penalties;39 Credit card service charges;40 Merchant discounts;41 Card authorization and settlement;"
    "42 Other card processing;43 Services to regulated investment companies;44 Global intangible low-taxed income;"
    "45 Railroad, trucking and omnibus;46 Operation of vessels;47 Air freight forwarding;48 Other aviation services;"
    "49 Advertising, newspapers or periodicals;50 Advertising, other physical media;51 Advertising, television or radio;"
    "52 Advertising, internet;53 Advertising or marketing services;54 Gas through pipes;55 Other services and activities;"
    "56 Discretionary adjustments").split(";"))
STEPS = (100000, 250000, 500000, 1000000, 5000000, 25000000, 50000000, 100000000, 250000000, 500000000, 1000000000)
FEES = {"C": (25, 75, 175, 500, 1500, 3500, 5000, 10000, 20000, 50000, 100000, 200000), "C manufacturer": (19, 56, 131, 375, 1125, 2625, 3750),
        "S": (25, 50, 175, 300, 1000, 3000, 4500), "S manufacturer": (19, 38, 131, 225, 750, 2250, 3375), "LLC": (25, 50, 175, 500, 1500, 3000, 4500)}
KINDS = ("general", "manufacturer", "emerging technology", "cooperative housing", "small business", "homeowners association", "innovation hot spot")
OWNERS = ("LLC or LLP", "regular partnership", "disregarded LLC")

_APPORTION = grid(RECEIPTS, ("a", "New York State"), ("b", "Everywhere"))
ENTRY_TABLES = {
    "receipts": _APPORTION,
    "part3": form_lines("2 Additions (CT-225 line 5); 4 Subtractions (CT-225 line 10); 6 Qualified bank subtraction (CT-3.2); 8 Investment and other exempt"
                        " income (CT-3.1); 10 Excess interest deductions (CT-3.1); 12 Addback of investment income (CT-3.1); 16 Prior NOL conversion"
                        " subtraction (CT-3.3); 18 NOL deduction (CT-3.4)"),
    "assets": grid((("1", "Total assets, federal return"), ("2", "Real property and marketable securities in line 1"),
                    ("4", "The same at fair market value"), ("6", "Total liabilities")), ("a", "Beginning of year"), ("b", "End of year")),
    "investment_capital": grid((("16", "Capital not taxable under the Constitution"), ("17", "Stocks held more than one year"),
                                ("18", "Stocks presumed held more than one year"), ("20", "Presumed held, holding period not met")),
                               ("a", "Average fair market value"), ("b", "Liabilities attributable")),
    "credits": rows(("form", "Credit form number", "text"), ("amount", "Amount used"), limit=30),
    "payments": form_lines("11 Mandatory first installment (CT-300); 12 Second installment; 13 Third installment; 14 Fourth installment; 15 Payment with"
                           " extension (CT-5); 16 Overpayment from prior years; 17 Overpayment from CT-3-M"),
    "penalties": form_lines("5 Estimated tax penalty; 6 Interest on late payment; 7 Late filing and late payment penalties"),
    "federal": form_lines("1 Ordinary business income or loss; 2 Net rental real estate income or loss; 3 Other net rental income or loss; 4 Interest"
                          " income; 5 Ordinary dividends; 6 Royalties; 7 Net short-term capital gain or loss; 8 Net long-term capital gain or loss;"
                          " 9 Net section 1231 gain or loss; 10 Other income or loss"),
    "balance_sheet": grid((("11", "Loans to shareholders"), ("12", "Total assets"), ("13", "Loans from shareholders")),
                          ("a", "Beginning of tax year"), ("b", "End of tax year")),
    "schedule_m2": grid((("14", "Balance at beginning of year"), ("15", "Ordinary income (column A)"), ("16", "Other additions (A and D)"),
                         ("17", "Loss, enter as a positive amount (column A)"), ("18", "Other reductions (A and D)"), ("20", "Distributions")),
                        ("a", "Accumulated adjustments"), ("b", "Undistributed income previously taxed"), ("c", "Accumulated earnings and profits"),
                        ("d", "Other adjustments")),
    "s_payments": form_lines("32 Mandatory first installment; 33 Second installment; 34 Third installment; 35 Fourth installment; 36 Payment with extension"
                             " (CT-5.4); 37 Overpayment from prior years"),
    "s_penalties": form_lines("40 Estimated tax penalty; 41 Interest on late payment; 42 Late filing and late payment penalties"),
    "income": record(*(("w" + n, f"Worksheet line {n}: {t}") for n, t in (
        ("1", "gross receipts less returns (1065 line 1c)"), ("2", "interest (Schedule K line 5)"), ("3", "ordinary dividends (K line 6a)"),
        ("4", "royalties (K line 7)"), ("5", "other income (K line 11)"), ("6", "gains, Form 8949 and Schedule D"), ("7", "gains, Form 4797"),
        ("8", "gross rents (Form 8825 line 18a)"), ("9", "Schedule F line 9"), ("10", "Schedule F line 1b"), ("11", "other rental (K line 3a)"),
        ("12", "estates and trusts (1065 line 4)"), ("13", "other income (1065 line 7)"), ("14", "lower tiered partnerships")))),
}
ENTRY_CHOICES = {"kind": KINDS, "s_kind": ("general", "manufacturer or emerging technology"), "owner": OWNERS}
ENTRY_CAPTIONS = {"kind": "Type of corporation", "s_kind": "Type of corporation", "owner": "Type of filer", "receipts": "Business apportionment receipts",
                  "months": "Months in the tax period", "credits_below_minimum": "A claimed credit may reduce tax below the fixed dollar minimum",
                  "next_first_installment": "Lines 19b/20b: overpayment already applied to the 2026 first installment",
                  "capital_contributions": "Part 1 line 6a: total capital contributions (small business taxpayer)",
                  "income": "New York source gross income, prior year (worksheet column B)"}


def _apportion(p, receipts):
    s, total = {}, {"a": ZERO, "b": ZERO}
    names = dict(RECEIPTS)
    for line, row in (receipts or dict()).items():
        line = str(line)
        if line not in names or set(row) - {"a", "b"}:
            raise refuse('State NY Corporation', 'see message', f"{p}: there is no apportionment line {line} with those columns.", f"{p}: there is no apportionment line {line} with those columns.")
        for c, v in row.items():
            s[line + c] = signed(v) if line == "56" else nonneg(p, f"apportionment line {line}", v)
            total[c] += s[line + c]
        if line != "56" and s.get(line + "a", ZERO) > s.get(line + "b", ZERO):
            raise refuse('State NY Corporation', 'see message', f"{p}: apportionment line {line} New York amount cannot be more than the everywhere amount.", f"{p}: apportionment line {line} New York amount cannot be more than the everywhere amount.")
    if s.get("44a"):
        raise refuse('State NY Corporation', '44', f"{p}: apportionment line 44 is 0 in the New York column.", f"{p}: apportionment line 44 is 0 in the New York column.")
    s["57a"], s["57b"] = total["a"], total["b"]
    if total["b"] <= 0 or not 0 <= total["a"] <= total["b"]:
        raise refuse('State NY Corporation', 'n/a', f"{p} needs everywhere receipts, and New York receipts not above them. A return with no receipts at all is not supported.", f"{p} needs everywhere receipts, and New York receipts not above them. A return with no receipts at all is not supported.")
    s["58"] = ratio(total["a"], total["b"], 6)
    return s


def _minimum(table, receipts, months):
    steps = STEPS[:len(FEES[table]) - 1]
    fee = Decimal(FEES[table][sum(receipts > x for x in steps)])
    return whole(fee * (Decimal("0.5") if months <= 6 else Decimal("0.75") if months <= 9 else 1))


def _months(p, months):
    m = count(p, "months in the tax period", months, 12)
    if not m:
        raise refuse('State NY Corporation', 'n/a', f"{p}: the tax period must have at least one month.", f"{p}: the tax period must have at least one month.")
    return m


def _average(a, b):
    return whole((a + b) / 2)


def compute_ct3(*, kind="general", months=12, federal_taxable_income="0", part3=None, receipts=None, assets=None, investment_capital=None,
                capital_contributions="0", credits=(), credits_below_minimum=False, penalties=None, gifts="0", payments=None,
                next_first_installment="0", credit_to_next_period="0", credit_to_mta="0", unused_credits_refunded="0", refundable_credits_applied="0",
                reviewed=False):
    require_state_package("NY")
    p = "New York CT-3"
    if not reviewed:
        raise refuse('State NY Corporation', 'n/a', f"{p} input must be reviewed.", f"{p} input must be reviewed.")
    if kind not in KINDS:
        raise refuse('State NY Corporation', 'n/a', f"{p}: the type of corporation must be one of " + ", ".join(KINDS) + ".", f"{p}: the type of corporation must be one of " + ", ".join(KINDS) + ".")
    m = _months(p, months)
    n = lambda label, v: nonneg(p, label, v)
    s = {"p6_" + k: v for k, v in _apportion(p, receipts).items()}
    factor = s["p6_58"]

    # Part 3: business income base
    t = {k: ZERO for k in ("2", "4", "6", "8", "10", "12", "16", "18")}
    for k, v in (part3 or dict()).items():
        if str(k) not in t:
            raise refuse('State NY Corporation', 'see message', f"{p} Part 3 has no typed line {k}.", f"{p} Part 3 has no typed line {k}.")
        t[str(k)] = n(f"Part 3 line {k}", v)
    t["1"] = signed(federal_taxable_income)
    t["3"] = t["1"] + t["2"]
    t["5"] = t["3"] - t["4"]
    t["7"] = t["5"] - t["6"]
    if t["8"] > max(t["7"], ZERO):
        raise refuse('State NY Corporation', '8', f"{p} Part 3 line 8 cannot be more than entire net income.", f"{p} Part 3 line 8 cannot be more than entire net income.")
    t["9"] = t["7"] - t["8"]
    t["11"] = t["9"] + t["10"]
    t["13"] = t["11"] + t["12"]
    t["14"] = factor
    t["15"] = whole(t["13"] * factor)
    if t["16"] > max(t["15"], ZERO) or t["18"] > max(t["15"] - t["16"], ZERO):
        raise refuse('State NY Corporation', '16', f"{p} Part 3: line 16 cannot be more than line 15, nor line 18 more than line 17.", f"{p} Part 3: line 16 cannot be more than line 15, nor line 18 more than line 17.")
    t["17"] = t["15"] - t["16"]
    t["19"] = t["17"] - t["18"]
    rate = {"manufacturer": Decimal(0), "emerging technology": Decimal("0.04875")}.get(kind, Decimal("0.0725") if t["19"] > 5000000 else Decimal("0.065"))
    t["20"] = whole(max(t["19"], ZERO) * rate)
    if kind == "small business":
        if t["7"] * 12 / m > 390000:
            raise refuse('State NY Corporation', 'n/a', f"{p}: a small business taxpayer cannot have entire net income over $390,000.", f"{p}: a small business taxpayer cannot have entire net income over $390,000.")
        s["1a_6a"] = n("Part 1 line 6a", capital_contributions)
        if s["1a_6a"] > 1000000:
            raise refuse('State NY Corporation', 'n/a', f"{p}: a small business taxpayer cannot have capital contributions over $1,000,000.", f"{p}: a small business taxpayer cannot have capital contributions over $1,000,000.")

    # Part 5, then Part 4: capital base
    v5, c4 = {}, {}
    for line, row in (investment_capital or dict()).items():
        if str(line) not in ("16", "17", "18", "20"):
            raise refuse('State NY Corporation', 'see message', f"{p} Part 5 has no typed line {line}.", f"{p} Part 5 has no typed line {line}.")
        a, b = n(f"Part 5 line {line}", row.get("a") or "0"), n(f"Part 5 line {line}", row.get("b") or "0")
        v5.update({f"{line}a": a, f"{line}b": b, f"{line}c": a - b})
    v5["19"] = max(sum((v5.get(k + "c", ZERO) for k in ("16", "17", "18")), ZERO), ZERO)
    for line, row in (assets or dict()).items():
        if str(line) not in ("1", "2", "4", "6"):
            raise refuse('State NY Corporation', 'see message', f"{p} Part 4 has no typed line {line}.", f"{p} Part 4 has no typed line {line}.")
        for c in "ab":
            c4[f"{line}{c}"] = n(f"Part 4 line {line}", row.get(c) or "0")
    g = lambda k: c4.get(k, ZERO)
    for c in "ab":
        c4["3" + c] = g("1" + c) - g("2" + c)
        c4["5" + c] = c4["3" + c] + g("4" + c)
    for line in "123456":
        c4[line + "c"] = _average(g(line + "a"), g(line + "b"))
    c4["7"] = c4["5c"] - c4["6c"]
    c4["8"], c4["10"] = v5["19"], max(v5.get("20c", ZERO), ZERO)
    c4["9"] = c4["7"] - c4["8"]
    c4["11"] = whole((c4["9"] + c4["10"]) * m / 12)
    c4["12"] = factor
    c4["13"] = whole(c4["11"] * factor)
    taxed = kind in ("general", "homeowners association", "innovation hot spot")
    c4["15"] = whole(max(c4["13"], ZERO) * Decimal("0.001875")) if taxed else ZERO
    if c4["15"] > 5000000:
        raise refuse('State NY Corporation', 'n/a', f"{p}: a capital base tax over $5,000,000 is not supported (the law caps it and the form has no line for the cap).", f"{p}: a capital base tax over $5,000,000 is not supported (the law caps it and the form has no line for the cap).")

    # Part 2: tax and balance
    s["1a"], s["1b"] = t["20"], c4["15"]
    s["1c_receipts"] = whole(s["p6_57a"] * 12 / m)
    exempt = kind == "homeowners association" and t["1"] <= 0
    s["1c"] = ZERO if exempt else _minimum("C manufacturer" if kind in ("manufacturer", "emerging technology") else "C", s["1c_receipts"], m)
    s["2"] = s["1c"] if kind == "innovation hot spot" else max(s["1a"], s["1b"], s["1c"])
    s["3"] = sum((n("tax credit", r.get("amount") or "0") for r in credits), ZERO)
    if any(not str(r.get("form") or "").strip() for r in credits):
        raise refuse('State NY Corporation', 'n/a', f"{p}: each tax credit needs its form number.", f"{p}: each tax credit needs its form number.")
    if s["3"] > s["2"] or (s["2"] - s["3"] < s["1c"] and not credits_below_minimum):
        raise refuse('State NY Corporation', '2', f"{p}: credits cannot be more than line 2, or reduce the tax below line 1c unless one of the listed credits allows it.", f"{p}: credits cannot be more than line 2, or reduce the tax below line 1c unless one of the listed credits allows it.")
    s["p7_2"] = s["3"]
    s["4"] = s["2"] - s["3"]
    for table, names in ((penalties, ("5", "6", "7")), (payments, ("11", "12", "13", "14", "15", "16", "17"))):
        s.update({k: ZERO for k in names})
        for k, v in (table or dict()).items():
            if str(k) not in names:
                raise refuse('State NY Corporation', 'see message', f"{p} Part 2 has no typed line {k} there.", f"{p} Part 2 has no typed line {k} there.")
            s[str(k)] = n(f"line {k}", v)
    s["8"] = s["5"] + s["6"] + s["7"]
    s["9"] = n("line 9", gifts)
    s["10"] = s["4"] + s["8"] + s["9"]
    s["18"] = sum((s[str(k)] for k in range(11, 18)), ZERO)
    applied = n("the amount applied to the 2026 first installment", next_first_installment)
    s["20c"] = ZERO
    if s["10"] >= s["18"]:
        s["19a"], s["19b"] = s["10"] - s["18"], applied
        s["19c"] = s["19a"] + applied
    else:
        s["20a"], s["20b"] = s["18"] - s["10"], applied
        if applied > s["20a"]:
            s["19c"] = applied - s["20a"]
        else:
            s["20c"] = s["20a"] - applied
    s["21"], s["23"] = n("line 21", credit_to_next_period), n("line 23", credit_to_mta)
    s["22"] = s["20c"] - s["21"]
    s["24"] = s["22"] - s["23"]
    if s["24"] < 0:
        raise refuse('State NY Corporation', '21', f"{p}: lines 21 and 23 together cannot be more than the overpayment.", f"{p}: lines 21 and 23 together cannot be more than the overpayment.")
    s["25"], s["26"] = n("line 25", unused_credits_refunded), n("line 26", refundable_credits_applied)
    for pre, part in (("p3_", t), ("p4_", c4), ("p5_", v5)):
        s.update({pre + k: v for k, v in part.items()})
    return s


def compute_ct3s(*, s_kind="general", months=12, federal=None, balance_sheet=None, schedule_m2=None, receipts=None, recaptured_credits="0",
                 mortgage_recording_credit="0", extension_installment="0", optional_installment="0", s_payments=None, s_penalties=None, gifts="0",
                 credit_to_next_period="0", mortgage_credit_refunded="0", mortgage_credit_applied="0", reviewed=False):
    require_state_package("NY")
    p = "New York CT-3-S"
    if not reviewed:
        raise refuse('State NY Corporation', 'n/a', f"{p} input must be reviewed.", f"{p} input must be reviewed.")
    if s_kind not in ENTRY_CHOICES["s_kind"]:
        raise refuse('State NY Corporation', 'n/a', f"{p}: the type of corporation must be general, or manufacturer or emerging technology.", f"{p}: the type of corporation must be general, or manufacturer or emerging technology.")
    m = _months(p, months)
    n = lambda label, v: nonneg(p, label, v)
    s = {}
    for k, v in (federal or dict()).items():
        if str(k) not in tuple(str(i) for i in range(1, 11)):
            raise refuse('State NY Corporation', 'see message', f"{p} Part 1 has no line {k}.", f"{p} Part 1 has no line {k}.")
        s[str(k)] = signed(v)
    for line, row in (balance_sheet or dict()).items():
        if str(line) not in ("11", "12", "13"):
            raise refuse('State NY Corporation', 'see message', f"{p} Part 1 has no line {line} there.", f"{p} Part 1 has no line {line} there.")
        for c, v in row.items():
            s[f"b{line}{c}"] = n(f"line {line}", v)
    m2 = {}
    for line, row in (schedule_m2 or dict()).items():
        for c, v in row.items():
            allowed = {"14": "abcd", "15": "a", "16": "ad", "17": "a", "18": "ad", "20": "abcd"}.get(str(line), "")
            if c not in allowed:
                raise refuse('State NY Corporation', 'see message', f"{p} Schedule M-2 line {line} has no column {str(c).upper()}.", f"{p} Schedule M-2 line {line} has no column {str(c).upper()}.")
            m2[f"{line}{c}"] = signed(v) if str(line) == "14" else n(f"line {line}", v)
    for c in sorted({k[-1] for k in m2}):
        g = lambda line: m2.get(line + c, ZERO)
        m2["19" + c] = g("14") + g("15") + g("16") - g("17") - g("18")
        m2["21" + c] = m2["19" + c] - g("20")
    s.update({"m" + k: v for k, v in m2.items()})
    s.update({"r" + k: v for k, v in _apportion(p, receipts).items()})
    s["22"] = whole(s["r57a"] * 12 / m)
    s["23"] = _minimum("S" if s_kind == "general" else "S manufacturer", s["22"], m)
    s["24"] = n("line 24", recaptured_credits)
    s["25"] = s["23"] + s["24"]
    s["26"] = n("line 26", mortgage_recording_credit)
    if s["26"] > s["24"]:
        raise refuse('State NY Corporation', 'n/a', f"{p}: the mortgage recording tax credit cannot reduce the tax below the fixed dollar minimum.", f"{p}: the mortgage recording tax credit cannot reduce the tax below the fixed dollar minimum.")
    s["27"] = s["28"] = s["25"] - s["26"]
    s["29"], s["30"] = n("line 29", extension_installment), n("line 30", optional_installment)
    if s["29"] and s["30"]:
        raise refuse('State NY Corporation', '29', f"{p}: enter line 29 or line 30, not both.", f"{p}: enter line 29 or line 30, not both.")
    s["31"] = s["28"] + s["29"] + s["30"]
    for table, names in ((s_payments, ("32", "33", "34", "35", "36", "37")), (s_penalties, ("40", "41", "42"))):
        s.update({k: ZERO for k in names})
        for k, v in (table or dict()).items():
            if str(k) not in names:
                raise refuse('State NY Corporation', 'see message', f"{p} Part 2 has no typed line {k} there.", f"{p} Part 2 has no typed line {k} there.")
            s[str(k)] = n(f"line {k}", v)
    s["38"] = sum((s[str(k)] for k in range(32, 38)), ZERO)
    s["39"] = max(s["31"] - s["38"], ZERO)
    late = s["40"] + s["41"] + s["42"]
    s["43"] = s["39"] + late
    s["44"] = n("line 44", gifts)
    s["45"] = s["31"] + late + s["44"]
    s["46"], s["47"] = max(s["45"] - s["38"], ZERO), max(s["38"] - s["45"], ZERO)
    s["48"] = n("line 48", credit_to_next_period)
    if s["48"] > s["47"]:
        raise refuse('State NY Corporation', '48', f"{p}: line 48 cannot be more than the overpayment.", f"{p}: line 48 cannot be more than the overpayment.")
    s["49"] = s["47"] - s["48"]
    s["50"], s["51"] = n("line 50", mortgage_credit_refunded), n("line 51", mortgage_credit_applied)
    return s


def filing_fee(*, owner="LLC or LLP", income=None, reviewed=False):
    """Form IT-204-LL: the annual fee, from the prior year's New York source gross income."""
    require_state_package("NY")
    p = "New York IT-204-LL"
    if not reviewed:
        raise refuse('State NY Corporation', 'n/a', f"{p} input must be reviewed.", f"{p} input must be reviewed.")
    if owner not in OWNERS:
        raise refuse('State NY Corporation', 'n/a', f"{p}: the type of filer must be one of " + ", ".join(OWNERS) + ".", f"{p}: the type of filer must be one of " + ", ".join(OWNERS) + ".")
    s = {}
    for k, v in (income or dict()).items():
        if str(k) not in tuple(f"w{i}" for i in range(1, 15)):
            raise refuse('State NY Corporation', 'see message', f"{p}: the worksheet has no line {k}.", f"{p}: the worksheet has no line {k}.")
        s[str(k)] = nonneg(p, f"worksheet line {k}", v)
    s["w15"] = s["4"] = sum(s.values(), ZERO)
    if owner == "disregarded LLC":
        if s["4"]:
            raise refuse('State NY Corporation', 'n/a', f"{p}: a disregarded LLC pays the flat $25 fee and enters no income.", f"{p}: a disregarded LLC pays the flat $25 fee and enters no income.")
        return {"7": Decimal(25), "8": Decimal(25)}
    if owner == "regular partnership" and s["4"] < 1000000:
        s["5"] = ZERO       # no fee and no form
        return s
    s["5"] = Decimal(500) if owner == "regular partnership" and s["4"] == 1000000 else _minimum("LLC", s["4"], 12)
    s["8"] = s["5"]
    return s
