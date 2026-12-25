"""Nebraska 2025 Form 1041N, fiduciary income tax return, with Schedules I, II and III.

Sources (pinned in data/ne-2025-sources-sha256.json): f_1041N.pdf, f_Fiduciary_Booklet.pdf (rate schedule on page 11).
  7 = 2 + 4 - 3 - 5 - 6; 8 = the fiduciary rate schedule; 9 = 29.6% of the Form 4972 tax; 11 = 8 + 9 + 10, or Schedule I for a nonresident;
  Schedule I: 9 = line 4 x (line 8 / (1041N lines 1 + 4 - 3 - 5 - 6)), ratio to four decimals; Schedule II: 5.20% withheld from nonresident
  beneficiaries without Form 12N; Schedule III: the least of lines 1, 3 and 4.
Readings: a ratio below zero counts as zero; a ratio without a positive denominator is refused.
Refused: unreviewed input, more than four nonresident beneficiaries, Schedule I amounts on a resident return and Schedule III on a nonresident
  one, line 35 above the overpayment.
Entered, not computed: Form 4797N, the ESBT worksheet, Forms 3800N, PTC, 12N. Not built: Schedule PTET, a second Schedule III.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import Sheet, ZERO, form_lines, nonneg, signed, whole
from taxora.entry_state_tables import rows
from taxora.release_scope import require_state_package
from .diagnostics import refuse

RATES = ((20300, "915.75", "0.052"), (6290, "213.85", "0.0501"), (660, "16.24", "0.0351"), (0, "0", "0.0246"))
OTHER_TAX, WITHHOLDING = Decimal("0.296"), Decimal("0.052")
ENTRY_CHOICES = {"residency": ("resident", "nonresident")}
ENTRY_TABLES = {
    "adjustments": form_lines("3 U.S. obligation income; 4 Adjustments increasing income; 5 Special capital gains deduction (4797N);"
                              " 6 Adjustments decreasing income"),
    "credits": form_lines("13 Community development and financial institution; 14 Form 3800N nonrefundable; 15 TANF recipients;"
                          " 16 Employing convicted felons; 17 School readiness; 18 Child care contributors; 19 Opportunity scholarships;"
                          " 20 CHIEF; 21 Pregnancy Help Act"),
    "payments": form_lines("26 Form 3800N refundable; 27 Extension and estimated payments; 28 Beginning farmer; 29 Community college property tax;"
                           " 30 PTET credit kept by the fiduciary; 31 Other credits (withholding); 35 Credit to 2026"),
    "nebraska_income": form_lines("5 Nebraska income except gains; 6 Nebraska gain or loss; 7 Adjustments to Nebraska income"),
    "nonresident_beneficiaries": rows(("income", "Nebraska income"), ("deductions", "Deductions"), ("form_12n", "Form 12N attached", "yes"), limit=4),
    "other_state": form_lines("2 Taxable income in the other state; 4 Tax paid to the other state")}
ENTRY_CAPTIONS = {"total_federal_income": "Line 1 total federal income", "lump_sum_tax": "Federal Form 4972 tax", "esbt_tax": "ESBT worksheet tax",
                  "nebraska_income": "Schedule I Nebraska source income", "nonresident_beneficiaries": "Schedule II",
                  "other_state": "Schedule III credit for another state"}


def fiduciary_tax(taxable_income):
    require_state_package("NE")
    t = nonneg("Nebraska Form 1041N", "taxable income", taxable_income)
    over, base, rate = next(row for row in RATES if t > row[0] or not row[0])
    return whole(Decimal(base) + (t - over) * Decimal(rate))


def compute_ne1041n(*, residency="resident", total_federal_income="0", federal_taxable_income="0", adjustments=None, lump_sum_tax=0, esbt_tax=0,
                    nebraska_income=None, nonresident_beneficiaries=(), other_state=None, credits=None, payments=None, reviewed=False):
    require_state_package("NE")
    p = "Nebraska Form 1041N"
    if not reviewed:
        raise refuse('State NE 1041N', 'n/a', f"{p} input must be reviewed.", f"{p} input must be reviewed.")
    if residency not in ENTRY_CHOICES["residency"]:
        raise refuse('State NE 1041N', 'n/a', f"{p}: residency must be resident or nonresident.", f"{p}: residency must be resident or nonresident.")
    resident = residency == "resident"
    if (nebraska_income and resident) or (other_state and not resident):
        raise refuse('State NE 1041N', 'n/a', f"{p}: Schedule I is for nonresidents and Schedule III for residents.", f"{p}: Schedule I is for nonresidents and Schedule III for residents.")
    s = Sheet(p)
    s["1"], s["2"] = signed(total_federal_income), signed(federal_taxable_income)
    s.typed(adjustments, "3 4 5 6", label="adjustment line")
    s.total("7", "2 4 -3 -5 -6")
    tax = fiduciary_tax(str(max(s["7"], ZERO)))
    other, esbt = whole(nonneg(p, "Form 4972 tax", lump_sum_tax) * OTHER_TAX), nonneg(p, "ESBT tax", esbt_tax)
    i = Sheet(p + " Schedule I", "i")
    if resident:
        s["8"], s["9"], s["10"] = tax, other, esbt
        s.total("11", "8 9 10")
    else:
        i.typed(nebraska_income, "", "5 6 7", label="line")
        i["i1"], i["i2"], i["i3"], i["i4"] = s["7"], tax, other, tax + other
        i.total("8", "5 6 7")
        i["i9b"] = s["1"] + s("4") - s("3") - s("5") - s("6")
        if i["i9b"] <= 0:
            raise refuse('State NE 1041N', '9', f"{p} Schedule I line 9: federal income as adjusted must be above zero.", f"{p} Schedule I line 9: federal income as adjusted must be above zero.")
        i["i9r"] = max(i["i8"] / i["i9b"], ZERO).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
        i["i9"], i["i10"] = whole(i["i4"] * i["i9r"]), esbt
        s["11"] = i.total("11", "9 10")
    o = Sheet(p + " Schedule III", "o")
    if other_state:
        o.typed(other_state, "2 4", label="line")
        o["o1"] = s["11"]
        o["o3"] = whole(o("2") * o["o1"] / s["7"]) if s["7"] > 0 else ZERO
        s["12"] = o["o5"] = min(o["o1"], o["o3"], o("4"))
    s.typed(credits, " ".join(str(n) for n in range(13, 22)), label="credit line")
    s.total("22", "12:21")
    s.total("23", "11 -22", least=0)
    b, people = Sheet(p), [r for r in nonresident_beneficiaries if r.get("income") or r.get("deductions")]
    if len(people) > 4:
        raise refuse('State NE 1041N', 'n/a', f"{p} Schedule II has room for four beneficiaries.", f"{p} Schedule II has room for four beneficiaries.")
    for n, r in zip("1234", people):
        b["bb" + n], b["bc" + n] = nonneg(p, "Schedule II column B", r.get("income") or 0), nonneg(p, "Schedule II column C", r.get("deductions") or 0)
        if r.get("form_12n") in (True, "yes", "Yes", "true"):
            b["bd" + n] = "X"
        else:
            b["be" + n] = max(b["bb" + n] - b["bc" + n], ZERO)
            b["bg" + n] = whole(b["be" + n] * WITHHOLDING)
    if people:
        for k in "bceg":
            b[f"b{k}5"] = sum((b(f"b{k}{n}") for n in "1234"), ZERO)
    s["24"] = b("bg5")
    s.total("25", "23 24")
    s.typed(payments, "26 27 28 29 30 31 35", label="payment line")
    s.total("32", "26:31")
    s.total("33", "25 -32", least=0)
    s.total("34", "32 -25", least=0)
    if s("35") > s["34"]:
        raise refuse('State NE 1041N', '35', f"{p} line 35 cannot be more than the overpayment.", f"{p} line 35 cannot be more than the overpayment.")
    s.total("36", "34 -35")
    return {**s, **i, **o, **b}
