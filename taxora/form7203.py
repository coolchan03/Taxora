"""Form 7203 (S Corporation Shareholder Stock and Debt Basis Limitations), Parts I-III, from a
shareholder's Schedule K-1 (Form 1120-S), with any number of loans.

Sources (read-only, gitignored references/federal/irs/2025/):
- Form 7203 (Rev. December 2022), f7203--2025.pdf: line captions and arithmetic for lines 1-47.
- Instructions for Form 7203 (Rev. December 2022), i7203.pdf, SHA-256
  f2a4a12413f58c2b5e59bc370d98ef9ad03df5f463a189786d86b0833e78ccb0: only positive K-1 amounts
  on line 3 and negative ones in Part III; line 3k = box 16 codes A and B; line 6 = box 16
  code D; line 8a = box 16 code C; lines 8a-8c blank under a Regulations 1.1367-1(g) election;
  the net increase for line 23 (line 4 minus lines 6, 9, 13, 47(a) and 47(b)), limited to the
  reduction (line 16 minus line 21) and applied first to debt repaid in the year, then to each
  debt in proportion to its reduction (Regulations 1.1367-2(c)(2)); line 28 is the smaller of
  line 9 minus line 7 and line 27; reductions are prorated to the loans by their basis
  (Regulations 1.1367-2(b)(3)); Part III columns (c) and (d) pro rata on the lines, column (e)
  the excess; formal-note repayment gain is capital, open-account gain is ordinary (line 34).
- Shareholder's Instructions for Schedule K-1 (Form 1120-S) (2025), i1120ssk--2025.pdf:
  box 16 code F goes in Form 7203 Part III line 46, column (a); box 12 code captions.

K-1 boxes go to these lines (positive amounts to Part I line 3, negative ones to Part III):
box 1 -> 3a/35, box 2 -> 3b/36, box 3 -> 3c/37, box 4 -> 3d, box 5a -> 3e, box 6 -> 3f,
boxes 7 and 8a -> 3g/38 (each box on its own), box 9 -> 3h/39, box 10 codes -> 3i/40 (each code
on its own), box 11 -> 41, box 12 codes A-F -> 42, H -> 43, J -> 44, other codes -> 45,
box 16 code F -> 46. Lines 3j, 3l, 3m, 8b, 8c and 13 are the shareholder's own figures.

Amounts are exact cents. A pro rata split rounds each line to the cent and gives the leftover
cents by largest remainder, so each column still adds up to its total.
"""
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
CENT = Decimal("0.01")
LOSS_LINES = tuple(str(n) for n in range(35, 47))
INCREASE_LINES = ("3a", "3b", "3c", "3d", "3e", "3f", "3g", "3h", "3i", "3j", "3k", "3l", "3m")
SIGNED_BOXES = {"1": ("3a", "35"), "2": ("3b", "36"), "3": ("3c", "37"), "7": ("3g", "38"),
                "8a": ("3g", "38"), "9": ("3h", "39")}
INCOME_BOXES = {"4": "3d", "5a": "3e", "6": "3f"}
BOX12_LINE = {"A": "42", "B": "42", "C": "42", "D": "42", "E": "42", "F": "42", "H": "43", "J": "44"}
BOX12_CODES = ("A", "B", "C", "D", "E", "F", "H", "I", "J", "L", "M", "O", "W", "X", "Y", "Z",
               "AA", "AB", "AC", "ZZ")
BOX10_CODES = ("A", "B", "C", "D", "E", "F", "G", "I", "J", "K", "M", "N", "O", "S", "ZZ")
BOX16_CODES = ("A", "B", "C", "D", "E", "F")
K1_KEYS = set(SIGNED_BOXES) | set(INCOME_BOXES) | {"10", "11", "12", "16"}
LOAN_KEYS = {"loan_id", "kind", "16", "17", "19", "21"}
OPEN_LIMIT = Decimal("25000")


def _m(value, what):
    try:
        return money(str(value))
    except Exception:
        raise refuse('Form 7203', 'n/a', f"Form 7203: {what} is not an amount: {value!r}.", f"Form 7203: {what} is not an amount: {value!r}.") from None


def _nonneg(value, what):
    amount = _m(value, what)
    if amount < ZERO:
        raise refuse('Form 7203', 'n/a', f"Form 7203: {what} can't be negative.", f"Form 7203: {what} can't be negative.")
    return amount


def _cents(value):
    """Round a Fraction or Decimal to the cent, half up."""
    if isinstance(value, Fraction):
        value = Decimal(value.numerator) / Decimal(value.denominator)
    return Decimal(value).quantize(CENT, rounding=ROUND_HALF_UP)


