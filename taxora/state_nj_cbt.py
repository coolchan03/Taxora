"""New Jersey 2025 corporation business tax: CBT-100 (C corporation) and CBT-100S (S corporation), separate filers.

Sources (pinned in data/nj-2025-sources-sha256.json): 25cbt100.pdf, 25cbt100ins.pdf, 25cbt100s.pdf, 25cbt100sins.pdf, for periods ending
July 31, 2025 through June 30, 2026. The returns can only be filed electronically and the posted forms are "for reference only" with their
boxes filled with X, so nothing is printed on them.
  Rates: 6.5% of the whole tax base up to $50,000, 7.5% up to $100,000, 9% above (short periods: $4,166 and $8,333 a month).
  Minimum tax by New Jersey gross receipts (Schedule J line 6): C $500 750 1,000 1,500 2,000; S $375 562 750 1,125 1,500 at under $100,000,
    $250,000, $500,000, $1,000,000 and above; $2,000 in a group with payroll of $5,000,000 or more ($416,667 a month). Never prorated.
  Corporate Transit Fee (CBT-100 line 5): 2.5% of Schedule A Part III line 2 when that line is over $10,000,000.
  Schedule J: line 8 = line 6 / line 7 to six decimals. Schedule R: 9 = 80% owned dividends + half of 50% owned dividends - 5% of all eligible.
  Form 500: older (PNOL) losses first up to income; then losses through July 2023 in full plus the smaller of later losses and 80% of the rest.
  CBT-100S: 11a = 10.75% of nonconsenting shareholders' New Jersey income. Schedule K Parts II and III by line.
Readings: whole dollars; the six-decimal factor rounds half up; Form 500 line 12 is not below zero.
Refused: unreviewed input, credits below the minimum tax unless confirmed, a loss deduction without income, payments above the corporation's own
  tax that do not also cover penalties and shareholder tax (the form does not say how the excess is used), overpayment uses above line 14.
Entered, not computed: Schedule O, P-1, PC, PT, Q and S totals, tax credits, penalties and interest.
Not built: combined returns (CBT-100U), Schedules B, F, H, K Part IV-A to VII, liquidated Schedule K, New Jersey partnership returns.
"""
from decimal import Decimal

from taxora._state_lines import Sheet, ZERO, count, form_lines, nonneg, ratio, whole
from taxora.release_scope import require_state_package
from .diagnostics import refuse

RECEIPTS = ("1 Tangible personal property shipped to New Jersey; 2 Services received in New Jersey; 3 Rentals of property in New Jersey;"
            " 4 Royalties for use in New Jersey; 5 Other New Jersey receipts; 7 Total receipts everywhere")
GOODS = ("1 Inventory at beginning of year; 2 Purchases; 3 Cost of labor; 4 Section 263A costs; 5 Other costs; 7 Inventory at end of year")
C_INCOME = ("1a Gross receipts or sales; 1b Returns and allowances; 2 Cost of goods sold, if Schedule A-2 is blank; 4 Dividends and other inclusions;"
            " 5 Interest; 6 Gross rents; 7 Gross royalties; 8 Capital gain net income; 9 Net gain or loss, Form 4797; 10 Other income;"
            " 12 Compensation of officers; 13 Salaries and wages; 14 Repairs; 15 Bad debts; 16 Rents; 17 Taxes; 18 Interest; 19 Charitable"
            " contributions; 20 Depreciation; 21 Depletion; 22 Advertising; 23 Pension and profit-sharing plans; 24 Employee benefit programs;"
            " 25 Energy efficient buildings deduction; 26 Other deductions")
C_CHANGES = ("2 Other federally exempt income; 3 Interest on government obligations; 4 State taxes deducted; 5 Depreciation added (Schedule S);"
             " 6 Other additions; 9 Depreciation subtracted (Schedule S); 10 Previously taxed dividends (Schedule PT); 11 International banking"
             " facility deduction; 12 Section 78 gross-up; 13a Nonoperational activity (Schedule O); 13b Nonunitary partnership activity"
             " (Schedule P-1); 14 Cannabis licensee deduction; 15 Other deductions")
