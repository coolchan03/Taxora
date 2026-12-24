"""Arkansas 2025 Forms AR1002F (resident trusts and estates) and AR1002NR (nonresident), fiduciary income tax returns.

Sources (pinned in data/ar-2025-sources-sha256.json): AR1002F_FI_2025_1.pdf (Form AR1002F, pages P1-P3, with Schedule A),
AR1002NR_FI_2025_1.pdf (Form AR1002NR), FiduciaryTaxInstructions_2025.pdf (instructions for both) and
TaxTables_FI_2025.pdf ("The Fiduciary Tax Table is the same as the Regular Tax Table"; 212 of its rows were read and each
matches `state_ar_ar1000f.regular_table_tax`).
  Columns: A all income, B Arkansas income. 9 = 1 to 8; 16 = 10 to 15; 17 = 9 - 16; 19 = 17 - 18; 20 = $2,470 (printed,
  "do not adjust"); 21 = 19 - 20 (column B on AR1002F, column A on AR1002NR); 22 = Regular Tax Table on line 21;
  23 = $29 (printed); 25 = 23 + 24; 26 = 22 - 25.
  AR1002F: 26B = 26 + 26A (ESBT S portion, entered).
  AR1002NR: 26A = line 19 column B; 26B = line 19 column A; 26C = 26A / 26B to six decimals, not over 100%;
  26D = 26 x 26C; 26F = 26D + 26E (ESBT S portion, entered).
  31 = 27 to 30; 33 = 31 - 32; 34 = 33 - net tax when more; 36 = 34 - 35; 37 = net tax - 33 when more; 38C = 37 + 38B.
  Schedule A (capital gains, page P3): 3 = 1 + 2; 6 = 4 + 5 (a short-term loss as a positive amount); 7a = 3 - 6;
  7b = 7a up to $10,000,000; 8 = 50% of 7b when a gain, otherwise the loss; 11 = 9 + 10; 12 = 8 + 11, a loss limited
  to $3,000; line 12 goes to page 1 line 4.
Readings: whole dollars, 50 cents up; line 21 and line 26 not below zero (line 22 "if less than zero, enter zero"; the
  credits cannot make a net tax negative); 26C is zero when 26A is not positive.
Refused: unreviewed input; unknown lines or columns; a nonresident with line 19 column A not positive while column B is
  (26C has no meaning there); an amount to apply to 2026 above the overpayment; Schedule A with both a short-term loss
  and a short-term gain.
Entered, not computed: lines 1-3 and 5-15 in both columns, 18, the AR1002-TC credits (24), the ESBT S-portion tax
  (AR1002F 26A, AR1002NR 26E), payments 27-30 and 32, line 35, and the AR2210 penalty (38B) unless Form AR2210 is given as
  ar2210 (state_ar_2210). Not built: AR1002-TC, AR4-FID, the ESBT schedule, AR K-1FE, AR2210A.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, nonneg, signed, whole
from taxora.release_scope import require_state_package
from taxora.state_ar_ar1000f import regular_table_tax

_P = "Arkansas AR1002"
FORMS = ("AR1002F", "AR1002NR")
ENTRY_CHOICES = {"form": FORMS}
STANDARD_DEDUCTION, PERSONAL_CREDIT = Decimal(2470), Decimal(29)
INCOME = ("1", "2", "3", "4", "5", "6", "7", "8")
DEDUCTIONS = ("10", "11", "12", "13", "14", "15")
LOSSES = ("3", "4", "5", "6", "7", "8", "18")
SCHEDULE_A = ("1", "2", "4", "5", "9", "10")


def _money(label, v, negative=False):
    v = "0" if v in (None, "") else str(v)
    return signed(v) if negative else nonneg(_P, label, v)


def _columns(label, given):
    """{"a": .., "b": ..} or a single amount for both columns."""
    if isinstance(given, dict):
        extra = set(given) - {"a", "b"}
        if extra:
            raise ValueError(f"{_P} {label}: the columns are a (all income) and b (Arkansas income).")
        return given.get("a"), given.get("b")
    return given, given


def schedule_a(lines):
    """Schedule A, capital gains: lines {"1", "2", "4", "5", "9", "10"}, each {"a", "b"} or one amount for both."""
    require_state_package("AR")
    given = dict(lines or {})
    extra = set(given) - set(SCHEDULE_A)
    if extra:
        raise ValueError(f"{_P} Schedule A has no line {sorted(extra)[0]}; use {', '.join(SCHEDULE_A)}.")
    l = {}
    for k in SCHEDULE_A:
        for c, v in zip("ab", _columns(f"Schedule A line {k}", given.get(k))):
            l[k + c] = _money(f"Schedule A line {k}", v, negative=k in ("1", "2", "5", "10"))
    for c in "ab":
        if l["4" + c] and l["9" + c]:
            raise ValueError(f"{_P} Schedule A: enter a short-term loss (line 4) or a short-term gain (line 9), not both.")
        l["3" + c], l["6" + c], l["11" + c] = l["1" + c] + l["2" + c], l["4" + c] + l["5" + c], l["9" + c] + l["10" + c]
        l["7a" + c] = l["3" + c] - l["6" + c]
        l["7b" + c] = min(l["7a" + c], Decimal(10000000))
        l["8" + c] = whole(l["7b" + c] * Decimal("0.5")) if l["7b" + c] > 0 else l["7b" + c]
        l["12" + c] = max(Decimal(-3000), l["8" + c] + l["11" + c])
    return l


def compute_ar1002(*, form="AR1002F", lines=None, schedule_a_lines=None, other_credits="0", esbt_tax="0",
                   withholding="0", estimated_payments="0", extension_payment="0", previous_payments="0",
                   previous_overpayments="0", apply_to_2026="0", penalty="0", ar2210=None, reviewed=False):
    """lines: page 1 lines 1-15 and 18, each {"a": all income, "b": Arkansas income} or one amount for both columns.
    schedule_a_lines: Schedule A lines (see schedule_a); its line 12 fills line 4."""
    require_state_package("AR")
    if reviewed is not True:
        raise ValueError(f"{_P} input must be reviewed.")
    if form not in FORMS:
        raise ValueError(f"{_P}: form must be one of {FORMS}.")
    given = dict(lines or {})
    allowed = INCOME + DEDUCTIONS + ("18",)
    extra = set(given) - set(allowed)
    if extra:
        raise ValueError(f"{_P} has no entry line {sorted(extra)[0]}; enter lines 1-15 and 18.")
    l = {}
    if schedule_a_lines is not None:
        if "4" in given:
            raise ValueError(f"{_P} line 4 comes from Schedule A; clear the typed amount.")
        l["schedule_a"] = schedule_a(schedule_a_lines)
        given["4"] = {"a": str(l["schedule_a"]["12a"]), "b": str(l["schedule_a"]["12b"])}
    for k in allowed:
        for c, v in zip("ab", _columns(f"line {k}", given.get(k))):
            l[k + c] = _money(f"line {k}", v, negative=k in LOSSES)
    for c in "ab":
        l["9" + c] = sum((l[k + c] for k in INCOME), ZERO)
        l["16" + c] = sum((l[k + c] for k in DEDUCTIONS), ZERO)
        l["17" + c] = l["9" + c] - l["16" + c]
        l["19" + c] = l["17" + c] - l["18" + c]
    nonresident = form == "AR1002NR"
    l["20"] = STANDARD_DEDUCTION
    l["21"] = max(l["19a" if nonresident else "19b"] - l["20"], ZERO)
    l["22"] = regular_table_tax(str(l["21"]))
    l["23"], l["24"] = PERSONAL_CREDIT, _money("line 24", other_credits)
    l["25"] = l["23"] + l["24"]
    l["26"] = max(l["22"] - l["25"], ZERO)
    if nonresident:
        l["26A"], l["26B"] = l["19b"], l["19a"]
        if l["26A"] <= 0:
            l["26C"] = ZERO
        elif l["26B"] <= 0:
            raise ValueError(f"{_P}: line 19 column A is not positive while column B is; 26C cannot be figured.")
        else:
            l["26C"] = min((l["26A"] / l["26B"]).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP), Decimal(1))
        l["26D"] = whole(l["26"] * l["26C"])
        l["26E"] = _money("line 26E", esbt_tax)
        net = l["26F"] = l["26D"] + l["26E"]
    else:
        l["26A"] = _money("line 26A", esbt_tax)
        net = l["26B"] = l["26"] + l["26A"]
    for k, v in (("27", withholding), ("28", estimated_payments), ("29", extension_payment), ("30", previous_payments),
                 ("32", previous_overpayments), ("35", apply_to_2026), ("38B", penalty)):
        l[k] = _money(f"line {k}", v)
    l["31"] = l["27"] + l["28"] + l["29"] + l["30"]
    l["33"] = l["31"] - l["32"]
    l["34"] = max(l["33"] - net, ZERO)
    if l["35"] > l["34"]:
        raise ValueError(f"{_P} line 35 is more than the overpayment on line 34.")
    l["36"] = l["34"] - l["35"]
    l["37"] = max(net - l["33"], ZERO)
    if ar2210 is not None:
        from taxora.state_ar_2210 import compute_ar2210
        given = dict(ar2210)
        if l["38B"] or {"line1", "line3"} & set(given):
            raise ValueError(f"{_P}: Form AR2210 takes lines 1 and 3 from this return and fills line 38B; clear the typed penalty.")
        l["ar2210"] = compute_ar2210(line1=str(net), line3=str(l["27"]), **given)
        l["38B"] = l["ar2210"]["penalty"]
    l["38C"] = l["37"] + l["38B"]
    return l