def _pro_rata(total, weights):
    """Split `total` (cents) over `weights` (key -> Decimal) in proportion, exact to the cent.

    Each share is rounded down to the cent; the leftover cents go one at a time to the keys
    with the largest remainders (ties in key order)."""
    keys = [k for k in weights if weights[k] > ZERO]
    out = {k: ZERO for k in weights}
    base = sum((weights[k] for k in keys), ZERO)
    if total == ZERO or base == ZERO:
        return out
    cents_total = int(total * 100)
    exact = {k: Fraction(cents_total) * Fraction(weights[k]) / Fraction(base) for k in keys}
    floors = {k: int(exact[k]) for k in keys}
    left = cents_total - sum(floors.values())
    order = sorted(keys, key=lambda k: (-(exact[k] - floors[k]), keys.index(k)))
    for k in order[:left]:
        floors[k] += 1
    for k in keys:
        out[k] = Decimal(floors[k]) / 100
    return out


def k1_lines(k1):
    """Form 7203 line 3a-3i and 3k amounts and Part III column (a) amounts from K-1 boxes."""
    if type(k1) is not dict or set(k1) - K1_KEYS:
        raise refuse('Form 7203', 'n/a', "Form 7203: unknown Schedule K-1 box: " + ", ".join(sorted(set(k1) - K1_KEYS)) + ".", "Form 7203: unknown Schedule K-1 box: " + ", ".join(sorted(set(k1) - K1_KEYS)) + ".")
    inc = {line: ZERO for line in INCREASE_LINES}
    loss = {line: ZERO for line in LOSS_LINES}
    for box, (up, down) in SIGNED_BOXES.items():
        if box in k1:
            amount = _m(k1[box], f"K-1 box {box}")
            if amount > ZERO:
                inc[up] += amount
            else:
                loss[down] -= amount
    for box, line in INCOME_BOXES.items():
        if box in k1:
            inc[line] += _nonneg(k1[box], f"K-1 box {box}")
    for code, value in _codes(k1, "10", BOX10_CODES).items():
        amount = _m(value, f"K-1 box 10 code {code}")
        if amount > ZERO:
            inc["3i"] += amount
        else:
            loss["40"] -= amount
    if "11" in k1:
        loss["41"] += _nonneg(k1["11"], "K-1 box 11")
    for code, value in _codes(k1, "12", BOX12_CODES).items():
        loss[BOX12_LINE.get(code, "45")] += _nonneg(value, f"K-1 box 12 code {code}")
    box16 = {code: _nonneg(v, f"K-1 box 16 code {code}") for code, v in _codes(k1, "16", BOX16_CODES).items()}
    inc["3k"] += box16.get("A", ZERO) + box16.get("B", ZERO)
    loss["46"] += box16.get("F", ZERO)
    return inc, loss, box16


def _codes(k1, box, allowed):
    given = k1.get(box, {})
    if type(given) is not dict:
        raise refuse('Form 7203', 'n/a', f"Form 7203: K-1 box {box} is given by code.", f"Form 7203: K-1 box {box} is given by code.")
    bad = set(given) - set(allowed)
    if bad:
        raise refuse('Form 7203', 'n/a', f"Form 7203: K-1 box {box} code {sorted(bad)[0]} is not a 2025 code.", f"Form 7203: K-1 box {box} code {sorted(bad)[0]} is not a 2025 code.")
    return given


