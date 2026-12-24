"""Form 1065 (2025) Worksheet for Figuring Net Earnings (Loss) From Self-Employment.

Source: 2025 Instructions for Form 1065, "Self-Employment", Schedule K lines 14a-14c, the
worksheet and its Worksheet Instructions (irs.gov/pub/irs-prior/i1065--2025.pdf, pages 44-45,
read 2026-12-14). The 2024 Instructions for Form 1065 (irs.gov/pub/irs-prior/i1065--2024.pdf) have the
same worksheet, lines and Worksheet Instructions (compared 2026-12-24; only wording and page breaks
differ), so tax year 2024 uses it too. In short:

  1a Schedule K line 1; 1b net income (loss) from certain rental real estate activities
  (Schedule K line 2 rentals held by a dealer, or with services rendered to occupants);
  1c Schedule K line 3c; 1d net loss from Form 4797 Part II line 17 included on line 1a, as a
  positive amount; 1e = 1a through 1d; 2 net gain from Form 4797 Part II line 17 included on
  line 1a; 3a = 1e - 2; 3b part of 3a allocated to limited partners, estates, trusts,
  corporations, exempt organizations and IRAs; 3c = 3a - 3b ("Include each general partner's
  share of line 3c in box 14 of Schedule K-1 using code A"); 4a guaranteed payments
  (Schedule K line 4c) derived from a trade or business under section 1402(c); 4b part of 4a
  allocated to limited partners for other than services and to estates, trusts, corporations,
  exempt organizations and IRAs; 4c = 4a - 4b ("Include each general partner's share and each
  limited partner's share of line 4c"); 5 = 3c + 4c, Schedule K line 14a.
  "Lines 3b and 4b. Allocate the amounts on these lines in the same way Form 1065, page 1,
  line 23, is allocated to these particular partners."
  Schedule K-1: "Don't complete this line for any partner that is an estate, a trust, a
  corporation, an exempt organization, or an IRA."

Here each individual general partner's share of line 3a follows their share of page 1
line 23 (K-1 box 1 over Schedule K line 1), and line 3b is the rest. A limited partner's
guaranteed payments count on line 4c only when they are for services (K-1 box 4a);
guaranteed payments for capital (box 4b) to a limited partner are line 4b.

Not built: line 4a's "other ordinary business income and expense items" beyond guaranteed
payments, the section 1402(i) options and commodities dealer adjustment, group investment
programs, and computing codes B and C (gross farming or fishing income and gross nonfarm
income), which the preparer enters per partner.
"""
from decimal import Decimal, ROUND_HALF_UP

from .individual_payroll import WorkpaperError, guided
from .money import money

ZERO = Decimal("0.00")
CENT = Decimal("0.01")


