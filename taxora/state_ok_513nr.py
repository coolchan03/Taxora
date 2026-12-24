"""Oklahoma 2025 Form 513-NR, nonresident fiduciary return of income (pages 1-3).

Source (pinned in data/ok-2025-sources-sha256.json): 513-NR-Pkt-2025.pdf (2025 Oklahoma Nonresident Fiduciary Income Tax
Forms and Instructions; the form on its last pages, the line instructions on pages 7-10).
  Column A federal amount, column B Oklahoma amount. 9 = 1 to 8; 12 = 9 + 10 + 11; 18 = 13 to 17 (line 14 is column B
  only); 19 = 12B - 18B (Oklahoma source); 19a = 12A - 18A (all sources); 20 = 19 / 19a, limited to 100%; 24 = 21 + 22
  + 23; 26 = 19a - 24 - 25b + 25a; 27 = the Trusts and Estates Income Tax Table on line 26 (the same table as Form 513,
  `state_ok_fiduciary.fiduciary_tax`); 28 = 20; 29 = 27 x 28 plus any housing credit recapture or section 965(h)
  installment; 31 = 29 - 30, not below zero; 38 = 32 to 36 less 37; 39 = 38 - 31 when more; 41 = 39 - 40;
  42 = 31 - 38 when more; 45 = 42 + 43 + 44a + 44b.
Readings: whole dollars; line 20 is kept to two decimals of a percent (four of a fraction), as for Form 511-NR, because the
  form does not say how many; it is zero when line 19 is not positive and 100% when line 19a is not positive.
Refused: unreviewed input; unknown lines; a column A amount on line 14; credits above line 29; a credit to 2026 above the
  overpayment; an ESBT or charitable trust's own tax computation (line 29 box "1").
Entered, not computed: lines 1-8 and 10-17 in their columns, lines 21-23 and 25a-25b, credits (Form 511-CR), the recapture
  or installment added on line 29, payments 32-37, line 40, underpayment interest (OW-8-P) and late penalty and interest.
  Not built: Form 561-NR-F (line 16), Part 2 (the Oklahoma Schedule K-1).
"""
from decimal import Decimal

from taxora._state_lines import ZERO, nonneg, ratio, signed, whole
from taxora.release_scope import require_state_package
from taxora.state_ok_fiduciary import fiduciary_tax

_P = "Oklahoma Form 513-NR"
INCOME = ("1", "2", "3", "4", "5", "6", "7", "8")
ADDITIONS = ("10", "11")
SUBTRACTIONS = ("13", "14", "15", "16", "17")
LOSSES = ("3", "4", "5", "6", "7", "8")
SINGLE = ("21", "22", "23", "25a", "25b", "29_addition", "30", "32", "33", "34", "35", "36", "37", "40", "43", "44a", "44b")


def compute_513nr(*, columns=None, lines=None, special_trust=False, reviewed=False):
    """columns: lines 1-8, 10, 11 and 13-17, each {"a": federal, "b": Oklahoma} (line 14: b only).
    lines: 21, 22, 23, 25a, 25b, 29_addition (recapture or 965(h) installment), 30 and 32-44b."""
    require_state_package("OK")
    if reviewed is not True:
        raise ValueError(f"{_P} input must be reviewed.")
    if special_trust:
        raise ValueError(f"{_P}: an ESBT or charitable trust attaches its own tax computation, which is not supported.")
    cols, single = dict(columns or {}), dict(lines or {})
    allowed = INCOME + ADDITIONS + SUBTRACTIONS
    for given, names, what in ((cols, allowed, "a column line"), (single, SINGLE, "a line")):
        extra = set(given) - set(names)
        if extra:
            raise ValueError(f"{_P} has no {what} {sorted(extra)[0]}.")
    l = {}
    for k in allowed:
        row = cols.get(k) or {}
        if not isinstance(row, dict) or set(row) - {"a", "b"}:
            raise ValueError(f"{_P} line {k}: give column a (federal) and b (Oklahoma).")
        if k == "14" and row.get("a") not in (None, "", "0", 0):
            raise ValueError(f"{_P} line 14 has an Oklahoma column only.")
        for c in "ab":
            v = row.get(c)
            v = "0" if v in (None, "") else str(v)
            l[k + c] = signed(v) if k in LOSSES else nonneg(_P, f"line {k} column {c.upper()}", v)
    for k in SINGLE:
        v = single.get(k)
        l[k] = nonneg(_P, f"line {k}", "0" if v in (None, "") else str(v))
    for c in "ab":
        l["9" + c] = sum((l[k + c] for k in INCOME), ZERO)
        l["12" + c] = l["9" + c] + l["10" + c] + l["11" + c]
        l["18" + c] = sum((l[k + c] for k in SUBTRACTIONS), ZERO)
    l["19"], l["19a"] = l["12b"] - l["18b"], l["12a"] - l["18a"]
    l["20"] = l["28"] = min(ratio(l["19"], l["19a"], 4), Decimal(1))
    l["24"] = l["21"] + l["22"] + l["23"]
    l["26"] = l["19a"] - l["24"] - l["25b"] + l["25a"]
    l["27"] = fiduciary_tax(str(l["26"]))
    l["29"] = whole(l["27"] * l["28"]) + l["29_addition"]
    if l["30"] > l["29"]:
        raise ValueError(f"{_P} line 30 credits cannot be more than the tax on line 29.")
    l["31"] = max(l["29"] - l["30"], ZERO)
    l["38"] = l["32"] + l["33"] + l["34"] + l["35"] + l["36"] - l["37"]
    l["39"] = max(l["38"] - l["31"], ZERO)
    if l["40"] > l["39"]:
        raise ValueError(f"{_P} line 40 cannot be more than the overpayment on line 39.")
    l["41"] = l["39"] - l["40"]
    l["42"] = max(l["31"] - l["38"], ZERO)
    l["45"] = l["42"] + l["43"] + l["44a"] + l["44b"]
    return l
