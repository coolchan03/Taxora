"""Minnesota 2025 Form M2, income tax return for estates and trusts, lines 1-42 and 44-78.

Sources (pinned in data/mn-2025-sources-sha256.json): m2-25.pdf (2025 Form M2) and m2-inst-25.pdf (2025 Estate and Trust
Income Tax Instructions, with the 2025 Tax Table and the schedule for $90,000 and over).
  5 = 1 to 4; 8 = 6 + 7; 9 = 5 - 8; 10 = the tax table (under $90,000) or the rate schedule ($90,000 and over:
  5.35% to $23,810; $1,273.84 + 6.80% to $94,590; $6,086.88 + 7.85% to $165,205; $11,630.16 + 9.85% over);
  15 = 10 to 14; 25 = 16 to 21, 22d, 23, 24; 26 = 15 - 25 (blank when zero or less); 34 = 27 to 33;
  35 = 26 - 34; 39 = 35 to 38 when line 35 has an amount (figured as 26 + 36 to 38 - 34, so a penalty is not lost
  when line 35 is zero); 40 = 34 - (26 + 36 to 38); 42 = 40 - 41.
  58 = 44 to 57; 75 = 59 to 74. Lines 76-78: column D = each share of federal distributable net income (column C) over
  the total; column E = the line 78 additions and subtractions times column D; lines 4 and 6 are the fiduciary's
  column E (line 77). With no distributable net income everything stays with the fiduciary.
  The tax table: every row I could read (895 of the 901, all of 0-$90,000) equals the rate schedule on the row's
  midpoint rounded to the dollar, with the $0-$20 row at zero, so the table is figured that way here.
Readings: amounts rounded to whole dollars (the instructions' rule: under 50 cents down, 50 cents or more up); each
  beneficiary's column E rounded to the dollar and the fiduciary taking the remainder, so the shares add up to line 78;
  line 10 zero when line 9 is zero or less.
Refused: unreviewed input; a negative column C share; line 41 above line 40; unknown lines.
Entered, not computed: Schedule M2NM (lines 2 and 7), Form 4972 (line 3), Schedules M2SB, NIIT, M1LS, M2MT and KF
  composite tax (lines 11-14), credits (16-24 and 27-33), penalty, interest, Schedule EST; the addition and subtraction
  items, including adjustments the instructions assign wholly to the fiduciary or a beneficiary (give them as entered
  shares outside this allocation). Not built: Schedule KF, printing and a screen.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, nonneg, signed, whole
from taxora.release_scope import require_state_package

_P = "Minnesota M2"
SCHEDULE = ((23810, Decimal("0"), Decimal("0.0535"), 0), (94590, Decimal("1273.84"), Decimal("0.068"), 23810),
            (165205, Decimal("6086.88"), Decimal("0.0785"), 94590), (None, Decimal("11630.16"), Decimal("0.0985"), 165205))
TABLE_LIMIT = 90000
ADDITIONS = tuple(str(n) for n in range(44, 54))
SUBTRACTIONS = tuple(str(n) for n in range(59, 71))
ENTERED = ("2", "3", "7", "11", "12", "13a", "13b", "14", "16", "17", "18", "19", "20", "21", "22d", "23", "24",
           "27", "28", "29", "30", "31", "32", "33", "36", "37", "38", "41")


def _schedule(amount):
    for top, base, rate, over in SCHEDULE:
        if top is None or amount <= top:
            return whole(base + rate * (amount - over))


def tax(amount):
    """Line 10: the 2025 tax table below $90,000 (rows of $100, with $0-$20 and $20-$100 first), else the schedule."""
    require_state_package("MN")
    a = Decimal(amount)
    if a <= 0 or a < 20:
        return ZERO
    if a >= TABLE_LIMIT:
        return _schedule(a)
    mid = Decimal(60) if a < 100 else (a // 100) * 100 + 50
    return _schedule(mid)


def _amt(label, v, negative=False):
    v = "0" if v in (None, "") else str(v)
    return signed(v) if negative else nonneg(_P, label, v)


def _known(label, given, allowed):
    extra = set(given) - set(allowed)
    if extra:
        raise ValueError(f"{_P} {label}: unknown lines {sorted(extra)}.")


def compute_m2(*, federal_taxable_income="0", additions=None, subtractions=None, beneficiary_dni=(),
               fiduciary_dni="0", lines=None, reviewed=False):
    """additions: lines 44-53; subtractions: 59-70; beneficiary_dni: column C for each beneficiary (line 76);
    fiduciary_dni: column C line 77; lines: 2, 3, 7, 11-14 (13a, 13b), 16-24 (22d), 27-33, 36-38, 41.
    """
    require_state_package("MN")
    if reviewed is not True:
        raise ValueError(f"{_P} input must be reviewed.")
    out = {"1": _amt("line 1", federal_taxable_income, True)}
    add, sub, ln = dict(additions or {}), dict(subtractions or {}), dict(lines or {})
    _known("additions", add, ADDITIONS)
    _known("subtractions", sub, SUBTRACTIONS)
    _known("lines", ln, ENTERED)
    for k in ADDITIONS:
        out[k] = _amt(f"line {k}", add.get(k))
    for k in SUBTRACTIONS:
        out[k] = _amt(f"line {k}", sub.get(k))
    for k in ENTERED:
        out[k] = _amt(f"line {k}", ln.get(k))
    out["58"] = sum((out[k] for k in ADDITIONS), ZERO)
    out["75"] = sum((out[k] for k in SUBTRACTIONS), ZERO)
    shares = [_amt(f"line 76 beneficiary {i} column C", v) for i, v in enumerate(beneficiary_dni, 1)]
    fid = _amt("line 77 column C", fiduciary_dni)
    total = sum(shares, ZERO) + fid
    out["78C"], out["78E_add"], out["78E_sub"] = total, out["58"], out["75"]
    given_add = given_sub = ZERO
    for i, c in enumerate(shares, 1):
        pct = c / total if total > 0 else ZERO
        out[f"76C_{i}"], out[f"76D_{i}"] = c, pct
        out[f"76E_add_{i}"], out[f"76E_sub_{i}"] = whole(out["58"] * pct), whole(out["75"] * pct)
        given_add += out[f"76E_add_{i}"]
        given_sub += out[f"76E_sub_{i}"]
    out["77C"], out["77D"] = fid, (fid / total if total > 0 else Decimal(1))
    out["77E_add"] = out["4"] = out["58"] - given_add
    out["77E_sub"] = out["6"] = out["75"] - given_sub
    out["5"] = out["1"] + out["2"] + out["3"] + out["4"]
    out["8"] = out["6"] + out["7"]
    out["9"] = out["5"] - out["8"]
    out["10"] = tax(out["9"])
    out["13"] = out["13a"] + out["13b"]
    out["15"] = out["10"] + out["11"] + out["12"] + out["13"] + out["14"]
    out["25"] = sum((out[k] for k in ("16", "17", "18", "19", "20", "21", "22d", "23", "24")), ZERO)
    out["26"] = max(out["15"] - out["25"], ZERO)
    out["34"] = sum((out[k] for k in ("27", "28", "29", "30", "31", "32", "33")), ZERO)
    out["35"] = max(out["26"] - out["34"], ZERO)
    later = out["36"] + out["37"] + out["38"]
    out["39"] = max(out["26"] + later - out["34"], ZERO)
    out["40"] = max(out["34"] - (out["26"] + later), ZERO)
    if out["41"] > out["40"]:
        raise ValueError(f"{_P} line 41 cannot be more than the overpayment on line 40.")
    out["42"] = out["40"] - out["41"]
    return out
