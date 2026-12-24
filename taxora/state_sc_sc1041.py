"""South Carolina 2025 Form SC1041, fiduciary income tax return, Parts I to V.

Source (pinned in data/sc-2025-sources-sha256.json): SC1041_2025.pdf, which holds the form and its instructions.
  5 = 1 + 2 + 3 + 4; 7 = 5 - 6; 8 = 0% under $3,560, 3% less $107 under $17,830, 6% less $642 above; 11 = 8 + 9 - 10; 13 = 11 + 12.
  Part I: 1f, 2f, 3 = 1f - 2f, 5 = 3 + 4. Part II: the adjustment follows the shares of federal distributable net income.
  Part III: column D = column C x the fiduciary's percentage, plus undistributed South Carolina gain on line 4; line 22 column D goes to line 1 of
  a nonresident return. Part IV: tax withheld at 6% of each nonresident beneficiary's South Carolina income. Part V: exemption x the income ratio.
Readings: percentages have two significant digits as the instructions show, and the largest share takes the rounding.
  The ratio of Part V has two decimals of a percent and is between 0 and 100. Penalties reduce an overpayment.
Refused: unreviewed input, more than eight beneficiaries (five nonresident), nonresidents without Part III, a Part III on a resident return without
  nonresident beneficiaries, credits above lines 8 and 9, a credit to 2026 above the overpayment.
Entered, not computed: SC4972, I-335, SC1040TC, SC2210 (unless given as sc2210, state_sc_2210), line 3 (with the 44% capital gain deduction), Part I amounts.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import Sheet, ZERO, form_lines, nonneg, signed, split, whole
from taxora.entry_state_tables import grid, rows
from taxora.release_scope import require_state_package

WITHHOLDING = Decimal("0.06")
_INCOME = (("1", "Interest"), ("2", "Dividends"), ("3", "Business income or loss"), ("4", "Capital gain or loss"),
           ("5", "Rents, partnerships, other trusts"), ("6", "Farm income or loss"), ("7", "Ordinary gain or loss"), ("8", "Other income"),
           ("10", "Interest expense"), ("11", "Taxes"), ("12", "Fiduciary fees"), ("13", "Charitable deduction"),
           ("14", "Attorney and preparer fees"), ("15a", "Other deductions"), ("15b", "Net operating loss"), ("18", "Distributions"),
           ("19f", "Estate tax, fiduciary"), ("19b", "Estate tax, beneficiary"), ("20", "Exemption"))
ENTRY_CHOICES = {"residency": ("resident", "nonresident")}
ENTRY_TABLES = {
    "adjustments": form_lines("1a State and local interest; 1b State income taxes deducted; 1c Federal loss carryover; 1d Out-of-state losses;"
                              " 1e Other additions; 2a U.S. interest; 2b State tax refunds; 2c South Carolina loss carryover;"
                              " 2d Active trade or business deduction; 2e Other subtractions; 4 Adjustment from other trusts and partnerships"),
    "beneficiaries": rows(("income", "Share of distributable net income"), ("nonresident", "Nonresident", "yes"),
                          ("exempt", "Exempt from withholding (I-41)"), limit=8),
    "south_carolina_sources": grid(_INCOME, ("b", "Federal"), ("c", "South Carolina")),
    "taxes": form_lines("9 Lump-sum or active trade tax; 10 Nonrefundable credits"),
    "payments": form_lines("14a Paid with extension; 14b Withholding; 15a Estimated payments; 15b Applied from 2024; 18a Late penalty; 18b Interest;"
                           " 19 Underpayment penalty; 21 Credit to 2026")}
ENTRY_CAPTIONS = {"adjustments": "Part I fiduciary adjustment", "beneficiaries": "Part II beneficiaries", "south_carolina_sources": "Part III",
                  "fiduciary_income": "Fiduciary's share of distributable net income", "principal_modifications": "Line 3 modifications",
                  "undistributed_gain": "Undistributed South Carolina capital gain", "exemption": "Federal exemption"}


def _percent(v):
    """Two significant digits: 32, 3.2, 0.32."""
    return ZERO if not v else Decimal(100) if v == 100 else v.quantize(Decimal(1).scaleb(v.adjusted() - 1), rounding=ROUND_HALF_UP)


def compute_sc1041(*, residency="resident", federal_taxable_income="0", exemption=0, principal_modifications="0", adjustments=None,
                   beneficiaries=(), fiduciary_income=0, south_carolina_sources=None, undistributed_gain="0", taxes=None, payments=None, sc2210=None, reviewed=False):
    require_state_package("SC")
    p = "South Carolina SC1041"
    if not reviewed:
        raise ValueError(f"{p} input must be reviewed.")
    if residency not in ENTRY_CHOICES["residency"]:
        raise ValueError(f"{p}: residency must be resident or nonresident.")
    resident = residency == "resident"
    s, a = Sheet(p), Sheet(p + " Part I", "a").typed(adjustments, "1a 1b 1c 1d 1e 2a 2b 2c 2d 2e", "4", label="line")
    a.total("1f", "1a 1b 1c 1d 1e")
    a.total("2f", "2a 2b 2c 2d 2e")
    a.total("3", "1f -2f")
    a.total("5", "3 4")
    people = [r for r in beneficiaries if r.get("income") or r.get("nonresident")]
    if len(people) > 8:
        raise ValueError(f"{p} Part II has room for eight beneficiaries.")
    weights = [nonneg(p, "beneficiary's share", r.get("income") or 0) for r in people] + [nonneg(p, "fiduciary's share", fiduciary_income)]
    shares = split(a["a5"], weights, _percent)
    if people and not shares:
        raise ValueError(f"{p} Part II: enter the shares of distributable net income.")
    b, own = Sheet(p), Decimal(100)
    for letter, w, (part, amount) in zip([*"abcdefgh"[:len(people)], "i"], weights, shares):
        b[f"b2{letter}"], b[f"b3{letter}"], b[f"b4{letter}"] = w, part, amount
    if shares:
        b["b2t"], b["b4t"], own = sum(weights), a["a5"], shares[-1][0]
    away = [(r, shares[i][0]) for i, r in enumerate(people) if r.get("nonresident") in (True, "yes", "Yes", "true")]
    if len(away) > 5:
        raise ValueError(f"{p} Part IV has room for five nonresident beneficiaries.")
    if bool(south_carolina_sources) != bool(away or not resident):
        raise ValueError(f"{p}: Part III is needed for a nonresident return or nonresident beneficiaries, and only then.")
    c, f = Sheet(p + " Part III", "c"), Sheet(p + " Part IV")
    if south_carolina_sources:
        c.columns(south_carolina_sources, {n: "b" if n in ("18", "19f", "19b", "20") else "bc" for n, _ in _INCOME}, tuple("345678"))
        if not resident:
            for n, _ in _INCOME[:15]:
                if f"c{n}c" in c:
                    c[f"c{n}d"] = whole(c(n + "c") * own / 100)
            if signed(undistributed_gain):
                c["c4d"] = c("4d") + signed(undistributed_gain)
        for k in "bc" if resident else "bcd":
            c["c9" + k] = sum((c(f"{n}{k}") for n in range(1, 9)), ZERO)
            c["c16" + k] = sum((c(n + k) for n in ("10", "11", "12", "13", "14", "15a", "15b")), ZERO)
            c["c17" + k] = c["c9" + k] - c["c16" + k]
        c["c21b"] = c("18b") + c("19fb") + c("19bb") + c("20b")
        c["c22b"], c["c22c"] = c["c17b"] - c["c21b"], c["c17c"]
        if not resident:
            c["c22d"] = c["c17d"]
        if away:
            c["c23c"] = sum((part for _, part in away), ZERO)
            c["c24c"] = whole(c["c22c"] * c["c23c"] / 100)
    for letter, (r, part) in zip("abcde", away):
        gain, ordinary = whole(c("4c") * part / 100), whole((c["c22c"] - c("4c")) * part / 100)
        exempt = nonneg(p, "exempt from withholding", r.get("exempt") or 0)
        f["db" + letter], f["dc" + letter], f["dd" + letter], f["de" + letter] = part, gain, ordinary, exempt
        f["df" + letter] = whole(max(gain + ordinary - exempt, ZERO) * WITHHOLDING)
    if away:
        for k in "bcdef":
            f[f"d{k}t"] = sum((f(f"d{k}{x}") for x in "abcde"), ZERO)
    allowance = nonneg(p, "exemption", exemption)
    if resident:
        s["1"], s["2"], s["4"], s["6"] = signed(federal_taxable_income), allowance, shares[-1][1] if shares else a["a5"], allowance
    else:
        if signed(federal_taxable_income):
            raise ValueError(f"{p}: a nonresident return takes line 1 from Part III.")
        share = c["c9d"] / c["c9b"] if c["c9b"] > 0 else ZERO
        f["e1"] = allowance
        f["e2"] = (min(max(share, ZERO), Decimal(1)) * 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        f["e3"] = whole(allowance * f["e2"] / 100)
        s["1"], s["6"] = c["c22d"], f["e3"]
    s["3"] = signed(principal_modifications)
    s.total("5", "1 2 3 4")
    s.total("7", "5 -6", least=0)
    t = s["7"]
    s["8"] = ZERO if t < 3560 else whole(t * Decimal("0.03") - 107) if t < 17830 else whole(t * Decimal("0.06") - 642)
    s.typed(taxes, "9 10", label="tax line")
    if s("10") > s["8"] + s("9"):
        raise ValueError(f"{p} line 10: credits cannot be more than lines 8 and 9.")
    s.total("11", "8 9 -10")
    s["12"] = f("dft")
    s.total("13", "11 12")
    s.typed(payments, "14a 14b 15a 15b 18a 18b 19 21", label="payment line")
    form2210 = None
    if sc2210 is not None:
        from taxora.state_sc_2210 import compute_sc2210
        given = {**sc2210}
        if set(given) & {"line1", "line2", "line5"}:
            raise ValueError("South Carolina SC2210 takes its tax and withholding from this SC1041.")
        if s("19"):
            raise ValueError(f"{p} line 19: enter the penalty or the SC2210, not both.")
        form2210 = compute_sc2210(line1=s["13"], line5=s("14b"), **given)
        s["19"] = form2210["penalty"]
    s.total("14", "14a 14b")
    s.total("15", "15a 15b")
    s.total("16", "14 15")
    s.total("18", "18a 18b")
    s.total("17", "16 -13 -18 -19", least=0)
    s.total("20", "13 18 19 -16", least=0)
    if s("21") > s["17"]:
        raise ValueError(f"{p} line 21 cannot be more than the overpayment.")
    s.total("22", "17 -21")
    return {**s, **a, **b, **c, **f, **({"sc2210": form2210} if form2210 else {})}


from taxora.state_sc_sc1040 import ENTRY_TABLES as _SC1040_TABLES  # noqa: E402

ENTRY_TABLES = {**ENTRY_TABLES, "sc2210": _SC1040_TABLES["sc2210"]}
