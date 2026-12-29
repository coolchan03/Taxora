"""Wisconsin 2025 Form 2, fiduciary income tax for estates or trusts, with Schedules A and B.

Sources (pinned in data/wi-2025-sources-sha256.json): 2025-Form2f.pdf, 2025-Form2-Inst.pdf (its tax table equals the single column of Form 1).
  Schedule A column 2 goes to lines 2 and 4; Schedule B column 2 goes to Schedule A line 1 when positive and line 7 when negative.
  5 = 3 - 4; 6c = 6a + 6b; 10 = 6c - 9; 11d = 11a + 11b + 11c; 19 = 17 - 18; 20 or 23 = the balance with 11d; underpayment interest reduces an
  overpayment. Bankruptcy estates enter the Form 1 tax; a composite of qualified funeral trusts of $14,680 or less is taxed at 3.5%.
Refused: unreviewed input, Schedule A or B amounts together with Schedule NR amounts, a 2026 credit above the overpayment.
Entered, not computed: ESBT, CR, OS, FC, U, 2M and 2WD. Schedule NR is computed by compute_wi_schedule_nr from the
2025 I-052 (R. 7-25) form and instructions on revenue.wi.gov; its Part II lines 3 and 4 may be passed as
`schedule_nr_result` and fill lines 2 and 4. Schedule 2K-1 is computed by compute_wi_2k1 from the 2025 I-021
(R. 7-25) and the 2025 I-022 Form 2 instructions from the revenue.wi.gov 2025 PDFs: columns b federal, c adjustment,
d = b + c, e Wisconsin source, and line 16 = lines 1 through 8 less line 9d plus or minus the line 13 income or
deductions that affect taxable income. The revenue.wi.gov PDF download times out from this build host, so those two
forms are unverified (not pinned) and have no print maps here. Not built: Schedule C basis differences.
"""
from decimal import Decimal

from taxora._state_lines import Sheet, ZERO, form_lines, nonneg, signed, whole
from taxora.entry_state_tables import grid, record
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
_NR_LINES = (("1", "Interest income"), ("2", "Dividends"), ("3", "Business income or (loss)"),
             ("4", "Capital gain or (loss) from Schedule 2WD"), ("5", "Rents, royalties, partnerships, estates and trusts, etc."),
             ("6", "Farm income or (loss)"), ("7", "Ordinary gain or (loss) from Form 4797"), ("8", "Other income"),
             ("10", "Interest expense"), ("11", "Taxes"), ("12", "Fiduciary fees"), ("13", "Charitable deduction"),
             ("14", "Attorney, accountant, and return preparer fees"), ("15", "Other deductions"),
             ("16", "Net operating loss deduction"), ("19", "Income distribution deduction"), ("20", "Estate tax deduction"),
             ("21", "Qualified business income deduction"), ("22", "Exemption"))
_K1_ITEMS = (("1", "Interest income"), ("2", "Ordinary dividends"), ("3", "Net short-term capital gain"),
             ("4a", "Net long-term capital gain"), ("4b", "Portion of line 4a from the sale of farm assets"),
             ("5", "Other portfolio income"), ("6", "Ordinary business income"), ("7", "Net rental real estate income"),
             ("8", "Other rental income"), ("9a", "Directly apportioned deduction a"),
             ("9b", "Directly apportioned deduction b"), ("9c", "Directly apportioned deduction c"),
             ("10", "Estate tax deduction"), ("11a", "Final year deduction a"), ("11b", "Final year deduction b"),
             ("11c", "Final year deduction c"), ("11d", "Final year deduction d"), ("13a", "Other information a"),
             ("13b", "Other information b"), ("13c", "Other information c"),
             ("14a", "Related entity expense addback"), ("14b", "Related entity expense allowable"),
             ("15j", "Wisconsin tax withheld"))
def _line_record(lines):
    return record(*((name, f"Line {name}: {caption}") for name, caption in lines))

ENTRY_TABLES.update({"federal": _line_record(_NR_LINES), "wisconsin": _line_record(_NR_LINES),
                     "non_wisconsin": _line_record(_NR_LINES),
                     "lines_federal": _line_record(_K1_ITEMS), "lines_adjustment": _line_record(_K1_ITEMS),
                     "lines_source": _line_record(_K1_ITEMS)})
