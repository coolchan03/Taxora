"""Georgia 2025 Form 501, fiduciary income tax return, Schedules 1 to 4.

Sources (pinned in data/ga-2025-sources-sha256.json): 501b-2025.pdf (form), 501i-2025.pdf (instruction booklet).
  3 = 1 + 2; 5 = 3 - 4; 6 = $1,350 for a trust or $2,700 for an estate; 7c = 7a - 7b; 8 = 5.19%; 10 = 8 - 9c; 11d = 11a + 11b + 11c.
  Part-year and nonresident: Schedule 4; 8 = 5 - 6 + 7; 9 = 8B / 8A between 0 and 100%; 14 = 8B - (9 x 10) - 12, carried to line 7a.
  Loss carryover: from years before 2018 first, then later years up to 80% of line 7a.
Reading: the ratio is kept to 0.01%.
Refused: unreviewed input, more than three beneficiaries, Schedule 4 amounts on a full-year return, credits above the tax, line 14 above line 13.
Entered, not computed: other-state credit, Schedules 5 and 5B (these can be claimed only on an electronic return), interest and penalties;
line 18 comes from Form 500 UET when given as form500uet (state_ga_500uet: line 1 = line 8, 2 = lines 9c and 11c).
  Not built: Schedule 6, Schedule 7 (loss carryback), qualified funeral trusts and bankruptcy estates.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import Sheet, ZERO, form_lines, nonneg, signed, whole
from taxora.entry_state_tables import grid, values
from taxora.release_scope import require_state_package

RATE = Decimal("0.0519")
EXEMPTION = {"trust": Decimal(1350), "estate": Decimal(2700)}
ENTRY_CHOICES = {"entity": tuple(EXEMPTION), "residency": ("full-year", "part-year", "nonresident")}
ENTRY_TABLES = {
    "adjustments": form_lines("1 Other states' municipal interest; 2 Income taxes other than Georgia; 3 Expense of exempt income;"
                              " 4 Federal loss carryover; 5 Other additions; 7 U.S. interest; 8 Other states' tax refunds; 10 Other subtractions"),
    "beneficiaries": values("Share of income", limit=3),
    "all_sources": grid((("1", "Interest"), ("2", "Dividends"), ("3", "Business income or loss"), ("4", "Other income or loss"),
                         ("6", "Federal deductions"), ("7", "Net adjustments")), ("a", "All sources"), ("b", "Georgia")),
    "losses": form_lines("old From years before 2018; new From 2018 and later"),
    "credits": form_lines("9a Other states' tax; 9b Schedule 5 credits"),
    "payments": form_lines("11a Estimated tax; 11b Withholding; 11c Schedule 5B refundable credits; 14 Credit to 2026; 15 Interest;"
                           " 16 Late payment penalty; 17 Late filing penalty; 18 Underpayment penalty")}
ENTRY_CAPTIONS = {"adjusted_total_income": "Line 1 adjusted total income", "adjustments": "Schedule 2 adjustments", "beneficiaries": "Schedule 3 shares",
                  "all_sources": "Schedule 4 (part-year or nonresident)", "losses": "Georgia loss carryover"}


def compute_ga501(*, entity="trust", residency="full-year", adjusted_total_income="0", adjustments=None, beneficiaries=(), all_sources=None, losses=None,
                  credits=None, payments=None, form500uet=None, reviewed=False):
    require_state_package("GA")
    p = "Georgia Form 501"
    if not reviewed:
        raise ValueError(f"{p} input must be reviewed.")
    for value, key in ((entity, "entity"), (residency, "residency")):
        if value not in ENTRY_CHOICES[key]:
            raise ValueError(f"{p}: {key} must be one of " + ", ".join(ENTRY_CHOICES[key]) + ".")
    full = residency == "full-year"
    if full == bool(all_sources):
        raise ValueError(f"{p}: Schedule 4 is needed for a part-year or nonresident return, and only then.")
    s, a = Sheet(p), Sheet(p + " Schedule 2", "a").typed(adjustments, "1 2 3 4 5 7 8 10", label="line")
    a.total("6", "1 2 3 4 5")
    a.total("11", "7 8 10")
    a.total("12", "6 -11")
    people = [nonneg(p, "beneficiary's share", v) for v in beneficiaries]
    if len(people) > 3:
        raise ValueError(f"{p} Schedule 3 has room for three beneficiaries.")
    b = {"b" + k: v for k, v in zip("abc", people)}
    b["bd"] = sum(people, ZERO)
    c = Sheet(p + " Schedule 4", "c")
    if full:
        s["1"], s["2"], s["4"], s["6"] = signed(adjusted_total_income), a["a12"], b["bd"], EXEMPTION[entity]
        s.total("3", "1 2")
        s.total("5", "3 -4")
        s.total("7a", "5 -6")
    else:
        if signed(adjusted_total_income):
            raise ValueError(f"{p}: lines 1 to 6 stay blank when Schedule 4 is used.")
        c.columns(all_sources, {**{n: "ab" for n in "12346"}, "7": "b"}, ("3", "4", "7"))
        c["c7a"] = a["a12"]
        for k in "ab":
            c.total("5" + k, f"1{k} 2{k} 3{k} 4{k}")
            c.total("8" + k, f"5{k} -6{k} 7{k}")
        share = c["c8b"] / c["c8a"] if c["c8a"] > 0 else ZERO
        c["c9"] = (min(max(share, ZERO), Decimal(1)) * 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        c["c10"], c["c12"] = EXEMPTION[entity], b["bd"]
        c["c11"] = whole(c["c10"] * c["c9"] / 100)
        c.total("13", "11 12")
        s["7a"] = c.total("14", "8b -13")
    carry, base = Sheet(p + " loss carryover").typed(losses, "old new", label="line"), max(s["7a"], ZERO)
    older = min(carry("old"), base)
    s["7b"] = older + min(carry("new"), whole(base * Decimal("0.8")), base - older)
    s["7c"] = base - s["7b"]
    s["8"] = whole(s["7c"] * RATE)
    s.typed(credits, "9a 9b", label="credit line")
    s.total("9c", "9a 9b")
    if s["9c"] > s["8"]:
        raise ValueError(f"{p} line 9c cannot be more than line 8.")
    s.total("10", "8 -9c")
    s.typed(payments, "11a 11b 11c 14 15 16 17 18", label="payment line")
    uet = None
    if form500uet is not None:
        from taxora.state_ga_500uet import compute_500uet
        given = dict(form500uet)
        if s("18") or {"line1", "line2", "withholding"} & set(given):
            raise ValueError(f"{p}: Form 500 UET takes lines 1 and 2 and the withholding from Form 501 and fills line 18.")
        uet = compute_500uet(line1=s("8"), line2=s("9c") + s("11c"), withholding=s("11b"), **given)
        s["18"] = uet["penalty"]
    s.total("11d", "11a 11b 11c")
    s.total("12", "10 -11d", least=0)
    s.total("13", "11d -10", least=0)
    if s("14") > s["13"]:
        raise ValueError(f"{p} line 14 cannot be more than line 13.")
    s.total("20", "13 -14 -15 -16 -17 -18", least=0)
    s.total("19", "12 14 15 16 17 18 -13", least=0)
    return {**s, **a, **b, **c, **({"500uet": uet} if uet else {})}


from taxora.state_ga_form500_return import ENTRY_TABLES as _GA500_TABLES  # noqa: E402

ENTRY_TABLES = {**ENTRY_TABLES, "form500uet": _GA500_TABLES["form500uet"]}
