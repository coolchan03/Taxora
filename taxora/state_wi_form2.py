"""Wisconsin 2025 Form 2, fiduciary income tax for estates or trusts, with Schedules A and B.

Sources (pinned in data/wi-2025-sources-sha256.json): 2025-Form2f.pdf, 2025-Form2-Inst.pdf (its tax table equals the single column of Form 1).
  Schedule A column 2 goes to lines 2 and 4; Schedule B column 2 goes to Schedule A line 1 when positive and line 7 when negative.
  5 = 3 - 4; 6c = 6a + 6b; 10 = 6c - 9; 11d = 11a + 11b + 11c; 19 = 17 - 18; 20 or 23 = the balance with 11d; underpayment interest reduces an
  overpayment. Bankruptcy estates enter the Form 1 tax; a composite of qualified funeral trusts of $14,680 or less is taxed at 3.5%.
Refused: unreviewed input, Schedule A or B amounts together with Schedule NR amounts, a 2026 credit above the overpayment.
Schedule NR (I-052, pinned 2025-ScheduleNR.pdf): Part I columns a-c with 9 = 1-8, 17 = 10-16, 18 = 9 - 17, 23 = 19-22, 24 = 18 - 23 (lines 11
  and 21 not deductible for Wisconsin); Part II 3 = 2 - 1 and 4 = 1 - 2 when positive, the signed differences giving the
  instructions' results for negative amounts; computed when given as schedule_nr_lines, otherwise lines 2 and 4 are typed.
Entered, not computed: Schedule NR Part I amounts, Schedules ESBT, CR, OS, FC, 2M and 2WD, and Schedule U unless given as
schedule_u (state_wi_schedule_u: line 1 = line 10, 2 = lines 14a, 14b and 15, 5 = line 12). Not built: Schedule C basis
  differences, Schedule 2K-1.
"""
from decimal import Decimal

from taxora._state_lines import Sheet, ZERO, form_lines, nonneg, signed, whole
from taxora.entry_state_tables import grid
from taxora.release_scope import require_state_package
from taxora.state_wi_form1 import tax

KINDS = ("estate or trust", "bankruptcy estate", "qualified funeral trusts of $14,680 or less")
ENTRY_CHOICES = {"kind": KINDS}
ENTRY_TABLES = {
    "schedule_a": grid((("2", "Municipal interest"), ("3", "Taxes deducted"), ("4", "Capital gain adjustment, addition"), ("5", "Other additions"),
                        ("8", "U.S. interest"), ("9", "Capital gain adjustment, subtraction"), ("10", "State tax refunds"), ("11", "Other subtractions")),
                       ("a", "Distributable"), ("b", "Not distributable")),
    "schedule_b": form_lines("a Distributable; b Not distributable"),
    "schedule_nr": form_lines("2 Additions (Schedule NR); 4 Subtractions (Schedule NR)"),
    "taxes": form_lines("6b ESBT tax; 7 Nonrefundable credits (CR); 8 Tax paid to another state (OS); 11b Sales and use tax;"
                        " 11c Inconsistent basis penalty"),
    "payments": form_lines("12 Withholding; 13 Estimated payments; 14a Farmland preservation (FC); 14b Farmland preservation (FC-A);"
                           " 15 Refundable credits (CR); 16 Paid with original return; 18 Refund on original return; 22 Applied to 2026;"
                           " 24 Underpayment interest")}
ENTRY_CAPTIONS = {"schedule_b": "Schedule B adjustment (may be negative)", "schedule_nr": "Part-year or nonresident amounts",
                  "form_1_tax": "Bankruptcy estate: tax from Form 1 line 27"}


NR_INCOME, NR_DEDUCTIONS, NR_OTHER = tuple(str(n) for n in range(1, 9)), tuple(str(n) for n in range(10, 17)), ("19", "20", "21", "22")
NR_LOSSES = ("3", "4", "5", "6", "7", "8")


def figure_schedule_nr(lines, federal_income):
    """Schedule NR (I-052) Part I lines 1-8, 10-16 and 19-22 in columns a (federal), b (Wisconsin) and c (non-Wisconsin),
    each {"a", "b", "c"}; Part II from Form 2 line 1 (federal_income) and Part I line 24 column b."""
    require_state_package("WI")
    p = "Wisconsin Schedule NR"
    given = dict(lines or {})
    extra = set(given) - set(NR_INCOME + NR_DEDUCTIONS + NR_OTHER)
    if extra:
        raise ValueError(f"{p} has no entry line {sorted(extra)[0]}; enter lines 1-8, 10-16 and 19-22.")
    l = {}
    for k in NR_INCOME + NR_DEDUCTIONS + NR_OTHER:
        row = given.get(k) or {}
        if not isinstance(row, dict) or set(row) - set("abc"):
            raise ValueError(f"{p} line {k}: give columns a (federal), b (Wisconsin) and c (non-Wisconsin).")
        for c in "abc":
            v = row.get(c)
            v = "0" if v in (None, "") else str(v)
            l[k + c] = signed(v) if k in NR_LOSSES else nonneg(p, f"line {k} column {c}", v)
        if k in ("11", "21") and l[k + "b"]:
            raise ValueError(f"{p} line {k} is not deductible for Wisconsin; leave column b empty.")
    for c in "abc":
        l["9" + c] = sum((l[k + c] for k in NR_INCOME), ZERO)
        l["17" + c] = sum((l[k + c] for k in NR_DEDUCTIONS), ZERO)
        l["18" + c] = l["9" + c] - l["17" + c]
        l["23" + c] = sum((l[k + c] for k in NR_OTHER), ZERO)
        l["24" + c] = l["18" + c] - l["23" + c]
    l["II1"], l["II2"] = signed(str(federal_income)), l["24b"]
    l["II3"], l["II4"] = max(l["II2"] - l["II1"], ZERO), max(l["II1"] - l["II2"], ZERO)
    return l