ENTRY_CAPTIONS = {"schedule_b": "Schedule B adjustment (may be negative)", "schedule_nr": "Part-year or nonresident amounts",
                  "form_1_tax": "Bankruptcy estate: tax from Form 1 line 27",
                  "schedule_nr_result": "Schedule NR result as JSON (from the Schedule NR screen), instead of typed lines 2 and 4",
                  "federal": "Schedule NR column (a): federal amount", "wisconsin": "Schedule NR column (b): Wisconsin amount",
                  "non_wisconsin": "Schedule NR column (c): non-Wisconsin amount",
                  "lines_federal": "Schedule 2K-1 column (b): federal amount",
                  "lines_adjustment": "Schedule 2K-1 column (c): adjustment",
                  "lines_source": "Schedule 2K-1 column (e): Wisconsin source amount",
                  "line_13_income_d": "Schedule 2K-1 line 13 income or deduction affecting line 16, column (d)",
                  "line_13_income_e": "Schedule 2K-1 line 13 income or deduction affecting line 16, column (e)"}


def compute_wi_form2(*, kind="estate or trust", federal_taxable_income="0", schedule_a=None, schedule_b=None, schedule_nr=None,
                     schedule_nr_result=None, form_1_tax=0, taxes=None, payments=None, reviewed=False):
    require_state_package("WI")
    p = "Wisconsin Form 2"
    if not reviewed:
        raise refuse('State WI Form2', 'n/a', f"{p} input must be reviewed.", f"{p} input must be reviewed.")
    if kind not in KINDS:
        raise refuse('State WI Form2', 'n/a', f"{p}: the kind must be one of " + ", ".join(KINDS) + ".", f"{p}: the kind must be one of " + ", ".join(KINDS) + ".")
    s, a = Sheet(p), Sheet(p + " Schedule A", "a").columns(schedule_a, {n: "b" if n in "49" else "ab" for n in ("2", "3", "4", "5", "8", "9", "10", "11")})
    b = Sheet(p + " Schedule B", "b").typed(schedule_b, "", "a b", label="column")
    if schedule_nr_result is not None:
        if schedule_nr:
            raise refuse('State WI Form2', 'n/a', f"{p}: give either typed Schedule NR lines or the Schedule NR result, not both.", f"{p}: give either typed Schedule NR lines or the Schedule NR result, not both.")
        if a or b:
            raise refuse('State WI Form2', 'n/a', f"{p}: part-year and nonresident returns use Schedule NR instead of Schedules A and B.", f"{p}: part-year and nonresident returns use Schedule NR instead of Schedules A and B.")
        if not isinstance(schedule_nr_result, dict) or "p2_3" not in schedule_nr_result or "p2_4" not in schedule_nr_result:
            raise refuse('State WI Form2', 'n/a', f"{p}: the Schedule NR result has no Part II line 3 or 4.", "Use the Schedule NR calculation result or enter lines 2 and 4 as typed amounts.")
        s["2"] = nonneg(p, "Schedule NR line 3", str(schedule_nr_result["p2_3"]))
        s["4"] = nonneg(p, "Schedule NR line 4", str(schedule_nr_result["p2_4"]))
        s["schedule_nr"] = schedule_nr_result
    elif schedule_nr:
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


def _amount(label, value):
    try:
        return signed(str(value).strip() if value not in (None, "") else "0")
    except (ArithmeticError, ValueError):
        raise refuse("State WI Schedule", label, f"Schedule NR or 2K-1 {label} must be a dollar amount.", f"Enter {label} as a dollar amount.") from None


def _column(label, table, allowed):
    out = {}
    if table is None:
        return out
    if not isinstance(table, dict):
        raise refuse("State WI Schedule", label, f"{label} entries must be named line boxes.", "Use the printed line boxes.")
    for raw_line, raw in table.items():
        line = str(raw_line).strip().lower()
        if line not in allowed:
            raise refuse("State WI Schedule", label, f"{label} has no line {raw_line}.", "Use the printed line boxes.")
        if str(raw).strip() in ("", "None"):
            continue
        out[line] = _amount(f"{label} line {line}", raw)
    return out