DIVIDENDS = "1 Total dividends in Schedule A; 2 Schedule PT Section D line 3; 4 From 80% or more owned; 5 From 50% to under 80% owned"
LOSSES = ("a1 PNOL conversion carryover (500-P); a2 PNOL previously deducted; a3 PNOL expired; a4 Excluded discharge of indebtedness; b2 Post-allocation"
          " losses; b3 Previously deducted; b4 Expired; b5 Adjustments; b11 Part from periods beginning after July 31, 2023")
S_INCOME = ("1a Gross receipts or sales; 1b Returns and allowances; 2 Cost of goods sold, if Schedule A-2 is blank; 4 Net gain or loss, Form 4797;"
            " 5 Other income or loss; 7 Compensation of officers; 8 Salaries and wages; 9 Repairs; 10 Bad debts; 11 Rents; 12 Taxes; 13 Interest;"
            " 14a Depreciation; 14b Depreciation claimed elsewhere; 15 Depletion; 16 Advertising; 17 Pension plans; 18 Employee benefit programs;"
            " 19 Other deductions; 22a Gross rental income; 22b Rental expenses; 23a Interest income; 23b Dividend income; 23c Royalty income;"
            " 23d Capital gain net income; 23e Other portfolio income or loss; 24 Net section 1231 gain or loss; 25 Other income or loss;"
            " 26 Section 179 deduction; 27 Portfolio deductions; 28 Other deductions; 30 Charitable contributions")
S_CHANGES = ("33 Interest on government obligations; 34 State income taxes deducted; 35 Taxes paid for the shareholder; 36a Depreciation added;"
             " 36b Depreciation subtracted; 37 Dividend exclusion (Schedule R); 38a Section 78 gross-up; 38b Other deductions (-) and additions;"
             " 38c Other federally exempt income; 42 Converted loss deduction (Form 500S)")
SCHEDULE_K = ("2a Net rental real estate income or loss; 2b Other net rental income or loss; 2c Interest; 2d Dividends; 2e Royalties; 2f Net short-term"
              " capital gain or loss; 2g Net long-term capital gain or loss; 2h Other portfolio income or loss; 2i Net gain or loss, sections 1231"
              " and 179; 2j Other income; 2k Tax-exempt interest; 2l Other tax-exempt income; 4a Interest on other states' bonds; 4b State income"
              " taxes deducted; 4c Expenses of tax-exempt income; 4d Losses, U.S. and New Jersey obligations; 4e Other additions; 6a U.S. interest;"
              " 6b Gains, U.S. and New Jersey obligations; 6c Section 179 expense; 6d Meals and entertainment; 6e Charitable contributions;"
              " 6f Other subtractions; 7 Depreciation adjustment (GIT-DEP), + or -; 1a Part III: nonoperational activity; 1b Part III: nonunitary"
              " partnership income or loss; 5 Part III: nonoperational income; 5a Part III: nonunitary partnership income")
KINDS = ("other", "investment company", "real estate investment trust")
ENTRY_TABLES = {"receipts": form_lines(RECEIPTS), "goods": form_lines(GOODS), "income": form_lines(C_INCOME), "changes": form_lines(C_CHANGES),
                "dividends": form_lines(DIVIDENDS), "losses": form_lines(LOSSES), "s_income": form_lines(S_INCOME),
                "s_changes": form_lines(S_CHANGES), "schedule_k": form_lines(SCHEDULE_K)}
ENTRY_CHOICES = {"kind": KINDS}
ENTRY_CAPTIONS = {"kind": "Type of corporation", "months": "Months in the tax period", "large_group": "Group payroll is $5,000,000 or more",
                  "credits": "Schedule A-3 Part I line 39: tax credits", "refundable_credits": "Schedule A-3 Part II line 6: refundable credits",
                  "credits_below_minimum": "A credit form allows tax below the minimum tax", "half_payment": "Pay 50% now instead of 2026 installments",
                  "federally_taxed_income": "Schedule A Part II line 1: income taxed federally at the corporate level",
                  "loss_deduction": "Schedule A Part II line 4: converted loss deduction (Form 500S)", "receipts": "Schedule J receipts",
                  "nonoperational_income": "Schedule O Part III line 31", "nonunitary_income": "Schedule P-1 Part II line 5",
                  "nonconsenting_income": "Line 10: nonconsenting shareholders' New Jersey income", "partnership_payments": "Payments made by partnerships",
                  "entity_tax_credit": "Line 11b: Form 329 credit", "professional_fees": "Schedule PC Part II line 7", "entities": "Entities in this return (QSSS)"}