def form7203(*, k1, beginning_stock_basis, contributions="0", line3j="0", line3l="0", line3m="0",
             line8b="0", line8c="0", line13="0", carryover=None, loans=(), election_1367_1g=False):
    """Return Form 7203 Parts I, II (one column per loan) and III for one shareholder.

    carryover: Part III column (b), by line 35-46. loans: dicts with loan_id, kind ("formal"
    or "open"), and lines 16, 17, 19 and 21 for that loan.
    """
    if election_1367_1g is not False:
        raise refuse('Form 7203', '8a', "Form 7203: the Regulations 1.1367-1(g) election (lines 8a-8c on line 13 and "
                         "nondeductible carryovers) is not built.", "Form 7203: the Regulations 1.1367-1(g) election (lines 8a-8c on line 13 and "
                         "nondeductible carryovers) is not built.")
    inc, loss_a, box16 = k1_lines(k1)
    inc["3j"] = _nonneg(line3j, "line 3j")
    inc["3l"] = _nonneg(line3l, "line 3l")
    inc["3m"] = _nonneg(line3m, "line 3m")
    carry = carryover or {}
    if type(carry) is not dict or set(carry) - set(LOSS_LINES):
        raise refuse('Form 7203', '35', "Form 7203: carryover is keyed by Part III line 35-46.", "Form 7203: carryover is keyed by Part III line 35-46.")
    loss_b = {line: _nonneg(carry.get(line, "0"), f"line {line} column (b)") for line in LOSS_LINES}

    p1 = {"1": _nonneg(beginning_stock_basis, "line 1"), "2": _nonneg(contributions, "line 2"), **inc}
    p1["4"] = sum((inc[k] for k in INCREASE_LINES), ZERO)
    p1["5"] = p1["1"] + p1["2"] + p1["4"]
    p1["6"] = box16.get("D", ZERO)
    after = p1["5"] - p1["6"]
    gain_on_distributions = max(ZERO, -after)
    nondeductible = {"8a": box16.get("C", ZERO), "8b": _nonneg(line8b, "line 8b"),
                     "8c": _nonneg(line8c, "line 8c")}
    nd_total = sum(nondeductible.values(), ZERO)
    line13 = _nonneg(line13, "line 13")
    skipped = after <= ZERO
    p1["7"] = max(ZERO, after)
    if skipped:
        p1.update({k: ZERO for k in ("8a", "8b", "8c", "9", "10", "11", "12", "13", "14")})
    else:
        p1.update(nondeductible)
        p1["9"] = nd_total
        p1["10"] = max(ZERO, p1["7"] - nd_total)
    stock_capacity = p1["10"]

    # Part III column (c): pro rata on stock basis (line 10).
    totals_ab = {line: loss_a[line] + loss_b[line] for line in LOSS_LINES}
    all_ab = sum(totals_ab.values(), ZERO)
    col_c = dict(totals_ab) if stock_capacity >= all_ab else _pro_rata(stock_capacity, totals_ab)
    rest = {line: totals_ab[line] - col_c[line] for line in LOSS_LINES}

    # Part II, one column per loan.
    rows = _loans(loans)
    if "E" in box16 and box16["E"] != sum((r["19"] for r in rows), ZERO):
        raise refuse('Form 7203', '19', "Form 7203: K-1 box 16 code E does not equal the total of line 19.", "Form 7203: K-1 box 16 code E does not equal the total of line 19.")
    net_increase = (p1["4"] - p1["6"] - nd_total - line13 - sum(loss_a.values(), ZERO)
                    - sum(loss_b.values(), ZERO))
    _restore(rows, max(ZERO, net_increase))
    for r in rows:
        r["18"] = r["16"] + r["17"]
        r["20"] = r["18"] - r["19"]
        r["22"] = r["17"]
        r["24"] = r["21"] + r["22"] + r["23"]
        r["25"] = Fraction(r["24"]) / Fraction(r["18"]) if r["18"] else Fraction(0)
        r["26"] = _cents(r["25"] * Fraction(r["19"]))
        r["27"] = r["24"] - r["26"]
    nd_excess = max(ZERO, nd_total - p1["7"])
    debt_27 = sum((r["27"] for r in rows), ZERO)
    line28 = min(nd_excess, debt_27)
    split28 = _pro_rata(line28, {r["loan_id"]: r["27"] for r in rows})
    for r in rows:
        r["28"] = split28[r["loan_id"]]
        r["29"] = r["27"] - r["28"]
    debt_capacity = sum((r["29"] for r in rows), ZERO)
    all_rest = sum(rest.values(), ZERO)
    col_d = dict(rest) if debt_capacity >= all_rest else _pro_rata(debt_capacity, rest)
    col_e = {line: rest[line] - col_d[line] for line in LOSS_LINES}
    split30 = _pro_rata(sum(col_d.values(), ZERO), {r["loan_id"]: r["29"] for r in rows})
    for r in rows:
        r["30"] = split30[r["loan_id"]]
        r["31"] = r["29"] - r["30"]
        r["32"] = r["19"]
        r["33"] = r["26"]
        r["34"] = r["32"] - r["33"]

    p3 = {line: {"a": loss_a[line], "b": loss_b[line], "c": col_c[line], "d": col_d[line], "e": col_e[line]}
          for line in LOSS_LINES}
    p3["47"] = {c: sum((p3[line][c] for line in LOSS_LINES), ZERO) for c in "abcde"}
    if not skipped:
        p1["11"] = p3["47"]["c"]
        p1["12"] = sum((r["23"] for r in rows), ZERO)
        p1["13"] = line13
        p1["14"] = p1["11"] + p1["12"] + p1["13"]
    p1["15"] = max(ZERO, p1["10"] - p1["14"])
    totals = {k: sum((r[k] for r in rows), ZERO) for k in ("16", "17", "18", "19", "20", "21", "22",
                                                             "23", "24", "26", "27", "28", "29", "30",
                                                             "31", "32", "33", "34")}
    return {
        "part1": p1,
        "part2": {"loans": rows, "total": totals},
        "part3": p3,
        "distribution_gain": gain_on_distributions,
        "repayment_gain": {"capital": sum((r["34"] for r in rows if r["kind"] == "formal"), ZERO),
                           "ordinary": sum((r["34"] for r in rows if r["kind"] == "open"), ZERO)},
        "allowed_losses": p3["47"]["c"] + p3["47"]["d"],
        "suspended_losses": {line: p3[line]["e"] for line in LOSS_LINES if p3[line]["e"]},
        "nondeductible_not_carried": max(ZERO, nd_excess - line28),
        "net_increase": net_increase,
        # Instructions for Form 7203, line 17: an open account debt whose year-end balance is more
        # than $25,000 is classified as a formal note at the beginning of the next tax year and
        # must be separately tracked (Regs. 1.1367-2(a)(2)(ii)).
        "formal_note_next_year": [r["loan_id"] for r in rows if r["kind"] == "open" and r["20"] > OPEN_LIMIT],
        "review": [f"Open account {r['loan_id']} began the year above $25,000, so it was classified as a formal "
                   "note at the start of the year and is tracked separately; its repayment gain is still "
                   "ordinary (line 34)." for r in rows if r["kind"] == "open" and r["16"] > OPEN_LIMIT],
    }


