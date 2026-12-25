"""Iowa 2025 Form IA 1041, fiduciary return, with Schedules A, B, C and E.

Sources (pinned in data/ia-2025-sources-sha256.json): ia1041-2025.pdf, ia1041i-2025.pdf.
  9 = 1 to 8; 17 = 10 to 16; 18 = 9 - 17; 19 = Schedule A; 20 = 18 + 19; 21 = Schedule B line 15; 25 = 20 - 21 - 22; 26 = 3.8%; 28 = 25% of the
  federal Form 4972 tax; 32 = $40 or the tax; 33 = Schedule C (part-year and nonresident); 44 = 39 to 43; 48 = 45 + 47.
  Schedule B: 7 = 1 to 6, not below 0; 13 = 11 - 12; 14 = 7 - 2; 15 = the smaller, not below 0.
  Schedule C: 25 = column B / column A to 0.0001%, 26 = 100% - 25, 30 = (27 - 28) x 26. Schedule E: 3.8% of the ESBT income.
Readings: Schedule C line 25 is zero when either taxable income is zero or less; a refund already received above line 46a is added to line 48.
Refused: unreviewed input, Schedule C amounts on a resident return, an out-of-state credit on a nonresident return, credits above the tax.
Entered, not computed: IA 103, IA 130FID, IA 148, IA 4136, Schedule CC, penalty and interest. Not built: IA PTE-C, IA 1041 K-1.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import Sheet, ZERO, form_lines, nonneg, whole
from taxora.release_scope import require_state_package
from .diagnostics import refuse

RATE = Decimal("0.038")
INCOME = "1 Interest; 2 Ordinary dividends; 3 Business income or loss; 4 Capital gain or loss; 5 Rents, partnerships, other trusts; 6 Farm income or loss;" \
         " 7 Ordinary gain or loss; 8 Other income"
DEDUCTIONS = "10 Interest expense; 11 Taxes; 12 Fiduciary fees; 13 Charitable deduction; 14 Attorney and preparer fees; 15 Other deductions;" \
             " 16 Net operating loss"
LOSSES = "3 4 5 6 7 8"
ENTRY_CHOICES = {"residency": ("resident", "part-year", "nonresident")}
ENTRY_TABLES = {
    "income": form_lines(INCOME), "deductions": form_lines(DEDUCTIONS + "; 22 Qualified business income deduction"),
    "modifications": form_lines("a1 Foreign and other states' interest; a2 Dividends not in federal income; a4 Other additions; b1 U.S. interest;"
                                " b2 U.S. dividends; b6 Other subtractions"),
    "distributions": form_lines("2 Adjusted tax-exempt income; 3 Federal Schedule B line 3; 4 Federal Schedule B line 4; 5 Federal Schedule B line 5;"
                                " 8 Accounting income (complex trust); 9 Required to be distributed; 10 Other amounts distributed;"
                                " 12 Exempt income in distributions"),
    "iowa_source": form_lines(INCOME + "; " + DEDUCTIONS + "; 18 Iowa modifications; 20 Distributions to beneficiaries;"
                              " 21 Qualified business income deduction"),
    "esbt": form_lines("1 Federal ESBT income; 2 Iowa additions; 3 Iowa deductions; 5b Nonrefundable credits; 6 Iowa source income"),
    "taxes": form_lines("27 IA 103 tax; 35 Out-of-state credit (IA 130FID); 37 Other nonrefundable credits (IA 148)"),
    "payments": form_lines("39 Withholding; 40 Estimated and other payments; 41 Composite and PTET credit; 42 Motor fuel credit;"
                           " 43 Other refundable credits; 46b Earlier refunds (amended); 47a Penalty; 47b Interest")}
ENTRY_CAPTIONS = {"modifications": "Schedule A modifications", "distributions": "Schedule B distributions", "iowa_source": "Schedule C Iowa column",
                  "esbt": "Schedule E ESBT", "lump_sum_tax": "Federal Form 4972 tax"}


def _percent(top, bottom):
    share = min(top / bottom, Decimal(1)) if top > 0 and bottom > 0 else ZERO
    return (share * 100).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


def compute_ia1041(*, residency="resident", income=None, deductions=None, modifications=None, distributions=None, iowa_source=None, esbt=None,
                   lump_sum_tax=0, taxes=None, payments=None, reviewed=False):
    require_state_package("IA")
    p = "Iowa IA 1041"
    if not reviewed:
        raise refuse('State IA 1041', 'n/a', f"{p} input must be reviewed.", f"{p} input must be reviewed.")
    if residency not in ENTRY_CHOICES["residency"]:
        raise refuse('State IA 1041', 'n/a', f"{p}: residency must be one of " + ", ".join(ENTRY_CHOICES["residency"]) + ".", f"{p}: residency must be one of " + ", ".join(ENTRY_CHOICES["residency"]) + ".")
    resident = residency == "resident"
    if resident and iowa_source:
        raise refuse('State IA 1041', 'n/a', f"{p}: Schedule C is for part-year residents and nonresidents.", f"{p}: Schedule C is for part-year residents and nonresidents.")
    s = Sheet(p).typed(income, "1 2", LOSSES, label="income line")
    s.typed(deductions, "10 11 12 13 14 15 16 22", label="deduction line")
    s.total("9", "1:8")
    s.total("17", "10:16")
    s.total("18", "9 -17")
    m = Sheet(p + " Schedule A", "m").typed(modifications, "a1 a2 a4 b1 b2 b6", label="line")
    m.total("a5", "a1 a2 a4")
    m.total("b7", "b1 b2 b6")
    s["19"] = m.total("b8", "a5 -b7")
    s.total("20", "18 19")
    d = Sheet(p + " Schedule B", "d")
    s["21"] = ZERO
    if distributions:
        d.typed(distributions, "2 3 5 8 9 10 12", "4", label="line")
        d["d1"] = max(s["20"], s("4")) if s["20"] < 0 and s("4") < 0 else s["20"]
        d["d6"] = -s("4")
        d.total("7", "1 2 3 4 5 6", least=0)
        d.total("11", "9 10")
        d.total("13", "11 -12")
        d.total("14", "7 -2")
        s["21"] = d["d15"] = max(min(d["d13"], d["d14"]), ZERO)
    s.total("24", "21 22")
    s.total("25", "20 -24")
    s["26"] = whole(max(s["25"], ZERO) * RATE)
    s["28"] = whole(nonneg(p, "Form 4972 tax", lump_sum_tax) / 4)
    s.typed(taxes, "27 35 37", label="tax line")
    e = Sheet(p + " Schedule E", "e")
    if esbt:
        e.typed(esbt, "2 3 5b", "1 6", label="line")
        e.total("4", "1 2 -3")
        e["e5a"] = whole(max(e["e4"], ZERO) * RATE)
        e.total("5c", "5a -5b", least=0)
        if resident:
            s["30"] = e["e5c"]
        else:
            e["e7"] = _percent(e("6"), e["e4"])
            s["30"] = e["e8"] = whole(e["e5c"] * e["e7"] / 100)
    s.total("31", "26 27 28 30")
    s["32"] = min(Decimal(40), s["31"])
    c = Sheet(p + " Schedule C", "c")
    if not resident:
        for n in [*range(1, 9), *range(10, 17)]:
            c[f"c{n}a"] = s(str(n))
        c["c18a"], c["c20a"], c["c21a"] = s["19"], s["21"], s("22")
        c.typed({str(k) + "b": v for k, v in (iowa_source or dict()).items()}, "1b 2b 10b 11b 12b 13b 14b 15b 16b 20b 21b",
                " ".join(n + "b" for n in LOSSES.split()) + " 18b", label="line")
        for k in "ab":
            c.total("9" + k, " ".join(f"{n}{k}" for n in range(1, 9)))
            c.total("17" + k, " ".join(f"{n}{k}" for n in range(10, 17)))
            c.total("19" + k, f"9{k} -17{k} 18{k}")
            c.total("23" + k, f"20{k} 21{k}")
            c.total("24" + k, f"19{k} -23{k}")
        c["c25"] = _percent(c["c24b"], c["c24a"])
        c["c26"], c["c27"], c["c28"] = 100 - c["c25"], s["26"], s["32"]
        c.total("29", "27 -28", least=0)
        s["33"] = c["c30"] = whole(c["c29"] * c["c26"] / 100)
        if s("35"):
            raise refuse('State IA 1041', '35', f"{p} line 35: nonresident and part-year returns use Schedule C.", f"{p} line 35: nonresident and part-year returns use Schedule C.")
    s.total("34", "31 -32 -33")
    s.total("36", "34 -35")
    s.total("38", "36 -37")
    if s["36"] < 0 or s["38"] < 0:
        raise refuse('State IA 1041', 'n/a', f"{p}: nonrefundable credits cannot be more than the tax.", f"{p}: nonrefundable credits cannot be more than the tax.")
    s.typed(payments, "39 40 41 42 43 46b 47a 47b", label="payment line")
    s.total("44", "39:43")
    s.total("45", "38 -44", least=0)
    s.total("46a", "44 -38", least=0)
    s.total("46c", "46a -46b", least=0)
    s.total("47", "47a 47b")
    s["48"] = s["45"] + s["47"] + max(s("46b") - s["46a"], ZERO)
    return {**s, **m, **d, **c, **e}