def _names(text):
    return " ".join(item.split()[0] for item in text.split(";"))


def _factor(p, s, receipts):
    j = Sheet(p, "j_")
    j.typed(receipts, _names(RECEIPTS), label="Schedule J line")
    j.total("6", "1:5")
    if j("7") <= 0 or j("6") > j("7"):
        raise refuse('State NJ Cbt', 'n/a', f"{p} Schedule J needs total receipts, not below the New Jersey receipts.", f"{p} Schedule J needs total receipts, not below the New Jersey receipts.")
    j["j_8"] = ratio(j("6"), j("7"), 6)
    s.update(j)
    return j("8")


def _goods(p, s, goods, typed):
    if goods:
        g = Sheet(p, "a2_")
        g.typed(goods, _names(GOODS), label="Schedule A-2 line")
        g.total("6", "1:5")
        g.total("8", "6 -7")
        s.update(g)
        if typed and typed != g("8"):
            raise refuse('State NJ Cbt', '2', f"{p} Schedule A line 2 must equal Schedule A-2 line 8.", f"{p} Schedule A line 2 must equal Schedule A-2 line 8.")
        return g("8")
    return typed


def _tax(base, months, rate_base=None):
    rate_base = base if rate_base is None else rate_base
    low, middle = (Decimal(50000), Decimal(100000)) if months == 12 else (Decimal(4166) * months, Decimal(8333) * months)
    rate = "0.065" if rate_base <= low else "0.075" if rate_base <= middle else "0.09"
    return whole(max(base, ZERO) * Decimal(rate))


def _minimum(table, receipts, large_group):
    if large_group:
        return Decimal(2000)
    return Decimal(table[sum(receipts >= x for x in (100000, 250000, 500000, 1000000))])


def _start(p, months, reviewed):
    if not reviewed:
        raise refuse('State NJ Cbt', 'n/a', f"{p} input must be reviewed.", f"{p} input must be reviewed.")
    m = count(p, "months in the tax period", months, 12)
    if not m:
        raise refuse('State NJ Cbt', 'n/a', f"{p}: the tax period must have at least one month.", f"{p}: the tax period must have at least one month.")
    return m


def _credits(p, s, line, tax, minimum, below):
    if s[line] > max(tax, minimum) or (max(tax, minimum) - s[line] < minimum and not below):
        raise refuse('State NJ Cbt', 'n/a', f"{p}: tax credits cannot reduce the tax below the minimum tax unless a credit form allows it.", f"{p}: tax credits cannot reduce the tax below the minimum tax unless a credit form allows it.")
    return max(tax, minimum) - s[line]


def _balance(p, s, own, other, paid, next_year, group):
    """Lines 13 to 17 from the corporation's own tax, the other amounts due and the net payments."""
    n = lambda label, v: nonneg(p, label, v)
    if own < paid < own + other:
        raise refuse('State NJ Cbt', 'n/a', f"{p}: the payments are more than the corporation's tax but do not cover the other amounts due; the form does not say"
                         " how the excess is used.", f"{p}: the payments are more than the corporation's tax but do not cover the other amounts due; the form does not say"
                         " how the excess is used.")
    s["13"] = max(own - paid, ZERO) + (other if paid <= own else ZERO)
    s["14"] = max(paid - own - other, ZERO)
    s["16"], s["17"] = n("line 16", next_year), n("line 17", group)
    s["15"] = s["14"] - s["16"] - s["17"]
    if s["15"] < 0:
        raise refuse('State NJ Cbt', '16', f"{p}: lines 16 and 17 cannot be more than line 14.", f"{p}: lines 16 and 17 cannot be more than line 14.")