def _loans(loans):
    rows, seen = [], set()
    for loan in loans:
        if type(loan) is not dict or set(loan) != LOAN_KEYS:
            raise refuse('Form 7203', '16', "Form 7203: each loan needs loan_id, kind and lines 16, 17, 19 and 21.", "Form 7203: each loan needs loan_id, kind and lines 16, 17, 19 and 21.")
        if loan["loan_id"] in seen or not isinstance(loan["loan_id"], str) or not loan["loan_id"]:
            raise refuse('Form 7203', 'n/a', "Form 7203: each loan needs its own loan_id.", "Form 7203: each loan needs its own loan_id.")
        seen.add(loan["loan_id"])
        if loan["kind"] not in ("formal", "open"):
            raise refuse('Form 7203', 'n/a', "Form 7203: a loan's kind is formal (a written note) or open (open account).", "Form 7203: a loan's kind is formal (a written note) or open (open account).")
        r = {"loan_id": loan["loan_id"], "kind": loan["kind"]}
        for line in ("16", "17", "19", "21"):
            r[line] = _nonneg(loan[line], f"loan {loan['loan_id']} line {line}")
        if r["21"] > r["16"]:
            raise refuse('Form 7203', '21', f"Form 7203: loan {r['loan_id']} debt basis (line 21) is above its balance (line 16).", f"Form 7203: loan {r['loan_id']} debt basis (line 21) is above its balance (line 16).")
        if r["19"] > r["16"] + r["17"]:
            raise refuse('Form 7203', '19', f"Form 7203: loan {r['loan_id']} repayment (line 19) is above the balance (line 18).", f"Form 7203: loan {r['loan_id']} repayment (line 19) is above the balance (line 18).")
        if r["kind"] == "open" and r["17"] and r["19"]:
            raise refuse('Form 7203', '17', f"Form 7203: open account {r['loan_id']} takes the year's net advance (line 17) "
                             "or net repayment (line 19), not both.", f"Form 7203: open account {r['loan_id']} takes the year's net advance (line 17) "
                             "or net repayment (line 19), not both.")
        rows.append(r)
    return rows


def _restore(rows, net_increase):
    """Line 23: the net increase restores reduced debt basis, debts repaid this year first,
    then the rest, each group in proportion to its reduction (Regs. 1.1367-2(c)(2))."""
    for r in rows:
        r["23"] = ZERO
    left = net_increase
    for group in ([r for r in rows if r["19"] > ZERO], [r for r in rows if r["19"] == ZERO]):
        need = {r["loan_id"]: r["16"] - r["21"] for r in group}
        want = sum(need.values(), ZERO)
        give = min(left, want)
        split = dict(need) if give == want else _pro_rata(give, need)
        for r in group:
            r["23"] = split[r["loan_id"]]
        left -= give