def compute_wi_schedule_nr(*, federal=None, wisconsin=None, non_wisconsin=None, form_2_line_1="0", reviewed=False):
    """Wisconsin Schedule NR (I-052), Computation of Wisconsin Taxable Income for Part-Year and Nonresident Estates and Trusts, 2025.

    Part I has three columns: (a) federal, (b) Wisconsin, (c) non-Wisconsin. Lines 1-8 are income (3 through 8 may
    be losses, following the federal amounts), lines 10-16 are deductions, lines 19-22 are deductions from adjusted total income. Each column computes
    9 = lines 1-8, 17 = lines 10-16, 18 = 9 - 17, 23 = lines 19-22 and 24 = 18 - 23. Part II line 1 is federal income
    reported on Form 2 line 1, line 2 is line 24 column (b), and lines 3 and 4 carry the difference: line 3 = line 2 - line 1
    when line 1 is less than line 2, line 4 = line 1 - line 2 when line 1 is more than line 2 (the printed sign rules for
    negative lines give the same arithmetic difference). Line 3 goes on Form 2 line 2 and line 4 on Form 2 line 4.
    `form_2_line_1` may be left blank; Part II line 1 is then zero.
    """
    require_state_package("WI")
    if not reviewed:
        raise refuse("State WI Schedule", "n/a", "Schedule NR input must be reviewed.", "Schedule NR input must be reviewed.")
    allowed = {name for name, _ in _NR_LINES}
    cols = {"a": _column("Federal column", federal, allowed), "b": _column("Wisconsin column", wisconsin, allowed),
            "c": _column("Non-Wisconsin column", non_wisconsin, allowed)}
    out = {}
    for suffix, values in cols.items():
        for name, value in values.items():
            if value < 0 and name not in ("3", "4", "5", "6", "7", "8"):
                raise refuse("State WI Schedule", f"line {name}", f"Schedule NR line {name} cannot be negative.", "Enter a positive amount on that line.")
            out[name + suffix] = value
        out["9" + suffix] = sum((values.get(n, ZERO) for n in ("1", "2", "3", "4", "5", "6", "7", "8")), ZERO)
        out["17" + suffix] = sum((values.get(n, ZERO) for n in ("10", "11", "12", "13", "14", "15", "16")), ZERO)
        out["18" + suffix] = out["9" + suffix] - out["17" + suffix]
        out["23" + suffix] = sum((values.get(n, ZERO) for n in ("19", "20", "21", "22")), ZERO)
        out["24" + suffix] = out["18" + suffix] - out["23" + suffix]
    line1 = _amount("Form 2 line 1", form_2_line_1)
    line2 = out["24b"]
    out["p2_1"], out["p2_2"] = line1, line2
    out["p2_3"] = max(ZERO, line2 - line1) if line1 < line2 else ZERO
    out["p2_4"] = max(ZERO, line1 - line2) if line1 > line2 else ZERO
    return out


def compute_wi_2k1(*, lines_federal=None, lines_adjustment=None, lines_source=None, line_13_income_d="0",
                   line_13_income_e="0", reviewed=False):
    """Wisconsin Schedule 2K-1, Beneficiary's Share of Income, Deductions, etc., 2025 (I-021 R. 7-25).

    Column (b) is the federal amount, column (c) the adjustment, column (d) the Wisconsin amount = b + c, and column
    (e) the Wisconsin source amount for nonresident or part-year beneficiaries. Lines 1-9a..9c, 10, 11a-11d, 13a-13c,
    14a, 14b and 15j are accepted in columns b, c and e. Totals: 9d = 9a + 9b + 9c and 11e = 11a + 11b + 11c + 11d
    in each column. Line 16 columns (d) and (e) = lines 1 through 8 minus line 9d, plus or minus the line 13 income or
    deductions that affect taxable income (`line_13_income_d`, `line_13_income_e`).
    """
    require_state_package("WI")
    if not reviewed:
        raise refuse("State WI Schedule", "n/a", "Schedule 2K-1 input must be reviewed.", "Schedule 2K-1 input must be reviewed.")
    allowed = {name for name, _ in _K1_ITEMS}
    b = _column("2K-1 federal column", lines_federal, allowed)
    c = _column("2K-1 adjustment column", lines_adjustment, allowed)
    e = _column("2K-1 Wisconsin source column", lines_source, allowed)
    out = {}
    order = [name for name, _ in _K1_ITEMS]
    present = [name for name in order if name in b or name in c or name in e]
    for name in present:
        out["b" + name] = b.get(name, ZERO)
        out["c" + name] = c.get(name, ZERO)
        out["d" + name] = out["b" + name] + out["c" + name]
        out["e" + name] = e.get(name, ZERO)
    for column in "bcde":
        out[column + "9d"] = sum((out.get(f"{column}{n}", ZERO) for n in ("9a", "9b", "9c")), ZERO)
        out[column + "11e"] = sum((out.get(f"{column}{n}", ZERO) for n in ("11a", "11b", "11c", "11d")), ZERO)
    for column, extra in (("d", line_13_income_d), ("e", line_13_income_e)):
        income = sum((out.get(f"{column}{n}", ZERO) for n in ("1", "2", "3", "4a", "5", "6", "7", "8")), ZERO)
        out[column + "16"] = income - out[column + "9d"] + _amount("line 13 income", extra)
    return out
