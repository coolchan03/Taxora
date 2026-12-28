"""Wisconsin 2025 Form 2, fiduciary income tax for estates or trusts, with Schedules A and B.

Sources (pinned in data/wi-2025-sources-sha256.json): 2025-Form2f.pdf, 2025-Form2-Inst.pdf (its tax table equals the single column of Form 1).
  Schedule A column 2 goes to lines 2 and 4; Schedule B column 2 goes to Schedule A line 1 when positive and line 7 when negative.
  5 = 3 - 4; 6c = 6a + 6b; 10 = 6c - 9; 11d = 11a + 11b + 11c; 19 = 17 - 18; 20 or 23 = the balance with 11d; underpayment interest reduces an
  overpayment. Bankruptcy estates enter the Form 1 tax; a composite of qualified funeral trusts of $14,680 or less is taxed at 3.5%.
Refused: unreviewed input, Schedule A or B amounts together with Schedule NR amounts, a 2026 credit above the overpayment.
Entered, not computed: Schedules NR, ESBT, CR, OS, FC, U, 2M and 2WD. Not built: Schedule C basis differences, Schedule 2K-1.
"""
from decimal import Decimal

from taxora._state_lines import Sheet, ZERO, form_lines, nonneg, signed, whole
from taxora.entry_state_tables import grid
from taxora.release_scope import require_state_package
from taxora.state_wi_form1 import tax
from .diagnostics import refuse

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


def compute_wi_form2(*, kind="estate or trust", federal_taxable_income="0", schedule_a=None, schedule_b=None, schedule_nr=None, form_1_tax=0, taxes=None,
                     payments=None, reviewed=False):
    require_state_package("WI")
    p = "Wisconsin Form 2"
    if not reviewed:
        raise refuse('State WI Form2', 'n/a', f"{p} input must be reviewed.", f"{p} input must be reviewed.")
    if kind not in KINDS:
        raise refuse('State WI Form2', 'n/a', f"{p}: the kind must be one of " + ", ".join(KINDS) + ".", f"{p}: the kind must be one of " + ", ".join(KINDS) + ".")
    s, a = Sheet(p), Sheet(p + " Schedule A", "a").columns(schedule_a, {n: "b" if n in "49" else "ab" for n in ("2", "3", "4", "5", "8", "9", "10", "11")})
    b = Sheet(p + " Schedule B", "b").typed(schedule_b, "", "a b", label="column")
    if schedule_nr:
        if a or b:
            raise refuse('State WI Form2', 'n/a', f"{p}: part-year and nonresident returns use Schedule NR instead of Schedules A and B.", f"{p}: part-year and nonresident returns use Schedule NR instead of Schedules A and B.")
        s.typed(schedule_nr, "2 4", label="Schedule NR line")
    elif a or b:
        a["a1b"], a["a7b"] = max(b("b"), ZERO), max(-b("b"), ZERO)
        s["2"] = a["a6b"] = sum((a(f"{n}b") for n in range(1, 6)), ZERO)
        s["4"] = a["a12b"] = sum((a(f"{n}b") for n in range(7, 12)), ZERO)
    bankrupt = nonneg(p, "Form 1 tax", form_1_tax)
    if bankrupt and kind != KINDS[1]:
        raise refuse('State WI Form2', 'n/a', f"{p}: only a bankruptcy estate enters the Form 1 tax.", f"{p}: only a bankruptcy estate enters the Form 1 tax.")
    if kind == KINDS[1]:
        if signed(federal_taxable_income) or "2" in s:
            raise refuse('State WI Form2', '1', f"{p}: a bankruptcy estate leaves lines 1 to 5 blank.", f"{p}: a bankruptcy estate leaves lines 1 to 5 blank.")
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
    s.total("17", "12 13 14a 14b 15 16")
    s.total("19", "17 -18")
    s.total("23", "11d -19", least=0)
    s["20"] = max(s["19"] - s["11d"] - s("24"), ZERO)
    if s["23"] or not s["20"]:
        s["25"] = max(s["11d"] + s("24") - s["19"], ZERO)
    if s("22") > s["20"]:
        raise refuse('State WI Form2', '22', f"{p} line 22 cannot be more than the overpayment.", f"{p} line 22 cannot be more than the overpayment.")
    s.total("21", "20 -22")
    return {**s, **a, **b}