def compute_wi_form2(*, kind="estate or trust", federal_taxable_income="0", schedule_a=None, schedule_b=None, schedule_nr=None, form_1_tax=0, taxes=None,
                     payments=None, schedule_nr_lines=None, schedule_u=None, reviewed=False):
    require_state_package("WI")
    p = "Wisconsin Form 2"
    if not reviewed:
        raise ValueError(f"{p} input must be reviewed.")
    if kind not in KINDS:
        raise ValueError(f"{p}: the kind must be one of " + ", ".join(KINDS) + ".")
    s, a = Sheet(p), Sheet(p + " Schedule A", "a").columns(schedule_a, {n: "b" if n in "49" else "ab" for n in ("2", "3", "4", "5", "8", "9", "10", "11")})
    b = Sheet(p + " Schedule B", "b").typed(schedule_b, "", "a b", label="column")
    nr = None
    if schedule_nr_lines is not None:
        if schedule_nr or a or b or kind == KINDS[1]:
            raise ValueError(f"{p}: Schedule NR lines replace the typed Schedule NR amounts and Schedules A and B.")
        nr = figure_schedule_nr(schedule_nr_lines, federal_taxable_income)
        s["2"], s["4"] = nr["II3"], nr["II4"]
    elif schedule_nr:
        if a or b:
            raise ValueError(f"{p}: part-year and nonresident returns use Schedule NR instead of Schedules A and B.")
        s.typed(schedule_nr, "2 4", label="Schedule NR line")
    elif a or b:
        a["a1b"], a["a7b"] = max(b("b"), ZERO), max(-b("b"), ZERO)
        s["2"] = a["a6b"] = sum((a(f"{n}b") for n in range(1, 6)), ZERO)
        s["4"] = a["a12b"] = sum((a(f"{n}b") for n in range(7, 12)), ZERO)
    bankrupt = nonneg(p, "Form 1 tax", form_1_tax)
    if bankrupt and kind != KINDS[1]:
        raise ValueError(f"{p}: only a bankruptcy estate enters the Form 1 tax.")
    if kind == KINDS[1]:
        if signed(federal_taxable_income) or "2" in s:
            raise ValueError(f"{p}: a bankruptcy estate leaves lines 1 to 5 blank.")
        s["6a"] = bankrupt
    else:
        s["1"] = signed(federal_taxable_income)
        s.total("3", "1 2")
        s.total("5", "3 -4")
        income = max(s["5"], ZERO)
        s["6a"] = whole(income * Decimal("0.035")) if kind == KINDS[2] else tax("single", str(income))
    s.typed(taxes, "6b 7 8 11b 11c", label="tax line")
    s.total("6c", "6a 6b")
    s.total("9", "7 8")
    s["11a"] = s.total("10", "6c -9", least=0)
    s.total("11d", "11a 11b 11c")
    s.typed(payments, "12 13 14a 14b 15 16 18 22 24", label="payment line")
    form_u = None
    if schedule_u is not None:
        from taxora.state_wi_schedule_u import compute_schedule_u
        given = dict(schedule_u)
        if s("24") or {"net_tax", "refundable_credits", "withholding"} & set(given):
            raise ValueError(f"{p}: Schedule U takes lines 1, 2 and 5 from Form 2 and fills line 24; clear the typed interest.")
        if given.get("prior_year_tax") not in (None, "") and s("5") >= 20000:
            raise ValueError(f"{p} Schedule U line 7: an estate or trust with 2025 taxable income of $20,000 or more "
                             "cannot use the 2024 tax.")
        form_u = compute_schedule_u(net_tax=str(s["10"]), refundable_credits=str(s("14a") + s("14b") + s("15")),
                                    withholding=str(s("12")), **given)
        s["24"] = form_u["interest"]
    s.total("17", "12 13 14a 14b 15 16")
    s.total("19", "17 -18")
    s.total("23", "11d -19", least=0)
    s["20"] = max(s["19"] - s["11d"] - s("24"), ZERO)
    if s["23"] or not s["20"]:
        s["25"] = max(s["11d"] + s("24") - s["19"], ZERO)
    if s("22") > s["20"]:
        raise ValueError(f"{p} line 22 cannot be more than the overpayment.")
    s.total("21", "20 -22")
    out = {**s, **a, **b, **({"schedule_u": form_u} if form_u else {})}
    if nr is not None:
        out["schedule_nr"] = nr
    return out


_NR_CAPTIONS = {"1": "Interest income", "2": "Dividends", "3": "Business income or (loss)", "4": "Capital gain or (loss)",
                "5": "Rents, royalties, partnerships, estates and trusts", "6": "Farm income or (loss)", "7": "Ordinary gain or (loss)",
                "8": "Other income", "10": "Interest expense", "11": "Taxes", "12": "Fiduciary fees", "13": "Charitable deduction",
                "14": "Attorney, accountant and preparer fees", "15": "Other deductions", "16": "Net operating loss deduction",
                "19": "Income distribution deduction", "20": "Estate tax deduction", "21": "Qualified business income deduction",
                "22": "Exemption"}
ENTRY_TABLES = {**ENTRY_TABLES, "schedule_nr_lines": grid(tuple((k, f"Schedule NR line {k}: {v}") for k, v in _NR_CAPTIONS.items()),
                                                         ("a", "Federal"), ("b", "Wisconsin"), ("c", "Non-Wisconsin"))}


from taxora.state_wi_form1 import ENTRY_TABLES as _FORM1_TABLES  # noqa: E402

ENTRY_TABLES = {**ENTRY_TABLES, "schedule_u": _FORM1_TABLES["schedule_u"]}
