"""Form 8810 (2025) Part II, passive activity credits of a Form 1120 personal service corporation or
closely held corporation: lines 5a-9, the Computation for Line 7 (Parts I and II, lines A-Q) at the
21% corporate rate, and Worksheet 6 (allowed and unallowed credits by activity), with the allowed
general business credits put on Form 3800 lines 3, 24 and 33.

Sources: f8810--2025.pdf (pinned) lines 1d, 2, 3 and 5a-9; i8810--2025.pdf (irs.gov/pub/irs-prior,
sha256 f96c40cf...d7d8f1): Line 7 (when to enter -0-), Computation for Line 7 lines A-Q, Line C,
Line J, Line 9, Worksheets 5 and 6, and Reporting Allowed Credits on Tax Return ("Include on the
applicable line (3, 24, or 33) of Form 3800 each passive activity general business credit allowed
from Worksheet 6, column (d)"; Worksheet 5 takes credits from Form 3800 lines 2, 23 and 32).
  A = income tax before credits (Form 1120 Schedule J line 2, less any Form 8978 decrease included
  on line 5f); B = H = taxable income; C = line 1d net income less an overall loss from an entire
  disposition, not below 0 (0 skips Part I); D = B - C (not below 0); E = tax on D as the only
  taxable income (21%); F = A - E (personal service corporations, and closely held corporations
  without net active income: line 7). G = E if Part I was completed, else A; I = net active income;
  J = C, or line 1d's loss as a negative amount; K = I + J; L = H - K (not below 0); M = tax on L;
  N = G - M (not below 0); O = nonpassive credits without the tax liability limits; P = N - O;
  Q = F + P (line 7). Line 8 = line 6 - line 7 (not below 0); line 9 = line 6 - line 8.
  Line 7 is -0- when: a personal service corporation has a loss or zero on line 1d, or net passive
  income fully offset by an entire-disposition loss; a closely held corporation's loss or zero on
  line 1d is equal to or more than line 2; or a closely held corporation's line 3 net income is
  fully offset by an entire-disposition loss.
  Worksheet 6: column (b) = each credit over the total; column (c) = line 8 x column (b) (unallowed,
  carried to 2026); column (d) = column (a) - column (c) (allowed).
Assumption: line P is not taken below zero (the line says only "Subtract line O from line N"; a
negative P would let nonpassive credits cut the tax allowed for passive income, and the line 7 limit
can't be negative). Rounded to the cent; the largest credit's column (c) takes the rounding remainder
so the column totals line 8 (no row's column (c) goes past its column (a)).
Not built: credits from PTPs (figured per PTP outside Form 8810), Part III basis election (see the
Form 1120-H module hoa_passive_8810), Part I loss worksheets 1-4 (line 1d and line 2 are entered).
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import CENT, money

ZERO = Decimal("0.00")
RATE = Decimal("0.21")
FORM_3800_LINES = {"2": "3", "23": "24", "32": "33"}  # Worksheet 5 "From Form" -> allowed line


def _amt(label, value, *, signed=False):
    if value is None:
        raise ValueError(f"Missing Form 8810 {label}; enter 0 if none.")
    amount = money(value if isinstance(value, (str, int)) else str(value))
    if amount < ZERO and not signed:
        raise ValueError(f"Form 8810 {label} can't be negative.")
    return amount


def _tax(income):
    return max(income, ZERO).__mul__(RATE).quantize(CENT, rounding=ROUND_HALF_UP)


def form8810(*, corporation_type, schedule_j_line2, taxable_income, line1d, net_active_income="0",
             disposition_loss="0", nonpassive_credits="0", credits, reviewed):
    """corporation_type: "personal_service" or "closely_held". line1d: net passive income (+) or loss (-)
    from Part I. disposition_loss: the overall loss from an entire disposition of a passive activity.
    credits: Worksheet 5 rows [{"activity", "form3800_line": "2" | "23" | "32", "current", "prior"}]."""
    if reviewed is not True:
        raise ValueError("Form 8810 requires an explicitly reviewed input set.")
    if corporation_type not in ("personal_service", "closely_held"):
        raise ValueError("Form 8810 corporation_type must be personal_service or closely_held.")
    a = _amt("Schedule J line 2 (line A)", schedule_j_line2)
    b = _amt("taxable income (line B)", taxable_income, signed=True)
    l1d = _amt("line 1d", line1d, signed=True)
    l2 = _amt("line 2 (net active income)", net_active_income, signed=True)
    loss = _amt("entire-disposition loss", disposition_loss)
    nonpassive = _amt("nonpassive credits (line O)", nonpassive_credits)
    if corporation_type == "personal_service" and l2 != ZERO:
        raise ValueError("Form 8810 line 2: personal service corporations enter -0-.")
    if type(credits) is not list or not credits:
        raise ValueError("Form 8810 Worksheet 5 needs at least one credit row.")
    rows = []
    for n, r in enumerate(credits, 1):
        if type(r) is not dict or set(r) != {"activity", "form3800_line", "current", "prior"}:
            raise ValueError(f"Form 8810 Worksheet 5 row {n} needs activity, form3800_line, current and prior.")
        if r["form3800_line"] not in FORM_3800_LINES:
            raise ValueError(f"Form 8810 Worksheet 5 row {n}: form3800_line must be 2, 23 or 32.")
        cur, pri = _amt(f"row {n} current credit", r["current"]), _amt(f"row {n} prior credit", r["prior"])
        rows.append({"activity": str(r["activity"]), "form3800_line": r["form3800_line"], "current": cur,
                     "prior": pri, "a": cur + pri})
    l5a = sum((r["current"] for r in rows), ZERO)
    l5b = sum((r["prior"] for r in rows), ZERO)
    l6 = l5a + l5b
    l3 = l1d + l2
    comp = None
    if corporation_type == "personal_service":
        zero = l1d <= 0 or loss >= l1d
    else:
        zero = (l1d <= 0 and -l1d >= l2) or (l3 > 0 and loss >= l3)
    if zero:
        l7 = ZERO
    else:
        comp = {"A": a, "B": b}
        c = max(l1d - loss, ZERO)
        comp["C"] = c
        part1 = c > 0
        if part1:
            comp["D"] = max(b - c, ZERO)
            comp["E"] = _tax(comp["D"])
            comp["F"] = a - comp["E"]
        else:
            comp["F"] = ZERO
        if corporation_type == "closely_held" and l2 > 0:
            comp["G"] = comp["E"] if part1 else a
            comp["H"], comp["I"] = b, l2
            comp["J"] = c if l1d > 0 else l1d
            comp["K"] = comp["I"] + comp["J"]
            comp["L"] = max(comp["H"] - comp["K"], ZERO)
            comp["M"] = _tax(comp["L"])
            comp["N"] = max(comp["G"] - comp["M"], ZERO)
            comp["O"] = nonpassive
            comp["P"] = max(comp["N"] - comp["O"], ZERO)
            comp["Q"] = comp["F"] + comp["P"]
            l7 = comp["Q"]
        else:
            l7 = comp["F"]
        l7 = max(l7, ZERO)
    l8 = max(l6 - l7, ZERO)
    l9 = l6 - l8
    # Worksheet 6.
    for r in rows:
        r["b"] = (r["a"] / l6) if l6 else Decimal(0)
        r["c"] = min((l8 * r["b"]).quantize(CENT, rounding=ROUND_HALF_UP), r["a"])
    # Rounding remainder (so column (c) totals line 8) goes to the largest credit, never past a row's (a).
    left = l8 - sum((r["c"] for r in rows), ZERO)
    for r in sorted(rows, key=lambda r: -r["a"]):
        step = max(min(left, r["a"] - r["c"]), -r["c"])
        r["c"] += step
        left -= step
        if not left:
            break
    for r in rows:
        r["d"] = r["a"] - r["c"]
    form3800 = {line: ZERO for line in ("2", "3", "23", "24", "32", "33")}
    for r in rows:
        form3800[r["form3800_line"]] += r["current"]  # Form 3800 lines 2, 23, 32: this year's passive credits
        form3800[FORM_3800_LINES[r["form3800_line"]]] += r["d"]
    return {"1d": l1d, "2": l2, "3": l3, "5a": l5a, "5b": l5b, "6": l6, "7": l7, "8": l8, "9": l9,
            "computation": comp, "worksheet6": rows, "form3800": form3800,
            "unallowed_to_2026": [{"activity": r["activity"], "form3800_line": r["form3800_line"], "unallowed": r["c"]}
                                  for r in rows if r["c"]]}