def worksheet(*, k_values, page1_line6, partners, line1b, gp_from_trade_or_business, codes_b_c):
    """Return {"lines": worksheet lines, "partners": {pid: {"A", "B", "C"}}}.

    partners: {pid: {"individual", "general", "box1", "box4a", "box4b"}}; individual is False
    for an estate, trust, corporation, exempt organization, partnership or IRA.
    A partner that is itself a partnership may add "upper_tier_partnership": true (with individual
    false): it is then counted like an individual partner. Neither exclusion list in the 2025 i1065
    (worksheet lines 3b and 4b, and the K-1 note on box 14) names a partnership, so its share
    reaches box 14 for its own partners; this is the preparer's reviewed choice (KNOWN_ISSUES 29).
    codes_b_c: {pid: {"B", "C"}} reviewed gross farming or fishing and gross nonfarm income
    for each individual partner, and each upper-tier partnership partner (zero allowed).
    """
    if type(gp_from_trade_or_business) is not bool:
        raise guided("Self-employment worksheet", "Guaranteed payments",
            "Say whether the guaranteed payments are derived from a trade or business "
                             "(section 1402(c)).",
            "Set the guaranteed payments trade or business flag to true or false.")
    k = {key: money(str(k_values[key])) for key in ("1", "2", "3c", "4c")}
    line6 = money(str(page1_line6))
    l1a, l1b, l1c = k["1"], money(str(line1b)), k["3c"]
    if k["2"] == ZERO and l1b != ZERO:
        raise guided("Self-employment worksheet", "Line 1b",
            "Worksheet line 1b comes from Schedule K line 2, which is zero.",
            "Set line 1b to zero, or enter Schedule K line 2.")
    l1d = max(ZERO, -line6)
    l1e = l1a + l1b + l1c + l1d
    l2 = max(ZERO, line6)
    l3a = l1e - l2

    shares = {}
    base = {"individual", "general", "box1", "box4a", "box4b"}
    counted = {}
    for pid, p in partners.items():
        if set(p) not in (base, base | {"upper_tier_partnership"}):
            raise guided("Form 1065", f"Self-employment worksheet partner {pid}",
                f"Self-employment worksheet partner {pid} is incomplete.",
                "Supply individual, general, box1, box4a and box4b for the partner.")
        upper = p.get("upper_tier_partnership", False)
        if type(upper) is not bool or (upper and p["individual"]):
            raise guided("Form 1065", f"Self-employment worksheet partner {pid}",
                "upper_tier_partnership is true or false, and only for a partner that isn't an individual.",
                "Set individual false for a partnership partner, or leave upper_tier_partnership out.")
        counted[pid] = bool(p["individual"]) or upper
    for pid, p in partners.items():
        share = ZERO
        if counted[pid] and p["general"] and l3a != ZERO:
            if k["1"] == ZERO:
                raise guided("Self-employment worksheet", "Line 3b",
                    "Worksheet line 3b follows the page 1 line 23 allocation, and Schedule K "
                                     "line 1 is zero, so the general partners' shares can't be figured.",
                    "Review Schedule K line 1 and figure the general partners' shares outside the package.")
            share = (l3a * money(str(p["box1"])) / k["1"]).quantize(CENT, rounding=ROUND_HALF_UP)
        shares[pid] = share
    l3c = sum(shares.values(), ZERO)
    l3b = l3a - l3c

    l4a = k["4c"] if gp_from_trade_or_business else ZERO
    gp = {}
    for pid, p in partners.items():
        if not gp_from_trade_or_business or not counted[pid]:
            gp[pid] = ZERO
        elif p["general"]:
            gp[pid] = money(str(p["box4a"])) + money(str(p["box4b"]))
        else:
            gp[pid] = money(str(p["box4a"]))  # services only
    if gp_from_trade_or_business and sum((money(str(p["box4a"])) + money(str(p["box4b"]))
                                          for p in partners.values()), ZERO) != l4a:
        raise guided("Schedule K", "Line 4c",
            "The partners' guaranteed payments don't add up to Schedule K line 4c.",
            "Make the partners' box 4a and 4b amounts total Schedule K line 4c.")
    l4c = sum(gp.values(), ZERO)
    l4b = l4a - l4c
    l5 = l3c + l4c

    individuals = {pid for pid in partners if counted[pid]}
    if type(codes_b_c) is not dict or set(codes_b_c) != individuals:
        raise guided("Box 14", "Codes B and C",
            "Give the reviewed box 14 codes B and C for each individual partner (zero allowed).",
            "Give codes B and C for each individual partner and no one else.")
    out = {}
    for pid in sorted(individuals):
        row = codes_b_c[pid]
        if type(row) is not dict or set(row) != {"B", "C"}:
            raise guided("Box 14", "Codes B and C",
                f"Box 14 codes B and C for {pid} are needed.",
                "Supply both B and C for the partner, using zero if none.")
        b, c = money(str(row["B"])), money(str(row["C"]))
        if b < ZERO or c < ZERO:
            raise guided("Box 14", "Codes B and C",
                "Gross farming or fishing income and gross nonfarm income cannot be negative.",
                "Enter gross income amounts of zero or more.")
        out[pid] = {"A": shares[pid] + gp[pid], "B": b, "C": c}
    lines = {"1a": l1a, "1b": l1b, "1c": l1c, "1d": l1d, "1e": l1e, "2": l2, "3a": l3a, "3b": l3b,
             "3c": l3c, "4a": l4a, "4b": l4b, "4c": l4c, "5": l5}
    return {"lines": lines, "partners": out}


CAPTIONS = (
    ("1a", "Ordinary business income (loss) (Schedule K, line 1)"),
    ("1b", "Net income (loss) from certain rental real estate activities"),
    ("1c", "Other net rental income (loss) (Schedule K, line 3c)"),
    ("1d", "Net loss from Form 4797, Part II, line 17, included on line 1a"),
    ("1e", "Combine lines 1a through 1d"),
    ("2", "Net gain from Form 4797, Part II, line 17, included on line 1a"),
    ("3a", "Subtract line 2 from line 1e"),
    ("3b", "Part of line 3a allocated to limited partners, estates, trusts, corporations, EOs and IRAs"),
    ("3c", "Subtract line 3b from line 3a"),
    ("4a", "Guaranteed payments to partners (Schedule K, line 4c) from a trade or business"),
    ("4b", "Part of line 4a allocated to limited partners for other than services, and to entities"),
    ("4c", "Subtract line 4b from line 4a"),
    ("5", "Net earnings (loss) from self-employment (Schedule K, line 14a)"),
)


def render_text(result, tax_year=2025):
    out = [f"Worksheet for Figuring Net Earnings (Loss) From Self-Employment ({tax_year} Instructions for Form 1065)"]
    for line, caption in CAPTIONS:
        out.append(f"  {line:>3}  {caption:<92} {result['lines'][line]:>14.2f}")
    return "\n".join(out)
