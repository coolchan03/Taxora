"""New York 2025 Form IT-112-R, New York State Resident Credit (taxes paid to another state, a local government
or the District of Columbia), lines 1-34.

Sources (pinned in data/ny-2025-sources-sha256.json, read 2026-12-24): it112r_2025_fill_in.pdf (sha256 eadefeaa...)
and the instructions it112ri_2025.pdf (sha256 72e4f80a...):
  Part 1: lines 1-15 by column (A: as on the New York return; B: sourced to and taxed by the other authority);
    16 = 1 through 15; 18 = 16 - 17; 19 = the net New York adjustment (column A only); 20 = 18 + 19 in column A and
    18 in column B; 22 = 20 + 21 (line 21, the capital gain part of lump-sum distributions).
  Part 2: 24 = 24a + 24b (24a can be negative, as in the instructions' PTET example); 25 = New York State tax
    payable (IT-201: line 39 plus the IT-230 Part 2 line 2 tax, less the household credit on line 40);
    26 = line 22 column B / column A rounded to the fourth decimal place (it can be more than 1.0000);
    27 = 25 x 26; 28 = the smaller of 24 and 27, and the credit may not bring the New York tax below what it would
    be with the other-authority income left out (`tax_if_excluded`); 29 = line 28 of the other IT-112-R forms (and
    IT-112-C line 44); 30 = 28 + 29.
  Part 3: 31 = tax due before credits; 32 = credits applied before this one (household credit first); 33 = 31 - 32;
    34 = the smaller of 30 and 33 (to IT-201 line 41).
Dual residency: line 24 is the other return's tax times line 22 column B over that return's total income, and no
  more than its tax (`dual_residency_other_total_income`). Whole dollars, 50 cents up; line 26 half up.
Entered, not computed: the column amounts, the other authority's tax, the New York tax with that income left out,
  Part 4 (lines 35-37, recorded). Refused: an unreviewed input, negative amounts where the form takes none.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.release_scope import require_state_package

_P = "New York IT-112-R"
ZERO = Decimal("0")
INCOME = tuple(str(n) for n in range(1, 16))
A_KEYS = INCOME + ("17", "19", "21")
B_KEYS = INCOME + ("17", "21")


def _d(label, v, signed=False):
    try:
        x = Decimal(str(v if v not in (None, "") else "0").replace(",", ""))
    except Exception:
        raise ValueError(f"{_P} {label}: enter an amount.") from None
    if not x.is_finite() or (x < 0 and not signed):
        raise ValueError(f"{_P} {label}: enter an amount of zero or more.")
    return x.quantize(Decimal("1"), ROUND_HALF_UP)


def compute_it112r(*, column_a, column_b, line24a, line24b="0", line25, line29="0", line31, line32="0",
                   tax_if_excluded=None, dual_residency_other_total_income=None, dual_residency_other_tax=None,
                   part4=None, reviewed=False):
    require_state_package("NY")
    if reviewed is not True:
        raise ValueError(f"{_P} requires a reviewed input set.")
    for name, given, keys in (("column A", column_a, A_KEYS), ("column B", column_b, B_KEYS)):
        if not isinstance(given, dict) or set(given) - set(keys):
            raise ValueError(f"{_P} {name} takes lines {', '.join(keys)}.")
    a = {k: _d(f"line {k} column A", column_a.get(k), signed=k in ("6", "7", "8", "11", "12", "19")) for k in A_KEYS}
    b = {k: _d(f"line {k} column B", column_b.get(k), signed=k in ("6", "7", "8", "11", "12")) for k in B_KEYS}
    out = {"A": a, "B": b}
    for c in (a, b):
        c["16"] = sum((c[k] for k in INCOME), ZERO)
        c["18"] = c["16"] - c["17"]
    a["20"] = a["18"] + a["19"]
    b["20"] = b["18"]
    for c in (a, b):
        c["22"] = c["20"] + c["21"]
    l = {}
    if dual_residency_other_total_income not in (None, ""):
        total = _d("other return's total income", dual_residency_other_total_income)
        tax = _d("other return's tax", dual_residency_other_tax)
        l["24"] = tax if total <= 0 or b["22"] >= total else (b["22"] * tax / total).quantize(Decimal("1"), ROUND_HALF_UP)
    else:
        l["24a"], l["24b"] = _d("line 24a", line24a, signed=True), _d("line 24b", line24b)
        l["24"] = l["24a"] + l["24b"]
    l["25"] = _d("line 25", line25)
    if a["22"] <= 0:
        raise ValueError(f"{_P} line 22 column A must be more than zero for line 26.")
    l["26"] = (b["22"] / a["22"]).quantize(Decimal("0.0001"), ROUND_HALF_UP)
    l["27"] = (l["25"] * l["26"]).quantize(Decimal("1"), ROUND_HALF_UP)
    l["28"] = max(ZERO, min(l["24"], l["27"]))
    if tax_if_excluded not in (None, ""):
        floor = _d("New York tax with the other income left out", tax_if_excluded)
        l["28_limit"] = max(ZERO, l["25"] - floor)
        l["28"] = min(l["28"], l["28_limit"])
    l["29"] = _d("line 29", line29)
    l["30"] = l["28"] + l["29"]
    l["31"], l["32"] = _d("line 31", line31), _d("line 32", line32)
    l["33"] = max(ZERO, l["31"] - l["32"])
    l["34"] = min(l["30"], l["33"])
    if part4 is not None:
        if not isinstance(part4, dict) or set(part4) - {"35", "36", "37"}:
            raise ValueError(f"{_P} Part 4 takes lines 35, 36 and 37.")
        l.update({k: _d(f"line {k}", v) for k, v in part4.items()})
    out.update(l)
    return out


def compute_forms(forms, *, line25, line31, line32, label, floor=None):
    """Several IT-112-R forms, one for each other authority (IT-112-R-I line 29): each form's lines 1-28, then the
    first form's line 29 = the other forms' line 28 and lines 30-34 on it. Each entry may also hold it230_tax (added
    to line 25), att_line21 (added to line 31) and credits_before (added to line 32). `floor(entry)` gives the line
    28 floor when the entry has no tax_if_excluded; without it, tax_if_excluded must be given."""
    require_state_package("NY")
    if not isinstance(forms, (list, tuple)) or not forms:
        raise ValueError(f"{label} it112r takes a list of Form IT-112-R entries, one for each other authority.")
    prepared = []
    for f in forms:
        f = dict(f)
        if {"line25", "line29", "line31", "line32", "reviewed"} & set(f):
            raise ValueError(f"{label}: Form IT-112-R lines 25, 29, 31 and 32 come from the return.")
        it230 = _d("IT-230 tax", f.pop("it230_tax", "0"))
        att = _d("attachment tax", f.pop("att_line21", "0"))
        before = _d("credits applied before the resident credit", f.pop("credits_before", "0"))
        l25 = max(ZERO, Decimal(str(line25)) + it230)
        if f.get("tax_if_excluded") in (None, ""):
            if floor is None:
                raise ValueError(f"{label}: give tax_if_excluded, the New York tax with the other authority's "
                                 "income left out (IT-112-R line 28).")
            f["tax_if_excluded"] = str(max(ZERO, floor(f) + it230))
        prepared.append((f, l25, Decimal(str(line31)) + att, Decimal(str(line32)) + before))
    run = lambda x, l29="0": compute_it112r(line25=str(x[1]), line29=l29, line31=str(x[2]), line32=str(x[3]),
                                            reviewed=True, **x[0])
    results = [run(x) for x in prepared]
    others = sum((r["28"] for r in results[1:]), ZERO)
    if others:
        results[0] = run(prepared[0], str(others))
    return results


def column_b_line22(entry):
    """Line 22 column B of one entry, as compute_it112r figures it (used for the line 28 floor)."""
    require_state_package("NY")
    b = dict(entry.get("column_b") or {})
    return (sum((_d(f"line {k} column B", b.get(k), signed=True) for k in INCOME + ("21",)), ZERO)
            - _d("line 17 column B", b.get("17")))


from taxora.entry_state_tables import record as _record, rows as _rows  # noqa: E402

_LINES = (("1", "Wages"), ("2", "Taxable interest"), ("3", "Ordinary dividends"), ("4", "Taxable refunds"),
          ("5", "Alimony received"), ("6", "Business income or loss"), ("7", "Capital gain or loss"),
          ("8", "Other gains or losses"), ("9", "Taxable IRA distributions"), ("10", "Taxable pensions"),
          ("11", "Rental, partnership, S corp, trust income"), ("12", "Farm income or loss"),
          ("13", "Unemployment compensation"), ("14", "Taxable Social Security"), ("15", "Other income"),
          ("17", "Total federal adjustments"), ("21", "Lump-sum capital gain part"))
ENTRY_TABLE = _rows(("column_a", "Column A: as on the New York return",
                 _record(*(_LINES + (("19", "Line 19: New York adjustments"),)))),
                ("column_b", "Column B: sourced to and taxed by the other authority", _record(*_LINES)),
                ("line24a", "Line 24a: income tax paid to the other authority (can be negative)"),
                ("line24b", "Line 24b: tax like New York's PTET paid for you"),
                ("tax_if_excluded", "New York tax with that income left out (blank: figured)"),
                ("dual_residency_other_total_income", "Dual residency: total income on the other return"),
                ("dual_residency_other_tax", "Dual residency: tax on the other return"),
                ("it230_tax", "IT-230 Part 2 line 2 tax"), ("att_line21", "IT-201-ATT line 21 (IT-203-ATT adds its own line 20)"),
                ("credits_before", "Credits applied before this one, besides the household credit"),
                ("part4", "Part 4", _record(("35", "Line 35: prepayments"), ("36", "Line 36: overpayment"),
                                            ("37", "Line 37: balance due"))))
