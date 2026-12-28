"""New Jersey 2025 Form NJ-1041, fiduciary return, with Schedules A, B, C, E, NJ-BUS-1 (totals) and NJ-BUS-2.

Sources (pinned in data/nj-2025-sources-sha256.json): 1041-2025.pdf, 1041i-2025.pdf (tax table to $110,000, rate schedule on page 27).
  Net losses of one income category do not reduce another. 14 = 6 to 13; 16 = 14 - 48A; 18 = $1,000 by the months covered; 20 = Schedule NJ-BUS-2;
  23 = 16 - 22; nonresident: 26 = 16a / 16, 27 = the tax x 26; Schedule C: 51 = tax x 49 / 50, 53 = the lesser of 51 and 52;
  38 = 34 + 35c + 36c + 37. Gross income of $10,000 or less (by the months covered) has no tax and the return goes on at line 34.
Readings: income below $110,000 uses the middle of its $50 table row, which gives every row of the table; line 26 is kept to 0.01%.
Refused: unreviewed input, more than four beneficiaries, Schedule E on a resident return, Schedule C on a nonresident return, line 49 above line 50,
  a credit above the tax, NJBEST above $10,000 or with gross income above $200,000, distributed amounts above the amounts received.
Entered, not computed: the sales behind line 43, GIT-317, NJ-2210, GIT-DEP. Not built: NJ-NR-A (Schedule D), a second jurisdiction, grantor trusts.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import Sheet, ZERO, count, form_lines, nonneg, whole
from taxora.entry_state_tables import rows
from taxora.release_scope import require_state_package
from taxora.state_nj_nj1040 import tax_on_taxable_income
from .diagnostics import refuse

ENTRY_CHOICES = {"residency": ("resident", "nonresident")}
ENTRY_TABLES = {
    "income": form_lines("6 Interest; 7 Dividends; 13 Other income"),
    "gains": form_lines("43 Sales of property, net; 44 Capital gain distributions; 45 Other net gains"),
    "business": form_lines("1 Net profits from business; 2 Rents, royalties, patents; 3 Partnership income; 4 S corporation income;"
                           " 5 Loss carryforward from 2024 (NJ-BUS-2)"),
    "beneficiaries": rows(("income", "A Total income"), ("nj_income", "B NJ source income"), ("tax_paid", "C Tax paid by partnerships"),
                          ("alternative_credit", "D Alternative income tax credit"), limit=4),
    "nj_income": form_lines("1 Interest; 2 Dividends; 3 Business; 4 Dispositions of property; 5 Rents, royalties, patents; 6 Partnerships;"
                            " 7 S corporations; 8 Other"),
    "deductions": form_lines("17 Commissions on income; 19 Health Enterprise Zone; 21 NJBEST"),
    "other_jurisdiction": form_lines("49 Income taxed by both; 52 Tax paid to the other jurisdiction"),
    "payments": form_lines("30 Sheltered workshop credit; 32 Underpayment interest; 34 Tax previously paid; 35a Tax paid by partnerships;"
                           " 36a Alternative income tax credit; 37 Withholding; 41 Credit to 2026")}
ENTRY_CAPTIONS = {"gains": "Schedule A", "business": "Schedule NJ-BUS-1 totals (losses allowed)", "beneficiaries": "Schedule B distributions",
                  "nj_income": "Schedule E (nonresident)", "other_jurisdiction": "Schedule C", "months": "Months covered by the return"}


def fiduciary_tax(taxable_income):
    require_state_package("NJ")
    t = nonneg("New Jersey NJ-1041", "taxable income", taxable_income)
    return tax_on_taxable_income(filing_status="single", taxable_income=str(t // 50 * 50 + 25 if t < 110000 else t))


def compute_nj1041(*, residency="resident", months=12, income=None, gains=None, business=None, beneficiaries=(), nj_income=None, deductions=None,
                   other_jurisdiction=None, payments=None, reviewed=False):
    require_state_package("NJ")
    p = "New Jersey NJ-1041"
    if not reviewed:
        raise refuse('State NJ 1041', 'n/a', f"{p} input must be reviewed.", f"{p} input must be reviewed.")
    if residency not in ENTRY_CHOICES["residency"]:
        raise refuse('State NJ 1041', 'n/a', f"{p}: residency must be resident or nonresident.", f"{p}: residency must be resident or nonresident.")
    resident, months = residency == "resident", count(p, "months", months)
    if not 1 <= months <= 12:
        raise refuse('State NJ 1041', 'n/a', f"{p}: months must be from 1 to 12.", f"{p}: months must be from 1 to 12.")
    if resident == bool(nj_income) or (other_jurisdiction and not resident):
        raise refuse('State NJ 1041', 'n/a', f"{p}: Schedule E is needed for nonresidents only, and Schedule C is for residents.", f"{p}: Schedule E is needed for nonresidents only, and Schedule C is for residents.")
    s = Sheet(p).typed(income, "6 7 13", label="income line")
    s.typed(gains, "44", "43 45", label="Schedule A line")
    s.total("46", "43 44 45", least=0)
    x = Sheet(p + " Schedule NJ-BUS-1", "x").typed(business, "5", "1 2 3 4", label="line")
    s["9"] = s["46"]
    for line, part in (("8", "1"), ("10", "2"), ("11", "3"), ("12", "4")):
        s[line] = max(x(part), ZERO)
    s.total("14", "6:13")
    people = [r for r in beneficiaries if any(r.values())]
    if len(people) > 4:
        raise refuse('State NJ 1041', 'n/a', f"{p} Schedule B has room for four beneficiaries.", f"{p} Schedule B has room for four beneficiaries.")
    for k, name in zip("abcd", ("income", "nj_income", "tax_paid", "alternative_credit")):
        for n, r in enumerate(people, 1):
            s[f"47{k}{n}"] = nonneg(p, f"line 47 column {k.upper()}", r.get(name) or 0)
        s["48" + k] = sum((s(f"47{k}{n}") for n in range(1, 5)), ZERO)
    s["15"] = s["48a"]
    s.total("16", "14 -15")
    s["33"], w, e = ZERO, Sheet(p + " Schedule NJ-BUS-2", "w"), Sheet(p + " Schedule E", "e")
    s.typed(payments, "30 32 34 35a 36a 37 41", label="payment line")
    if s["14"] > Decimal(10000) * months / 12:
        s.typed(deductions, "17 19 21", label="deduction line")
        if s("21") and (s("21") > 10000 or s["14"] > 200000):
            raise refuse('State NJ 1041', '21', f"{p} line 21: at most $10,000, with gross income of $200,000 or less.", f"{p} line 21: at most $10,000, with gross income of $200,000 or less.")
        s["18"] = whole(Decimal(1000) * months / 12)
        if any(x(n) < 0 for n in "1234") or x("5"):
            for n, line in zip("1234", ("8", "10", "11", "12")):
                w[f"w{n}a"], w[f"w{n}b"] = s[line], x(n)
            w["w5b"] = x("5")
            w["w7"] = w.total("6a", "1a 2a 3a 4a")
            w["w8"] = max(w.total("6b", "1b 2b 3b 4b -5b"), ZERO)
            w.total("9", "7 -8", least=0)
            s["20"] = w["w11"] = whole(w["w9"] / 2)
            w["w12"] = max(-w["w6b"], ZERO)
        s.total("22", "17:21")
        s["24"] = s.total("23", "16 -22", least=0)
        tax = fiduciary_tax(str(s["24"]))
        if resident:
            s["27"] = tax
        else:
            e.typed(nj_income, "1 2 3 4 5 6 7 8", label="line")
            e.total("9", "1:8")
            e["e10"] = s["48b"]
            s["16a"] = e.total("11", "9 -10", least=0)
            share = s["16a"] / s["16"] if s["16"] > 0 else ZERO
            s["25"] = s["27tax"] = tax
            s["26"] = s["27percent"] = (share * 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            s["27"] = whole(tax * s["26"] / 100)
        if other_jurisdiction:
            s.typed(other_jurisdiction, "49 52", label="Schedule C line")
            s["50"] = s["16"]
            if s("49") > s["50"]:
                raise refuse('State NJ 1041', '49', f"{p} line 49 cannot be more than line 50.", f"{p} line 49 cannot be more than line 50.")
            s["51"] = whole(s["27"] * s("49") / s["50"]) if s["50"] > 0 else ZERO
            s["28"] = s["53"] = min(s["51"], s("52"))
        s.total("29", "27 -28")
        s.total("31", "29 -30")
        if s["31"] < 0:
            raise refuse('State NJ 1041', '30', f"{p} line 30 cannot be more than the tax.", f"{p} line 30 cannot be more than the tax.")
        s.total("33", "31 32")
    s["35b"], s["36b"] = s["48c"], s["48d"]
    s.total("35c", "35a -35b")
    s.total("36c", "36a -36b")
    if s["35c"] < 0 or s["36c"] < 0:
        raise refuse('State NJ 1041', 'n/a', f"{p}: more tax or credit is distributed than was received.", f"{p}: more tax or credit is distributed than was received.")
    s.total("38", "34 35c 36c 37")
    s.total("39", "33 -38", least=0)
    s.total("40", "38 -33", least=0)
    if s("41") > s["40"]:
        raise refuse('State NJ 1041', '41', f"{p} line 41 cannot be more than the overpayment.", f"{p} line 41 cannot be more than the overpayment.")
    s.total("42", "40 -41")
    return {**s, **x, **w, **e}