def compute_cbt100(*, kind="other", months=12, income=None, goods=None, changes=None, dividends=None, receipts=None, losses=None,
                   nonoperational_income="0", nonunitary_income="0", large_group=False, credits="0", credits_below_minimum=False, public_utility=False,
                   half_payment=False, professional_fees="0", payments="0", partnership_payments="0", refundable_credits="0", earlier_refund="0",
                   penalty_interest="0", credit_to_2026="0", credit_to_group="0", reviewed=False):
    require_state_package("NJ")
    p = "New Jersey CBT-100"
    m = _start(p, months, reviewed)
    if kind not in KINDS:
        raise refuse('State NJ Cbt', 'n/a', f"{p}: the type of corporation must be one of " + ", ".join(KINDS) + ".", f"{p}: the type of corporation must be one of " + ", ".join(KINDS) + ".")
    n = lambda label, v: nonneg(p, label, v)
    s = {}
    a = Sheet(p, "a_")
    a.typed(income, "1a 1b 2 4 5 6 7 8 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26", "9 10", label="Schedule A Part I line")
    a.total("1c", "1a -1b")
    a["a_2"] = _goods(p, s, goods, a("2"))
    a.total("3", "1c -2")
    a.total("11", "3:10")
    a.total("27", "12:26")
    a.total("28", "11 -27")
    r = Sheet(p, "r_")
    if dividends:
        r.typed(dividends, "1 2 4 5", label="Schedule R line")
        r.total("3", "1 -2")
        if r("4") + r("5") > r("3"):
            raise refuse('State NJ Cbt', '4', f"{p} Schedule R lines 4 and 5 cannot be more than line 3.", f"{p} Schedule R lines 4 and 5 cannot be more than line 3.")
        r["r_6"] = whole(r("5") / 2)
        r.total("7", "4 6")
        r["r_8"] = whole(r("3") * Decimal("0.05"))
        r.total("9", "7 -8", 0)
    b = Sheet(p, "b_")
    b.typed(changes, _names(C_CHANGES).replace("13a 13b", ""), "13a 13b", label="Schedule A Part II line")
    b["b_1"], b["b_8"] = a("28"), r("9")
    b.total("7", "1:6")
    b.total("16", "8:12 13a 13b 14 15")
    b.total("17", "7 -16")
    b["b_18"] = _factor(p, s, receipts)
    b["b_19"] = whole(b("17") * b("18"))
    f = Sheet(p, "l_")
    if losses:
        if b("19") <= 0:
            raise refuse('State NJ Cbt', '19', f"{p}: Form 500 is completed only when Schedule A Part II line 19 is positive.", f"{p}: Form 500 is completed only when Schedule A Part II line 19 is positive.")
        f.typed(losses, _names(LOSSES), label="Form 500 line")
        f.total("a5", "a1 -a2 -a3 -a4", 0)
        f["l_a7"] = min(f("a5"), b("19"))
        f.total("b6", "b2 -b3 -b4 -b5", 0)
        if f("b11") > f("b6"):
            raise refuse('State NJ Cbt', 'n/a', f"{p} Form 500 line B11 cannot be more than line B6.", f"{p} Form 500 line B11 cannot be more than line B6.")
        f["l_b9"] = b("19") - f("a7")
        f.total("b10", "b6 -b11")
        f.total("b12", "b9 -b10", 0)
        f["l_b13"] = whole(f("b12") * Decimal("0.8"))
        f["l_b14"] = f("b10") + min(f("b11"), f("b13"))
        f["l_b15"] = min(f("b9"), f("b14"))
        f.total("c3", "a7 b15")
    b["b_20"] = f("c3")
    b["b_21"] = max(b("19") - b("20"), ZERO)
    c = Sheet(p, "c_")
    c["c_1"] = b("21")
    line, share = {"other": ("2c", "1"), "investment company": ("2a", "0.4"), "real estate investment trust": ("2b", "0.04")}[kind]
    c["c_" + line] = net = whole(c("1") * Decimal(share))
    c["c_3a"], c["c_3b"] = n("Schedule A Part III line 3a", nonoperational_income), n("Schedule A Part III line 3b", nonunitary_income)
    c["c_4"] = net + c("3a") + c("3b")
    for part in (a, r, b, f, c):
        s.update(part)
    s["1"] = c("4")
    s["2a"] = _tax(s["1"], m)
    s["2b"] = _minimum((500, 750, 1000, 1500, 2000), s["j_6"], large_group)
    s["3"] = n("line 3", credits)
    s["4"] = _credits(p, s, "3", s["2a"], s["2b"], credits_below_minimum)
    s["5"] = whole(net * Decimal("0.025")) if net > 10000000 and not public_utility else ZERO
    s["6"] = s["4"] + s["5"]
    if half_payment and s["6"] > 1500:
        raise refuse('State NJ Cbt', '7', f"{p} line 7 applies only if line 6 is $1,500 or less.", f"{p} line 7 applies only if line 6 is $1,500 or less.")
    s["7"] = whole(s["6"] / 2) if half_payment else ZERO
    s["8"] = n("line 8", professional_fees)
    s["9"] = s["6"] + s["7"] + s["8"]
    s["10a"], s["10b"], s["10c"] = n("line 10a", payments), n("line 10b", partnership_payments), n("line 10c", refundable_credits)
    s["10d"] = s["10a"] + s["10b"] + s["10c"]
    s["10e"] = n("line 10e", earlier_refund)
    s["10f"] = s["10d"] - s["10e"]
    s["11"] = max(s["9"] - s["10f"], ZERO)
    s["12"] = n("line 12", penalty_interest)
    _balance(p, s, s["9"], s["12"], s["10f"], credit_to_2026, credit_to_group)
    return s


