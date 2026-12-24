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