def compute_cbt100s(*, months=12, s_income=None, goods=None, s_changes=None, receipts=None, federally_taxed_income="0", loss_deduction="0",
                    nonoperational_income="0", large_group=False, qsss_minimum_tax="0", entities=1, credits="0", credits_below_minimum=False,
                    half_payment=False, professional_fees="0", payments="0", partnership_payments="0", refundable_credits="0", earlier_refund="0",
                    nonconsenting_income="0", entity_tax_credit="0", penalty_interest="0", credit_to_2026="0", credit_to_group="0", schedule_k=None,
                    reviewed=False):
    require_state_package("NJ")
    p = "New Jersey CBT-100S"
    m = _start(p, months, reviewed)
    n = lambda label, v: nonneg(p, label, v)
    s = {}
    a = Sheet(p, "a_")
    a.typed(s_income, "1a 1b 2 7 8 9 10 11 12 13 14a 14b 15 16 17 18 19 22a 22b 23a 23b 23c 26 27 28 30", "4 5 23d 23e 24 25", label="Schedule A line")
    a.total("1c", "1a -1b")
    a["a_2"] = _goods(p, s, goods, a("2"))
    a.total("3", "1c -2")
    a.total("6", "3:5")
    a.total("14c", "14a -14b")
    a.total("20", "7:13 14c 15:19")
    a.total("21", "6 -20")
    a.total("22c", "22a -22b")
    a.total("29", "21 22c 23a 23b 23c 23d 23e 24 25 -26 -27 -28")
    if a("30") > whole(max(a("29"), ZERO) * Decimal("0.1")):
        raise refuse('State NJ Cbt', '30', f"{p} Schedule A line 30 is limited to 10% of line 29.", f"{p} Schedule A line 30 is limited to 10% of line 29.")
    a.total("31", "29 -30")
    a["a_32"] = a("31")
    a.typed(s_changes, _names(S_CHANGES).replace("38b", ""), "38b", label="Schedule A line")
    a.total("39", "32 33 34 35 36a -36b -37 -38a 38b 38c")
    a["a_40"] = factor = _factor(p, s, receipts)
    a["a_41"] = whole(a("39") * factor)
    if a("42") > max(a("41"), ZERO):
        raise refuse('State NJ Cbt', '42', f"{p} Schedule A line 42 cannot be more than line 41.", f"{p} Schedule A line 42 cannot be more than line 41.")
    a["a_43"] = max(a("41") - a("42"), ZERO)
    s.update(a)
    b = Sheet(p, "b_")
    b["b_1"] = Sheet(p).typed({"1": federally_taxed_income}, "", "1", label="Schedule A Part II line")("1")
    b["b_2"], b["b_3"] = factor, whole(b("1") * factor)
    b["b_4"] = n("Schedule A Part II line 4", loss_deduction)
    if b("4") > max(b("3"), ZERO):
        raise refuse('State NJ Cbt', '4', f"{p} Schedule A Part II line 4 cannot be more than line 3.", f"{p} Schedule A Part II line 4 cannot be more than line 3.")
    b.total("5", "3 -4")
    s.update(b)
    extra = n("Schedule O Part III line 31", nonoperational_income)
    s["1"] = max(b("5"), ZERO)
    s["2a"] = _tax(s["1"], m, s["1"] + extra)
    s["2b"] = _minimum((375, 562, 750, 1125, 1500), s["j_6"], large_group)
    groups = count(p, "entities in the return", entities)
    if not groups or (groups == 1) != (n("QSSS minimum tax", qsss_minimum_tax) == 0):
        raise refuse('State NJ Cbt', '1', f"{p}: a return with qualified subchapter S subsidiaries needs their number and the minimum tax from Schedule Q line 1.", f"{p}: a return with qualified subchapter S subsidiaries needs their number and the minimum tax from Schedule Q line 1.")
    if groups > 1:
        s["2b"] = n("QSSS minimum tax", qsss_minimum_tax)
    s["3"] = n("line 3", credits)
    s["4"] = _credits(p, s, "3", s["2a"], s["2b"], credits_below_minimum)
    s["5a"] = Decimal(1500 * groups)
    if half_payment and s["4"] > s["5a"]:
        raise refuse('State NJ Cbt', '5b', f"{p} line 5b applies only if line 4 is not more than line 5a.", f"{p} line 5b applies only if line 4 is not more than line 5a.")
    s["5b"] = whole(s["4"] / 2) if half_payment else ZERO
    s["6"] = n("line 6", professional_fees)
    s["7"] = s["4"] + s["5b"] + s["6"]
    s["8a"], s["8b"], s["8c"] = n("line 8a", payments), n("line 8b", partnership_payments), n("line 8c", refundable_credits)
    s["8d"] = s["8a"] + s["8b"] + s["8c"]
    s["8e"] = n("line 8e", earlier_refund)
    s["8f"] = s["8d"] - s["8e"]
    s["9"] = max(s["7"] - s["8f"], ZERO)
    s["10"] = n("line 10", nonconsenting_income)
    s["11a"] = whole(s["10"] * Decimal("0.1075"))
    s["11b"] = n("line 11b", entity_tax_credit)
    if s["11b"] > s["11a"]:
        raise refuse('State NJ Cbt', '11b', f"{p} line 11b cannot be more than line 11a.", f"{p} line 11b cannot be more than line 11a.")
    s["11c"] = s["11a"] - s["11b"]
    s["12"] = n("line 12", penalty_interest)
    _balance(p, s, s["7"], s["11c"] + s["12"], s["8f"], credit_to_2026, credit_to_group)
    if schedule_k:
        k = Sheet(p, "k_")
        gains = "2a 2b 2f 2g 2h 2i 2j 7 1a 1b"
        k.typed(schedule_k, " ".join(x for x in _names(SCHEDULE_K).split() if x not in gains.split()), gains, label="Schedule K line")
        t = Sheet(p, "k3_")
        for line in ("1a", "1b", "5", "5a"):
            if "k_" + line in k:
                t["k3_" + line] = k.pop("k_" + line)
        k["k_1"] = a("21")
        k.total("2", "2a 2b 2c 2d 2e 2f 2g 2h 2i 2j 2k 2l")
        k.total("3", "1 2")
        k.total("4", "4a 4b 4c 4d 4e")
        k.total("5", "3 4")
        k.total("6", "6a 6b 6c 6d 6e 6f")
        k.total("8", "5 -6 7")
        t["k3_1"] = k("8")
        t.total("2", "1 -1a -1b")
        t["k3_3"], t["k3_4"] = factor, whole(t("2") * factor)
        t.total("6", "4 5 5a")
        t["k3_7"] = max(s["2a"] - s["3"], ZERO)
        t.total("8", "6 -7")
        t.total("9", "1 -6")
        s.update(k)
        s.update(t)
    return s
